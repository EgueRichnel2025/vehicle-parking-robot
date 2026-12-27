#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cut aligned clearance bores through the clamp cap, monoblock and side plate."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.blend"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1.json"

PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
HOLE_DIAMETER_MM = 3.2
HOLE_RADIUS_MM = HOLE_DIAMETER_MM / 2.0
CUTTER_OVERSHOOT_MM = 0.10
HOLE_SEGMENTS = 64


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
        raise RuntimeError("Expected nine reference centres for each of 16 interfaces")
    return sites


def is_identity_matrix(matrix, tolerance=1e-8):
    return all(
        abs(matrix[row][column] - (1.0 if row == column else 0.0)) <= tolerance
        for row in range(4) for column in range(4)
    )


def local_y_extents(obj):
    values = [float(vertex.co.y) * 1000.0 for vertex in obj.data.vertices]
    return min(values), max(values)


def build_multi_hole_cutter(name, sites, y_min_mm, y_max_mm, parent):
    vertices = []
    faces = []
    for site in sites:
        x_mm, z_mm = site["x_mm"], site["z_mm"]
        bottom = []
        top = []
        for index in range(HOLE_SEGMENTS):
            angle = 2.0 * math.pi * index / HOLE_SEGMENTS
            x = (x_mm + HOLE_RADIUS_MM * math.cos(angle)) / 1000.0
            z = (z_mm + HOLE_RADIUS_MM * math.sin(angle)) / 1000.0
            bottom.append(len(vertices))
            vertices.append((x, y_min_mm / 1000.0, z))
            top.append(len(vertices))
            vertices.append((x, y_max_mm / 1000.0, z))
        faces.append(tuple(reversed(bottom)))
        faces.append(tuple(top))
        for index in range(HOLE_SEGMENTS):
            following = (index + 1) % HOLE_SEGMENTS
            faces.append((bottom[index], bottom[following], top[following], top[index]))

    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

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
        raise RuntimeError(f"Exact Boolean difference failed on {target.name}: {result}")
    bpy.data.objects.remove(cutter, do_unlink=True)
    bm = bmesh.new()
    bm.from_mesh(target.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(target.data)
    bm.free()
    target.data.update()


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    if (len(plates), len(monoblocks), len(caps)) != (16, 16, 16):
        raise RuntimeError(f"Expected 16 plates, monoblocks and caps; got {len(plates)}/{len(monoblocks)}/{len(caps)}")

    plate_by_key = {identity(obj): obj for obj in plates}
    monoblock_by_key = {identity(obj): obj for obj in monoblocks}
    cap_by_key = {identity(obj): obj for obj in caps}
    if any(len(mapping) != 16 for mapping in (plate_by_key, monoblock_by_key, cap_by_key)):
        raise RuntimeError("Plate, monoblock or cap identity keys are not unique")

    sites_by_key = load_reference_sites()
    interface_rows = []
    total_cut_targets = 0
    total_holes_cut = 0
    for key in sorted(sites_by_key):
        robot, wheel, side = key
        plate = plate_by_key[key]
        monoblock = monoblock_by_key[key]
        cap = cap_by_key[key]
        sites = sites_by_key[key]
        parents = {id(obj.parent) for obj in (plate, monoblock, cap)}
        if len(parents) != 1 or plate.parent is None:
            raise RuntimeError(f"Outer stack objects do not share one wheel-root parent: {key}")
        if any(not is_identity_matrix(obj.matrix_local) for obj in (plate, monoblock, cap)):
            raise RuntimeError(f"Expected identity local transform on cap/monoblock/plate: {key}")

        plate_min_y, plate_max_y = local_y_extents(plate)
        mono_min_y, mono_max_y = local_y_extents(monoblock)
        cap_min_y, cap_max_y = local_y_extents(cap)
        if side == "LEFT":
            cut_y_min = cap_min_y - CUTTER_OVERSHOOT_MM
            cut_y_max = plate_max_y + CUTTER_OVERSHOOT_MM
        else:
            cut_y_min = plate_min_y - CUTTER_OVERSHOOT_MM
            cut_y_max = cap_max_y + CUTTER_OVERSHOOT_MM

        for target, role in ((monoblock, "MONOBLOCK"), (plate, "SIDE_PLATE")):
            cutter = build_multi_hole_cutter(
                f"THROUGH_CLEARANCE_CUTTERS | {robot} | {wheel} | {side} | {role}",
                sites,
                cut_y_min,
                cut_y_max,
                target.parent,
            )
            apply_difference(target, cutter, f"CREATE_9_ALIGNED_CLEARANCE_HOLES_{role}")
            target["clearance_hole_diameter_mm"] = HOLE_DIAMETER_MM
            target["clearance_hole_count_added"] = len(sites)
            target["clearance_hole_source"] = "MONOBLOCK_ATTACHMENT_ZONE_REFERENCE_CENTRES_V1"
            target["clearance_hole_pattern_selected"] = False
            target["structural_release"] = False
            target["manufacturing_release_authorized"] = False
            total_cut_targets += 1
            total_holes_cut += len(sites)

        # The cap already carries the matching nine holes; preserve it unchanged.
        cap["matching_clearance_hole_diameter_mm"] = HOLE_DIAMETER_MM
        cap["matching_clearance_hole_count"] = len(sites)
        cap["coordinated_through_bore_scene"] = True
        cap["fastener_selected"] = False

        interface_rows.append({
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "side_plate": plate.name,
            "monoblock": monoblock.name,
            "cap": cap.name,
            "clearance_hole_count_per_layer": len(sites),
            "clearance_hole_diameter_mm": HOLE_DIAMETER_MM,
            "monoblock_pre_cut_local_y_mm": [mono_min_y, mono_max_y],
            "side_plate_pre_cut_local_y_mm": [plate_min_y, plate_max_y],
            "cap_pre_cut_local_y_mm": [cap_min_y, cap_max_y],
            "cutter_local_y_range_mm": [cut_y_min, cut_y_max],
            "cut_targets": ["MONOBLOCK", "SIDE_PLATE"],
            "cap_hole_geometry_reused": True,
        })

    scene["study"] = "compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1"
    scene["study_status"] = "COORDINATED_3_LAYER_CLEARANCE_BORES_CREATED_VALIDATION_PENDING"
    scene["clearance_hole_diameter_mm"] = HOLE_DIAMETER_MM
    scene["clearance_holes_per_wheel_side"] = 9
    scene["clearance_holes_total_per_layer"] = 144
    scene["drilled_monoblock_count"] = 16
    scene["drilled_side_plate_count"] = 16
    scene["cap_holes_reused_without_modification"] = True
    scene["fastener_selected"] = False
    scene["joint_capacity_validated"] = False
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    report = {
        "audit": "compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1",
        "status": "COORDINATED_3_LAYER_CLEARANCE_BORE_GEOMETRY_BUILT_VALIDATION_PENDING",
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "counts": {
            "interfaces": len(interface_rows),
            "clearance_holes_per_interface": 9,
            "interfaces_total_holes": 144,
            "monoblocks_cut": len(monoblocks),
            "side_plates_cut": len(plates),
            "boolean_cut_targets": total_cut_targets,
            "bores_cut_into_monoblocks_and_plates": total_holes_cut,
            "cap_holes_reused": len(caps) * 9,
            "total_aligned_layer_openings": 432,
        },
        "geometry": {
            "clearance_hole_diameter_mm": HOLE_DIAMETER_MM,
            "clearance_hole_radius_mm": HOLE_RADIUS_MM,
            "cutter_segments_per_hole": HOLE_SEGMENTS,
            "cutter_overshoot_mm_each_end": CUTTER_OVERSHOOT_MM,
            "cut_layers": ["external clamp cap (existing bores retained)", "fused spider monoblock (new bores)", "side plate (new bores)"],
            "internal_wheel_space_cut": False,
        },
        "interfaces": interface_rows,
        "limitations": [
            "The through-clearance bores are cut only through the cap, monoblock and side plate stack; no internal wheel components are drilled or modified.",
            "The cap holes are inherited from the existing cap candidate and are not re-cut.",
            "The reference coordinates remain a geometry sensitivity pattern, not a selected or released fastener layout.",
            "No screw/nut/washer standard, thread engagement, preload, head seat, tool access or retention method is selected.",
            "No contact pressure, edge tear-out, plate bending, monoblock stress, cap stiffness, fatigue or joint capacity is evaluated.",
            "No loaded motion, structural release or manufacturing release is authorized.",
        ],
        "authorizations": {
            "fastener_selected": False,
            "continuous_cylindrical_clearance_validated": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "geometry": report["geometry"],
    }, indent=2))


if __name__ == "__main__":
    main()
