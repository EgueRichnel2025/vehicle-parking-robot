#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit compact V2 animated arm proxies against the eight Mecanum drive units.

The complete Blender animation is sampled frame by frame. Every positive AABB
candidate is counted; exact Boolean intersections are then computed at the
stored key poses (retracted, swung, extended, raised/lowered, return). The
source scene is opened read-only and never saved by this tool.

This closes a gap in the earlier arm sweep: that sweep checked only vehicle
underbody AABBs and omitted the robot's own drive wheels and their components.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_rail_support_study_v1.blend"
BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_rail_support_study_v1.json"
OUTPUT_DIR = ROOT / "simulation/results/compact_v2_mecanum_arm_sweep_interference_v1"
OUTPUT_JSON = OUTPUT_DIR / "compact_v2_mecanum_arm_sweep_interference_v1.json"
OUTPUT_CSV = OUTPUT_DIR / "compact_v2_mecanum_arm_sweep_interference_pairs_v1.csv"
CANDIDATE_ROLES = {
    "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY",
    "HOLLOW_BARREL_MECANUM_ROLLER_PROXY",
    "MECANUM_SIDE_PLATE_PROXY",
    "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
    "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
}
KEYFRAMES = {
    1: "retracted_start",
    31: "arms_swung_out",
    76: "telescoped_out",
    91: "pads_raised",
    106: "pads_lowered",
    151: "telescopes_retracted",
    181: "folded_end",
}


def world_bounds_mm(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        [min(float(point[i]) for point in points) * 1000.0 for i in range(3)],
        [max(float(point[i]) for point in points) * 1000.0 for i in range(3)],
    )


