#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a geometry-only internal-hex drive study on the complete fastener envelope."""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_through_fastener_envelope_candidate_v1.blend"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_internal_hex_drive_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_internal_hex_drive_candidate_v1.json"

BOLT_PREFIX = "MECANUM_THROUGH_FASTENER_ENVELOPE |"
DRIVE_PREFIX = "MECANUM_INTERNAL_HEX_DRIVE_PROXY |"
DRIVE_COLLECTION = "MECANUM_INTERNAL_HEX_DRIVE_STUDY"

HEAD_DIAMETER_MM = 8.0
HEAD_THICKNESS_MM = 1.0
HEAD_TOP_PROJECTION_MM = 0.25
COUNTERBORE_DEPTH_MM = 0.75
HEX_ACROSS_FLATS_MM = 3.0
HEX_DEPTH_MM = 0.5
HEX_SEGMENTS = 6
CUTTER_OVERTRAVEL_MM = 0.025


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


def make_hex_prism(name, centre_x_mm, centre_z_mm, y_min_mm, y_max_mm, parent):
    circumradius_mm = HEX_ACROSS_FLATS_MM / math.sqrt(3.0)
    rings = [[], []]
    vertices = []
    for ring_index, y_mm in enumerate((y_min_mm, y_max_mm)):
        for index in range(HEX_SEGMENTS):
            angle = 2.0 * math.pi * index / HEX_SEGMENTS
            rings[ring_index].append(len(vertices))
            vertices.append((
                (centre_x_mm + circumradius_mm * math.cos(angle)) / 1000.0,
                y_mm / 1000.0,
                (centre_z_mm + circumradius_mm * math.sin(angle)) / 1000.0,
            ))
    faces = [tuple(reversed(rings[0])), tuple(rings[1])]
    for index in range(HEX_SEGMENTS):
        nxt = (index + 1) % HEX_SEGMENTS
        faces.append((rings[0][index], rings[0][nxt], rings[1][nxt], rings[1][index]))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    cutter = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(cutter)
    cutter.parent = parent
    cutter.matrix_local.identity()
    return cutter


