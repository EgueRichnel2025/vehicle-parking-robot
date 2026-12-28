#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build 144 independent inboard hexagonal retention-envelope geometry proxies."""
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
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_nut_envelope_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_nut_envelope_candidate_v1.json"

PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
NUT_PREFIX = "MECANUM_INBOARD_RETENTION_NUT_ENVELOPE |"
COLLECTION_NAME = "MECANUM_INBOARD_RETENTION_ENVELOPE_PROXIES"
OUTER_CIRCUMDIAMETER_MM = 7.0
OUTER_CIRCUMRADIUS_MM = OUTER_CIRCUMDIAMETER_MM / 2.0
BORE_DIAMETER_MM = 3.6
BORE_RADIUS_MM = BORE_DIAMETER_MM / 2.0
THICKNESS_MM = 2.5
ANGULAR_SEGMENTS = 48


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
        raise RuntimeError("Expected nine reference centres for each of 16 interfaces")
    return sites


def hex_outer_radius(angle):
    sector = math.floor((angle % (2.0 * math.pi)) / (math.pi / 3.0))
    side_normal = (sector + 0.5) * math.pi / 3.0
    apothem = OUTER_CIRCUMRADIUS_MM * math.cos(math.pi / 6.0)
    return apothem / math.cos(angle - side_normal)


