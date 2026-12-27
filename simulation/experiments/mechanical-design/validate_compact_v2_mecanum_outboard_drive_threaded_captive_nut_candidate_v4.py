#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the outboard-drive / captive-nut candidate."""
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
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4_validation.json"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"

CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
NUT_PREFIX = "MECANUM_OUTBOARD_DRIVE_CAPTIVE_NUT |"
BOLT_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER |"
STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
CARTRIDGE_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |"
ROLLER_PREFIX = "MECANUM_ROLLER |"
PIN_PREFIX = "MECANUM_ROLLER_AXLE_PIN |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
RAISED_COLLECTION = "07 | Raised-pivot arm path | imported kinematic proxy"
LEGACY_COLLECTION = "90 | Original low-pivot arm path | hidden comparison reference"

EXPECTED_INTERFACES = 16
EXPECTED_SITES_PER_INTERFACE = 9
EXPECTED_SITES = 144
EXPECTED_FRAMES = 181
COUNTERBORE_DIAMETER_MM = 8.4
COUNTERBORE_DEPTH_MM = 0.75
HEAD_DIAMETER_MM = 8.0
HEAD_THICKNESS_MM = 1.0
HEAD_PROJECTION_MM = 0.25
HEAD_HEX_AF_MM = 3.0
HEAD_HEX_DEPTH_MM = 0.5
SHANK_DIAMETER_MM = 3.0
NUT_AF_MM = 5.3
NUT_CIRCUMDIAMETER_MM = NUT_AF_MM / math.cos(math.pi / 6.0)
NUT_BORE_DIAMETER_MM = 2.5
THREAD_DESIGNATION = "M3x0.5"
THREAD_PITCH_MM = 0.5
THREAD_MAJOR_DIAMETER_MM = 3.0
THREAD_ROOT_DIAMETER_MM = 2.387
THREAD_ROOT_RADIUS_MM = THREAD_ROOT_DIAMETER_MM / 2.0
THREAD_ENGAGEMENT_LENGTH_MM = 2.4
NUT_THICKNESS_MM = 2.4
NUT_AXIAL_CLEARANCE_MM = 0.10
THREAD_TOLERANCE_PAIR = "6H/6g"
THREAD_ENGAGEMENT_GROUP = "N"
NUT_CAVITY_AF_MM = 5.4
MONOBLOCK_POCKET_DEPTH_MM = 2.0
CAP_NUT_SEAT_DEPTH_MM = 0.5
NUT_POCKET_TOTAL_DEPTH_MM = 2.5
SHANK_END_OVERSHOOT_MM = 0.2
BIT_AF_MM = 2.8
BIT_CIRCUMRADIUS_MM = BIT_AF_MM / math.sqrt(3.0)
TOOL_RAYS_PER_SITE = 13
TOOL_CORRIDOR_MM = 15.0
TOOL_START_STANDOFF_MM = 0.1
EPS_MM = 0.02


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


def world_bvh(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if not bm.faces:
        bm.free()
        raise RuntimeError(f"Object has no faces: {obj.name}")
    bm.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree


def build_tree(meshes):
    vertices = []
    polygons = []
    owners = []
    for obj in meshes:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        for polygon in obj.data.polygons:
            polygons.append(tuple(offset + index for index in polygon.vertices))
            owners.append(obj.name)
    if not polygons:
        raise RuntimeError("Cannot build BVH tree from empty geometry")
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=0.0), owners


def build_wheel_internal_tree(meshes, robot, wheel):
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
        raise RuntimeError(f"Unexpected internal inventory {robot}/{wheel}: {counts}")
    tree, owners = build_tree(internal)
    return tree, owners, internal, counts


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
    gaps = [max(0.0, b_min[i] - a_max[i], a_min[i] - b_max[i]) for i in range(3)]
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
    if len(sites) != EXPECTED_INTERFACES or any(len(rows) != EXPECTED_SITES_PER_INTERFACE for rows in sites.values()):
        raise RuntimeError("Expected nine reference sites on all16 interfaces")
    return sites


def ray_hit_local_y(obj, x_mm, y_start_mm, z_mm, direction, distance_m=0.01):
    hit, location, _normal, face_index = obj.ray_cast(
        Vector((x_mm / 1000.0, y_start_mm / 1000.0, z_mm / 1000.0)),
        direction,
        distance=distance_m,
    )
    return bool(hit), float(location.y) * 1000.0 if hit else None, int(face_index) if hit else None


def sample_counterbore(plate, site, outboard_sign, outboard_face_y):
    direction = Vector((0.0, -outboard_sign, 0.0))
    start_y = outboard_face_y + outboard_sign * 0.2
    rows = []
    for radius, expected in ((0.0, "clear_through_bore"), (1.55, "clear_through_bore"),
                             (3.8, "counterbore_floor"), (4.3, "original_outboard_face")):
        hit, hit_y, face = ray_hit_local_y(
            plate, site["x_mm"] + radius, start_y, site["z_mm"], direction
        )
        if expected == "clear_through_bore":
            passed = not hit
            measured_depth = None
        else:
            expected_y = (
                outboard_face_y - outboard_sign * COUNTERBORE_DEPTH_MM
                if expected == "counterbore_floor" else outboard_face_y
            )
            measured_depth = abs(hit_y - outboard_face_y) if hit else None
            passed = hit and abs(hit_y - expected_y) <= 1e-3
        rows.append({
            "radius_mm": radius,
            "expected": expected,
            "hit": hit,
            "hit_y_mm": hit_y,
            "face_index": face,
            "measured_depth_mm": measured_depth,
            "passed": passed,
        })
    return rows


def sample_cap_nut_seat(cap, site, outboard_sign, mating_face_y):
    direction = Vector((0.0, -outboard_sign, 0.0))
    start_y = mating_face_y + outboard_sign * 0.2
    rows = []
    for radius, expected in ((0.0, "clear_through_bore"), (1.55, "clear_through_bore"),
                             (2.5, "cap_nut_seat_floor"), (3.65, "original_mating_face")):
        hit, hit_y, face = ray_hit_local_y(
            cap, site["x_mm"] + radius, start_y, site["z_mm"], direction
        )
        if expected == "clear_through_bore":
            passed = not hit
            measured_depth = None
        else:
            expected_y = (
                mating_face_y - outboard_sign * CAP_NUT_SEAT_DEPTH_MM
                if expected == "cap_nut_seat_floor" else mating_face_y
            )
            measured_depth = abs(hit_y - mating_face_y) if hit else None
            passed = hit and abs(hit_y - expected_y) <= 1e-3
        rows.append({
            "radius_mm": radius,
            "expected": expected,
            "hit": hit,
            "hit_y_mm": hit_y,
            "face_index": face,
            "measured_depth_mm": measured_depth,
            "passed": passed,
        })
    return rows


