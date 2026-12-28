#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the nine-lobe external clamp-cap candidate."""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_nine_lobe_clamp_cap_candidate_v1_validation.json"
ZONE_MODULE = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_attachment_zone_map_v1.py"
CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
THICKNESS_MM = 1.25
HOLE_DIAMETER_MM = 3.2
EXPECTED_HOLES_PER_CAP = 9
EXPECTED_CAPS = 16
AXIAL_PACKAGE_LIMIT_MM = 44.0


def load_zone_module():
    spec = importlib.util.spec_from_file_location("attachment_zone_audit", ZONE_MODULE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load attachment-zone module: {ZONE_MODULE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def topology_metrics(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    boundary_edges = sum(1 for edge in bm.edges if edge.is_boundary)
    nonmanifold_edges = sum(1 for edge in bm.edges if len(edge.link_faces) > 2 or edge.is_wire)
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
        "boundary_edges": boundary_edges,
        "nonmanifold_edges": nonmanifold_edges,
        "connected_components": components,
        "signed_volume_mm3": signed_volume_mm3,
        "watertight": boundary_edges == 0 and nonmanifold_edges == 0,
    }
    bm.free()
    return result


def bvh_tree_from_mesh_data(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if not bm.faces:
        bm.free()
        raise RuntimeError(f"Mesh obstacle has no faces: {obj.name}")
    bm.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree


def object_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(point[index] for point in points) for index in range(3)), tuple(max(point[index] for point in points) for index in range(3))


def aabb_overlap(first, second, tolerance=1e-6):
    a_min, a_max = first
    b_min, b_max = second
    return all(a_min[index] <= b_max[index] + tolerance and b_min[index] <= a_max[index] + tolerance for index in range(3))


def main():
    zone = load_zone_module()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    if len(caps) != EXPECTED_CAPS or len(monoblocks) != EXPECTED_CAPS:
        raise RuntimeError(f"Expected 16 caps and monoblocks, got {len(caps)} and {len(monoblocks)}")
    monoblock_by_key = {identity(obj): obj for obj in monoblocks}
    if len(monoblock_by_key) != EXPECTED_CAPS:
        raise RuntimeError("Monoblock identities are not unique")

    depsgraph = bpy.context.evaluated_depsgraph_get()
    obstacle_trees = {}
    obstacle_bounds = {}
    for obj in meshes:
        if obj.name.startswith(CAP_PREFIX):
            continue
        obstacle_bounds[obj.name] = object_bounds(obj)
        obstacle_trees[obj.name] = bvh_tree_from_mesh_data(obj)

    cap_rows = []
    total_hole_checks = 0
    total_hole_center_clear = 0
    total_hole_wall_checks = 0
    collision_pairs = []
    contact_deviations = []
    thickness_values = []
    radial_max_values = []
    for cap in sorted(caps, key=lambda obj: obj.name):
        key = identity(cap)
        monoblock = monoblock_by_key.get(key)
        if monoblock is None:
            raise RuntimeError(f"No matching monoblock for {cap.name}")
        side = key[2]
        cap_y = [float(vertex.co.y) * 1000.0 for vertex in cap.data.vertices]
        mono_y = [float(vertex.co.y) * 1000.0 for vertex in monoblock.data.vertices]
        cap_min_y, cap_max_y = min(cap_y), max(cap_y)
        mono_contact_y = min(mono_y) if side == "LEFT" else max(mono_y)
        cap_contact_y = cap_max_y if side == "LEFT" else cap_min_y
        contact_deviation = abs(cap_contact_y - mono_contact_y)
        contact_deviations.append(contact_deviation)
        thickness = cap_max_y - cap_min_y
        thickness_values.append(thickness)
        radial_max = max(math.hypot(float(vertex.co.x), float(vertex.co.z)) * 1000.0 for vertex in cap.data.vertices)
        radial_max_values.append(radial_max)

        topology = topology_metrics(cap)
        holes = []
        sorted_sites = sorted(
            [
                (int(cap.get(f"reference_candidate_{index:02d}_x_mm", 0)), 0.0)
                for index in range(0)
            ],
            key=lambda value: value[0],
        )
        # The source CSV is used to verify each hole against its exact inherited wheel-local centre.
        csv_path = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
        if "reference_cache" not in globals():
            globals()["reference_cache"] = {}
            with csv_path.open("r", encoding="utf-8") as handle:
                import csv
                for row in csv.DictReader(handle):
                    site_key = (row["robot_end"], row["wheel_position"], row["face_side"])
                    globals()["reference_cache"].setdefault(site_key, []).append((float(row["x_mm"]), float(row["z_mm"])))
        site_centres = globals()["reference_cache"][key]
        if len(site_centres) != EXPECTED_HOLES_PER_CAP:
            raise RuntimeError(f"Expected nine candidate sites for {cap.name}, got {len(site_centres)}")
        local_start_y = cap_min_y - 0.2 if side == "LEFT" else cap_min_y - 0.2
        # For ray casting, direction is +Y. Starting below the complete cap works for both face sides.
        for index, (x_mm, z_mm) in enumerate(site_centres):
            origin = Vector((x_mm / 1000.0, cap_min_y / 1000.0 - 0.2 / 1000.0, z_mm / 1000.0))
            direction = Vector((0.0, 1.0, 0.0))
            hit_center, _, _, _ = cap.ray_cast(origin, direction)
            wall_origin = Vector(((x_mm + 1.75) / 1000.0, cap_min_y / 1000.0 - 0.2 / 1000.0, z_mm / 1000.0))
            hit_wall, _, _, _ = cap.ray_cast(wall_origin, direction)
            total_hole_checks += 1
            total_hole_center_clear += int(not hit_center)
            total_hole_wall_checks += int(hit_wall)
            holes.append({
                "candidate_index": index + 1,
                "centre_x_mm": x_mm,
                "centre_z_mm": z_mm,
                "centre_ray_clear": not hit_center,
                "wall_sample_at_1.75mm_hit": hit_wall,
            })

        cap_bounds = object_bounds(cap)
        for obstacle_name, tree in obstacle_trees.items():
            if obstacle_name == monoblock.name:
                continue
            if not aabb_overlap(cap_bounds, obstacle_bounds[obstacle_name]):
                continue
            overlap = bvh_tree_from_mesh_data(cap).overlap(tree)
            if overlap:
                collision_pairs.append({
                    "cap": cap.name,
                    "obstacle": obstacle_name,
                    "surface_intersection_pairs": len(overlap),
                })

        cap_face_mask = zone.rasterize_triangles(zone.mesh_triangles_xz(cap, cap_contact_y))
        monoblock_face_mask = zone.rasterize_triangles(zone.mesh_triangles_xz(monoblock, mono_contact_y))
        cap_cells = int(cap_face_mask.sum())
        support_cells = int((cap_face_mask & monoblock_face_mask).sum())
        support_fraction = support_cells / cap_cells if cap_cells else 0.0

        row = {
            "cap": cap.name,
            "matching_monoblock": monoblock.name,
            "face_side": side,
            "topology": topology,
            "cap_min_local_y_mm": cap_min_y,
            "cap_max_local_y_mm": cap_max_y,
            "cap_thickness_mm": thickness,
            "monoblock_contact_plane_local_y_mm": mono_contact_y,
            "cap_contact_plane_local_y_mm": cap_contact_y,
            "contact_plane_deviation_mm": contact_deviation,
            "maximum_radial_extent_mm": radial_max,
            "hole_checks": holes,
            "cap_contact_face_grid_cells": cap_cells,
            "monoblock_supported_cap_face_grid_cells": support_cells,
            "monoblock_supported_cap_face_fraction": support_fraction,
        }
        cap_rows.append(row)

    max_abs_y = max(
        abs(float(vertex.co.y)) * 1000.0
        for obj in caps + monoblocks for vertex in obj.data.vertices
    )
    resulting_axial_width = 2.0 * max_abs_y
    package_margin = AXIAL_PACKAGE_LIMIT_MM - resulting_axial_width
    topology_pass = all(
        row["topology"]["watertight"]
        and row["topology"]["connected_components"] == 1
        and row["topology"]["signed_volume_mm3"] > 0.0
        for row in cap_rows
    )
    holes_pass = total_hole_checks == EXPECTED_CAPS * EXPECTED_HOLES_PER_CAP and total_hole_center_clear == total_hole_checks and total_hole_wall_checks == total_hole_checks
    contact_pass = max(contact_deviations) <= 1e-5
    thickness_pass = all(abs(value - THICKNESS_MM) <= 1e-5 for value in thickness_values)
    package_pass = resulting_axial_width <= AXIAL_PACKAGE_LIMIT_MM + 1e-9
    collision_pass = len(collision_pairs) == 0
    counts_pass = len(caps) == 16 and total_hole_checks == 144
    all_pass = topology_pass and holes_pass and contact_pass and thickness_pass and package_pass and collision_pass and counts_pass

    report = {
        "audit": "compact_v2_mecanum_nine_lobe_clamp_cap_candidate_v1_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_NINE_LOBE_CLAMP_CAP_GEOMETRY_AND_PACKAGING_ONLY" if all_pass else "NINE_LOBE_CLAMP_CAP_REQUIRES_GEOMETRY_REVIEW",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {
            "caps": len(caps),
            "monoblocks": len(monoblocks),
            "clearance_holes_expected": 144,
            "clearance_holes_checked": total_hole_checks,
            "hole_centre_rays_clear": total_hole_center_clear,
            "hole_wall_sample_rays_hit": total_hole_wall_checks,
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
            "minimum_monoblock_supported_cap_face_fraction": min(row["monoblock_supported_cap_face_fraction"] for row in cap_rows),
            "maximum_monoblock_supported_cap_face_fraction": max(row["monoblock_supported_cap_face_fraction"] for row in cap_rows),
        },
        "packaging": {
            "maximum_radial_extent_mm": max(radial_max_values),
            "maximum_tread_radius_mm": 44.2,
            "radial_clearance_to_tread_mm": 44.2 - max(radial_max_values),
            "resulting_maximum_axial_width_mm": resulting_axial_width,
            "axial_package_limit_mm": AXIAL_PACKAGE_LIMIT_MM,
            "remaining_axial_margin_mm": package_margin,
        },
        "collision_screen": {
            "method": "world-space AABB broad phase followed by BVHTree surface overlap built from original mesh data transformed to world space",
            "wireframe_keepout_handling": "uses the underlying closed mesh proxy rather than the visualization-only WIREFRAME modifier",
            "excluded_intentional_contact": "matching cap-to-monoblock contact plane",
            "intersection_object_pairs": len(collision_pairs),
            "collisions": collision_pairs,
        },
        "checks": {
            "topology_pass": topology_pass,
            "hole_ray_checks_pass": holes_pass,
            "cap_contact_plane_pass": contact_pass,
            "cap_thickness_pass": thickness_pass,
            "axial_package_pass": package_pass,
            "collision_screen_pass": collision_pass,
            "counts_pass": counts_pass,
        },
        "caps": cap_rows,
        "limitations": [
            "The validation reopens the saved scene independently; it verifies geometry only.",
            "The nine clearance holes are ray-checked at their centres and at a 1.75 mm radial wall sample, but no production fastener is selected.",
            "The cap's projected contact with the monoblock is a surface-area overlap, not a pressure or stiffness result.",
            "No cap material, bending, local stress, fatigue, fastener preload, joint capacity or load path is validated.",
            "No thread engagement, tool access, serviceability, bearing or axial pin retention is defined.",
            "No loaded motion, structural release or manufacturing release is authorized.",
        ],
        "authorizations": {
            "fastener_selected": False,
            "cap_stiffness_validated": False,
            "joint_capacity_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "topology": report["topology"],
        "interfaces": report["interfaces"] | {},
        "packaging": report["packaging"],
        "collision_pairs": len(collision_pairs),
        "checks": report["checks"],
    }, indent=2))
    if not all_pass:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
