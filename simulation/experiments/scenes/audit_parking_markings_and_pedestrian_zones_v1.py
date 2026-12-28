#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit bay markings, traffic guidance and pedestrian areas in parking V1.

All dimensions are read from the generated MJCF and layout manifest. This is
a scene-consistency audit, not a parking-code, accessibility or site-safety
certification.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import mujoco

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "simulation/worlds/parking_surface_scene_v1.xml"
CONFIG = ROOT / "simulation/scenarios/parking_layout_v1.json"
SUMMARY = ROOT / "simulation/results/parking_scene_validation_v1.json"
OUTPUT = ROOT / "simulation/results/parking_markings_and_pedestrian_zones_v1"
REPORT = OUTPUT / "parking_markings_pedestrian_zone_audit_v1.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def names_by_prefix(model: mujoco.MjModel, object_type: mujoco.mjtObj, count: int, prefix: str) -> list[str]:
    names = [mujoco.mj_id2name(model, object_type, index) or "" for index in range(count)]
    return sorted(name for name in names if name.startswith(prefix))


def geom_collision_masks(model: mujoco.MjModel, name: str) -> tuple[int, int]:
    geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
    if geom_id < 0:
        raise KeyError(f"missing geom: {name}")
    return int(model.geom_contype[geom_id]), int(model.geom_conaffinity[geom_id])


def geom_bounds(model: mujoco.MjModel, name: str, axis: int) -> tuple[float, float]:
    geom = model.geom(name)
    center = float(geom.pos[axis])
    half_size = float(geom.size[axis])
    return center - half_size, center + half_size


