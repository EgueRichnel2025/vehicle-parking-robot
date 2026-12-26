#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure exact Boolean overlap of yaw-stop boss blocks with the source bridge.

The study verifies the geometric penetration used to make each fixed boss a
single connected Boolean union with its bridge. It does not treat that overlap
as a weld, fastener, material bond, fillet or qualified structural attachment.
"""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path
from typing import Any

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[3]
BUILDER = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_positive_stops_study_v1.py"
ASSEMBLY = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
REPORTS = ROOT / "cad/reports/robot"
SOURCE = ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_study_v1.blend"
SOURCE_REPORT = REPORTS / "compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
OUTPUT = REPORTS / "compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json"
BOOLEAN_THRESHOLD_MM3 = 1e-6
VARIANTS = (
    {
        "tag": "4x2-baseline", "width_mm": 4.0, "thickness_mm": 2.0, "embed_depth_mm": 0.1,
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json",
    },
    {
        "tag": "6x3", "width_mm": 6.0, "thickness_mm": 3.0, "embed_depth_mm": 0.1,
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1_validation.json",
    },
    {
        "tag": "8x4", "width_mm": 8.0, "thickness_mm": 4.0, "embed_depth_mm": 0.1,
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_8x4_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1_validation.json",
    },
    {
        "tag": "6x3-deep-root-1p5", "width_mm": 6.0, "thickness_mm": 3.0, "embed_depth_mm": 1.5,
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1_validation.json",
    },
)


def load_builder():
    spec = importlib.util.spec_from_file_location("positive_yaw_stop_builder_for_overlap", BUILDER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import stop builder: {BUILDER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mesh_volume_mm3(obj: bpy.types.Object) -> float:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(obj.matrix_world.to_3x3().determinant())) * 1e9
    bm.free()
    return volume


def exact_intersection_volume_mm3(pad_mesh: bpy.types.Mesh, matrix_world: Any, bridge: bpy.types.Object) -> float:
    temp = bpy.data.objects.new("_TEMP_BOSS_BRIDGE_INTERSECTION", pad_mesh.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = matrix_world.copy()
    modifier = temp.modifiers.new("_TEMP_EXACT_BOSS_BRIDGE_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = bridge
    bpy.context.view_layer.objects.active = temp
    temp.select_set(True)
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    temp.select_set(False)
    if "FINISHED" not in result:
        mesh = temp.data
        bpy.data.objects.remove(temp, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        raise RuntimeError(f"Exact boss/bridge INTERSECT failed for {bridge.name}")
    volume = mesh_volume_mm3(temp)
    mesh = temp.data
    bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def main() -> None:
    for path in (SOURCE, SOURCE_REPORT):
        if not path.is_file():
            raise FileNotFoundError(path)
    base = load_builder()
    source_report = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_scene_modules = source_report["system"]["modules"]
    if len(source_scene_modules) != 8:
        raise RuntimeError("The validated source yaw cartridge report must contain eight modules.")

    variant_results = []
    checks: dict[str, bool] = {}
    for variant in VARIANTS:
        for path in (variant["scene"], variant["build"], variant["validation"]):
            if not path.is_file():
                raise FileNotFoundError(path)
        build = json.loads(variant["build"].read_text(encoding="utf-8"))
        validation = json.loads(variant["validation"].read_text(encoding="utf-8"))
        if not validation.get("all_checks_passed") or validation.get("scene_sha256") != build.get("output_scene_sha256"):
            raise RuntimeError(f"CAD scene/validation evidence is not green for {variant['tag']}")

        bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
        base.FLAG_WIDTH_MM = variant["width_mm"]
        base.FLAG_THICKNESS_MM = variant["thickness_mm"]
        base.STOP_TANGENTIAL_OFFSET_MM = (
            variant["width_mm"] / 2.0
            + base.STOP_BLOCK_TANGENTIAL_MM / 2.0
            + base.END_CLEARANCE_MM
        )
        base.STOP_BLOCK_HEIGHT_MM = 4.0 + variant["embed_depth_mm"]
        base.STOP_BLOCK_CENTRE_Z_MM = -1.0 + base.STOP_BLOCK_HEIGHT_MM / 2.0
        source_bridge_volumes = {}
        boss_rows = []
        expected_single_boss_volume = base.STOP_BLOCK_RADIAL_MM * base.STOP_BLOCK_TANGENTIAL_MM * base.STOP_BLOCK_HEIGHT_MM

        for module in source_scene_modules:
            sx, sy = int(module["sx"]), int(module["sy"])
            yoke = bpy.data.objects[module["yoke"]]
            bridge = bpy.data.objects[module["bridge"]]
            key = bridge.name
            source_bridge_volumes.setdefault(key, mesh_volume_mm3(bridge))
            centres = base.stop_centres_yoke_local(sx, sy)
            pads = (
                ("start", centres["start"], (base.STOP_BLOCK_RADIAL_MM, base.STOP_BLOCK_TANGENTIAL_MM, base.STOP_BLOCK_HEIGHT_MM)),
                ("end", centres["end"], (base.STOP_BLOCK_TANGENTIAL_MM, base.STOP_BLOCK_RADIAL_MM, base.STOP_BLOCK_HEIGHT_MM)),
            )
            for label, centre, dimensions in pads:
                pad_mesh = base.make_box_mesh(f"TEMP_{variant['tag']}_{label}_PAD", centre, dimensions)
                overlap = exact_intersection_volume_mm3(pad_mesh, yoke.matrix_world, bridge)
                if pad_mesh.users == 0:
                    bpy.data.meshes.remove(pad_mesh)
                boss_rows.append({
                    "variant": variant["tag"],
                    "robot": module["robot"],
                    "sx": sx,
                    "sy": sy,
                    "bridge": bridge.name,
                    "stop_end": label,
                    "boss_dimensions_mm": list(dimensions),
                    "boss_gross_block_volume_mm3": expected_single_boss_volume,
                    "boss_centre_yoke_local_mm": list(centre),
                    "exact_source_bridge_intersection_volume_mm3": round(overlap, 9),
                    "overlap_volume_fraction_of_boss_percent": round(overlap / expected_single_boss_volume * 100.0, 9),
                    "nominal_boolean_overlap_setting_mm": variant["embed_depth_mm"],
                    "boss_lower_z_datum_mm": -1.0,
                    "boss_upper_z_datum_mm": -1.0 + base.STOP_BLOCK_HEIGHT_MM,
                    "overlap_is_structural_attachment_rating": False,
                })

        # Reopen the candidate scene to compare the final bridge mesh volume
        # with source_bridge_volume + boss block volumes - exact overlaps.
        bpy.ops.wm.open_mainfile(filepath=str(variant["scene"]))
        actual_rows = []
        by_bridge: dict[str, list[dict[str, Any]]] = {}
        for row in boss_rows:
            by_bridge.setdefault(row["bridge"], []).append(row)
        for bridge_name, related in by_bridge.items():
            bridge = bpy.data.objects[bridge_name]
            source_volume = source_bridge_volumes[bridge_name]
            actual_volume = mesh_volume_mm3(bridge)
            expected_volume = source_volume + sum(
                row["boss_gross_block_volume_mm3"] - row["exact_source_bridge_intersection_volume_mm3"]
                for row in related
            )
            residual = actual_volume - expected_volume
            actual_rows.append({
                "bridge": bridge_name,
                "source_bridge_volume_mm3": round(source_volume, 6),
                "final_bridge_volume_mm3": round(actual_volume, 6),
                "expected_final_volume_from_boolean_union_mm3": round(expected_volume, 6),
                "volume_balance_residual_mm3": round(residual, 9),
                "bosses": len(related),
            })

        overlaps_positive = len(boss_rows) == 16 and all(
            row["exact_source_bridge_intersection_volume_mm3"] > BOOLEAN_THRESHOLD_MM3
            for row in boss_rows
        )
        boss_volumes_bounded = all(
            0.0 < row["exact_source_bridge_intersection_volume_mm3"] < row["boss_gross_block_volume_mm3"]
            for row in boss_rows
        )
        union_volume_balance = len(actual_rows) == 8 and all(
            abs(row["volume_balance_residual_mm3"]) <= 0.01 for row in actual_rows
        )
        checks[variant["tag"] + "_sixteen_bosses_overlap_source_bridge"] = overlaps_positive
        checks[variant["tag"] + "_boss_intersection_volumes_are_bounded"] = boss_volumes_bounded
        checks[variant["tag"] + "_intersection_matches_expected_footprint_times_embed_depth"] = all(
            math.isclose(row["exact_source_bridge_intersection_volume_mm3"], variant["embed_depth_mm"] * base.STOP_BLOCK_RADIAL_MM * base.STOP_BLOCK_TANGENTIAL_MM, abs_tol=0.001)
            for row in boss_rows
        )
        checks[variant["tag"] + "_final_bridge_volume_matches_exact_union_balance"] = union_volume_balance
        variant_results.append({
            "variant": variant["tag"],
            "scene_sha256": build["output_scene_sha256"],
            "independent_geometry_validation_passed": validation["all_checks_passed"],
            "module_count": 8,
            "fixed_boss_count": len(boss_rows),
            "boss_gross_block_volume_mm3_each": expected_single_boss_volume,
            "nominal_overlap_setting_mm": variant["embed_depth_mm"],
            "boss_dimensions_mm": [base.STOP_BLOCK_RADIAL_MM, base.STOP_BLOCK_TANGENTIAL_MM, base.STOP_BLOCK_HEIGHT_MM],
            "boss_lower_z_datum_mm": -1.0,
            "boss_upper_z_datum_mm": -1.0 + base.STOP_BLOCK_HEIGHT_MM,
            "expected_rectangular_intersection_volume_mm3": base.STOP_BLOCK_RADIAL_MM * base.STOP_BLOCK_TANGENTIAL_MM * variant["embed_depth_mm"],
            "boss_intersections": boss_rows,
            "bridge_volume_balance": actual_rows,
            "summary": {
                "minimum_exact_source_bridge_overlap_mm3": min(row["exact_source_bridge_intersection_volume_mm3"] for row in boss_rows),
                "maximum_exact_source_bridge_overlap_mm3": max(row["exact_source_bridge_intersection_volume_mm3"] for row in boss_rows),
                "mean_overlap_fraction_percent": sum(row["overlap_volume_fraction_of_boss_percent"] for row in boss_rows) / len(boss_rows),
                "minimum_expected_new_volume_per_boss_mm3": min(row["boss_gross_block_volume_mm3"] - row["exact_source_bridge_intersection_volume_mm3"] for row in boss_rows),
                "maximum_bridge_union_volume_residual_mm3": max(abs(row["volume_balance_residual_mm3"]) for row in actual_rows),
            },
        })

    checks["all_variants_have_eight_modules_and_sixteen_fixed_bosses"] = all(
        row["module_count"] == 8 and row["fixed_boss_count"] == 16 for row in variant_results
    )
    result = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1",
        "status": "EXACT_BOOLEAN_STOP_BOSS_BRIDGE_OVERLAP_AUDITED_GEOMETRY_ONLY" if all(checks.values()) else "STOP_BOSS_BRIDGE_OVERLAP_AUDIT_REQUIRES_REVIEW",
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "variants": variant_results,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "The measured intersection is the geometric volume common to the ideal boss block and the pre-stop bridge mesh before Boolean UNION.",
            "Each candidate's overlap depth is a Boolean modelling allowance only; it is not a weld throat, adhesive bond, fastener engagement, interference fit or structural joint specification.",
            "The deep-root 1.5 mm overlap increases the common volume by 15 times relative to the 0.1 mm baseline while leaving the lower contact datum in place. It still does not establish structural capacity or a physical attachment.",
            "A Boolean volume balance proves geometric accounting, not manufacturing feasibility, mesh local stress, fatigue, impact survival or load capacity.",
            "The result does not establish a useful boss-root section modulus; the physical contact-face normal, contact centroid, net ligament, fillet and manufacturing route remain unresolved.",
            "No structural material or allowable is selected. The study does not authorize loaded movement, vehicle lifting, structural release or manufacturing.",
        ],
        "authorizations": {
            "exact_geometric_overlap_measured": all(checks.values()),
            "boss_root_structural_capacity_verified": False,
            "bridge_local_capacity_verified": False,
            "physical_boss_bridge_joint_defined": False,
            "impact_capacity_verified": False,
            "structural_release_authorized": False,
            "loaded_yaw_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "checks": checks,
        "variant_summaries": [{"variant": item["variant"], **item["summary"]} for item in variant_results],
        "report": str(OUTPUT),
    }, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f"Stop boss/bridge exact Boolean overlap audit failed: {checks}")


if __name__ == "__main__":
    main()
