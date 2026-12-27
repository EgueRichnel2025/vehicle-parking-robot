#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the fused Mecanum external-spider monoblocks."""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_external_spider_monoblock_candidate_v1_validation.json"
PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
TREAD_RADIUS_MM = 44.2
AXIAL_LIMIT_MM = 44.0
CONTACT_TOLERANCE_MM = 1e-5


def object_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(point[i] for point in points) for i in range(3)), tuple(max(point[i] for point in points) for i in range(3))


def aabb_overlap(first, second, epsilon=1e-6):
    a0, a1 = first
    b0, b1 = second
    return all(a0[i] <= b1[i] + epsilon and b0[i] <= a1[i] + epsilon for i in range(3))


def surface_screen(first_objects, second_objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    second_data = [
        (obj, object_bounds(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0))
        for obj in second_objects
    ]
    candidate_pairs = 0
    collisions = []
    for obj in first_objects:
        bounds = object_bounds(obj)
        tree = BVHTree.FromObject(obj, depsgraph, epsilon=0.0)
        for other, other_bounds, other_tree in second_data:
            if not aabb_overlap(bounds, other_bounds):
                continue
            candidate_pairs += 1
            overlap = tree.overlap(other_tree)
            if overlap:
                collisions.append({
                    "first": obj.name,
                    "second": other.name,
                    "surface_intersection_pairs": len(overlap),
                })
    return candidate_pairs, collisions


def mesh_topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    boundary_edges = sum(edge.is_boundary for edge in bm.edges)
    wire_edges = sum(edge.is_wire for edge in bm.edges)
    overconnected_edges = sum(len(edge.link_faces) > 2 for edge in bm.edges)
    components = 0
    unseen = set(bm.verts)
    while unseen:
        components += 1
        seed = unseen.pop()
        stack = [seed]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    signed_volume_mm3 = float(bm.calc_volume(signed=True)) * 1e9
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "boundary_edges": int(boundary_edges),
        "wire_edges": int(wire_edges),
        "overconnected_edges": int(overconnected_edges),
        "connected_components": components,
        "signed_volume_mm3": signed_volume_mm3,
        "watertight": boundary_edges == 0 and wire_edges == 0 and overconnected_edges == 0,
    }
    bm.free()
    return result


def local_radius_mm(objects):
    values = [
        math.hypot(float(vertex.co.x), float(vertex.co.z)) * 1000.0
        for obj in objects for vertex in obj.data.vertices
    ]
    return max(values) if values else None


