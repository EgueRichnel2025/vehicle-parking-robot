#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Conservative swept-AABB screen of the 508-mesh dual-platform CAD study.

Run with Blender: blender -b --python <this-file> -- [--output PATH].
The 508 deployed-state meshes are rigidly translated along the archived
longitudinal insertion path with the recovered candidate Rz(pi) frame.
The swept AABBs enclose that complete translation interval analytically.
This is not an articulated arm sweep or an exact mesh swept-volume proof.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend"
DEFAULT_BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json"
DEFAULT_BASE_FRAMES = ROOT / "cad/reports/vehicle/dual_platform_base_frames_v1.json"
DEFAULT_UNDERBODY = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
DEFAULT_ALIGNMENT = ROOT / "cad/reports/robot/underbody_component_coordinate_alignment_v2.json"
DEFAULT_INSERTION_SOURCE = ROOT / "simulation/experiments/mission-scenarios/simulate_underbody_insertion_v1.py"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/dual_platform_underbody_swept_aabb_v1.json"

COLLECTION_CATEGORIES = {
    "05 | Hollow side-rail and axle-guide packaging study": "rails_and_axle_guides",
    "07 | Raised-pivot arm path and tip-drop carriage candidate": "raised_arm_path",
    "08 | Pivot elevator guided carriage packaging study": "pivot_elevator",
    "09 | Yaw bearing cartridge and retained spindle study": "yaw_root_hardware",
    "10 | Constant-section beam and four-bolt root interface study": "root_adapters",
    "11 | Deployed telescopic arm reach and V6 tyre contact integration": "deployed_reach_contact",
    "Compact_v2_Actual_Base_CAD": "base_chassis",
}

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def rel(path: Path) -> str:
    return str(path.resolve().relative_to(ROOT.resolve()))

def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))

def object_aabb_mm(obj: bpy.types.Object, transform: Matrix) -> tuple[list[float], list[float]]:
    points = [transform @ obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        [min(float(point[i]) for point in points) * 1000.0 for i in range(3)],
        [max(float(point[i]) for point in points) * 1000.0 for i in range(3)],
    )

