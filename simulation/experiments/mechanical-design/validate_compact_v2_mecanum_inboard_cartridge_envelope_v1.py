#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the inboard cartridge envelope scene."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_cartridge_envelope_variant_v1.blend"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_inboard_cartridge_envelope_v1_validation.json"
PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE"
ROOT_IDS = {"front_left": 8, "front_right": 13, "rear_left": 18, "rear_right": 23}
EXPECTED_ROBOTS = ("Front", "Rear")
EXPECTED_WHEELS = tuple(ROOT_IDS)
EXPECTED_CARTS = 144
EXPECTED_EXISTING_MECANUM = 168


def bounds(obj):
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        tuple(min(point[i] for point in corners) for i in range(3)),
        tuple(max(point[i] for point in corners) for i in range(3)),
    )


def overlaps_aabb(a, b, eps=1e-6):
    a0, a1 = a
    b0, b1 = b
    return all(a0[i] <= b1[i] + eps and b0[i] <= a1[i] + eps for i in range(3))


def surface_collision_pairs(objects_a, objects_b, same_set=False):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    data_a = [(obj, bounds(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in objects_a]
    data_b = data_a if same_set else [(obj, bounds(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in objects_b]
    candidate_count = 0
    collisions = []
    for index, (obj_a, bound_a, bvh_a) in enumerate(data_a):
        start = index + 1 if same_set else 0
        for obj_b, bound_b, bvh_b in data_b[start:]:
            if obj_a == obj_b or not overlaps_aabb(bound_a, bound_b):
                continue
            candidate_count += 1
            intersections = bvh_a.overlap(bvh_b)
            if intersections:
                collisions.append({"first": obj_a.name, "second": obj_b.name, "surface_intersection_pairs": len(intersections)})
    return candidate_count, collisions


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    cartridges = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(PREFIX)]
    existing = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_") and not obj.name.startswith(PREFIX)]
    rollers = [obj for obj in existing if obj.name.startswith("MECANUM_ROLLER |")]
    expected_keys = {
        (robot, wheel, roller, side)
        for robot in EXPECTED_ROBOTS
        for wheel in EXPECTED_WHEELS
        for roller in range(9)
        for side in (-1, 1)
    }
    actual_keys = {
        (obj.get("robot_end"), obj.get("wheel_position"), obj.get("roller_index"), obj.get("global_wheel_side"))
        for obj in cartridges
    }
    key_coverage_pass = actual_keys == expected_keys
    property_failures = []
    for obj in cartridges:
        checks = {
            "outer_diameter_mm": (obj.get("outer_diameter_mm"), 12.0),
            "bore_diameter_mm": (obj.get("bore_diameter_mm"), 8.088530451232796),
            "axial_width_mm": (obj.get("axial_width_mm"), 2.0),
            "support_station_absolute_mm": (obj.get("support_station_absolute_mm"), 14.246622638208743),
            "inner_face_clearance_to_roller_end_mm": (obj.get("inner_face_clearance_to_roller_end_mm"), 0.25),
        }
        for key, (actual, expected) in checks.items():
            if actual is None or not math.isclose(float(actual), expected, rel_tol=0.0, abs_tol=1e-7):
                property_failures.append({"object": obj.name, "property": key, "actual": actual, "expected": expected})
        expected_root = f"DRIVE_CORNER_ROOT | {obj.get('robot_end')} | {ROOT_IDS.get(obj.get('wheel_position'))}"
        if obj.parent is None or obj.parent.name != expected_root:
            property_failures.append({"object": obj.name, "property": "parent", "actual": obj.parent.name if obj.parent else None, "expected": expected_root})
        for forbidden in ("bearing_selected", "carrier_load_path_validated", "structural_release", "manufacturing_release_authorized"):
            if obj.get(forbidden) is not False:
                property_failures.append({"object": obj.name, "property": forbidden, "actual": obj.get(forbidden), "expected": False})

    bpy.context.view_layer.update()
    assembly_candidates, assembly_collisions = surface_collision_pairs(cartridges, existing)
    cartridge_candidates, cartridge_collisions = surface_collision_pairs(cartridges, [], same_set=True)
    counts_pass = len(cartridges) == EXPECTED_CARTS and len(rollers) == 72 and len(existing) == EXPECTED_EXISTING_MECANUM
    collision_pass = not assembly_collisions and not cartridge_collisions
    pass_all = counts_pass and key_coverage_pass and not property_failures and collision_pass
    status = "INDEPENDENT_REOPEN_VALIDATION_PASSED_ENVELOPE_ONLY" if pass_all else "INDEPENDENT_REOPEN_VALIDATION_FAILED"
    report = {
        "audit": "compact_v2_mecanum_inboard_cartridge_envelope_v1_validation",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {"wheel_assemblies": 8, "rollers": len(rollers), "cartridge_envelopes": len(cartridges), "existing_mecanum_mesh_components": len(existing)},
        "coverage": {"expected_positions": len(expected_keys), "actual_unique_positions": len(actual_keys), "all_robot_wheel_roller_side_combinations_present": key_coverage_pass},
        "property_failures": property_failures,
        "assembly_collision_screen": {"aabb_candidate_pairs": assembly_candidates, "surface_intersection_object_pairs": len(assembly_collisions), "collisions": assembly_collisions},
        "cartridge_to_cartridge_collision_screen": {"aabb_candidate_pairs": cartridge_candidates, "surface_intersection_object_pairs": len(cartridge_collisions), "collisions": cartridge_collisions},
        "release_checks": {"bearing_selected": False, "carrier_load_path_validated": False, "loaded_motion_authorized": False, "structural_release": False, "manufacturing_release_authorized": False},
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not pass_all:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
