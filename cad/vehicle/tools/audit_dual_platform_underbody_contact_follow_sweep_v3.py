#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Version 3 of the synchronized articulated underbody clearance screen.

This version uses the V2 contact-follow scene: all 32 V6 tyre-contact meshes
are direct children of their matching stage-2 telescope and move through the
286 mm retraction/extension sequence. It retains V2 near-zero BVH refinement.
The near-zero threshold only selects intervals for refinement; it is not a
design clearance requirement or an engineering-release criterion.

Run with Blender:
  blender -b --python <this-file> -- [--near-zero-refinement-threshold-mm 1.0] [--output PATH]

Phase A sweeps the two platforms through their complete insertion translations
with the arms stowed. Phase B holds the platforms at their axle targets and
replays the pivot yaw/lift, raised-path animation and two-stage telescope
keyframes as one synchronized 241-frame mechanism cycle. Every frame interval
is conservatively inflated by a point-path bound before checking the 25
underbody proxy components. Source scenes are never saved.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend"
DEFAULT_TELESCOPE_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json"
DEFAULT_BASE_FRAMES = ROOT / "cad/reports/vehicle/dual_platform_base_frames_v1.json"
DEFAULT_UNDERBODY = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
DEFAULT_ALIGNMENT = ROOT / "cad/reports/robot/underbody_component_coordinate_alignment_v2.json"
DEFAULT_TELESCOPE_SOURCE = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.py"
DEFAULT_YAW_SOURCE = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py"
DEFAULT_ARM_PATH_SOURCE = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_pivot_lift_arm_path_study_v1.py"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/dual_platform_underbody_contact_follow_sweep_v3.json"

COLLECTION_CATEGORIES = {
    "05 | Hollow side-rail and axle-guide packaging study": "rails_and_axle_guides",
    "07 | Raised-pivot arm path and tip-drop carriage candidate": "raised_arm_path",
    "08 | Pivot elevator guided carriage packaging study": "pivot_elevator",
    "09 | Yaw bearing cartridge and retained spindle study": "yaw_root_hardware",
    "10 | Constant-section beam and four-bolt root interface study": "root_adapters",
    "11 | Deployed telescopic arm reach and V6 tyre contact integration": "deployed_reach_contact",
    "12 | Sequential two-stage nested telescopic retraction": "two_stage_telescopic",
    "Compact_v2_Actual_Base_CAD": "base_chassis",
}
EXPECTED_COUNTS = {
    "base_chassis": 16,
    "deployed_reach_contact": 40,
    "drive_transmission": 40,
    "mecanum_drive": 168,
    "pivot_elevator": 80,
    "rails_and_axle_guides": 28,
    "raised_arm_path": 32,
    "root_adapters": 8,
    "two_stage_telescopic": 16,
    "yaw_root_hardware": 88,
}
FRONT_INSERTION_MM = (0.0, 1390.0)
REAR_INSERTION_MM = (-1390.0, 0.0)
PIVOT_STOWED_Z_MM = 83.0
PIVOT_STROKE_MM = 47.0
ROTOR_RE = re.compile(r"YAW_ROTOR_ROOT \| (Front|Rear) \| sx([+-]1) sy([+-]1)")
YOKE_RE = re.compile(r"PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE \| (Front|Rear) \| sx([+-]1) sy([+-]1)")
STAGE2_RE = re.compile(r"TELESCOPE_STAGE2_INNER \| (Front|Rear) \| sx([+-]1) sy([+-]1)")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rel(path: Path) -> str:
    return str(path.resolve().relative_to(ROOT.resolve()))


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def module_signs(name: str, pattern: re.Pattern[str]):
    match = pattern.search(name)
    return (match.group(1), int(match.group(2)), int(match.group(3))) if match else None


def ancestor_with_prefix(obj: bpy.types.Object, prefix: str):
    current = obj
    while current is not None:
        if current.name.startswith(prefix):
            return current
        current = current.parent
    return None


def object_world_state(obj, depsgraph, candidate):
    evaluated = obj.evaluated_get(depsgraph)
    matrix = evaluated.matrix_world.copy()
    native_points = [matrix @ Vector(corner) for corner in evaluated.bound_box]
    vehicle_points = [candidate @ point for point in native_points]
    lo = [min(float(p[i]) for p in vehicle_points) * 1000.0 for i in range(3)]
    hi = [max(float(p[i]) for p in vehicle_points) * 1000.0 for i in range(3)]
    centre = candidate @ matrix.translation
    radius = max((point - matrix.translation).length for point in native_points)
    return {
        "bounds": (lo, hi),
        "centre": centre,
        "rotation": matrix.to_quaternion(),
        "dims": Vector(evaluated.dimensions),
        "radius_m": radius,
        "world_matrix": matrix,
        "evaluated": evaluated,
        "native_points": native_points,
    }


def local_points_for(obj, evaluated, parent, depsgraph):
    parent_eval = parent.evaluated_get(depsgraph)
    inverse = parent_eval.matrix_world.inverted_safe()
    return [inverse @ evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]


def pivot_pose(frame: float) -> tuple[float, float]:
    """Yaw angle in degrees and lift in mm from the existing raised-arm path law."""
    if frame <= 11:
        return 0.0, 47.0 * (frame - 1) / 10.0
    if frame <= 51:
        return 90.0 * (frame - 11) / 40.0, 47.0
    if frame <= 166:
        return 90.0, 47.0
    if frame <= 176:
        return 90.0 * (176 - frame) / 10.0, 47.0
    if frame <= 181:
        return 0.0, 47.0 * (181 - frame) / 5.0
    return 0.0, 0.0


def quaternion_shortest_angle(q0, q1) -> float:
    """Return the physical shortest angle; q and -q encode the same rotation."""
    dot = abs(float(q0.dot(q1)))
    dot = min(1.0, max(-1.0, dot))
    return 2.0 * math.acos(dot)


def aabb_gap_mm(a, b) -> float:
    gaps = [max(b[0][i] - a[1][i], a[0][i] - b[1][i], 0.0) for i in range(3)]
    return math.sqrt(sum(value * value for value in gaps))


def merge_bounds(a, b):
    return (
        [min(a[0][i], b[0][i]) for i in range(3)],
        [max(a[1][i], b[1][i]) for i in range(3)],
    )


def expand_bounds(bounds, amount_mm: float):
    return (
        [value - amount_mm for value in bounds[0]],
        [value + amount_mm for value in bounds[1]],
    )


