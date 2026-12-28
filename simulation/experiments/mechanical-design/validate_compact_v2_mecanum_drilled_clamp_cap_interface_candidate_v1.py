#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and validate the coordinated cap/monoblock/sideplate clearance bores."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1_validation.json"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"

PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
HOLE_DIAMETER_MM = 3.2
RAY_CLEAR_RADIUS_MM = 1.55
RAY_WALL_RADIUS_MM = 1.70
RAY_ANGLES = 16
OUTER_FACE_OFFSET_MM = 0.2
RAY_DISTANCE_M = 0.01
EXPECTED_INTERFACES = 16
EXPECTED_SITES_PER_INTERFACE = 9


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
    if len(sites) != EXPECTED_INTERFACES or any(len(rows) != EXPECTED_SITES_PER_INTERFACE for rows in sites.values()):
        raise RuntimeError("Reference-centre CSV does not contain nine centres for all 16 interfaces")
    return sites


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
    signed_volume = float(bm.calc_volume(signed=True)) * 1e9
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "boundary_edges": boundary_edges,
        "nonmanifold_edges": nonmanifold_edges,
        "connected_components": components,
        "signed_volume_mm3": signed_volume,
        "watertight": boundary_edges == 0 and nonmanifold_edges == 0,
    }
    bm.free()
    return result


def y_extents_mm(obj):
    ys = [float(vertex.co.y) * 1000.0 for vertex in obj.data.vertices]
    return min(ys), max(ys)


