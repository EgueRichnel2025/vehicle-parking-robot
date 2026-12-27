#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a complete through-fastener envelope stack with recessed outboard heads."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_nut_envelope_candidate_v1.blend"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_through_fastener_envelope_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_fastener_envelope_candidate_v1.json"

CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
NUT_PREFIX = "MECANUM_INBOARD_RETENTION_NUT_ENVELOPE |"
BOLT_PREFIX = "MECANUM_THROUGH_FASTENER_ENVELOPE |"
BOLT_COLLECTION_NAME = "MECANUM_THROUGH_FASTENER_ENVELOPES"

COUNTERBORE_DIAMETER_MM = 8.4
COUNTERBORE_RADIUS_MM = COUNTERBORE_DIAMETER_MM / 2.0
COUNTERBORE_DEPTH_MM = 0.75
COUNTERBORE_SEGMENTS = 64
HEAD_DIAMETER_MM = 8.0
HEAD_RADIUS_MM = HEAD_DIAMETER_MM / 2.0
HEAD_THICKNESS_MM = 1.0
SHANK_DIAMETER_MM = 3.0
SHANK_RADIUS_MM = SHANK_DIAMETER_MM / 2.0
SHANK_END_OVERSHOOT_MM = 0.2
SHANK_SEGMENTS = 64


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def load_reference_sites():
    sites = {}
    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["robot_end"], row["wheel_position"], row["face_side"])
            sites.setdefault(key, []).append({
                "candidate_index": int(row["candidate_index"]),
                "x_mm": float(row["x_mm"]),
                "z_mm": float(row["z_mm"]),
            })
    if len(sites) != 16 or any(len(items) != 9 for items in sites.values()):
        raise RuntimeError("Expected nine reference centres for every one of 16 interfaces")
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


def make_multi_hole_cutter(name, sites, y_min_mm, y_max_mm, parent):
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


