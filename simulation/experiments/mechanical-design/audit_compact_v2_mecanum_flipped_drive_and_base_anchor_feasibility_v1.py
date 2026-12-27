#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen a flipped outboard-drive / inboard captive-anchor fastening architecture."""
from __future__ import annotations

import csv
import json
import math
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_through_fastener_envelope_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_flipped_drive_and_base_anchor_feasibility_v1.json"

CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
NUT_PREFIX = "MECANUM_INBOARD_RETENTION_NUT_ENVELOPE |"
BOLT_PREFIX = "MECANUM_THROUGH_FASTENER_ENVELOPE |"
ROLLER_PREFIX = "MECANUM_ROLLER |"
BASE_COLLECTION = "Compact_v2_Actual_Base_CAD"

EXPECTED_INTERFACES = 16
EXPECTED_SITES_PER_INTERFACE = 9
EXPECTED_SITES = 144

# Illustrative geometry-only flipped layout.
HEAD_DIAMETER_MM = 8.0
HEAD_RADIUS_MM = 4.0
HEAD_THICKNESS_MM = 1.0
COUNTERBORE_DIAMETER_MM = 8.4
COUNTERBORE_DEPTH_MM = 0.75
HEAD_PROJECTION_MM = HEAD_THICKNESS_MM - COUNTERBORE_DEPTH_MM
BIT_AF_MM = 2.8
BIT_CIRCUMRADIUS_MM = BIT_AF_MM / math.sqrt(3.0)
TOOL_RAYS_PER_SITE = 13
TOOL_CORRIDOR_MM = 15.0
TOOL_START_STANDOFF_MM = 0.1
RAY_EPSILON_M = 1e-8
BASE_MIN_ENGAGEMENT_MM = 8.0
BASE_FIRST_HIT_MAX_MM = 1.0
HEAD_SEGMENTS = 64


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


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
    if len(sites) != EXPECTED_INTERFACES or any(
        len(rows) != EXPECTED_SITES_PER_INTERFACE for rows in sites.values()
    ):
        raise RuntimeError("Expected 9 fastening sites on each of 16 wheel-side interfaces")
    return sites


def world_tree_for_objects(objects):
    vertices = []
    polygons = []
    owners = []
    for obj in objects:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        for polygon in obj.data.polygons:
            polygons.append(tuple(offset + index for index in polygon.vertices))
            owners.append(obj.name)
    if not polygons:
        raise RuntimeError("Cannot build BVH tree from empty obstacle set")
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=0.0), owners


def local_y_extents(obj):
    ys = [float(vertex.co.y) * 1000.0 for vertex in obj.data.vertices]
    return min(ys), max(ys)


def make_world_head_tree(plate, site, outboard_sign):
    """Build a cylindrical head proxy seated in a plate counterbore, in world coordinates."""
    y_min, y_max = local_y_extents(plate)
    outboard_face_y = y_max if outboard_sign > 0 else y_min
    floor_y = outboard_face_y - outboard_sign * COUNTERBORE_DEPTH_MM
    top_y = floor_y + outboard_sign * HEAD_THICKNESS_MM

    vertices = []
    rings = []
    for y_mm in (floor_y, top_y):
        ring = []
        for index in range(HEAD_SEGMENTS):
            angle = 2.0 * math.pi * index / HEAD_SEGMENTS
            local_point = Vector((
                (site["x_mm"] + HEAD_RADIUS_MM * math.cos(angle)) / 1000.0,
                y_mm / 1000.0,
                (site["z_mm"] + HEAD_RADIUS_MM * math.sin(angle)) / 1000.0,
            ))
            world_point = plate.matrix_world @ local_point
            ring.append(len(vertices))
            vertices.append(tuple(world_point))
        rings.append(ring)
    faces = [tuple(reversed(rings[0])), tuple(rings[1])]
    for index in range(HEAD_SEGMENTS):
        nxt = (index + 1) % HEAD_SEGMENTS
        faces.append((rings[0][index], rings[0][nxt], rings[1][nxt], rings[1][index]))
    return (
        BVHTree.FromPolygons(vertices, faces, all_triangles=False, epsilon=0.0),
        floor_y,
        top_y,
        outboard_face_y,
    )