def audit_scene() -> dict[str, Any]:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    model = mujoco.MjModel.from_xml_path(str(SCENE))

    geom_names = names_by_prefix(model, mujoco.mjtObj.mjOBJ_GEOM, model.ngeom, "")
    body_names = names_by_prefix(model, mujoco.mjtObj.mjOBJ_BODY, model.nbody, "pedestrian_")
    counts = {
        "parking_stall_lines": len([name for name in geom_names if name.startswith("stall_line_")]),
        "wheel_stops": len([name for name in geom_names if name.startswith("wheel_stop_")]),
        "crosswalk_stripes": len([name for name in geom_names if name.startswith("crosswalk_")]),
        "crossing_stop_bars": len([name for name in geom_names if name.startswith("crossing_stop_bar_")]),
        "lane_dashes": len([name for name in geom_names if name.startswith("lane_dash_")]),
        "directional_arrow_stems": len([name for name in geom_names if name.startswith("flow_arrow_stem_")]),
        "directional_arrow_heads": len([name for name in geom_names if name.startswith("flow_arrow_head_")]),
        "bollards": len([name for name in geom_names if name.startswith("bollard_")]),
        "pedestrian_bodies": len(body_names),
        "pedestrian_sidewalks": len([name for name in ("north_walk", "south_walk") if name in geom_names]),
        "curbs": len([name for name in ("north_curb", "south_curb") if name in geom_names]),
    }

    visual_marking_names = [
        *names_by_prefix(model, mujoco.mjtObj.mjOBJ_GEOM, model.ngeom, "stall_line_"),
        *names_by_prefix(model, mujoco.mjtObj.mjOBJ_GEOM, model.ngeom, "crosswalk_"),
        *names_by_prefix(model, mujoco.mjtObj.mjOBJ_GEOM, model.ngeom, "crossing_stop_bar_"),
        *names_by_prefix(model, mujoco.mjtObj.mjOBJ_GEOM, model.ngeom, "lane_dash_"),
        *names_by_prefix(model, mujoco.mjtObj.mjOBJ_GEOM, model.ngeom, "flow_arrow_"),
    ]
    visual_marking_masks = {name: geom_collision_masks(model, name) for name in visual_marking_names}
    visual_markings_noncollidable = all(mask == (0, 0) for mask in visual_marking_masks.values())

    wheel_stop_masks = {name: geom_collision_masks(model, name) for name in names_by_prefix(model, mujoco.mjtObj.mjOBJ_GEOM, model.ngeom, "wheel_stop_")}
    wheel_stops_collidable = bool(wheel_stop_masks) and all(mask != (0, 0) for mask in wheel_stop_masks.values())
    sidewalks_collidable = all(geom_collision_masks(model, name) == (1, 1) for name in ("north_walk", "south_walk"))

    north_sidewalk = geom_bounds(model, "north_walk", 1)
    south_sidewalk = geom_bounds(model, "south_walk", 1)
    north_stall_end = float(config["parking"]["north_row_y_m"]) + float(config["parking"]["depth_m"]) / 2
    south_stall_end = float(config["parking"]["south_row_y_m"]) - float(config["parking"]["depth_m"]) / 2
    crosswalk_bounds = geom_bounds(model, "crosswalk_65", 1)
    aisle_bounds = (
        float(config["parking"]["north_row_y_m"]) - float(config["parking"]["depth_m"]) / 2,
        float(config["parking"]["south_row_y_m"]) + float(config["parking"]["depth_m"]) / 2,
    )
    # Order aisle bounds from lower Y to upper Y.
    aisle_min, aisle_max = sorted(aisle_bounds)
    pedestrian_zones = config.get("pedestrian_zones", [])

    checks = {
        "fourteen_stalls_two_boundary_lines_each": counts["parking_stall_lines"] == 28,
        "thirteen_wheel_stops_for_occupied_stalls": counts["wheel_stops"] == 13,
        "one_vacant_stall_has_no_wheel_stop": "wheel_stop_3.7_3" not in geom_names,
        "four_zebra_crossing_stripes": counts["crosswalk_stripes"] == 4,
        "two_stop_bars_frame_crossing": counts["crossing_stop_bars"] == 2,
        "three_lane_dashes": counts["lane_dashes"] == 3,
        "four_directional_arrows_with_two_heads_each": counts["directional_arrow_stems"] == 4 and counts["directional_arrow_heads"] == 8,
        "two_protected_sidewalk_surfaces": counts["pedestrian_sidewalks"] == 2,
        "sidewalks_separated_from_parking_stall_envelopes": north_sidewalk[0] > north_stall_end and south_sidewalk[1] < south_stall_end,
        "crosswalk_fits_inside_circulation_aisle": crosswalk_bounds[0] >= aisle_min and crosswalk_bounds[1] <= aisle_max,
        "two_pedestrian_placeholders_inside_north_sidewalk": counts["pedestrian_bodies"] == 2 and all(
            north_sidewalk[0] <= float(model.body(name).pos[1]) <= north_sidewalk[1] for name in body_names
        ),
        "four_protective_bollards_present": counts["bollards"] == 4,
        "all_painted_markings_are_noncollidable": visual_markings_noncollidable,
        "wheel_stops_remain_physical_scene_obstacles": wheel_stops_collidable,
        "sidewalk_surfaces_remain_collision_enabled": sidewalks_collidable,
        "two_pedestrian_zone_descriptors_present": len(pedestrian_zones) == 2,
        "scene_generator_marking_checks_passed": bool(summary["all_checks_passed"]),
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)
    report = {
        "schema_version": 1,
        "audit_id": "PARKING_MARKINGS_AND_PEDESTRIAN_ZONES_V1",
        "status": "STATIC_SCENE_MARKINGS_AND_WALKWAY_GEOMETRY_AUDITED_NOT_CODE_OR_ACCESSIBILITY_CERTIFICATION",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256": sha256(SCENE),
        "layout_config": str(CONFIG.relative_to(ROOT)),
        "layout_config_sha256": sha256(CONFIG),
        "mujoco_version": mujoco.__version__,
        "scene_counts": {"bodies": int(model.nbody), "geoms": int(model.ngeom), "meshes": int(model.nmesh), "cameras": int(model.ncam)},
        "counts": counts,
        "parking": config["parking"],
        "pedestrian_zones": pedestrian_zones,
        "measured_scene_bounds_m": {
            "north_sidewalk_y": list(north_sidewalk),
            "south_sidewalk_y": list(south_sidewalk),
            "north_stall_far_edge_y": north_stall_end,
            "south_stall_far_edge_y": south_stall_end,
            "crosswalk_y": list(crosswalk_bounds),
            "circulation_aisle_y": [aisle_min, aisle_max],
        },
        "collision_policy": {
            "visual_painted_markings": "contype=0, conaffinity=0",
            "wheel_stops": "collision enabled as scene obstacles",
            "sidewalk_surfaces": "collision enabled",
            "furniture": "visual only; collision disabled",
        },
        "visual_marking_collision_masks": visual_marking_masks,
        "wheel_stop_collision_masks": wheel_stop_masks,
        "checks": checks,
        "all_checks_passed": all(bool(value) for value in checks.values()),
        "limitations": [
            "This audit checks the generated static reference scene and its named geometries, not civil-engineering installation quality.",
            "No local parking, fire-lane, accessibility, tactile-surface or road-marking regulation has been assessed.",
            "No real-site survey, drainage, slope, lighting photometry or pedestrian behaviour is validated here.",
            "The two pedestrian bodies are static placeholders; animation and interaction remain governed by ENV-06.",
            "The audit does not prove that a physical vehicle or robot detects or obeys painted markings.",
        ],
    }
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> None:
    report = audit_scene()
    print(json.dumps({"counts": report["counts"], "checks": report["checks"], "all_checks_passed": report["all_checks_passed"], "report": str(REPORT.relative_to(ROOT))}, indent=2, ensure_ascii=False))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