def overlap_dimensions_mm(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> list[float]:
    return [max(0.0, min(a[1][i], b[1][i]) - max(a[0][i], b[0][i])) for i in range(3)]


def exact_intersection_mm3(a: bpy.types.Object, b: bpy.types.Object) -> float:
    temporary = bpy.data.objects.new("_TEMP_ARM_DRIVE_INTERSECTION", a.data.copy())
    bpy.context.scene.collection.objects.link(temporary)
    temporary.matrix_world = a.matrix_world.copy()
    modifier = temporary.modifiers.new("_TEMP_EXACT_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.context.view_layer.objects.active = temporary
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Exact Boolean failed: {a.name} / {b.name}")
    bm = bmesh.new()
    bm.from_mesh(temporary.data)
    local_volume = abs(float(bm.calc_volume(signed=True)))
    bm.free()
    volume = local_volume * abs(float(temporary.matrix_world.to_3x3().determinant())) * 1e9
    mesh = temporary.data
    bpy.data.objects.remove(temporary, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def frame_phase(frame: int) -> str:
    if frame < 31:
        return "swing_out"
    if frame < 76:
        return "telescope_out"
    if frame < 91:
        return "pad_raise"
    if frame < 106:
        return "pad_lower"
    if frame < 151:
        return "telescope_retract"
    return "swing_in"


def main() -> None:
    if not SCENE_PATH.is_file() or not BUILD_REPORT.is_file():
        raise FileNotFoundError("Mecanum rail support scene or its build report is missing")
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    scene = bpy.context.scene
    arm_collection = bpy.data.collections.get("Compact_v2_Animated_Arm_Proxies")
    if arm_collection is None:
        raise KeyError("Compact_v2_Animated_Arm_Proxies collection is missing")

    drive_objects = [
        obj for obj in bpy.data.objects
        if obj.type == "MESH" and obj.get("study_status") == "PACKAGING_STUDY_ONLY_NOT_RELEASED"
        and obj.get("topology_role") in CANDIDATE_ROLES
    ]
    arm_objects = [obj for obj in arm_collection.objects if obj.type == "MESH" and not obj.hide_get()]
    if len(drive_objects) != 176 or len(arm_objects) != 24:
        raise RuntimeError(f"Unexpected inventory: drive={len(drive_objects)}, arm={len(arm_objects)}")

    frame_results = []
    exact_keyframe_pairs = []
    max_candidate_count = 0
    total_candidate_count = 0
    first_blocked_frame = None
    last_blocked_frame = None
    keyframe_exact_positive_counts: dict[str, int] = {}
    keyframe_exact_max_volume: dict[str, float] = {}

    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        drive_bounds = [(obj, world_bounds_mm(obj)) for obj in drive_objects]
        arm_bounds = [(obj, world_bounds_mm(obj)) for obj in arm_objects]
        candidates = []
        per_role: Counter[str] = Counter()
        per_arm: Counter[str] = Counter()
        for drive, drive_box in drive_bounds:
            for arm, arm_box in arm_bounds:
                overlap = overlap_dimensions_mm(drive_box, arm_box)
                if not all(value > 1e-8 for value in overlap):
                    continue
                candidates.append((drive, arm, overlap))
                per_role[str(drive.get("topology_role"))] += 1
                per_arm[arm.name] += 1
        count = len(candidates)
        max_candidate_count = max(max_candidate_count, count)
        total_candidate_count += count
        if count:
            first_blocked_frame = frame if first_blocked_frame is None else first_blocked_frame
            last_blocked_frame = frame

        exact_count = None
        exact_max = None
        if frame in KEYFRAMES:
            exact_count = 0
            exact_max = 0.0
            for drive, arm, overlap in candidates:
                volume = exact_intersection_mm3(drive, arm)
                exact_max = max(exact_max, volume)
                if volume > 1e-6:
                    exact_count += 1
                    exact_keyframe_pairs.append({
                        "frame": frame,
                        "pose": KEYFRAMES[frame],
                        "phase": frame_phase(frame),
                        "drive_object": drive.name,
                        "drive_role": drive.get("topology_role"),
                        "arm_object": arm.name,
                        "aabb_overlap_xyz_mm": [round(value, 6) for value in overlap],
                        "exact_intersection_mm3": round(volume, 9),
                    })
            keyframe_exact_positive_counts[str(frame)] = exact_count
            keyframe_exact_max_volume[str(frame)] = exact_max

        frame_results.append({
            "frame": frame,
            "phase": frame_phase(frame),
            "aabb_candidate_pair_count": count,
            "unique_drive_component_count": len({item[0].name for item in candidates}),
            "unique_arm_mesh_count": len({item[1].name for item in candidates}),
            "candidate_counts_by_drive_role": dict(per_role),
            "candidate_counts_by_arm_mesh": dict(per_arm),
            "exact_intersection_pair_count": exact_count,
            "maximum_exact_intersection_mm3": exact_max,
        })

    keyframe_summary = []
    for frame, pose in KEYFRAMES.items():
        item = next(x for x in frame_results if x["frame"] == frame)
        keyframe_summary.append({
            "frame": frame, "pose": pose, "phase": item["phase"],
            "aabb_candidate_pair_count": item["aabb_candidate_pair_count"],
            "exact_positive_intersection_pair_count": keyframe_exact_positive_counts.get(str(frame), 0),
            "maximum_exact_intersection_mm3": keyframe_exact_max_volume.get(str(frame), 0.0),
        })

    stowed_clear = next(x for x in frame_results if x["frame"] == 1)["aabb_candidate_pair_count"] == 0 and next(x for x in frame_results if x["frame"] == 181)["aabb_candidate_pair_count"] == 0
    collisions_exist = bool(exact_keyframe_pairs)
    status = "BLOCKED_ARM_SWEEP_INTERSECTS_MECANUM_DRIVE" if collisions_exist else (
        "AABB_SWEEP_HAS_CANDIDATES_REQUIRES_EXACT_REVIEW" if any(x["aabb_candidate_pair_count"] for x in frame_results) else "NO_ARM_DRIVE_INTERFERENCE_FOUND_IN_SAMPLED_SCENE"
    )
    report = {
        "case": "compact_v2_mecanum_arm_sweep_interference_v1",
        "status": status,
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "source_scene_frame_range": [scene.frame_start, scene.frame_end],
        "units": "mm",
        "scope": "Full-frame AABB sweep of all Mecanum drive component proxies against all visible compact V2 animated arm proxy meshes; exact Boolean intersections at seven stored key poses.",
        "inventory": {"drive_component_meshes": len(drive_objects), "animated_arm_meshes": len(arm_objects), "sampled_frames": len(frame_results)},
        "summary": {
            "first_frame_with_aabb_overlap": first_blocked_frame,
            "last_frame_with_aabb_overlap": last_blocked_frame,
            "maximum_aabb_candidate_pair_count_in_a_frame": max_candidate_count,
            "total_frame_pair_candidates": total_candidate_count,
            "stowed_start_and_end_aabb_clear": stowed_clear,
            "keyframes_with_exact_positive_intersections": sum(value > 0 for value in keyframe_exact_positive_counts.values()),
            "exact_positive_intersection_pair_counts_by_keyframe": keyframe_exact_positive_counts,
            "maximum_exact_intersection_mm3_by_keyframe": keyframe_exact_max_volume,
            "exact_positive_pair_count_total": len(exact_keyframe_pairs),
        },
        "keyframe_results": keyframe_summary,
        "exact_intersection_pairs": exact_keyframe_pairs,
        "frames": frame_results,
        "interpretation": (
            "The previous compact V2 deployment sweep checked moving arm envelopes against underbody AABBs but not against the robot's own wheel/drive assemblies. "
            "This audit exposes that omission. AABB pairs are conservative, but exact positive Boolean volumes at the saved poses are actual overlaps in the current proxy geometry. "
            "The stowed start/end can be clear while intermediate swing/telescope/deployed poses remain blocked."
        ),
        "limitations": [
            "Drive wheels, rollers, arms and chassis are geometry proxies; this is not a physical or loaded movement simulation.",
            "Exact Boolean volumes at keyframes apply to the current mesh proxies only; no deflection, tyre deformation, manufacturing tolerance or operating clearance is included.",
            "No corrective pivot offset, arm lift elevation, alternate swing plane or modified arm length is selected by this audit.",
            "The study does not establish whether the vehicle sidewall pad could still reach its target after any future arm path change.",
        ],
        "authorizations": {
            "arm_kinematic_path_approved": False,
            "drive_arm_dynamic_clearance_approved": False,
            "loaded_deployment_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as output:
        fields = list(exact_keyframe_pairs[0]) if exact_keyframe_pairs else ["frame", "pose", "phase", "drive_object", "drive_role", "arm_object", "aabb_overlap_xyz_mm", "exact_intersection_mm3"]
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(exact_keyframe_pairs)
    print(json.dumps({
        "status": status,
        "inventory": report["inventory"],
        "summary": report["summary"],
        "keyframes": keyframe_summary,
        "report": str(OUTPUT_JSON),
    }, indent=2))


if __name__ == "__main__":
    main()
