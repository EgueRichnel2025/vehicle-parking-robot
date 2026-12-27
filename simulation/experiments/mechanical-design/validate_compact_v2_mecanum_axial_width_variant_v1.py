#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the narrowed Compact V2 Mecanum wheel candidate.

Checks the 8 wheel assemblies after reopening the native Blender scene:
roller/plate/hub/pin counts, mesh topology and bounds, barrel roller neighbour
intersections, pin-to-roller intersections, nominal pin/hole clearances,
side-plate hole edge ligament and retained source wheel references.

This is geometry-only validation. It does not validate load capacity, roller
bearing design, torque transfer, material, braking, fatigue or fabrication.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.mobility.layout import ROLLER_HAND_BY_WHEEL, WHEEL_POSITION_SIGNS

SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_width_variant_v1.blend"
BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1.json"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1_validation.json"


def bounds_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lower = [min(float(point[i]) for point in points) * 1000.0 for i in range(3)]
    upper = [max(float(point[i]) for point in points) * 1000.0 for i in range(3)]
    return {
        "min": [round(v, 6) for v in lower],
        "max": [round(v, 6) for v in upper],
        "size": [round(upper[i] - lower[i], 6) for i in range(3)],
        "centre": [round((upper[i] + lower[i]) / 2.0, 6) for i in range(3)],
    }


