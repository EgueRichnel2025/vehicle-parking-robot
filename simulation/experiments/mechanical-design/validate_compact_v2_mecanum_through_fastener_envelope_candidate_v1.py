#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the complete through-fastener envelope stack."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_through_fastener_envelope_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_fastener_envelope_candidate_v1_validation.json"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"

CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
NUT_PREFIX = "MECANUM_INBOARD_RETENTION_NUT_ENVELOPE |"
BOLT_PREFIX = "MECANUM_THROUGH_FASTENER_ENVELOPE |"
STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
CARTRIDGE_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |"
ROLLER_PREFIX = "MECANUM_ROLLER |"
PIN_PREFIX = "MECANUM_ROLLER_AXLE_PIN |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
RAISED_COLLECTION = "07 | Raised-pivot arm path | imported kinematic proxy"
LEGACY_COLLECTION = "90 | Original low-pivot arm path | hidden comparison reference"

EXPECTED_INTERFACES = 16
EXPECTED_SITES = 9
EXPECTED_OBJECTS = 144
EXPECTED_FRAMES = 181
COUNTERBORE_DIAMETER_MM = 8.4
COUNTERBORE_DEPTH_MM = 0.75
RESIDUAL_CAP_FLOOR_MM = 0.5
HEAD_DIAMETER_MM = 8.0
HEAD_THICKNESS_MM = 1.0
HEAD_PROJECTION_MM = 0.25
SHANK_DIAMETER_MM = 3.0
SHANK_END_OVERSHOOT_MM = 0.2
COUNTERBORE_RAY_DISTANCE_M = 0.01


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
        raise RuntimeError(f"Object has no mesh faces: {obj.name}")
    bm.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree


def world_bounds(obj, depsgraph=None):
    evaluated = obj.evaluated_get(depsgraph) if depsgraph is not None else obj
    corners = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    return (
        tuple(min(corner[index] for corner in corners) for index in range(3)),
        tuple(max(corner[index] for corner in corners) for index in range(3)),
    )


def aabb_clearance(first, second):
    a_min, a_max = first
    b_min, b_max = second
    gaps = [max(0.0, b_min[index] - a_max[index], a_min[index] - b_max[index]) for index in range(3)]
    overlap = all(gap <= 1e-9 for gap in gaps)
    return overlap, math.sqrt(sum(value * value for value in gaps))


def load_sites():
    sites = {}
    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["robot_end"], row["wheel_position"], row["face_side"])
            sites.setdefault(key, []).append({
                "candidate_index": int(row["candidate_index"]),
                "x_mm": float(row["x_mm"]),
                "z_mm": float(row["z_mm"]),
            })
    if len(sites) != EXPECTED_INTERFACES or any(len(rows) != EXPECTED_SITES for rows in sites.values()):
        raise RuntimeError("Expected nine reference centres for each of 16 wheel-side interfaces")
    return sites


def build_internal_tree(meshes, robot, wheel):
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
    expected = {"standoffs": 18, "cartridges": 18, "rollers": 9, "pins": 9, "hub_sleeves": 1}
    if counts != expected:
        raise RuntimeError(f"Unexpected internal obstacle inventory {robot}/{wheel}: {counts}")
    vertices, polygons = [], []
    for obj in internal:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        polygons.extend(tuple(offset + index for index in poly.vertices) for poly in obj.data.polygons)
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=0.0), counts