def apply_difference(target, cutter, label):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    modifier = target.modifiers.new(name=label, type="BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.operand_type = "OBJECT"
    modifier.object = cutter
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Counterbore Boolean Difference failed on {target.name}: {result}")
    bpy.data.objects.remove(cutter, do_unlink=True)
    recalc_normals(target.data)


def make_head_shank_mesh(name, centre_x_mm, centre_z_mm, head_top_y_mm, head_bottom_y_mm, shank_end_y_mm):
    vertices = []
    outer_top, outer_bottom, shank_start, shank_end = [], [], [], []
    for index in range(SHANK_SEGMENTS):
        angle = 2.0 * math.pi * index / SHANK_SEGMENTS
        c, s = math.cos(angle), math.sin(angle)
        x_head = (centre_x_mm + HEAD_RADIUS_MM * c) / 1000.0
        z_head = (centre_z_mm + HEAD_RADIUS_MM * s) / 1000.0
        x_shank = (centre_x_mm + SHANK_RADIUS_MM * c) / 1000.0
        z_shank = (centre_z_mm + SHANK_RADIUS_MM * s) / 1000.0

        outer_top.append(len(vertices))
        vertices.append((x_head, head_top_y_mm / 1000.0, z_head))
        outer_bottom.append(len(vertices))
        vertices.append((x_head, head_bottom_y_mm / 1000.0, z_head))
        shank_start.append(len(vertices))
        vertices.append((x_shank, head_bottom_y_mm / 1000.0, z_shank))
        shank_end.append(len(vertices))
        vertices.append((x_shank, shank_end_y_mm / 1000.0, z_shank))

    faces = [tuple(outer_top), tuple(reversed(shank_end))]
    for index in range(SHANK_SEGMENTS):
        nxt = (index + 1) % SHANK_SEGMENTS
        faces.append((outer_top[index], outer_top[nxt], outer_bottom[nxt], outer_bottom[index]))
        faces.append((outer_bottom[index], outer_bottom[nxt], shank_start[nxt], shank_start[index]))
        faces.append((shank_start[index], shank_start[nxt], shank_end[nxt], shank_end[index]))

    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    return mesh


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    nuts = [obj for obj in meshes if obj.name.startswith(NUT_PREFIX)]
    if (len(caps), len(plates), len(monoblocks), len(nuts)) != (16, 16, 16, 144):
        raise RuntimeError(
            f"Expected 16 caps/plates/monoblocks and144 nut proxies; got "
            f"{len(caps)}/{len(plates)}/{len(monoblocks)}/{len(nuts)}"
        )

    caps_by_key = {identity(obj): obj for obj in caps}
    plates_by_key = {identity(obj): obj for obj in plates}
    monoblocks_by_key = {identity(obj): obj for obj in monoblocks}
    nuts_by_site = {}
    for nut in nuts:
        key = identity(nut) + (int(nut.get("reference_candidate_index", 0)),)
        nuts_by_site[key] = nut
    sites_by_key = load_reference_sites()
    bolt_collection = bpy.data.collections.new(BOLT_COLLECTION_NAME)
    scene.collection.children.link(bolt_collection)

    interface_rows = []
    bolts = []
    counterbore_targets = 0
    for key in sorted(sites_by_key):
        robot, wheel, side = key
        cap = caps_by_key[key]
        plate = plates_by_key[key]
        mono = monoblocks_by_key[key]
        sites = sorted(sites_by_key[key], key=lambda item: item["candidate_index"])
        cap_y_min, cap_y_max = local_y_extents(cap)
        outboard_y = cap_y_min if side == "LEFT" else cap_y_max
        inward_sign = 1.0 if side == "LEFT" else -1.0
        if side == "LEFT":
            cutter_y_min = outboard_y - 0.1
            cutter_y_max = outboard_y + COUNTERBORE_DEPTH_MM
        else:
            cutter_y_min = outboard_y - COUNTERBORE_DEPTH_MM
            cutter_y_max = outboard_y + 0.1

        cutter = make_multi_hole_cutter(
            f"OUTBOARD_COUNTERBORE_CUTTERS | {robot} | {wheel} | {side}",
            sites,
            cutter_y_min,
            cutter_y_max,
            cap.parent,
        )
        apply_difference(cap, cutter, "CUT_9_HEAD_COUNTERBORES_D8P4_DEPTH_0P75")
        cap["head_counterbore_diameter_mm"] = COUNTERBORE_DIAMETER_MM
        cap["head_counterbore_depth_mm"] = COUNTERBORE_DEPTH_MM
        cap["residual_counterbore_floor_mm"] = 1.25 - COUNTERBORE_DEPTH_MM
        cap["head_envelope_diameter_mm"] = HEAD_DIAMETER_MM
        cap["head_envelope_thickness_mm"] = HEAD_THICKNESS_MM
        cap["head_envelope_projection_mm"] = HEAD_THICKNESS_MM - COUNTERBORE_DEPTH_MM
        cap["counterbores_per_cap"] = len(sites)
        cap["counterbore_architecture_selected"] = False
        cap["structural_release"] = False
        counterbore_targets += 1

        plate_y_min, plate_y_max = local_y_extents(plate)
        nut_rows = []
        for site in sites:
            nut = nuts_by_site[key + (site["candidate_index"],)]
            nut_y_min, nut_y_max = local_y_extents(nut)
            nut_far_edge = nut_y_max if side == "LEFT" else nut_y_min
            head_bottom_y = outboard_y + inward_sign * COUNTERBORE_DEPTH_MM
            head_top_y = head_bottom_y - inward_sign * HEAD_THICKNESS_MM
            shank_end_y = nut_far_edge + inward_sign * SHANK_END_OVERSHOOT_MM
            name = (
                f"{BOLT_PREFIX} {robot} | {wheel} | {side} | "
                f"SITE {site['candidate_index']:02d}"
            )
            mesh = make_head_shank_mesh(
                name,
                site["x_mm"],
                site["z_mm"],
                head_top_y,
                head_bottom_y,
                shank_end_y,
            )
            obj = bpy.data.objects.new(name, mesh)
            bolt_collection.objects.link(obj)
            obj.parent = cap.parent
            obj.matrix_local = Matrix.Identity(4)
            obj["topology_role"] = "THROUGH_FASTENER_HEAD_AND_SHANK_ENVELOPE_PROXY"
            obj["study_status"] = "GEOMETRY_ONLY_NOT_HARDWARE_SELECTION"
            obj["source_cap"] = cap.name
            obj["source_monoblock"] = mono.name
            obj["source_side_plate"] = plate.name
            obj["matching_inboard_retainer"] = nut.name
            obj["reference_candidate_index"] = site["candidate_index"]
            obj["centre_x_mm"] = site["x_mm"]
            obj["centre_z_mm"] = site["z_mm"]
            obj["head_diameter_mm"] = HEAD_DIAMETER_MM
            obj["head_thickness_mm"] = HEAD_THICKNESS_MM
            obj["counterbore_diameter_mm"] = COUNTERBORE_DIAMETER_MM
            obj["counterbore_depth_mm"] = COUNTERBORE_DEPTH_MM
            obj["residual_cap_floor_mm"] = 1.25 - COUNTERBORE_DEPTH_MM
            obj["head_projection_per_side_mm"] = HEAD_THICKNESS_MM - COUNTERBORE_DEPTH_MM
            obj["shank_diameter_mm"] = SHANK_DIAMETER_MM
            obj["shank_length_from_head_floor_mm"] = abs(shank_end_y - head_bottom_y)
            obj["shank_to_layer_bore_radial_clearance_mm"] = (3.2 - SHANK_DIAMETER_MM) / 2.0
            obj["shank_to_nut_bore_radial_clearance_mm"] = (3.6 - SHANK_DIAMETER_MM) / 2.0
            obj["thread_defined"] = False
            obj["fastener_standard_selected"] = False
            obj["material_selected"] = False
            obj["preload_defined"] = False
            obj["joint_capacity_validated"] = False
            obj["structural_release"] = False
            obj["manufacturing_release_authorized"] = False
            bolts.append(obj)
            nut_rows.append({
                "candidate_index": site["candidate_index"],
                "bolt": obj.name,
                "matching_nut_envelope": nut.name,
                "counterbore_outboard_local_y_mm": outboard_y,
                "head_bottom_contact_local_y_mm": head_bottom_y,
                "head_top_local_y_mm": head_top_y,
                "shank_end_local_y_mm": shank_end_y,
                "nut_y_extent_local_mm": [nut_y_min, nut_y_max],
                "plate_y_extent_local_mm": [plate_y_min, plate_y_max],
            })
        interface_rows.append({
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "cap": cap.name,
            "monoblock": mono.name,
            "side_plate": plate.name,
            "counterbores": len(sites),
            "bolt_envelopes": len(nut_rows),
            "sites": nut_rows,
        })

    scene["study"] = "compact_v2_mecanum_through_fastener_envelope_candidate_v1"
    scene["study_status"] = "COMPLETE_THROUGH_FASTENER_ENVELOPE_BUILT_VALIDATION_PENDING"
    scene["counterbores_total"] = len(bolts)
    scene["counterbore_diameter_mm"] = COUNTERBORE_DIAMETER_MM
    scene["counterbore_depth_mm"] = COUNTERBORE_DEPTH_MM
    scene["residual_cap_floor_mm"] = 1.25 - COUNTERBORE_DEPTH_MM
    scene["head_diameter_mm"] = HEAD_DIAMETER_MM
    scene["head_thickness_mm"] = HEAD_THICKNESS_MM
    scene["head_projection_per_side_mm"] = HEAD_THICKNESS_MM - COUNTERBORE_DEPTH_MM
    scene["shank_diameter_mm"] = SHANK_DIAMETER_MM
    scene["inboard_nut_envelope_count"] = len(nuts)
    scene["fastener_standard_selected"] = False
    scene["thread_defined"] = False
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
        "audit": "compact_v2_mecanum_through_fastener_envelope_candidate_v1",
        "status": "COMPLETE_THROUGH_FASTENER_ENVELOPE_BUILT_VALIDATION_PENDING",
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "counts": {
            "interfaces": len(interface_rows),
            "heads_and_shanks": len(bolts),
            "inboard_nut_envelopes": len(nuts),
            "counterbore_targets": counterbore_targets,
            "counterbores_total": counterbore_targets * 9,
            "through_fastener_envelope_stacks": len(bolts),
        },
        "dimensions": {
            "counterbore_diameter_mm": COUNTERBORE_DIAMETER_MM,
            "counterbore_depth_mm": COUNTERBORE_DEPTH_MM,
            "residual_cap_floor_mm": 1.25 - COUNTERBORE_DEPTH_MM,
            "head_diameter_mm": HEAD_DIAMETER_MM,
            "head_thickness_mm": HEAD_THICKNESS_MM,
            "head_projection_per_side_mm": HEAD_THICKNESS_MM - COUNTERBORE_DEPTH_MM,
            "shank_diameter_mm": SHANK_DIAMETER_MM,
            "layer_clearance_hole_diameter_mm": 3.2,
            "inboard_nut_envelope_outer_diameter_mm": 7.0,
            "inboard_nut_envelope_bore_diameter_mm": 3.6,
            "inboard_nut_envelope_thickness_mm": 2.5,
        },
        "clearance_budgets": {
            "shank_to_layer_bore_radial_mm": (3.2 - SHANK_DIAMETER_MM) / 2.0,
            "shank_to_nut_bore_radial_mm": (3.6 - SHANK_DIAMETER_MM) / 2.0,
            "head_to_counterbore_radial_mm": (COUNTERBORE_DIAMETER_MM - HEAD_DIAMETER_MM) / 2.0,
            "counterbore_to_cap_lobe_edge_radial_mm": 5.0 - COUNTERBORE_RADIUS_MM,
        },
        "interfaces": interface_rows,
        "limitations": [
            "The heads, shanks and inboard nuts are abstract envelope proxies, not selected standard hardware.",
            "The3.0 mm shaft is unthreaded and has no thread engagement, tip form or material assigned.",
            "The0.5 mm residual cap floor is a package-screen scenario only and has no strength justification.",
            "The counterbore and head-seat contact geometry has not been assessed for bearing pressure, pull-through, fatigue or cap bending.",
            "No preload, torque, locking feature, corrosion protection, wrench size or installation sequence is defined.",
            "No loaded motion, joint capacity, structural release or manufacturing release is authorized.",
        ],
        "authorizations": {
            "fastener_standard_selected": False,
            "thread_defined": False,
            "material_selected": False,
            "preload_defined": False,
            "counterbore_geometry_released": False,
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
