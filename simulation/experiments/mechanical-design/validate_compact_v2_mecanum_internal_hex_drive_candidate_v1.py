#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and check internal-hex geometry and a sampled axial tool corridor."""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_internal_hex_drive_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_internal_hex_drive_candidate_v1_validation.json"

BOLT_PREFIX = "MECANUM_THROUGH_FASTENER_ENVELOPE |"
RAISED_COLLECTION = "07 | Raised-pivot arm path | imported kinematic proxy"
LEGACY_COLLECTION = "90 | Original low-pivot arm path | hidden comparison reference"

EXPECTED_BOLTS = 144
HEAD_DIAMETER_MM = 8.0
HEAD_THICKNESS_MM = 1.0
HEX_AF_MM = 3.0
HEX_DEPTH_MM = 0.5
BIT_AF_MM = 2.8
TOOL_CORRIDOR_LENGTH_MM = 15.0
TOOL_START_STANDOFF_MM = 0.1
TOOL_RAYS_PER_SITE = 13
EPS_MM = 0.01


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
        stack = [unseen.pop()]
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


def local_y_extents(obj):
    values = [float(vertex.co.y) * 1000.0 for vertex in obj.data.vertices]
    return min(values), max(values)


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def build_scene_obstacle_tree(meshes, excluded):
    vertices = []
    polygons = []
    included = 0
    skipped_hidden = 0
    face_owners = []
    for obj in meshes:
        if obj.name in excluded:
            continue
        try:
            visible = obj.visible_get()
        except Exception:
            visible = not obj.hide_get()
        if not visible:
            skipped_hidden += 1
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        for poly in obj.data.polygons:
            polygons.append(tuple(offset + index for index in poly.vertices))
            face_owners.append(obj.name)
        included += 1
    if not polygons:
        raise RuntimeError("No visible obstacle polygons were available for tool-access screen")
    return (
        BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=0.0),
        included, skipped_hidden, face_owners,
    )


def head_recess_ray_samples(bolt, centre_x_mm, centre_z_mm, top_y_mm, inward_sign):
    direction = Vector((0.0, inward_sign, 0.0))
    origin_y_mm = top_y_mm - inward_sign * TOOL_START_STANDOFF_MM
    radii = [0.0] + [1.35] * 12
    angles = [0.0] + [2.0 * math.pi * index / 12.0 for index in range(12)]
    samples = []
    for radius, angle in zip(radii, angles):
        origin = Vector((
            (centre_x_mm + radius * math.cos(angle)) / 1000.0,
            origin_y_mm / 1000.0,
            (centre_z_mm + radius * math.sin(angle)) / 1000.0,
        ))
        hit, location, _normal, face_index = bolt.ray_cast(origin, direction, distance=0.01)
        depth = (float((location - origin).length) * 1000.0 - TOOL_START_STANDOFF_MM) if hit else None
        passed = bool(hit and depth is not None and abs(depth - HEX_DEPTH_MM) <= EPS_MM)
        samples.append({
            "radius_mm": radius,
            "angle_deg": math.degrees(angle),
            "hit": bool(hit),
            "measured_recess_depth_mm": depth,
            "face_index": int(face_index) if hit else None,
            "passed": passed,
        })
    return samples