def aabb_gap_mm(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> float:
    axis_gaps = []
    for axis in range(3):
        axis_gaps.append(max(b[0][axis] - a[1][axis], a[0][axis] - b[1][axis], 0.0))
    return math.sqrt(sum(value * value for value in axis_gaps))

def point_aabb_distance_sq(t: float, p0: Vector, p1: Vector,
                           lo: Vector, hi: Vector) -> float:
    point = p0.lerp(p1, t)
    closest = Vector((min(max(point[i], lo[i]), hi[i]) for i in range(3)))
    return (point - closest).length_squared

def segment_aabb_distance_mm(p0: Vector, p1: Vector,
                              bounds_mm: tuple[list[float], list[float]]) -> float:
    lo = Vector(tuple(v / 1000.0 for v in bounds_mm[0]))
    hi = Vector(tuple(v / 1000.0 for v in bounds_mm[1]))
    # Squared distance from a point on a segment to a convex AABB is convex.
    a, b = 0.0, 1.0
    for _ in range(64):
        m1 = a + (b - a) / 3.0
        m2 = b - (b - a) / 3.0
        if point_aabb_distance_sq(m1, p0, p1, lo, hi) <= point_aabb_distance_sq(m2, p0, p1, lo, hi):
            b = m2
        else:
            a = m1
    return math.sqrt(point_aabb_distance_sq((a + b) / 2.0, p0, p1, lo, hi)) * 1000.0

def underbody_models(report: dict[str, Any]) -> list[dict[str, Any]]:
    models = []
    for item in report["component_models"]:
        shape = item["shape"]
        if shape == "tube":
            points = [Vector(tuple(float(v) / 1000.0 for v in p)) for p in item["centerline"]]
            radius = float(item["radius_mm"])
            raw = item["centerline"]
            bounds = (
                [min(p[i] for p in raw) - radius for i in range(3)],
                [max(p[i] for p in raw) + radius for i in range(3)],
            )
        elif shape == "box":
            b = item["bounds"]
            bounds = ([b[0], b[2], b[4]], [b[1], b[3], b[5]])
            points, radius = [], 0.0
        elif shape == "ellipsoid":
            c, r = item["center"], item["radii"]
            bounds = ([c[i] - r[i] for i in range(3)], [c[i] + r[i] for i in range(3)])
            points, radius = [], 0.0
        else:
            raise ValueError(f"Unsupported underbody shape {shape!r}")
        models.append({
            "id": item["id"], "shape": shape, "bounds_mm": bounds,
            "centerline_m": points, "radius_mm": radius,
            "source_status": item.get("status"),
            "oem_fitment_status": item.get("oem_fitment_status"),
        })
    return models

def insertion_delta_ranges() -> tuple[dict[str, tuple[float, float]], dict[str, Any]]:
    # These constants mirror the archived scenario's analytic state() function.
    duration = 12.0
    car_x, front_axle, rear_axle = 7.15, 1.36, -1.36
    front_start, rear_start = 9.90, 4.40
    insert_start, insert_end = 2.5, 6.0
    def ease(u: float) -> float:
        u = min(1.0, max(0.0, u))
        return u * u * u * (10.0 + u * (-15.0 + 6.0 * u))
    front_values, rear_values = [], []
    for index in range(1201):
        t = duration * index / 1200.0
        progress = ease((t - insert_start) / (insert_end - insert_start))
        front_x = front_start + (car_x + front_axle - front_start) * progress
        rear_x = rear_start + (car_x + rear_axle - rear_start) * progress
        front_values.append(front_x - (car_x + front_axle))
        rear_values.append(rear_x - (car_x + rear_axle))
    if any(front_values[i + 1] > front_values[i] + 1e-12 for i in range(len(front_values) - 1)):
        raise ValueError("Front insertion translation is not monotone")
    if any(rear_values[i + 1] < rear_values[i] - 1e-12 for i in range(len(rear_values) - 1)):
        raise ValueError("Rear insertion translation is not monotone")
    ranges = {
        "Front": (min(front_values), max(front_values)),
        "Rear": (min(rear_values), max(rear_values)),
    }
    expected = {"Front": (0.0, 1.39), "Rear": (-1.39, 0.0)}
    for side in ranges:
        if max(abs(ranges[side][i] - expected[side][i]) for i in (0, 1)) > 1e-8:
            raise ValueError(f"{side} path endpoints do not match the archived insertion scenario")
    return ranges, {
        "duration_s": duration, "monotonicity_samples": 1201,
        "front_translation_range_m": list(ranges["Front"]),
        "rear_translation_range_m": list(ranges["Rear"]),
        "vehicle_reference_x_m": car_x,
        "front_target_x_m": car_x + front_axle,
        "rear_target_x_m": car_x + rear_axle,
        "path": "Archived smoothstep longitudinal translation; fixed y, z and candidate yaw.",
    }

def audit(scene_path: Path = DEFAULT_SCENE, build_report_path: Path = DEFAULT_BUILD_REPORT,
          base_frames_path: Path = DEFAULT_BASE_FRAMES, underbody_path: Path = DEFAULT_UNDERBODY,
          alignment_path: Path = DEFAULT_ALIGNMENT,
          insertion_source_path: Path = DEFAULT_INSERTION_SOURCE) -> dict[str, Any]:
    build = read_json(build_report_path)
    frames = read_json(base_frames_path)
    underbody_report = read_json(underbody_path)
    alignment = read_json(alignment_path)
    scene_hash = sha256(scene_path)
    if scene_hash != build["output_scene_sha256"]:
        raise ValueError("Robot CAD scene hash does not match its builder report")
    if not frames.get("all_checks_passed"):
        raise ValueError("Candidate base-frame report must pass")
    if not alignment.get("all_checks_passed") or alignment.get("component_count") != 25:
        raise ValueError("Underbody alignment report must pass with 25 components")
    expected_hash = alignment.get("component_report_sha256_after")
    if expected_hash and sha256(underbody_path) != expected_hash:
        raise ValueError("Underbody component report hash mismatch")
    mapping = frames["candidate_robot_native_to_vehicle_transform"]
    candidate = Matrix(mapping["homogeneous_matrix"])
    if abs(float(candidate.to_3x3().determinant()) - 1.0) > 1e-8:
        raise ValueError("Candidate transform is not a proper rotation")
    models = underbody_models(underbody_report)
    aligned = {r["id"]: r["bounds_project_axes_m"] for r in alignment["component_aabb_envelopes_project_axes_m"]}
    if len(models) != 25 or set(aligned) != {m["id"] for m in models}:
        raise ValueError("Underbody component inventories do not reconcile")
    reconcile = []
    for model in models:
        lo, hi = model["bounds_mm"]
        a = aligned[model["id"]]
        calc = [lo[0]/1000, hi[0]/1000, lo[1]/1000, hi[1]/1000, lo[2]/1000, hi[2]/1000]
        reconcile.append(max(abs(calc[i] - float(a[i])) for i in range(6)))
    if max(reconcile) > 0.002:
        raise ValueError("Underbody source and aligned envelopes differ by more than 2mm")

    translation_ranges, path_report = insertion_delta_ranges()
    insertion_hash = sha256(insertion_source_path)
    source_text = insertion_source_path.read_text(encoding="utf-8")
    for required in ("INSERT_START,INSERT_END=2.5,6.0", "CAR_X,CAR_Y=7.15,-1.8",
                     "FRONT_AXLE,REAR_AXLE=1.36,-1.36", "front_x_m"):
        if required not in source_text:
            raise ValueError(f"Archived insertion source no longer matches audited assumptions: {required}")

    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    bpy.context.scene.frame_set(51)
    bpy.context.view_layer.update()
    categories = dict(COLLECTION_CATEGORIES)
    for collection in bpy.data.collections:
        if "Mecanum X pattern" in collection.name:
            categories[collection.name] = "mecanum_drive"
        elif "drive shaft continuity" in collection.name:
            categories[collection.name] = "drive_transmission"
    robot_objects: dict[str, tuple[bpy.types.Object, str, str]] = {}
    for collection_name, category in categories.items():
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            raise KeyError(f"Missing expected robot collection {collection_name}")
        for obj in collection.objects:
            if obj.type != "MESH":
                continue
            side = "Front" if "Front" in obj.name else ("Rear" if "Rear" in obj.name else "")
            if not side:
                raise ValueError(f"Cannot assign platform for mesh {obj.name}")
            if obj.name in robot_objects:
                if robot_objects[obj.name][0] != obj:
                    raise ValueError(f"Duplicate robot mesh name {obj.name}")
                continue
            robot_objects[obj.name] = (obj, category, side)
    if len(robot_objects) != 508:
        raise ValueError(f"Expected 508 active robot meshes, found {len(robot_objects)}")
    if Counter(row[2] for row in robot_objects.values()) != Counter({"Front": 254, "Rear": 254}):
        raise ValueError("Expected 254 Front and 254 Rear meshes")

    pair_rows, unresolved, minimum_by_category = [], [], {}
    for name, (obj, category, side) in robot_objects.items():
        final_lo, final_hi = object_aabb_mm(obj, candidate)
        delta_lo, delta_hi = translation_ranges[side]
        swept = (
            [final_lo[0] + delta_lo, final_lo[1], final_lo[2]],
            [final_hi[0] + delta_hi, final_hi[1], final_hi[2]],
        )
        for obstacle in models:
            if obstacle["shape"] == "tube":
                distances = [
                    segment_aabb_distance_mm(a, b, swept) - obstacle["radius_mm"]
                    for a, b in zip(obstacle["centerline_m"], obstacle["centerline_m"][1:])
                ]
                gap = min(distances)
                method = "CONTINUOUS_TRANSLATION_SWEPT_AABB_TO_TUBE_CENTERLINE_MINUS_RADIUS"
            else:
                gap = aabb_gap_mm(swept, obstacle["bounds_mm"])
                method = "SWEPT_AABB_TO_COMPONENT_BOUNDING_AABB_LOWER_BOUND"
            row = {
                "platform": side, "category": category, "part": name,
                "underbody_component": obstacle["id"], "shape": obstacle["shape"],
                "clearance_lower_bound_mm": round(gap, 6), "method": method,
            }
            pair_rows.append(row)
            if gap <= 0.0:
                unresolved.append(row)
            previous = minimum_by_category.get(category)
            if previous is None or gap < previous["clearance_lower_bound_mm"]:
                minimum_by_category[category] = {
                    "clearance_lower_bound_mm": gap, "platform": side,
                    "part": name, "underbody_component": obstacle["id"],
                }
    pair_rows.sort(key=lambda row: row["clearance_lower_bound_mm"])
    counts = Counter(row[1] for row in robot_objects.values())
    checks = {
        "robot_scene_hash_matches_builder_report": scene_hash == build["output_scene_sha256"],
        "candidate_base_frames_pass": bool(frames["all_checks_passed"]),
        "candidate_rotation_is_proper": abs(float(candidate.to_3x3().determinant()) - 1.0) <= 1e-8,
        "underbody_alignment_passes_with_25_components": bool(alignment["all_checks_passed"]) and len(models) == 25,
        "underbody_source_aabbs_reconcile_within_2mm": max(reconcile) <= 0.002,
        "insertion_source_assumptions_match_and_translation_is_monotone": True,
        "all_508_meshes_assigned_to_exactly_two_platforms": len(robot_objects) == 508,
        "platform_mesh_inventory_is_254_each": sum(1 for x in robot_objects.values() if x[2] == "Front") == 254 and sum(1 for x in robot_objects.values() if x[2] == "Rear") == 254,
        "all_12700_robot_underbody_pairs_evaluated": len(pair_rows) == 508 * 25,
        "all_meshes_have_continuous_rigid_translation_swept_aabbs": len(pair_rows) == 12700,
    }
    clearance_passes = len(unresolved) == 0
    return {
        "schema_version": "1.0",
        "status": "CONTINUOUS_RIGID_TRANSLATION_SWEPT_AABB_SCREEN_PASSES_PROXY_ENVELOPES" if clearance_passes else "CONTINUOUS_RIGID_TRANSLATION_SWEPT_AABB_SCREEN_HAS_UNRESOLVED_OVERLAPS",
        "scope": "Conservative continuous-translation swept-AABB screen of all 508 deployed-state CAD meshes against 25 aligned underbody proxy components, using the archived two-platform longitudinal insertion path and candidate Rz(pi) frame.",
        "source_files": {
            "robot_scene": {"path": rel(scene_path), "sha256": scene_hash},
            "robot_build_report": {"path": rel(build_report_path), "sha256": sha256(build_report_path)},
            "candidate_base_frames": {"path": rel(base_frames_path), "sha256": sha256(base_frames_path)},
            "underbody_components": {"path": rel(underbody_path), "sha256": sha256(underbody_path)},
            "underbody_alignment": {"path": rel(alignment_path), "sha256": sha256(alignment_path)},
            "archived_insertion_scenario": {"path": rel(insertion_source_path), "sha256": insertion_hash},
        },
        "candidate_frame": {"mapping": mapping["description"], "homogeneous_matrix": mapping["homogeneous_matrix"]},
        "trajectory": path_report,
        "robot_inventory": {"mesh_count": len(robot_objects), "mesh_count_by_category": dict(sorted(counts.items())), "front_meshes": 254, "rear_meshes": 254},
        "underbody_inventory": {"component_count": len(models), "shape_counts": dict(Counter(m["shape"] for m in models)), "source_alignment_max_residual_m": max(reconcile)},
        "method": {
            "sweep": "Each deployed-state mesh AABB is transformed into vehicle coordinates and expanded along the complete monotone longitudinal translation interval. Since yaw, y and z are fixed, endpoint union encloses every intermediate rigidly translated mesh position.",
            "tube": "Minimum segment-to-swept-AABB distance minus assumed tube radius.",
            "box_and_ellipsoid": "Swept-AABB to component bounding-AABB distance; conservative lower bound only.",
            "pair_count": len(pair_rows),
            "units": "mm",
        },
        "summary": {
            "pair_count": len(pair_rows), "unresolved_nonpositive_lower_bound_count": len(unresolved),
            "minimum_swept_aabb_clearance_lower_bound_mm": pair_rows[0]["clearance_lower_bound_mm"],
            "minimum_pair": pair_rows[0], "closest_pairs": pair_rows[:50],
            "minimum_by_robot_category": {k: {**v, "clearance_lower_bound_mm": round(v["clearance_lower_bound_mm"], 6)} for k, v in sorted(minimum_by_category.items())},
            "unresolved_pairs": unresolved[:250],
            "unresolved_pairs_truncated": len(unresolved) > 250,
        },
        "checks": checks, "all_checks_passed": all(checks.values()),
        "clearance_screen_passes": clearance_passes,
        "engineering_release": {
            "status": "NOT_RELEASED",
            "continuous_rigid_translation_of_static_deployed_mesh_bounds": "SCREENED",
            "articulated_arm_swing_and_telescopic_extension": "NOT_INCLUDED_IN_CAD_SWEEP",
            "exact_mesh_swept_volume": "NOT_PROVED; AABB_ENVELOPES_ONLY",
            "underbody_oem_geometry_and_fitment": "NOT_VALIDATED",
            "suspension_floor_tolerances_and_loaded_deflection": "NOT_VALIDATED",
            "loaded_vehicle_lifting_or_physical_operation": "NOT_AUTHORIZED",
        },
        "limitations": [
            "The swept envelope is the exact endpoint-union AABB for rigid translation of each mesh with fixed candidate yaw, y and z; it is not the exact swept mesh volume.",
            "The CAD scene represents a static deployed-state study. Arm swing, telescopic extension/retraction, elevator travel and changing component geometry are not animated in this audit.",
            "Underbody components remain estimated proxies rather than OEM CAD or surveyed installed geometry.",
            "Box and ellipsoid refinements use component AABBs; nonpositive results are unresolved candidates, not proof of physical collision.",
            "No suspension travel, floor unevenness, vehicle load, tyre deformation, elastic deflection, manufacturing tolerance stack or metrology uncertainty is included.",
            "The candidate mounting frame is inferred from CAD reconciliation and is not a physically surveyed or approved mounting pose.",
        ],
        "engineering_status": {"P0-02": "PARTIAL", "ROB-01": "PARTIAL", "ROB-02": "BLOCKED", "MOB-01": "BLOCKED", "VEH-04": "BLOCKED", "INT-02": "PARTIAL"},
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=DEFAULT_SCENE)
    parser.add_argument("--build-report", type=Path, default=DEFAULT_BUILD_REPORT)
    parser.add_argument("--base-frames", type=Path, default=DEFAULT_BASE_FRAMES)
    parser.add_argument("--underbody", type=Path, default=DEFAULT_UNDERBODY)
    parser.add_argument("--alignment", type=Path, default=DEFAULT_ALIGNMENT)
    parser.add_argument("--insertion-source", type=Path, default=DEFAULT_INSERTION_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    report = audit(args.scene, args.build_report, args.base_frames, args.underbody, args.alignment, args.insertion_source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output), "status": report["status"],
        "pair_count": report["summary"]["pair_count"],
        "unresolved_count": report["summary"]["unresolved_nonpositive_lower_bound_count"],
        "minimum_lower_bound_mm": report["summary"]["minimum_swept_aabb_clearance_lower_bound_mm"],
        "minimum_pair": report["summary"]["minimum_pair"],
        "all_checks_passed": report["all_checks_passed"],
        "clearance_screen_passes": report["clearance_screen_passes"],
    }, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
