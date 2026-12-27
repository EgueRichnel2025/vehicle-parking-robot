#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the V1 integral Mecanum shear-key CAD candidate."""
from __future__ import annotations
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
FASTENER_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER"
NUT_PREFIX = "MECANUM_OUTBOARD_DRIVE_CAPTIVE_NUT"
KEY_COUNT = 9
KEY_PROJECTION_MM = 1.0
MORTISE_DEPTH_MM = 1.2
EXPECTED_TONGUE_TIP_RAY_MM = 0.10
EXPECTED_MORTISE_FLOOR_RAY_MM = 1.25
RAY_TOLERANCE_MM = 0.03


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            vert = stack.pop()
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "connected_components": components,
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "signed_volume_mm3": bm.calc_volume(signed=True) * 1e9,
    }
    bm.free()
    return result


def first_hit_mm(tree, x_mm, z_mm, y_mm, direction_y, max_distance_mm):
    loc, _normal, _face_index, distance = tree.ray_cast(
        Vector((x_mm / 1000.0, y_mm / 1000.0, z_mm / 1000.0)),
        Vector((0.0, direction_y, 0.0)),
        max_distance_mm / 1000.0,
    )
    return None if loc is None else distance * 1000.0


def main():
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    if build.get("status") != "INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("Build report status is not the expected geometry-only state")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))

    monoblocks, plates, fasteners, nuts = {}, {}, {}, {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        prefix = obj.name.split("|")[0].strip()
        if prefix == MONOBLOCK_PREFIX:
            monoblocks[identity(obj)] = obj
        elif prefix == PLATE_PREFIX:
            plates[identity(obj)] = obj
        elif prefix == FASTENER_PREFIX:
            fasteners.setdefault(identity(obj), []).append(obj)
        elif prefix == NUT_PREFIX:
            nuts.setdefault(identity(obj), []).append(obj)

    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError("Reopened scene does not contain 16 monoblocks and 16 side plates")
    if sum(map(len, fasteners.values())) != 144 or sum(map(len, nuts.values())) != 144:
        raise RuntimeError("Reopened scene does not preserve all 144 fastener and captive-nut envelopes")

    interface_results = []
    failures = []
    for row in build["interfaces"]:
        key = (row["robot_end"], row["wheel_position"], row["face_side"])
        mono, plate = monoblocks[key], plates[key]
        side = key[2]
        mono_topology, plate_topology = topology(mono), topology(plate)
        mono_tree, plate_tree = BVHTree.FromObject(mono, bpy.context.evaluated_depsgraph_get()), BVHTree.FromObject(plate, bpy.context.evaluated_depsgraph_get())
        interface_y = float(row["interface_plane_local_y_mm"])
        site_results = []
        for site in row["sites"]:
            cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
            if side == "LEFT":
                tongue_start_y, tongue_direction = interface_y + 1.10, -1.0
                mortise_start_y, mortise_direction = interface_y - 0.05, 1.0
            else:
                tongue_start_y, tongue_direction = interface_y - 1.10, 1.0
                mortise_start_y, mortise_direction = interface_y + 0.05, -1.0
            tongue_distance = first_hit_mm(mono_tree, cx, cz, tongue_start_y, tongue_direction, 0.30)
            mortise_distance = first_hit_mm(plate_tree, cx, cz, mortise_start_y, mortise_direction, 1.50)
            tongue_ok = tongue_distance is not None and abs(tongue_distance - EXPECTED_TONGUE_TIP_RAY_MM) <= RAY_TOLERANCE_MM
            mortise_ok = mortise_distance is not None and abs(mortise_distance - EXPECTED_MORTISE_FLOOR_RAY_MM) <= RAY_TOLERANCE_MM
            if not tongue_ok:
                failures.append(f"{key} site {site['site_index']}: tongue tip ray {tongue_distance}")
            if not mortise_ok:
                failures.append(f"{key} site {site['site_index']}: mortise floor ray {mortise_distance}")
            site_results.append({
                "site_index": site["site_index"],
                "tongue_tip_ray_distance_mm": tongue_distance,
                "mortise_floor_ray_distance_mm": mortise_distance,
                "tongue_tip_verified": tongue_ok,
                "mortise_depth_verified": mortise_ok,
            })

        topology_ok = (
            mono_topology["connected_components"] == 1
            and plate_topology["connected_components"] == 1
            and mono_topology["nonmanifold_edges"] == 0
            and plate_topology["nonmanifold_edges"] == 0
            and mono_topology["boundary_edges"] == 0
            and plate_topology["boundary_edges"] == 0
            and mono_topology["signed_volume_mm3"] > 0
            and plate_topology["signed_volume_mm3"] > 0
        )
        if not topology_ok:
            failures.append(f"{key}: topology check failed")
        if int(mono.get("positive_shear_key_candidate_count", 0)) != KEY_COUNT:
            failures.append(f"{key}: monoblock key metadata mismatch")
        if int(plate.get("positive_shear_key_mortise_count", 0)) != KEY_COUNT:
            failures.append(f"{key}: side-plate mortise metadata mismatch")

        interface_results.append({
            "robot_end": key[0],
            "wheel_position": key[1],
            "face_side": side,
            "monoblock_topology": mono_topology,
            "side_plate_topology": plate_topology,
            "connected_closed_meshes": topology_ok,
            "tongue_tip_rays_verified": sum(item["tongue_tip_verified"] for item in site_results),
            "mortise_floor_rays_verified": sum(item["mortise_depth_verified"] for item in site_results),
            "sites": site_results,
        })

    passed = not failures and len(interface_results) == 16 and all(
        row["tongue_tip_rays_verified"] == KEY_COUNT
        and row["mortise_floor_rays_verified"] == KEY_COUNT
        and row["connected_closed_meshes"]
        for row in interface_results
    )
    result = {
        "audit": "compact_v2_mecanum_integral_positive_shear_key_candidate_v1_independent_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY" if passed else "INDEPENDENT_REOPEN_VALIDATION_FAILED_INTEGRAL_POSITIVE_SHEAR_KEY_V1",
        "reopened_scene": str(SCENE.relative_to(ROOT)),
        "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "counts": {
            "interfaces": len(interface_results),
            "monoblocks": len(monoblocks),
            "side_plates": len(plates),
            "fastener_envelopes_preserved": sum(map(len, fasteners.values())),
            "captive_nut_envelopes_preserved": sum(map(len, nuts.values())),
            "tongue_tip_rays_checked": sum(row["tongue_tip_rays_verified"] for row in interface_results),
            "mortise_floor_rays_checked": sum(row["mortise_floor_rays_verified"] for row in interface_results),
        },
        "ray_checks": {
            "expected_tongue_tip_distance_mm": EXPECTED_TONGUE_TIP_RAY_MM,
            "expected_mortise_floor_distance_mm": EXPECTED_MORTISE_FLOOR_RAY_MM,
            "tolerance_mm": RAY_TOLERANCE_MM,
        },
        "interfaces": interface_results,
        "failures": failures,
        "authorizations": {
            "independent_reopen_validation_passed": passed,
            "all_modified_monoblocks_closed_single_component": all(row["monoblock_topology"]["connected_components"] == 1 and row["monoblock_topology"]["nonmanifold_edges"] == 0 and row["monoblock_topology"]["boundary_edges"] == 0 for row in interface_results),
            "all_modified_side_plates_closed_single_component": all(row["side_plate_topology"]["connected_components"] == 1 and row["side_plate_topology"]["nonmanifold_edges"] == 0 and row["side_plate_topology"]["boundary_edges"] == 0 for row in interface_results),
            "key_engagement_geometry_verified": sum(row["tongue_tip_rays_verified"] for row in interface_results) == 144,
            "mortise_depth_geometry_verified": sum(row["mortise_floor_rays_verified"] for row in interface_results) == 144,
            "key_bearing_capacity_validated": False,
            "joint_strength_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "counts": result["counts"], "failures": failures[:20]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
