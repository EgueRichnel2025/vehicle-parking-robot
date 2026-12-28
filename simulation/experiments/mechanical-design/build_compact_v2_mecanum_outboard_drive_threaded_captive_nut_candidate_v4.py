#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a flipped outboard-drive / inboard captive-hex-nut Mecanum fastener candidate."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.json"

CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
NUT_PREFIX = "MECANUM_OUTBOARD_DRIVE_CAPTIVE_NUT |"
BOLT_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER |"

NUT_COLLECTION_NAME = "MECANUM_OUTBOARD_DRIVE_CAPTIVE_NUTS"
BOLT_COLLECTION_NAME = "MECANUM_OUTBOARD_DRIVE_FASTENERS"
EXPECTED_SITES = 16 * 9

# Geometry-only drive/head envelope at the accessible vehicle-outboard side.
COUNTERBORE_DIAMETER_MM = 8.4
COUNTERBORE_RADIUS_MM = COUNTERBORE_DIAMETER_MM / 2.0
COUNTERBORE_DEPTH_MM = 0.75
COUNTERBORE_SEGMENTS = 64
HEAD_DIAMETER_MM = 8.0
HEAD_RADIUS_MM = HEAD_DIAMETER_MM / 2.0
HEAD_THICKNESS_MM = 1.0
HEAD_PROJECTION_MM = HEAD_THICKNESS_MM - COUNTERBORE_DEPTH_MM
HEAD_HEX_AF_MM = 3.0
HEAD_HEX_DEPTH_MM = 0.5
HEAD_HEX_SEGMENTS = 6
SHANK_DIAMETER_MM = 3.0
SHANK_RADIUS_MM = SHANK_DIAMETER_MM / 2.0
SHANK_END_OVERSHOOT_MM = 0.2
SHANK_SEGMENTS = 64

# Captive nut cavity spans the existing 2 mm monoblock and 0.5 mm cap seat.
NUT_CAVITY_AF_MM = 5.4
NUT_CAVITY_RADIUS_MM = NUT_CAVITY_AF_MM / math.sqrt(3.0)
MONOBLOCK_POCKET_DEPTH_MM = 2.0
CAP_NUT_SEAT_DEPTH_MM = 0.5
NUT_AF_MM = 5.3
NUT_CIRCUMDIAMETER_MM = NUT_AF_MM / math.cos(math.pi / 6.0)
NUT_CIRCUMRADIUS_MM = NUT_CIRCUMDIAMETER_MM / 2.0
NUT_BORE_DIAMETER_MM = 2.5
NUT_BORE_RADIUS_MM = NUT_BORE_DIAMETER_MM / 2.0
NUT_POCKET_TOTAL_DEPTH_MM = MONOBLOCK_POCKET_DEPTH_MM + CAP_NUT_SEAT_DEPTH_MM
NUT_AXIAL_CLEARANCE_MM = 0.10
NUT_THICKNESS_MM = NUT_POCKET_TOTAL_DEPTH_MM - NUT_AXIAL_CLEARANCE_MM
NUT_SEGMENTS = 48

# M3 x 0.5 threaded interface envelope; helical thread flanks are not modelled.
THREAD_DESIGNATION = "M3x0.5"
THREAD_TOLERANCE_PAIR = "6H/6g"
THREAD_ENGAGEMENT_GROUP = "N"
THREAD_PITCH_MM = 0.5
THREAD_MAJOR_DIAMETER_MM = 3.0
THREAD_ROOT_DIAMETER_MM = 2.387
THREAD_ROOT_RADIUS_MM = THREAD_ROOT_DIAMETER_MM / 2.0
THREAD_ENGAGEMENT_LENGTH_MM = NUT_THICKNESS_MM
THREAD_TURNS_NOMINAL = THREAD_ENGAGEMENT_LENGTH_MM / THREAD_PITCH_MM
BOOLEAN_OVERSHOOT_MM = 0.1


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
    if len(sites) != 16 or any(len(rows) != 9 for rows in sites.values()):
        raise RuntimeError("Expected nine attachment centres for all 16 wheel-side interfaces")
    return sites