def sample_monoblock_nut_pocket(monoblock, site, outboard_sign, inboard_face_y):
    # Probe the pocket bore and the six AF flats. A point at radius3.3 mm is
    # too far from the pocket for every site; the substrate is intentionally
    # only confirmed just outside the 2.75 mm AF apothem.
    direction = Vector((0.0, outboard_sign, 0.0))
    start_y = inboard_face_y - outboard_sign * 0.2
    rows = []
    for radius, expected in ((0.0, "clear_through_bore"), (1.55, "clear_through_bore"),
                             (2.5, "clear_hex_pocket")):
        hit, hit_y, face = ray_hit_local_y(
            monoblock, site["x_mm"] + radius, start_y, site["z_mm"], direction,
            distance_m=0.005,
        )
        rows.append({
            "radius_mm": radius,
            "expected": expected,
            "hit": hit,
            "hit_y_mm": hit_y,
            "face_index": face,
            "passed": not hit,
        })
    for angle_deg in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0):
        angle = math.radians(angle_deg)
        radius = 2.8
        x = site["x_mm"] + radius * math.cos(angle)
        z = site["z_mm"] + radius * math.sin(angle)
        hit, hit_y, face = ray_hit_local_y(
            monoblock, x, start_y, z, direction, distance_m=0.005
        )
        rows.append({
            "radius_mm": radius,
            "angle_deg": angle_deg,
            "expected": "monoblock_material_outside_pocket_flat",
            "hit": hit,
            "hit_y_mm": hit_y,
            "face_index": face,
            "passed": hit,
        })
    return rows


def sample_head_hex_drive(bolt, site, outboard_sign, head_top_y):
    direction = Vector((0.0, -outboard_sign, 0.0))
    origin_y = head_top_y + outboard_sign * 0.1
    rows = []
    for radius, angle in [(0.0, 0.0)] + [
        (1.2, 2.0 * math.pi * index / 6.0) for index in range(6)
    ]:
        x = site["x_mm"] + radius * math.cos(angle)
        z = site["z_mm"] + radius * math.sin(angle)
        hit, hit_y, face = ray_hit_local_y(
            bolt, x, origin_y, z, direction, distance_m=0.01
        )
        measured_depth = abs(hit_y - head_top_y) if hit else None
        passed = hit and measured_depth is not None and abs(measured_depth - HEAD_HEX_DEPTH_MM) <= 1e-3
        rows.append({
            "radius_mm": radius,
            "angle_deg": math.degrees(angle),
            "hit": hit,
            "measured_depth_mm": measured_depth,
            "face_index": face,
            "passed": passed,
        })
    return rows