def tool_bit_samples(tree, face_owners, plate, site, outboard_axis):
    ymin, ymax = local_y_extents(plate)
    outboard_face_y = ymax if outboard_axis.y > 0 else ymin
    local_point = Vector((
        site["x_mm"] / 1000.0,
        outboard_face_y / 1000.0,
        site["z_mm"] / 1000.0,
    ))
    world_face = plate.matrix_world @ local_point
    basis_x = (plate.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    basis_z = (plate.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    rows = []
    for index in range(TOOL_RAYS_PER_SITE):
        if index == 0:
            radial = Vector((0.0, 0.0, 0.0))
        else:
            angle = 2.0 * math.pi * (index - 1) / 12.0
            radial = BIT_CIRCUMRADIUS_MM / 1000.0 * (
                math.cos(angle) * basis_x + math.sin(angle) * basis_z
            )
        origin = world_face + radial + outboard_axis * (TOOL_START_STANDOFF_MM / 1000.0)
        location, _normal, face_index, distance = tree.ray_cast(
            origin, outboard_axis, TOOL_CORRIDOR_MM / 1000.0
        )
        rows.append({
            "sample_index": index,
            "hit": location is not None,
            "distance_from_plate_face_mm": (
                float(distance) * 1000.0 + TOOL_START_STANDOFF_MM
                if location is not None else None
            ),
            "blocking_object": (
                face_owners[face_index]
                if location is not None and face_index is not None and 0 <= face_index < len(face_owners)
                else None
            ),
        })
    return rows


def base_engagement_screen(base_tree, plate, cap, site, inward_axis):
    cap_min, cap_max = local_y_extents(cap)
    # The cap face nearest the chassis is the inboard face. The base's outer face
    # is separated from it by a nominal sub-millimetre interface gap.
    cap_inboard_y = cap_min if inward_axis.y < 0 else cap_max
    local_point = Vector((
        site["x_mm"] / 1000.0,
        cap_inboard_y / 1000.0,
        site["z_mm"] / 1000.0,
    ))
    world_point = cap.matrix_world @ local_point
    origin = world_point + inward_axis * 0.1 / 1000.0
    max_distance = 12.0 / 1000.0
    first_location, _normal, first_face, first_distance = base_tree.ray_cast(
        origin, inward_axis, max_distance
    )
    if first_location is None:
        return {
            "first_base_hit_from_cap_face_mm": None,
            "base_exit_from_first_hit_mm": None,
            "base_path_length_mm": None,
            "has_8mm_nominal_blind_anchor_depth": False,
            "first_hit_face_index": None,
        }
    # Start just inside the first surface and find the far-side exit.
    second_origin = first_location + inward_axis * 0.02 / 1000.0
    second_location, _normal2, second_face, second_distance = base_tree.ray_cast(
        second_origin, inward_axis, 50.0 / 1000.0
    )
    first_from_face = float(first_distance) * 1000.0 + 0.1
    exit_after_entry = (
        float(second_distance) * 1000.0 + 0.02
        if second_location is not None else None
    )
    return {
        "first_base_hit_from_cap_face_mm": first_from_face,
        "base_exit_from_first_hit_mm": exit_after_entry,
        "base_path_length_mm": exit_after_entry,
        "has_8mm_nominal_blind_anchor_depth": (
            first_from_face <= BASE_FIRST_HIT_MAX_MM
            and exit_after_entry is not None
            and exit_after_entry >= BASE_MIN_ENGAGEMENT_MM
        ),
        "first_hit_face_index": int(first_face) if first_face is not None else None,
        "second_hit_face_index": int(second_face) if second_face is not None else None,
    }


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    all_meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    caps = [obj for obj in all_meshes if obj.name.startswith(CAP_PREFIX)]
    plates = [obj for obj in all_meshes if obj.name.startswith(PLATE_PREFIX)]
    nuts = [obj for obj in all_meshes if obj.name.startswith(NUT_PREFIX)]
    bolts = [obj for obj in all_meshes if obj.name.startswith(BOLT_PREFIX)]
    if (len(caps), len(plates), len(nuts), len(bolts)) != (16, 16, 144, 144):
        raise RuntimeError("Unexpected outer stack inventory")
    caps_by_key = {identity(obj): obj for obj in caps}
    plates_by_key = {identity(obj): obj for obj in plates}
    sites_by_key = load_sites()

    base_collection = bpy.data.collections.get(BASE_COLLECTION)
    if base_collection is None:
        raise RuntimeError("Actual base CAD collection not found")
    base_meshes = [obj for obj in base_collection.objects if obj.type == "MESH" and obj.visible_get()]
    base_tree, base_face_owners = world_tree_for_objects(base_meshes)
    rollers_by_wheel = {}
    for robot, wheel, _side in sites_by_key:
        key = (robot, wheel)
        if key not in rollers_by_wheel:
            rollers_by_wheel[key] = [
                obj for obj in all_meshes
                if obj.name.startswith(ROLLER_PREFIX)
                and f"{robot} | {wheel} |" in obj.name
                and obj.visible_get()
            ]

    # For bit approach, remove the old nut and bolt proxies: the flipped scheme replaces them.
    replaced_names = {obj.name for obj in nuts + bolts}
    approach_obstacles = [
        obj for obj in all_meshes
        if obj.name not in replaced_names and obj.visible_get()
    ]
    approach_tree, approach_face_owners = world_tree_for_objects(approach_obstacles)

    site_rows = []
    interface_rows = []
    tool_blockers = Counter()
    head_roller_collisions = []
    base_anchor_rows = []
    total_tool_rays = 0
    total_tool_hits = 0
    total_head_roller_pairs = 0
    total_base_hits = 0

    for key in sorted(sites_by_key):
        robot, wheel, side = key
        cap = caps_by_key[key]
        plate = plates_by_key[key]
        sites = sorted(sites_by_key[key], key=lambda row: row["candidate_index"])
        outboard_sign = 1.0 if side == "LEFT" else -1.0
        outboard_axis = Vector((0.0, outboard_sign, 0.0))
        inward_axis = -outboard_axis
        roller_objects = rollers_by_wheel[(robot, wheel)]
        roller_tree, _roller_owners = world_tree_for_objects(roller_objects)
        interface_tool_hits = 0
        interface_head_collisions = 0
        interface_base_anchor_passes = 0

        for site in sites:
            tool_samples = tool_bit_samples(
                approach_tree, approach_face_owners, plate, site, outboard_axis
            )
            tool_hits = [row for row in tool_samples if row["hit"]]
            total_tool_rays += len(tool_samples)
            total_tool_hits += len(tool_hits)
            interface_tool_hits += len(tool_hits)
            for hit in tool_hits:
                tool_blockers[hit["blocking_object"] or "UNKNOWN"] += 1

            head_tree, head_floor_y, head_top_y, outboard_face_y = make_world_head_tree(
                plate, site, outboard_sign
            )
            head_pairs = len(head_tree.overlap(roller_tree))
            total_head_roller_pairs += head_pairs
            if head_pairs:
                interface_head_collisions += 1
                head_roller_collisions.append({
                    "interface": list(key),
                    "site_index": site["candidate_index"],
                    "head_roller_surface_overlap_pairs": head_pairs,
                })

            base_row = base_engagement_screen(
                base_tree, plate, cap, site, inward_axis
            )
            total_base_hits += int(base_row["first_base_hit_from_cap_face_mm"] is not None)
            if base_row["has_8mm_nominal_blind_anchor_depth"]:
                interface_base_anchor_passes += 1
                base_anchor_rows.append({
                    "interface": list(key),
                    "site_index": site["candidate_index"],
                    **base_row,
                })

            site_rows.append({
                "interface": list(key),
                "site_index": site["candidate_index"],
                "outboard_head": {
                    "counterbore_diameter_mm": COUNTERBORE_DIAMETER_MM,
                    "counterbore_depth_mm": COUNTERBORE_DEPTH_MM,
                    "head_diameter_mm": HEAD_DIAMETER_MM,
                    "head_thickness_mm": HEAD_THICKNESS_MM,
                    "head_projection_mm": HEAD_PROJECTION_MM,
                    "local_counterbore_floor_y_mm": head_floor_y,
                    "local_head_top_y_mm": head_top_y,
                    "local_plate_outboard_face_y_mm": outboard_face_y,
                    "roller_surface_overlap_pairs": head_pairs,
                    "clears_roller_surfaces": head_pairs == 0,
                },
                "driver_bit_corridor": {
                    "rays": len(tool_samples),
                    "hits": len(tool_hits),
                    "all_rays_clear": not tool_hits,
                    "failures": tool_hits,
                },
                "inboard_base_anchor": base_row,
            })

        interface_rows.append({
            "interface": list(key),
            "fastening_sites": len(sites),
            "driver_bit_ray_samples": len(sites) * TOOL_RAYS_PER_SITE,
            "driver_bit_ray_hits": interface_tool_hits,
            "head_to_roller_collision_sites": interface_head_collisions,
            "nominal_8mm_base_anchor_sites": interface_base_anchor_passes,
        })

    clear_bit_sites = sum(
        row["driver_bit_corridor"]["all_rays_clear"] for row in site_rows
    )
    clear_head_sites = sum(
        row["outboard_head"]["clears_roller_surfaces"] for row in site_rows
    )
    base_anchor_pass_sites = sum(
        row["inboard_base_anchor"]["has_8mm_nominal_blind_anchor_depth"]
        for row in site_rows
    )
    all_bit_samples = total_tool_rays
    all_clear_bit_samples = total_tool_hits == 0
    all_heads_clear = total_head_roller_pairs == 0
    all_base_anchor = base_anchor_pass_sites == EXPECTED_SITES

    report = {
        "audit": "compact_v2_mecanum_flipped_drive_and_base_anchor_feasibility_v1",
        "status": (
            "FLIPPED_OUTBOARD_DRIVE_AND_INBOARD_BASE_ANCHOR_GEOMETRY_SCREEN_PASSED"
            if all_clear_bit_samples and all_heads_clear and all_base_anchor else
            "FLIPPED_FASTENER_ARCHITECTURE_REQUIRES_GEOMETRY_REDESIGN"
        ),
        "source_scene": str(SCENE.relative_to(ROOT)),
        "reference_sites": str(REFERENCE_CSV.relative_to(ROOT)),
        "counts": {
            "interfaces": len(interface_rows),
            "fastening_sites": len(site_rows),
            "driver_bit_ray_samples": all_bit_samples,
            "driver_bit_ray_hits": total_tool_hits,
            "sites_with_all_driver_bit_rays_clear": clear_bit_sites,
            "sites_with_outboard_head_clear_of_rollers": clear_head_sites,
            "outboard_head_to_roller_collision_sites": len(head_roller_collisions),
            "head_to_roller_surface_overlap_pairs": total_head_roller_pairs,
            "sites_with_base_intersection": total_base_hits,
            "sites_with_8mm_nominal_blind_anchor_depth": base_anchor_pass_sites,
        },
        "dimensions": {
            "counterbore_diameter_mm": COUNTERBORE_DIAMETER_MM,
            "counterbore_depth_mm": COUNTERBORE_DEPTH_MM,
            "residual_side_plate_floor_mm": 3.0 - COUNTERBORE_DEPTH_MM,
            "head_diameter_mm": HEAD_DIAMETER_MM,
            "head_thickness_mm": HEAD_THICKNESS_MM,
            "head_projection_mm": HEAD_PROJECTION_MM,
            "hypothetical_bit_across_flats_mm": BIT_AF_MM,
            "hypothetical_bit_circumradius_mm": BIT_CIRCUMRADIUS_MM,
            "axial_tool_corridor_mm": TOOL_CORRIDOR_MM,
            "nominal_base_anchor_depth_target_mm": BASE_MIN_ENGAGEMENT_MM,
        },
        "method": {
            "driver_bit": "One centre ray plus12 rays at the circumscribed radius of a2.8 mm across-flats bit, cast15 mm vehicle-outboard from each side-plate outboard face.",
            "head_collision": "64-segment cylindrical Ø8x1 mm head envelope seated in a Ø8.4x0.75 mm counterbore cut into the outboard side-plate face; BVH overlap against the matching wheel's nine roller meshes.",
            "base_anchor": "Centreline ray from each cap inboard face through the actual base CAD mesh; records near-side hit and second/far-side surface to screen for at least8 mm of nominal blind-anchor substrate.",
            "replacement_geometry_excluded_from_tool_tree": sorted(replaced_names),
            "limitations": [
                "No scene geometry is modified by this audit.",
                "The hypothetical head, counterbore and tool-bit dimensions are packaging assumptions only.",
                "The bit corridor is a discrete ray screen, not a continuous swept-solid or full driver-body clearance proof.",
                "The roller overlap test checks head solid against roller surfaces only; the planned side-plate counterbore is intentional and not Boolean-cut in this audit.",
                "A base ray path through solid material is not a thread design, tapped-hole validation, material allowable or joint-capacity proof.",
                "No fastener standard, thread, material, torque, preload, fatigue capacity or manufacturing release is selected.",
            ],
        },
        "interfaces": interface_rows,
        "tool_blockers": [
            {"object": name, "ray_hits": count}
            for name, count in sorted(tool_blockers.items(), key=lambda item: (-item[1], item[0]))
        ],
        "head_roller_collisions": head_roller_collisions,
        "base_anchor_pass_sites": base_anchor_rows,
        "authorizations": {
            "fastener_standard_selected": False,
            "thread_defined": False,
            "material_selected": False,
            "preload_defined": False,
            "drive_tool_selected": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "dimensions": report["dimensions"],
        "tool_blockers": report["tool_blockers"][:20],
        "interfaces": report["interfaces"],
    }, indent=2))


if __name__ == "__main__":
    main()