def segment_aabb_distance_sq(t, p0, p1, lo, hi):
    point = p0.lerp(p1, t)
    closest = Vector((min(max(point[i], lo[i]), hi[i]) for i in range(3)))
    return (point - closest).length_squared


def segment_to_aabb_mm(p0, p1, bounds):
    lo = Vector(tuple(v / 1000.0 for v in bounds[0]))
    hi = Vector(tuple(v / 1000.0 for v in bounds[1]))
    a, b = 0.0, 1.0
    for _ in range(48):
        m1 = a + (b - a) / 3.0
        m2 = b - (b - a) / 3.0
        if segment_aabb_distance_sq(m1, p0, p1, lo, hi) <= segment_aabb_distance_sq(m2, p0, p1, lo, hi):
            b = m2
        else:
            a = m1
    return math.sqrt(segment_aabb_distance_sq((a + b) / 2.0, p0, p1, lo, hi)) * 1000.0


def underbody_models(report):
    models = []
    for item in report["component_models"]:
        shape = item["shape"]
        if shape == "tube":
            pts = [Vector(tuple(float(v) / 1000.0 for v in p)) for p in item["centerline"]]
            r = float(item["radius_mm"])
            raw = item["centerline"]
            bounds = ([min(p[i] for p in raw) - r for i in range(3)],
                      [max(p[i] for p in raw) + r for i in range(3)])
        elif shape == "box":
            b = item["bounds"]
            bounds = ([b[0], b[2], b[4]], [b[1], b[3], b[5]])
            pts, r = [], 0.0
        elif shape == "ellipsoid":
            c, radii = item["center"], item["radii"]
            bounds = ([c[i] - radii[i] for i in range(3)], [c[i] + radii[i] for i in range(3)])
            pts, r = [], 0.0
        else:
            raise ValueError(f"Unsupported obstacle shape {shape}")
        models.append({"id": item["id"], "shape": shape, "bounds": bounds,
                       "centerline": pts, "radius_mm": r})
    return models


def obstacle_gap(swept, obstacle):
    broad = aabb_gap_mm(swept, obstacle["bounds"])
    if obstacle["shape"] != "tube" or broad > 1e-9:
        return broad
    # Refine AABB overlap against the actual tube centreline segments.
    distances = [
        segment_to_aabb_mm(a, b, swept) - obstacle["radius_mm"]
        for a, b in zip(obstacle["centerline"], obstacle["centerline"][1:])
    ]
    return min(distances)


def exact_mesh_tube_interval_lower_bound(obj, obstacle, scene, candidate,
                                         midpoint_time: float, path_bound_mm: float,
                                         set_pose, sample_step_m: float = 0.002) -> tuple[float, float]:
    """Refine one AABB candidate using exact mesh triangles and sampled tube centreline.

    The line-sampling discretization remains conservative: subtract half the
    maximum centreline sample spacing (<=1mm for the 2mm sampling target).
    The half-interval point-path bound accounts for the moving mesh.
    """
    frame_integer = int(math.floor(midpoint_time))
    scene.frame_set(frame_integer, subframe=midpoint_time - frame_integer)
    set_pose(midpoint_time)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if mesh is None or len(mesh.polygons) == 0:
        if mesh is not None:
            evaluated.to_mesh_clear()
        raise ValueError(f"Cannot build exact BVH mesh for {obj.name}")
    try:
        vertices = [candidate @ (evaluated.matrix_world @ vertex.co) for vertex in mesh.vertices]
        polygons = [tuple(poly.vertices) for poly in mesh.polygons]
        tree = BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=0.0)
    finally:
        evaluated.to_mesh_clear()
    if tree is None:
        raise ValueError(f"BVH construction failed for {obj.name}")

    min_distance_mm = float("inf")
    max_half_sample_spacing_mm = 0.0
    for p0, p1 in zip(obstacle["centerline"], obstacle["centerline"][1:]):
        length_m = (p1 - p0).length
        segments = max(1, int(math.ceil(length_m / sample_step_m)))
        max_half_sample_spacing_mm = max(max_half_sample_spacing_mm,
                                         length_m * 1000.0 / segments / 2.0)
        for index in range(segments + 1):
            point = p0.lerp(p1, index / segments)
            nearest = tree.find_nearest(point)
            if nearest is not None:
                min_distance_mm = min(min_distance_mm, float(nearest[3]) * 1000.0)
    if not math.isfinite(min_distance_mm):
        raise ValueError(f"BVH nearest query returned no result for {obj.name}")
    lower_bound = (
        min_distance_mm
        - max_half_sample_spacing_mm
        - obstacle["radius_mm"]
        - path_bound_mm / 2.0
    )
    return lower_bound, max_half_sample_spacing_mm


def capture_states(objects, rotors, yokes, candidate, depsgraph):
    states = {}
    for name, (obj, category, side, group, module_key) in objects.items():
        state = object_world_state(obj, depsgraph, candidate)
        state["group"] = group
        state["module_key"] = module_key
        if group == "rotor":
            parent = rotors[module_key]
            state["local_points"] = local_points_for(obj, state["evaluated"], parent, depsgraph)
        elif group == "yoke":
            parent = yokes[module_key]
            state["local_points"] = local_points_for(obj, state["evaluated"], parent, depsgraph)
        states[name] = state
    return states


def interval_swept_bounds(previous, current, module_delta_yaw: float, delta_lift_mm: float):
    swept = merge_bounds(previous["bounds"], current["bounds"])
    group = current["group"]
    path_bound_m = 0.0
    if group == "rotor":
        local0, local1 = previous["local_points"], current["local_points"]
        radius_m = max(max(p.length for p in local0), max(p.length for p in local1))
        local_motion_m = max((b - a).length for a, b in zip(local0, local1))
        path_bound_m = radius_m * abs(module_delta_yaw) + local_motion_m + abs(delta_lift_mm) / 1000.0
    elif group == "yoke":
        local0, local1 = previous["local_points"], current["local_points"]
        local_motion_m = max((b - a).length for a, b in zip(local0, local1))
        path_bound_m = local_motion_m + abs(delta_lift_mm) / 1000.0
    elif group == "path":
        translation_m = (current["centre"] - previous["centre"]).length
        angular = quaternion_shortest_angle(previous["rotation"], current["rotation"])
        size_change_m = (current["dims"] - previous["dims"]).length / 2.0
        path_bound_m = translation_m + max(previous["radius_m"], current["radius_m"]) * angular + size_change_m
    return expand_bounds(swept, path_bound_m * 500.0), path_bound_m * 1000.0


