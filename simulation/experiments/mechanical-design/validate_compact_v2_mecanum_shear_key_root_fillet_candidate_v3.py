#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the R0.175 Mecanum key-root relief geometry."""
from __future__ import annotations
import hashlib
import json
import math
import struct
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3.json"
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
SOURCE_VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
WALL_SWEEP = ROOT / "simulation/results/compact_v2_mecanum_root_radius_local_wall_thickness_sweep_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3_validation.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
FASTENER_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER"
NUT_PREFIX = "MECANUM_OUTBOARD_DRIVE_CAPTIVE_NUT"
KEY_COUNT = 9
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
MORTISE_SIDE_CLEARANCE_MM = 0.15
KEY_PITCH_RADIUS_MM = 35.0
ROOT_FILLET_RADIUS_MM = 0.175
ROOT_FILLET_SEGMENTS = 4
ROOT_FILLET_PROBE_Y_MM = 0.05
ROOT_FILLET_PROBE_START_RADIAL_MM = KEY_RADIAL_LENGTH_MM / 2 + 0.5
ROOT_FILLET_EXPECTED_RAY_MM = 0.446865
ROOT_FILLET_RAY_TOLERANCE_MM = 0.02
MORTISE_DEPTH_MM = 1.2
MORTISE_MOUTH_RELIEF_DEPTH_MM = ROOT_FILLET_RADIUS_MM
MORTISE_MOUTH_RADIAL_LENGTH_MM = KEY_RADIAL_LENGTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM)
MORTISE_MOUTH_TANGENTIAL_WIDTH_MM = KEY_TANGENTIAL_WIDTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM)
MORTISE_MOUTH_EXPECTED_RAY_MM = 0.05 + MORTISE_MOUTH_RELIEF_DEPTH_MM
MORTISE_EXPECTED_FLOOR_RAY_MM = 1.25
DEPTH_RAY_TOLERANCE_MM = 0.03
PLATE_THICKNESS_REFERENCE_MM = 3.0
FAR_SIDE_RAY_LIMIT_MM = 4.0
WALL_FLOOR_PROBE_OFFSET_MM = 0.01
WALL_SAMPLE_PITCH_MM = 0.025
MIN_EXPLORATORY_RESIDUAL_FLOOR_MM = 0.15


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


def mesh_hash(obj):
    digest = hashlib.sha256()
    for vert in obj.data.vertices:
        digest.update(struct.pack("!3d", *vert.co))
    for polygon in obj.data.polygons:
        digest.update(struct.pack("!I", len(polygon.vertices)))
        digest.update(struct.pack(f"!{len(polygon.vertices)}I", *polygon.vertices))
    return digest.hexdigest()


def ray_distance_mm(tree, origin, direction, max_distance_mm):
    _loc, _normal, _face_index, distance = tree.ray_cast(
        Vector(tuple(value / 1000.0 for value in origin)),
        Vector(direction), max_distance_mm / 1000.0,
    )
    return None if distance is None else distance * 1000.0


def point_in_main_mortise(dr, dt):
    return (
        abs(dr) <= KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + 1e-9
        and abs(dt) <= KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + 1e-9
    )


def wall_region_samples():
    half_r = MORTISE_MOUTH_RADIAL_LENGTH_MM / 2
    half_t = MORTISE_MOUTH_TANGENTIAL_WIDTH_MM / 2
    n_r = max(1, math.ceil(2 * half_r / WALL_SAMPLE_PITCH_MM))
    n_t = max(1, math.ceil(2 * half_t / WALL_SAMPLE_PITCH_MM))
    points = []
    for i in range(n_r + 1):
        dr = -half_r + 2 * half_r * i / n_r
        for j in range(n_t + 1):
            dt = -half_t + 2 * half_t * j / n_t
            if not point_in_main_mortise(dr, dt):
                points.append((dr, dt))
    for i in range(n_r + 1):
        dr = -half_r + 2 * half_r * i / n_r
        points.extend(((dr, -half_t), (dr, half_t)))
    for j in range(n_t + 1):
        dt = -half_t + 2 * half_t * j / n_t
        points.extend(((-half_r, dt), (half_r, dt)))
    return list(dict.fromkeys(points))