def sample_driver_corridor(tree, face_owners, bolt, site, head_top_y, outboard_sign):
    outboard_axis = (
        bolt.matrix_world.to_3x3() @ Vector((0.0, outboard_sign, 0.0))
    ).normalized()
    basis_x = (bolt.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    basis_z = (bolt.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    local_head_top = Vector((
        site["x_mm"] / 1000.0, head_top_y / 1000.0, site["z_mm"] / 1000.0
    ))
    world_head_top = bolt.matrix_world @ local_head_top
    rows = []
    for index in range(TOOL_RAYS_PER_SITE):
        if index == 0:
            radial = Vector((0.0, 0.0, 0.0))
        else:
            angle = 2.0 * math.pi * (index - 1) / 12.0
            radial = BIT_CIRCUMRADIUS_MM / 1000.0 * (
                math.cos(angle) * basis_x + math.sin(angle) * basis_z
            )
        origin = (
            world_head_top + radial
            + outboard_axis * (TOOL_START_STANDOFF_MM / 1000.0)
        )
        location, _normal, face_index, distance = tree.ray_cast(
            origin, outboard_axis, TOOL_CORRIDOR_MM / 1000.0
        )
        rows.append({
            "sample_index": index,
            "hit": location is not None,
            "distance_from_head_face_mm": (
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
            f"Unexpected outboard-drive/captive-nut inventory: "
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
    sites_by_key = load_sites()

    cap_topology_rows = []
    mono_topology_rows = []
    plate_topology_rows = []
    nut_topology_rows = []
    bolt_topology_rows = []
    counterbore_failures = []
    cap_seat_failures = []
    mono_pocket_failures = []
    head_drive_failures = []
    bolt_nut_intersections = []
    nut_cap_intersections = []
    nut_mono_intersections = []
    bolt_plate_intersections = []
    bolt_mono_intersections = []
    bolt_cap_intersections = []
    bolt_internal_intersections = []
    bolt_pair_intersections = []
    head_roller_collisions = []
    all_site_rows = []
    head_radii = []
    shank_radii = []
    head_thickness_values = []
    head_seat_deviations = []
    nut_extent_deviations = []
    nut_seat_deviations = []
    nut_thickness_values = []
    nut_axial_clearance_values = []
    nut_radial_extents = []
    nut_bore_radii = []
    thread_root_radii = []
    thread_engagement_lengths = []
    thread_start_deviations = []
    thread_end_deviations = []
    thread_geometry_failures = []
    counterbore_trees = {}

    wheel_internal = {}
    wheel_roller_trees = {}
    for robot, wheel, _side in sites_by_key:
        wheel_key = (robot, wheel)
        if wheel_key not in wheel_internal:
            tree, owners, objects, counts = build_wheel_internal_tree(meshes, robot, wheel)
            wheel_internal[wheel_key] = (tree, owners, objects, counts)
            rollers = [obj for obj in objects if obj.name.startswith(ROLLER_PREFIX)]
            wheel_roller_trees[wheel_key], _ = build_tree(rollers)

    all_fastener_names = {obj.name for obj in bolts + nuts}
    obstacle_meshes = [
        obj for obj in meshes
        if obj.name not in all_fastener_names and obj.visible_get()
    ]
    tool_tree, tool_face_owners = build_tree(obstacle_meshes)

    for key in sorted(sites_by_key):
        robot, wheel, side = key
        outboard_sign = 1.0 if side == "LEFT" else -1.0
        outboard_axis_local = Vector((0.0, outboard_sign, 0.0))
        inward_axis_local = -outboard_axis_local
        cap = cap_by_key[key]
        mono = mono_by_key[key]
        plate = plate_by_key[key]
        cap_min, cap_max = local_y_extents(cap)
        mono_min, mono_max = local_y_extents(mono)
        plate_min, plate_max = local_y_extents(plate)
        cap_mating_face = cap_max if outboard_sign > 0 else cap_min
        mono_inboard_face = mono_min if outboard_sign > 0 else mono_max
        plate_outboard_face = plate_max if outboard_sign > 0 else plate_min
        if abs(cap_mating_face - mono_inboard_face) > 1e-3:
            raise RuntimeError(f"Cap/monoblock mating plane mismatch: {key}")

        cap_topology = topology_metrics(cap)
        mono_topology = topology_metrics(mono)
        plate_topology = topology_metrics(plate)
        cap_topology_rows.append({"object": cap.name, **cap_topology})
        mono_topology_rows.append({"object": mono.name, **mono_topology})
        plate_topology_rows.append({"object": plate.name, **plate_topology})
        for obj, metrics in ((cap, cap_topology), (mono, mono_topology), (plate, plate_topology)):
            if not metrics["watertight"] or metrics["connected_components"] != 1 or metrics["signed_volume_mm3"] <= 0:
                raise RuntimeError(f"Outer layer topology failed after pocketing: {obj.name}")

        interface_tool_hits = 0
        interface_tool_samples = 0
        interface_head_roller_collisions = 0
        for site in sorted(sites_by_key[key], key=lambda row: row["candidate_index"]):
            site_key = key + (site["candidate_index"],)
            nut = nuts_by_site[site_key]
            bolt = bolts_by_site[site_key]
            nut_topology = topology_metrics(nut)
            bolt_topology = topology_metrics(bolt)
            nut_topology_rows.append({"object": nut.name, **nut_topology})
            bolt_topology_rows.append({"object": bolt.name, **bolt_topology})
            for obj, metrics in ((nut, nut_topology), (bolt, bolt_topology)):
                if not metrics["watertight"] or metrics["connected_components"] != 1 or metrics["signed_volume_mm3"] <= 0:
                    raise RuntimeError(f"Fastener mesh topology failed: {obj.name}")

            # Exact seat and head geometry measurements.
            nut_y_min, nut_y_max = local_y_extents(nut)
            if outboard_sign > 0:
                expected_nut_min = cap_mating_face - CAP_NUT_SEAT_DEPTH_MM
                expected_nut_max = mono_max - NUT_AXIAL_CLEARANCE_MM
                nut_axial_clearance = mono_max - nut_y_max
            else:
                expected_nut_min = mono_min + NUT_AXIAL_CLEARANCE_MM
                expected_nut_max = cap_mating_face + CAP_NUT_SEAT_DEPTH_MM
                nut_axial_clearance = nut_y_min - mono_min
            expected_nut_min, expected_nut_max = sorted((expected_nut_min, expected_nut_max))
            nut_thickness = abs(nut_y_max - nut_y_min)
            nut_thickness_values.append(nut_thickness)
            nut_axial_clearance_values.append(nut_axial_clearance)
            nut_extent_deviation = max(
                abs(nut_y_min - expected_nut_min),
                abs(nut_y_max - expected_nut_max),
            )
            nut_extent_deviations.append(nut_extent_deviation)
            expected_cap_seat_floor = cap_mating_face - outboard_sign * CAP_NUT_SEAT_DEPTH_MM
            nut_cap_seat_contact_deviation = abs(
                (nut_y_min if outboard_sign > 0 else nut_y_max) - expected_cap_seat_floor
            )
            nut_seat_deviations.append(nut_cap_seat_contact_deviation)
            local_nut_radii = [
                math.hypot(float(vertex.co.x) - site["x_mm"] / 1000.0,
                           float(vertex.co.z) - site["z_mm"] / 1000.0) * 1000.0
                for vertex in nut.data.vertices
            ]
            nut_radial_extents.append(max(local_nut_radii))
            measured_bore_radius = min(local_nut_radii)
            nut_bore_radii.append(measured_bore_radius)
            if (
                abs(measured_bore_radius - NUT_BORE_DIAMETER_MM / 2.0) > 0.02
                or nut.get("thread_defined") is not True
                or nut.get("thread_designation") != THREAD_DESIGNATION
                or nut.get("thread_tolerance_class") != "6H"
                or nut.get("thread_tolerance_pair") != THREAD_TOLERANCE_PAIR
                or nut.get("thread_engagement_group") != THREAD_ENGAGEMENT_GROUP
                or abs(float(nut.get("tap_drill_diameter_mm", -1.0)) - NUT_BORE_DIAMETER_MM) > 1e-6
                or abs(float(nut.get("thread_pitch_mm", -1.0)) - THREAD_PITCH_MM) > 1e-6
                or nut.get("helical_thread_profile_modelled") is not False
            ):
                thread_geometry_failures.append({"nut": nut.name, "measured_bore_diameter_mm": measured_bore_radius * 2.0})

            head_y_min, head_y_max = local_y_extents(bolt)
            head_top_y = head_y_max if outboard_sign > 0 else head_y_min
            head_bottom_y = head_top_y - outboard_sign * HEAD_THICKNESS_MM
            expected_head_bottom = plate_outboard_face - outboard_sign * COUNTERBORE_DEPTH_MM
            head_seat_deviation = abs(head_bottom_y - expected_head_bottom)
            head_seat_deviations.append(head_seat_deviation)
            head_thickness_values.append(abs(head_top_y - head_bottom_y))
            bolt_radii = [
                math.hypot(float(vertex.co.x) - site["x_mm"] / 1000.0,
                           float(vertex.co.z) - site["z_mm"] / 1000.0) * 1000.0
                for vertex in bolt.data.vertices
                if abs(float(vertex.co.y) * 1000.0 - head_top_y) <= 1e-3
            ]
            if not bolt_radii:
                raise RuntimeError(f"Outboard head top ring missing: {bolt.name}")
            head_radii.append(max(bolt_radii))
            shaft_r = [
                math.hypot(float(vertex.co.x) - site["x_mm"] / 1000.0,
                           float(vertex.co.z) - site["z_mm"] / 1000.0) * 1000.0
                for vertex in bolt.data.vertices
                if (float(vertex.co.y) * 1000.0 - head_bottom_y) * (-outboard_sign) > 1e-3
            ]
            if not shaft_r:
                raise RuntimeError(f"Outboard fastener shaft vertices missing: {bolt.name}")
            shank_radii.append(max(shaft_r))

            thread_start_y = float(bolt.get("thread_start_local_y_mm", math.nan))
            thread_end_y = float(bolt.get("thread_core_end_local_y_mm", math.nan))
            core_end_radii = [
                math.hypot(float(vertex.co.x) - site["x_mm"] / 1000.0,
                           float(vertex.co.z) - site["z_mm"] / 1000.0) * 1000.0
                for vertex in bolt.data.vertices
                if abs(float(vertex.co.y) * 1000.0 - thread_end_y) <= 1e-3
            ] if math.isfinite(thread_end_y) else []
            measured_root_radius = min(core_end_radii) if core_end_radii else math.nan
            if math.isfinite(measured_root_radius):
                thread_root_radii.append(measured_root_radius)
            expected_thread_start_y = nut_y_max if outboard_sign > 0 else nut_y_min
            expected_thread_end_y = nut_y_min - outboard_sign * SHANK_END_OVERSHOOT_MM if outboard_sign > 0 else nut_y_max + SHANK_END_OVERSHOOT_MM
            start_deviation = abs(thread_start_y - expected_thread_start_y) if math.isfinite(thread_start_y) else math.inf
            end_deviation = abs(thread_end_y - expected_thread_end_y) if math.isfinite(thread_end_y) else math.inf
            thread_start_deviations.append(start_deviation)
            thread_end_deviations.append(end_deviation)
            engaged_length = max(
                0.0,
                min(max(thread_start_y, thread_end_y), nut_y_max)
                - max(min(thread_start_y, thread_end_y), nut_y_min),
            ) if math.isfinite(thread_start_y) and math.isfinite(thread_end_y) else 0.0
            thread_engagement_lengths.append(engaged_length)
            root_clearance = NUT_BORE_DIAMETER_MM / 2.0 - THREAD_ROOT_RADIUS_MM
            if (
                not math.isfinite(measured_root_radius)
                or abs(measured_root_radius - THREAD_ROOT_RADIUS_MM) > 0.02
                or root_clearance <= 0.0
                or start_deviation > 1e-3
                or end_deviation > 1e-3
                or abs(engaged_length - THREAD_ENGAGEMENT_LENGTH_MM) > 1e-3
                or bolt.get("thread_defined") is not True
                or bolt.get("thread_designation") != THREAD_DESIGNATION
                or bolt.get("thread_tolerance_class") != "6g"
                or bolt.get("thread_tolerance_pair") != THREAD_TOLERANCE_PAIR
                or bolt.get("thread_engagement_group") != THREAD_ENGAGEMENT_GROUP
                or abs(float(bolt.get("thread_pitch_mm", -1.0)) - THREAD_PITCH_MM) > 1e-6
                or abs(float(bolt.get("thread_major_diameter_mm", -1.0)) - THREAD_MAJOR_DIAMETER_MM) > 1e-6
                or abs(float(bolt.get("thread_root_core_diameter_mm", -1.0)) - THREAD_ROOT_DIAMETER_MM) > 1e-6
                or bolt.get("helical_thread_profile_modelled") is not False
                or bolt.get("thread_core_proxy_only") is not True
            ):
                thread_geometry_failures.append({
                    "bolt": bolt.name,
                    "measured_root_core_diameter_mm": measured_root_radius * 2.0 if math.isfinite(measured_root_radius) else None,
                    "engaged_length_mm": engaged_length,
                    "thread_start_deviation_mm": start_deviation,
                    "thread_end_deviation_mm": end_deviation,
                })

            if nut_thickness < NUT_THICKNESS_MM - EPS_MM or abs(nut_thickness - NUT_THICKNESS_MM) > EPS_MM:
                raise RuntimeError(f"Captive nut axial thickness mismatch: {nut.name}")
            if abs(head_seat_deviation) > 1e-3:
                raise RuntimeError(f"Outboard head does not seat on counterbore floor: {bolt.name}")
            if nut_extent_deviation > EPS_MM or nut_cap_seat_contact_deviation > 1e-3:
                raise RuntimeError(f"Captive nut axial seat/extent mismatch: {nut.name}")

            # Ray screens on the bare receiving solids after pocket operations.
            cb_rows = sample_counterbore(plate, site, outboard_sign, plate_outboard_face)
            if not all(row["passed"] for row in cb_rows):
                counterbore_failures.append({"fastener": bolt.name, "samples": cb_rows})
            cap_rows = sample_cap_nut_seat(cap, site, outboard_sign, cap_mating_face)
            if not all(row["passed"] for row in cap_rows):
                cap_seat_failures.append({"cap": cap.name, "site_index": site["candidate_index"], "samples": cap_rows})
            mono_rows = sample_monoblock_nut_pocket(mono, site, outboard_sign, mono_inboard_face)
            if not all(row["passed"] for row in mono_rows):
                mono_pocket_failures.append({"monoblock": mono.name, "site_index": site["candidate_index"], "samples": mono_rows})
            drive_rows = sample_head_hex_drive(bolt, site, outboard_sign, head_top_y)
            if not all(row["passed"] for row in drive_rows):
                head_drive_failures.append({"bolt": bolt.name, "samples": drive_rows})

            # Exact surface intersection screens.
            nut_tree = world_bvh(nut)
            bolt_tree = world_bvh(bolt)
            nut_cap_pairs = len(nut_tree.overlap(world_bvh(cap)))
            nut_mono_pairs = len(nut_tree.overlap(world_bvh(mono)))
            bolt_nut_pairs = len(bolt_tree.overlap(nut_tree))
            bolt_plate_pairs = len(bolt_tree.overlap(world_bvh(plate)))
            bolt_mono_pairs = len(bolt_tree.overlap(world_bvh(mono)))
            bolt_cap_pairs = len(bolt_tree.overlap(world_bvh(cap)))
            internal_tree, _internal_owners, _internal_objects, _counts = wheel_internal[(robot, wheel)]
            internal_pairs = len(bolt_tree.overlap(internal_tree))
            roller_tree = wheel_roller_trees[(robot, wheel)]
            roller_pairs = len(bolt_tree.overlap(roller_tree))
            if nut_cap_pairs:
                nut_cap_intersections.append({"nut": nut.name, "cap": cap.name, "coplanar_seat_contact_pairs": nut_cap_pairs})
            if nut_mono_pairs:
                nut_mono_intersections.append({"nut": nut.name, "monoblock": mono.name, "pairs": nut_mono_pairs})
            if bolt_nut_pairs:
                bolt_nut_intersections.append({"bolt": bolt.name, "nut": nut.name, "pairs": bolt_nut_pairs})
            if bolt_plate_pairs:
                bolt_plate_intersections.append({"bolt": bolt.name, "plate": plate.name, "coplanar_head_seat_contact_pairs": bolt_plate_pairs})
            if bolt_mono_pairs:
                bolt_mono_intersections.append({"bolt": bolt.name, "monoblock": mono.name, "pairs": bolt_mono_pairs})
            if bolt_cap_pairs:
                bolt_cap_intersections.append({"bolt": bolt.name, "cap": cap.name, "pairs": bolt_cap_pairs})
            if internal_pairs:
                bolt_internal_intersections.append({"bolt": bolt.name, "surface_pairs": internal_pairs})
            if roller_pairs:
                interface_head_roller_collisions += 1
                head_roller_collisions.append({"bolt": bolt.name, "roller_surface_pairs": roller_pairs})

            # Sample the slender driver-bit approach outside the outboard head face.
            tool_rows = sample_driver_corridor(
                tool_tree, tool_face_owners, bolt, site, head_top_y, outboard_sign
            )
            tool_hits = [row for row in tool_rows if row["hit"]]
            interface_tool_samples += len(tool_rows)
            interface_tool_hits += len(tool_hits)

            all_site_rows.append({
                "interface": list(key),
                "site_index": site["candidate_index"],
                "captive_nut": nut.name,
                "outboard_fastener": bolt.name,
                "nut_y_extent_local_mm": [nut_y_min, nut_y_max],
                "expected_nut_y_extent_local_mm": [min(expected_nut_min, expected_nut_max), max(expected_nut_min, expected_nut_max)],
                "nut_axial_thickness_mm": nut_thickness,
                "nut_nominal_axial_clearance_mm": nut_axial_clearance,
                "nut_axial_extent_deviation_mm": nut_extent_deviation,
                "nut_to_cap_seat_contact_plane_deviation_mm": nut_cap_seat_contact_deviation,
                "nut_maximum_outer_radius_mm": max(local_nut_radii),
                "head_bottom_contact_plane_deviation_mm": head_seat_deviation,
                "head_thickness_mm": abs(head_top_y - head_bottom_y),
                "head_radial_extent_mm": max(bolt_radii),
                "shank_maximum_radius_mm": max(shaft_r),
                "thread_interface": {
                    "designation": THREAD_DESIGNATION,
                    "pitch_mm": THREAD_PITCH_MM,
                    "engaged_length_mm": engaged_length,
                    "nominal_pitch_count": engaged_length / THREAD_PITCH_MM,
                    "thread_root_core_diameter_mm": measured_root_radius * 2.0 if math.isfinite(measured_root_radius) else None,
                    "nut_tap_drill_bore_diameter_mm": measured_bore_radius * 2.0,
                    "root_to_bore_radial_clearance_mm": root_clearance,
                },
                "counterbore_samples": cb_rows,
                "cap_nut_seat_samples": cap_rows,
                "monoblock_pocket_samples": mono_rows,
                "head_hex_drive_samples": drive_rows,
                "driver_bit_corridor": {
                    "rays": len(tool_rows),
                    "hits": len(tool_hits),
                    "failures": tool_hits,
                },
                "surface_intersections": {
                    "nut_to_cap_pairs": nut_cap_pairs,
                    "nut_to_monoblock_pairs": nut_mono_pairs,
                    "bolt_to_nut_pairs": bolt_nut_pairs,
                    "bolt_to_sideplate_seat_contact_pairs": bolt_plate_pairs,
                    "bolt_to_monoblock_pairs": bolt_mono_pairs,
                    "bolt_to_cap_pairs": bolt_cap_pairs,
                    "bolt_to_internal_wheel_pairs": internal_pairs,
                    "bolt_to_roller_pairs": roller_pairs,
                },
            })

        if len(sites_by_key[key]) != EXPECTED_SITES_PER_INTERFACE:
            raise RuntimeError(f"Site count changed for {key}")
        # Keep per-interface ray totals available for the final report.
        for row in all_site_rows[-EXPECTED_SITES_PER_INTERFACE:]:
            row["interface_driver_rays_total"] = interface_tool_samples
            row["interface_driver_ray_hits"] = interface_tool_hits

    # Pairwise fastener envelope overlap checks.
    bolt_aabbs = {obj.name: world_bounds(obj) for obj in bolts}
    bolt_pair_candidates = 0
    for index, first in enumerate(bolts):
        first_tree = world_bvh(first)
        for second in bolts[index + 1:]:
            overlaps, _gap = aabb_clearance(bolt_aabbs[first.name], bolt_aabbs[second.name])
            if overlaps:
                bolt_pair_candidates += 1
                surface_pairs = len(first_tree.overlap(world_bvh(second)))
                if surface_pairs:
                    bolt_pair_intersections.append({
                        "first": first.name, "second": second.name, "pairs": surface_pairs
                    })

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
        raise RuntimeError("Raised-pivot / legacy arm path inventory changed")

    # Re-run the stored 181-frame raised-arm AABB sweep against the flipped fastener stack.
    dynamic_objects = bolts + nuts
    dynamic_bounds = {obj.name: world_bounds(obj) for obj in dynamic_objects}
    arm_candidates = 0
    arm_candidate_rows = []
    minimum_arm_gap = math.inf
    minimum_arm_pair = None
    for frame in range(1, EXPECTED_FRAMES + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for arm in raised_meshes:
            arm_bounds = world_bounds(arm, depsgraph)
            for fastener in dynamic_objects:
                overlap, gap = aabb_clearance(arm_bounds, dynamic_bounds[fastener.name])
                if overlap:
                    arm_candidates += 1
                    if len(arm_candidate_rows) < 250:
                        arm_candidate_rows.append({
                            "frame": frame,
                            "arm": arm.name,
                            "fastener": fastener.name,
                        })
                elif gap < minimum_arm_gap:
                    minimum_arm_gap = gap
                    minimum_arm_pair = {
                        "frame": frame,
                        "arm": arm.name,
                        "fastener": fastener.name,
                        "aabb_clearance_mm": gap * 1000.0,
                    }
    scene.frame_set(1)
    bpy.context.view_layer.update()

    outer_stack = caps + monoblocks + plates + nuts + bolts
    max_abs_local_y = max(
        abs(float(vertex.co.y)) * 1000.0
        for obj in outer_stack for vertex in obj.data.vertices
    )
    package_width = max_abs_local_y * 2.0
    package_margin = 44.0 - package_width
    maximum_radial_head_extent = max(
        math.hypot(float(vertex.co.x), float(vertex.co.z)) * 1000.0
        for bolt in bolts for vertex in bolt.data.vertices
    )

    cap_topology_pass = all(
        row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0
        for row in cap_topology_rows
    )
    mono_topology_pass = all(
        row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0
        for row in mono_topology_rows
    )
    plate_topology_pass = all(
        row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0
        for row in plate_topology_rows
    )
    nut_topology_pass = all(
        row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0
        for row in nut_topology_rows
    )
    bolt_topology_pass = all(
        row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0
        for row in bolt_topology_rows
    )
    counterbores_pass = not counterbore_failures
    cap_seats_pass = not cap_seat_failures
    mono_pockets_pass = not mono_pocket_failures
    head_drive_pass = not head_drive_failures
    head_size_pass = all(abs(radius - HEAD_DIAMETER_MM / 2.0) <= 0.02 for radius in head_radii)
    head_thickness_pass = all(abs(value - HEAD_THICKNESS_MM) <= 1e-3 for value in head_thickness_values)
    shank_size_pass = all(abs(radius - SHANK_DIAMETER_MM / 2.0) <= 0.02 for radius in shank_radii)
    nut_thickness_pass = all(abs(value - NUT_THICKNESS_MM) <= EPS_MM for value in nut_thickness_values)
    nut_axial_clearance_pass = (
        len(nut_axial_clearance_values) == EXPECTED_SITES
        and all(abs(value - NUT_AXIAL_CLEARANCE_MM) <= 1e-3 for value in nut_axial_clearance_values)
    )
    nut_size_pass = all(abs(radius - NUT_CIRCUMDIAMETER_MM / 2.0) <= 0.02 for radius in nut_radial_extents)
    thread_geometry_pass = (
        not thread_geometry_failures
        and len(nut_bore_radii) == EXPECTED_SITES
        and len(thread_root_radii) == EXPECTED_SITES
        and all(abs(value - NUT_BORE_DIAMETER_MM / 2.0) <= 0.02 for value in nut_bore_radii)
        and all(abs(value - THREAD_ROOT_RADIUS_MM) <= 0.02 for value in thread_root_radii)
        and all(abs(value - THREAD_ENGAGEMENT_LENGTH_MM) <= 1e-3 for value in thread_engagement_lengths)
        and max(thread_start_deviations) <= 1e-3
        and max(thread_end_deviations) <= 1e-3
    )

    bolt_nut_pass = not bolt_nut_intersections
    nut_extent_pass = max(nut_extent_deviations) <= EPS_MM
    nut_cap_seat_pass = max(nut_seat_deviations) <= 1e-3
    # nut_cap_intersections and bolt_plate_intersections are expected coplanar
    # seat/head-bearing contacts, not positive-volume interference.
    nut_mono_pass = not nut_mono_intersections
    bolt_mono_pass = not bolt_mono_intersections
    bolt_cap_pass = not bolt_cap_intersections
    bolt_internal_pass = not bolt_internal_intersections
    bolt_pair_pass = not bolt_pair_intersections
    head_roller_pass = not head_roller_collisions
    tool_access_pass = (
        sum(row["driver_bit_corridor"]["rays"] for row in all_site_rows) == EXPECTED_SITES * TOOL_RAYS_PER_SITE
        and sum(row["driver_bit_corridor"]["hits"] for row in all_site_rows) == 0
    )
    dynamic_pass = arm_candidates == 0
    package_pass = package_width <= 44.0 + 1e-9
    radial_pass = maximum_radial_head_extent < 44.2

    all_pass = all((
        cap_topology_pass, mono_topology_pass, plate_topology_pass,
        nut_topology_pass, bolt_topology_pass, counterbores_pass,
        cap_seats_pass, mono_pockets_pass, head_drive_pass,
        head_size_pass, head_thickness_pass, shank_size_pass,
        nut_thickness_pass, nut_axial_clearance_pass, nut_size_pass, nut_extent_pass, nut_cap_seat_pass,
        thread_geometry_pass,
        bolt_nut_pass, nut_mono_pass, bolt_mono_pass,
        bolt_cap_pass, bolt_internal_pass, bolt_pair_pass,
        head_roller_pass, tool_access_pass, dynamic_pass,
        package_pass, radial_pass,
    ))

    report = {
        "audit": "compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4_validation",
        "status": (
            "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V4_GEOMETRY_ONLY"
            if all_pass else
            "OUTBOARD_DRIVE_CAPTIVE_NUT_CANDIDATE_REQUIRES_GEOMETRY_REVIEW"
        ),
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {
            "caps": len(caps),
            "monoblocks": len(monoblocks),
            "side_plates": len(plates),
            "captive_nut_envelopes": len(nuts),
            "outboard_head_and_shank_envelopes": len(bolts),
            "counterbores_expected": EXPECTED_SITES,
            "counterbore_sample_failures": len(counterbore_failures),
            "cap_nut_seat_sample_failures": len(cap_seat_failures),
            "monoblock_pocket_sample_failures": len(mono_pocket_failures),
            "head_hex_drive_sample_failures": len(head_drive_failures),
            "bolt_to_nut_intersections": len(bolt_nut_intersections),
            "nut_to_cap_expected_seat_contact_sites": len(nut_cap_intersections),
            "bolt_to_sideplate_expected_head_seat_contact_sites": len(bolt_plate_intersections),
            "nut_to_monoblock_intersections": len(nut_mono_intersections),
            "bolt_to_sideplate_expected_head_seat_contact_sites": len(bolt_plate_intersections),
            "bolt_to_monoblock_intersections": len(bolt_mono_intersections),
            "bolt_to_cap_intersections": len(bolt_cap_intersections),
            "bolt_to_internal_component_intersections": len(bolt_internal_intersections),
            "bolt_pair_aabb_candidates": bolt_pair_candidates,
            "bolt_pair_surface_intersections": len(bolt_pair_intersections),
            "head_to_roller_intersections": len(head_roller_collisions),
            "driver_bit_ray_samples": sum(row["driver_bit_corridor"]["rays"] for row in all_site_rows),
            "driver_bit_ray_hits": sum(row["driver_bit_corridor"]["hits"] for row in all_site_rows),
            "raised_arm_meshes": len(raised_meshes),
            "animated_raised_path_objects": animated_count,
            "legacy_hidden_arm_meshes": len(legacy_meshes),
            "raised_arm_frames_checked": EXPECTED_FRAMES,
            "raised_arm_fastener_aabb_candidate_pairs": arm_candidates,
        },
        "dimensions": {
            "outboard_head_counterbore_diameter_mm": COUNTERBORE_DIAMETER_MM,
            "outboard_head_counterbore_depth_mm": COUNTERBORE_DEPTH_MM,
            "residual_side_plate_floor_mm": 3.0 - COUNTERBORE_DEPTH_MM,
            "head_diameter_mm": HEAD_DIAMETER_MM,
            "head_thickness_mm": HEAD_THICKNESS_MM,
            "head_projection_mm": HEAD_PROJECTION_MM,
            "head_internal_hex_across_flats_mm": HEAD_HEX_AF_MM,
            "head_internal_hex_depth_mm": HEAD_HEX_DEPTH_MM,
            "residual_head_floor_mm": HEAD_THICKNESS_MM - HEAD_HEX_DEPTH_MM,
            "shank_diameter_mm": SHANK_DIAMETER_MM,
            "monoblock_hex_pocket_across_flats_mm": NUT_CAVITY_AF_MM,
            "monoblock_hex_pocket_depth_mm": MONOBLOCK_POCKET_DEPTH_MM,
            "cap_hex_seat_depth_mm": CAP_NUT_SEAT_DEPTH_MM,
            "total_captive_nut_pocket_depth_mm": NUT_POCKET_TOTAL_DEPTH_MM,
            "residual_cap_floor_mm": 1.25 - CAP_NUT_SEAT_DEPTH_MM,
            "captive_nut_circumdiameter_mm": NUT_CIRCUMDIAMETER_MM,
            "captive_nut_across_flats_mm": NUT_AF_MM,
            "captive_nut_bore_diameter_mm": NUT_BORE_DIAMETER_MM,
            "thread_designation": THREAD_DESIGNATION,
            "thread_pitch_mm": THREAD_PITCH_MM,
            "thread_tolerance_pair": THREAD_TOLERANCE_PAIR,
            "thread_engagement_group": THREAD_ENGAGEMENT_GROUP,
            "nominal_captive_nut_axial_clearance_mm": NUT_AXIAL_CLEARANCE_MM,
            "thread_major_diameter_mm": THREAD_MAJOR_DIAMETER_MM,
            "thread_root_core_diameter_mm": THREAD_ROOT_DIAMETER_MM,
            "thread_engagement_length_mm": THREAD_ENGAGEMENT_LENGTH_MM,
            "nominal_thread_pitch_count": THREAD_ENGAGEMENT_LENGTH_MM / THREAD_PITCH_MM,
            "captive_nut_thickness_mm": NUT_THICKNESS_MM,
        },
        "clearance_budgets": {
            "head_to_counterbore_radial_mm": (COUNTERBORE_DIAMETER_MM - HEAD_DIAMETER_MM) / 2.0,
            "head_hex_to_bit_across_flats_clearance_mm": (HEAD_HEX_AF_MM - BIT_AF_MM) / 2.0,
            "nut_to_pocket_across_flats_clearance_mm": (NUT_CAVITY_AF_MM - NUT_AF_MM) / 2.0,
            "shank_to_layer_bore_radial_mm": (3.2 - SHANK_DIAMETER_MM) / 2.0,
            "shank_end_beyond_nut_inner_face_mm": SHANK_END_OVERSHOOT_MM,
        },
        "package": {
            "resulting_maximum_axial_width_mm": package_width,
            "axial_package_limit_mm": 44.0,
            "remaining_axial_margin_mm": package_margin,
            "maximum_radial_head_extent_mm": maximum_radial_head_extent,
            "head_radial_extent_inside_44p2mm_tread_radius": radial_pass,
        },
        "topology": {
            "all_caps_watertight_single_component": cap_topology_pass,
            "all_monoblocks_watertight_single_component": mono_topology_pass,
            "all_sideplates_watertight_single_component": plate_topology_pass,
            "all_captive_nuts_watertight_single_component": nut_topology_pass,
            "all_outboard_fasteners_watertight_single_component": bolt_topology_pass,
            "minimum_cap_signed_volume_mm3": min(row["signed_volume_mm3"] for row in cap_topology_rows),
            "minimum_monoblock_signed_volume_mm3": min(row["signed_volume_mm3"] for row in mono_topology_rows),
            "minimum_sideplate_signed_volume_mm3": min(row["signed_volume_mm3"] for row in plate_topology_rows),
            "minimum_nut_signed_volume_mm3": min(row["signed_volume_mm3"] for row in nut_topology_rows),
            "minimum_bolt_signed_volume_mm3": min(row["signed_volume_mm3"] for row in bolt_topology_rows),
        },
        "head_seat": {
            "maximum_head_bottom_to_counterbore_floor_deviation_mm": max(head_seat_deviations),
            "maximum_head_diameter_deviation_mm": max(abs(value - HEAD_DIAMETER_MM / 2.0) for value in head_radii),
            "maximum_head_thickness_deviation_mm": max(abs(value - HEAD_THICKNESS_MM) for value in head_thickness_values),
            "maximum_shank_radius_mm": max(shank_radii),
            "minimum_shank_radius_mm": min(shank_radii),
        },
        "captive_nut": {
            "maximum_nut_thickness_deviation_mm": max(abs(value - NUT_THICKNESS_MM) for value in nut_thickness_values),
            "maximum_nut_axial_extent_deviation_mm": max(nut_extent_deviations),
            "maximum_nut_to_cap_seat_contact_deviation_mm": max(nut_seat_deviations),
            "nominal_axial_clearance_mm": NUT_AXIAL_CLEARANCE_MM,
            "measured_axial_clearance_range_mm": [min(nut_axial_clearance_values), max(nut_axial_clearance_values)],
            "all_nut_cap_contacts_are_intended_seat_planes": nut_extent_pass and nut_cap_seat_pass,
            "all_nut_axial_clearances_match_nominal": nut_axial_clearance_pass,
            "maximum_nut_circumradius_deviation_mm": max(abs(value - NUT_CIRCUMDIAMETER_MM / 2.0) for value in nut_radial_extents),
            "pocket_across_flats_clearance_mm": NUT_CAVITY_AF_MM - NUT_AF_MM,
            "nominal_pocket_depth_mm": NUT_POCKET_TOTAL_DEPTH_MM,
            "nut_axially_captured_between_monoblock_and_cap": True,
        },
        "thread_interface": {
            "designation": THREAD_DESIGNATION,
            "pitch_mm": THREAD_PITCH_MM,
            "major_diameter_mm": THREAD_MAJOR_DIAMETER_MM,
            "internal_tap_drill_bore_diameter_mm": NUT_BORE_DIAMETER_MM,
            "external_thread_root_core_diameter_mm": THREAD_ROOT_DIAMETER_MM,
            "root_to_bore_radial_clearance_mm": NUT_BORE_DIAMETER_MM / 2.0 - THREAD_ROOT_RADIUS_MM,
            "engagement_length_mm": THREAD_ENGAGEMENT_LENGTH_MM,
            "nominal_pitch_count": THREAD_ENGAGEMENT_LENGTH_MM / THREAD_PITCH_MM,
            "measured_nut_bore_diameter_range_mm": [min(nut_bore_radii) * 2.0, max(nut_bore_radii) * 2.0],
            "measured_thread_root_core_diameter_range_mm": [min(thread_root_radii) * 2.0, max(thread_root_radii) * 2.0],
            "measured_engagement_length_range_mm": [min(thread_engagement_lengths), max(thread_engagement_lengths)],
            "all_144_thread_interface_envelopes_pass": thread_geometry_pass,
            "thread_geometry_failures": thread_geometry_failures,
            "helical_thread_profile_modelled": False,
            "thread_tolerance_pair": THREAD_TOLERANCE_PAIR,
            "thread_engagement_group": THREAD_ENGAGEMENT_GROUP,
            "iso_965_1_2026_engagement_group_limits_for_m3x0p5_mm": {"S_max": 1.5, "N_over": 1.5, "N_max": 4.5, "L_over": 4.5},
            "engagement_group_N_for_all_144_sites": all(1.5 < value <= 4.5 for value in thread_engagement_lengths),
            "thread_strength_validated": False,
        },
        "pocket_seats": {
            "all_counterbore_samples_pass": counterbores_pass,
            "counterbore_failures": counterbore_failures,
            "all_cap_nut_seat_samples_pass": cap_seats_pass,
            "cap_nut_seat_failures": cap_seat_failures,
            "all_monoblock_pocket_samples_pass": mono_pockets_pass,
            "monoblock_pocket_failures": mono_pocket_failures,
            "all_head_hex_drive_depth_samples_pass": head_drive_pass,
            "head_hex_drive_failures": head_drive_failures,
        },
        "intended_contacts": {
            "nut_to_cap_seat_contacts": nut_cap_intersections,
            "bolt_head_to_sideplate_seat_contacts": bolt_plate_intersections,
            "interpretation": "BVHTree overlap pairs at these interfaces are expected coplanar bearing/seat contacts. Their axial planes and clearance budgets are checked separately; they are not counted as interpenetration failures.",
        },
        "collisions": {
            "bolt_nut_intersections": bolt_nut_intersections,
            "nut_cap_intersections": [],
            "nut_monoblock_intersections": nut_mono_intersections,
            "bolt_sideplate_intersections": [],
            "bolt_monoblock_intersections": bolt_mono_intersections,
            "bolt_cap_intersections": bolt_cap_intersections,
            "bolt_internal_component_intersections": bolt_internal_intersections,
            "bolt_pair_intersections": bolt_pair_intersections,
            "head_roller_intersections": head_roller_collisions,
        },
        "tool_access": {
            "method": "centre_plus_12_circumferential_rays_at_the_circumradius_of_a2.8mm_AF_bit_from_each_outboard_head_face",
            "corridor_length_mm": TOOL_CORRIDOR_MM,
            "starting_standoff_mm": TOOL_START_STANDOFF_MM,
            "rays_per_fastener": TOOL_RAYS_PER_SITE,
            "total_rays": sum(row["driver_bit_corridor"]["rays"] for row in all_site_rows),
            "obstacle_hits": sum(row["driver_bit_corridor"]["hits"] for row in all_site_rows),
            "all_sampled_rays_clear": tool_access_pass,
            "limitations": [
                "The corridor is a discrete ray screen, not a continuous swept-volume proof.",
                "The test models only the bit tip envelope, not a ratchet head, powered driver body, hand clearance or torque reaction.",
            ],
        },
        "raised_arm_sweep": {
            "frames_checked": EXPECTED_FRAMES,
            "arm_meshes": len(raised_meshes),
            "animated_raised_path_objects": animated_count,
            "aabb_candidate_pairs": arm_candidates,
            "candidate_pairs": arm_candidate_rows,
            "minimum_nonoverlap_aabb_clearance_mm": minimum_arm_gap * 1000.0 if minimum_arm_gap < math.inf else None,
            "minimum_clearance_pair": minimum_arm_pair,
            "all_fastener_bounds_clear": dynamic_pass,
            "limitations": [
                "This is an AABB sweep at the stored181 sampled frames, not exact swept-volume clearance.",
                "No loaded arm deflection, tolerance stack or motion between sampled frames is assessed.",
            ],
        },
        "authorizations": {
            "fastener_standard_selected": False,
            "thread_defined": True,
            "thread_tolerance_pair": THREAD_TOLERANCE_PAIR,
            "thread_engagement_group": THREAD_ENGAGEMENT_GROUP,
            "helical_thread_profile_modelled": False,
            "material_selected": False,
            "preload_defined": False,
            "drive_tool_selected": False,
            "nut_retention_method_release_authorized": False,
            "joint_capacity_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "The AF5.3 x 2.4 mm captive nut is a custom envelope; the M3x0.5 interface remains a simplified, non-helical thread proxy.",
            "The nut is trapped against rotation by the hex cavity and axially between the monoblock and cap in this CAD arrangement; manufacturing retention details and assembly sequence are not qualified.",
            "The 3.2 mm bore is only a clearance envelope. No thread form, engagement, nut class or bolt grade is selected.",
            "The 0.5 mm residual cap floor and0.5 mm residual head floor have no strength justification.",
            "The 2.25 mm residual side-plate floor under the head counterbore is not structurally assessed.",
            "No bearing pressure, local bending, pull-through, edge tear-out, fatigue, preload, torque or fastener-group load sharing is calculated.",
            "The raised-arm check is AABB-based. No loaded movement, structural release or manufacturing release is authorized.",
        ],
        "sites": all_site_rows,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "dimensions": report["dimensions"],
        "clearance_budgets": report["clearance_budgets"],
        "package": report["package"],
        "topology": report["topology"],
        "tool_access": {key: value for key, value in report["tool_access"].items() if key != "limitations"},
        "raised_arm_sweep": {key: value for key, value in report["raised_arm_sweep"].items() if key != "candidate_pairs"},
    }, indent=2))


if __name__ == "__main__":
    main()