def contact_plane_deviation(monoblock, plate, side):
    # Express monoblock vertices in the matched plate's local frame. This avoids
    # wheel-root rotations and checks the physical interface plane, not world Y.
    plate_inverse = plate.matrix_world.inverted()
    local_y = [
        float((plate_inverse @ (monoblock.matrix_world @ vertex.co)).y) * 1000.0
        for vertex in monoblock.data.vertices
    ]
    plate_y = [float(corner[1]) * 1000.0 for corner in plate.bound_box]
    plate_outer_face = min(plate_y) if side == "LEFT" else max(plate_y)
    monoblock_contact_face = max(local_y) if side == "LEFT" else min(local_y)
    return abs(monoblock_contact_face - plate_outer_face), monoblock_contact_face, plate_outer_face


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    monoblocks = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(PREFIX)]
    rollers = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_ROLLER |")]
    pins = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_ROLLER_AXLE_PIN |")]
    hubs = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_HOLLOW_HUB_SLEEVE |")]
    cartridges = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |")]
    standoffs = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |")]
    plates = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_SIDE_PLATE |")]
    leftover_proxies = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_INTEGRATED")]

    expected_counts = {
        "monoblocks": 16, "leftover_external_spider_proxies": 0,
        "rollers": 72, "replacement_pins": 72, "hubs": 8,
        "cartridges": 144, "axial_standoffs": 144, "side_plates": 16,
    }
    actual_counts = {
        "monoblocks": len(monoblocks), "leftover_external_spider_proxies": len(leftover_proxies),
        "rollers": len(rollers), "replacement_pins": len(pins), "hubs": len(hubs),
        "cartridges": len(cartridges), "axial_standoffs": len(standoffs), "side_plates": len(plates),
    }
    failures = []
    if actual_counts != expected_counts:
        failures.append({"field": "object_counts", "actual": actual_counts, "expected": expected_counts})

    topology_rows = []
    for obj in sorted(monoblocks, key=lambda item: item.name):
        metrics = mesh_topology(obj)
        row = {"object": obj.name, **metrics}
        topology_rows.append(row)
        if not metrics["watertight"] or metrics["connected_components"] != 1 or metrics["signed_volume_mm3"] <= 0.0:
            failures.append({"object": obj.name, "field": "closed_single_positive_volume_solid", "metrics": metrics})
        expected_properties = {
            "source_component_count": 19,
            "boolean_union_method": "SEQUENTIAL_EXACT_OBJECT_UNION_WITH_NORMAL_RECALCULATION",
            "physical_component": False,
            "carrier_load_path_validated": False,
            "bearing_selected": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
            "axial_retention_defined": False,
        }
        for field, expected in expected_properties.items():
            if obj.get(field) != expected:
                failures.append({"object": obj.name, "field": field, "actual": obj.get(field), "expected": expected})

    # Each monoblock must meet its own corresponding side plate at the intended
    # outer contact plane. The exact interface is reported separately from the
    # obstacle-intersection screen because plate contact is intentional.
    plate_by_name = {plate.name: plate for plate in plates}
    contact_rows = []
    for obj in monoblocks:
        parts = [part.strip() for part in obj.name.split("|")]
        if len(parts) < 4:
            failures.append({"object": obj.name, "field": "object_name_schema"})
            continue
        robot, wheel, side = parts[1], parts[2], parts[3]
        plate = plate_by_name.get(f"MECANUM_SIDE_PLATE | {robot} | {wheel} | {side}")
        if plate is None:
            failures.append({"object": obj.name, "field": "matching_side_plate_missing"})
            continue
        deviation, contact_face, plate_face = contact_plane_deviation(obj, plate, side)
        contact_rows.append({
            "monoblock": obj.name, "side_plate": plate.name,
            "contact_plane_deviation_mm": deviation,
            "monoblock_contact_face_in_plate_frame_mm": contact_face,
            "side_plate_outer_face_in_own_frame_mm": plate_face,
        })
        if deviation > CONTACT_TOLERANCE_MM:
            failures.append({
                "object": obj.name, "field": "side_plate_contact_plane_deviation_mm",
                "actual": deviation, "limit": CONTACT_TOLERANCE_MM,
            })

    max_radius = local_radius_mm(monoblocks)
    outer_diameter = 2.0 * max_radius if max_radius is not None else math.inf
    half_width = max(
        (abs(float(vertex.co.y)) * 1000.0 for obj in monoblocks for vertex in obj.data.vertices),
        default=math.inf,
    )
    axial_width = 2.0 * half_width
    plate_radii = [
        max(math.hypot(float(vertex.co.x), float(vertex.co.z)) for vertex in plate.data.vertices) * 1000.0
        for plate in plates if plate.data.vertices
    ]
    plate_overhang = max_radius - min(plate_radii) if plate_radii and max_radius is not None else None
    tread_clearance = TREAD_RADIUS_MM - max_radius if max_radius is not None else None
    tread_pass = max_radius is not None and max_radius <= TREAD_RADIUS_MM
    axial_pass = axial_width <= AXIAL_LIMIT_MM

    obstacles = rollers + pins + hubs + cartridges + standoffs
    candidate_pairs, collisions = surface_screen(monoblocks, obstacles)
    collision_pass = not collisions
    topology_pass = len(topology_rows) == 16 and all(
        row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0.0
        for row in topology_rows
    )
    contact_pass = len(contact_rows) == 16 and all(row["contact_plane_deviation_mm"] <= CONTACT_TOLERANCE_MM for row in contact_rows)
    property_pass = not failures
    status = (
        "INDEPENDENT_REOPEN_VALIDATION_PASSED_MONOBLOCK_TOPOLOGY_AND_PACKAGING_GEOMETRY_ONLY"
        if actual_counts == expected_counts and topology_pass and contact_pass and tread_pass and axial_pass and collision_pass and property_pass
        else "INDEPENDENT_REOPEN_VALIDATION_FAILED"
    )

    report = {
        "audit": "compact_v2_mecanum_external_spider_monoblock_candidate_v1_validation",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": actual_counts,
        "topology": {
            "all_monoblocks_watertight": topology_pass,
            "all_monoblocks_single_connected_component": topology_pass,
            "minimum_signed_volume_mm3": min((row["signed_volume_mm3"] for row in topology_rows), default=None),
            "maximum_signed_volume_mm3": max((row["signed_volume_mm3"] for row in topology_rows), default=None),
            "parts": topology_rows,
        },
        "interfaces": {
            "side_plate_contact_plane_tolerance_mm": CONTACT_TOLERANCE_MM,
            "matched_contact_interfaces": len(contact_rows),
            "maximum_contact_plane_deviation_mm": max((row["contact_plane_deviation_mm"] for row in contact_rows), default=None),
            "contacts": contact_rows,
        },
        "geometry": {
            "maximum_outer_diameter_mm": outer_diameter,
            "nominal_tread_envelope_diameter_mm": 2.0 * TREAD_RADIUS_MM,
            "minimum_radial_clearance_to_tread_envelope_mm": tread_clearance,
            "tread_envelope_passes": tread_pass,
            "maximum_axial_width_mm": axial_width,
            "axial_packaging_limit_mm": AXIAL_LIMIT_MM,
            "remaining_axial_margin_mm": AXIAL_LIMIT_MM - axial_width,
            "axial_package_passes": axial_pass,
            "minimum_side_plate_outer_radius_mm": min(plate_radii) if plate_radii else None,
            "maximum_radial_overhang_beyond_sideplate_mm": plate_overhang,
        },
        "collision_screen": {
            "method": "independent scene reopen; world-space AABB broad phase and Blender BVHTree overlap",
            "monoblock_to_rollers_pins_hubs_cartridges_and_standoffs": {
                "aabb_candidate_pairs": candidate_pairs,
                "surface_intersection_object_pairs": len(collisions),
                "collisions": collisions,
            },
        },
        "property_failures": failures,
        "engineering_flags": [
            "This is a geometric Boolean-union proxy, not a released structural carrier or a validated load path.",
            "The maximum radial overhang beyond the side-plate envelope is approximately 0.180 mm; the minimum radial clearance to the tread envelope is approximately 0.320 mm.",
            "The related standoff minimum local wall remains approximately 0.288 mm and its side-plate-edge margin approximately 0.260 mm.",
            "Side-plate contact is geometric only; fasteners, welds, preload, local plate bending and joint capacity are not validated.",
            "Pin axial retention and bearing selection remain undefined.",
            "No stress, stiffness, fatigue, buckling, bearing-life or loaded-kinematics analysis is included.",
        ],
        "authorizations": {
            "bearing_selected": False,
            "carrier_load_path_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
            "axial_retention_defined": False,
        },
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    summary = {
        "status": status, "counts": actual_counts,
        "minimum_signed_volume_mm3": report["topology"]["minimum_signed_volume_mm3"],
        "maximum_signed_volume_mm3": report["topology"]["maximum_signed_volume_mm3"],
        "maximum_contact_plane_deviation_mm": report["interfaces"]["maximum_contact_plane_deviation_mm"],
        "geometry": report["geometry"],
        "collision_pairs": len(collisions), "property_failures": len(failures),
    }
    print(json.dumps(summary, indent=2))
    if status != "INDEPENDENT_REOPEN_VALIDATION_PASSED_MONOBLOCK_TOPOLOGY_AND_PACKAGING_GEOMETRY_ONLY":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
