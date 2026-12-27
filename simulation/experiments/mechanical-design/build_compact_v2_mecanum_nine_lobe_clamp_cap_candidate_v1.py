#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate nine-lobe clamp-cap CAD candidate around the Mecanum monoblocks."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_nine_lobe_clamp_cap_candidate_v1.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
THICKNESS_MM = 1.25
HUB_RING_INNER_RADIUS_MM = 19.6
HUB_RING_OUTER_RADIUS_MM = 22.5
LOBE_RADIUS_MM = 5.0
HOLE_DIAMETER_MM = 3.2
HOLE_CUT_OVERSHOOT_MM = 0.10
SEGMENTS = 96


def read_reference_sites():
    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 144:
        raise RuntimeError(f"Expected 144 reference centres, got {len(rows)}")
    sites = {}
    for row in rows:
        key = (row["robot_end"], row["wheel_position"], row["face_side"])
        sites.setdefault(key, []).append({
            "candidate_index": int(row["candidate_index"]),
            "x_mm": float(row["x_mm"]),
            "z_mm": float(row["z_mm"]),
        })
    if len(sites) != 16 or any(len(value) != 9 for value in sites.values()):
        raise RuntimeError("Expected nine reference sites for every one of 16 wheel-side interfaces")
    return sites


def recalc_normals(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def make_annular_ring_mesh(name, y_min, y_max):
    vertices = []
    loops = []
    for radius, y in (
        (HUB_RING_OUTER_RADIUS_MM, y_min),
        (HUB_RING_OUTER_RADIUS_MM, y_max),
        (HUB_RING_INNER_RADIUS_MM, y_min),
        (HUB_RING_INNER_RADIUS_MM, y_max),
    ):
        loop = []
        for index in range(SEGMENTS):
            angle = 2.0 * math.pi * index / SEGMENTS
            loop.append(len(vertices))
            vertices.append((
                radius * math.cos(angle) / 1000.0,
                y / 1000.0,
                radius * math.sin(angle) / 1000.0,
            ))
        loops.append(loop)

    outer_bottom, outer_top, inner_bottom, inner_top = loops
    faces = []
    for index in range(SEGMENTS):
        nxt = (index + 1) % SEGMENTS
        faces.append((outer_bottom[index], outer_bottom[nxt], outer_top[nxt], outer_top[index]))
        faces.append((inner_bottom[nxt], inner_bottom[index], inner_top[index], inner_top[nxt]))
        faces.append((outer_top[index], outer_top[nxt], inner_top[nxt], inner_top[index]))
        faces.append((outer_bottom[nxt], outer_bottom[index], inner_bottom[index], inner_bottom[nxt]))

    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    return mesh


def make_cylinder_mesh(name, center_x, center_z, radius_mm, y_min, y_max, segments=SEGMENTS):
    vertices = []
    bottom = []
    top = []
    for index in range(segments):
        angle = 2.0 * math.pi * index / segments
        x = (center_x + radius_mm * math.cos(angle)) / 1000.0
        z = (center_z + radius_mm * math.sin(angle)) / 1000.0
        bottom.append(len(vertices))
        vertices.append((x, y_min / 1000.0, z))
        top.append(len(vertices))
        vertices.append((x, y_max / 1000.0, z))
    faces = [tuple(reversed(bottom)), tuple(top)]
    for index in range(segments):
        nxt = (index + 1) % segments
        faces.append((bottom[index], bottom[nxt], top[nxt], top[index]))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    return mesh


def create_operand(name, mesh, parent):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    return obj


def apply_boolean(target, operand, operation, label):
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    modifier = target.modifiers.new(name=label, type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.operand_type = "OBJECT"
    modifier.object = operand
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean {operation} failed for {target.name} / {operand.name}: {result}")
    bpy.data.objects.remove(operand, do_unlink=True)
    target.data.update()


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


def build_cap(monoblock, sites):
    parts = [part.strip() for part in monoblock.name.split("|")]
    robot, wheel, side = parts[1], parts[2], parts[3]
    mesh_y = [float(vertex.co.y) * 1000.0 for vertex in monoblock.data.vertices]
    contact_y = min(mesh_y) if side == "LEFT" else max(mesh_y)
    if side == "LEFT":
        cap_y_min = contact_y - THICKNESS_MM
        cap_y_max = contact_y
    else:
        cap_y_min = contact_y
        cap_y_max = contact_y + THICKNESS_MM

    cap_name = f"{CAP_PREFIX} {robot} | {wheel} | {side}"
    ring_mesh = make_annular_ring_mesh(cap_name + " | HUB WEB", cap_y_min, cap_y_max)
    cap = create_operand(cap_name, ring_mesh, monoblock.parent)

    for index, site in enumerate(sorted(sites, key=lambda item: item["candidate_index"])):
        lobe_mesh = make_cylinder_mesh(
            cap_name + f" | LOBE {index:02d}",
            site["x_mm"], site["z_mm"], LOBE_RADIUS_MM,
            cap_y_min, cap_y_max,
        )
        operand = create_operand(cap_name + f" | LOBE OPERAND {index:02d}", lobe_mesh, monoblock.parent)
        apply_boolean(cap, operand, "UNION", f"UNION_LOBE_{index:02d}")

    for index, site in enumerate(sorted(sites, key=lambda item: item["candidate_index"])):
        cutter_mesh = make_cylinder_mesh(
            cap_name + f" | HOLE CUTTER {index:02d}",
            site["x_mm"], site["z_mm"], HOLE_DIAMETER_MM / 2.0,
            cap_y_min - HOLE_CUT_OVERSHOOT_MM,
            cap_y_max + HOLE_CUT_OVERSHOOT_MM,
            segments=64,
        )
        cutter = create_operand(cap_name + f" | HOLE OPERAND {index:02d}", cutter_mesh, monoblock.parent)
        apply_boolean(cap, cutter, "DIFFERENCE", f"CUT_CLEARANCE_HOLE_{index:02d}")

    recalc_normals(cap.data)
    cap.name = cap_name
    cap.data.name = cap_name + "_MESH"
    cap["topology_role"] = "NINE_LOBE_EXTERNAL_CLAMP_CAP_GEOMETRY_PROXY"
    cap["study_status"] = "GEOMETRY_AND_PACKAGE_SCREEN_ONLY_NOT_STRUCTURAL"
    cap["source_monoblock"] = monoblock.name
    cap["cap_style"] = "CENTRAL_ANNULAR_WEB_WITH_NINE_INTEGRAL_HEAD_SEAT_LOBES"
    cap["hub_web_inner_radius_mm"] = HUB_RING_INNER_RADIUS_MM
    cap["hub_web_outer_radius_mm"] = HUB_RING_OUTER_RADIUS_MM
    cap["lobe_pad_radius_mm"] = LOBE_RADIUS_MM
    cap["cap_thickness_mm"] = THICKNESS_MM
    cap["clearance_hole_diameter_mm"] = HOLE_DIAMETER_MM
    cap["clearance_hole_count"] = len(sites)
    cap["reference_candidate_scenario"] = "SHAFT_CLEARANCE_3.2MM_EDGE_MARGIN_0.5MM_INTERNAL_CLEARANCE_0.5MM"
    cap["fastener_selected"] = False
    cap["cap_stiffness_validated"] = False
    cap["joint_capacity_validated"] = False
    cap["structural_release"] = False
    cap["manufacturing_release_authorized"] = False
    cap["axial_retention_defined"] = False
    cap["wheel_position"] = wheel
    cap["robot_end"] = robot
    cap["face_side"] = side
    return cap, topology_metrics(cap)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    reference = read_reference_sites()
    monoblocks = [
        obj for obj in bpy.context.scene.objects
        if obj.type == "MESH" and obj.name.startswith(MONOBLOCK_PREFIX)
    ]
    if len(monoblocks) != 16:
        raise RuntimeError(f"Expected 16 source monoblocks, got {len(monoblocks)}")

    caps = []
    cap_rows = []
    for monoblock in sorted(monoblocks, key=lambda obj: obj.name):
        key = tuple(part.strip() for part in monoblock.name.split("|")[1:4])
        cap, topology = build_cap(monoblock, reference[key])
        topology.update({"object": cap.name, "source_monoblock": monoblock.name})
        cap_rows.append(topology)
        caps.append(cap)
        print(f"BUILT {cap.name}: {topology['vertices']} vertices, {topology['connected_components']} component(s), watertight={topology['watertight']}")

    scene = bpy.context.scene
    scene["study"] = "compact_v2_mecanum_nine_lobe_clamp_cap_candidate_v1"
    scene["study_status"] = "CAP_GEOMETRY_GENERATED_NO_STRUCTURAL_RELEASE"
    scene["nine_lobe_cap_count"] = len(caps)
    scene["nine_lobe_cap_thickness_mm"] = THICKNESS_MM
    scene["nine_lobe_cap_lobe_radius_mm"] = LOBE_RADIUS_MM
    scene["nine_lobe_cap_clearance_hole_diameter_mm"] = HOLE_DIAMETER_MM
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    report = {
        "audit": "compact_v2_mecanum_nine_lobe_clamp_cap_candidate_v1",
        "status": "NINE_LOBE_CLAMP_CAP_GEOMETRY_BUILT_TOPOLOGY_AND_PACKAGE_CHECK_PENDING",
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "counts": {
            "caps": len(caps),
            "source_monoblocks": len(monoblocks),
            "clearance_holes_per_cap": 9,
            "total_clearance_holes": len(caps) * 9,
            "lobe_pads_per_cap": 9,
            "total_lobe_pads_fused": len(caps) * 9,
        },
        "dimensions": {
            "cap_thickness_mm": THICKNESS_MM,
            "hub_web_inner_radius_mm": HUB_RING_INNER_RADIUS_MM,
            "hub_web_outer_radius_mm": HUB_RING_OUTER_RADIUS_MM,
            "lobe_pad_radius_mm": LOBE_RADIUS_MM,
            "clearance_hole_diameter_mm": HOLE_DIAMETER_MM,
            "annular_web_and_lobes_boolean_union": "SEQUENTIAL_EXACT_UNIONS",
            "hole_method": "SEQUENTIAL_EXACT_DIFFERENCE",
        },
        "topology": {
            "all_caps_watertight": all(row["watertight"] for row in cap_rows),
            "all_caps_single_connected_component": all(row["connected_components"] == 1 for row in cap_rows),
            "minimum_signed_volume_mm3": min(row["signed_volume_mm3"] for row in cap_rows),
            "maximum_signed_volume_mm3": max(row["signed_volume_mm3"] for row in cap_rows),
            "parts": cap_rows,
        },
        "limitations": [
            "The cap geometry is separate from the monoblock and is not fused to it.",
            "The nine 3.2 mm openings inherit sensitivity-study centres; no standard fastener is selected.",
            "The cap is a geometric proxy. No material, stiffness, bending, stress, fatigue or load transfer is validated.",
            "No head/washer hardware, tool access, thread engagement, preload or retention is defined.",
            "The cap underside support fraction is inherited from a projection screen; it is not contact pressure or a structural capacity metric.",
            "No bearing-life, loaded kinematics, vehicle lifting or manufacturing release is authorized.",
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
        "topology": {key: value for key, value in report["topology"].items() if key != "parts"},
        "dimensions": report["dimensions"],
    }, indent=2))


if __name__ == "__main__":
    main()
