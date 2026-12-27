#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the site-3 local-relief Mecanum CAD experiment."""
from __future__ import annotations
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_site3_local_relief_candidate_v1.blend"
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1.json"
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
SOURCE_VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1_validation.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
FASTENER_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER"
NUT_PREFIX = "MECANUM_OUTBOARD_DRIVE_CAPTIVE_NUT"
KEY_COUNT = 9
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
MORTISE_SIDE_CLEARANCE_MM = 0.15
ROOT_FILLET_RADIUS_MM = 0.402
ROOT_FILLET_PROBE_Y_MM = 0.05
ROOT_FILLET_PROBE_START_RADIAL_MM = KEY_RADIAL_LENGTH_MM / 2 + 0.5
ROOT_FILLET_EXPECTED_RAY_MM = 0.281
ROOT_FILLET_RAY_TOLERANCE_MM = 0.03
MORTISE_DEPTH_MM = 1.2
MORTISE_MOUTH_RELIEF_DEPTH_MM = 0.402
MORTISE_MOUTH_EXPECTED_RAY_MM = 0.452
MORTISE_EXPECTED_FLOOR_RAY_MM = 1.25
DEPTH_RAY_TOLERANCE_MM = 0.03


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
        "vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
        "connected_components": components,
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "signed_volume_mm3": bm.calc_volume(signed=True) * 1e9,
    }
    bm.free()
    return result


def ray_distance_mm(tree, origin, direction, max_distance_mm):
    _loc, _normal, _face_index, distance = tree.ray_cast(
        Vector(tuple(value / 1000.0 for value in origin)),
        Vector(direction), max_distance_mm / 1000.0,
    )
    return None if distance is None else distance * 1000.0