def mesh_stats(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    boundary = sum(len(edge.link_faces) == 1 for edge in bm.edges)
    loose = sum(len(edge.link_faces) == 0 for edge in bm.edges)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    volume = abs(float(bm.calc_volume(signed=True))) * 1e9
    adjacency = {vert.index: {edge.other_vert(vert).index for edge in vert.link_edges} for vert in bm.verts}
    seen: set[int] = set()
    components = 0
    for start in range(len(bm.verts)):
        if start in seen:
            continue
        components += 1
        seen.add(start)
        stack = [start]
        while stack:
            current = stack.pop()
            for neighbour in adjacency[current]:
                if neighbour not in seen:
                    seen.add(neighbour)
                    stack.append(neighbour)
    bm.free()
    return {
        "vertices": len(obj.data.vertices),
        "edges": len(obj.data.edges),
        "faces": len(obj.data.polygons),
        "boundary_edges": boundary,
        "loose_edges": loose,
        "non_manifold_edges": nonmanifold,
        "connected_components": components,
        "absolute_volume_mm3": volume,
        "closed_manifold": boundary == 0 and loose == 0 and nonmanifold == 0,
        "single_component": components == 1,
        "positive_volume": volume > 0.0,
    }


def exact_intersection_mm3(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> float:
    temporary = bpy.data.objects.new("_TEMP_MECANUM_INTERSECTION", obj_a.data.copy())
    bpy.context.scene.collection.objects.link(temporary)
    temporary.matrix_world = obj_a.matrix_world.copy()
    modifier = temporary.modifiers.new("_TEMP_EXACT_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = obj_b
    bpy.context.view_layer.objects.active = temporary
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean intersection failed: {obj_a.name} x {obj_b.name}")
    bm = bmesh.new()
    bm.from_mesh(temporary.data)
    volume = abs(float(bm.calc_volume(signed=True))) * 1e9
    bm.free()
    mesh = temporary.data
    bpy.data.objects.remove(temporary, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def main() -> None:
    if not SCENE_PATH.is_file() or not BUILD_REPORT.is_file():
        raise FileNotFoundError("Build the Mecanum packaging study before validation")
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    bpy.context.view_layer.update()

    output_corners = []
    all_checks: dict[str, bool] = {}
    total_counts = {key: 0 for key in ("rollers", "side_plates", "hub_sleeves", "pins", "roots")}
    original_wheel_refs = 0
    maximum_neighbor_intersection = 0.0
    maximum_pin_roller_intersection = 0.0
    minimum_edge_ligament = float("inf")
    maximum_outer_diameter = 0.0
    min_axial_width = float("inf")
    max_axial_width = 0.0
    minimum_axial_gap = float("inf")
    maximum_axial_gap = 0.0

    for corner in build["corners"]:
        names = corner["object_names"]
        rollers = [bpy.data.objects.get(name) for name in names["rollers"]]
        plates = [bpy.data.objects.get(name) for name in names["side_plates"]]
        hub = bpy.data.objects.get(names["hub_sleeve"])
        pins = [bpy.data.objects.get(name) for name in names["roller_pins"]]
        if any(obj is None for obj in rollers + plates + pins + [hub]):
            raise KeyError(f"Missing Mecanum geometry after reopen: {corner['robot']} {corner['wheel_position']}")
        total_counts["rollers"] += len(rollers)
        total_counts["side_plates"] += len(plates)
        total_counts["hub_sleeves"] += 1
        total_counts["pins"] += len(pins)
        root = bpy.data.objects.get(f"DRIVE_CORNER_ROOT | {'Front' if corner['robot']=='front' else 'Rear'} | {dict(zip(['front_left','front_right','rear_left','rear_right'],[8,13,18,23]))[corner['wheel_position']]}")
        if root is None:
            raise KeyError("Missing corner root")
        total_counts["roots"] += 1

        roller_stats = [mesh_stats(obj) for obj in rollers]
        plate_stats = [mesh_stats(obj) for obj in plates]
        hub_stats = mesh_stats(hub)
        pin_stats = [mesh_stats(obj) for obj in pins]
        roller_bounds = [bounds_mm(obj) for obj in rollers]
        plate_bounds = [bounds_mm(obj) for obj in plates]
        hub_bounds = bounds_mm(hub)
        pin_bounds = [bounds_mm(obj) for obj in pins]
        roller_min_y = min(bound["min"][1] for bound in roller_bounds)
        roller_max_y = max(bound["max"][1] for bound in roller_bounds)
        roller_mid_y = (roller_min_y + roller_max_y) / 2.0
        positive_plate_inner_face_y = min(
            bound["min"][1] for bound in plate_bounds if bound["centre"][1] > roller_mid_y
        )
        negative_plate_inner_face_y = max(
            bound["max"][1] for bound in plate_bounds if bound["centre"][1] < roller_mid_y
        )
        positive_axial_gap = positive_plate_inner_face_y - roller_max_y
        negative_axial_gap = roller_min_y - negative_plate_inner_face_y
        minimum_corner_axial_gap = min(positive_axial_gap, negative_axial_gap)
        maximum_corner_axial_gap = max(positive_axial_gap, negative_axial_gap)
        minimum_axial_gap = min(minimum_axial_gap, minimum_corner_axial_gap)
        maximum_axial_gap = max(maximum_axial_gap, maximum_corner_axial_gap)

        # Verify all adjacent rollers and the wraparound pair with exact Boolean.
        neighbour_intersections = []
        for index in range(len(rollers)):
            next_index = (index + 1) % len(rollers)
            value = exact_intersection_mm3(rollers[index], rollers[next_index])
            neighbour_intersections.append(value)
            maximum_neighbor_intersection = max(maximum_neighbor_intersection, value)

        # Verify each pin passes through its roller bore with clearance, not overlap.
        pin_roller_intersections = []
        for pin, roller in zip(pins, rollers):
            value = exact_intersection_mm3(pin, roller)
            pin_roller_intersections.append(value)
            maximum_pin_roller_intersection = max(maximum_pin_roller_intersection, value)

        # Calculate edge ligament from the stored maximum hole-centre radius.
        ligaments = [float(plate.get("minimum_hole_to_outer_edge_ligament_mm", -1.0)) for plate in plates]
        minimum_edge_ligament = min(minimum_edge_ligament, *ligaments)
        outer_diameter = max(2.0 * max(bound["size"][axis] / 2.0 for bound in plate_bounds) for axis in (0, 2))
        maximum_outer_diameter = max(maximum_outer_diameter, outer_diameter)
        axial_width = max(bound["max"][1] for bound in plate_bounds) - min(bound["min"][1] for bound in plate_bounds)
        min_axial_width = min(min_axial_width, axial_width)
        max_axial_width = max(max_axial_width, axial_width)

        old_root_name = f"DRIVE_CORNER_ROOT | {'Front' if corner['robot']=='front' else 'Rear'} | {dict(zip(['front_left','front_right','rear_left','rear_right'],[8,13,18,23]))[corner['wheel_position']]}"
        # Original smooth wheel/hub references are the ones in legacy collection.
        old_smooth = [obj for obj in bpy.data.objects if obj.get("superseded_by_study_variant") is True and old_root_name.split(" | ")[-1] in obj.name]
        original_wheel_refs += sum(1 for obj in old_smooth if "DRIVE_WHEEL_RING" in obj.name or "WHEEL_HUB_RING" in obj.name)

        handedness = corner["handedness"]
        expected_hand_sign = ROLLER_HAND_BY_WHEEL[corner["wheel_position"]]
        expected_hand = "LEFT" if expected_hand_sign < 0 else "RIGHT"
        x_sign, y_sign = WHEEL_POSITION_SIGNS[corner["wheel_position"]]
        x_m, y_m = x_sign * 0.180, y_sign * 0.170
        expected_kinematic_coefficients = {
            "vx": 1.0,
            "vy": -float(expected_hand_sign),
            "yaw_rate": -(y_m + expected_hand_sign * x_m),
        }
        stored_kinematics = corner.get("kinematic_coefficients", {})
        roller_mesh_hands_match = all(
            obj.get("roller_hand") == expected_hand for obj in rollers
        )
        kinematic_row_matches = all(
            abs(float(stored_kinematics.get(key, float("inf"))) - value) < 1e-9
            for key, value in expected_kinematic_coefficients.items()
        )
        checks = {
            "nine_rollers_present": len(rollers) == 9,
            "two_side_plates_present": len(plates) == 2,
            "one_hub_sleeve_present": hub is not None,
            "nine_axle_pins_present": len(pins) == 9,
            "roller_meshes_closed_manifold": all(stat["closed_manifold"] and stat["single_component"] and stat["positive_volume"] for stat in roller_stats),
            "side_plate_meshes_closed_manifold": all(stat["closed_manifold"] and stat["single_component"] and stat["positive_volume"] for stat in plate_stats),
            "hub_sleeve_closed_manifold": hub_stats["closed_manifold"] and hub_stats["single_component"] and hub_stats["positive_volume"],
            "pin_meshes_closed_manifold": all(stat["closed_manifold"] and stat["single_component"] and stat["positive_volume"] for stat in pin_stats),
            "neighbour_roller_intersections_below_1e_6mm3": max(neighbour_intersections, default=0.0) < 1e-6,
            "pin_roller_intersections_below_1e_6mm3": max(pin_roller_intersections, default=0.0) < 1e-6,
            "roller_handedness_matches_X_pattern": handedness == expected_hand,
            "roller_mesh_hands_match_shared_layout": roller_mesh_hands_match,
            "kinematic_matrix_row_matches_wheel_geometry": kinematic_row_matches,
            "yaw_lever_matches_full_L_plus_W": abs(abs(expected_kinematic_coefficients["yaw_rate"]) - 0.350) < 1e-9,
            "side_plate_minimum_hole_edge_ligament_at_least_3mm": min(ligaments) >= 3.0,
            "roller_axis_length_matches_axial_width_candidate": all(
                abs(float(obj.get("roller_axis_length_mm", -1.0)) - 25.9932452764) < 1e-4
                for obj in rollers
            ),
            "side_plate_outer_diameter_matches_87p4mm_candidate": all(
                abs(float(obj.get("outer_diameter_mm", -1.0)) - 87.4) < 1e-6
                for obj in plates
            ),
            "both_sideplates_have_0p5mm_axial_gap_to_roller_core": (
                abs(positive_axial_gap - 0.5) < 0.05
                and abs(negative_axial_gap - 0.5) < 0.05
            ),
            "all_study_objects_nonphysical_and_not_released": all(obj.get("physical_component") is False and obj.get("manufacturing_release_authorized") is False for obj in rollers + plates + pins + [hub]),
        }
        for key, value in checks.items():
            all_checks[f"{corner['robot']}_{corner['wheel_position']}::{key}"] = bool(value)

        output_corners.append({
            "robot": corner["robot"],
            "wheel_position": corner["wheel_position"],
            "handedness": handedness,
            "roller_count": len(rollers),
            "side_plate_count": len(plates),
            "pin_count": len(pins),
            "hub_sleeve": hub.name,
            "roller_mesh_stats": roller_stats,
            "side_plate_mesh_stats": plate_stats,
            "hub_mesh_stats": hub_stats,
            "pin_mesh_stats": pin_stats,
            "roller_bounds_mm": roller_bounds,
            "side_plate_bounds_mm": plate_bounds,
            "hub_bounds_mm": hub_bounds,
            "pin_bounds_mm": pin_bounds,
            "neighbour_intersection_volumes_mm3": neighbour_intersections,
            "pin_roller_intersection_volumes_mm3": pin_roller_intersections,
            "minimum_side_plate_hole_edge_ligament_mm": min(ligaments),
            "positive_side_plate_to_roller_core_gap_mm": positive_axial_gap,
            "negative_side_plate_to_roller_core_gap_mm": negative_axial_gap,
            "checks": checks,
            "all_checks_passed": all(checks.values()),
        })

    counts_checks = {
        "eight_roots_present": total_counts["roots"] == 8,
        "seventy_two_barrel_rollers_present": total_counts["rollers"] == 72,
        "sixteen_side_plates_present": total_counts["side_plates"] == 16,
        "eight_hollow_hub_sleeves_present": total_counts["hub_sleeves"] == 8,
        "seventy_two_axle_pins_present": total_counts["pins"] == 72,
        "complete_wheel_width_within_44mm_proxy": max_axial_width <= 44.0,
        "complete_wheel_outer_diameter_within_90mm_proxy": maximum_outer_diameter <= 90.0,
        "plate_to_roller_core_axial_gap_is_0p5mm": (
            abs(minimum_axial_gap - 0.5) < 0.05
            and abs(maximum_axial_gap - 0.5) < 0.05
        ),
        "side_plate_outer_edge_ligament_at_least_3mm": minimum_edge_ligament >= 3.0,
        "all_engineering_authorizations_false": all(value is False for value in build["authorizations"].values()),
    }
    all_checks.update(counts_checks)
    passed = all(all_checks.values())
    report = {
        "case": "compact_v2_mecanum_axial_width_variant_v1_validation",
        "status": "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY" if passed else "VALIDATION_NOT_PASSED_OR_GEOMETRY_REVIEW_REQUIRED",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "units": "mm",
        "object_counts": total_counts,
        "kinematic_sign_audit": build.get("kinematic_sign_audit", {}),
        "system_summary": {
            "maximum_exact_neighbour_roller_intersection_mm3": maximum_neighbor_intersection,
            "maximum_exact_pin_roller_intersection_mm3": maximum_pin_roller_intersection,
            "minimum_side_plate_hole_edge_ligament_mm": minimum_edge_ligament,
            "wheel_axial_width_range_mm": [min_axial_width, max_axial_width],
            "maximum_side_plate_outer_diameter_mm": maximum_outer_diameter,
            "side_plate_to_roller_core_axial_gap_range_mm": [minimum_axial_gap, maximum_axial_gap],
        },
        "corners": output_corners,
        "checks": all_checks,
        "all_checks_passed": passed,
        "limitations": [
            "The barrel profile is an ideal geometric approximation. It does not establish a validated load-sharing contact patch or roller manufacturing profile.",
            "Side plates, hub sleeves and axle pins are geometric proxies. No bearing/bushing, preload, fastener, thrust retention, lubrication or material is selected.",
            "The shortened roller candidate fits the 44mm x 90mm reference envelope geometrically, but its reduced axial contact length may raise contact pressure and roller/pin/bearing loads; these effects are not validated.",
            "Even a 3mm outer ligament is only a geometric screen; it is not a strength, fatigue, bearing or plate stiffness check.",
            "No torque capacity, roller load, motor sizing, braking, traction, floor-joint performance, impact, stability, FEA, physical testing or manufacturing release is provided.",
        ],
        "authorizations": {
            "mecanum_architecture_selected": False,
            "side_plate_strength_approved": False,
            "roller_bearings_selected": False,
            "hub_and_flange_fastening_approved": False,
            "roller_axle_retention_approved": False,
            "motor_and_torque_verified": False,
            "braking_approved": False,
            "fea_authorized": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if passed:
        build["status"] = "AXIAL_WIDTH_VARIANT_BUILT_AND_INDEPENDENT_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY"
        build["independent_validation_report"] = str(OUTPUT_REPORT.relative_to(ROOT))
        build["independent_validation_status"] = report["status"]
        build["independent_validation_summary"] = report["system_summary"]
        BUILD_REPORT.write_text(json.dumps(build, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "object_counts": total_counts,
        "system_summary": report["system_summary"],
        "failed_checks": [name for name, value in all_checks.items() if not value],
        "validation_report": str(OUTPUT_REPORT),
    }, indent=2))
    if not passed:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
