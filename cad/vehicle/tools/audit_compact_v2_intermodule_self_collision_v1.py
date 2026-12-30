#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen sampled mesh-surface intersections between distinct moving robot modules.

The audit evaluates the eight rotor/yoke modules at every integer frame in the
241-frame kinematic study. It uses world-space AABBs as a broad phase, then a
world-space Blender BVH surface-overlap query for every AABB-overlapping pair.
It intentionally excludes pairs belonging to the same module and static
vehicle/drive/rail geometry. It is a sampled geometry screen, not continuous
collision proof or mechanical-release evidence.

Run with Blender:
  blender -b -t 2 --python <this-file>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend"
BUILDER_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json"
BUILDER_SOURCE = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.py"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_intermodule_self_collision_v1.json"
ROTOR_RE = re.compile(r"YAW_ROTOR_ROOT \| (Front|Rear) \| sx([+-]1) sy([+-]1)")
YOKE_RE = re.compile(r"PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE \| (Front|Rear) \| sx([+-]1) sy([+-]1)")
FRAME_START, FRAME_END = 1, 241
BVH_EPSILON_M = 1e-9


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def module_key(name: str, pattern: re.Pattern[str]):
    match = pattern.search(name)
    if not match:
        return None
    return (match.group(1), int(match.group(2)), int(match.group(3)))


def ancestor_with_prefix(obj, prefix: str):
    current = obj
    while current is not None:
        if current.name.startswith(prefix):
            return current
        current = current.parent
    return None


def pivot_pose(frame: float) -> tuple[float, float]:
    if frame <= 11:
        return 0.0, 47.0 * (frame - 1.0) / 10.0
    if frame <= 51:
        return 90.0 * (frame - 11.0) / 40.0, 47.0
    if frame <= 166:
        return 90.0, 47.0
    if frame <= 176:
        return 90.0 * (176.0 - frame) / 10.0, 47.0
    if frame <= 181:
        return 0.0, 47.0 * (181.0 - frame) / 5.0
    return 0.0, 0.0


def set_mechanism_pose(frame: int, modules: dict, depsgraph):
    yaw_deg, lift_mm = pivot_pose(float(frame))
    for key, module in modules.items():
        sx, sy = key[1], key[2]
        rotor, yoke = module["rotor"], module["yoke"]
        rotor.location.z = (83.0 + lift_mm) / 1000.0
        rotor.rotation_euler = (0.0, 0.0, module["initial"] + sx * sy * math.radians(yaw_deg))
        yoke.location.z = (83.0 + lift_mm) / 1000.0
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