def create_hex_ring_mesh(name, centre_x_mm, centre_z_mm, y_min_mm, y_max_mm):
    vertices = []
    outer_bottom, inner_bottom, outer_top, inner_top = [], [], [], []
    for index in range(ANGULAR_SEGMENTS):
        angle = 2.0 * math.pi * index / ANGULAR_SEGMENTS
        outer_radius = hex_outer_radius(angle)
        cos_angle, sin_angle = math.cos(angle), math.sin(angle)
        x_outer = (centre_x_mm + outer_radius * cos_angle) / 1000.0
        z_outer = (centre_z_mm + outer_radius * sin_angle) / 1000.0
        x_inner = (centre_x_mm + BORE_RADIUS_MM * cos_angle) / 1000.0
        z_inner = (centre_z_mm + BORE_RADIUS_MM * sin_angle) / 1000.0

        outer_bottom.append(len(vertices))
        vertices.append((x_outer, y_min_mm / 1000.0, z_outer))
        inner_bottom.append(len(vertices))
        vertices.append((x_inner, y_min_mm / 1000.0, z_inner))
        outer_top.append(len(vertices))
        vertices.append((x_outer, y_max_mm / 1000.0, z_outer))
        inner_top.append(len(vertices))
        vertices.append((x_inner, y_max_mm / 1000.0, z_inner))

    faces = []
    for index in range(ANGULAR_SEGMENTS):
        nxt = (index + 1) % ANGULAR_SEGMENTS
        faces.append((outer_bottom[index], outer_bottom[nxt], outer_top[nxt], outer_top[index]))
        faces.append((inner_bottom[nxt], inner_bottom[index], inner_top[index], inner_top[nxt]))
        faces.append((outer_top[index], outer_top[nxt], inner_top[nxt], inner_top[index]))
        faces.append((outer_bottom[nxt], outer_bottom[index], inner_bottom[index], inner_bottom[nxt]))

    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def topology_metrics(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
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


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    if len(plates) != 16:
        raise RuntimeError(f"Expected 16 drilled side plates, got {len(plates)}")
    plate_by_key = {identity(obj): obj for obj in plates}
    sites_by_key = load_sites()

    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)
    created = []
    interface_rows = []
    for key in sorted(sites_by_key):
        robot, wheel, side = key
        plate = plate_by_key[key]
        plate_y_values = [float(vertex.co.y) * 1000.0 for vertex in plate.data.vertices]
        inner_face_y = max(plate_y_values) if side == "LEFT" else min(plate_y_values)
        inward_sign = 1.0 if side == "LEFT" else -1.0
        if side == "LEFT":
            nut_y_min, nut_y_max = inner_face_y, inner_face_y + THICKNESS_MM
        else:
            nut_y_min, nut_y_max = inner_face_y - THICKNESS_MM, inner_face_y

        rows = []
        for site in sorted(sites_by_key[key], key=lambda item: item["candidate_index"]):
            name = (
                f"{NUT_PREFIX} {robot} | {wheel} | {side} | "
                f"SITE {site['candidate_index']:02d}"
            )
            mesh = create_hex_ring_mesh(
                name, site["x_mm"], site["z_mm"], nut_y_min, nut_y_max
            )
            obj = bpy.data.objects.new(name, mesh)
            collection.objects.link(obj)
            obj.parent = plate.parent
            obj.matrix_local = Matrix.Identity(4)
            obj["topology_role"] = "INBOARD_HEXAGONAL_RETENTION_ENVELOPE_GEOMETRY_PROXY"
            obj["study_status"] = "GEOMETRY_ONLY_NOT_HARDWARE_SELECTION"
            obj["source_side_plate"] = plate.name
            obj["reference_candidate_index"] = site["candidate_index"]
            obj["reference_centre_x_mm"] = site["x_mm"]
            obj["reference_centre_z_mm"] = site["z_mm"]
            obj["outer_circumdiameter_mm"] = OUTER_CIRCUMDIAMETER_MM
            obj["outer_circumradius_mm"] = OUTER_CIRCUMRADIUS_MM
            obj["across_flats_mm"] = OUTER_CIRCUMDIAMETER_MM * math.cos(math.pi / 6.0)
            obj["central_bore_diameter_mm"] = BORE_DIAMETER_MM
            obj["axial_thickness_mm"] = THICKNESS_MM
            obj["inboard_contact_plane_local_y_mm"] = inner_face_y
            obj["fastener_standard_selected"] = False
            obj["thread_defined"] = False
            obj["material_selected"] = False
            obj["joint_capacity_validated"] = False
            obj["structural_release"] = False
            obj["manufacturing_release_authorized"] = False
            topology = topology_metrics(mesh)
            created.append(obj)
            rows.append({
                "name": obj.name,
                "reference_candidate_index": site["candidate_index"],
                "centre_x_mm": site["x_mm"],
                "centre_z_mm": site["z_mm"],
                "contact_plane_local_y_mm": inner_face_y,
                "y_extent_local_mm": [nut_y_min, nut_y_max],
                "topology": topology,
            })
        interface_rows.append({
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "side_plate": plate.name,
            "inner_face_local_y_mm": inner_face_y,
            "nut_envelopes": rows,
        })

    scene["study"] = "compact_v2_mecanum_inboard_nut_envelope_candidate_v1"
    scene["study_status"] = "144_INBOARD_RETENTION_ENVELOPES_BUILT_VALIDATION_PENDING"
    scene["inboard_retention_envelope_count"] = len(created)
    scene["inboard_retention_outer_circumdiameter_mm"] = OUTER_CIRCUMDIAMETER_MM
    scene["inboard_retention_central_bore_diameter_mm"] = BORE_DIAMETER_MM
    scene["inboard_retention_thickness_mm"] = THICKNESS_MM
    scene["fastener_standard_selected"] = False
    scene["thread_defined"] = False
    scene["material_selected"] = False
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.context.view_layer.update()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    report = {
        "audit": "compact_v2_mecanum_inboard_nut_envelope_candidate_v1",
        "status": "INBOARD_HEXAGONAL_RETENTION_ENVELOPES_BUILT_VALIDATION_PENDING",
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "counts": {
            "interfaces": len(interface_rows),
            "envelopes_per_interface": 9,
            "total_envelopes": len(created),
            "side_plates": len(plates),
        },
        "dimensions": {
            "outer_circumdiameter_mm": OUTER_CIRCUMDIAMETER_MM,
            "outer_circumradius_mm": OUTER_CIRCUMRADIUS_MM,
            "across_flats_mm": OUTER_CIRCUMDIAMETER_MM * math.cos(math.pi / 6.0),
            "central_bore_diameter_mm": BORE_DIAMETER_MM,
            "axial_thickness_mm": THICKNESS_MM,
            "angular_mesh_segments": ANGULAR_SEGMENTS,
        },
        "topology": {
            "all_envelopes_watertight": all(row["topology"]["watertight"] for interface in interface_rows for row in interface["nut_envelopes"]),
            "all_envelopes_single_component": all(row["topology"]["connected_components"] == 1 for interface in interface_rows for row in interface["nut_envelopes"]),
            "minimum_signed_volume_mm3": min(row["topology"]["signed_volume_mm3"] for interface in interface_rows for row in interface["nut_envelopes"]),
            "maximum_signed_volume_mm3": max(row["topology"]["signed_volume_mm3"] for interface in interface_rows for row in interface["nut_envelopes"]),
        },
        "interfaces": interface_rows,
        "limitations": [
            "These are abstract hexagonal envelope proxies, not standard nuts or commercially selected fasteners.",
            "The 3.6 mm central opening is geometric clearance only; no thread or bolt engagement is modelled.",
            "The envelopes are positioned against the inboard face using the sampled 7 mm seat-support and 7 mm by 2.5 mm internal-clearance studies.",
            "No material, plating, wrench access, tightening torque, preload, bearing pressure, cap stiffness or joint capacity is validated.",
            "No fastener retention, axle-pin retention, bearing selection, loaded motion, structural release or manufacturing release is authorized.",
        ],
        "authorizations": {
            "fastener_standard_selected": False,
            "thread_defined": False,
            "material_selected": False,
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
        "topology": report["topology"],
    }, indent=2))


if __name__ == "__main__":
    main()