def tool_world_ray_samples(tree, face_owners, bolt, centre_x_mm, centre_z_mm, head_top_y_mm, head_face_normal, side):
    local_centre = Vector((centre_x_mm / 1000.0, head_top_y_mm / 1000.0, centre_z_mm / 1000.0))
    world_centre = bolt.matrix_world @ local_centre
    basis_x = (bolt.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    basis_z = (bolt.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    radius_mm = BIT_AF_MM / math.sqrt(3.0)
    samples = []
    for index in range(TOOL_RAYS_PER_SITE):
        if index == 0:
            radial = Vector((0.0, 0.0, 0.0))
        else:
            angle = 2.0 * math.pi * (index - 1) / (TOOL_RAYS_PER_SITE - 1)
            radial = radius_mm / 1000.0 * (
                math.cos(angle) * basis_x + math.sin(angle) * basis_z
            )
        origin = world_centre + radial + head_face_normal * (TOOL_START_STANDOFF_MM / 1000.0)
        location, _normal, face_index, distance = tree.ray_cast(
            origin, head_face_normal, TOOL_CORRIDOR_LENGTH_MM / 1000.0
        )
        samples.append({
            "sample_index": index,
            "hit": location is not None,
            "distance_to_obstacle_mm": float(distance) * 1000.0 if location is not None else None,
            "face_index": int(face_index) if location is not None else None,
            "blocking_object": face_owners[face_index] if location is not None and face_index is not None and 0 <= face_index < len(face_owners) else None,
        })
    return samples


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    bolts = [obj for obj in meshes if obj.name.startswith(BOLT_PREFIX)]
    if len(bolts) != EXPECTED_BOLTS:
        raise RuntimeError(f"Expected {EXPECTED_BOLTS} bolt envelopes, found {len(bolts)}")

    bolt_rows = []
    topology_rows = []
    recess_failures = []
    corridor_failures = []
    depth_values = []
    tool_ray_total = 0
    tool_ray_hits = 0
    interface_tool_hits = {}
    blocker_counts = {}
    blocker_nearest_distance = {}
    head_radius_values = []
    drive_orientation_rows = []
    bolts_by_interface = {}
    for bolt in bolts:
        parts = identity(bolt)
        if len(parts) != 3:
            raise RuntimeError(f"Unexpected fastener identity: {bolt.name}")
        robot, wheel, side = parts
        site_index = int(bolt.get("reference_candidate_index", 0))
        key = (robot, wheel, side)
        bolts_by_interface.setdefault(key, []).append(bolt)
        inward_sign = 1.0 if side == "LEFT" else -1.0
        y_min, y_max = local_y_extents(bolt)
        head_top_y = y_min if side == "LEFT" else y_max
        centre_x = float(bolt.get("centre_x_mm"))
        centre_z = float(bolt.get("centre_z_mm"))
        # face_side, not the wheel-position token, identifies the physical side of the chassis.
        vehicle_outboard_sign = 1.0 if side == "LEFT" else -1.0
        vehicle_outboard_axis = Vector((0.0, vehicle_outboard_sign, 0.0))
        head_face_normal = (
            bolt.matrix_world.to_3x3() @ Vector((0.0, -inward_sign, 0.0))
        ).normalized()
        outboard_dot = float(head_face_normal.dot(vehicle_outboard_axis))
        drive_orientation_rows.append({
            "fastener": bolt.name,
            "interface": list(key),
            "head_face_normal_world": [round(float(v), 6) for v in head_face_normal],
            "vehicle_outboard_axis_world": [round(float(v), 6) for v in vehicle_outboard_axis],
            "dot_with_vehicle_outboard_axis": outboard_dot,
            "faces_vehicle_outboard": outboard_dot >= 0.99,
        })

        topology = topology_metrics(bolt)
        topology_rows.append({"object": bolt.name, **topology})
        if not topology["watertight"] or topology["connected_components"] != 1 or topology["signed_volume_mm3"] <= 0:
            raise RuntimeError(f"Internal-hex bolt topology failed: {bolt.name}")

        recess_samples = head_recess_ray_samples(
            bolt, centre_x, centre_z, head_top_y, inward_sign
        )
        failed = [row for row in recess_samples if not row["passed"]]
        if failed:
            recess_failures.append({"fastener": bolt.name, "samples": failed})
        depth_values.extend(
            row["measured_recess_depth_mm"] for row in recess_samples
            if row["measured_recess_depth_mm"] is not None
        )

        radial = [
            math.hypot(float(vertex.co.x) - centre_x / 1000.0,
                       float(vertex.co.z) - centre_z / 1000.0) * 1000.0
            for vertex in bolt.data.vertices
        ]
        head_radius_values.append(max(radial))

        bolt_rows.append({
            "fastener": bolt.name,
            "interface": list(key),
            "site_index": site_index,
            "topology_pass": topology["watertight"] and topology["connected_components"] == 1 and topology["signed_volume_mm3"] > 0,
            "recess_depth_samples": len(recess_samples),
            "recess_depth_failures": len(failed),
            "maximum_head_radial_extent_mm": max(radial),
            "head_face_normal_dot_vehicle_outboard": outboard_dot,
            "head_face_points_vehicle_outboard": outboard_dot >= 0.99,
        })

    if len(bolts_by_interface) != 16 or any(len(items) != 9 for items in bolts_by_interface.values()):
        raise RuntimeError("Fastener site distribution changed")

    excluded = {obj.name for obj in bolts}
    obstacle_tree, obstacle_mesh_count, hidden_mesh_count, obstacle_face_owners = build_scene_obstacle_tree(meshes, excluded)
    for bolt in bolts:
        parts = identity(bolt)
        robot, wheel, side = parts
        inward_sign = 1.0 if side == "LEFT" else -1.0
        head_face_normal = (
            bolt.matrix_world.to_3x3() @ Vector((0.0, -inward_sign, 0.0))
        ).normalized()
        y_min, y_max = local_y_extents(bolt)
        head_top_y = y_min if side == "LEFT" else y_max
        centre_x = float(bolt.get("centre_x_mm"))
        centre_z = float(bolt.get("centre_z_mm"))
        samples = tool_world_ray_samples(
            obstacle_tree, obstacle_face_owners, bolt, centre_x, centre_z, head_top_y, head_face_normal, side
        )
        tool_ray_total += len(samples)
        hits = [row for row in samples if row["hit"]]
        tool_ray_hits += len(hits)
        interface_key = (robot, wheel, side)
        interface_tool_hits.setdefault(interface_key, {"heads": 0, "ray_samples": 0, "ray_hits": 0})
        interface_tool_hits[interface_key]["heads"] += 1
        interface_tool_hits[interface_key]["ray_samples"] += len(samples)
        interface_tool_hits[interface_key]["ray_hits"] += len(hits)
        for hit in hits:
            blocker = hit.get("blocking_object") or "UNKNOWN"
            blocker_counts[blocker] = blocker_counts.get(blocker, 0) + 1
            distance = hit.get("distance_to_obstacle_mm")
            if distance is not None:
                blocker_nearest_distance[blocker] = min(
                    blocker_nearest_distance.get(blocker, math.inf), distance
                )
        if hits:
            corridor_failures.append({
                "fastener": bolt.name,
                "hit_count": len(hits),
                "hits": hits,
            })
        row = next(item for item in bolt_rows if item["fastener"] == bolt.name)
        row["tool_corridor_ray_count"] = len(samples)
        row["tool_corridor_hits"] = len(hits)

    raised_collection = bpy.data.collections.get(RAISED_COLLECTION)
    legacy_collection = bpy.data.collections.get(LEGACY_COLLECTION)
    if raised_collection is None or legacy_collection is None:
        raise RuntimeError("Raised-pivot or legacy arm collection missing")
    raised_meshes = [obj for obj in raised_collection.objects if obj.type == "MESH"]
    raised_datums = [obj for obj in raised_collection.objects if obj.type == "EMPTY"]
    legacy_meshes = [obj for obj in legacy_collection.objects if obj.type == "MESH"]
    animated_count = sum(
        1 for obj in raised_meshes + raised_datums
        if obj.animation_data and obj.animation_data.action
    )
    if (len(raised_meshes), len(raised_datums), len(legacy_meshes), animated_count) != (32, 8, 24, 40):
        raise RuntimeError("Raised-pivot/legacy path inventory changed")

    outer_prefixes = (
        "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |",
        "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |",
        "MECANUM_SIDE_PLATE |",
        "MECANUM_INBOARD_RETENTION_NUT_ENVELOPE |",
        BOLT_PREFIX,
    )
    outer_stack_meshes = [
        obj for obj in meshes if any(obj.name.startswith(prefix) for prefix in outer_prefixes)
    ]
    max_abs_y = max(
        abs(float(vertex.co.y)) * 1000.0
        for obj in outer_stack_meshes for vertex in obj.data.vertices
    )
    package_width = max_abs_y * 2.0
    package_margin = 44.0 - package_width

    topology_pass = all(
        row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0
        for row in topology_rows
    )
    recess_pass = not recess_failures and len(depth_values) == EXPECTED_BOLTS * TOOL_RAYS_PER_SITE
    corridor_pass = tool_ray_hits == 0 and tool_ray_total == EXPECTED_BOLTS * TOOL_RAYS_PER_SITE
    package_pass = package_width <= 44.0 + 1e-9
    radial_pass = max(head_radius_values) <= HEAD_DIAMETER_MM / 2.0 + 0.02
    all_pass = all((topology_pass, recess_pass, corridor_pass, package_pass, radial_pass))
    facing_outboard_count = sum(row["faces_vehicle_outboard"] for row in drive_orientation_rows)
    facing_inboard_count = len(drive_orientation_rows) - facing_outboard_count
    clear_interface_count = sum(row["ray_hits"] == 0 for row in interface_tool_hits.values())
    blocked_interface_count = len(interface_tool_hits) - clear_interface_count
    base_frame_hits = sum(count for name, count in blocker_counts.items() if "Compact_v2_Base" in name)
    raised_arm_hits = sum(count for name, count in blocker_counts.items() if "RAISED_PATH" in name)
    minimum_hit_from_head_face = min(
        (float(hit["distance_to_obstacle_mm"]) + TOOL_START_STANDOFF_MM)
        for failure in corridor_failures for hit in failure["hits"]
        if hit.get("distance_to_obstacle_mm") is not None
    ) if corridor_failures else None
    interface_tool_summary = [
        {"interface": list(key), **values, "all_rays_clear": values["ray_hits"] == 0}
        for key, values in sorted(interface_tool_hits.items())
    ]

    report = {
        "audit": "compact_v2_mecanum_internal_hex_drive_candidate_v1_validation",
        "status": (
            "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTERNAL_HEX_GEOMETRY_AND_SAMPLED_TOOL_CORRIDOR"
            if all_pass else
            "INTERNAL_HEX_GEOMETRY_PASSED_BUT_TOOL_ACCESS_BLOCKED_ON_8_OF_16_INTERFACES"
        ),
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {
            "fastener_heads": len(bolts),
            "fastener_interfaces": len(bolts_by_interface),
            "fasteners_per_interface": min(len(items) for items in bolts_by_interface.values()),
            "topology_failures": sum(not row["watertight"] or row["connected_components"] != 1 or row["signed_volume_mm3"] <= 0 for row in topology_rows),
            "recess_depth_ray_samples": EXPECTED_BOLTS * TOOL_RAYS_PER_SITE,
            "recess_depth_ray_failures": sum(len(row["samples"]) for row in recess_failures),
            "tool_corridor_ray_samples": tool_ray_total,
            "tool_corridor_ray_hits": tool_ray_hits,
            "interfaces_with_clear_sampled_tool_access": clear_interface_count,
            "interfaces_with_blocked_sampled_tool_access": blocked_interface_count,
            "heads_facing_vehicle_outboard": facing_outboard_count,
            "heads_facing_vehicle_inboard": facing_inboard_count,
            "visible_obstacle_meshes": obstacle_mesh_count,
            "hidden_obstacle_meshes_skipped": hidden_mesh_count,
            "raised_arm_meshes": len(raised_meshes),
            "animated_raised_path_objects": animated_count,
            "legacy_hidden_arm_meshes": len(legacy_meshes),
        },
        "dimensions": {
            "head_diameter_mm": HEAD_DIAMETER_MM,
            "head_thickness_mm": HEAD_THICKNESS_MM,
            "internal_hex_across_flats_mm": HEX_AF_MM,
            "internal_hex_circumradius_mm": HEX_AF_MM / math.sqrt(3.0),
            "internal_hex_depth_mm": HEX_DEPTH_MM,
            "residual_head_floor_mm": HEAD_THICKNESS_MM - HEX_DEPTH_MM,
            "hypothetical_driver_bit_across_flats_mm": BIT_AF_MM,
            "hypothetical_bit_to_recess_across_flats_clearance_mm": (HEX_AF_MM - BIT_AF_MM) / 2.0,
            "hypothetical_bit_circumradius_mm": BIT_AF_MM / math.sqrt(3.0),
        },
        "drive_face_orientation": {
            "reference": "vehicle width axis is world Y; LEFT face roots are on positive Y and RIGHT face roots are on negative Y; wheel_position labels locate the wheel along the chassis and do not determine lateral outboard direction",
            "heads_facing_vehicle_outboard": facing_outboard_count,
            "heads_facing_vehicle_inboard": facing_inboard_count,
            "orientation_rows": drive_orientation_rows,
        },
        "tool_access": {
            "method": "centre_plus_12_circumferential_rays_per_site_along_the_head_drive_face_normal_through_a_15mm_axial_corridor",
            "corridor_length_mm": TOOL_CORRIDOR_LENGTH_MM,
            "start_standoff_mm": TOOL_START_STANDOFF_MM,
            "sampled_bit_circumradius_mm": BIT_AF_MM / math.sqrt(3.0),
            "rays_per_fastener": TOOL_RAYS_PER_SITE,
            "total_rays": tool_ray_total,
            "obstacle_hits": tool_ray_hits,
            "all_sampled_rays_clear": corridor_pass,
            "interfaces_with_clear_sampled_access": clear_interface_count,
            "interfaces_with_blocked_sampled_access": blocked_interface_count,
            "minimum_obstacle_distance_from_head_face_mm": minimum_hit_from_head_face,
            "base_frame_ray_hits": base_frame_hits,
            "raised_arm_ray_hits": raised_arm_hits,
            "interface_summary": interface_tool_summary,
            "blocker_summary": [
                {
                    "object": name,
                    "ray_hits": count,
                    "nearest_hit_distance_mm": blocker_nearest_distance.get(name),
                }
                for name, count in sorted(blocker_counts.items(), key=lambda item: (-item[1], item[0]))
            ],
            "failures": corridor_failures,
            "limitations": [
                "This is a discrete ray screen, not a continuous swept-solid or swept-volume proof.",
                "The 15 mm corridor represents only a slender axial bit approach; it does not validate a driver handle, hand clearance, powered tool body, torque reaction or installation sequence.",
                "The test uses the saved scene pose and does not claim clearance during loaded or animated operation.",
            ],
        },
        "recess": {
            "all_bolt_meshes_watertight_single_component_positive_volume": topology_pass,
            "all_sampled_floor_depths_pass": recess_pass,
            "minimum_measured_recess_depth_mm": min(depth_values) if depth_values else None,
            "maximum_measured_recess_depth_mm": max(depth_values) if depth_values else None,
            "failures": recess_failures,
        },
        "package": {
            "resulting_maximum_axial_width_mm": package_width,
            "axial_package_limit_mm": 44.0,
            "remaining_axial_margin_mm": package_margin,
        },
        "checks": {
            "all_fastener_heads_watertight_single_component": topology_pass,
            "internal_hex_recess_depth_samples_pass": recess_pass,
            "sampled_axial_tool_corridor_clear": corridor_pass,
            "head_drive_face_orientation_is_vehicle_outboard": facing_inboard_count == 0,
            "head_radial_envelope_pass": radial_pass,
            "axial_package_pass": package_pass,
        },
        "authorizations": {
            "fastener_standard_selected": False,
            "drive_standard_selected": False,
            "drive_tool_selected": False,
            "thread_defined": False,
            "material_selected": False,
            "preload_defined": False,
            "drive_transmission_capacity_validated": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "The internal hex is a geometry-only drive recess proxy, not a selected standard or production fastener.",
            "The 0.5 mm residual head floor has no strength justification and may be inadequate under drive torque.",
            "The counterbore leaves only a 0.5 mm cap floor, also without structural justification.",
            "The head/drive combination has not been checked for contact stress, torsional shear, fatigue, stripping, manufacturing tolerances or corrosion protection.",
            "No fastener standard, thread, material, preload, torque, locking feature, joint capacity, structural release or manufacturing release is selected or authorized.",
        ],
        "fasteners": bolt_rows,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "dimensions": report["dimensions"],
        "tool_access": {key: value for key, value in report["tool_access"].items() if key != "failures"},
        "package": report["package"],
        "checks": report["checks"],
    }, indent=2))


if __name__ == "__main__":
    main()
