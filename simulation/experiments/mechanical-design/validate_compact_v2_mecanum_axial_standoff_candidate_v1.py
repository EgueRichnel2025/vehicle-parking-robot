#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the tapered axial standoff candidate."""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_standoff_candidate_v1.blend"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_axial_standoff_candidate_v1_validation.json"
PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF"
ROOT_IDS = {"front_left": 8, "front_right": 13, "rear_left": 18, "rear_right": 23}


def load_builder():
    path = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py"
    spec = importlib.util.spec_from_file_location("mecanum_axial_standoff_validation_base", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load geometry helpers from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def object_aabb(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(p[i] for p in points) for i in range(3)), tuple(max(p[i] for p in points) for i in range(3))


def aabb_overlap(a, b, eps=1e-6):
    a0, a1 = a
    b0, b1 = b
    return all(a0[i] <= b1[i] + eps and b0[i] <= a1[i] + eps for i in range(3))


def screen(first, second, *, same_set=False):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    first_data = [(obj, object_aabb(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in first]
    second_data = first_data if same_set else [(obj, object_aabb(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in second]
    candidates = 0
    hits = []
    for i, (obj_a, bounds_a, bvh_a) in enumerate(first_data):
        start = i + 1 if same_set else 0
        for obj_b, bounds_b, bvh_b in second_data[start:]:
            if obj_a == obj_b or not aabb_overlap(bounds_a, bounds_b):
                continue
            candidates += 1
            overlap = bvh_a.overlap(bvh_b)
            if overlap:
                hits.append({"first": obj_a.name, "second": obj_b.name, "surface_intersection_pairs": len(overlap)})
    return candidates, hits


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    base = load_builder()
    scenario_support = 14.246622638208743
    cartridge_width = 2.0
    start_station_expected = scenario_support + cartridge_width / 2.0
    standoffs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith(PREFIX + " |")]
    rollers = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER |")]
    plates = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_SIDE_PLATE |")]
    hubs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_HOLLOW_HUB_SLEEVE |")]
    cartridges = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |")]
    expected = {(robot, wheel, roller, side) for robot in ("Front", "Rear") for wheel in ROOT_IDS for roller in range(9) for side in (-1, 1)}
    actual = {(o.get("robot_end"), o.get("wheel_position"), o.get("roller_index"), o.get("global_wheel_side")) for o in standoffs}
    failures = []
    plate_radii = []
    edge_margins = []
    tread_clearances = []
    lengths = []
    for obj in standoffs:
        robot, wheel, roller, side = obj.get("robot_end"), obj.get("wheel_position"), obj.get("roller_index"), int(obj.get("global_wheel_side", 0))
        expected_root = f"DRIVE_CORNER_ROOT | {robot} | {ROOT_IDS.get(wheel)}"
        if obj.parent is None or obj.parent.name != expected_root:
            failures.append({"object": obj.name, "field": "parent", "expected": expected_root, "actual": obj.parent.name if obj.parent else None})
        if side not in (-1, 1) or not isinstance(roller, int) or not 0 <= roller < 9:
            failures.append({"object": obj.name, "field": "layout_key", "actual": [robot, wheel, roller, side]})
            continue
        hand = base.ROLLER_HAND[wheel]
        plate_side = "LEFT" if side < 0 else "RIGHT"
        plate = bpy.data.objects.get(f"MECANUM_SIDE_PLATE | {robot} | {wheel} | {plate_side}")
        if plate is None:
            failures.append({"object": obj.name, "field": "side_plate", "actual": None})
            continue
        vertices = plate.data.vertices
        plate_radius = max(math.hypot(float(v.co.x), float(v.co.z)) for v in vertices) * 1000.0
        y_values = [float(v[1]) for v in plate.bound_box]
        inner_y = abs(max(y_values) if side < 0 else min(y_values)) * 1000.0
        plate_station = inner_y / math.sin(base.GAMMA)
        expected_length = plate_station - start_station_expected
        actual_length = float(obj.get("axial_length_mm", -1))
        lengths.append(actual_length)
        checks = {
            "outer_diameter_at_cartridge_mm": (obj.get("outer_diameter_at_cartridge_mm"), 12.0),
            "outer_diameter_at_sideplate_mm": (obj.get("outer_diameter_at_sideplate_mm"), 10.0),
            "through_bore_diameter_mm": (obj.get("through_bore_diameter_mm"), 8.088530451232796),
            "start_station_from_roller_midplane_mm": (obj.get("start_station_from_roller_midplane_mm"), start_station_expected),
            "end_station_at_sideplate_inner_face_mm": (obj.get("end_station_at_sideplate_inner_face_mm"), plate_station),
            "axial_length_mm": (actual_length, expected_length),
            "sideplate_inner_face_global_y_mm": (obj.get("sideplate_inner_face_global_y_mm"), side * inner_y),
        }
        for field, (actual_value, expected_value) in checks.items():
            if actual_value is None or not math.isclose(float(actual_value), float(expected_value), abs_tol=2e-5, rel_tol=0.0):
                failures.append({"object": obj.name, "field": field, "actual": actual_value, "expected": expected_value})
        for field in ("carrier_load_path_validated", "bearing_selected", "structural_release", "manufacturing_release_authorized"):
            if obj.get(field) is not False:
                failures.append({"object": obj.name, "field": field, "expected": False, "actual": obj.get(field)})
        theta = 2.0 * math.pi * roller / 9.0
        radial, axis, _cross = base.basis(theta, hand)
        end_centre = radial * 35.2 + axis * ((side / hand) * plate_station)
        end_radius = math.hypot(float(end_centre.x), float(end_centre.z))
        plate_radii.append(plate_radius)
        edge_margins.append(plate_radius - end_radius - 5.0)
        tread_clearances.append(44.2 - end_radius - 5.0)

    bpy.context.view_layer.update()
    roller_candidates, roller_hits = screen(standoffs, rollers)
    hub_candidates, hub_hits = screen(standoffs, hubs)
    cart_candidates, cart_hits = screen(standoffs, cartridges)
    plate_candidates, plate_hits = screen(standoffs, plates)
    self_candidates, self_hits = screen(standoffs, [], same_set=True)
    counts_pass = len(standoffs) == 144 and len(rollers) == 72 and len(plates) == 16 and len(hubs) == 8 and len(cartridges) == 144
    coverage_pass = actual == expected and len(actual) == 144
    property_pass = not failures
    collision_pass = not roller_hits and not hub_hits and not self_hits
    plate_edge_margin_pass = min(edge_margins) >= 3.0
    all_pass = counts_pass and coverage_pass and property_pass and collision_pass and not plate_edge_margin_pass is False
    # This candidate intentionally remains not structurally accepted because the plate-edge margin is tight.
    status = "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_PLATE_EDGE_MARGIN_TIGHT" if counts_pass and coverage_pass and property_pass and collision_pass else "INDEPENDENT_REOPEN_VALIDATION_FAILED"
    report = {
        "audit": "compact_v2_mecanum_axial_standoff_candidate_v1_validation",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {"wheel_assemblies": 8, "rollers": len(rollers), "cartridges": len(cartridges), "standoffs": len(standoffs), "side_plates": len(plates), "hub_sleeves": len(hubs)},
        "layout_coverage": {"expected_positions": len(expected), "actual_unique_positions": len(actual), "complete": coverage_pass},
        "property_failures": failures,
        "recomputed_geometry": {
            "standoff_axial_length_min_mm": min(lengths) if lengths else None,
            "standoff_axial_length_max_mm": max(lengths) if lengths else None,
            "sideplate_outer_radius_min_mm": min(plate_radii) if plate_radii else None,
            "sideplate_outer_radius_max_mm": max(plate_radii) if plate_radii else None,
            "minimum_outer_edge_margin_mm": min(edge_margins) if edge_margins else None,
            "minimum_tread_envelope_clearance_mm": min(tread_clearances) if tread_clearances else None,
            "prior_3mm_geometric_margin_reference_passes": plate_edge_margin_pass,
        },
        "collision_screen": {
            "standoff_to_roller": {"aabb_candidates": roller_candidates, "surface_intersection_pairs": len(roller_hits), "collisions": roller_hits},
            "standoff_to_hub": {"aabb_candidates": hub_candidates, "surface_intersection_pairs": len(hub_hits), "collisions": hub_hits},
            "standoff_to_cartridge_interface": {"aabb_candidates": cart_candidates, "surface_intersection_pairs": len(cart_hits), "surface_pairs": cart_hits[:12]},
            "standoff_to_sideplate_interface": {"aabb_candidates": plate_candidates, "surface_intersection_pairs": len(plate_hits), "surface_pairs": plate_hits[:12]},
            "standoff_to_standoff": {"aabb_candidates": self_candidates, "surface_intersection_pairs": len(self_hits), "collisions": self_hits},
        },
        "engineering_flags": [
            "Minimum sideplate outer-edge margin is below the earlier 3 mm geometric ligament reference.",
            "Minimum standoff radial wall is approximately 0.956 mm at the sideplate end.",
            "No structural load path, plate bending, standoff strength, buckling, fatigue or joint capacity has been validated.",
        ],
        "authorizations": {"bearing_selected": False, "carrier_load_path_validated": False, "loaded_motion_authorized": False, "structural_release": False, "manufacturing_release_authorized": False},
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if status == "INDEPENDENT_REOPEN_VALIDATION_FAILED":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
