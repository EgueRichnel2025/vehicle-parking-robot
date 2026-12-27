#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and screen the integrated external spider candidate."""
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
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integrated_external_spider_candidate_v1.blend"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_integrated_external_spider_candidate_v1_validation.json"
PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_INTEGRATED"
ROOT_IDS = {"front_left": 8, "front_right": 13, "rear_left": 18, "rear_right": 23}
TREAD_RADIUS_MM = 44.2
AXIAL_LIMIT_MM = 44.0
PAD_SEGMENTS = 48


def load_base():
    path = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py"
    spec = importlib.util.spec_from_file_location("integrated_external_spider_validator_base", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Mecanum helpers from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(p[i] for p in points) for i in range(3)), tuple(max(p[i] for p in points) for i in range(3))


def overlaps(a, b, eps=1e-6):
    a0, a1 = a
    b0, b1 = b
    return all(a0[i] <= b1[i] + eps and b0[i] <= a1[i] + eps for i in range(3))


def screen(first, second):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    second_data = [(obj, bounds(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in second]
    candidate_count = 0
    hits = []
    for obj in first:
        aabb = bounds(obj)
        tree = BVHTree.FromObject(obj, depsgraph, epsilon=0.0)
        for other, other_aabb, other_tree in second_data:
            if not overlaps(aabb, other_aabb):
                continue
            candidate_count += 1
            pair_count = len(tree.overlap(other_tree))
            if pair_count:
                hits.append({"first": obj.name, "second": other.name, "surface_intersection_pairs": pair_count})
    return candidate_count, hits


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    base = load_base()
    scene = bpy.context.scene
    reinforcement = [o for o in scene.objects if o.type == "MESH" and o.name.startswith(PREFIX)]
    rings = [o for o in reinforcement if "_HUB_RING |" in o.name]
    arms = [o for o in reinforcement if "_RADIAL_ARM |" in o.name]
    pads = [o for o in reinforcement if "_SUPPORT_PAD |" in o.name]
    rollers = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER |")]
    pins = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER_AXLE_PIN |")]
    hubs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_HOLLOW_HUB_SLEEVE |")]
    cartridges = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |")]
    standoffs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |")]
    plates = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_SIDE_PLATE |")]

    failures = []
    expected_counts = {"rings": 16, "arms": 144, "pads": 144, "reinforcement": 304, "rollers": 72, "pins": 72, "cartridges": 144, "standoffs": 144, "plates": 16, "hubs": 8}
    actual_counts = {"rings": len(rings), "arms": len(arms), "pads": len(pads), "reinforcement": len(reinforcement), "rollers": len(rollers), "pins": len(pins), "cartridges": len(cartridges), "standoffs": len(standoffs), "plates": len(plates), "hubs": len(hubs)}
    counts_pass = actual_counts == expected_counts
    if not counts_pass:
        failures.append({"field": "counts", "actual": actual_counts, "expected": expected_counts})

    pad_alignment_deviations = []
    pad_plane_deviations = []
    for pad in pads:
        parts = [part.strip() for part in pad.name.split("|")]
        robot, wheel, roller_index, side_name = parts[1], parts[2], int(parts[3]), parts[4]
        side = -1 if side_name == "LEFT" else 1
        hand = base.ROLLER_HAND[wheel]
        plate = bpy.data.objects.get(f"MECANUM_SIDE_PLATE | {robot} | {wheel} | {side_name}")
        if plate is None:
            failures.append({"object": pad.name, "field": "sideplate_reference"})
            continue
        y_bounds = [float(v[1]) for v in plate.bound_box]
        outer_face = abs(min(y_bounds) if side < 0 else max(y_bounds)) * 1000.0
        inner_face = outer_face - base.SIDE_PLATE_THICKNESS_MM
        theta = 2.0 * math.pi * roller_index / 9.0
        radial, axis, _cross = base.basis(theta, hand)
        station = side * inner_face / (hand * math.sin(base.GAMMA))
        expected_centre = radial * 35.2 + axis * station
        mesh_vertices = list(pad.data.vertices)
        polygon_vertices = mesh_vertices[:PAD_SEGMENTS]
        centre_x = sum(float(v.co.x) for v in polygon_vertices) / PAD_SEGMENTS * 1000.0
        centre_z = sum(float(v.co.z) for v in polygon_vertices) / PAD_SEGMENTS * 1000.0
        deviation = math.hypot(centre_x - expected_centre.x, centre_z - expected_centre.z)
        pad_alignment_deviations.append(deviation)
        local_y = [float(v.co.y) * 1000.0 for v in mesh_vertices]
        contact_y = max(local_y) if side < 0 else min(local_y)
        plane_deviation = abs(contact_y - side * outer_face)
        pad_plane_deviations.append(plane_deviation)
        if deviation > 1e-4:
            failures.append({"object": pad.name, "field": "support_pad_centre_xz_deviation_mm", "actual": deviation, "limit": 1e-4})
        if plane_deviation > 1e-5:
            failures.append({"object": pad.name, "field": "support_pad_contact_plane_deviation_mm", "actual": plane_deviation, "limit": 1e-5})
        if not math.isclose(float(pad.get("pad_radial_semiminor_mm", -1)), 4.5, abs_tol=1e-6, rel_tol=0.0):
            failures.append({"object": pad.name, "field": "pad_radial_semiminor_mm", "actual": pad.get("pad_radial_semiminor_mm"), "expected": 4.5})

    radial_extents = [math.hypot(float(v.co.x), float(v.co.z)) * 1000.0 for obj in reinforcement for v in obj.data.vertices]
    max_radius = max(radial_extents) if radial_extents else math.inf
    outer_diameter = 2.0 * max_radius
    tread_clearance = TREAD_RADIUS_MM - max_radius
    axial_half_width = max(abs(float(v.co.y)) * 1000.0 for obj in reinforcement for v in obj.data.vertices)
    axial_width = 2.0 * axial_half_width
    plate_outer_radii = [max(math.hypot(float(v.co.x), float(v.co.z)) for v in plate.data.vertices) * 1000.0 for plate in plates]
    plate_edge_overhang = max_radius - min(plate_outer_radii) if plate_outer_radii else None

    obstacles = rollers + hubs + cartridges + standoffs + pins
    reinforcement_candidates, reinforcement_hits = screen(reinforcement, obstacles)
    pin_candidates, pin_hits = screen(pins, rollers)
    standoff_candidates, standoff_hits = screen(standoffs, rollers)

    for obj in reinforcement:
        for field in ("carrier_load_path_validated", "structural_release", "manufacturing_release_authorized"):
            if obj.get(field) is not False:
                failures.append({"object": obj.name, "field": field, "actual": obj.get(field), "expected": False})
    pin_retention_undefined = all(obj.get("axial_retention_defined") is False for obj in pins)

    geometry_pass = outer_diameter <= 2.0 * TREAD_RADIUS_MM and axial_width <= AXIAL_LIMIT_MM and tread_clearance >= 0.0
    collision_pass = not reinforcement_hits and not pin_hits and not standoff_hits
    property_pass = not failures and pin_retention_undefined
    status = "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRATED_EXTERNAL_SPIDER_GEOMETRY_ONLY" if counts_pass and geometry_pass and collision_pass and property_pass else "INDEPENDENT_REOPEN_VALIDATION_FAILED"
    report = {
        "audit": "compact_v2_mecanum_integrated_external_spider_candidate_v1_validation",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": actual_counts,
        "geometry": {
            "support_pad_radial_semiminor_mm": 4.5,
            "support_pad_tangential_semimajor_mm": 5.0 / math.sin(math.radians(45.0)),
            "maximum_reinforcement_outer_diameter_mm": outer_diameter,
            "nominal_tread_envelope_diameter_mm": 2.0 * TREAD_RADIUS_MM,
            "minimum_radial_clearance_to_tread_envelope_mm": tread_clearance,
            "maximum_axial_wheel_width_mm": axial_width,
            "axial_packaging_limit_mm": AXIAL_LIMIT_MM,
            "remaining_axial_margin_mm": AXIAL_LIMIT_MM - axial_width,
            "minimum_sideplate_outer_radius_mm": min(plate_outer_radii) if plate_outer_radii else None,
            "maximum_reinforcement_radial_overhang_beyond_sideplate_mm": plate_edge_overhang,
            "maximum_support_pad_centre_xz_deviation_mm": max(pad_alignment_deviations) if pad_alignment_deviations else None,
            "maximum_support_pad_contact_plane_deviation_mm": max(pad_plane_deviations) if pad_plane_deviations else None,
            "tread_envelope_passes": outer_diameter <= 2.0 * TREAD_RADIUS_MM,
            "axial_package_passes": axial_width <= AXIAL_LIMIT_MM,
        },
        "property_failures": failures,
        "collision_screen": {
            "reinforcement_to_rollers_hubs_cartridges_standoffs_and_pins": {"aabb_candidates": reinforcement_candidates, "surface_intersection_object_pairs": len(reinforcement_hits), "collisions": reinforcement_hits},
            "replacement_pin_to_roller": {"aabb_candidates": pin_candidates, "surface_intersection_object_pairs": len(pin_hits), "collisions": pin_hits},
            "integrated_standoff_to_roller": {"aabb_candidates": standoff_candidates, "surface_intersection_object_pairs": len(standoff_hits), "collisions": standoff_hits},
        },
        "engineering_flags": [
            "The reinforcement proxies are envelope geometry, not a fused or manufacturable one-piece carrier.",
            "The radial reinforcement only clears the tread envelope by the recomputed geometric margin; local plate attachment, contact and strength are not validated.",
            "Replacement axle pin axial retention remains undefined.",
            "No material, weld or fastener design, stress, stiffness, fatigue, bearing-life or loaded motion analysis is included.",
        ],
        "authorizations": {"bearing_selected": False, "carrier_load_path_validated": False, "loaded_motion_authorized": False, "structural_release": False, "manufacturing_release_authorized": False},
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "counts": actual_counts, "geometry": report["geometry"], "property_failures": len(failures), "collisions": {key: value["surface_intersection_object_pairs"] for key, value in report["collision_screen"].items()}}, indent=2))
    if status == "INDEPENDENT_REOPEN_VALIDATION_FAILED":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