def recalc_normals(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def local_y_extents(obj):
    values = [float(vertex.co.y) * 1000.0 for vertex in obj.data.vertices]
    return min(values), max(values)


def make_multi_cylinder_cutter(name, sites, y_min_mm, y_max_mm, parent):
    vertices = []
    faces = []
    for site in sites:
        bottom, top = [], []
        for index in range(COUNTERBORE_SEGMENTS):
            angle = 2.0 * math.pi * index / COUNTERBORE_SEGMENTS
            x = (site["x_mm"] + COUNTERBORE_RADIUS_MM * math.cos(angle)) / 1000.0
            z = (site["z_mm"] + COUNTERBORE_RADIUS_MM * math.sin(angle)) / 1000.0
            bottom.append(len(vertices))
            vertices.append((x, y_min_mm / 1000.0, z))
            top.append(len(vertices))
            vertices.append((x, y_max_mm / 1000.0, z))
        faces.append(tuple(reversed(bottom)))
        faces.append(tuple(top))
        for index in range(COUNTERBORE_SEGMENTS):
            nxt = (index + 1) % COUNTERBORE_SEGMENTS
            faces.append((bottom[index], bottom[nxt], top[nxt], top[index]))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    cutter = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(cutter)
    cutter.parent = parent
    cutter.matrix_local = Matrix.Identity(4)
    return cutter


def make_multi_hex_cutter(name, sites, across_flats_mm, y_min_mm, y_max_mm, parent):
    vertices = []
    faces = []
    circumradius = across_flats_mm / math.sqrt(3.0)
    for site in sites:
        bottom, top = [], []
        for index in range(HEAD_HEX_SEGMENTS):
            angle = 2.0 * math.pi * index / HEAD_HEX_SEGMENTS
            x = (site["x_mm"] + circumradius * math.cos(angle)) / 1000.0
            z = (site["z_mm"] + circumradius * math.sin(angle)) / 1000.0
            bottom.append(len(vertices))
            vertices.append((x, y_min_mm / 1000.0, z))
            top.append(len(vertices))
            vertices.append((x, y_max_mm / 1000.0, z))
        faces.append(tuple(reversed(bottom)))
        faces.append(tuple(top))
        for index in range(HEAD_HEX_SEGMENTS):
            nxt = (index + 1) % HEAD_HEX_SEGMENTS
            faces.append((bottom[index], bottom[nxt], top[nxt], top[index]))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    cutter = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(cutter)
    cutter.parent = parent
    cutter.matrix_local = Matrix.Identity(4)
    return cutter


def apply_boolean(target, cutter, operation, label):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    modifier = target.modifiers.new(name=label, type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.operand_type = "OBJECT"
    modifier.object = cutter
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Exact Boolean {operation} failed on {target.name}: {result}")
    bpy.data.objects.remove(cutter, do_unlink=True)
    recalc_normals(target.data)


def hex_outer_radius(angle):
    sector = math.floor((angle % (2.0 * math.pi)) / (math.pi / 3.0))
    side_normal = (sector + 0.5) * math.pi / 3.0
    apothem = NUT_CIRCUMRADIUS_MM * math.cos(math.pi / 6.0)
    return apothem / math.cos(angle - side_normal)


def make_captive_nut_mesh(name, centre_x_mm, centre_z_mm, y_min_mm, y_max_mm):
    vertices = []
    outer_bottom, inner_bottom, outer_top, inner_top = [], [], [], []
    for index in range(NUT_SEGMENTS):
        angle = 2.0 * math.pi * index / NUT_SEGMENTS
        outer_radius = hex_outer_radius(angle)
        cos_angle, sin_angle = math.cos(angle), math.sin(angle)
        x_outer = (centre_x_mm + outer_radius * cos_angle) / 1000.0
        z_outer = (centre_z_mm + outer_radius * sin_angle) / 1000.0
        x_inner = (centre_x_mm + NUT_BORE_RADIUS_MM * cos_angle) / 1000.0
        z_inner = (centre_z_mm + NUT_BORE_RADIUS_MM * sin_angle) / 1000.0
        outer_bottom.append(len(vertices))
        vertices.append((x_outer, y_min_mm / 1000.0, z_outer))
        inner_bottom.append(len(vertices))
        vertices.append((x_inner, y_min_mm / 1000.0, z_inner))
        outer_top.append(len(vertices))
        vertices.append((x_outer, y_max_mm / 1000.0, z_outer))
        inner_top.append(len(vertices))
        vertices.append((x_inner, y_max_mm / 1000.0, z_inner))
    faces = []
    for index in range(NUT_SEGMENTS):
        nxt = (index + 1) % NUT_SEGMENTS
        faces.append((outer_bottom[index], outer_bottom[nxt], outer_top[nxt], outer_top[index]))
        faces.append((inner_bottom[nxt], inner_bottom[index], inner_top[index], inner_top[nxt]))
        faces.append((outer_top[index], outer_top[nxt], inner_top[nxt], inner_top[index]))
        faces.append((outer_bottom[nxt], outer_bottom[index], inner_bottom[index], inner_bottom[nxt]))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    return mesh


def make_head_shank_mesh(name, centre_x_mm, centre_z_mm, head_top_y_mm, head_bottom_y_mm, thread_shoulder_y_mm, thread_start_y_mm, shank_end_y_mm):
    """Build a head, M3 clearance shank and unthreaded minor-diameter core proxy."""
    vertices = []
    rings = []
    ring_specs = (
        (HEAD_RADIUS_MM, head_top_y_mm),
        (HEAD_RADIUS_MM, head_bottom_y_mm),
        (SHANK_RADIUS_MM, head_bottom_y_mm),
        (SHANK_RADIUS_MM, thread_shoulder_y_mm),
        (THREAD_ROOT_RADIUS_MM, thread_shoulder_y_mm),
        (THREAD_ROOT_RADIUS_MM, thread_start_y_mm),
        (THREAD_ROOT_RADIUS_MM, shank_end_y_mm),
    )
    for radius_mm, y_mm in ring_specs:
        ring = []
        for index in range(SHANK_SEGMENTS):
            angle = 2.0 * math.pi * index / SHANK_SEGMENTS
            x = (centre_x_mm + radius_mm * math.cos(angle)) / 1000.0
            z = (centre_z_mm + radius_mm * math.sin(angle)) / 1000.0
            ring.append(len(vertices))
            vertices.append((x, y_mm / 1000.0, z))
        rings.append(ring)
    faces = [tuple(rings[0]), tuple(reversed(rings[-1]))]
    for ring_index in range(len(rings) - 1):
        outer, inner = rings[ring_index], rings[ring_index + 1]
        for index in range(SHANK_SEGMENTS):
            nxt = (index + 1) % SHANK_SEGMENTS
            faces.append((outer[index], outer[nxt], inner[nxt], inner[index]))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    return mesh


def apply_head_hex_drive(head, robot, wheel, side, site, parent):
    # The head top faces vehicle-outboard. Cut the drive from that surface toward the seat.
    head_top_y = max(
        float(vertex.co.y) * 1000.0 for vertex in head.data.vertices
    ) if side == "LEFT" else min(
        float(vertex.co.y) * 1000.0 for vertex in head.data.vertices
    )
    if side == "LEFT":
        cutter_y_min = head_top_y - HEAD_HEX_DEPTH_MM
        cutter_y_max = head_top_y + BOOLEAN_OVERSHOOT_MM
    else:
        cutter_y_min = head_top_y - BOOLEAN_OVERSHOOT_MM
        cutter_y_max = head_top_y + HEAD_HEX_DEPTH_MM
    cutter = make_multi_hex_cutter(
        f"HEAD_HEX_CUTTER | {robot} | {wheel} | {side} | SITE {site['candidate_index']:02d}",
        [site],
        HEAD_HEX_AF_MM,
        cutter_y_min,
        cutter_y_max,
        parent,
    )
    apply_boolean(head, cutter, "DIFFERENCE", "CUT_INTERNAL_HEX_AF3P0_DEPTH0P5")
    head["drive_geometry"] = "INTERNAL_HEX_ENVELOPE_PROXY"
    head["drive_across_flats_mm"] = HEAD_HEX_AF_MM
    head["drive_recess_depth_mm"] = HEAD_HEX_DEPTH_MM
    head["residual_head_floor_mm"] = HEAD_THICKNESS_MM - HEAD_HEX_DEPTH_MM


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    if (len(caps), len(monoblocks), len(plates)) != (16, 16, 16):
        raise RuntimeError(f"Expected16 caps/monoblocks/plates, got {len(caps)}/{len(monoblocks)}/{len(plates)}")
    caps_by_key = {identity(obj): obj for obj in caps}
    monoblocks_by_key = {identity(obj): obj for obj in monoblocks}
    plates_by_key = {identity(obj): obj for obj in plates}
    sites_by_key = load_sites()

    nut_collection = bpy.data.collections.new(NUT_COLLECTION_NAME)
    bolt_collection = bpy.data.collections.new(BOLT_COLLECTION_NAME)
    scene.collection.children.link(nut_collection)
    scene.collection.children.link(bolt_collection)

    interface_rows = []
    nuts = []
    bolts = []
    for key in sorted(sites_by_key):
        robot, wheel, side = key
        outboard_sign = 1.0 if side == "LEFT" else -1.0
        cap = caps_by_key[key]
        monoblock = monoblocks_by_key[key]
        plate = plates_by_key[key]
        sites = sorted(sites_by_key[key], key=lambda row: row["candidate_index"])
        cap_min, cap_max = local_y_extents(cap)
        mono_min, mono_max = local_y_extents(monoblock)
        plate_min, plate_max = local_y_extents(plate)

        if abs((cap_max if outboard_sign > 0 else cap_min)
               - (mono_min if outboard_sign > 0 else mono_max)) > 1e-3:
            raise RuntimeError(f"Cap/monoblock mating plane mismatch for {key}")

        cap_mating_face_y = cap_max if outboard_sign > 0 else cap_min
        mono_inboard_face_y = mono_min if outboard_sign > 0 else mono_max
        plate_outboard_face_y = plate_max if outboard_sign > 0 else plate_min

        # Head counterbores are cut into the vehicle-outboard face of the side plate.
        if outboard_sign > 0:
            counterbore_y_min = plate_outboard_face_y - COUNTERBORE_DEPTH_MM
            counterbore_y_max = plate_outboard_face_y + BOOLEAN_OVERSHOOT_MM
        else:
            counterbore_y_min = plate_outboard_face_y - BOOLEAN_OVERSHOOT_MM
            counterbore_y_max = plate_outboard_face_y + COUNTERBORE_DEPTH_MM
        counterbore_cutter = make_multi_cylinder_cutter(
            f"OUTBOARD_HEAD_COUNTERBORE_CUTTER | {robot} | {wheel} | {side}",
            sites,
            counterbore_y_min,
            counterbore_y_max,
            plate.parent,
        )
        apply_boolean(plate, counterbore_cutter, "DIFFERENCE", "CUT_OUTBOARD_HEAD_COUNTERBORES_D8P4_DEPTH0P75")
        plate["outboard_head_counterbore_diameter_mm"] = COUNTERBORE_DIAMETER_MM
        plate["outboard_head_counterbore_depth_mm"] = COUNTERBORE_DEPTH_MM
        plate["residual_side_plate_floor_mm"] = 3.0 - COUNTERBORE_DEPTH_MM
        plate["outboard_head_counterbores_per_plate"] = len(sites)

        # A 5.5 mm AF hex pocket runs through the 2 mm monoblock and 0.5 mm into the cap.
        mono_cutter = make_multi_hex_cutter(
            f"MONOBLOCK_CAPTIVE_NUT_POCKET_CUTTER | {robot} | {wheel} | {side} | MONOBLOCK",
            sites,
            NUT_CAVITY_AF_MM,
            mono_min - BOOLEAN_OVERSHOOT_MM,
            mono_max + BOOLEAN_OVERSHOOT_MM,
            monoblock.parent,
        )
        apply_boolean(monoblock, mono_cutter, "DIFFERENCE", "CUT_CAPTIVE_NUT_HEX_POCKETS_THROUGH_MONOBLOCK")
        cap_inboard_direction = -outboard_sign
        if cap_inboard_direction < 0:
            cap_cutter_y_min = cap_mating_face_y - CAP_NUT_SEAT_DEPTH_MM
            cap_cutter_y_max = cap_mating_face_y + BOOLEAN_OVERSHOOT_MM
        else:
            cap_cutter_y_min = cap_mating_face_y - BOOLEAN_OVERSHOOT_MM
            cap_cutter_y_max = cap_mating_face_y + CAP_NUT_SEAT_DEPTH_MM
        cap_cutter = make_multi_hex_cutter(
            f"CAPTIVE_NUT_CAP_SEAT_CUTTER | {robot} | {wheel} | {side} | CAP",
            sites,
            NUT_CAVITY_AF_MM,
            cap_cutter_y_min,
            cap_cutter_y_max,
            cap.parent,
        )
        apply_boolean(cap, cap_cutter, "DIFFERENCE", "CUT_CAPTIVE_NUT_CAP_SEATS_DEPTH0P5")
        cap["captive_nut_seat_across_flats_mm"] = NUT_CAVITY_AF_MM
        cap["captive_nut_seat_depth_mm"] = CAP_NUT_SEAT_DEPTH_MM
        cap["residual_cap_floor_mm"] = 1.25 - CAP_NUT_SEAT_DEPTH_MM
        monoblock["captive_nut_pocket_across_flats_mm"] = NUT_CAVITY_AF_MM
        monoblock["captive_nut_pocket_depth_mm"] = MONOBLOCK_POCKET_DEPTH_MM
        monoblock["captive_nut_pockets_per_monoblock"] = len(sites)

        nut_rows = []
        for site in sites:
            # The nut spans the through-monoblock hex pocket and the shallow cap seat.
            if outboard_sign > 0:
                nut_y_min = cap_mating_face_y - CAP_NUT_SEAT_DEPTH_MM
                nut_y_max = mono_max - NUT_AXIAL_CLEARANCE_MM
                nut_inboard_face_y = nut_y_min
            else:
                nut_y_min = mono_min + NUT_AXIAL_CLEARANCE_MM
                nut_y_max = cap_mating_face_y + CAP_NUT_SEAT_DEPTH_MM
                nut_inboard_face_y = nut_y_max
            name = f"{NUT_PREFIX} {robot} | {wheel} | {side} | SITE {site['candidate_index']:02d}"
            nut_mesh = make_captive_nut_mesh(
                name, site["x_mm"], site["z_mm"], nut_y_min, nut_y_max
            )
            nut = bpy.data.objects.new(name, nut_mesh)
            nut_collection.objects.link(nut)
            nut.parent = cap.parent
            nut.matrix_local = Matrix.Identity(4)
            nut["topology_role"] = "CAPTURED_HEX_NUT_ENVELOPE_IN_MONOBLOCK_CAP_POCKET"
            nut["study_status"] = "GEOMETRY_ONLY_NOT_HARDWARE_SELECTION"
            nut["reference_candidate_index"] = site["candidate_index"]
            nut["centre_x_mm"] = site["x_mm"]
            nut["centre_z_mm"] = site["z_mm"]
            nut["outer_circumdiameter_mm"] = NUT_CIRCUMDIAMETER_MM
            nut["across_flats_mm"] = NUT_AF_MM
            nut["bore_diameter_mm"] = NUT_BORE_DIAMETER_MM
            nut["axial_thickness_mm"] = NUT_THICKNESS_MM
            nut["matching_monoblock"] = monoblock.name
            nut["matching_cap"] = cap.name
            nut["captured_against_rotation"] = True
            nut["thread_defined"] = True
            nut["thread_designation"] = THREAD_DESIGNATION
            nut["thread_pitch_mm"] = THREAD_PITCH_MM
            nut["thread_tolerance_class"] = "6H"
            nut["thread_tolerance_pair"] = THREAD_TOLERANCE_PAIR
            nut["thread_engagement_group"] = THREAD_ENGAGEMENT_GROUP
            nut["tap_drill_diameter_mm"] = NUT_BORE_DIAMETER_MM
            nut["thread_engagement_length_mm"] = NUT_THICKNESS_MM
            nut["nominal_thread_pitch_count"] = THREAD_TURNS_NOMINAL
            nut["helical_thread_profile_modelled"] = False
            nut["material_selected"] = False
            nut["preload_defined"] = False
            nut["joint_capacity_validated"] = False
            nut["structural_release"] = False
            nuts.append(nut)

            # Reversed fastener: accessible head outside the side plate, shank into captive nut.
            head_bottom_y = plate_outboard_face_y - outboard_sign * COUNTERBORE_DEPTH_MM
            head_top_y = head_bottom_y + outboard_sign * HEAD_THICKNESS_MM
            shank_end_y = nut_inboard_face_y - outboard_sign * SHANK_END_OVERSHOOT_MM
            nut_outboard_face_y = nut_y_max if outboard_sign > 0 else nut_y_min
            thread_shoulder_y = nut_outboard_face_y + outboard_sign * 0.2
            bolt_name = f"{BOLT_PREFIX} {robot} | {wheel} | {side} | SITE {site['candidate_index']:02d}"
            bolt_mesh = make_head_shank_mesh(
                bolt_name,
                site["x_mm"],
                site["z_mm"],
                head_top_y,
                head_bottom_y,
                thread_shoulder_y,
                nut_outboard_face_y,
                shank_end_y,
            )
            bolt = bpy.data.objects.new(bolt_name, bolt_mesh)
            bolt_collection.objects.link(bolt)
            bolt.parent = cap.parent
            bolt.matrix_local = Matrix.Identity(4)
            bolt["topology_role"] = "OUTBOARD_DRIVE_HEAD_AND_THROUGH_SHANK_ENVELOPE"
            bolt["study_status"] = "GEOMETRY_ONLY_NOT_HARDWARE_SELECTION"
            bolt["reference_candidate_index"] = site["candidate_index"]
            bolt["centre_x_mm"] = site["x_mm"]
            bolt["centre_z_mm"] = site["z_mm"]
            bolt["head_diameter_mm"] = HEAD_DIAMETER_MM
            bolt["head_thickness_mm"] = HEAD_THICKNESS_MM
            bolt["head_projection_mm"] = HEAD_PROJECTION_MM
            bolt["counterbore_diameter_mm"] = COUNTERBORE_DIAMETER_MM
            bolt["counterbore_depth_mm"] = COUNTERBORE_DEPTH_MM
            bolt["shank_diameter_mm"] = SHANK_DIAMETER_MM
            bolt["shank_end_beyond_nut_inner_face_mm"] = SHANK_END_OVERSHOOT_MM
            bolt["thread_designation"] = THREAD_DESIGNATION
            bolt["thread_tolerance_class"] = "6g"
            bolt["thread_tolerance_pair"] = THREAD_TOLERANCE_PAIR
            bolt["thread_engagement_group"] = THREAD_ENGAGEMENT_GROUP
            bolt["thread_pitch_mm"] = THREAD_PITCH_MM
            bolt["thread_major_diameter_mm"] = THREAD_MAJOR_DIAMETER_MM
            bolt["thread_root_core_diameter_mm"] = THREAD_ROOT_DIAMETER_MM
            bolt["thread_engagement_length_mm"] = THREAD_ENGAGEMENT_LENGTH_MM
            bolt["nominal_thread_pitch_count"] = THREAD_TURNS_NOMINAL
            bolt["helical_thread_profile_modelled"] = False
            bolt["thread_core_proxy_only"] = True
            bolt["thread_start_local_y_mm"] = nut_outboard_face_y
            bolt["thread_shoulder_local_y_mm"] = thread_shoulder_y
            bolt["thread_runout_relief_length_mm"] = 0.2
            bolt["thread_core_end_local_y_mm"] = shank_end_y
            bolt["matching_captive_nut"] = nut.name
            bolt["fastener_standard_selected"] = False
            bolt["thread_defined"] = True
            bolt["material_selected"] = False
            bolt["preload_defined"] = False
            bolt["joint_capacity_validated"] = False
            bolt["structural_release"] = False
            apply_head_hex_drive(bolt, robot, wheel, side, site, cap.parent)
            bolts.append(bolt)

            nut_rows.append({
                "candidate_index": site["candidate_index"],
                "nut": nut.name,
                "bolt": bolt.name,
                "nut_y_extent_local_mm": [nut_y_min, nut_y_max],
                "nut_inboard_face_local_y_mm": nut_inboard_face_y,
                "plate_outboard_face_local_y_mm": plate_outboard_face_y,
                "head_bottom_contact_local_y_mm": head_bottom_y,
                "head_top_local_y_mm": head_top_y,
                "shank_end_local_y_mm": shank_end_y,
            })

        interface_rows.append({
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "cap": cap.name,
            "monoblock": monoblock.name,
            "side_plate": plate.name,
            "counterbores": len(sites),
            "captive_nut_pockets": len(sites),
            "outboard_fastener_envelopes": len(sites),
            "sites": nut_rows,
        })

    scene["study"] = "compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4"
    scene["study_status"] = "OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V4_GEOMETRY_BUILT_VALIDATION_PENDING"
    scene["outboard_head_counterbore_diameter_mm"] = COUNTERBORE_DIAMETER_MM
    scene["outboard_head_counterbore_depth_mm"] = COUNTERBORE_DEPTH_MM
    scene["outboard_head_projection_mm"] = HEAD_PROJECTION_MM
    scene["head_internal_hex_across_flats_mm"] = HEAD_HEX_AF_MM
    scene["head_internal_hex_depth_mm"] = HEAD_HEX_DEPTH_MM
    scene["captive_nut_pocket_across_flats_mm"] = NUT_CAVITY_AF_MM
    scene["captive_nut_pocket_total_depth_mm"] = NUT_POCKET_TOTAL_DEPTH_MM
    scene["captive_nut_axial_clearance_nominal_mm"] = NUT_AXIAL_CLEARANCE_MM
    scene["thread_tolerance_pair"] = THREAD_TOLERANCE_PAIR
    scene["thread_engagement_group"] = THREAD_ENGAGEMENT_GROUP
    scene["captive_nut_count"] = len(nuts)
    scene["outboard_fastener_count"] = len(bolts)
    scene["fastener_standard_selected"] = False
    scene["thread_defined"] = True
    scene["thread_designation"] = THREAD_DESIGNATION
    scene["thread_pitch_mm"] = THREAD_PITCH_MM
    scene["thread_helical_profile_modelled"] = False
    scene["material_selected"] = False
    scene["preload_defined"] = False
    scene["joint_capacity_validated"] = False
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.context.view_layer.update()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    report = {
        "audit": "compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4",
        "status": "OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V4_GEOMETRY_BUILT_VALIDATION_PENDING",
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "counts": {
            "interfaces": len(interface_rows),
            "sites_per_interface": 9,
            "total_sites": EXPECTED_SITES,
            "side_plates_counterbored": 16,
            "monoblocks_with_hex_pockets": 16,
            "caps_with_shallow_hex_seats": 16,
            "captive_nut_envelopes": len(nuts),
            "outboard_fastener_envelopes": len(bolts),
            "counterbores_total": len(bolts),
            "captive_nut_pockets_total": len(nuts),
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
            "captive_nut_axial_clearance_nominal_mm": NUT_AXIAL_CLEARANCE_MM,
            "residual_cap_floor_mm": 1.25 - CAP_NUT_SEAT_DEPTH_MM,
            "captive_nut_circumdiameter_mm": NUT_CIRCUMDIAMETER_MM,
            "captive_nut_across_flats_mm": NUT_AF_MM,
            "captive_nut_bore_diameter_mm": NUT_BORE_DIAMETER_MM,
            "thread_designation": THREAD_DESIGNATION,
            "thread_pitch_mm": THREAD_PITCH_MM,
            "thread_tolerance_pair": THREAD_TOLERANCE_PAIR,
            "thread_engagement_group": THREAD_ENGAGEMENT_GROUP,
            "thread_major_diameter_mm": THREAD_MAJOR_DIAMETER_MM,
            "thread_root_core_diameter_mm": THREAD_ROOT_DIAMETER_MM,
            "thread_engagement_length_mm": THREAD_ENGAGEMENT_LENGTH_MM,
            "nominal_thread_pitch_count": THREAD_TURNS_NOMINAL,
            "captive_nut_thickness_mm": NUT_THICKNESS_MM,
        },
        "clearance_budgets": {
            "head_to_counterbore_radial_mm": (COUNTERBORE_DIAMETER_MM - HEAD_DIAMETER_MM) / 2.0,
            "head_hex_to_bit_across_flats_clearance_mm": (HEAD_HEX_AF_MM - 2.8) / 2.0,
            "captive_nut_to_pocket_across_flats_clearance_mm": (NUT_CAVITY_AF_MM - NUT_AF_MM) / 2.0,
            "nominal_captive_nut_axial_clearance_mm": NUT_AXIAL_CLEARANCE_MM,
            "shank_to_layer_bore_radial_mm": (3.2 - SHANK_DIAMETER_MM) / 2.0,
            "shank_end_beyond_nut_inner_face_mm": SHANK_END_OVERSHOOT_MM,
        },
        "interfaces": interface_rows,
        "limitations": [
            "The custom AF5.3 x 2.4 mm captive nut and M3x0.5 threaded interface are geometry-only proxies, not selected commercial hardware.",
            "A nominal 0.10 mm axial pocket clearance is introduced so the cap/monoblock mating planes are not dependent on a zero-clearance nut stack; the actual manufacturing tolerance box still requires inspection.",
            "The hexagonal nut is captured by a5.5 mm AF pocket spanning the2.0 mm monoblock and0.5 mm cap seat; a0.10 mm nominal axial clearance is left at the monoblock-side end of the nut envelope.",
            "The nut bore is a 2.5 mm M3x0.5 tap-drill proxy and the screw carries a 2.387 mm external-thread minor-diameter core proxy; the candidate fit pair is 6H/6g and engagement group N, but helical flanks and gauge acceptance are not modelled.",
            "The 0.5 mm residual cap floor and0.5 mm residual head floor have no structural or manufacturing strength justification.",
            "The outboard head counterbore leaves2.25 mm of nominal side-plate floor; bearing pressure, local bending, pull-through and fatigue are not assessed.",
            "No material, coating, torque, preload, locking, joint capacity, loaded motion, structural release or manufacturing release is authorized.",
        ],
        "authorizations": {
            "fastener_standard_selected": False,
            "thread_defined": True,
            "thread_tolerance_pair": THREAD_TOLERANCE_PAIR,
            "thread_engagement_group": THREAD_ENGAGEMENT_GROUP,
            "helical_thread_profile_modelled": False,
            "material_selected": False,
            "preload_defined": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "dimensions": report["dimensions"],
        "clearance_budgets": report["clearance_budgets"],
    }, indent=2))


if __name__ == "__main__":
    main()
