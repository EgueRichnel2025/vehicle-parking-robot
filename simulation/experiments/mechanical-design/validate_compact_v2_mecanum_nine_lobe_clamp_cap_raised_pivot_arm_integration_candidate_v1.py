#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently validate the nine-lobe cap candidate with the raised-pivot arm path."""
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
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1_validation.json"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
RAISED_COLLECTION = "07 | Raised-pivot arm path | imported kinematic proxy"
LEGACY_COLLECTION = "90 | Original low-pivot arm path | hidden comparison reference"
EXPECTED_CAPS = 16
EXPECTED_HOLES_PER_CAP = 9
EXPECTED_FRAMES = 181
THICKNESS_MM = 1.25
AXIAL_PACKAGE_LIMIT_MM = 44.0


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def load_reference_sites():
    result = {}
    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["robot_end"], row["wheel_position"], row["face_side"])
            result.setdefault(key, []).append((float(row["x_mm"]), float(row["z_mm"])))
    if len(result) != 16 or any(len(sites) != 9 for sites in result.values()):
        raise RuntimeError("Reference-centre file does not contain nine centres for all 16 wheel-side groups")
    return result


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


def world_bounds(obj, depsgraph=None):
    evaluated = obj.evaluated_get(depsgraph) if depsgraph is not None else obj
    points = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    return (
        tuple(min(point[index] for point in points) for index in range(3)),
        tuple(max(point[index] for point in points) for index in range(3)),
    )


def aabb_metrics(first, second, tolerance=1e-9):
    a_min, a_max = first
    b_min, b_max = second
    gaps = []
    overlap = True
    for index in range(3):
        gap = max(0.0, b_min[index] - a_max[index], a_min[index] - b_max[index])
        gaps.append(gap)
        if a_max[index] < b_min[index] - tolerance or b_max[index] < a_min[index] - tolerance:
            overlap = False
    return overlap, math.sqrt(sum(value * value for value in gaps)), gaps


