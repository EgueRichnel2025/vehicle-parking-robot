#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently validate 144 inboard hexagonal retention-envelope proxies."""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_nut_envelope_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_nut_envelope_candidate_v1_validation.json"
SEAT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_retention_seat_support_screen_v1.json"
CLEARANCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_retention_envelope_screen_v1.json"

PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
NUT_PREFIX = "MECANUM_INBOARD_RETENTION_NUT_ENVELOPE |"
STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
CARTRIDGE_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |"
ROLLER_PREFIX = "MECANUM_ROLLER |"
PIN_PREFIX = "MECANUM_ROLLER_AXLE_PIN |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
RAISED_COLLECTION = "07 | Raised-pivot arm path | imported kinematic proxy"
LEGACY_COLLECTION = "90 | Original low-pivot arm path | hidden comparison reference"
EXPECTED_NUTS = 144
EXPECTED_INTERFACES = 16
EXPECTED_NUTS_PER_INTERFACE = 9
OUTER_DIAMETER_MM = 7.0
BORE_DIAMETER_MM = 3.6
THICKNESS_MM = 2.5
EXPECTED_FRAMES = 181
RAY_DISTANCE_M = 0.01
BORE_WALL_RADII_MM = (0.0, 1.75, 1.85)


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def topology_metrics(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    boundary = sum(1 for edge in bm.edges if edge.is_boundary)
    nonmanifold = sum(1 for edge in bm.edges if len(edge.link_faces) > 2 or edge.is_wire)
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
    volume = float(bm.calc_volume(signed=True)) * 1e9
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "connected_components": components,
        "signed_volume_mm3": volume,
        "watertight": boundary == 0 and nonmanifold == 0,
    }
    bm.free()
    return result


def y_extents_mm(obj):
    values = [float(vertex.co.y) * 1000.0 for vertex in obj.data.vertices]
    return min(values), max(values)


def world_bvh(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if not bm.faces:
        bm.free()
        raise RuntimeError(f"Object contains no mesh faces: {obj.name}")
    bm.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree


def build_wheel_internal_bvh(meshes, robot, wheel):
    wheel_prefix = f"{robot} | {wheel} |"
    internal = [
        obj for obj in meshes
        if (
            (obj.name.startswith(STANDOFF_PREFIX)
             or obj.name.startswith(CARTRIDGE_PREFIX)
             or obj.name.startswith(ROLLER_PREFIX)
             or obj.name.startswith(PIN_PREFIX))
            and wheel_prefix in obj.name
        ) or obj.name == f"{HUB_PREFIX} {robot} | {wheel}"
    ]
    counts = {
        "standoffs": sum(obj.name.startswith(STANDOFF_PREFIX) for obj in internal),
        "cartridges": sum(obj.name.startswith(CARTRIDGE_PREFIX) for obj in internal),
        "rollers": sum(obj.name.startswith(ROLLER_PREFIX) for obj in internal),
        "pins": sum(obj.name.startswith(PIN_PREFIX) for obj in internal),
        "hub_sleeves": sum(obj.name.startswith(HUB_PREFIX) for obj in internal),
    }
    if counts != {"standoffs": 18, "cartridges": 18, "rollers": 9, "pins": 9, "hub_sleeves": 1}:
        raise RuntimeError(f"Unexpected internal obstacle inventory for {robot}/{wheel}: {counts}")
    vertices = []
    polygons = []
    for obj in internal:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        polygons.extend(tuple(offset + index for index in poly.vertices) for poly in obj.data.polygons)
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=0.0), counts, len(internal)


def world_bounds(obj, depsgraph=None):
    evaluated = obj.evaluated_get(depsgraph) if depsgraph is not None else obj
    corners = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    return (
        tuple(min(corner[i] for corner in corners) for i in range(3)),
        tuple(max(corner[i] for corner in corners) for i in range(3)),
    )


def aabb_gaps(first, second):
    a_min, a_max = first
    b_min, b_max = second
    gaps = [max(0.0, b_min[i] - a_max[i], a_min[i] - b_max[i]) for i in range(3)]
    overlap = all(gap <= 1e-9 for gap in gaps)
    return overlap, math.sqrt(sum(value * value for value in gaps))