def residual_wall_mm(tree, x_mm, z_mm, side, interface_y_mm):
    if side == "LEFT":
        start_y, direction = interface_y_mm + PLATE_THICKNESS_REFERENCE_MM, (0.0, -1.0, 0.0)
    else:
        start_y, direction = interface_y_mm - PLATE_THICKNESS_REFERENCE_MM, (0.0, 1.0, 0.0)
    distance = ray_distance_mm(tree, (x_mm, start_y, z_mm), direction, FAR_SIDE_RAY_LIMIT_MM)
    return None if distance is None else max(0.0, PLATE_THICKNESS_REFERENCE_MM - distance)


def boolean_contact_template(mono, plate, key, interface_y_mm):
    def duplicate_world(obj, suffix):
        duplicate = obj.copy()
        duplicate.data = obj.data.copy()
        bpy.context.scene.collection.objects.link(duplicate)
        duplicate.parent = None
        duplicate.matrix_world = obj.matrix_world.copy()
        duplicate.name = obj.name + suffix
        return duplicate

    mono_copy = duplicate_world(mono, "_TEMP_PAIR_INTERSECTION")
    plate_copy = duplicate_world(plate, "_TEMP_PAIR_OPERAND")
    modifier = mono_copy.modifiers.new("TEMP_EXACT_PAIR_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = plate_copy
    bpy.ops.object.select_all(action="DESELECT")
    mono_copy.select_set(True)
    bpy.context.view_layer.objects.active = mono_copy
    bpy.ops.object.modifier_apply(modifier=modifier.name)

    bm = bmesh.new()
    bm.from_mesh(mono_copy.data)
    coordinates = [mono_copy.matrix_world @ vert.co for vert in bm.verts]
    if coordinates:
        y_values = [coord.y * 1000.0 for coord in coordinates]
        y_extent = max(y_values) - min(y_values)
        world_plane = (mono.matrix_world @ Vector((0.0, interface_y_mm / 1000.0, 0.0))).y * 1000.0
        max_plane_deviation = max(abs(value - world_plane) for value in y_values)
        x_extent = (max(coord.x for coord in coordinates) - min(coord.x for coord in coordinates)) * 1000.0
        z_extent = (max(coord.z for coord in coordinates) - min(coord.z for coord in coordinates)) * 1000.0
    else:
        y_extent = max_plane_deviation = x_extent = z_extent = 0.0
        world_plane = (mono.matrix_world @ Vector((0.0, interface_y_mm / 1000.0, 0.0))).y * 1000.0
    boundary_edges = sum(edge.is_boundary for edge in bm.edges)
    nonmanifold_edges = sum(not edge.is_manifold for edge in bm.edges)
    if not bm.verts:
        classification = "EMPTY_NO_INTERSECTION"
    elif y_extent <= 1e-4 and max_plane_deviation <= 1e-4:
        classification = "COPLANAR_INTERFACE_CONTACT_ONLY"
    else:
        classification = "VOLUMETRIC_INTERSECTION_OR_BOOLEAN_ARTIFACT"
    result = {
        "interface": list(key),
        "monoblock_mesh_sha256_prefix": mesh_hash(mono)[:16],
        "side_plate_mesh_sha256_prefix": mesh_hash(plate)[:16],
        "intersection_vertices": len(bm.verts),
        "intersection_faces": len(bm.faces),
        "intersection_y_extent_mm": y_extent,
        "interface_world_y_mm": world_plane,
        "max_intersection_plane_deviation_mm": max_plane_deviation,
        "intersection_x_extent_mm": x_extent,
        "intersection_z_extent_mm": z_extent,
        "intersection_boundary_edges": boundary_edges,
        "intersection_nonmanifold_edges": nonmanifold_edges,
        "classification": classification,
        "interpretation": "The exact Boolean output is either empty or confined to the mating plane; its open coplanar sheet is contact topology, not a volumetric overlap. Signed volume is intentionally not used for this non-manifold sheet.",
    }
    bm.free()
    bpy.data.objects.remove(mono_copy, do_unlink=True)
    bpy.data.objects.remove(plate_copy, do_unlink=True)
    return result


def main():
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_validation = json.loads(SOURCE_VALIDATION.read_text(encoding="utf-8"))
    wall_sweep = json.loads(WALL_SWEEP.read_text(encoding="utf-8"))
    if build.get("status") != "MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("V3 build report is not in the expected geometry-only state")
    if source_validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY":
        raise RuntimeError("V1 source independent validation has not passed")
    sweep_row = next(row for row in wall_sweep["radii"] if abs(row["root_fillet_radius_mm"] - ROOT_FILLET_RADIUS_MM) < 1e-9)
    if not sweep_row["local_wall_thickness_pass"] or not sweep_row["all_face_support_samples_pass"]:
        raise RuntimeError("R0.175 source-side wall-thickness sweep did not pass its exploratory screen")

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
        raise RuntimeError("Reopened candidate must contain 16 monoblocks and 16 side plates")
    if sum(map(len, fasteners.values())) != 144 or sum(map(len, nuts.values())) != 144:
        raise RuntimeError("Reopened candidate did not preserve 144 fastener and captive-nut envelopes")

    interface_results = []
    failures = []
    total_wall_samples = 0
    all_residual_minima = []
    total_wall_breakthrough_samples = 0
    total_wall_below_floor_samples = 0
    pair_hash_groups = {}

    for build_row in build["interfaces"]:
        key = (build_row["robot_end"], build_row["wheel_position"], build_row["face_side"])
        mono, plate = monoblocks[key], plates[key]
        side = key[2]
        mono_topology, plate_topology = topology(mono), topology(plate)
        mono_tree, plate_tree = BVHTree.FromObject(mono, depsgraph), BVHTree.FromObject(plate, depsgraph)
        interface_y = float(build_row["interface_plane_local_y_mm"])
        sign = 1.0 if side == "LEFT" else -1.0
        source_row = next(row for row in source["interfaces"] if (row["robot_end"], row["wheel_position"], row["face_side"]) == key)
        site_results = []
        for site in source_row["sites"]:
            site_index = int(site["site_index"])
            cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
            angle = math.radians(float(site["key_angle_deg"]))
            ux, uz = math.cos(angle), math.sin(angle)
            tx, tz = -uz, ux

            root_origin = (
                cx + ROOT_FILLET_PROBE_START_RADIAL_MM * ux,
                interface_y + sign * ROOT_FILLET_PROBE_Y_MM,
                cz + ROOT_FILLET_PROBE_START_RADIAL_MM * uz,
            )
            root_distance = ray_distance_mm(mono_tree, root_origin, (-ux, 0.0, -uz), 0.65)
            root_ok = root_distance is not None and abs(root_distance - ROOT_FILLET_EXPECTED_RAY_MM) <= ROOT_FILLET_RAY_TOLERANCE_MM
            if not root_ok:
                failures.append(f"{key} site {site_index}: root-fillet radial probe distance {root_distance}")

            if side == "LEFT":
                tip_origin, tip_direction = (cx, interface_y + 1.10, cz), (0.0, -1.0, 0.0)
                main_origin, main_direction = (cx, interface_y - 0.05, cz), (0.0, 1.0, 0.0)
                mouth_y, mouth_direction = interface_y - 0.05, (0.0, 1.0, 0.0)
                far_y, far_direction = interface_y + MORTISE_MOUTH_RELIEF_DEPTH_MM + WALL_FLOOR_PROBE_OFFSET_MM, (0.0, 1.0, 0.0)
            else:
                tip_origin, tip_direction = (cx, interface_y - 1.10, cz), (0.0, 1.0, 0.0)
                main_origin, main_direction = (cx, interface_y + 0.05, cz), (0.0, -1.0, 0.0)
                mouth_y, mouth_direction = interface_y + 0.05, (0.0, -1.0, 0.0)
                far_y, far_direction = interface_y - MORTISE_MOUTH_RELIEF_DEPTH_MM - WALL_FLOOR_PROBE_OFFSET_MM, (0.0, -1.0, 0.0)

            tip_distance = ray_distance_mm(mono_tree, tip_origin, tip_direction, 0.30)
            main_floor_distance = ray_distance_mm(plate_tree, main_origin, main_direction, 1.50)
            tip_ok = tip_distance is not None and abs(tip_distance - 0.10) <= DEPTH_RAY_TOLERANCE_MM
            main_ok = main_floor_distance is not None and abs(main_floor_distance - MORTISE_EXPECTED_FLOOR_RAY_MM) <= DEPTH_RAY_TOLERANCE_MM
            if not tip_ok:
                failures.append(f"{key} site {site_index}: tongue-tip ray distance {tip_distance}")
            if not main_ok:
                failures.append(f"{key} site {site_index}: main-mortise floor ray distance {main_floor_distance}")

            mouth_probe_radial = KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM / 2
            mouth_probe_tangential = KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM / 2
            radial_x = cx + mouth_probe_radial * ux
            radial_z = cz + mouth_probe_radial * uz
            tangential_x = cx + mouth_probe_tangential * tx
            tangential_z = cz + mouth_probe_tangential * tz
            mouth_radial_distance = ray_distance_mm(plate_tree, (radial_x, mouth_y, radial_z), mouth_direction, 0.40)
            mouth_tangential_distance = ray_distance_mm(plate_tree, (tangential_x, mouth_y, tangential_z), mouth_direction, 0.40)
            radial_mouth_ok = mouth_radial_distance is not None and abs(mouth_radial_distance - MORTISE_MOUTH_EXPECTED_RAY_MM) <= DEPTH_RAY_TOLERANCE_MM
            tangential_mouth_ok = mouth_tangential_distance is not None and abs(mouth_tangential_distance - MORTISE_MOUTH_EXPECTED_RAY_MM) <= DEPTH_RAY_TOLERANCE_MM
            if not radial_mouth_ok:
                failures.append(f"{key} site {site_index}: radial mouth-depth ray {mouth_radial_distance}")
            if not tangential_mouth_ok:
                failures.append(f"{key} site {site_index}: tangential mouth-depth ray {mouth_tangential_distance}")

            half_r = MORTISE_MOUTH_RADIAL_LENGTH_MM / 2
            half_t = MORTISE_MOUTH_TANGENTIAL_WIDTH_MM / 2
            main_half_r = KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM
            main_half_t = KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM
            n_r = max(1, math.ceil(2 * half_r / WALL_SAMPLE_PITCH_MM))
            n_t = max(1, math.ceil(2 * half_t / WALL_SAMPLE_PITCH_MM))
            samples = []
            # Cell-centre samples avoid ray casts exactly on the Boolean cutter edge,
            # where a coplanar edge hit can return the unrecessed mating-face surface.
            for ir in range(n_r):
                dr = -half_r + 2 * half_r * (ir + 0.5) / n_r
                for it in range(n_t):
                    dt = -half_t + 2 * half_t * (it + 0.5) / n_t
                    if not (abs(dr) <= main_half_r + 1e-9 and abs(dt) <= main_half_t + 1e-9):
                        samples.append((dr, dt))
            minimum_residual = float("inf")
            minimum_point = None
            missing_opposing_surface = 0
            local_breakthrough = 0
            local_below_floor = 0
            for dr, dt in samples:
                x = cx + dr * ux + dt * tx
                z = cz + dr * uz + dt * tz
                distance = ray_distance_mm(plate_tree, (x, far_y, z), far_direction, FAR_SIDE_RAY_LIMIT_MM)
                residual = None if distance is None else distance + WALL_FLOOR_PROBE_OFFSET_MM
                total_wall_samples += 1
                if residual is None:
                    missing_opposing_surface += 1
                    residual_value = 0.0
                else:
                    residual_value = residual
                if residual_value < minimum_residual:
                    minimum_residual = residual_value
                    minimum_point = {"radial_local_mm": dr, "tangential_local_mm": dt, "x_mm": x, "z_mm": z}
                if residual_value <= 1e-6:
                    local_breakthrough += 1
                    total_wall_breakthrough_samples += 1
                if residual_value < MIN_EXPLORATORY_RESIDUAL_FLOOR_MM - 1e-9:
                    local_below_floor += 1
                    total_wall_below_floor_samples += 1
            residual_ok = missing_opposing_surface == 0 and local_breakthrough == 0 and local_below_floor == 0
            if not residual_ok:
                failures.append(
                    f"{key} site {site_index}: residual floor minimum {minimum_residual:.4f} mm, "
                    f"missing={missing_opposing_surface}, below_floor={local_below_floor}"
                )
            all_residual_minima.append(minimum_residual)
            site_results.append({
                "site_index": site_index,
                "root_fillet_probe_distance_mm": root_distance,
                "root_fillet_probe_verified": root_ok,
                "tongue_tip_ray_distance_mm": tip_distance,
                "tongue_tip_verified": tip_ok,
                "main_mortise_floor_ray_distance_mm": main_floor_distance,
                "main_mortise_depth_verified": main_ok,
                "radial_entry_relief_floor_ray_mm": mouth_radial_distance,
                "tangential_entry_relief_floor_ray_mm": mouth_tangential_distance,
                "entry_relief_depth_verified": radial_mouth_ok and tangential_mouth_ok,
                "residual_wall_sample_count": len(samples),
                "minimum_residual_wall_mm_after_relief": minimum_residual,
                "minimum_residual_wall_sample_point": minimum_point,
                "residual_wall_screen_passed": residual_ok,
                "residual_wall_missing_opposing_surface_samples": missing_opposing_surface,
                "residual_wall_samples_at_or_below_zero": local_breakthrough,
                "residual_wall_samples_below_0_15mm": local_below_floor,
            })

        mono_metadata_ok = (
            abs(float(mono.get("positive_shear_key_root_fillet_radius_mm", -1)) - ROOT_FILLET_RADIUS_MM) < 1e-6
            and int(mono.get("positive_shear_key_root_fillet_segments", 0)) == ROOT_FILLET_SEGMENTS
            and int(mono.get("positive_shear_key_candidate_count", 0)) == KEY_COUNT
        )
        plate_metadata_ok = (
            abs(float(plate.get("positive_shear_key_mortise_entry_relief_depth_mm", -1)) - MORTISE_MOUTH_RELIEF_DEPTH_MM) < 1e-6
            and abs(float(plate.get("positive_shear_key_mortise_entry_relief_radial_length_mm", -1)) - MORTISE_MOUTH_RADIAL_LENGTH_MM) < 1e-6
            and abs(float(plate.get("positive_shear_key_mortise_entry_relief_tangential_width_mm", -1)) - MORTISE_MOUTH_TANGENTIAL_WIDTH_MM) < 1e-6
            and int(plate.get("positive_shear_key_mortise_count", 0)) == KEY_COUNT
        )
        if not mono_metadata_ok:
            failures.append(f"{key}: monoblock R0.175 root-fillet metadata mismatch")
        if not plate_metadata_ok:
            failures.append(f"{key}: side-plate R0.175 mouth-relief metadata mismatch")
        mono_hash, plate_hash = mesh_hash(mono), mesh_hash(plate)
        pair_hash_groups.setdefault((mono_hash, plate_hash), []).append(key)

        topology_ok = (
            mono_topology["connected_components"] == 1 and plate_topology["connected_components"] == 1
            and mono_topology["nonmanifold_edges"] == 0 and plate_topology["nonmanifold_edges"] == 0
            and mono_topology["boundary_edges"] == 0 and plate_topology["boundary_edges"] == 0
            and mono_topology["signed_volume_mm3"] > 0 and plate_topology["signed_volume_mm3"] > 0
        )
        if not topology_ok:
            failures.append(f"{key}: closed single-component mesh topology check failed")

        interface_results.append({
            "robot_end": key[0], "wheel_position": key[1], "face_side": side,
            "monoblock_topology": mono_topology, "side_plate_topology": plate_topology,
            "closed_single_component_meshes": topology_ok,
            "root_fillet_rays_verified": sum(item["root_fillet_probe_verified"] for item in site_results),
            "tongue_tip_rays_verified": sum(item["tongue_tip_verified"] for item in site_results),
            "main_mortise_floor_rays_verified": sum(item["main_mortise_depth_verified"] for item in site_results),
            "entry_relief_floor_rays_verified": sum(item["entry_relief_depth_verified"] for item in site_results),
            "residual_wall_sites_verified": sum(item["residual_wall_screen_passed"] for item in site_results),
            "minimum_residual_wall_mm": min(item["minimum_residual_wall_mm_after_relief"] for item in site_results),
            "metadata_verified": mono_metadata_ok and plate_metadata_ok,
            "sites": site_results,
        })

    # Prove the 16 interfaces reduce to four repeated local mesh-pair templates.
    template_groups = []
    for (mono_hash, plate_hash), keys in sorted(pair_hash_groups.items(), key=lambda item: item[1][0]):
        if len(keys) != 4:
            failures.append(f"mesh-pair template {mono_hash[:12]}/{plate_hash[:12]} repeats {len(keys)} times, expected 4")
        template_groups.append({
            "monoblock_mesh_sha256": mono_hash,
            "side_plate_mesh_sha256": plate_hash,
            "interfaces": [list(key) for key in keys],
            "repeat_count": len(keys),
        })

    # Relative transforms are identity for all pairs; one exact Boolean per unique mesh pair covers all 16 instances.
    boolean_results = []
    boolean_pairs_checked = set()
    for build_row in build["interfaces"]:
        key = (build_row["robot_end"], build_row["wheel_position"], build_row["face_side"])
        mono, plate = monoblocks[key], plates[key]
        pair = (mesh_hash(mono), mesh_hash(plate))
        if pair in boolean_pairs_checked:
            continue
        boolean_pairs_checked.add(pair)
        relative = mono.matrix_world.inverted() @ plate.matrix_world
        identity_error = max(abs(relative[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
        if identity_error > 1e-7:
            failures.append(f"{key}: relative monoblock/plate transform is not identity ({identity_error})")
        result = boolean_contact_template(mono, plate, key, float(build_row["interface_plane_local_y_mm"]))
        result["relative_transform_max_identity_error"] = identity_error
        boolean_results.append(result)
        print(f"Boolean template {len(boolean_results)}/4 {key}: {result['classification']} y_extent={result['intersection_y_extent_mm']:.8f} mm", flush=True)
        if result["classification"] == "VOLUMETRIC_INTERSECTION_OR_BOOLEAN_ARTIFACT":
            failures.append(f"{key}: exact pair Boolean has non-planar intersection thickness {result['intersection_y_extent_mm']:.6f} mm")
    if len(boolean_results) != 4:
        failures.append(f"Expected four exact Boolean mesh-pair templates; got {len(boolean_results)}")

    expected = len(interface_results) == 16 and all(
        row["root_fillet_rays_verified"] == KEY_COUNT
        and row["tongue_tip_rays_verified"] == KEY_COUNT
        and row["main_mortise_floor_rays_verified"] == KEY_COUNT
        and row["entry_relief_floor_rays_verified"] == KEY_COUNT
        and row["residual_wall_sites_verified"] == KEY_COUNT
        and row["closed_single_component_meshes"] and row["metadata_verified"]
        for row in interface_results
    ) and all(result["classification"] in ("EMPTY_NO_INTERSECTION", "COPLANAR_INTERFACE_CONTACT_ONLY") for result in boolean_results)
    passed = not failures and expected
    source_scene = ROOT / build["source_scene"]
    source_hash_matches = build.get("source_scene_sha256") == sha256(source_scene)
    if not source_hash_matches:
        failures.append("The source scene SHA-256 does not match the build report")
        passed = False
    result = {
        "audit": "compact_v2_mecanum_shear_key_root_fillet_candidate_v3_independent_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY" if passed else "INDEPENDENT_REOPEN_VALIDATION_FAILED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3",
        "reopened_scene": str(SCENE.relative_to(ROOT)),
        "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "source_scene_sha256": sha256(source_scene),
        "source_scene_unchanged_from_build_input": source_hash_matches,
        "counts": {
            "interfaces": len(interface_results), "monoblocks": len(monoblocks), "side_plates": len(plates),
            "fastener_envelopes_preserved": sum(map(len, fasteners.values())),
            "captive_nut_envelopes_preserved": sum(map(len, nuts.values())),
            "root_fillet_rays_checked": sum(row["root_fillet_rays_verified"] for row in interface_results),
            "tongue_tip_rays_checked": sum(row["tongue_tip_rays_verified"] for row in interface_results),
            "main_mortise_floor_rays_checked": sum(row["main_mortise_floor_rays_verified"] for row in interface_results),
            "entry_relief_floor_rays_checked": sum(row["entry_relief_floor_rays_verified"] for row in interface_results),
            "residual_wall_sites_checked": sum(row["residual_wall_sites_verified"] for row in interface_results),
            "residual_wall_samples_checked": total_wall_samples,
            "residual_wall_samples_at_or_below_zero": total_wall_breakthrough_samples,
            "residual_wall_samples_below_0_15mm": total_wall_below_floor_samples,
            "unique_local_mesh_pair_templates": len(template_groups),
            "exact_boolean_templates_checked": len(boolean_results),
        },
        "geometry": {
            "root_fillet_radius_mm": ROOT_FILLET_RADIUS_MM,
            "root_fillet_segments": ROOT_FILLET_SEGMENTS,
            "mortise_entry_relief_radial_length_mm": MORTISE_MOUTH_RADIAL_LENGTH_MM,
            "mortise_entry_relief_tangential_width_mm": MORTISE_MOUTH_TANGENTIAL_WIDTH_MM,
            "mortise_entry_relief_depth_mm": MORTISE_MOUTH_RELIEF_DEPTH_MM,
            "wall_sample_pitch_mm": WALL_SAMPLE_PITCH_MM,
            "minimum_exploratory_residual_floor_mm": MIN_EXPLORATORY_RESIDUAL_FLOOR_MM,
            "minimum_observed_residual_wall_mm": min(all_residual_minima),
        },
        "ray_checks": {
            "root_fillet_expected_radial_ray_mm": ROOT_FILLET_EXPECTED_RAY_MM,
            "root_fillet_ray_tolerance_mm": ROOT_FILLET_RAY_TOLERANCE_MM,
            "root_probe_y_offset_mm": ROOT_FILLET_PROBE_Y_MM,
            "tongue_tip_expected_ray_mm": 0.10,
            "main_mortise_expected_floor_ray_mm": MORTISE_EXPECTED_FLOOR_RAY_MM,
            "entry_relief_expected_floor_ray_mm": MORTISE_MOUTH_EXPECTED_RAY_MM,
            "depth_ray_tolerance_mm": DEPTH_RAY_TOLERANCE_MM,
        },
        "mesh_pair_templates": template_groups,
        "exact_boolean_contact_checks": boolean_results,
        "interfaces": interface_results,
        "failures": failures,
        "authorizations": {
            "independent_reopen_validation_passed": passed,
            "all_modified_meshes_closed_single_component": all(row["closed_single_component_meshes"] for row in interface_results),
            "root_fillet_geometry_independently_ray_verified": sum(row["root_fillet_rays_verified"] for row in interface_results) == 144,
            "tongue_projection_preserved": sum(row["tongue_tip_rays_verified"] for row in interface_results) == 144,
            "main_mortise_depth_preserved": sum(row["main_mortise_floor_rays_verified"] for row in interface_results) == 144,
            "entry_relief_depth_independently_ray_verified": sum(row["entry_relief_floor_rays_verified"] for row in interface_results) == 144,
            "residual_wall_screen_passed": sum(row["residual_wall_sites_verified"] for row in interface_results) == 144,
            "no_volumetric_male_female_interference_in_four_repeated_templates": len(boolean_results) == 4 and all(row["classification"] in ("EMPTY_NO_INTERSECTION", "COPLANAR_INTERFACE_CONTACT_ONLY") for row in boolean_results),
            "key_bearing_capacity_validated": False,
            "joint_strength_validated": False,
            "fatigue_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "This is independent geometry validation on the nominal CAD meshes, not physical metrology.",
            "The 0.15 mm residual floor is an analyst-selected exploratory screen and not a validated strength or manufacturing requirement.",
            "Exact Boolean intersections were checked on four unique local mesh-pair templates; the 16 interfaces reduce to four repeated templates with identity relative transforms.",
            "Residual wall thickness is measured from just inside the reopened relief floor toward the opposing plate surface; a 0.01 mm inward probe offset is added back to the ray distance.",
            "The Boolean result may contain an open coplanar contact sheet; only its zero thickness along the interface normal is interpreted. Its signed volume is not a valid overlap measure.",
            "No stress, contact pressure, tolerance stack, load sharing, fatigue, material allowable, or loaded mechanism test has been performed.",
            "No structural, manufacturing, or loaded-operation release is authorized.",
        ],
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "counts": result["counts"],
                      "minimum_observed_residual_wall_mm": result["geometry"]["minimum_observed_residual_wall_mm"],
                      "boolean_classifications": [r["classification"] for r in boolean_results],
                      "failures": failures[:20]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