def world_bounds_mm(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    matrix = evaluated.matrix_world
    points = [matrix @ Vector(corner) for corner in evaluated.bound_box]
    lo = tuple(min(float(point[i]) for point in points) * 1000.0 for i in range(3))
    hi = tuple(max(float(point[i]) for point in points) * 1000.0 for i in range(3))
    return lo, hi


def aabb_gap_mm(a, b) -> float:
    gaps = [max(b[0][i] - a[1][i], a[0][i] - b[1][i], 0.0) for i in range(3)]
    return math.sqrt(sum(value * value for value in gaps))


def world_bvh(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh(preserve_all_data_layers=False, depsgraph=depsgraph)
    if mesh is None:
        raise RuntimeError(f"Could not evaluate mesh {obj.name}")
    try:
        matrix = evaluated.matrix_world
        vertices = [matrix @ vertex.co for vertex in mesh.vertices]
        polygons = [tuple(poly.vertices) for poly in mesh.polygons if len(poly.vertices) >= 3]
        if not vertices or not polygons:
            raise RuntimeError(f"Mesh {obj.name} has no polygonal surface")
        return BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=BVH_EPSILON_M)
    finally:
        evaluated.to_mesh_clear()


def audit(scene_path: Path = SCENE, builder_report_path: Path = BUILDER_REPORT,
          builder_source_path: Path = BUILDER_SOURCE) -> dict[str, Any]:
    for path in (scene_path, builder_report_path, builder_source_path):
        if not path.is_file():
            raise FileNotFoundError(path)
    builder_report = json.loads(builder_report_path.read_text(encoding="utf-8"))
    if sha256(scene_path) != builder_report.get("output_scene_sha256"):
        raise ValueError("Self-collision scene hash differs from the two-stage builder report")

    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    scene = bpy.context.scene
    if scene.frame_start != FRAME_START or scene.frame_end != FRAME_END:
        raise ValueError(f"Expected scene frame range {FRAME_START}..{FRAME_END}")

    rotors, yokes = {}, {}
    for obj in bpy.data.objects:
        key = module_key(obj.name, ROTOR_RE)
        if key:
            rotors[key] = obj
        key = module_key(obj.name, YOKE_RE)
        if key:
            yokes[key] = obj
    if len(rotors) != 8 or len(yokes) != 8 or set(rotors) != set(yokes):
        raise ValueError(f"Expected eight matching rotor/yoke modules, found {len(rotors)}/{len(yokes)}")

    modules = {}
    for key, rotor in rotors.items():
        initial = 0.0 if key[1] > 0 else math.pi
        modules[key] = {"rotor": rotor, "yoke": yokes[key], "initial": initial}

    grouped: dict[tuple[str, int, int], list[Any]] = {key: [] for key in modules}
    rotor_meshes = 0
    yoke_meshes = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        rotor = ancestor_with_prefix(obj, "YAW_ROTOR_ROOT |")
        yoke = ancestor_with_prefix(obj, "PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE |")
        if rotor is not None:
            key = module_key(rotor.name, ROTOR_RE)
            group = "rotor"
            rotor_meshes += 1
        elif yoke is not None:
            key = module_key(yoke.name, YOKE_RE)
            group = "yoke"
            yoke_meshes += 1
        else:
            continue
        if key not in grouped:
            raise ValueError(f"Moving mesh has no matching module root: {obj.name}")
        grouped[key].append(obj)

    counts = {"rotor_descendant_meshes": rotor_meshes, "yoke_descendant_meshes": yoke_meshes,
              "moving_module_meshes": rotor_meshes + yoke_meshes}
    per_module = {"/".join((k[0], f"sx{k[1]:+d}", f"sy{k[2]:+d}")): len(v)
                  for k, v in sorted(grouped.items())}
    if counts != {"rotor_descendant_meshes": 120, "yoke_descendant_meshes": 48,
                  "moving_module_meshes": 168}:
        raise ValueError(f"Unexpected moving-module mesh inventory: {counts}")
    if set(len(items) for items in grouped.values()) != {21}:
        raise ValueError(f"Expected 21 tracked meshes per module: {per_module}")

    entries = []
    for key, objects in sorted(grouped.items()):
        label = "/".join((key[0], f"sx{key[1]:+d}", f"sy{key[2]:+d}"))
        for obj in sorted(objects, key=lambda item: item.name):
            entries.append((obj, key, label))
    pairs = [(entries[i], entries[j]) for i in range(len(entries))
             for j in range(i + 1, len(entries)) if entries[i][1] != entries[j][1]]
    expected_pairs_per_frame = 12_348
    if len(pairs) != expected_pairs_per_frame:
        raise ValueError(f"Expected {expected_pairs_per_frame} cross-module pairs, got {len(pairs)}")

    collision_records: dict[tuple[str, str], dict[str, Any]] = {}
    aabb_candidate_pair_frames = 0
    bvh_test_pair_frames = 0
    nearest = {"gap_mm": None, "frame": None, "part_a": None, "part_b": None}
    nearest_by_module_pair: dict[str, dict[str, Any]] = {}
    candidate_frame_counts = Counter()

    for frame in range(FRAME_START, FRAME_END + 1):
        scene.frame_set(frame)
        depsgraph = set_mechanism_pose(frame, modules, bpy.context.evaluated_depsgraph_get())
        bounds = {obj.name: world_bounds_mm(obj, depsgraph) for obj, _, _ in entries}
        bvh_cache = {}
        for (obj_a, key_a, label_a), (obj_b, key_b, label_b) in pairs:
            a, b = bounds[obj_a.name], bounds[obj_b.name]
            gap = aabb_gap_mm(a, b)
            module_pair = " <> ".join(sorted((label_a, label_b)))
            current = nearest_by_module_pair.get(module_pair)
            if current is None or gap < current["gap_mm"]:
                nearest_by_module_pair[module_pair] = {
                    "gap_mm": round(gap, 6), "frame": frame,
                    "part_a": obj_a.name, "part_b": obj_b.name,
                }
            if nearest["gap_mm"] is None or gap < nearest["gap_mm"]:
                nearest = {"gap_mm": round(gap, 6), "frame": frame,
                           "part_a": obj_a.name, "part_b": obj_b.name}
            if gap > 1e-9:
                continue
            aabb_candidate_pair_frames += 1
            candidate_frame_counts[frame] += 1
            if obj_a.name not in bvh_cache:
                bvh_cache[obj_a.name] = world_bvh(obj_a, depsgraph)
            if obj_b.name not in bvh_cache:
                bvh_cache[obj_b.name] = world_bvh(obj_b, depsgraph)
            overlaps = bvh_cache[obj_a.name].overlap(bvh_cache[obj_b.name])
            bvh_test_pair_frames += 1
            if overlaps:
                pair_key = tuple(sorted((obj_a.name, obj_b.name)))
                record = collision_records.setdefault(pair_key, {
                    "part_a": pair_key[0], "part_b": pair_key[1],
                    "module_a": label_a if obj_a.name == pair_key[0] else label_b,
                    "module_b": label_b if obj_b.name == pair_key[1] else label_a,
                    "sampled_frames": [], "surface_triangle_pair_count": 0,
                    "maximum_triangle_pairs_in_one_frame": 0,
                })
                record["sampled_frames"].append(frame)
                hit_count = len(overlaps)
                record["surface_triangle_pair_count"] += hit_count
                record["maximum_triangle_pairs_in_one_frame"] = max(
                    record["maximum_triangle_pairs_in_one_frame"], hit_count)
        if frame % 20 == 1 or frame == FRAME_END:
            print(f"Self-collision sample frame {frame}/{FRAME_END}: "
                  f"AABB candidates={aabb_candidate_pair_frames}, "
                  f"BVH tests={bvh_test_pair_frames}, "
                  f"surface pairs={len(collision_records)}")

    records = sorted(collision_records.values(), key=lambda row: (row["part_a"], row["part_b"]))
    surface_intersection_pair_frame_events = sum(len(row["sampled_frames"]) for row in records)
    checks = {
        "scene_hash_matches_builder_report": sha256(scene_path) == builder_report["output_scene_sha256"],
        "eight_matching_rotor_and_yoke_modules_found": len(modules) == 8,
        "all_120_rotor_descendant_meshes_included": rotor_meshes == 120,
        "all_48_yoke_descendant_meshes_included": yoke_meshes == 48,
        "21_tracked_moving_meshes_per_module": all(len(items) == 21 for items in grouped.values()),
        "all_cross_module_pairs_enumerated_at_every_integer_frame": len(pairs) == expected_pairs_per_frame,
        "all_aabb_overlapping_pairs_received_bvh_surface_test": aabb_candidate_pair_frames == bvh_test_pair_frames,
        "all_241_integer_frames_sampled": FRAME_END - FRAME_START + 1 == 241,
    }
    return {
        "schema_version": "1.0",
        "status": "NO_INTERMODULE_SURFACE_INTERSECTIONS_DETECTED_AT_SAMPLED_FRAMES" if not records else "INTERMODULE_SURFACE_INTERSECTION_CANDIDATES_DETECTED",
        "engineering_release": "NOT_RELEASED",
        "scope": "Same-frame world-space mesh-surface intersection screen between the 8 moving rotor/yoke modules; same-module and static-structure pairs are intentionally excluded.",
        "source_files": {
            "scene": {"path": str(scene_path.relative_to(ROOT)), "sha256": sha256(scene_path)},
            "builder_report": {"path": str(builder_report_path.relative_to(ROOT)), "sha256": sha256(builder_report_path)},
            "builder_source": {"path": str(builder_source_path.relative_to(ROOT)), "sha256": sha256(builder_source_path)},
            "auditor_source": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha256(Path(__file__).resolve())},
        },
        "coverage": {
            "modules": len(modules), "moving_meshes": counts,
            "moving_meshes_per_module": per_module,
            "cross_module_pairs_per_frame": len(pairs),
            "integer_frames_sampled": [FRAME_START, FRAME_END],
            "integer_frame_count": FRAME_END - FRAME_START + 1,
            "aabb_candidate_pair_frames": aabb_candidate_pair_frames,
            "bvh_surface_pair_frame_tests": bvh_test_pair_frames,
            "unique_surface_intersection_pairs": len(records),
            "surface_intersection_pair_frame_events": surface_intersection_pair_frame_events,
            "frames_with_surface_intersections": len({frame for row in records for frame in row["sampled_frames"]}),
            "nearest_cross_module_aabb_pair": nearest,
        },
        "module_pair_nearest_bounds": nearest_by_module_pair,
        "aabb_candidate_frames": {str(k): v for k, v in sorted(candidate_frame_counts.items())},
        "surface_intersection_pairs": records,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "Only integer frames 1 through 241 are sampled. Intersections between samples are not ruled out; this is not a continuous swept-volume proof.",
            "Only the 168 meshes descending from the eight YAW_ROTOR_ROOT and PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE modules are included.",
            "Pairs within the same module are excluded because nested telescope, bearing and contact-shoe interfaces need dedicated joint/fit analysis.",
            "Static chassis, Mecanum drive, transmission, rails, underbody proxies and environment objects are excluded.",
            "BVH overlap tests triangle-surface intersection. Volumetric containment without surface crossing and near-clearance/tolerance margins are not qualified.",
            "All geometry remains a candidate CAD model; no loads, fasteners, elastic deflection, manufacturing tolerances or physical fit are validated.",
        ],
        "authorizations": {
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "structural_design_approved": False,
            "manufacturing_release_authorized": False,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=SCENE)
    parser.add_argument("--builder-report", type=Path, default=BUILDER_REPORT)
    parser.add_argument("--builder-source", type=Path, default=BUILDER_SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    argv = __import__("sys").argv
    args = parser.parse_args(argv[argv.index("--") + 1:] if "--" in argv else [])
    report = audit(args.scene, args.builder_report, args.builder_source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output), "status": report["status"],
        "modules": report["coverage"]["modules"],
        "moving_meshes": report["coverage"]["moving_meshes"]["moving_module_meshes"],
        "frames": report["coverage"]["integer_frame_count"],
        "cross_module_pairs_per_frame": report["coverage"]["cross_module_pairs_per_frame"],
        "aabb_candidate_pair_frames": report["coverage"]["aabb_candidate_pair_frames"],
        "bvh_surface_pair_frame_tests": report["coverage"]["bvh_surface_pair_frame_tests"],
        "unique_surface_intersection_pairs": report["coverage"]["unique_surface_intersection_pairs"],
        "surface_intersection_pair_frame_events": report["coverage"]["surface_intersection_pair_frame_events"],
        "frames_with_surface_intersections": report["coverage"]["frames_with_surface_intersections"],
        "nearest_pair": report["coverage"]["nearest_cross_module_aabb_pair"],
        "checks": report["checks"], "all_checks_passed": report["all_checks_passed"],
    }, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