def apply_hex_recess(head, cutter):
    bpy.ops.object.select_all(action="DESELECT")
    head.select_set(True)
    bpy.context.view_layer.objects.active = head
    modifier = head.modifiers.new(name="CUT_INTERNAL_HEX_AF3P0_DEPTH0P5", type="BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.operand_type = "OBJECT"
    modifier.object = cutter
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Internal-hex boolean failed for {head.name}: {result}")
    bpy.data.objects.remove(cutter, do_unlink=True)
    recalc_normals(head.data)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    bolts = sorted(
        (obj for obj in bpy.context.scene.objects
         if obj.type == "MESH" and obj.name.startswith(BOLT_PREFIX)),
        key=lambda obj: obj.name,
    )
    if len(bolts) != 144:
        raise RuntimeError(f"Expected 144 through-fastener envelopes, found {len(bolts)}")

    drive_collection = bpy.data.collections.new(DRIVE_COLLECTION)
    bpy.context.scene.collection.children.link(drive_collection)
    drive_rows = []

    for bolt in bolts:
        parts = [part.strip() for part in bolt.name.split("|")[1:4]]
        if len(parts) != 3:
            raise RuntimeError(f"Unexpected fastener identity: {bolt.name}")
        robot, wheel, side = parts
        site_index = int(bolt.get("reference_candidate_index", 0))
        inward_sign = 1.0 if side == "LEFT" else -1.0
        y_min, y_max = local_y_extents(bolt)
        head_outboard_y = y_min if side == "LEFT" else y_max
        # The head occupies 1.0 mm axially; its outer face projects 0.25 mm.
        head_top_y = head_outboard_y
        cutter_inner_y = head_top_y + inward_sign * HEX_DEPTH_MM
        cutter_outer_y = head_top_y - inward_sign * CUTTER_OVERTRAVEL_MM
        cutter = make_hex_prism(
            f"INTERNAL_HEX_CUTTER | {robot} | {wheel} | {side} | SITE {site_index:02d}",
            float(bolt.get("centre_x_mm")),
            float(bolt.get("centre_z_mm")),
            min(cutter_outer_y, cutter_inner_y),
            max(cutter_outer_y, cutter_inner_y),
            bolt.parent,
        )
        apply_hex_recess(bolt, cutter)
        bolt["drive_geometry"] = "INTERNAL_HEX_ENVELOPE_PROXY"
        bolt["drive_across_flats_mm"] = HEX_ACROSS_FLATS_MM
        bolt["drive_recess_depth_mm"] = HEX_DEPTH_MM
        bolt["residual_head_floor_mm"] = HEAD_THICKNESS_MM - HEX_DEPTH_MM
        bolt["drive_standard_selected"] = False
        bolt["drive_tool_selected"] = False
        bolt["drive_transmission_capacity_validated"] = False
        bolt["structural_release"] = False

        drive_rows.append({
            "fastener": bolt.name,
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "site_index": site_index,
            "head_outboard_local_y_mm": head_top_y,
            "across_flats_mm": HEX_ACROSS_FLATS_MM,
            "circumradius_mm": HEX_ACROSS_FLATS_MM / math.sqrt(3.0),
            "recess_depth_mm": HEX_DEPTH_MM,
            "residual_head_floor_mm": HEAD_THICKNESS_MM - HEX_DEPTH_MM,
            "tool_bit_across_flats_mm": 2.8,
        })

    scene = bpy.context.scene
    scene["study"] = "compact_v2_mecanum_internal_hex_drive_candidate_v1"
    scene["study_status"] = "GEOMETRY_ONLY_INTERNAL_HEX_RECESS_BUILT_VALIDATION_PENDING"
    scene["internal_hex_across_flats_mm"] = HEX_ACROSS_FLATS_MM
    scene["internal_hex_depth_mm"] = HEX_DEPTH_MM
    scene["residual_head_floor_mm"] = HEAD_THICKNESS_MM - HEX_DEPTH_MM
    scene["drive_standard_selected"] = False
    scene["drive_tool_selected"] = False
    scene["drive_transmission_capacity_validated"] = False
    scene["structural_release"] = False

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    report = {
        "audit": "compact_v2_mecanum_internal_hex_drive_candidate_v1",
        "status": "INTERNAL_HEX_DRIVE_RECESSES_BUILT_VALIDATION_PENDING",
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "counts": {"fastener_heads_with_internal_hex_recess": len(drive_rows)},
        "dimensions": {
            "head_diameter_mm": HEAD_DIAMETER_MM,
            "head_thickness_mm": HEAD_THICKNESS_MM,
            "counterbore_depth_mm": COUNTERBORE_DEPTH_MM,
            "head_outboard_projection_mm": HEAD_TOP_PROJECTION_MM,
            "internal_hex_across_flats_mm": HEX_ACROSS_FLATS_MM,
            "internal_hex_circumradius_mm": HEX_ACROSS_FLATS_MM / math.sqrt(3.0),
            "internal_hex_depth_mm": HEX_DEPTH_MM,
            "residual_head_floor_mm": HEAD_THICKNESS_MM - HEX_DEPTH_MM,
            "hypothetical_bit_across_flats_mm": 2.8,
            "nominal_bit_across_flats_clearance_mm": (HEX_ACROSS_FLATS_MM - 2.8) / 2.0,
        },
        "interfaces": drive_rows,
        "limitations": [
            "The internal hex is a geometric drive recess proxy, not a selected standard or production fastener.",
            "A 2.8 mm across-flats bit is a clearance-study proxy only; fit, tolerances, engagement and corner radii are not qualified.",
            "The 0.5 mm residual head floor has no torsional, bearing, fatigue or manufacturing strength justification.",
            "The 0.5 mm residual cap floor beneath the counterbore remains structurally unqualified.",
            "The axial tool corridor screen does not validate a complete handle, powered driver, hand clearance or installation sequence.",
            "No drive torque, preload, thread, material, joint capacity, structural release or manufacturing release is authorized.",
        ],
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
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "counts": report["counts"],
                      "dimensions": report["dimensions"]}, indent=2))


if __name__ == "__main__":
    main()
