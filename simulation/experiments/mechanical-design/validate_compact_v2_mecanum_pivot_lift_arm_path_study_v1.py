#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and validate the raised-pivot arm-path candidate over all 181 frames.

Every frame checks all four new moving proxy parts per arm (beam, telescope,
pad, drop carriage) against 176 Mecanum drive meshes and the Elantra underbody
AABB model. This is a conservative geometric screening only; it is not a
physical simulation or a design release.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_lift_arm_path_study_v1.blend"
BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_lift_arm_path_study_v1.json"
UNDERBODY_REPORT = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_lift_arm_path_study_v1_validation.json"
OUTPUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_pivot_lift_arm_path_validation_v1/compact_v2_mecanum_pivot_lift_arm_path_clearances_v1.csv"
DRIVE_ROLES = {
    "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY",
    "HOLLOW_BARREL_MECANUM_ROLLER_PROXY",
    "MECANUM_SIDE_PLATE_PROXY",
    "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
    "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
}
ARM_ROLES = {
    "RAISED_ARM_OUTER_BEAM_PROXY",
    "RAISED_ARM_TELESCOPIC_SLIDE_PROXY",
    "RAISED_ARM_SIDEWALL_PAD_PROXY",
    "VERTICAL_TIP_DROP_CARRIAGE_PROXY",
}
KEYFRAMES = (1, 11, 51, 96, 111, 126, 166, 176, 181)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bounds_mm(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        [min(float(point[i]) for point in points) * 1000.0 for i in range(3)],
        [max(float(point[i]) for point in points) * 1000.0 for i in range(3)],
    )


def aabb_overlap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> bool:
    return all(a[0][i] < b[1][i] - 1e-8 and b[0][i] < a[1][i] - 1e-8 for i in range(3))


def aabb_surface_gap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> float:
    separation = []
    for axis in range(3):
        if a[1][axis] < b[0][axis]:
            separation.append(b[0][axis] - a[1][axis])
        elif b[1][axis] < a[0][axis]:
            separation.append(a[0][axis] - b[1][axis])
        else:
            separation.append(0.0)
    return sum(value * value for value in separation) ** 0.5