def evaluate_pair_interval(pair_min, name, category, side, obstacle, bounds, phase, interval):
    gap = obstacle_gap(bounds, obstacle)
    key = (name, obstacle["id"])
    old = pair_min.get(key)
    if old is None or gap < old["gap_mm"]:
        pair_min[key] = {
            "part": name, "category": category, "platform": side,
            "underbody_component": obstacle["id"], "shape": obstacle["shape"],
            "gap_mm": round(gap, 6), "phase": phase, "interval": interval,
        }
    return gap


def record_pair_minimum(target, name, category, side, obstacle, gap,
                         phase, interval, method):
    key = (name, obstacle["id"])
    old = target.get(key)
    if old is None or gap < old["gap_mm"]:
        target[key] = {
            "part": name, "category": category, "platform": side,
            "underbody_component": obstacle["id"], "shape": obstacle["shape"],
            "gap_mm": round(gap, 6), "phase": phase, "interval": interval,
            "method": method,
        }


def audit(scene_path=DEFAULT_SCENE, telescope_report_path=DEFAULT_TELESCOPE_REPORT,

          base_frames_path=DEFAULT_BASE_FRAMES, underbody_path=DEFAULT_UNDERBODY,
          alignment_path=DEFAULT_ALIGNMENT, telescope_source_path=DEFAULT_TELESCOPE_SOURCE,
          yaw_source_path=DEFAULT_YAW_SOURCE, arm_path_source_path=DEFAULT_ARM_PATH_SOURCE,
          near_zero_refinement_threshold_mm: float = 1.0):
    if not math.isfinite(near_zero_refinement_threshold_mm) or near_zero_refinement_threshold_mm < 0.0:
        raise ValueError("Near-zero refinement threshold must be finite and non-negative")
    telescope_report = read_json(telescope_report_path)
    base_frames = read_json(base_frames_path)
    underbody_report = read_json(underbody_path)
    alignment = read_json(alignment_path)
    scene_hash = sha256(scene_path)
    if scene_hash != telescope_report["output_scene_sha256"]:
        raise ValueError("Two-stage scene hash does not match builder report")
    if not base_frames.get("all_checks_passed") or not alignment.get("all_checks_passed"):
        raise ValueError("Candidate frame and underbody alignment inputs must pass")
    if alignment.get("component_count") != 25:
        raise ValueError("Underbody alignment must contain 25 components")
    expected_hash = alignment.get("component_report_sha256_after")
    if expected_hash and sha256(underbody_path) != expected_hash:
        raise ValueError("Underbody source report hash mismatch")
    telescope_text = telescope_source_path.read_text(encoding="utf-8")
    yaw_text = yaw_source_path.read_text(encoding="utf-8")
    arm_text = arm_path_source_path.read_text(encoding="utf-8")
    if any(token not in telescope_text for token in (
        "STAGE1_STROKE_MM=96.0", "STAGE2_RELATIVE_STROKE_MM=190.0",
        "FRAMES={'stowed':1,'stage1_extended':61,'fully_extended':121,'stage2_retracted':181,'fully_retracted':241}",
    )):
        raise ValueError("Two-stage telescope source no longer matches the audited stroke/timeline")
    if any(token not in yaw_text for token in ("initial=0.0 if sx>0 else math.pi", "angle=initial + sx*sy*math.radians(theta)")):
        raise ValueError("Yaw builder source no longer matches the audited swing law")
    if any(token not in arm_text for token in ("PIVOT_LIFT_STROKE_MM = 47.0", "KEYFRAMES = (1, 11, 51, 96, 111, 126, 166, 176, 181)")):
        raise ValueError("Arm-path source no longer matches the audited lift timeline")

    mapping = base_frames["candidate_robot_native_to_vehicle_transform"]
    candidate = Matrix(mapping["homogeneous_matrix"])
    if abs(float(candidate.to_3x3().determinant()) - 1.0) > 1e-8:
        raise ValueError("Candidate transform is not a proper rotation")
    obstacles = underbody_models(underbody_report)

    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    scene = bpy.context.scene
    if scene.frame_start != 1 or scene.frame_end != 241:
        raise ValueError("Unexpected two-stage scene frame range")
    scene.frame_set(1)
    bpy.context.view_layer.update()

    categories = dict(COLLECTION_CATEGORIES)
    for collection in bpy.data.collections:
        if "Mecanum X pattern" in collection.name:
            categories[collection.name] = "mecanum_drive"
        elif "drive shaft continuity" in collection.name:
            categories[collection.name] = "drive_transmission"
    objects = {}
    for collection_name, category in categories.items():
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            raise KeyError(f"Missing active collection {collection_name}")
        for obj in collection.objects:
            if obj.type != "MESH":
                continue
            side = "Front" if "Front" in obj.name else ("Rear" if "Rear" in obj.name else "")
            if not side:
                raise ValueError(f"Cannot assign platform for {obj.name}")
            objects[obj.name] = (obj, category, side, "", None)
    counts = Counter(row[1] for row in objects.values())
    if len(objects) != 516 or dict(counts) != EXPECTED_COUNTS:
        raise ValueError(f"Active CAD inventory mismatch: {len(objects)} / {dict(counts)}")

    rotors, yokes = {}, {}
    for obj in bpy.data.objects:
        key = module_signs(obj.name, ROTOR_RE)
        if key:
            rotors[key] = obj
        key = module_signs(obj.name, YOKE_RE)
        if key:
            yokes[key] = obj
    if len(rotors) != 8 or len(yokes) != 8:
        raise ValueError(f"Expected 8 rotor/yoke modules; found {len(rotors)}/{len(yokes)}")
    modules = {}
    for key, rotor in rotors.items():
        side, sx, sy = key
        if rotor.animation_data or yokes[key].animation_data:
            raise ValueError("Root/yoke transforms must be owned by this replay, not source keyframes")
        initial = 0.0 if sx > 0 else math.pi
        final = initial + sx * sy * math.pi / 2.0
        current = float(rotor.matrix_world.to_euler().z)
        if abs(math.atan2(math.sin(current - final), math.cos(current - final))) > 1e-6:
            raise ValueError(f"Rotor deployed endpoint mismatch: {rotor.name}")
        modules[key] = {"rotor": rotor, "yoke": yokes[key], "initial": initial,
                        "sx": sx, "sy": sy, "side": side}

    # Classify the active CAD hierarchy before replay.
    animated_path_count = 0
    rotor_child_count = 0
    yoke_child_count = 0
    contact_assumption_count = 0
    contact_stage2_parent_count = 0
    contact_parent_mismatches = []
    classified = {}
    for name, (obj, category, side, _, _) in objects.items():
        rotor = ancestor_with_prefix(obj, "YAW_ROTOR_ROOT |")
        yoke = ancestor_with_prefix(obj, "PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE |")
        if obj.name.startswith("PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE |"):
            yoke = obj
        if rotor is not None:
            key = module_signs(rotor.name, ROTOR_RE)
            group = "rotor"
            rotor_child_count += 1
            if obj.get("contact_source") == "wheel_contact_shoes_prototype_v6":
                contact_assumption_count += 1
                stage2_parent = obj.parent
                stage2_key = module_signs(stage2_parent.name, STAGE2_RE) if stage2_parent is not None else None
                if stage2_key is not None:
                    expected_module_key = f"{stage2_key[0]}_sx{stage2_key[1]:+d}_sy{stage2_key[2]:+d}"
                    expected_stage2_name = f"TELESCOPE_STAGE2_INNER | {stage2_key[0]} | sx{stage2_key[1]:+d} sy{stage2_key[2]:+d}"
                    if stage2_parent.name == expected_stage2_name and obj.get("paired_robot_module") == expected_module_key and obj.get("contact_shoe_following_stage2"):
                        contact_stage2_parent_count += 1
                    else:
                        contact_parent_mismatches.append({"object": obj.name, "parent": stage2_parent.name,
                                                          "paired_robot_module": obj.get("paired_robot_module"),
                                                          "expected_module": expected_module_key})
                else:
                    contact_parent_mismatches.append({"object": obj.name,
                                                      "parent": stage2_parent.name if stage2_parent else None,
                                                      "paired_robot_module": obj.get("paired_robot_module"),
                                                      "expected_module": None})
        elif yoke is not None:
            key = module_signs(yoke.name, YOKE_RE)
            group = "yoke"
            yoke_child_count += 1
        elif "RAISED_PATH_" in obj.name and obj.animation_data and obj.animation_data.action:
            key = None
            group = "path"
            animated_path_count += 1
        else:
            key = None
            group = "static"
        classified[name] = (obj, category, side, group, key)

    if animated_path_count != 24 or rotor_child_count < 100 or yoke_child_count < 10:
        raise ValueError(f"Unexpected moving ancestry counts path={animated_path_count}, rotor={rotor_child_count}, yoke={yoke_child_count}")

    # Check that the stage keyframes really implement 0/96/286/0/0 mm in each module.
    stage_offsets = {}
    for key, module in modules.items():
        rotor = module["rotor"]
        stage_rows = []
        for frame in (1, 61, 121, 181, 241):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            inv = rotor.matrix_world.inverted_safe()
            stage1 = bpy.data.objects[f"TELESCOPE_STAGE1_OUTER | {key[0]} | sx{key[1]:+d} sy{key[2]:+d}"]
            stage2 = bpy.data.objects[f"TELESCOPE_STAGE2_INNER | {key[0]} | sx{key[1]:+d} sy{key[2]:+d}"]
            stage_rows.append([(inv @ stage1.matrix_world.translation).x * 1000.0,
                               (inv @ stage2.matrix_world.translation).x * 1000.0])
        expected = ((0,0),(96,0),(96,286),(96,0),(0,0))
        for actual, goal in zip(stage_rows, expected):
            if max(abs(actual[i] - goal[i]) for i in (0,1)) > 0.02:
                raise ValueError(f"Stage keyframe mismatch for {key}: {stage_rows}")
        stage_offsets[str(key)] = [[round(v, 6) for v in row] for row in stage_rows]

    # Set the frame-1 state to stowed/low, while the platforms are still at
    # their candidate axle targets. Capture it once for the insertion phase.
    def set_mechanism_pose(frame: int):
        yaw_deg, lift_mm = pivot_pose(frame)
        for key, module in modules.items():
            sx, sy = module["sx"], module["sy"]
            rotor, yoke = module["rotor"], module["yoke"]
            rotor.location.z = (PIVOT_STOWED_Z_MM + lift_mm) / 1000.0
            rotor.rotation_euler = (0.0, 0.0, module["initial"] + sx * sy * math.radians(yaw_deg))
            yoke.location.z = (PIVOT_STOWED_Z_MM + lift_mm) / 1000.0
        bpy.context.view_layer.update()
        return math.radians(yaw_deg), lift_mm

    scene.frame_set(1)
    yaw_deg, lift_mm = pivot_pose(1)
    set_mechanism_pose(1)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    first_states = capture_states(classified, rotors, yokes, candidate, depsgraph)
    pair_min_aabb = {}
    positive_pair_min = {}
    ambiguous_tube_intervals = []
    nonrefinable_nonpositive = []
    insertion_pairs = 0
    for name, (obj, category, side, group, key) in classified.items():
        bounds = first_states[name]["bounds"]
        insertion = (
            [bounds[0][0] + (FRONT_INSERTION_MM if side == "Front" else REAR_INSERTION_MM)[0],
             bounds[0][1], bounds[0][2]],
            [bounds[1][0] + (FRONT_INSERTION_MM if side == "Front" else REAR_INSERTION_MM)[1],
             bounds[1][1], bounds[1][2]],
        )
        for obstacle in obstacles:
            gap = evaluate_pair_interval(pair_min_aabb, name, category, side, obstacle, insertion,
                                          "PLATFORM_INSERTION_WITH_ARMS_STOWED", [1, 1])
            if gap > 0.0:
                record_pair_minimum(positive_pair_min, name, category, side, obstacle, gap,
                                    "PLATFORM_INSERTION_WITH_ARMS_STOWED", [1, 1],
                                    "RIGID_INSERTION_SWEPT_AABB_LOWER_BOUND")
            else:
                nonrefinable_nonpositive.append({
                    "part": name, "category": category, "platform": side,
                    "underbody_component": obstacle["id"], "shape": obstacle["shape"],
                    "gap_mm": round(gap, 6), "phase": "PLATFORM_INSERTION_WITH_ARMS_STOWED",
                    "interval": [1, 1], "method": "RIGID_INSERTION_SWEPT_AABB_UNRESOLVED",
                })
            insertion_pairs += 1

    # Replay the 241-frame combined mechanism cycle with ten substeps per source frame.
    # All relevant F-curves are LINEAR; subframe evaluations plus a half-interval
    # Hausdorff bound conservatively cover the path between the sampled poses.
    previous_states = first_states
    first_yaw_deg, first_lift_mm = pivot_pose(1.0)
    previous_pose = (math.radians(first_yaw_deg), first_lift_mm)
    previous_time = 1.0
    deployment_interval_pairs = 0
    maximum_interval_motion_bound_mm = 0.0
    maximum_interval_motion_record = {}
    deployment_interval_count = 0
    substeps_per_frame = 10
    total_substeps = 240 * substeps_per_frame
    for step in range(1, total_substeps + 1):
        time_value = 1.0 + step / substeps_per_frame
        frame_integer = int(math.floor(time_value))
        subframe = time_value - frame_integer
        scene.frame_set(frame_integer, subframe=subframe)
        yaw_rad, lift_mm = set_mechanism_pose(time_value)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        current_states = capture_states(classified, rotors, yokes, candidate, depsgraph)
        previous_yaw_rad, previous_lift_mm = previous_pose
        delta_lift = lift_mm - previous_lift_mm
        for name, (obj, category, side, group, key) in classified.items():
            if group == "static":
                continue
            delta_yaw = 0.0
            if group == "rotor":
                delta_yaw = yaw_rad - previous_yaw_rad
            swept, path_bound_mm = interval_swept_bounds(
                previous_states[name], current_states[name], delta_yaw, delta_lift
            )
            if path_bound_mm > maximum_interval_motion_bound_mm:
                maximum_interval_motion_bound_mm = path_bound_mm
                maximum_interval_motion_record = {
                    "part": name, "group": group,
                    "interval": [round(previous_time, 4), round(time_value, 4)],
                    "point_path_bound_mm": round(path_bound_mm, 6),
                }
            for obstacle in obstacles:
                interval = [round(previous_time, 4), round(time_value, 4)]
                gap = evaluate_pair_interval(pair_min_aabb, name, category, side, obstacle, swept,
                                             "SYNCHRONIZED_ARTICULATED_CYCLE", interval)
                if obstacle["shape"] == "tube" and gap <= near_zero_refinement_threshold_mm:
                    candidate_type = "NONPOSITIVE_AABB" if gap <= 0.0 else "POSITIVE_NEAR_ZERO_AABB"
                    ambiguous_tube_intervals.append({
                        "name": name, "obj": obj, "category": category, "side": side,
                        "obstacle": obstacle, "midpoint_time": (previous_time + time_value) / 2.0,
                        "path_bound_mm": path_bound_mm, "interval": interval,
                        "phase": "SYNCHRONIZED_ARTICULATED_CYCLE",
                        "candidate_type": candidate_type,
                        "aabb_lower_bound_mm": gap,
                    })
                elif gap > 0.0:
                    record_pair_minimum(positive_pair_min, name, category, side, obstacle, gap,
                                        "SYNCHRONIZED_ARTICULATED_CYCLE", interval,
                                        "SYNCHRONIZED_INTERVAL_SWEPT_AABB_LOWER_BOUND")
                else:
                    nonrefinable_nonpositive.append({
                        "part": name, "category": category, "platform": side,
                        "underbody_component": obstacle["id"], "shape": obstacle["shape"],
                        "gap_mm": round(gap, 6), "phase": "SYNCHRONIZED_ARTICULATED_CYCLE",
                        "interval": interval, "method": "SYNCHRONIZED_INTERVAL_AABB_UNRESOLVED",
                    })
                deployment_interval_pairs += 1
        previous_states = current_states
        previous_pose = (yaw_rad, lift_mm)
        previous_time = time_value
        deployment_interval_count += 1

    print(f"Exact mesh/BVH refinement candidates: {len(ambiguous_tube_intervals)}")
    exact_refinement_rows = []
    adaptive_refinement_rows = []
    maximum_centreline_sample_spacing_mm = 0.0
    adaptive_depth_limit = 4

    def state_at(name, t):
        frame_integer = int(math.floor(t))
        scene.frame_set(frame_integer, subframe=t - frame_integer)
        yaw_rad, lift_value = set_mechanism_pose(t)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        one = {name: classified[name]}
        state = capture_states(one, rotors, yokes, candidate, depsgraph)[name]
        return state, yaw_rad, lift_value

    def refine_interval(candidate_row, t0, t1, depth):
        nonlocal maximum_centreline_sample_spacing_mm
        name = candidate_row["name"]
        obj, category, side, group, module_key = classified[name]
        state0, yaw0, lift0 = state_at(name, t0)
        state1, yaw1, lift1 = state_at(name, t1)
        _, path_bound = interval_swept_bounds(
            state0, state1,
            (yaw1 - yaw0) if group == "rotor" else 0.0,
            lift1 - lift0,
        )
        midpoint = (t0 + t1) / 2.0
        lower_bound, sample_spacing = exact_mesh_tube_interval_lower_bound(
            obj, candidate_row["obstacle"], scene, candidate, midpoint,
            path_bound, set_mechanism_pose, sample_step_m=0.0005,
        )
        maximum_centreline_sample_spacing_mm = max(maximum_centreline_sample_spacing_mm, sample_spacing)
        row = {
            "part": name, "category": category, "platform": side,
            "underbody_component": candidate_row["obstacle"]["id"],
            "shape": "tube", "gap_mm": round(lower_bound, 6),
            "phase": candidate_row["phase"],
            "interval": [round(t0, 5), round(t1, 5)],
            "midpoint_time": round(midpoint, 6),
            "path_bound_mm": round(path_bound, 6),
            "centreline_sample_spacing_half_mm": round(sample_spacing, 6),
            "aabb_origin_lower_bound_mm": round(candidate_row["aabb_lower_bound_mm"], 6),
            "candidate_type": candidate_row["candidate_type"],
            "depth": depth,
            "method": "ADAPTIVE_EXACT_MESH_BVH_TO_SAMPLED_TUBE_CENTRELINE_MINUS_RADIUS_AND_INTERVAL_MOTION_BOUND",
        }
        adaptive_refinement_rows.append(row)
        if lower_bound > 0.0:
            record_pair_minimum(
                positive_pair_min, name, category, side, candidate_row["obstacle"],
                lower_bound, candidate_row["phase"], row["interval"], row["method"],
            )
            return
        if depth >= adaptive_depth_limit:
            nonrefinable_nonpositive.append({
                "part": name, "category": category, "platform": side,
                "underbody_component": candidate_row["obstacle"]["id"],
                "shape": "tube", "gap_mm": round(lower_bound, 6),
                "phase": candidate_row["phase"], "interval": row["interval"],
                "method": "ADAPTIVE_EXACT_MESH_BVH_REFINEMENT_DEPTH_LIMIT_REACHED",
            })
            return
        refine_interval(candidate_row, t0, midpoint, depth + 1)
        refine_interval(candidate_row, midpoint, t1, depth + 1)

    for candidate_row in ambiguous_tube_intervals:
        lower_bound, sample_spacing = exact_mesh_tube_interval_lower_bound(
            candidate_row["obj"], candidate_row["obstacle"], scene, candidate,
            candidate_row["midpoint_time"], candidate_row["path_bound_mm"],
            set_mechanism_pose, sample_step_m=0.002,
        )
        maximum_centreline_sample_spacing_mm = max(maximum_centreline_sample_spacing_mm, sample_spacing)
        row = {
            "part": candidate_row["name"], "category": candidate_row["category"],
            "platform": candidate_row["side"],
            "underbody_component": candidate_row["obstacle"]["id"],
            "shape": "tube", "gap_mm": round(lower_bound, 6),
            "phase": candidate_row["phase"], "interval": candidate_row["interval"],
            "midpoint_time": round(candidate_row["midpoint_time"], 4),
            "path_bound_mm": round(candidate_row["path_bound_mm"], 6),
            "centreline_sample_spacing_half_mm": round(sample_spacing, 6),
            "aabb_origin_lower_bound_mm": round(candidate_row["aabb_lower_bound_mm"], 6),
            "candidate_type": candidate_row["candidate_type"],
            "method": "EXACT_MESH_BVH_TO_SAMPLED_TUBE_CENTRELINE_MINUS_RADIUS_AND_INTERVAL_MOTION_BOUND",
        }
        exact_refinement_rows.append(row)
        if lower_bound > 0.0:
            record_pair_minimum(
                positive_pair_min, candidate_row["name"], candidate_row["category"],
                candidate_row["side"], candidate_row["obstacle"], lower_bound,
                candidate_row["phase"], candidate_row["interval"], row["method"],
            )
        else:
            t0, t1 = candidate_row["interval"]
            refine_interval(candidate_row, t0, t1, depth=1)

    pair_min = dict(positive_pair_min)
    for row in nonrefinable_nonpositive:
        key = (row["part"], row["underbody_component"])
        old = pair_min.get(key)
        if old is None or row["gap_mm"] < old["gap_mm"]:
            pair_min[key] = row
    if len(pair_min_aabb) != len(objects) * len(obstacles):
        raise ValueError(f"Unique AABB robot/underbody pairs incomplete: {len(pair_min_aabb)}")
    if len(pair_min) != len(objects) * len(obstacles):
        raise ValueError(f"Unique refined robot/underbody pairs incomplete: {len(pair_min)}")
    pair_rows = sorted(pair_min.values(), key=lambda row: row["gap_mm"])
    unresolved = [row for row in pair_rows if row["gap_mm"] <= 0.0]
    pair_counts_by_phase = Counter()
    for row in pair_rows:
        pair_counts_by_phase[row["phase"]] += 1
    minimum_by_category = {}
    for row in pair_rows:
        current = minimum_by_category.get(row["category"])
        if current is None or row["gap_mm"] < current["clearance_lower_bound_mm"]:
            minimum_by_category[row["category"]] = {
                "clearance_lower_bound_mm": row["gap_mm"], "platform": row["platform"],
                "part": row["part"], "underbody_component": row["underbody_component"],
                "phase": row["phase"], "interval": row["interval"],
            }
    nonpositive_tube_candidate_count = sum(
        row["candidate_type"] == "NONPOSITIVE_AABB" for row in ambiguous_tube_intervals
    )
    positive_near_zero_candidate_count = sum(
        row["candidate_type"] == "POSITIVE_NEAR_ZERO_AABB" for row in ambiguous_tube_intervals
    )
    exact_nonpositive_candidate_count = sum(
        row["candidate_type"] == "NONPOSITIVE_AABB" for row in exact_refinement_rows
    )
    exact_positive_near_zero_candidate_count = sum(
        row["candidate_type"] == "POSITIVE_NEAR_ZERO_AABB" for row in exact_refinement_rows
    )
    negative_exact_coarse_rows = [row for row in exact_refinement_rows if row["gap_mm"] <= 0.0]
    every_negative_coarse_row_subdivided = all(
        any(
            child["part"] == parent["part"]
            and child["underbody_component"] == parent["underbody_component"]
            and child["depth"] == 1
            and child["interval"] == parent["interval"]
            for child in adaptive_refinement_rows
        )
        for parent in negative_exact_coarse_rows
    )
    checks = {
        "two_stage_scene_hash_matches_builder_report": scene_hash == telescope_report["output_scene_sha256"],
        "candidate_base_frames_and_underbody_alignment_pass": bool(base_frames["all_checks_passed"]) and bool(alignment["all_checks_passed"]),
        "active_516_mesh_inventory_matches_expected_categories": len(objects) == 516 and dict(counts) == EXPECTED_COUNTS,
        "eight_rotor_and_eight_yoke_modules_found": len(rotors) == 8 and len(yokes) == 8,
        "deployed_rotor_yaw_matches_recovered_90_degree_endpoints": len(modules) == 8,
        "all_eight_telescopes_match_96_plus_190_mm_keyframe_law": len(stage_offsets) == 8,
        "all_24_raised_path_meshes_have_181_frame_animation": animated_path_count == 24,
        "all_active_meshes_classified_and_sampled": len(first_states) == 516 and len(pair_min) == 12900,
        "all_insertion_pairs_screened": insertion_pairs == 12900,
        "synchronized_deployment_intervals_screened": deployment_interval_count == 2400 and deployment_interval_pairs > 0,
        "every_nonpositive_tube_aabb_interval_received_exact_bvh_refinement": exact_nonpositive_candidate_count == nonpositive_tube_candidate_count,
        "every_positive_near_zero_tube_aabb_interval_received_exact_bvh_refinement": exact_positive_near_zero_candidate_count == positive_near_zero_candidate_count,
        "every_negative_exact_bound_received_adaptive_interval_refinement": every_negative_coarse_row_subdivided,
        "all_32_contact_shoe_meshes_parented_to_matching_stage2": contact_assumption_count == 32 and contact_stage2_parent_count == 32 and not contact_parent_mismatches,
        "exact_tube_centreline_sampling_spacing_at_most_1mm_half_step": maximum_centreline_sample_spacing_mm <= 1.000001,
        "all_12900_final_pair_records_reconciled": len(pair_min) == 12900,
    }
    clearance_passes = len(unresolved) == 0
    return {
        "schema_version": "3.0",
        "status": "SYNCHRONIZED_ARTICULATED_CONTACT_FOLLOW_CLEARANCE_SCREEN_V3_PASSES_PROXY_BOUNDS" if clearance_passes else "SYNCHRONIZED_ARTICULATED_CONTACT_FOLLOW_CLEARANCE_SCREEN_V3_HAS_UNRESOLVED_PROXY_BOUNDS",
        "scope": "Two-phase, time-correlated conservative continuous interval screen of the active two-platform two-stage CAD candidate: full platform insertion while arms are stowed, followed by the 241-frame pivot yaw/lift and two-stage telescope deployment/retraction at the final axle positions.",
        "source_files": {
            "clearance_audit_v2": {"path": rel(Path(__file__)), "sha256": sha256(Path(__file__))},
            "two_stage_scene": {"path": rel(scene_path), "sha256": scene_hash},
            "two_stage_report": {"path": rel(telescope_report_path), "sha256": sha256(telescope_report_path)},
            "candidate_base_frames": {"path": rel(base_frames_path), "sha256": sha256(base_frames_path)},
            "underbody_components": {"path": rel(underbody_path), "sha256": sha256(underbody_path)},
            "underbody_alignment": {"path": rel(alignment_path), "sha256": sha256(alignment_path)},
            "two_stage_builder": {"path": rel(telescope_source_path), "sha256": sha256(telescope_source_path)},
            "yaw_builder": {"path": rel(yaw_source_path), "sha256": sha256(yaw_source_path)},
            "raised_arm_path_builder": {"path": rel(arm_path_source_path), "sha256": sha256(arm_path_source_path)},
        },
        "robot_inventory": {
            "mesh_count": len(objects), "mesh_count_by_category": dict(sorted(counts.items())),
            "rotor_descendant_meshes": rotor_child_count, "yoke_descendant_meshes": yoke_child_count,
            "independently_animated_raised_path_meshes": animated_path_count,
            "contact_shoe_meshes_descending_from_rotor": contact_assumption_count,
            "contact_shoe_meshes_parented_to_stage2": contact_stage2_parent_count,
            "contact_shoe_parent_mismatches": contact_parent_mismatches,
        },
        "underbody_inventory": {"component_count": len(obstacles), "shape_counts": dict(Counter(o["shape"] for o in obstacles))},
        "motion_models": {
            "insertion_phase": {"platform_translation_vehicle_x_mm": {"Front": list(FRONT_INSERTION_MM), "Rear": list(REAR_INSERTION_MM)},
                                "arm_configuration": "stowed yaw, lowered pivot elevator, telescope retracted"},
            "deployment_phase": {"frames": [1,241], "intervals": deployment_interval_count,
                                 "pivot_yaw": "0 to signed 90 degrees and return, from the source pose law",
                                 "pivot_elevator_stroke_mm": PIVOT_STROKE_MM,
                                 "stage1_stroke_mm": 96.0, "stage2_relative_stroke_mm": 190.0,
                                 "stage2_absolute_stroke_mm": 286.0,
                                 "stage_keyframes": [1,61,121,181,241],
                                 "stage_offsets_by_module_mm": stage_offsets},
            "interval_bound": "For rotor descendants: r_pivot*|delta_yaw_rad| + local_corner_motion + |delta_lift|. For yoke descendants: local_corner_motion + |delta_lift|. For independent animated path objects: translation + max_radius*shortest_quaternion_angle + half-diagonal scale change. Quaternion angles are sign-invariant (q and -q are treated as the same orientation). Half of the path bound inflates the endpoint AABB union.",
        },
        "summary": {
            "unique_robot_underbody_pairs": len(pair_rows),
            "insertion_phase_pair_evaluations": insertion_pairs,
            "deployment_interval_pair_evaluations": deployment_interval_pairs,
            "deployment_intervals": deployment_interval_count,
            "unresolved_nonpositive_pair_count": len(unresolved),
            "near_zero_refinement_threshold_mm": near_zero_refinement_threshold_mm,
            "aabb_nonpositive_tube_interval_candidates": nonpositive_tube_candidate_count,
            "positive_near_zero_tube_interval_candidates": positive_near_zero_candidate_count,
            "exact_bvh_positive_near_zero_candidates": exact_positive_near_zero_candidate_count,
            "minimum_swept_clearance_lower_bound_mm": pair_rows[0]["gap_mm"],
            "minimum_pair": pair_rows[0],
            "closest_pairs": pair_rows[:80],
            "minimum_by_robot_category": minimum_by_category,
            "unresolved_pairs": unresolved[:300],
            "unresolved_pairs_truncated": len(unresolved) > 300,
            "pairs_with_minimum_by_phase": dict(pair_counts_by_phase),
            "exact_mesh_bvh_coarse_refinements": len(exact_refinement_rows),
            "adaptive_exact_mesh_bvh_refinements": len(adaptive_refinement_rows),
            "exact_mesh_bvh_total_refinements": len(exact_refinement_rows) + len(adaptive_refinement_rows),
            "adaptive_refinement_depth_limit": adaptive_depth_limit,
            "maximum_centreline_sample_half_spacing_mm": round(maximum_centreline_sample_spacing_mm, 6),
            "exact_mesh_refinement_rows": exact_refinement_rows,
            "adaptive_refinement_rows": adaptive_refinement_rows,
            "nonrefinable_nonpositive_bounds": nonrefinable_nonpositive,
            "substeps_per_source_frame": substeps_per_frame,
            "maximum_interval_point_path_bound_mm": round(maximum_interval_motion_bound_mm, 6),
            "maximum_interval_point_path_bound_record": maximum_interval_motion_record,
        },
        "contact_shoe_follow": {"status": "KINEMATIC_FOLLOW_MODELLED" if contact_stage2_parent_count == 32 and not contact_parent_mismatches else "PARENTAGE_INCOMPLETE",
                                "mesh_count": contact_assumption_count,
                                "stage2_parented_mesh_count": contact_stage2_parent_count,
                                "retraction_offset_mm": 286.0,
                                "parent_mismatches": contact_parent_mismatches},
        "checks": checks, "all_checks_passed": all(checks.values()),
        "clearance_screen_passes": clearance_passes,
        "screen_assessment": {
            "all_proxy_pair_lower_bounds_strictly_positive": clearance_passes,
            "minimum_lower_bound_mm": pair_rows[0]["gap_mm"],
            "minimum_lower_bound_is_acceptable_design_margin": False,
            "positive_near_zero_tube_intervals_refined": positive_near_zero_candidate_count,
            "positive_near_zero_refinement_threshold_mm": near_zero_refinement_threshold_mm,
            "warning": "The threshold only selects positive tube-obstacle AABB intervals for additional BVH refinement. It is not a design clearance requirement; proxy results are not OEM fitment or engineering release evidence.",
        },
        "engineering_release": {
            "status": "NOT_RELEASED",
            "time_correlated_insertion_and_articulated_proxy_motion": "SCREENED",
            "exact_mesh_swept_volume": "NOT_PROVED; SWEPT_AABB_FOR_ALL_PAIRS_WITH_EXACT_MESH_BVH_REFINEMENT_FOR_NONPOSITIVE_AND_POSITIVE_NEAR_ZERO_TUBE_INTERVALS_ONLY",
            "underbody_oem_geometry_and_fitment": "NOT_VALIDATED",
            "contact_shoe_following_stage2": "KINEMATICALLY_MODELLED; ALL_32_V6_MESHES_ARE_DIRECT_CHILDREN_OF_MATCHING_STAGE2; MECHANICAL_ATTACHMENT_AND_LOAD_TRANSFER_NOT_QUALIFIED",
            "suspension_floor_tolerance_and_loaded_deflection": "NOT_VALIDATED",
            "loaded_vehicle_lifting_or_physical_operation": "NOT_AUTHORIZED",
        },
        "engineering_status": {"P0-02":"PARTIAL","ROB-01":"PARTIAL","ROB-02":"BLOCKED","MOB-01":"BLOCKED","VEH-04":"BLOCKED","INT-02":"PARTIAL"},
        "limitations": [
            "The cycle uses the existing linear keyframe laws as a kinematic candidate, not actuator dynamics or a closed-loop controller.",
            "All 12,900 unique pairs use interval swept-AABB bounds. During the articulated deployment phase, tube-obstacle intervals with nonpositive AABB bounds and positive bounds at or below the configured screening threshold are refined using Blender BVH nearest-surface queries to the sampled tube centreline, subtracting half the centreline sample spacing, tube radius and half-interval point-path bound. Positive tube bounds above the threshold, non-tube bounds and rigid-insertion bounds remain at their AABB screen level. This is not a complete exact mesh swept-volume or mesh-mesh Boolean calculation.",
            "The telescope is a separate packaging candidate variant; its actuator, bearing/liner design, stage retention, anti-rotation and loaded motion are not qualified.",
            "The 32 V6 tyre-contact meshes follow their corresponding stage-2 members kinematically in this variant. The mechanical attachment, bearing arrangement, retention, load transfer, contact pressure and tyre deformation are not modelled or validated.",
            "The 25 underbody components are estimated proxies, not OEM CAD or surveyed installed surfaces.",
            "No suspension travel, floor irregularity, tyre deformation, vehicle load, elastic deflection, manufacturing tolerance stack or metrology uncertainty is included.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=DEFAULT_SCENE)
    parser.add_argument("--telescope-report", type=Path, default=DEFAULT_TELESCOPE_REPORT)
    parser.add_argument("--base-frames", type=Path, default=DEFAULT_BASE_FRAMES)
    parser.add_argument("--underbody", type=Path, default=DEFAULT_UNDERBODY)
    parser.add_argument("--alignment", type=Path, default=DEFAULT_ALIGNMENT)
    parser.add_argument("--telescope-source", type=Path, default=DEFAULT_TELESCOPE_SOURCE)
    parser.add_argument("--yaw-source", type=Path, default=DEFAULT_YAW_SOURCE)
    parser.add_argument("--arm-path-source", type=Path, default=DEFAULT_ARM_PATH_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--near-zero-refinement-threshold-mm", type=float, default=1.0,
                        help="Refine positive articulated tube AABB intervals up to this value; screening trigger only, not a design requirement.")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    report = audit(args.scene, args.telescope_report, args.base_frames, args.underbody,
                   args.alignment, args.telescope_source, args.yaw_source, args.arm_path_source,
                   args.near_zero_refinement_threshold_mm)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output), "status": report["status"],
        "unique_pairs": report["summary"]["unique_robot_underbody_pairs"],
        "insertion_evaluations": report["summary"]["insertion_phase_pair_evaluations"],
        "deployment_interval_evaluations": report["summary"]["deployment_interval_pair_evaluations"],
        "intervals": report["summary"]["deployment_intervals"],
        "unresolved": report["summary"]["unresolved_nonpositive_pair_count"],
        "minimum_lower_bound_mm": report["summary"]["minimum_swept_clearance_lower_bound_mm"],
        "contact_shoe_stage2_parented_count": report["contact_shoe_follow"]["stage2_parented_mesh_count"],
        "near_zero_refinement_threshold_mm": report["summary"]["near_zero_refinement_threshold_mm"],
        "positive_near_zero_candidates": report["summary"]["positive_near_zero_tube_interval_candidates"],
        "minimum_pair": report["summary"]["minimum_pair"],
        "aabb_nonpositive_tube_candidates": report["summary"]["aabb_nonpositive_tube_interval_candidates"],
        "exact_mesh_bvh_coarse_refinements": report["summary"]["exact_mesh_bvh_coarse_refinements"],
        "adaptive_exact_mesh_bvh_refinements": report["summary"]["adaptive_exact_mesh_bvh_refinements"],
        "exact_mesh_bvh_total_refinements": report["summary"]["exact_mesh_bvh_total_refinements"],
        "nonrefinable_nonpositive_bounds": report["summary"]["nonrefinable_nonpositive_bounds"],
        "checks": report["checks"], "all_checks_passed": report["all_checks_passed"],
        "clearance_screen_passes": report["clearance_screen_passes"],
        "minimum_by_category": report["summary"]["minimum_by_robot_category"],
    }, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