def main():
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_validation = json.loads(SOURCE_VALIDATION.read_text(encoding="utf-8"))
    if build.get("status") != "MECANUM_SHEAR_KEY_SITE3_LOCAL_RELIEF_V1_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("Site-3 local relief build report is not in the expected geometry-only state")
    if source_validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY":
        raise RuntimeError("V1 source independent validation has not passed")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    depsgraph = bpy.context.evaluated_depsgraph_get()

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
        raise RuntimeError("Reopened V2 scene does not contain 16 monoblocks and 16 side plates")
    if sum(map(len, fasteners.values())) != 144 or sum(map(len, nuts.values())) != 144:
        raise RuntimeError("Reopened V2 scene does not preserve all 144 fastener and captive-nut envelopes")

    interface_results = []
    failures = []
    for row in build["interfaces"]:
        key = (row["robot_end"], row["wheel_position"], row["face_side"])
        mono, plate = monoblocks[key], plates[key]
        side = key[2]
        mono_topology, plate_topology = topology(mono), topology(plate)
        mono_tree = BVHTree.FromObject(mono, depsgraph)
        plate_tree = BVHTree.FromObject(plate, depsgraph)
        interface_y = float(row["interface_plane_local_y_mm"])
        sign = 1.0 if side == "LEFT" else -1.0
        site_results = []
        for site in row["sites"]:
            cx, cz = float(source["interfaces"][0]["sites"][0]["key_centre_x_mm"]), 0.0
            # Each V2 site maps back to the corresponding V1 site by stable site index.
            source_row = next(item for item in source["interfaces"] if (item["robot_end"], item["wheel_position"], item["face_side"]) == key)
            source_site = next(item for item in source_row["sites"] if int(item["site_index"]) == int(site["site_index"]))
            cx, cz = float(source_site["key_centre_x_mm"]), float(source_site["key_centre_z_mm"])
            angle = math.radians(float(source_site["key_angle_deg"]))
            ux, uz = math.cos(angle), math.sin(angle)
            tx, tz = -uz, ux

            # Cast across the rounded root flank, just 0.05 mm from the mating plane.
            probe_y = interface_y + sign * ROOT_FILLET_PROBE_Y_MM
            start_dr = ROOT_FILLET_PROBE_START_RADIAL_MM
            root_origin = (cx + start_dr * ux, probe_y, cz + start_dr * uz)
            root_distance = ray_distance_mm(mono_tree, root_origin, (-ux, 0.0, -uz), 0.65)
            root_ok = root_distance is not None and abs(root_distance - ROOT_FILLET_EXPECTED_RAY_MM) <= ROOT_FILLET_RAY_TOLERANCE_MM
            if not root_ok:
                failures.append(f"{key} site {site['site_index']}: root fillet radial probe distance {root_distance}")

            # Confirm the original key projection and the full-depth main mortise remain unchanged.
            if side == "LEFT":
                tip_origin = (cx, interface_y + 1.10, cz)
                tip_direction = (0.0, -1.0, 0.0)
                main_origin = (cx, interface_y - 0.05, cz)
                main_direction = (0.0, 1.0, 0.0)
                mouth_origin_y = interface_y - 0.05
                mouth_direction = (0.0, 1.0, 0.0)
            else:
                tip_origin = (cx, interface_y - 1.10, cz)
                tip_direction = (0.0, 1.0, 0.0)
                main_origin = (cx, interface_y + 0.05, cz)
                main_direction = (0.0, -1.0, 0.0)
                mouth_origin_y = interface_y + 0.05
                mouth_direction = (0.0, -1.0, 0.0)
            tip_distance = ray_distance_mm(mono_tree, tip_origin, tip_direction, 0.30)
            main_floor_distance = ray_distance_mm(plate_tree, main_origin, main_direction, 1.50)
            tip_ok = tip_distance is not None and abs(tip_distance - 0.10) <= DEPTH_RAY_TOLERANCE_MM
            main_ok = main_floor_distance is not None and abs(main_floor_distance - MORTISE_EXPECTED_FLOOR_RAY_MM) <= DEPTH_RAY_TOLERANCE_MM
            if not tip_ok:
                failures.append(f"{key} site {site['site_index']}: tongue tip ray distance {tip_distance}")
            if not main_ok:
                failures.append(f"{key} site {site['site_index']}: main mortise floor ray distance {main_floor_distance}")

            # Sample the shallow mouth relief outside the unchanged main mortise footprint.
            mouth_probe_dr = KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM / 2
            mouth_x = cx + mouth_probe_dr * ux
            mouth_z = cz + mouth_probe_dr * uz
            mouth_origin = (mouth_x, mouth_origin_y, mouth_z)
            mouth_distance = ray_distance_mm(plate_tree, mouth_origin, mouth_direction, 0.50)
            mouth_ok = mouth_distance is not None and abs(mouth_distance - MORTISE_MOUTH_EXPECTED_RAY_MM) <= DEPTH_RAY_TOLERANCE_MM
            if not mouth_ok:
                failures.append(f"{key} site {site['site_index']}: entry-relief floor ray distance {mouth_distance}")

            clip_floor_distance = None
            clip_floor_ok = None
            if int(site["site_index"]) == 3:
                clip_row = next((item for item in row.get("site3_local_corner_clip", []) if int(item["site_index"]) == 3), None)
                if clip_row is None:
                    failures.append(f"{key} site 3: local corner clip record missing")
                    clip_floor_ok = False
                else:
                    corner_index = int(clip_row["corner_index"])
                    tangential_sign = -1.0 if corner_index == 1 else 1.0
                    half_r = KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM
                    half_t = KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM
                    cutback = float(clip_row["corner_cutback_mm"])
                    probe_inset = 0.025 / math.sqrt(2.0)
                    probe_dr = half_r - cutback / 2 - probe_inset
                    probe_dt = tangential_sign * (half_t - cutback / 2 - probe_inset)
                    clip_x = cx + probe_dr * ux + probe_dt * tx
                    clip_z = cz + probe_dr * uz + probe_dt * tz
                    if side == "LEFT":
                        clip_origin = (clip_x, interface_y - 0.05, clip_z)
                        clip_direction = (0.0, 1.0, 0.0)
                    else:
                        clip_origin = (clip_x, interface_y + 0.05, clip_z)
                        clip_direction = (0.0, -1.0, 0.0)
                    clip_floor_distance = ray_distance_mm(plate_tree, clip_origin, clip_direction, 0.60)
                    clip_floor_ok = clip_floor_distance is not None and abs(clip_floor_distance - MORTISE_MOUTH_EXPECTED_RAY_MM) <= DEPTH_RAY_TOLERANCE_MM
                    if not clip_floor_ok:
                        failures.append(f"{key} site 3: clipped-corner relief floor ray distance {clip_floor_distance}")

            site_results.append({
                "site_index": int(site["site_index"]),
                "root_fillet_probe_distance_mm": root_distance,
                "root_fillet_probe_verified": root_ok,
                "tongue_tip_ray_distance_mm": tip_distance,
                "tongue_tip_verified": tip_ok,
                "main_mortise_floor_ray_distance_mm": main_floor_distance,
                "main_mortise_depth_verified": main_ok,
                "entry_relief_floor_ray_distance_mm": mouth_distance,
                "entry_relief_depth_verified": mouth_ok,
                "clipped_corner_relief_floor_ray_distance_mm": clip_floor_distance,
                "clipped_corner_relief_floor_verified": clip_floor_ok,
            })

        mono_metadata_ok = (
            abs(float(mono.get("positive_shear_key_root_fillet_radius_mm", -1)) - ROOT_FILLET_RADIUS_MM) < 1e-6
            and int(mono.get("positive_shear_key_root_fillet_segments", 0)) == 4
            and abs(float(mono.get("positive_shear_key_candidate_count", 0)) - KEY_COUNT) < 1e-6
        )
        clip_rows = row.get("site3_local_corner_clip", [])
        clip_metadata_ok = (
            len(clip_rows) == 1
            and int(clip_rows[0]["site_index"]) == 3
            and int(clip_rows[0]["corner_index"]) in (1, 2)
            and abs(float(clip_rows[0]["corner_cutback_mm"]) - 0.10) < 1e-9
            and int(clip_rows[0]["polygon_vertex_count"]) == 5
        )
        plate_metadata_ok = (
            abs(float(plate.get("positive_shear_key_mortise_entry_relief_depth_mm", -1)) - MORTISE_MOUTH_RELIEF_DEPTH_MM) < 1e-6
            and abs(float(plate.get("positive_shear_key_mortise_entry_relief_radial_length_mm", -1)) - (KEY_RADIAL_LENGTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM))) < 1e-6
            and abs(float(plate.get("positive_shear_key_mortise_entry_relief_tangential_width_mm", -1)) - (KEY_TANGENTIAL_WIDTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM))) < 1e-6
            and int(plate.get("positive_shear_key_mortise_count", 0)) == KEY_COUNT
            and int(plate.get("positive_shear_key_site3_local_corner_clip_count", 0)) == 1
            and abs(float(plate.get("positive_shear_key_site3_local_corner_clip_cutback_mm", -1)) - 0.10) < 1e-6
            and clip_metadata_ok
        )
        if not mono_metadata_ok:
            failures.append(f"{key}: monoblock root-fillet metadata mismatch")
        if not plate_metadata_ok:
            failures.append(f"{key}: side-plate entry-relief metadata mismatch")

        topology_ok = (
            mono_topology["connected_components"] == 1 and plate_topology["connected_components"] == 1
            and mono_topology["nonmanifold_edges"] == 0 and plate_topology["nonmanifold_edges"] == 0
            and mono_topology["boundary_edges"] == 0 and plate_topology["boundary_edges"] == 0
            and mono_topology["signed_volume_mm3"] > 0 and plate_topology["signed_volume_mm3"] > 0
        )
        if not topology_ok:
            failures.append(f"{key}: closed single-component topology check failed")

        interface_results.append({
            "robot_end": key[0], "wheel_position": key[1], "face_side": side,
            "monoblock_topology": mono_topology, "side_plate_topology": plate_topology,
            "closed_single_component_meshes": topology_ok,
            "root_fillet_rays_verified": sum(item["root_fillet_probe_verified"] for item in site_results),
            "tongue_tip_rays_verified": sum(item["tongue_tip_verified"] for item in site_results),
            "main_mortise_floor_rays_verified": sum(item["main_mortise_depth_verified"] for item in site_results),
            "entry_relief_floor_rays_verified": sum(item["entry_relief_depth_verified"] for item in site_results),
            "clipped_corner_floor_rays_verified": sum(item["clipped_corner_relief_floor_verified"] is True for item in site_results),
            "metadata_verified": mono_metadata_ok and plate_metadata_ok,
            "sites": site_results,
        })

    expected = len(interface_results) == 16 and all(
        row["root_fillet_rays_verified"] == KEY_COUNT
        and row["tongue_tip_rays_verified"] == KEY_COUNT
        and row["main_mortise_floor_rays_verified"] == KEY_COUNT
        and row["entry_relief_floor_rays_verified"] == KEY_COUNT
        and row["clipped_corner_floor_rays_verified"] == 1
        and row["closed_single_component_meshes"] and row["metadata_verified"]
        for row in interface_results
    )
    passed = not failures and expected
    result = {
        "audit": "compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1_independent_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_SITE3_LOCAL_RELIEF_V1_GEOMETRY_ONLY" if passed else "INDEPENDENT_REOPEN_VALIDATION_FAILED_MECANUM_SHEAR_KEY_SITE3_LOCAL_RELIEF_V1",
        "reopened_scene": str(SCENE.relative_to(ROOT)),
        "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "counts": {
            "interfaces": len(interface_results), "monoblocks": len(monoblocks), "side_plates": len(plates),
            "fastener_envelopes_preserved": sum(map(len, fasteners.values())),
            "captive_nut_envelopes_preserved": sum(map(len, nuts.values())),
            "root_fillet_rays_checked": sum(row["root_fillet_rays_verified"] for row in interface_results),
            "tongue_tip_rays_checked": sum(row["tongue_tip_rays_verified"] for row in interface_results),
            "main_mortise_floor_rays_checked": sum(row["main_mortise_floor_rays_verified"] for row in interface_results),
            "entry_relief_floor_rays_checked": sum(row["entry_relief_floor_rays_verified"] for row in interface_results),
            "clipped_corner_floor_rays_checked": sum(row["clipped_corner_floor_rays_verified"] for row in interface_results),
        },
        "ray_checks": {
            "root_fillet_radius_mm": ROOT_FILLET_RADIUS_MM,
            "root_fillet_probe_y_offset_mm": ROOT_FILLET_PROBE_Y_MM,
            "root_fillet_expected_radial_ray_mm": ROOT_FILLET_EXPECTED_RAY_MM,
            "root_fillet_ray_tolerance_mm": ROOT_FILLET_RAY_TOLERANCE_MM,
            "main_mortise_expected_floor_ray_mm": MORTISE_EXPECTED_FLOOR_RAY_MM,
            "entry_relief_expected_floor_ray_mm": MORTISE_MOUTH_EXPECTED_RAY_MM,
            "depth_ray_tolerance_mm": DEPTH_RAY_TOLERANCE_MM,
        },
        "interfaces": interface_results,
        "failures": failures,
        "authorizations": {
            "independent_reopen_validation_passed": passed,
            "all_modified_meshes_closed_single_component": all(row["closed_single_component_meshes"] for row in interface_results),
            "root_fillet_geometry_independently_ray_verified": sum(row["root_fillet_rays_verified"] for row in interface_results) == 144,
            "tongue_projection_preserved": sum(row["tongue_tip_rays_verified"] for row in interface_results) == 144,
            "main_mortise_depth_preserved": sum(row["main_mortise_floor_rays_verified"] for row in interface_results) == 144,
            "entry_relief_depth_independently_ray_verified": sum(row["entry_relief_floor_rays_verified"] for row in interface_results) == 144,
            "site3_clipped_corner_relief_independently_ray_verified": sum(row["clipped_corner_floor_rays_verified"] for row in interface_results) == 16,
            "root_stress_concentration_validated": False,
            "joint_strength_validated": False,
            "fatigue_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "counts": result["counts"], "failures": failures[:20]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