def report_index(path, key_diameter, key_thickness=None):
    data = json.loads(path.read_text(encoding="utf-8"))
    if key_thickness is None:
        return data, next(row for row in data["aggregate_scenarios"] if row["illustrative_outer_diameter_mm"] == key_diameter)
    return data, next(
        row for row in data["aggregate_scenarios"]
        if row["illustrative_outer_envelope_diameter_mm"] == key_diameter
        and row["illustrative_axial_thickness_mm"] == key_thickness
    )


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    nuts = [obj for obj in meshes if obj.name.startswith(NUT_PREFIX)]
    if len(plates) != EXPECTED_INTERFACES or len(nuts) != EXPECTED_NUTS:
        raise RuntimeError(f"Expected 16 plates and 144 nut envelopes, got {len(plates)} / {len(nuts)}")
    plate_by_key = {identity(obj): obj for obj in plates}
    if len(plate_by_key) != EXPECTED_INTERFACES:
        raise RuntimeError("Side-plate identity keys are not unique")

    nut_groups = {}
    for nut in nuts:
        key = identity(nut)
        nut_groups.setdefault(key, []).append(nut)
    if len(nut_groups) != EXPECTED_INTERFACES or any(len(group) != 9 for group in nut_groups.values()):
        raise RuntimeError("Expected nine nut envelopes per wheel-side interface")

    topology_rows = []
    contact_deviations = []
    thickness_values = []
    outer_radii = []
    bore_centre_rays = 0
    bore_centre_clear = 0
    bore_clear_radius_rays = 0
    bore_clear_radius_clear = 0
    bore_wall_rays = 0
    bore_wall_hits = 0
    bore_failures = []
    internal_collision_pairs = []
    pairwise_nut_candidates = 0
    pairwise_nut_intersections = []

    wheel_trees = {}
    wheel_inventory = {}
    for robot, wheel, _side in nut_groups:
        wheel_key = (robot, wheel)
        if wheel_key not in wheel_trees:
            wheel_trees[wheel_key], counts, mesh_count = build_wheel_internal_bvh(meshes, robot, wheel)
            wheel_inventory[f"{robot}/{wheel}"] = {"counts": counts, "mesh_count": mesh_count}

    nut_rows = []
    by_interface = {}
    for key in sorted(nut_groups):
        robot, wheel, side = key
        plate = plate_by_key[key]
        plate_y_min, plate_y_max = y_extents_mm(plate)
        plate_inner_face = plate_y_max if side == "LEFT" else plate_y_min
        direction = Vector((0.0, 1.0, 0.0)) if side == "LEFT" else Vector((0.0, -1.0, 0.0))
        tree = wheel_trees[(robot, wheel)]
        interface_nuts = sorted(nut_groups[key], key=lambda obj: int(obj.get("reference_candidate_index", 0)))
        by_interface[key] = interface_nuts
        for nut in interface_nuts:
            y_min, y_max = y_extents_mm(nut)
            nut_contact_face = y_min if side == "LEFT" else y_max
            deviation = abs(nut_contact_face - plate_inner_face)
            contact_deviations.append(deviation)
            thickness = y_max - y_min
            thickness_values.append(thickness)
            site_x = float(nut["reference_centre_x_mm"])
            site_z = float(nut["reference_centre_z_mm"])
            max_radius = max(
                math.hypot(float(vertex.co.x) - site_x / 1000.0,
                           float(vertex.co.z) - site_z / 1000.0) * 1000.0
                for vertex in nut.data.vertices
            )
            outer_radii.append(max_radius)
            topology = topology_metrics(nut)
            topology_rows.append({"object": nut.name, **topology})

            start_y = y_min - 0.2 if side == "LEFT" else y_max + 0.2
            ray_details = []
            for radius in BORE_WALL_RADII_MM:
                origin = Vector(((site_x + radius) / 1000.0, start_y / 1000.0, site_z / 1000.0))
                hit, _location, _normal, _face = nut.ray_cast(
                    origin, direction, distance=RAY_DISTANCE_M
                )
                if radius == 0.0:
                    bore_centre_rays += 1
                    bore_centre_clear += int(not hit)
                elif radius == 1.75:
                    bore_clear_radius_rays += 1
                    bore_clear_radius_clear += int(not hit)
                else:
                    bore_wall_rays += 1
                    bore_wall_hits += int(hit)
                if (radius <= 1.75 and hit) or (radius > 1.75 and not hit):
                    bore_failures.append({"nut": nut.name, "radius_mm": radius, "unexpected_hit": bool(hit)})
                ray_details.append({"radius_mm": radius, "clear": not hit, "wall_hit": bool(hit)})

            nut_tree = world_bvh(nut)
            overlap = nut_tree.overlap(tree)
            if overlap:
                internal_collision_pairs.append({
                    "nut": nut.name,
                    "wheel": f"{robot}/{wheel}",
                    "surface_intersection_pairs": len(overlap),
                })

            nut_rows.append({
                "name": nut.name,
                "robot_end": robot,
                "wheel_position": wheel,
                "face_side": side,
                "candidate_index": int(nut["reference_candidate_index"]),
                "contact_plane_deviation_mm": deviation,
                "thickness_mm": thickness,
                "maximum_circumradius_mm": max_radius,
                "topology": topology,
                "bore_ray_samples": ray_details,
                "internal_surface_intersection_pairs": len(overlap),
            })

    # Check for nut-envelope mutual overlap within each nine-site face.
    for key, group in by_interface.items():
        for index, first in enumerate(group):
            first_tree = world_bvh(first)
            first_bounds = world_bounds(first)
            for second in group[index + 1:]:
                if aabb_gaps(first_bounds, world_bounds(second))[0]:
                    pairwise_nut_candidates += 1
                    pairs = first_tree.overlap(world_bvh(second))
                    if pairs:
                        pairwise_nut_intersections.append({
                            "first": first.name,
                            "second": second.name,
                            "surface_intersection_pairs": len(pairs),
                        })

    # Confirm that the raised-pivot arm animation remains compatible with the added inboard envelopes.
    raised_collection = bpy.data.collections.get(RAISED_COLLECTION)
    legacy_collection = bpy.data.collections.get(LEGACY_COLLECTION)
    if raised_collection is None or legacy_collection is None:
        raise RuntimeError("Raised-pivot or legacy arm collection missing")
    raised_meshes = [obj for obj in raised_collection.objects if obj.type == "MESH"]
    raised_datums = [obj for obj in raised_collection.objects if obj.type == "EMPTY"]
    legacy_meshes = [obj for obj in legacy_collection.objects if obj.type == "MESH"]
    if len(raised_meshes) != 32 or len(raised_datums) != 8 or len(legacy_meshes) != 24:
        raise RuntimeError("Unexpected raised/legacy arm inventory")
    animated_count = sum(1 for obj in raised_meshes + raised_datums if obj.animation_data and obj.animation_data.action)
    if animated_count != 40:
        raise RuntimeError(f"Expected 40 animated raised-path objects, got {animated_count}")
    arm_bounds_by_name = {}
    nut_bounds = {obj.name: world_bounds(obj) for obj in nuts}
    dynamic_candidates = []
    dynamic_candidate_total = 0
    minimum_dynamic_clearance = math.inf
    minimum_dynamic_pair = None
    for frame in range(1, EXPECTED_FRAMES + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for arm in raised_meshes:
            arm_box = world_bounds(arm, depsgraph)
            for nut in nuts:
                overlap, gap = aabb_gaps(arm_box, nut_bounds[nut.name])
                if overlap:
                    dynamic_candidate_total += 1
                    if len(dynamic_candidates) < 250:
                        dynamic_candidates.append({
                            "frame": frame,
                            "arm": arm.name,
                            "nut_envelope": nut.name,
                        })
                elif gap < minimum_dynamic_clearance:
                    minimum_dynamic_clearance = gap
                    minimum_dynamic_pair = {
                        "frame": frame,
                        "arm": arm.name,
                        "nut_envelope": nut.name,
                        "aabb_clearance_mm": gap * 1000.0,
                    }
    scene.frame_set(1)
    bpy.context.view_layer.update()

    topology_pass = all(row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0 for row in topology_rows)
    contact_pass = max(contact_deviations) <= 1e-5
    thickness_pass = all(abs(value - THICKNESS_MM) <= 1e-5 for value in thickness_values)
    circumradius_pass = all(value <= 3.5 + 1e-5 for value in outer_radii)
    bore_pass = (
        bore_centre_rays == EXPECTED_NUTS and bore_centre_clear == EXPECTED_NUTS
        and bore_clear_radius_rays == EXPECTED_NUTS and bore_clear_radius_clear == EXPECTED_NUTS
        and bore_wall_rays == EXPECTED_NUTS and bore_wall_hits == EXPECTED_NUTS
        and not bore_failures
    )
    internal_collision_pass = not internal_collision_pairs
    nut_pair_pass = not pairwise_nut_intersections
    dynamic_pass = dynamic_candidate_total == 0
    all_pass = all((
        len(nuts) == EXPECTED_NUTS,
        topology_pass, contact_pass, thickness_pass, circumradius_pass, bore_pass,
        internal_collision_pass, nut_pair_pass, dynamic_pass,
    ))

    # Cross-check the two separate geometric screens used to choose this envelope.
    seat_data = json.loads(SEAT_REPORT.read_text(encoding="utf-8"))
    seat_7mm = next(row for row in seat_data["aggregate_scenarios"] if row["illustrative_outer_diameter_mm"] == 7.0)
    clearance_data = json.loads(CLEARANCE_REPORT.read_text(encoding="utf-8"))
    clearance_7x25 = next(
        row for row in clearance_data["aggregate_scenarios"]
        if row["illustrative_outer_envelope_diameter_mm"] == 7.0
        and row["illustrative_axial_thickness_mm"] == 2.5
    )

    report = {
        "audit": "compact_v2_mecanum_inboard_nut_envelope_candidate_v1_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_INBOARD_NUT_ENVELOPES_GEOMETRY_ONLY" if all_pass else "INBOARD_NUT_ENVELOPE_CANDIDATE_REQUIRES_GEOMETRY_REVIEW",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {
            "nut_envelopes": len(nuts),
            "side_plates": len(plates),
            "interfaces": len(nut_groups),
            "nut_envelopes_per_interface": EXPECTED_NUTS_PER_INTERFACE,
            "bore_centre_rays_clear": bore_centre_clear,
            "bore_clear_radius_rays_clear": bore_clear_radius_clear,
            "bore_wall_rays_hit": bore_wall_hits,
            "internal_wheel_groups_checked": len(wheel_trees),
            "internal_surface_intersection_nut_pairs": len(internal_collision_pairs),
            "pairwise_nut_aabb_candidate_pairs": pairwise_nut_candidates,
            "pairwise_nut_surface_intersections": len(pairwise_nut_intersections),
            "raised_arm_meshes": len(raised_meshes),
            "raised_pivot_datums": len(raised_datums),
            "animated_raised_path_objects": animated_count,
            "legacy_hidden_arm_meshes": len(legacy_meshes),
            "raised_arm_nut_aabb_candidate_pairs": dynamic_candidate_total,
            "raised_arm_frames_checked": EXPECTED_FRAMES,
        },
        "dimensions": {
            "outer_circumdiameter_mm": OUTER_DIAMETER_MM,
            "across_flats_mm": OUTER_DIAMETER_MM * math.cos(math.pi / 6.0),
            "central_bore_diameter_mm": BORE_DIAMETER_MM,
            "axial_thickness_mm": THICKNESS_MM,
        },
        "topology": {
            "all_watertight": topology_pass,
            "all_single_component": all(row["connected_components"] == 1 for row in topology_rows),
            "minimum_signed_volume_mm3": min(row["signed_volume_mm3"] for row in topology_rows),
            "maximum_signed_volume_mm3": max(row["signed_volume_mm3"] for row in topology_rows),
        },
        "seat_support_cross_check": {
            "seven_mm_seats_with_full_sampled_support": seat_7mm["candidate_sites_with_full_sampled_annular_seat"],
            "seven_mm_interfaces_with_all_nine_seats": seat_7mm["interfaces_with_all_nine_seats"],
            "minimum_seat_supported_area_mm2": seat_7mm["minimum_supported_area_mm2"],
            "minimum_seat_supported_fraction": seat_7mm["minimum_supported_fraction"],
        },
        "internal_clearance_cross_check": {
            "seven_by_two_point_five_sites_clear": clearance_7x25["candidate_sites_with_clear_envelope"],
            "seven_by_two_point_five_interfaces_with_all_nine_clear": clearance_7x25["interfaces_with_all_nine_clear"],
            "minimum_first_obstacle_distance_mm": clearance_7x25["minimum_first_obstacle_distance_mm"],
            "required_free_depth_with_safety_gap_mm": clearance_7x25["required_free_axial_depth_including_safety_gap_mm"],
        },
        "interfaces": {
            "maximum_nut_to_plate_contact_plane_deviation_mm": max(contact_deviations),
            "minimum_nut_thickness_mm": min(thickness_values),
            "maximum_nut_thickness_mm": max(thickness_values),
            "maximum_nut_circumradius_mm": max(outer_radii),
        },
        "collision_screen": {
            "method": "world-space BVHTree surface overlaps against combined 55-mesh internal wheel BVHs; pairwise nut AABB/BVH; raised-arm 181-frame AABB sweep",
            "nut_to_internal_component_intersection_pairs": internal_collision_pairs,
            "nut_to_nut_aabb_candidates": pairwise_nut_candidates,
            "nut_to_nut_surface_intersections": pairwise_nut_intersections,
            "raised_arm_nut_aabb_candidate_pairs": dynamic_candidate_total,
            "raised_arm_candidate_samples": dynamic_candidates,
            "minimum_raised_arm_to_nut_aabb_clearance_mm": minimum_dynamic_clearance * 1000.0 if math.isfinite(minimum_dynamic_clearance) else None,
            "minimum_raised_arm_to_nut_pair": minimum_dynamic_pair,
            "legacy_low_pivot_references_hidden": True,
        },
        "checks": {
            "144_nut_envelopes_present": len(nuts) == EXPECTED_NUTS,
            "all_nuts_watertight_and_single_component": topology_pass,
            "all_nuts_coincident_with_inboard_plate_faces": contact_pass,
            "all_nuts_have_25mm_thickness": thickness_pass,
            "all_nuts_within_7mm_circumdiameter": circumradius_pass,
            "all_central_bores_open_with_material_wall": bore_pass,
            "no_intersections_with_internal_wheel_components": internal_collision_pass,
            "no_nut_to_nut_intersections": nut_pair_pass,
            "raised_pivot_arm_181_frame_sweep_clear": dynamic_pass,
            "seat_support_cross_check_pass": seat_7mm["candidate_sites_with_full_sampled_annular_seat"] == 144,
            "internal_clearance_cross_check_pass": clearance_7x25["candidate_sites_with_clear_envelope"] == 144,
        },
        "limitations": [
            "The objects are abstract hexagonal retention envelopes, not standard or selected nuts.",
            "The central bore is an unthreaded 3.6 mm geometric opening; no thread engagement, thread form or bolt is modelled.",
            "The 181-frame arm check is AABB-only and does not include tolerances, deformation or loaded motion.",
            "The inboard face support and internal clearance references are raster and ray sample screens, not continuous contact or tolerance proofs.",
            "No material, wrench socket, tightening access, preload, torque, contact pressure, fatigue or joint capacity is validated.",
            "No bearing, axle-pin axial retention or physical arm-lift hardware is selected.",
            "Structural release, loaded motion and manufacturing release remain unauthorized.",
        ],
        "authorizations": {
            "fastener_standard_selected": False,
            "thread_defined": False,
            "material_selected": False,
            "joint_capacity_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
        "nut_details": nut_rows,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "dimensions": report["dimensions"],
        "topology": report["topology"],
        "seat_support_cross_check": report["seat_support_cross_check"],
        "internal_clearance_cross_check": report["internal_clearance_cross_check"],
        "interfaces": report["interfaces"],
        "collision_screen": {
            "nut_internal_intersections": len(internal_collision_pairs),
            "nut_pair_intersections": len(pairwise_nut_intersections),
            "raised_arm_dynamic_candidates": dynamic_candidate_total,
            "minimum_raised_arm_to_nut_aabb_clearance_mm": report["collision_screen"]["minimum_raised_arm_to_nut_aabb_clearance_mm"],
        },
        "checks": report["checks"],
    }, indent=2))
    if not all_pass:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