def bvh_tree_from_mesh_data(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if not bm.faces:
        bm.free()
        raise RuntimeError(f"Collision obstacle has no mesh faces: {obj.name}")
    bm.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    if len(caps) != EXPECTED_CAPS or len(monoblocks) != EXPECTED_CAPS:
        raise RuntimeError(f"Expected 16 caps/monoblocks, got {len(caps)}/{len(monoblocks)}")

    cap_by_key = {identity(obj): obj for obj in caps}
    monoblock_by_key = {identity(obj): obj for obj in monoblocks}
    if len(cap_by_key) != EXPECTED_CAPS or len(monoblock_by_key) != EXPECTED_CAPS:
        raise RuntimeError("Cap or monoblock identity keys are not unique")

    raised_collection = bpy.data.collections.get(RAISED_COLLECTION)
    legacy_collection = bpy.data.collections.get(LEGACY_COLLECTION)
    if raised_collection is None or legacy_collection is None:
        raise RuntimeError("Raised-pivot collection or hidden legacy comparison collection is missing")
    raised_meshes = [obj for obj in raised_collection.objects if obj.type == "MESH"]
    raised_datums = [obj for obj in raised_collection.objects if obj.type == "EMPTY"]
    legacy_meshes = [obj for obj in legacy_collection.objects if obj.type == "MESH"]
    if len(raised_meshes) != 32 or len(raised_datums) != 8 or len(legacy_meshes) != 24:
        raise RuntimeError(f"Unexpected arm inventory: raised mesh={len(raised_meshes)}, pivots={len(raised_datums)}, legacy={len(legacy_meshes)}")
    if any(not (obj.hide_get() and obj.hide_render) for obj in legacy_meshes):
        raise RuntimeError("Legacy low-pivot arms must remain hidden comparison-only geometry")
    animated_objects = [obj for obj in raised_meshes + raised_datums if obj.animation_data and obj.animation_data.action]
    if len(animated_objects) != 40:
        raise RuntimeError(f"Expected animation actions on all 40 raised-path objects; got {len(animated_objects)}")

    reference = load_reference_sites()
    cap_rows = []
    contact_deviations = []
    thickness_values = []
    radial_max_values = []
    hole_checks = 0
    hole_centres_clear = 0
    hole_wall_hits = 0

    for cap in sorted(caps, key=lambda obj: obj.name):
        key = identity(cap)
        monoblock = monoblock_by_key.get(key)
        if monoblock is None:
            raise RuntimeError(f"Missing matching monoblock for {cap.name}")
        side = key[2]
        cap_y = [float(vertex.co.y) * 1000.0 for vertex in cap.data.vertices]
        mono_y = [float(vertex.co.y) * 1000.0 for vertex in monoblock.data.vertices]
        cap_min_y, cap_max_y = min(cap_y), max(cap_y)
        mono_contact_y = min(mono_y) if side == "LEFT" else max(mono_y)
        cap_contact_y = cap_max_y if side == "LEFT" else cap_min_y
        contact_deviation = abs(cap_contact_y - mono_contact_y)
        thickness = cap_max_y - cap_min_y
        radial_max = max(math.hypot(float(vertex.co.x), float(vertex.co.z)) * 1000.0 for vertex in cap.data.vertices)
        contact_deviations.append(contact_deviation)
        thickness_values.append(thickness)
        radial_max_values.append(radial_max)

        topology = topology_metrics(cap)
        holes = []
        if len(reference[key]) != EXPECTED_HOLES_PER_CAP:
            raise RuntimeError(f"Expected 9 reference sites for {cap.name}")
        for index, (x_mm, z_mm) in enumerate(reference[key], 1):
            origin = Vector((x_mm / 1000.0, cap_min_y / 1000.0 - 0.0002, z_mm / 1000.0))
            wall_origin = Vector(((x_mm + 1.75) / 1000.0, cap_min_y / 1000.0 - 0.0002, z_mm / 1000.0))
            centre_hit, _, _, _ = cap.ray_cast(origin, Vector((0.0, 1.0, 0.0)))
            wall_hit, _, _, _ = cap.ray_cast(wall_origin, Vector((0.0, 1.0, 0.0)))
            hole_checks += 1
            hole_centres_clear += int(not centre_hit)
            hole_wall_hits += int(wall_hit)
            holes.append({
                "candidate_index": index,
                "centre_x_mm": x_mm,
                "centre_z_mm": z_mm,
                "centre_ray_clear": not centre_hit,
                "wall_sample_at_1_75mm_hits": wall_hit,
            })

        cap_rows.append({
            "cap": cap.name,
            "matching_monoblock": monoblock.name,
            "face_side": side,
            "topology": topology,
            "cap_thickness_mm": thickness,
            "cap_contact_plane_deviation_mm": contact_deviation,
            "maximum_radial_extent_mm": radial_max,
            "hole_checks": holes,
        })

    # Static cap-to-component collision screen: skip only the intended matching monoblock contact.
    static_obstacles = [
        obj for obj in meshes
        if not obj.name.startswith(CAP_PREFIX)
        and obj.name not in {arm.name for arm in raised_meshes}
        and obj.name not in {arm.name for arm in legacy_meshes}
        and not obj.hide_get()
    ]
    static_obstacle_bounds = {obj.name: world_bounds(obj) for obj in static_obstacles}
    static_collision_pairs = []
    static_candidate_pairs = 0
    for cap in caps:
        cap_bounds = world_bounds(cap)
        cap_tree = bvh_tree_from_mesh_data(cap)
        intended_monoblock = monoblock_by_key[identity(cap)].name
        for obstacle in static_obstacles:
            if obstacle.name == intended_monoblock:
                continue
            overlap, _, _ = aabb_metrics(cap_bounds, static_obstacle_bounds[obstacle.name])
            if not overlap:
                continue
            static_candidate_pairs += 1
            pairs = cap_tree.overlap(bvh_tree_from_mesh_data(obstacle))
            if pairs:
                static_collision_pairs.append({
                    "cap": cap.name,
                    "obstacle": obstacle.name,
                    "surface_intersection_pairs": len(pairs),
                })

    # Full 181-frame AABB sweep of active raised-pivot arms against every visible Mecanum component,
    # including the new caps and fused monoblocks. Hidden low-pivot references are excluded explicitly.
    mecanum_obstacles = [
        obj for obj in meshes
        if obj.name.startswith("MECANUM_")
        and not obj.name.startswith(CAP_PREFIX)
        and not obj.name.startswith(MONOBLOCK_PREFIX)
        and not obj.hide_get()
    ] + caps + monoblocks
    obstacle_bounds = {obj.name: world_bounds(obj) for obj in mecanum_obstacles}
    minimum_gap = math.inf
    minimum_gap_record = None
    swept_candidate_pairs = []
    swept_candidate_count = 0
    per_frame_candidates = []
    for frame in range(1, EXPECTED_FRAMES + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        frame_count = 0
        for arm in raised_meshes:
            arm_bounds = world_bounds(arm, depsgraph)
            for obstacle in mecanum_obstacles:
                overlap, gap, axis_gaps = aabb_metrics(arm_bounds, obstacle_bounds[obstacle.name])
                if overlap:
                    frame_count += 1
                    swept_candidate_count += 1
                    if len(swept_candidate_pairs) < 250:
                        swept_candidate_pairs.append({
                            "frame": frame,
                            "arm": arm.name,
                            "obstacle": obstacle.name,
                            "aabb_axis_gaps_mm": [value * 1000.0 for value in axis_gaps],
                        })
                elif gap < minimum_gap:
                    minimum_gap = gap
                    minimum_gap_record = {
                        "frame": frame,
                        "arm": arm.name,
                        "obstacle": obstacle.name,
                        "aabb_clearance_mm": gap * 1000.0,
                    }
        if frame_count:
            per_frame_candidates.append({"frame": frame, "aabb_candidate_pairs": frame_count})

    # Reset the candidate scene to its folded start frame after the sweep.
    scene.frame_set(1)
    bpy.context.view_layer.update()

    topology_pass = all(
        row["topology"]["watertight"]
        and row["topology"]["connected_components"] == 1
        and row["topology"]["signed_volume_mm3"] > 0.0
        for row in cap_rows
    )
    holes_pass = hole_checks == 144 and hole_centres_clear == 144 and hole_wall_hits == 144
    contact_pass = max(contact_deviations) <= 1e-5
    thickness_pass = all(abs(value - THICKNESS_MM) <= 1e-5 for value in thickness_values)
    radial_pass = max(radial_max_values) < 44.2
    package_width = max(
        abs(float(vertex.co.y)) * 1000.0
        for obj in caps + monoblocks for vertex in obj.data.vertices
    ) * 2.0
    package_pass = package_width <= AXIAL_PACKAGE_LIMIT_MM + 1e-9
    static_pass = len(static_collision_pairs) == 0
    dynamic_pass = swept_candidate_count == 0
    cap_count_pass = len(caps) == 16
    animation_pass = len(animated_objects) == 40
    all_pass = all((
        topology_pass, holes_pass, contact_pass, thickness_pass, radial_pass,
        package_pass, static_pass, dynamic_pass, cap_count_pass, animation_pass,
    ))

    report = {
        "audit": "compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_RAISED_PIVOT_CAP_INTEGRATION_GEOMETRY_ONLY" if all_pass else "RAISED_PIVOT_CAP_INTEGRATION_REQUIRES_GEOMETRY_REVIEW",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {
            "caps": len(caps),
            "monoblocks": len(monoblocks),
            "raised_arm_meshes": len(raised_meshes),
            "raised_pivot_datums": len(raised_datums),
            "legacy_hidden_arm_meshes": len(legacy_meshes),
            "animated_raised_path_objects": len(animated_objects),
            "cap_holes_checked": hole_checks,
            "cap_hole_centres_clear": hole_centres_clear,
            "cap_hole_wall_rays_hit": hole_wall_hits,
            "visible_mecanum_obstacle_meshes": len(mecanum_obstacles),
            "static_cap_collision_object_pairs": len(static_collision_pairs),
            "raised_arm_dynamic_aabb_candidate_pairs": swept_candidate_count,
        },
        "topology": {
            "all_caps_watertight": topology_pass,
            "all_caps_single_connected_component": all(row["topology"]["connected_components"] == 1 for row in cap_rows),
            "minimum_signed_volume_mm3": min(row["topology"]["signed_volume_mm3"] for row in cap_rows),
            "maximum_signed_volume_mm3": max(row["topology"]["signed_volume_mm3"] for row in cap_rows),
        },
        "interfaces": {
            "maximum_cap_to_monoblock_contact_plane_deviation_mm": max(contact_deviations),
            "minimum_cap_thickness_mm": min(thickness_values),
            "maximum_cap_thickness_mm": max(thickness_values),
        },
        "packaging": {
            "maximum_radial_extent_mm": max(radial_max_values),
            "tread_radius_mm": 44.2,
            "radial_clearance_to_tread_mm": 44.2 - max(radial_max_values),
            "resulting_maximum_axial_width_mm": package_width,
            "axial_package_limit_mm": AXIAL_PACKAGE_LIMIT_MM,
            "remaining_axial_margin_mm": AXIAL_PACKAGE_LIMIT_MM - package_width,
        },
        "static_collision_screen": {
            "method": "world-space AABB broad phase followed by BVHTree overlap from BMesh transformed to world space",
            "excluded_intentional_contact": "matching monoblock-to-cap contact plane",
            "aabb_candidate_pairs": static_candidate_pairs,
            "surface_intersection_object_pairs": len(static_collision_pairs),
            "collisions": static_collision_pairs,
        },
        "dynamic_arm_sweep": {
            "method": "181-frame world-space AABB sweep of all 32 active raised-path arm meshes against all visible Mecanum components, monoblocks and caps",
            "frame_range": [1, EXPECTED_FRAMES],
            "swept_aabb_candidate_pairs": swept_candidate_count,
            "frames_with_candidate_pairs": len(per_frame_candidates),
            "per_frame_candidates": per_frame_candidates,
            "minimum_aabb_clearance_to_mecanum_mm": minimum_gap * 1000.0 if math.isfinite(minimum_gap) else None,
            "minimum_clearance_pair": minimum_gap_record,
            "candidate_pairs_sample": swept_candidate_pairs,
            "legacy_low_pivot_collection_excluded": True,
        },
        "checks": {
            "cap_topology_pass": topology_pass,
            "144_hole_ray_checks_pass": holes_pass,
            "cap_to_monoblock_contact_plane_pass": contact_pass,
            "cap_thickness_pass": thickness_pass,
            "radial_tread_package_pass": radial_pass,
            "axial_package_pass": package_pass,
            "static_cap_collision_pass": static_pass,
            "raised_pivot_arm_181_frame_sweep_pass": dynamic_pass,
            "cap_and_monoblock_counts_pass": cap_count_pass,
            "all_raised_path_actions_preserved": animation_pass,
        },
        "caps": cap_rows,
        "limitations": [
            "The validation independently reopens the saved merged scene and screens geometry and AABB kinematics only.",
            "The original low-pivot arm geometry is retained hidden as a comparison reference; it remains known to collide with Mecanum drive components.",
            "The active raised-pivot arm path is an abstract kinematic proxy with 47 mm pivot lift; no physical guide, actuator, lock or rated mechanism is designed.",
            "AABB clearance is a conservative package screen and not a tolerance stack, deformation, dynamic-deflection or loaded-motion proof.",
            "Cap material, stiffness, bending, contact pressure, fastener preload, joint capacity and the carrier load path remain unvalidated.",
            "No bearing selection, axle-pin axial retention, strength, fatigue, FEA or physical test is completed.",
            "No vehicle lifting, structural release or manufacturing release is authorized.",
        ],
        "authorizations": {
            "raised_pivot_mechanism_selected": False,
            "fastener_selected": False,
            "cap_stiffness_validated": False,
            "joint_capacity_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "topology": report["topology"],
        "interfaces": report["interfaces"],
        "packaging": report["packaging"],
        "static_collision_screen": {
            "aabb_candidate_pairs": static_candidate_pairs,
            "collision_object_pairs": len(static_collision_pairs),
        },
        "dynamic_arm_sweep": report["dynamic_arm_sweep"],
        "checks": report["checks"],
    }, indent=2))
    if not all_pass:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