def ray_hit(obj, x_mm, y_mm, z_mm, direction):
    hit, location, normal, face_index = obj.ray_cast(
        Vector((x_mm / 1000.0, y_mm / 1000.0, z_mm / 1000.0)),
        direction,
        distance=RAY_DISTANCE_M,
    )
    return bool(hit), int(face_index) if hit else None


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    if (len(plates), len(monoblocks), len(caps)) != (16, 16, 16):
        raise RuntimeError(f"Expected 16 of each outer layer, got {len(plates)}/{len(monoblocks)}/{len(caps)}")
    plate_by_key = {identity(obj): obj for obj in plates}
    mono_by_key = {identity(obj): obj for obj in monoblocks}
    cap_by_key = {identity(obj): obj for obj in caps}
    if any(len(mapping) != EXPECTED_INTERFACES for mapping in (plate_by_key, mono_by_key, cap_by_key)):
        raise RuntimeError("Outer-layer interface identities are not unique")

    sites_by_key = load_sites()
    layer_rows = []
    total_holes = 0
    centre_rays = 0
    centre_rays_clear = 0
    clear_ring_rays = 0
    clear_ring_rays_expected = 0
    wall_ring_rays = 0
    wall_ring_hits = 0
    topology_rows = []
    contact_deviations = []
    hole_failures = []

    for key in sorted(sites_by_key):
        robot, wheel, side = key
        direction = Vector((0.0, 1.0, 0.0)) if side == "LEFT" else Vector((0.0, -1.0, 0.0))
        layer_objects = (
            ("CAP", cap_by_key[key]),
            ("MONOBLOCK", mono_by_key[key]),
            ("SIDE_PLATE", plate_by_key[key]),
        )
        interface_row = {
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "clearance_hole_diameter_mm": HOLE_DIAMETER_MM,
            "layers": [],
        }
        for layer_name, obj in layer_objects:
            y_min, y_max = y_extents_mm(obj)
            outside_y = y_min - OUTER_FACE_OFFSET_MM if side == "LEFT" else y_max + OUTER_FACE_OFFSET_MM
            topology = topology_metrics(obj)
            topology_rows.append({"object": obj.name, "layer": layer_name, **topology})
            layer_row = {
                "layer": layer_name,
                "object": obj.name,
                "y_extent_local_mm": [y_min, y_max],
                "outside_ray_origin_y_mm": outside_y,
                "topology": topology,
                "holes": [],
            }
            for site in sites_by_key[key]:
                total_holes += 1
                centre_rays += 1
                hit, face = ray_hit(obj, site["x_mm"], outside_y, site["z_mm"], direction)
                centre_rays_clear += int(not hit)
                hole_row = {
                    "candidate_index": site["candidate_index"],
                    "centre_x_mm": site["x_mm"],
                    "centre_z_mm": site["z_mm"],
                    "centre_ray_clear": not hit,
                    "centre_hit_face_index": face,
                    "clear_radius_samples": [],
                    "wall_radius_samples": [],
                }
                if hit:
                    hole_failures.append({
                        "interface": f"{robot}/{wheel}/{side}",
                        "layer": layer_name,
                        "candidate_index": site["candidate_index"],
                        "sample": "centre",
                        "face_index": face,
                    })

                for angle_index in range(RAY_ANGLES):
                    angle = 2.0 * math.pi * angle_index / RAY_ANGLES
                    clear_x = site["x_mm"] + RAY_CLEAR_RADIUS_MM * math.cos(angle)
                    clear_z = site["z_mm"] + RAY_CLEAR_RADIUS_MM * math.sin(angle)
                    clear_hit, clear_face = ray_hit(obj, clear_x, outside_y, clear_z, direction)
                    clear_ring_rays_expected += 1
                    clear_ring_rays += int(not clear_hit)
                    hole_row["clear_radius_samples"].append({
                        "angle_deg": math.degrees(angle),
                        "clear": not clear_hit,
                        "hit_face_index": clear_face,
                    })
                    if clear_hit:
                        hole_failures.append({
                            "interface": f"{robot}/{wheel}/{side}",
                            "layer": layer_name,
                            "candidate_index": site["candidate_index"],
                            "sample": f"clear_radius_{RAY_CLEAR_RADIUS_MM:.2f}mm",
                            "angle_deg": math.degrees(angle),
                            "face_index": clear_face,
                        })

                    wall_x = site["x_mm"] + RAY_WALL_RADIUS_MM * math.cos(angle)
                    wall_z = site["z_mm"] + RAY_WALL_RADIUS_MM * math.sin(angle)
                    wall_hit, wall_face = ray_hit(obj, wall_x, outside_y, wall_z, direction)
                    wall_ring_rays += 1
                    wall_ring_hits += int(wall_hit)
                    hole_row["wall_radius_samples"].append({
                        "angle_deg": math.degrees(angle),
                        "wall_hit": wall_hit,
                        "hit_face_index": wall_face,
                    })
                    if not wall_hit:
                        hole_failures.append({
                            "interface": f"{robot}/{wheel}/{side}",
                            "layer": layer_name,
                            "candidate_index": site["candidate_index"],
                            "sample": f"wall_radius_{RAY_WALL_RADIUS_MM:.2f}mm",
                            "angle_deg": math.degrees(angle),
                            "face_index": None,
                        })
                layer_row["holes"].append(hole_row)
            interface_row["layers"].append(layer_row)

        plate = plate_by_key[key]
        monoblock = mono_by_key[key]
        cap = cap_by_key[key]
        plate_min, plate_max = y_extents_mm(plate)
        mono_min, mono_max = y_extents_mm(monoblock)
        cap_min, cap_max = y_extents_mm(cap)
        if side == "LEFT":
            contact_a, contact_b = mono_max, plate_min
            cap_contact, mono_outer = cap_max, mono_min
        else:
            contact_a, contact_b = mono_min, plate_max
            cap_contact, mono_outer = cap_min, mono_max
        contact_deviations.append(abs(contact_a - contact_b))
        contact_deviations.append(abs(cap_contact - mono_outer))
        interface_row["monoblock_plate_contact_deviation_mm"] = abs(contact_a - contact_b)
        interface_row["cap_monoblock_contact_deviation_mm"] = abs(cap_contact - mono_outer)
        layer_rows.append(interface_row)

    expected_holes = EXPECTED_INTERFACES * EXPECTED_SITES_PER_INTERFACE * 3
    topology_pass = all(
        row["watertight"] and row["connected_components"] == 1 and row["signed_volume_mm3"] > 0.0
        for row in topology_rows
    )
    centre_pass = centre_rays == expected_holes and centre_rays_clear == expected_holes
    clear_ring_pass = clear_ring_rays_expected == expected_holes * RAY_ANGLES and clear_ring_rays == clear_ring_rays_expected
    wall_ring_pass = wall_ring_rays == expected_holes * RAY_ANGLES and wall_ring_hits == wall_ring_rays
    contact_pass = max(contact_deviations) <= 1e-5

    max_abs_y = max(
        abs(float(vertex.co.y)) * 1000.0
        for obj in plates + monoblocks + caps for vertex in obj.data.vertices
    )
    package_width = max_abs_y * 2.0
    package_pass = package_width <= 44.0 + 1e-9
    all_pass = topology_pass and centre_pass and clear_ring_pass and wall_ring_pass and contact_pass and package_pass

    report = {
        "audit": "compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_COORDINATED_3_LAYER_CLEARANCE_BORES_GEOMETRY_ONLY" if all_pass else "DRILLED_CLAMP_CAP_INTERFACE_REQUIRES_REVIEW",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {
            "interfaces": len(layer_rows),
            "caps": len(caps),
            "monoblocks": len(monoblocks),
            "side_plates": len(plates),
            "clearance_holes_per_interface": EXPECTED_SITES_PER_INTERFACE,
            "aligned_openings_total": expected_holes,
            "centre_rays_expected": expected_holes,
            "centre_rays_clear": centre_rays_clear,
            "clear_ring_rays_expected": clear_ring_rays_expected,
            "clear_ring_rays_clear": clear_ring_rays,
            "wall_ring_rays_expected": wall_ring_rays,
            "wall_ring_rays_hit": wall_ring_hits,
        },
        "hole_geometry": {
            "nominal_diameter_mm": HOLE_DIAMETER_MM,
            "nominal_radius_mm": HOLE_DIAMETER_MM / 2.0,
            "clear_ring_sample_radius_mm": RAY_CLEAR_RADIUS_MM,
            "wall_ring_sample_radius_mm": RAY_WALL_RADIUS_MM,
            "angles_per_ring": RAY_ANGLES,
            "method": "object-local ray casts across each layer from its outboard face",
            "continuous_cylindrical_clearance_proven": False,
        },
        "topology": {
            "all_outer_layer_meshes_watertight": topology_pass,
            "all_outer_layer_meshes_single_component": all(row["connected_components"] == 1 for row in topology_rows),
            "minimum_signed_volume_mm3": min(row["signed_volume_mm3"] for row in topology_rows),
            "maximum_signed_volume_mm3": max(row["signed_volume_mm3"] for row in topology_rows),
            "objects_checked": len(topology_rows),
        },
        "interfaces": {
            "maximum_contact_plane_deviation_mm": max(contact_deviations),
        },
        "packaging": {
            "maximum_axial_width_mm": package_width,
            "axial_limit_mm": 44.0,
            "remaining_axial_margin_mm": 44.0 - package_width,
        },
        "checks": {
            "outer_layer_topology_pass": topology_pass,
            "all_hole_centres_clear": centre_pass,
            "clearance_ring_1_55mm_clear": clear_ring_pass,
            "wall_ring_1_70mm_material_hits": wall_ring_pass,
            "cap_monoblock_plate_contact_pass": contact_pass,
            "axial_package_pass": package_pass,
        },
        "hole_failures": hole_failures,
        "interfaces_detail": layer_rows,
        "limitations": [
            "The saved scene is independently reopened; verification is geometric only.",
            "Ray samples confirm the expected void and surrounding material at selected radii but do not prove a mathematically continuous cylindrical tolerance envelope.",
            "The nine-hole pattern remains a sensitivity-study geometry, not a released fastener pattern.",
            "No screw, nut, washer, thread, preload, tool access, retention method or tightening process is selected.",
            "No material, edge tear-out, local bearing pressure, plate bending, cap stiffness, fatigue, joint capacity or load transfer is evaluated.",
            "The internal wheel-space clearance was separately sample-ray screened; those discrete rays are not a continuous swept-fastener proof.",
            "Loaded motion, structural release and manufacturing release remain unauthorized.",
        ],
        "authorizations": {
            "fastener_selected": False,
            "continuous_cylindrical_clearance_proven": False,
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
        "topology": report["topology"],
        "interfaces": report["interfaces"],
        "packaging": report["packaging"],
        "checks": report["checks"],
        "failure_count": len(hole_failures),
        "failure_sample": hole_failures[:20],
    }, indent=2))
    if not all_pass:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