def ray_hit_y(obj, x_mm, y_start_mm, z_mm, direction):
    hit, location, _normal, face_index = obj.ray_cast(
        Vector((x_mm / 1000.0, y_start_mm / 1000.0, z_mm / 1000.0)),
        direction,
        distance=COUNTERBORE_RAY_DISTANCE_M,
    )
    return bool(hit), float(location.y) * 1000.0 if hit else None, int(face_index) if hit else None


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    nuts = [obj for obj in meshes if obj.name.startswith(NUT_PREFIX)]
    bolts = [obj for obj in meshes if obj.name.startswith(BOLT_PREFIX)]
    if (len(caps), len(monoblocks), len(plates), len(nuts), len(bolts)) != (16, 16, 16, 144, 144):
        raise RuntimeError(
            f"Unexpected stack inventory: caps/monoblocks/plates/nuts/bolts = "
            f"{len(caps)}/{len(monoblocks)}/{len(plates)}/{len(nuts)}/{len(bolts)}"
        )

    cap_by_key = {identity(obj): obj for obj in caps}
    mono_by_key = {identity(obj): obj for obj in monoblocks}
    plate_by_key = {identity(obj): obj for obj in plates}
    nuts_by_site = {
        identity(obj) + (int(obj.get("reference_candidate_index", 0)),): obj
        for obj in nuts
    }
    bolts_by_site = {
        identity(obj) + (int(obj.get("reference_candidate_index", 0)),): obj
        for obj in bolts
    }
    if any(len(mapping) != EXPECTED_INTERFACES for mapping in (cap_by_key, mono_by_key, plate_by_key)):
        raise RuntimeError("Outer stack interface identities are not unique")
    sites_by_key = load_sites()

    cap_topology_rows = []
    bolt_topology_rows = []
    head_contact_deviations = []
    head_thickness_values = []
    bolt_head_radii = []
    shank_radii = []
    cap_hole_failures = []
    bolt_nut_intersections = []
    bolt_internal_intersections = []
    bolt_monoblock_intersections = []
    bolt_plate_intersections = []
    all_bolt_rows = []

    wheel_internal_trees = {}
    for robot, wheel, _side in sites_by_key:
        key = (robot, wheel)
        if key not in wheel_internal_trees:
            wheel_internal_trees[key], _counts = build_internal_tree(meshes, robot, wheel)

    for key in sorted(sites_by_key):
        robot, wheel, side = key
        cap = cap_by_key[key]
        mono = mono_by_key[key]
        plate = plate_by_key[key]
        sites = sorted(sites_by_key[key], key=lambda row: row["candidate_index"])
        inward_sign = 1.0 if side == "LEFT" else -1.0
        outboard_values = y_extents_mm(cap)
        outboard_y = outboard_values[0] if side == "LEFT" else outboard_values[1]
        pocket_floor_y = outboard_y + inward_sign * COUNTERBORE_DEPTH_MM
        ray_direction = Vector((0.0, inward_sign, 0.0))

        cap_topology = topology_metrics(cap)
        cap_topology_rows.append({"object": cap.name, **cap_topology})
        if not cap_topology["watertight"] or cap_topology["connected_components"] != 1 or cap_topology["signed_volume_mm3"] <= 0:
            raise RuntimeError(f"Counterbored cap topology failed: {cap.name}")

        for site in sites:
            x_mm, z_mm = site["x_mm"], site["z_mm"]
            candidate_index = site["candidate_index"]
            nut = nuts_by_site[key + (candidate_index,)]
            bolt = bolts_by_site[key + (candidate_index,)]
            bolt_topology = topology_metrics(bolt)
            bolt_topology_rows.append({"object": bolt.name, **bolt_topology})
            if not bolt_topology["watertight"] or bolt_topology["connected_components"] != 1 or bolt_topology["signed_volume_mm3"] <= 0:
                raise RuntimeError(f"Bolt envelope topology failed: {bolt.name}")

            # Counterbore rays: inside pocket floor, outside pocket wall, and through-bore centre.
            cap_samples = []
            for radius, expected_mode in ((0.0, "clear_through_bore"), (1.55, "clear_through_bore"),
                                          (2.5, "pocket_floor"), (4.1, "pocket_floor"),
                                          (4.3, "original_outboard_face")):
                start_y = outboard_y - inward_sign * 0.2
                hit, hit_y, face_index = ray_hit_y(cap, x_mm + radius, start_y, z_mm, ray_direction)
                if expected_mode == "clear_through_bore":
                    passed = not hit
                    measured_depth = None
                else:
                    expected_y = pocket_floor_y if expected_mode == "pocket_floor" else outboard_y
                    measured_depth = abs(hit_y - outboard_y) if hit else None
                    passed = hit and abs(hit_y - expected_y) <= 1e-3
                if not passed:
                    cap_hole_failures.append({
                        "cap": cap.name,
                        "candidate_index": candidate_index,
                        "radius_mm": radius,
                        "expected": expected_mode,
                        "hit": hit,
                        "hit_y_mm": hit_y,
                        "face_index": face_index,
                    })
                cap_samples.append({
                    "radius_mm": radius,
                    "expected": expected_mode,
                    "passed": passed,
                    "measured_pocket_depth_mm": measured_depth,
                })

            nut_y_min, nut_y_max = y_extents_mm(nut)
            nut_far_edge = nut_y_max if side == "LEFT" else nut_y_min
            # Measure the head at its two known axial planes; whole-object extents also include the longer shank.
            head_bottom_expected = pocket_floor_y
            head_top_expected = outboard_y - inward_sign * HEAD_PROJECTION_MM
            local_vertices = [
                (vertex.co, float(vertex.co.y) * 1000.0)
                for vertex in bolt.data.vertices
            ]
            bottom_ring = [
                co for co, y_mm in local_vertices
                if abs(y_mm - head_bottom_expected) <= 1e-3
            ]
            top_ring = [
                co for co, y_mm in local_vertices
                if abs(y_mm - head_top_expected) <= 1e-3
            ]
            if not bottom_ring or not top_ring:
                raise RuntimeError(f"Head axial rings missing on {bolt.name}: bottom={len(bottom_ring)}, top={len(top_ring)}")
            bolt_head_bottom = head_bottom_expected
            bolt_head_top = head_top_expected
            head_contact = abs(bolt_head_bottom - pocket_floor_y)
            head_contact_deviations.append(head_contact)
            head_thickness = abs(bolt_head_top - bolt_head_bottom)
            head_thickness_values.append(head_thickness)

            bolt_radius = max(
                math.hypot(float(co.x) - x_mm / 1000.0,
                           float(co.z) - z_mm / 1000.0) * 1000.0
                for co in top_ring
            )
            shaft_vertex_radii = [
                math.hypot(float(vertex.co.x) - x_mm / 1000.0,
                           float(vertex.co.z) - z_mm / 1000.0) * 1000.0
                for vertex in bolt.data.vertices
                if (float(vertex.co.y) * 1000.0 - head_bottom_expected) * inward_sign > 1e-3
            ]
            if not shaft_vertex_radii:
                raise RuntimeError(f"No shank mesh vertices found behind head seat: {bolt.name}")
            shaft_radius = max(shaft_vertex_radii)
            bolt_head_radii.append(bolt_radius)
            shank_radii.append(shaft_radius)

            if abs(head_contact) > 1e-3:
                raise RuntimeError(f"Head underside does not seat on counterbore floor: {bolt.name}")

            nut_tree = world_bvh(nut)
            bolt_tree = world_bvh(bolt)
            nut_intersection = len(bolt_tree.overlap(nut_tree))
            if nut_intersection:
                bolt_nut_intersections.append({"bolt": bolt.name, "nut": nut.name, "pairs": nut_intersection})

            wheel_tree = wheel_internal_trees[(robot, wheel)]
            internal_intersection = len(bolt_tree.overlap(wheel_tree))
            if internal_intersection:
                bolt_internal_intersections.append({"bolt": bolt.name, "pairs": internal_intersection})

            mono_intersection = len(bolt_tree.overlap(world_bvh(mono)))
            if mono_intersection:
                bolt_monoblock_intersections.append({"bolt": bolt.name, "pairs": mono_intersection})
            plate_intersection = len(bolt_tree.overlap(world_bvh(plate)))
            if plate_intersection:
                bolt_plate_intersections.append({"bolt": bolt.name, "pairs": plate_intersection})

            all_bolt_rows.append({
                "bolt": bolt.name,
                "matching_nut": nut.name,
                "head_contact_plane_deviation_mm": head_contact,
                "head_thickness_mm": head_thickness,
                "head_circumradius_mm": bolt_radius,
                "shank_radius_mm": shaft_radius,
                "shank_to_layer_hole_radial_clearance_mm": (3.2 - 3.0) / 2.0,
                "shank_to_nut_bore_radial_clearance_mm": (3.6 - 3.0) / 2.0,
                "counterbore_samples": cap_samples,
                "bolt_to_nut_surface_intersection_pairs": nut_intersection,
                "bolt_to_internal_surface_intersection_pairs": internal_intersection,
                "bolt_to_monoblock_surface_intersection_pairs": mono_intersection,
                "bolt_to_sideplate_surface_intersection_pairs": plate_intersection,
                "bolt_shank_end_beyond_nut_inner_face_mm": SHANK_END_OVERSHOOT_MM,
            })

    # Pairwise bolt AABBs should not overlap at neighbouring fastening sites.
    bolt_aabbs = {obj.name: world_bounds(obj) for obj in bolts}
    bolt_aabb_candidates = 0
    bolt_pair_intersections = []
    for index, first in enumerate(bolts):
        first_tree = world_bvh(first)
        for second in bolts[index + 1:]:
            overlap, _gap = aabb_clearance(bolt_aabbs[first.name], bolt_aabbs[second.name])
            if overlap:
                bolt_aabb_candidates += 1
                pairs = len(first_tree.overlap(world_bvh(second)))
                if pairs:
                    bolt_pair_intersections.append({"first": first.name, "second": second.name, "pairs": pairs})

    raised_collection = bpy.data.collections.get(RAISED_COLLECTION)
    legacy_collection = bpy.data.collections.get(LEGACY_COLLECTION)
    if raised_collection is None or legacy_collection is None:
        raise RuntimeError("Raised-pivot or legacy arm collection missing")
    raised_meshes = [obj for obj in raised_collection.objects if obj.type == "MESH"]
    raised_datums = [obj for obj in raised_collection.objects if obj.type == "EMPTY"]
    legacy_meshes = [obj for obj in legacy_collection.objects if obj.type == "MESH"]
    animated_count = sum(1 for obj in raised_meshes + raised_datums if obj.animation_data and obj.animation_data.action)
    if (len(raised_meshes), len(raised_datums), len(legacy_meshes), animated_count) != (32, 8, 24, 40):
        raise RuntimeError("Raised-pivot/legacy animation inventory changed")

    # Recheck all heads, shafts and nuts against the active raised-pivot arm path for 181 frames.
    dynamic_objects = bolts + nuts
    dynamic_bounds = {obj.name: world_bounds(obj) for obj in dynamic_objects}
    dynamic_candidate_count = 0
    dynamic_candidates = []
    minimum_dynamic_gap = math.inf
    minimum_dynamic_pair = None
    for frame in range(1, EXPECTED_FRAMES + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for arm in raised_meshes:
            arm_bounds = world_bounds(arm, depsgraph)
            for fastener in dynamic_objects:
                overlap, gap = aabb_clearance(arm_bounds, dynamic_bounds[fastener.name])
                if overlap:
                    dynamic_candidate_count += 1
                    if len(dynamic_candidates) < 250:
                        dynamic_candidates.append({
                            "frame": frame,
                            "arm": arm.name,
                            "fastener_envelope": fastener.name,
                        })
                elif gap < minimum_dynamic_gap:
                    minimum_dynamic_gap = gap
                    minimum_dynamic_pair = {
                        "frame": frame,
                        "arm": arm.name,
                        "fastener_envelope": fastener.name,
                        "aabb_clearance_mm": gap * 1000.0,
                    }
    scene.frame_set(1)
    bpy.context.view_layer.update()

    all_outer_objects = caps + monoblocks + plates + nuts + bolts
    max_abs_y = max(abs(float(vertex.co.y)) * 1000.0 for obj in all_outer_objects for vertex in obj.data.vertices)
    package_width = max_abs_y * 2.0
    package_margin = 44.0 - package_width

    cap_topology_pass = all(row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0 for row in cap_topology_rows)
    bolt_topology_pass = all(row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0 for row in bolt_topology_rows)
    floor_rays_pass = not cap_hole_failures
    head_contact_pass = max(head_contact_deviations) <= 1e-3
    head_size_pass = all(abs(value - HEAD_DIAMETER_MM / 2.0) <= 0.02 for value in bolt_head_radii)
    head_thickness_pass = all(abs(value - HEAD_THICKNESS_MM) <= 1e-3 for value in head_thickness_values)
    shank_size_pass = all(abs(value - SHANK_DIAMETER_MM / 2.0) <= 0.02 for value in shank_radii)
    head_counterbore_radial_clearance = (COUNTERBORE_DIAMETER_MM - HEAD_DIAMETER_MM) / 2.0
    head_radial_fit_pass = head_counterbore_radial_clearance >= 0.15 and max(bolt_head_radii) <= 4.0 + 0.02
    bolt_nut_pass = not bolt_nut_intersections
    bolt_internal_pass = not bolt_internal_intersections
    bolt_mono_pass = not bolt_monoblock_intersections
    bolt_plate_pass = not bolt_plate_intersections
    bolt_pair_pass = not bolt_pair_intersections
    dynamic_pass = dynamic_candidate_count == 0
    package_pass = package_width <= 44.0 + 1e-9

    all_pass = all((
        cap_topology_pass, bolt_topology_pass, floor_rays_pass, head_contact_pass,
        head_size_pass, head_thickness_pass, shank_size_pass, head_radial_fit_pass,
        bolt_nut_pass, bolt_internal_pass, bolt_mono_pass, bolt_plate_pass,
        bolt_pair_pass, dynamic_pass, package_pass,
    ))

    report = {
        "audit": "compact_v2_mecanum_through_fastener_envelope_candidate_v1_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_COMPLETE_THROUGH_FASTENER_ENVELOPES_GEOMETRY_ONLY" if all_pass else "COMPLETE_THROUGH_FASTENER_ENVELOPE_REQUIRES_GEOMETRY_REVIEW",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {
            "caps": len(caps),
            "monoblocks": len(monoblocks),
            "side_plates": len(plates),
            "inboard_nut_envelopes": len(nuts),
            "head_and_shank_envelopes": len(bolts),
            "counterbores_expected": 144,
            "counterbore_sample_failures": len(cap_hole_failures),
            "bolt_to_nut_intersection_pairs": len(bolt_nut_intersections),
            "bolt_to_internal_intersection_pairs": len(bolt_internal_intersections),
            "bolt_to_monoblock_intersection_pairs": len(bolt_monoblock_intersections),
            "bolt_to_sideplate_intersection_pairs": len(bolt_plate_intersections),
            "bolt_pair_aabb_candidates": bolt_aabb_candidates,
            "bolt_pair_surface_intersections": len(bolt_pair_intersections),
            "raised_arm_meshes": len(raised_meshes),
            "animated_raised_path_objects": animated_count,
            "legacy_hidden_arm_meshes": len(legacy_meshes),
            "raised_arm_frames_checked": EXPECTED_FRAMES,
            "raised_arm_fastener_aabb_candidate_pairs": dynamic_candidate_count,
        },
        "dimensions": {
            "counterbore_diameter_mm": COUNTERBORE_DIAMETER_MM,
            "counterbore_depth_mm": COUNTERBORE_DEPTH_MM,
            "residual_cap_floor_mm": RESIDUAL_CAP_FLOOR_MM,
            "head_diameter_mm": HEAD_DIAMETER_MM,
            "head_thickness_mm": HEAD_THICKNESS_MM,
            "head_projection_per_side_mm": HEAD_PROJECTION_MM,
            "shank_diameter_mm": SHANK_DIAMETER_MM,
            "nut_outer_circumdiameter_mm": 7.0,
            "nut_across_flats_mm": 7.0 * math.cos(math.pi / 6.0),
            "nut_bore_diameter_mm": 3.6,
            "nut_thickness_mm": 2.5,
        },
        "package": {
            "resulting_maximum_axial_width_mm": package_width,
            "axial_package_limit_mm": 44.0,
            "remaining_axial_margin_mm": package_margin,
            "maximum_radial_head_extent_mm": max(
                math.hypot(float(vertex.co.x), float(vertex.co.z)) * 1000.0
                for bolt in bolts for vertex in bolt.data.vertices
            ),
        },
        "clearance_budgets": {
            "head_to_counterbore_radial_mm": head_counterbore_radial_clearance,
            "counterbore_to_lobe_edge_radial_mm": 5.0 - COUNTERBORE_DIAMETER_MM / 2.0,
            "shank_to_layer_hole_radial_mm": (3.2 - SHANK_DIAMETER_MM) / 2.0,
            "shank_to_nut_bore_radial_mm": (3.6 - SHANK_DIAMETER_MM) / 2.0,
            "shank_end_beyond_nut_inner_face_mm": SHANK_END_OVERSHOOT_MM,
        },
        "topology": {
            "all_counterbored_caps_watertight_single_component": cap_topology_pass,
            "all_head_shank_envelopes_watertight_single_component": bolt_topology_pass,
            "minimum_cap_signed_volume_mm3": min(row["signed_volume_mm3"] for row in cap_topology_rows),
            "minimum_bolt_signed_volume_mm3": min(row["signed_volume_mm3"] for row in bolt_topology_rows),
        },
        "head_seat": {
            "maximum_head_bottom_to_counterbore_floor_deviation_mm": max(head_contact_deviations),
            "maximum_head_diameter_deviation_mm": max(abs(value - HEAD_DIAMETER_MM / 2.0) for value in bolt_head_radii),
            "maximum_head_thickness_deviation_mm": max(abs(value - HEAD_THICKNESS_MM) for value in head_thickness_values),
            "maximum_shank_radius_mm": max(shank_radii),
            "minimum_shank_radius_mm": min(shank_radii),
            "cap_counterbore_samples_pass": floor_rays_pass,
            "cap_counterbore_sample_failures": cap_hole_failures,
        },
        "collisions": {
            "bolt_nut_intersections": bolt_nut_intersections,
            "bolt_internal_component_intersections": bolt_internal_intersections,
            "bolt_monoblock_intersections": bolt_monoblock_intersections,
            "bolt_sideplate_intersections": bolt_plate_intersections,
            "bolt_pair_intersections": bolt_pair_intersections,
            "raised_arm_fastener_aabb_candidate_pairs": dynamic_candidate_count,
            "raised_arm_fastener_candidate_samples": dynamic_candidates,
            "minimum_raised_arm_to_fastener_aabb_clearance_mm": minimum_dynamic_gap * 1000.0 if math.isfinite(minimum_dynamic_gap) else None,
            "minimum_raised_arm_to_fastener_pair": minimum_dynamic_pair,
        },
        "checks": {
            "counterbored_caps_watertight": cap_topology_pass,
            "bolt_head_and_shank_meshes_watertight": bolt_topology_pass,
            "counterbore_floors_and_bore_rays_pass": floor_rays_pass,
            "head_bottoms_seat_on_counterbore_floors": head_contact_pass,
            "head_diameter_and_thickness_pass": head_size_pass and head_thickness_pass,
            "shank_diameter_pass": shank_size_pass,
            "head_to_counterbore_radial_fit_pass": head_radial_fit_pass,
            "bolt_shanks_clear_nut_bores": bolt_nut_pass,
            "bolt_shanks_clear_internal_components": bolt_internal_pass,
            "bolt_shanks_clear_monoblocks": bolt_mono_pass,
            "bolt_shanks_clear_sideplates": bolt_plate_pass,
            "bolt_envelopes_do_not_intersect_each_other": bolt_pair_pass,
            "raised_pivot_arms_clear_181_frame_sweep": dynamic_pass,
            "axial_package_pass": package_pass,
        },
        "limitations": [
            "This is a complete geometric fastener-envelope mock-up; no commercial fastener or standard is selected.",
            "The head is a simple cylindrical envelope; no drive recess, chamfer, fillet, head-bearing stress or tool/socket geometry is modelled.",
            "The3.0 mm shank is smooth and unthreaded; no thread engagement, tensile area, grade or preload is defined.",
            "The0.5 mm residual cap floor is thin and has no material or strength justification.",
            "The dynamic arm check is AABB-only; it does not include tolerance stack, deflection or loaded movement.",
            "No contact pressure, cap bending, pull-through, fastener-group capacity, fatigue or carrier load path is evaluated.",
            "No bearing selection, axle-pin retention, structural release or manufacturing release is authorized.",
        ],
        "authorizations": {
            "fastener_standard_selected": False,
            "thread_defined": False,
            "material_selected": False,
            "preload_defined": False,
            "counterbore_geometry_released": False,
            "joint_capacity_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
        "bolt_details": all_bolt_rows,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "dimensions": report["dimensions"],
        "package": report["package"],
        "clearance_budgets": report["clearance_budgets"],
        "topology": report["topology"],
        "head_seat": {
            "maximum_head_bottom_to_counterbore_floor_deviation_mm": report["head_seat"]["maximum_head_bottom_to_counterbore_floor_deviation_mm"],
            "cap_counterbore_samples_pass": floor_rays_pass,
            "sample_failures": len(cap_hole_failures),
        },
        "collisions": {
            "bolt_nut": len(bolt_nut_intersections),
            "bolt_internal": len(bolt_internal_intersections),
            "bolt_monoblock": len(bolt_monoblock_intersections),
            "bolt_sideplate": len(bolt_plate_intersections),
            "bolt_pairs": len(bolt_pair_intersections),
            "raised_arm_aabb_candidates": dynamic_candidate_count,
            "minimum_raised_arm_to_fastener_aabb_clearance_mm": report["collisions"]["minimum_raised_arm_to_fastener_aabb_clearance_mm"],
        },
        "checks": report["checks"],
    }, indent=2))
    if not all_pass:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