def underbody_bounds(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    result = []
    for component in data["component_models"]:
        shape = component.get("shape")
        if shape == "tube":
            points = component["centerline"]
            radius = float(component["radius_mm"])
            lower = [min(point[i] for point in points) - radius for i in range(3)]
            upper = [max(point[i] for point in points) + radius for i in range(3)]
        elif shape == "ellipsoid":
            lower = [component["center"][i] - component["radii"][i] for i in range(3)]
            upper = [component["center"][i] + component["radii"][i] for i in range(3)]
        elif shape == "box":
            bounds = component["bounds"]
            lower = [bounds[0], bounds[2], bounds[4]]
            upper = [bounds[1], bounds[3], bounds[5]]
        else:
            continue
        # Source convention (+X front,+Y lateral,+Z up) -> Elantra Blender convention.
        result.append({
            "component_id": component["id"],
            "status": component.get("status", "unspecified"),
            "fitment": component.get("oem_fitment_status", "unresolved"),
            "bounds_mm": ([-upper[0], -upper[1], lower[2]], [-lower[0], -lower[1], upper[2]]),
        })
    return result


def main() -> None:
    if not SCENE_PATH.is_file() or not BUILD_REPORT.is_file() or not UNDERBODY_REPORT.is_file():
        raise FileNotFoundError("Raised arm scene, build report, or underbody source missing")
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    scene = bpy.context.scene
    arm_collection = bpy.data.collections.get("07 | Raised-pivot arm path and tip-drop carriage candidate")
    if arm_collection is None:
        raise KeyError("Raised arm-path collection missing")

    drive_objects = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.get("topology_role") in DRIVE_ROLES]
    arm_objects = [obj for obj in arm_collection.objects if obj.type == "MESH" and obj.get("topology_role") in ARM_ROLES]
    pivots = [obj for obj in arm_collection.objects if obj.type == "EMPTY" and obj.get("required_vertical_stroke_mm") == 47.0]
    if len(drive_objects) != 176 or len(arm_objects) != 32 or len(pivots) != 8:
        raise RuntimeError(f"Unexpected reopened inventory: drive={len(drive_objects)}, arm={len(arm_objects)}, pivots={len(pivots)}")

    obstacle_bounds = underbody_bounds(UNDERBODY_REPORT)
    frame_results = []
    aabb_drive_pairs_total = 0
    aabb_underbody_pairs_total = 0
    first_drive_collision = None
    first_underbody_collision = None
    last_drive_collision = None
    last_underbody_collision = None
    max_drive_pairs = 0
    max_underbody_pairs = 0
    min_drive_gap = float("inf")
    min_underbody_gap = float("inf")
    worst_drive = None
    worst_underbody = None
    drive_bounds = None

    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        drive_bounds = [(obj, bounds_mm(obj)) for obj in drive_objects]
        arm_bounds = [(obj, bounds_mm(obj)) for obj in arm_objects]
        drive_hits = []
        under_hits = []
        frame_drive_gap = float("inf")
        frame_under_gap = float("inf")
        for arm, arm_box in arm_bounds:
            for drive, drive_box in drive_bounds:
                gap = aabb_surface_gap(arm_box, drive_box)
                frame_drive_gap = min(frame_drive_gap, gap)
                if gap < min_drive_gap:
                    min_drive_gap = gap
                    worst_drive = {"frame": frame, "arm_object": arm.name, "drive_object": drive.name, "gap_mm": gap}
                if aabb_overlap(arm_box, drive_box):
                    drive_hits.append((arm.name, drive.name))
            for obstacle in obstacle_bounds:
                gap = aabb_surface_gap(arm_box, obstacle["bounds_mm"])
                frame_under_gap = min(frame_under_gap, gap)
                if gap < min_underbody_gap:
                    min_underbody_gap = gap
                    worst_underbody = {
                        "frame": frame, "arm_object": arm.name,
                        "underbody_component": obstacle["component_id"],
                        "fitment": obstacle["fitment"], "gap_mm": gap,
                    }
                if aabb_overlap(arm_box, obstacle["bounds_mm"]):
                    under_hits.append((arm.name, obstacle["component_id"]))
        aabb_drive_pairs_total += len(drive_hits)
        aabb_underbody_pairs_total += len(under_hits)
        max_drive_pairs = max(max_drive_pairs, len(drive_hits))
        max_underbody_pairs = max(max_underbody_pairs, len(under_hits))
        if drive_hits:
            first_drive_collision = frame if first_drive_collision is None else first_drive_collision
            last_drive_collision = frame
        if under_hits:
            first_underbody_collision = frame if first_underbody_collision is None else first_underbody_collision
            last_underbody_collision = frame
        frame_results.append({
            "frame": frame,
            "aabb_drive_interference_pair_count": len(drive_hits),
            "aabb_underbody_interference_pair_count": len(under_hits),
            "minimum_drive_surface_gap_mm": frame_drive_gap,
            "minimum_underbody_surface_gap_mm": frame_under_gap,
            "drive_pairs": drive_hits,
            "underbody_pairs": under_hits,
        })

    keyframe_results = []
    for frame in KEYFRAMES:
        item = frame_results[frame - 1]
        keyframe_results.append({
            "frame": frame,
            "aabb_drive_interference_pair_count": item["aabb_drive_interference_pair_count"],
            "aabb_underbody_interference_pair_count": item["aabb_underbody_interference_pair_count"],
            "minimum_drive_surface_gap_mm": item["minimum_drive_surface_gap_mm"],
            "minimum_underbody_surface_gap_mm": item["minimum_underbody_surface_gap_mm"],
        })

    pivot_strokes = []
    for pivot in pivots:
        scene.frame_set(1)
        bpy.context.view_layer.update()
        z_low = float(pivot.matrix_world.translation.z) * 1000.0
        scene.frame_set(11)
        bpy.context.view_layer.update()
        z_high = float(pivot.matrix_world.translation.z) * 1000.0
        pivot_strokes.append({"pivot": pivot.name, "stowed_z_mm": z_low, "raised_z_mm": z_high, "stroke_mm": z_high - z_low})

    checks = {
        "all_181_frames_sampled": len(frame_results) == 181,
        "eight_arms_have_four_proxy_components_each": len(arm_objects) == 32,
        "eight_pivot_lift_datums_present": len(pivots) == 8,
        "all_pivot_strokes_equal_47mm": all(abs(item["stroke_mm"] - 47.0) < 0.02 for item in pivot_strokes),
        "no_arm_drive_aabb_intersections_in_full_sweep": aabb_drive_pairs_total == 0,
        "no_arm_underbody_aabb_intersections_in_full_sweep": aabb_underbody_pairs_total == 0,
        "all_keyframes_drive_and_underbody_clear": all(item["aabb_drive_interference_pair_count"] == 0 and item["aabb_underbody_interference_pair_count"] == 0 for item in keyframe_results),
        "minimum_drive_aabb_gap_at_least_1p9mm": min_drive_gap >= 1.9,
        "minimum_underbody_aabb_gap_at_least_15mm": min_underbody_gap >= 15.0,
        "all_builder_authorizations_false": all(value is False for value in build["authorizations"].values()),
    }
    passed = all(checks.values())
    report = {
        "case": "compact_v2_mecanum_pivot_lift_arm_path_study_v1_validation",
        "status": "REOPENED_181_FRAME_AABB_SCREEN_PASSED_STUDY_ONLY" if passed else "RAISED_ARM_PATH_HAS_REMAINING_CLEARANCE_FAILURES",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "units": "mm",
        "inventory": {"drive_meshes": len(drive_objects), "raised_arm_meshes": len(arm_objects), "pivot_lift_datums": len(pivots), "underbody_aabb_obstacles": len(obstacle_bounds), "sampled_frames": len(frame_results)},
        "summary": {
            "first_drive_collision_frame": first_drive_collision,
            "last_drive_collision_frame": last_drive_collision,
            "first_underbody_collision_frame": first_underbody_collision,
            "last_underbody_collision_frame": last_underbody_collision,
            "total_drive_aabb_pairs_over_all_frames": aabb_drive_pairs_total,
            "total_underbody_aabb_pairs_over_all_frames": aabb_underbody_pairs_total,
            "maximum_drive_pairs_in_any_frame": max_drive_pairs,
            "maximum_underbody_pairs_in_any_frame": max_underbody_pairs,
            "minimum_drive_aabb_gap_mm": min_drive_gap,
            "worst_drive_pair": worst_drive,
            "minimum_underbody_aabb_gap_mm": min_underbody_gap,
            "worst_underbody_pair": worst_underbody,
        },
        "pivot_strokes": pivot_strokes,
        "keyframe_results": keyframe_results,
        "checks": checks,
        "all_checks_passed": passed,
        "limitations": [
            "All arm/drive components remain CAD proxies. Exact analytical surfaces, bearings, material, tolerance and mechanical guide details are not validated.",
            "Underbody obstacles are conservative AABBs reconstructed from a partially assumed vehicle underbody report; the minimum 16mm gap is not an OEM-certified clearance.",
            "Minimum drive AABB gap is about 2mm in the folded-low state, so operating clearance and tolerance stack remain open.",
            "The 47mm pivot elevator, its guides, actuator, brake and positive mechanical lock are only kinematic datums; no mechanism has been dimensioned.",
            "The vertical tip-drop carriage is a 16x16mm box proxy; no screw, guide, anti-rotation, load path or retention has been designed.",
            "No loaded arm motion, tyre sidewall contact force, lift capacity, stability, structural FEA, physical prototype test or manufacturing release is established.",
        ],
        "authorizations": {
            "pivot_elevator_mechanism_approved": False,
            "tip_drop_stage_approved": False,
            "drive_arm_operating_clearance_accepted": False,
            "underbody_clearance_accepted": False,
            "loaded_deployment_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(frame_results[0]))
        writer.writeheader()
        writer.writerows(frame_results)
    print(json.dumps({"status": report["status"], "inventory": report["inventory"],
                      "summary": report["summary"], "checks": checks,
                      "keyframes": keyframe_results, "validation_report": str(OUTPUT_REPORT)}, indent=2))
    if not passed:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
