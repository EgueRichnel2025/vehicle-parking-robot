#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and independently screen the positive yaw-stop geometry study."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json"
SOURCE_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
UNDERBODY = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json"
DRIVE_ROLES = {
    "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY",
    "HOLLOW_BARREL_MECANUM_ROLLER_PROXY",
    "MECANUM_SIDE_PLATE_PROXY",
    "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
    "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
}
EXPECTED_FRAMES = 181
EXPECTED_MODULES = 8
STOP_RANGE_DEG = 90.0
STOP_RADIUS_MM = 13.0
FLAG_INNER_RADIUS_MM = 4.8
FLAG_OUTER_RADIUS_MM = 16.2
FLAG_WIDTH_MM = 4.0
FLAG_THICKNESS_MM = 2.0
FLAG_COLLAR_OD_MM = 13.0
FLAG_COLLAR_BORE_MM = 9.8
FLAG_COLLAR_HEIGHT_MM = 2.0
STOP_BLOCK_RADIAL_MM = 6.0
STOP_BLOCK_TANGENTIAL_MM = 8.0
STOP_BLOCK_HEIGHT_MM = 4.1
STOP_BLOCK_CENTRE_Z_MM = 1.05
END_CLEARANCE_MM = 0.25
STOP_TANGENTIAL_OFFSET_MM = FLAG_WIDTH_MM / 2.0 + STOP_BLOCK_TANGENTIAL_MM / 2.0 + END_CLEARANCE_MM
AABB_EPS_MM = 1e-7
BOOLEAN_THRESHOLD_MM3 = 0.001


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def box_mesh(name: str, center_mm: tuple[float, float, float], dims_mm: tuple[float, float, float]) -> bpy.types.Mesh:
    cx, cy, cz = (v * 0.001 for v in center_mm)
    hx, hy, hz = (v * 0.0005 for v in dims_mm)
    vertices = [
        (cx + sx * hx, cy + sy * hy, cz + sz * hz)
        for sx, sy, sz in (
            (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
            (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1),
        )
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def bounds_mm(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        [min(float(point[i]) for point in points) * 1000.0 for i in range(3)],
        [max(float(point[i]) for point in points) * 1000.0 for i in range(3)],
    )


def gap_mm(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> tuple[float, list[float]]:
    delta = []
    for axis in range(3):
        if a[1][axis] < b[0][axis]:
            delta.append(b[0][axis] - a[1][axis])
        elif b[1][axis] < a[0][axis]:
            delta.append(a[0][axis] - b[1][axis])
        else:
            delta.append(0.0)
    return math.sqrt(sum(value * value for value in delta)), delta


def aabb_overlap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> bool:
    return all(a[0][i] < b[1][i] - AABB_EPS_MM and b[0][i] < a[1][i] - AABB_EPS_MM for i in range(3))


def exact_intersection_mm3(a: bpy.types.Object, b: bpy.types.Object) -> float:
    temp = bpy.data.objects.new("_TEMP_POSITIVE_YAW_STOP_INTERSECTION", a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    modifier = temp.modifiers.new("_TEMP_EXACT_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.context.view_layer.objects.active = temp
    temp.select_set(True)
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    temp.select_set(False)
    if "FINISHED" not in result:
        mesh = temp.data
        bpy.data.objects.remove(temp, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        raise RuntimeError(f"Exact intersection failed: {a.name} / {b.name}")
    bm = bmesh.new()
    bm.from_mesh(temp.data)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(temp.matrix_world.to_3x3().determinant())) * 1e9
    bm.free()
    mesh = temp.data
    bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def mesh_quality(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    boundary = sum(len(edge.link_faces) == 1 for edge in bm.edges)
    loose = sum(len(edge.link_faces) == 0 for edge in bm.edges)
    non_manifold = sum(not edge.is_manifold for edge in bm.edges)
    seen: set[int] = set()
    components = 0
    for vertex in bm.verts:
        if vertex.index in seen:
            continue
        components += 1
        seen.add(vertex.index)
        stack = [vertex]
        while stack:
            current = stack.pop()
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if other.index not in seen:
                    seen.add(other.index)
                    stack.append(other)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(obj.matrix_world.to_3x3().determinant())) * 1e9
    result = {
        "vertices": len(bm.verts),
        "faces": len(bm.faces),
        "boundary_edges": boundary,
        "loose_edges": loose,
        "non_manifold_edges": non_manifold,
        "connected_components": components,
        "volume_mm3": round(volume, 6),
        "closed_manifold": boundary == 0 and loose == 0 and non_manifold == 0,
        "single_component": components == 1,
        "positive_volume": volume > 0.0,
    }
    bm.free()
    return result


def stop_centres_yoke_local(sx: int, sy: int) -> dict[str, tuple[float, float, float]]:
    start = (sx * STOP_RADIUS_MM, -sy * (4.0 + STOP_TANGENTIAL_OFFSET_MM), STOP_BLOCK_CENTRE_Z_MM)
    end = (-sx * STOP_TANGENTIAL_OFFSET_MM, sy * (STOP_RADIUS_MM - 4.0), STOP_BLOCK_CENTRE_Z_MM)
    return {"start": start, "end": end}


def underbody_bounds(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    output = []
    for component in data["component_models"]:
        shape = component.get("shape")
        if shape == "tube":
            points, radius = component["centerline"], float(component["radius_mm"])
            low = [min(point[i] for point in points) - radius for i in range(3)]
            high = [max(point[i] for point in points) + radius for i in range(3)]
        elif shape == "ellipsoid":
            low = [component["center"][i] - component["radii"][i] for i in range(3)]
            high = [component["center"][i] + component["radii"][i] for i in range(3)]
        elif shape == "box":
            bounds = component["bounds"]
            low, high = [bounds[0], bounds[2], bounds[4]], [bounds[1], bounds[3], bounds[5]]
        else:
            continue
        output.append({"id": component["id"], "bounds": ([-high[0], -high[1], low[2]], [-low[0], -low[1], high[2]])})
    return output


def main() -> None:
    for path in (SCENE, BUILD, SOURCE_REPORT, UNDERBODY):
        if not path.is_file():
            raise FileNotFoundError(path)
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    scene_hash = sha256(SCENE)
    source_scene = ROOT / build["source_scene"]
    if scene_hash != build.get("output_scene_sha256"):
        raise RuntimeError("Positive yaw-stop scene SHA-256 does not match its build report.")
    if sha256(source_scene) != build.get("source_scene_sha256"):
        raise RuntimeError("Positive yaw-stop source scene SHA-256 is stale.")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    modules = source["system"]["modules"]
    if len(modules) != EXPECTED_MODULES:
        raise RuntimeError(f"Expected {EXPECTED_MODULES} source yaw modules.")

    bridges: dict[str, bpy.types.Object] = {}
    spindles: dict[str, bpy.types.Object] = {}
    rotors: dict[str, bpy.types.Object] = {}
    yokes: dict[str, bpy.types.Object] = {}
    stop_pads: dict[str, dict[str, bpy.types.Object]] = {}
    flag_envelopes: dict[str, bpy.types.Object] = {}
    topology: dict[str, Any] = {}

    for module in modules:
        sx, sy = int(module["sx"]), int(module["sy"])
        key = module["rotor"]
        rotor = bpy.data.objects[module["rotor"]]
        yoke = bpy.data.objects[module["yoke"]]
        bridge = bpy.data.objects[module["bridge"]]
        spindle_name = f"YAW_ROTATING_SPINDLE_D10 | {module['robot']} | sx{sx:+d} sy{sy:+d}"
        spindle = bpy.data.objects[spindle_name]
        if bridge.get("positive_yaw_stops_integrated") is not True or bridge.get("fixed_stop_boss_count") != 2:
            raise RuntimeError(f"Bridge stop metadata missing: {bridge.name}")
        if spindle.get("integral_yaw_stop_flag") is not True:
            raise RuntimeError(f"Spindle stop-flag metadata missing: {spindle.name}")
        bridges[key], spindles[key], rotors[key], yokes[key] = bridge, spindle, rotor, yoke
        topology[bridge.name] = mesh_quality(bridge)
        topology[spindle.name] = mesh_quality(spindle)
        centres = stop_centres_yoke_local(sx, sy)
        pads = {}
        for label, dims in (("start", (STOP_BLOCK_RADIAL_MM, STOP_BLOCK_TANGENTIAL_MM, STOP_BLOCK_HEIGHT_MM)),
                            ("end", (STOP_BLOCK_TANGENTIAL_MM, STOP_BLOCK_RADIAL_MM, STOP_BLOCK_HEIGHT_MM))):
            pad = bpy.data.objects.new(f"_AUDIT_STOP_PAD_{label}_{module['robot']}_{sx}_{sy}", box_mesh("_AUDIT_STOP_PAD_MESH", centres[label], dims))
            scene.collection.objects.link(pad)
            pad.matrix_world = yoke.matrix_world.copy()
            pads[label] = pad
        stop_pads[key] = pads
        # Use only the radial dog for the stop-contact broad/narrow phases.
        # The full spindle's long vertical shaft would inflate its AABB and
        # trigger thousands of irrelevant exact Boolean tests.
        flag = bpy.data.objects.new(
            f"_AUDIT_ONLY_STOP_FLAG_ENVELOPE_{module['robot']}_{sx}_{sy}",
            box_mesh("_AUDIT_STOP_FLAG_ENVELOPE_MESH", ((FLAG_INNER_RADIUS_MM + FLAG_OUTER_RADIUS_MM) / 2.0, 0.0, 0.0),
                     (FLAG_OUTER_RADIUS_MM - FLAG_INNER_RADIUS_MM, FLAG_WIDTH_MM, FLAG_THICKNESS_MM)),
        )
        scene.collection.objects.link(flag)
        flag.matrix_world = rotor.matrix_world.copy()
        flag.hide_render = True
        flag.hide_set(True)
        flag_envelopes[key] = flag

    topology_ok = len(topology) == 16 and all(
        item["closed_manifold"] and item["single_component"] and item["positive_volume"] for item in topology.values()
    )

    # Every integer frame is checked against both fixed stop pads. AABB-disjoint
    # pairs cannot intersect; every candidate receives exact Boolean INTERSECT.
    stop_frame_rows = []
    stop_collisions = []
    exact_stop_tests = 0
    aabb_stop_candidates = 0
    minimum_stop_gap = float("inf")
    minimum_stop_gap_case = None
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        frame_candidates = frame_exact = frame_collisions = 0
        frame_minimum = float("inf")
        for module in modules:
            key = module["rotor"]
            flag = flag_envelopes[key]
            flag.matrix_world = rotors[key].matrix_world.copy()
            flag_bounds = bounds_mm(flag)
            for label, pad in stop_pads[key].items():
                pad.matrix_world = yokes[key].matrix_world.copy()
                pad_bounds = bounds_mm(pad)
                distance, delta = gap_mm(flag_bounds, pad_bounds)
                frame_minimum = min(frame_minimum, distance)
                if distance < minimum_stop_gap:
                    minimum_stop_gap = distance
                    minimum_stop_gap_case = {
                        "frame": frame,
                        "rotor": key,
                        "stop_end": label,
                        "component": spindle.name,
                        "aabb_separation_mm": [round(value, 6) for value in delta],
                    }
                if aabb_overlap(spindle_bounds, pad_bounds):
                    frame_candidates += 1
                    aabb_stop_candidates += 1
                    frame_exact += 1
                    exact_stop_tests += 1
                    volume = exact_intersection_mm3(flag, pad)
                    if volume > BOOLEAN_THRESHOLD_MM3:
                        frame_collisions += 1
                        stop_collisions.append({
                            "frame": frame,
                            "rotor": key,
                            "stop_end": label,
                            "intersection_mm3": round(volume, 6),
                        })
        stop_frame_rows.append({
            "frame": frame,
            "module_pad_pairs": EXPECTED_MODULES * 2,
            "aabb_candidates": frame_candidates,
            "exact_tests": frame_exact,
            "collisions": frame_collisions,
            "minimum_positive_aabb_gap_mm": (round(frame_minimum, 6) if frame_minimum != float("inf") else None),
        })

    # Prove directional action: each endpoint is clear inboard and the matching
    # hard stop blocks 1 degree of prohibited overtravel, for all eight modules.
    overtravel_rows = []
    for module in modules:
        sx, sy = int(module["sx"]), int(module["sy"])
        key = module["rotor"]
        rotor, spindle = rotors[key], spindles[key]
        direction = sx * sy
        initial = 0.0 if sx > 0 else math.pi
        start_pad, end_pad = stop_pads[key]["start"], stop_pads[key]["end"]

        flag = flag_envelopes[key]
        scene.frame_set(1)
        bpy.context.view_layer.update()
        rotor.rotation_euler.z = initial + direction * math.radians(1.0)
        bpy.context.view_layer.update()
        flag.matrix_world = rotor.matrix_world.copy()
        start_pad.matrix_world = yokes[key].matrix_world.copy()
        end_pad.matrix_world = yokes[key].matrix_world.copy()
        legal_start = exact_intersection_mm3(flag, start_pad) + exact_intersection_mm3(flag, end_pad)
        rotor.rotation_euler.z = initial - direction * math.radians(1.0)
        bpy.context.view_layer.update()
        flag.matrix_world = rotor.matrix_world.copy()
        start_blocked = exact_intersection_mm3(flag, start_pad)
        start_other = exact_intersection_mm3(flag, end_pad)

        scene.frame_set(51)
        bpy.context.view_layer.update()
        end_base = initial + direction * math.radians(STOP_RANGE_DEG)
        rotor.rotation_euler.z = end_base - direction * math.radians(1.0)
        bpy.context.view_layer.update()
        flag.matrix_world = rotor.matrix_world.copy()
        start_pad.matrix_world = yokes[key].matrix_world.copy()
        end_pad.matrix_world = yokes[key].matrix_world.copy()
        legal_end = exact_intersection_mm3(flag, start_pad) + exact_intersection_mm3(flag, end_pad)
        rotor.rotation_euler.z = end_base + direction * math.radians(1.0)
        bpy.context.view_layer.update()
        flag.matrix_world = rotor.matrix_world.copy()
        end_blocked = exact_intersection_mm3(flag, end_pad)
        end_other = exact_intersection_mm3(flag, start_pad)
        overtravel_rows.append({
            "rotor": key,
            "start_inboard_intersection_mm3": round(legal_start, 6),
            "start_overtravel_matching_stop_intersection_mm3": round(start_blocked, 6),
            "start_overtravel_opposite_stop_intersection_mm3": round(start_other, 6),
            "end_inboard_intersection_mm3": round(legal_end, 6),
            "end_overtravel_matching_stop_intersection_mm3": round(end_blocked, 6),
            "end_overtravel_opposite_stop_intersection_mm3": round(end_other, 6),
            "matching_start_stop_blocks": start_blocked > BOOLEAN_THRESHOLD_MM3,
            "matching_end_stop_blocks": end_blocked > BOOLEAN_THRESHOLD_MM3,
        })

    # Determine the nominal CAD lost-motion angle to first positive contact on
    # a representative symmetric module; binary search is a geometry metric only.
    representative = next(m for m in modules if m["robot"] == "Front" and int(m["sx"]) == -1 and int(m["sy"]) == 1)
    rep_key = representative["rotor"]
    rep_rotor = rotors[rep_key]
    rep_flag = flag_envelopes[rep_key]
    rep_yoke = yokes[rep_key]
    rep_start, rep_end = stop_pads[rep_key]["start"], stop_pads[rep_key]["end"]
    rep_direction = int(representative["sx"]) * int(representative["sy"])
    rep_initial = math.pi

    def first_contact_angle(frame: int, base_angle: float, direction: int, pad: bpy.types.Object, at_start: bool) -> float:
        low, high = 0.0, 1.5
        for _ in range(9):
            mid = (low + high) / 2.0
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            rep_rotor.rotation_euler.z = base_angle + (-direction if at_start else direction) * math.radians(mid)
            bpy.context.view_layer.update()
            rep_flag.matrix_world = rep_rotor.matrix_world.copy()
            pad.matrix_world = rep_yoke.matrix_world.copy()
            volume = exact_intersection_mm3(rep_flag, pad)
            if volume > BOOLEAN_THRESHOLD_MM3:
                high = mid
            else:
                low = mid
        return round(high, 6)

    start_contact_deg = first_contact_angle(1, rep_initial, rep_direction, rep_start, True)
    end_contact_deg = first_contact_angle(51, rep_initial + rep_direction * math.radians(STOP_RANGE_DEG), rep_direction, rep_end, False)

    # Check the modified bridge/spindle envelopes against the local drive and
    # underbody proxy sets throughout the full 181-frame source animation.
    drive = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.get("topology_role") in DRIVE_ROLES]
    if len(drive) != 176:
        raise RuntimeError(f"Expected 176 drive meshes, found {len(drive)}")
    drive_bounds = [(obj, bounds_mm(obj)) for obj in drive]
    underbody = underbody_bounds(UNDERBODY)
    drive_by_module = {}
    underbody_by_module = {}
    for module in modules:
        key = module["rotor"]
        px, py = float(module["pivot_x_mm"]), float(module["pivot_y_mm"])
        drive_by_module[key] = [
            (obj, bounds) for obj, bounds in drive_bounds
            if ((bounds[0][0] + bounds[1][0]) * 0.5 - px) ** 2 + ((bounds[0][1] + bounds[1][1]) * 0.5 - py) ** 2 <= 350.0 ** 2
        ]
        underbody_by_module[key] = [
            item for item in underbody
            if ((item["bounds"][0][0] + item["bounds"][1][0]) * 0.5 - px) ** 2
            + ((item["bounds"][0][1] + item["bounds"][1][1]) * 0.5 - py) ** 2 <= 450.0 ** 2
        ]

    drive_overlaps = []
    underbody_overlaps = []
    minimum_drive_gap = float("inf")
    minimum_underbody_gap = float("inf")
    worst_drive = None
    worst_underbody = None
    dynamic_frame_count = 0
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        dynamic_frame_count += 1
        for module in modules:
            key = module["rotor"]
            for obj in (bridges[key], spindles[key]):
                obj_bounds = bounds_mm(obj)
                for drive_obj, drive_box in drive_by_module[key]:
                    distance, _ = gap_mm(obj_bounds, drive_box)
                    if distance < minimum_drive_gap:
                        minimum_drive_gap = distance
                        worst_drive = {"frame": frame, "part": obj.name, "obstacle": drive_obj.name, "gap_mm": round(distance, 6)}
                    if aabb_overlap(obj_bounds, drive_box):
                        drive_overlaps.append({"frame": frame, "part": obj.name, "obstacle": drive_obj.name})
                for obstacle in underbody_by_module[key]:
                    distance, _ = gap_mm(obj_bounds, obstacle["bounds"])
                    if distance < minimum_underbody_gap:
                        minimum_underbody_gap = distance
                        worst_underbody = {"frame": frame, "part": obj.name, "obstacle": obstacle["id"], "gap_mm": round(distance, 6)}
                    if aabb_overlap(obj_bounds, obstacle["bounds"]):
                        underbody_overlaps.append({"frame": frame, "part": obj.name, "obstacle": obstacle["id"]})

    checks = {
        "source_yaw_cartridge_scene_hash_matches_source_report": sha256(source_scene) == build["source_scene_sha256"],
        "positive_stop_scene_hash_matches_build_report": scene_hash == build["output_scene_sha256"],
        "all_eight_modules_have_two_fixed_stops_and_one_rotating_flag": len(modules) == 8
        and all(bridges[key].get("fixed_stop_boss_count") == 2 and spindles[key].get("integral_yaw_stop_flag") for key in bridges),
        "all_sixteen_modified_bridge_and_spindle_meshes_are_closed_single_component_solids": topology_ok,
        "all_181_animation_frames_screened_against_both_stop_pads": len(stop_frame_rows) == EXPECTED_FRAMES
        and [row["frame"] for row in stop_frame_rows] == list(range(1, EXPECTED_FRAMES + 1)),
        "no_stop_flag_intersection_over_the_allowed_0_to_90_degree_scenario": not stop_collisions,
        "every_overlapping_stop_aabb_received_exact_boolean_test": exact_stop_tests == aabb_stop_candidates,
        "all_eight_start_stops_block_prohibited_one_degree_overtravel": len(overtravel_rows) == 8
        and all(row["start_inboard_intersection_mm3"] <= BOOLEAN_THRESHOLD_MM3
                and row["start_overtravel_matching_stop_intersection_mm3"] > BOOLEAN_THRESHOLD_MM3
                and row["start_overtravel_opposite_stop_intersection_mm3"] <= BOOLEAN_THRESHOLD_MM3 for row in overtravel_rows),
        "all_eight_end_stops_block_prohibited_one_degree_overtravel": len(overtravel_rows) == 8
        and all(row["end_inboard_intersection_mm3"] <= BOOLEAN_THRESHOLD_MM3
                and row["end_overtravel_matching_stop_intersection_mm3"] > BOOLEAN_THRESHOLD_MM3
                and row["end_overtravel_opposite_stop_intersection_mm3"] <= BOOLEAN_THRESHOLD_MM3 for row in overtravel_rows),
        "representative_start_and_end_contact_angles_are_positive_and_below_one_degree": 0.0 < start_contact_deg < 1.0 and 0.0 < end_contact_deg < 1.0,
        "modified_bridges_and_spindles_are_clear_of_selected_mecanum_drive_proxies": not drive_overlaps,
        "modified_bridges_and_spindles_are_clear_of_selected_underbody_proxies": not underbody_overlaps,
    }
    result = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_positive_stops_study_v1_validation",
        "status": "POSITIVE_YAW_STOPS_PASS_SAVED_SCENE_GEOMETRY_SCREEN_STUDY_ONLY" if all(checks.values()) else "POSITIVE_YAW_STOP_GEOMETRY_REQUIRES_REVIEW",
        "scene": str(SCENE.relative_to(ROOT)),
        "scene_sha256": scene_hash,
        "build_report": str(BUILD.relative_to(ROOT)),
        "source_scene_sha256": build["source_scene_sha256"],
        "module_count": len(modules),
        "modified_bridge_count": len(bridges),
        "modified_spindle_count": len(spindles),
        "mesh_quality": topology,
        "stop_sweep": {
            "frame_count": len(stop_frame_rows),
            "stop_pad_pairs_screened": len(stop_frame_rows) * EXPECTED_MODULES * 2,
            "aabb_candidates": aabb_stop_candidates,
            "exact_boolean_tests": exact_stop_tests,
            "exact_collision_count": len(stop_collisions),
            "collisions": stop_collisions,
            "minimum_positive_aabb_gap_mm": round(minimum_stop_gap, 6),
            "minimum_positive_gap_case": minimum_stop_gap_case,
            "frame_summary": stop_frame_rows,
        },
        "overtravel_verification": {
            "prohibited_overtravel_test_deg": 1.0,
            "per_module": overtravel_rows,
            "representative_first_contact_start_overtravel_deg": start_contact_deg,
            "representative_first_contact_end_overtravel_deg": end_contact_deg,
            "binary_search_volume_threshold_mm3": BOOLEAN_THRESHOLD_MM3,
        },
        "dynamic_clearance": {
            "sampled_frames": dynamic_frame_count,
            "drive_meshes": len(drive),
            "underbody_proxy_count": len(underbody),
            "local_drive_candidates_per_module": {key: len(value) for key, value in drive_by_module.items()},
            "local_underbody_candidates_per_module": {key: len(value) for key, value in underbody_by_module.items()},
            "modified_part_drive_aabb_overlap_count": len(drive_overlaps),
            "modified_part_underbody_aabb_overlap_count": len(underbody_overlaps),
            "minimum_drive_aabb_gap_mm": round(minimum_drive_gap, 6),
            "minimum_underbody_aabb_gap_mm": round(minimum_underbody_gap, 6),
            "worst_drive_pair": worst_drive,
            "worst_underbody_pair": worst_underbody,
            "drive_overlaps": drive_overlaps,
            "underbody_overlaps": underbody_overlaps,
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "The 0..90 degree span is inherited from the saved kinematic animation and remains a packaging scenario, not an established operating range.",
            "The stop-pad sweep checks every integer frame of the saved animation; it does not prove sub-frame continuous collision freedom.",
            "The nominal 0.25 mm tangential end gap is a CAD assumption; the first-contact angle excludes tolerances, wear and elastic deflection.",
            "One-degree overtravel proves geometric engagement only; no stopping torque, impact energy, local contact stress, boss shear, spindle torsion or fatigue is evaluated.",
            "Drive and underbody clearance checks use AABB proxy envelopes, not complete OEM geometry or physical metrology.",
            "No yaw drive, brake, sensor, homing, cable-management or emergency-stop control is defined.",
            "No material, fastener, manufacturing process, structural release, loaded motion, vehicle lifting or manufacturing release is authorized.",
        ],
        "authorizations": {
            "all_integer_animation_frames_screened": dynamic_frame_count == EXPECTED_FRAMES,
            "sampled_stop_hard_contact_demonstrated": all(row["matching_start_stop_blocks"] and row["matching_end_stop_blocks"] for row in overtravel_rows),
            "operating_yaw_range_established": False,
            "subframe_continuous_clearance_verified": False,
            "impact_load_capacity_verified": False,
            "spindle_torsional_capacity_verified": False,
            "bearing_selected": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for pads in stop_pads.values():
        for pad in pads.values():
            mesh = pad.data
            bpy.data.objects.remove(pad, do_unlink=True)
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
    for flag in flag_envelopes.values():
        mesh = flag.data
        bpy.data.objects.remove(flag, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    print(json.dumps({
        "status": result["status"],
        "checks": checks,
        "stop_sweep": {k: result["stop_sweep"][k] for k in ("frame_count", "stop_pad_pairs_screened", "aabb_candidates", "exact_boolean_tests", "exact_collision_count", "minimum_positive_aabb_gap_mm")},
        "overtravel": result["overtravel_verification"],
        "dynamic_clearance": {k: result["dynamic_clearance"][k] for k in ("sampled_frames", "modified_part_drive_aabb_overlap_count", "modified_part_underbody_aabb_overlap_count", "minimum_drive_aabb_gap_mm", "minimum_underbody_aabb_gap_mm", "worst_drive_pair", "worst_underbody_pair")},
        "report": str(OUTPUT),
    }, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f"Positive yaw-stop independent validation failed: {checks}")


if __name__ == "__main__":
    main()
