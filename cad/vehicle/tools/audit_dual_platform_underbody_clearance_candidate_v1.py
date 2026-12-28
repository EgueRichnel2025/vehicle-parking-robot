#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen the candidate dual-platform placement against aligned underbody proxies.

Run with Blender: blender -b --python <this-file> -- [--output PATH].
The candidate Rz(pi) transform is applied to temporary bounding-box/OBB queries;
no robot, vehicle, or underbody source scene is transformed or saved.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend"
DEFAULT_BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json"
DEFAULT_BASE_FRAMES = ROOT / "cad/reports/vehicle/dual_platform_base_frames_v1.json"
DEFAULT_UNDERBODY = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
DEFAULT_UNDERBODY_ALIGNMENT = ROOT / "cad/reports/robot/underbody_component_coordinate_alignment_v2.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/dual_platform_underbody_clearance_candidate_v1.json"

COLLECTION_CATEGORIES = {
    "05 | Hollow side-rail and axle-guide packaging study": "rails_and_axle_guides",
    "07 | Raised-pivot arm path and tip-drop carriage candidate": "raised_arm_path",
    "08 | Pivot elevator guided carriage packaging study": "pivot_elevator",
    "09 | Yaw bearing cartridge and retained spindle study": "yaw_root_hardware",
    "10 | Constant-section beam and four-bolt root interface study": "root_adapters",
    "11 | Deployed telescopic arm reach and V6 tyre contact integration": "deployed_reach_contact",
    "Compact_v2_Actual_Base_CAD": "base_chassis",
}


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


def bounds(obj: bpy.types.Object, transform: Matrix) -> tuple[list[float], list[float]]:
    points = [transform @ obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        [min(float(point[i]) for point in points) * 1000.0 for i in range(3)],
        [max(float(point[i]) for point in points) * 1000.0 for i in range(3)],
    )


def aabb_gap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> float:
    separation = []
    for axis in range(3):
        if a[1][axis] < b[0][axis]:
            separation.append(b[0][axis] - a[1][axis])
        elif b[1][axis] < a[0][axis]:
            separation.append(a[0][axis] - b[1][axis])
        else:
            separation.append(0.0)
    return math.sqrt(sum(value * value for value in separation))


def aabb_overlap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> bool:
    return all(a[0][axis] < b[1][axis] - 1e-8 and b[0][axis] < a[1][axis] - 1e-8 for axis in range(3))


def point_to_obb_sq(t: float, p0: Vector, p1: Vector, inverse: Matrix,
                    linear: Matrix, lo: list[float], hi: list[float]) -> float:
    point = p0.lerp(p1, t)
    local = inverse @ point
    closest = Vector((min(max(local[i], lo[i]), hi[i]) for i in range(3)))
    return (linear @ (local - closest)).length_squared


def segment_to_object_obb_distance_mm(p0: Vector, p1: Vector, obj: bpy.types.Object,
                                      candidate_transform: Matrix) -> float:
    matrix = candidate_transform @ obj.matrix_world
    inverse = matrix.inverted()
    linear = matrix.to_3x3()
    corners = [Vector(corner) for corner in obj.bound_box]
    lo = [min(corner[i] for corner in corners) for i in range(3)]
    hi = [max(corner[i] for corner in corners) for i in range(3)]
    a, b = 0.0, 1.0
    # Ternary search on the convex squared distance from a segment to an OBB.
    for _ in range(55):
        m1 = a + (b - a) / 3.0
        m2 = b - (b - a) / 3.0
        if point_to_obb_sq(m1, p0, p1, inverse, linear, lo, hi) <= point_to_obb_sq(m2, p0, p1, inverse, linear, lo, hi):
            b = m2
        else:
            a = m1
    return math.sqrt(point_to_obb_sq((a + b) / 2.0, p0, p1, inverse, linear, lo, hi)) * 1000.0


def obb_to_axis_aligned_box_sat_gap_mm(obj: bpy.types.Object, obstacle_bounds_mm: tuple[list[float], list[float]],
                                       candidate_transform: Matrix) -> float:
    matrix = candidate_transform @ obj.matrix_world
    corners = [matrix @ Vector(corner) for corner in obj.bound_box]
    lo, hi = obstacle_bounds_mm
    box_corners = [
        Vector((x / 1000.0, y / 1000.0, z / 1000.0))
        for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])
    ]
    linear = matrix.to_3x3()
    axes = [Vector((linear[0][i], linear[1][i], linear[2][i])).normalized() for i in range(3)]
    world_axes = (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
    axes.extend(world_axes)
    for obj_axis in axes[:3]:
        for world_axis in world_axes:
            cross = obj_axis.cross(world_axis)
            if cross.length > 1e-9:
                axes.append(cross.normalized())
    max_separation = -float("inf")
    min_penetration = float("inf")
    for axis in axes:
        pa = [point.dot(axis) for point in corners]
        pb = [point.dot(axis) for point in box_corners]
        separation = max(min(pb) - max(pa), min(pa) - max(pb))
        penetration = min(max(pa), max(pb)) - max(min(pa), min(pb))
        max_separation = max(max_separation, separation)
        min_penetration = min(min_penetration, penetration)
    if max_separation > 1e-9:
        return max_separation * 1000.0
    if max_separation < -1e-9:
        return -min_penetration * 1000.0
    return 0.0


def component_models_in_vehicle_frame(underbody_report: dict[str, Any]) -> list[dict[str, Any]]:
    components = []
    for component in underbody_report["component_models"]:
        shape = component["shape"]
        if shape == "tube":
            centreline = [Vector((p[0] / 1000.0, p[1] / 1000.0, p[2] / 1000.0)) for p in component["centerline"]]
            radius = float(component["radius_mm"])
            raw_points = component["centerline"]
            lo = [min(p[i] for p in raw_points) - radius for i in range(3)]
            hi = [max(p[i] for p in raw_points) + radius for i in range(3)]
            bounds_mm = (lo, hi)
            method = "SEGMENT_TO_TRANSFORMED_OBJECT_OBB_MINUS_ASSUMED_TUBE_RADIUS"
        elif shape == "box":
            b = component["bounds"]
            bounds_mm = ([b[0], b[2], b[4]], [b[1], b[3], b[5]])
            centreline = []
            radius = 0.0
            method = "ORIENTED_BOX_SAT"
        elif shape == "ellipsoid":
            centre = component["center"]
            radii = component["radii"]
            bounds_mm = (
                [centre[i] - radii[i] for i in range(3)],
                [centre[i] + radii[i] for i in range(3)],
            )
            centreline = []
            radius = 0.0
            method = "ELLIPSOID_AABB_LOWER_BOUND"
        else:
            raise ValueError(f"unsupported component shape {shape!r} for {component['id']}")
        components.append({
            "id": component["id"],
            "shape": shape,
            "bounds_mm": bounds_mm,
            "centreline_vehicle_m": centreline,
            "radius_mm": radius,
            "method": method,
            "source_geometry_status": component.get("status"),
            "oem_fitment_status": component.get("oem_fitment_status"),
        })
    return components


def audit(
    scene_path: Path = DEFAULT_SCENE,
    build_report_path: Path = DEFAULT_BUILD_REPORT,
    base_frames_path: Path = DEFAULT_BASE_FRAMES,
    underbody_path: Path = DEFAULT_UNDERBODY,
    underbody_alignment_path: Path = DEFAULT_UNDERBODY_ALIGNMENT,
) -> dict[str, Any]:
    build_report = read_json(build_report_path)
    base_frames = read_json(base_frames_path)
    underbody_report = read_json(underbody_path)
    underbody_alignment = read_json(underbody_alignment_path)

    scene_hash = sha256(scene_path)
    if scene_hash != build_report["output_scene_sha256"]:
        raise ValueError("arm-reach Blender scene hash does not match its build report")
    if not base_frames.get("all_checks_passed"):
        raise ValueError("candidate dual-platform base frames must pass first")
    if not underbody_alignment.get("all_checks_passed") or underbody_alignment.get("component_count") != 25:
        raise ValueError("aligned underbody proxy report must pass and contain 25 components")
    expected_component_hash = underbody_alignment.get("component_report_sha256_after")
    if expected_component_hash and sha256(underbody_path) != expected_component_hash:
        raise ValueError("underbody component source report hash does not match aligned underbody report")

    mapping = base_frames["candidate_robot_native_to_vehicle_transform"]
    candidate_transform = Matrix(mapping["homogeneous_matrix"])
    if abs(float(candidate_transform.to_3x3().determinant()) - 1.0) > 1e-8:
        raise ValueError("candidate platform mapping is not a proper rotation")

    obstacle_models = component_models_in_vehicle_frame(underbody_report)
    aligned_aabbs = {row["id"]: row["bounds_project_axes_m"] for row in underbody_alignment["component_aabb_envelopes_project_axes_m"]}
    if len(obstacle_models) != 25 or set(aligned_aabbs) != {model["id"] for model in obstacle_models}:
        raise ValueError("underbody component IDs do not reconcile across source/aligned reports")
    # Reconcile raw source geometry extents with the aligned report's AABBs.
    aabb_reconciliation = []
    for model in obstacle_models:
        lo, hi = model["bounds_mm"]
        aligned = aligned_aabbs[model["id"]]
        calculated = [lo[0] / 1000.0, hi[0] / 1000.0, lo[1] / 1000.0, hi[1] / 1000.0, lo[2] / 1000.0, hi[2] / 1000.0]
        residual = max(abs(calculated[i] - float(aligned[i])) for i in range(6))
        aabb_reconciliation.append({"component": model["id"], "max_residual_m": round(residual, 9)})
    if max(row["max_residual_m"] for row in aabb_reconciliation) > 0.002:
        raise ValueError("underbody source shapes and aligned project AABBs differ by more than 2mm")

    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    bpy.context.scene.frame_set(51)
    bpy.context.view_layer.update()

    categories = dict(COLLECTION_CATEGORIES)
    for collection in bpy.data.collections:
        if "Mecanum X pattern" in collection.name:
            categories[collection.name] = "mecanum_drive"
        elif "drive shaft continuity" in collection.name:
            categories[collection.name] = "drive_transmission"
    robot_objects: dict[str, tuple[bpy.types.Object, str]] = {}
    for collection_name, category in categories.items():
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            raise KeyError(f"missing expected robot collection {collection_name}")
        for obj in collection.objects:
            if obj.type == "MESH":
                if obj.name in robot_objects and robot_objects[obj.name][0] != obj:
                    raise ValueError(f"duplicate robot object name {obj.name}")
                robot_objects[obj.name] = (obj, category)
    if len(robot_objects) != 508:
        raise ValueError(f"expected 508 active robot meshes in the scoped collections; found {len(robot_objects)}")

    objects_by_category: dict[str, list[dict[str, Any]]] = defaultdict(list)
    all_pair_rows = []
    broadphase_aabb_overlap_count = 0
    aabb_overlap_candidate_rows = []
    nonpositive_screen_rows = []
    minimum_by_category: dict[str, dict[str, Any]] = {}
    for name, (obj, category) in robot_objects.items():
        robot_bounds = bounds(obj, candidate_transform)
        for obstacle in obstacle_models:
            obstacle_bounds = obstacle["bounds_mm"]
            broad_overlap = aabb_overlap(robot_bounds, obstacle_bounds)
            if broad_overlap:
                broadphase_aabb_overlap_count += 1
            if obstacle["shape"] == "tube":
                distances = [
                    segment_to_object_obb_distance_mm(a, b, obj, candidate_transform) - obstacle["radius_mm"]
                    for a, b in zip(obstacle["centreline_vehicle_m"], obstacle["centreline_vehicle_m"][1:])
                ]
                screen_gap = min(distances)
            elif obstacle["shape"] == "box":
                screen_gap = obb_to_axis_aligned_box_sat_gap_mm(obj, obstacle_bounds, candidate_transform)
            else:
                screen_gap = aabb_gap(robot_bounds, obstacle_bounds)

            row = {
                "category": category,
                "part": name,
                "underbody_component": obstacle["id"],
                "obstacle_shape": obstacle["shape"],
                "screen_gap_lower_bound_mm": round(screen_gap, 6),
                "robot_aabb_overlap_with_component_aabb": broad_overlap,
                "method": obstacle["method"],
                "component_geometry_status": obstacle["source_geometry_status"],
            }
            all_pair_rows.append(row)
            if broad_overlap:
                aabb_overlap_candidate_rows.append(row)
            current = minimum_by_category.get(category)
            if current is None or screen_gap < current["screen_gap_lower_bound_mm"]:
                minimum_by_category[category] = {
                    "screen_gap_lower_bound_mm": screen_gap,
                    "part": name,
                    "underbody_component": obstacle["id"],
                    "method": obstacle["method"],
                }
            if screen_gap <= 0.0:
                nonpositive_screen_rows.append(row)

    all_pair_rows.sort(key=lambda item: item["screen_gap_lower_bound_mm"])
    category_counts = Counter(category for _, category in robot_objects.values())
    obstacle_shape_counts = Counter(model["shape"] for model in obstacle_models)
    minimum_overall = all_pair_rows[0]
    closest_pairs = all_pair_rows[:60]
    pair_count = len(robot_objects) * len(obstacle_models)

    checks = {
        "arm_reach_scene_hash_matches_builder_report": scene_hash == build_report["output_scene_sha256"],
        "candidate_base_frame_report_passes": bool(base_frames["all_checks_passed"]),
        "candidate_transform_is_proper_rotation": abs(float(candidate_transform.to_3x3().determinant()) - 1.0) <= 1e-8,
        "underbody_alignment_report_passes": bool(underbody_alignment["all_checks_passed"]),
        "all_25_underbody_components_reconcile_with_aligned_aabbs_within_2mm": max(row["max_residual_m"] for row in aabb_reconciliation) <= 0.002,
        "all_expected_active_robot_meshes_found": len(robot_objects) == 508,
        "all_508_robot_meshes_screened_against_all_25_underbody_components": pair_count == 12700,
        "all_aabb_broadphase_candidates_have_positive_refined_proxy_clearance": (
            len(aabb_overlap_candidate_rows) == broadphase_aabb_overlap_count
            and all(row["screen_gap_lower_bound_mm"] > 0.0 for row in aabb_overlap_candidate_rows)
        ),
        "no_nonpositive_refined_proxy_screen_gap_detected": len(nonpositive_screen_rows) == 0,
    }
    return {
        "schema_version": "1.0",
        "status": "STATIC_DEPLOYED_POSE_UNDERBODY_PROXY_SCREEN_PASSES_CANDIDATE_FRAME_NOT_INSERTION_VALIDATION" if all(checks.values()) else "STATIC_DEPLOYED_POSE_UNDERBODY_PROXY_SCREEN_REQUIRES_REFINEMENT",
        "scope": "Read-only screen of every active mesh in the two-platform V2 CAD study against the 25 underbody component proxies, applying the recovered common Rz(pi) candidate transform for comparison with the aligned vehicle reference.",
        "source_files": {
            "robot_scene": {"path": rel(scene_path), "sha256": scene_hash},
            "robot_build_report": {"path": rel(build_report_path), "sha256": sha256(build_report_path)},
            "candidate_base_frames": {"path": rel(base_frames_path), "sha256": sha256(base_frames_path)},
            "underbody_component_report": {"path": rel(underbody_path), "sha256": sha256(underbody_path)},
            "underbody_aligned_report": {"path": rel(underbody_alignment_path), "sha256": sha256(underbody_alignment_path)},
        },
        "candidate_platform_mapping": {
            "description": mapping["description"],
            "homogeneous_matrix": mapping["homogeneous_matrix"],
            "scope": "Applied to temporary world-space bounding/OBB queries only; source robot scene is not transformed or saved.",
            "platform_base_poses": [
                {"station": item["station"], "candidate_origin_mm": item["candidate_vehicle_base_frame"]["origin_mm"],
                 "yaw_rad": item["candidate_vehicle_base_frame"]["orientation_yaw_rad"]}
                for item in base_frames["platforms"]
            ],
        },
        "pose": {
            "source_pose": build_report["pose"],
            "scene_frame": 51,
            "robot_base_motion": "not animated in this scene",
            "arm_motion": "static deployed geometry study; no continuous insertion/deployment path tested here",
        },
        "underbody_proxy_inventory": {
            "component_count": len(obstacle_models),
            "shape_counts": dict(obstacle_shape_counts),
            "source_geometry_status_counts": dict(Counter(model["source_geometry_status"] for model in obstacle_models)),
            "oem_fitment_status_counts": dict(Counter(model["oem_fitment_status"] for model in obstacle_models)),
            "aabb_reconciliation_max_residual_m": max(row["max_residual_m"] for row in aabb_reconciliation),
        },
        "robot_inventory": {
            "mesh_count": len(robot_objects),
            "mesh_count_by_category": dict(sorted(category_counts.items())),
            "categories": {
                "base_chassis": "16 actual base CAD meshes, eight per platform",
                "mecanum_drive": "168 meshes across eight four-wheel drive assemblies",
                "drive_transmission": "40 meshes across eight drivetrain continuity proxies",
                "rails_and_axle_guides": "28 side-rail and axle-guide packaging meshes",
                "raised_arm_path": "32 meshes in the eight raised arm paths",
                "pivot_elevator": "80 pivot elevator and guide carriage meshes",
                "yaw_root_hardware": "88 yaw-bearing cartridge and spindle meshes",
                "root_adapters": "8 root adapter pad meshes",
                "deployed_reach_contact": "48 deployed telescopic reach and contact meshes",
            },
        },
        "method": {
            "pair_count": pair_count,
            "broadphase": "Axis-aligned bounding boxes for every active robot mesh and each of the 25 aligned underbody component extents. Overlapping AABBs are retained as candidates and refined by the component-shape method below.",
            "tube_refinement": "Minimum centreline-segment to transformed robot-object OBB distance minus the assumed tube radius; this is a conservative lower bound to the modeled tube envelope.",
            "box_refinement": "Separating-axis screen between the transformed robot-object OBB and the aligned axis-aligned box; not a mesh Boolean intersection.",
            "ellipsoid_refinement": "AABB-to-ellipsoid bounding-envelope distance; conservative lower bound only.",
            "units": "All reported distances in millimetres; source Blender scene coordinates in metres.",
        },
        "summary": {
            "robot_underbody_pair_count": pair_count,
            "robot_object_aabb_component_aabb_overlap_count": broadphase_aabb_overlap_count,
            "aabb_broadphase_overlap_candidates": aabb_overlap_candidate_rows,
            "all_aabb_broadphase_candidates_refined_to_positive_gap": (
                all(row["screen_gap_lower_bound_mm"] > 0.0 for row in aabb_overlap_candidate_rows)
            ),
            "nonpositive_refined_proxy_screen_gap_count": len(nonpositive_screen_rows),
            "minimum_proxy_screen_gap_mm": round(minimum_overall["screen_gap_lower_bound_mm"], 6),
            "minimum_proxy_screen_gap_pair": minimum_overall,
            "minimum_proxy_screen_gap_by_robot_category": {
                key: {**value, "screen_gap_lower_bound_mm": round(value["screen_gap_lower_bound_mm"], 6)}
                for key, value in sorted(minimum_by_category.items())
            },
            "closest_pairs": closest_pairs,
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "engineering_release": {
            "status": "NOT_RELEASED",
            "static_deployed_pose_against_underbody_proxy": "SCREENED_ONLY",
            "continuous_surface_clearance": "NOT_PROVED_BY_COMPONENT_ENVELOPES_AND_OBJECT_OBBS",
            "insertion_corridor_and_swept_volume": "NOT_VALIDATED",
            "dynamic_suspension_or_floor_variation": "NOT_VALIDATED",
            "loaded_contact_or_vehicle_lifting": "NOT_AUTHORIZED",
            "manufacturing_release": "NOT_AUTHORIZED",
        },
        "engineering_status": {
            "P0-02": "PARTIAL",
            "ROB-01": "PARTIAL",
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
            "VEH-04": "BLOCKED",
            "INT-02": "PARTIAL",
        },
        "limitations": [
            "The underbody positions, sections and heights remain assumed proxies; several exact vehicle trim/plant/emissions fitments are unresolved.",
            "The 25 underbody components are not OEM CAD or surveyed installed surfaces; zero overlap is only against their current modeled envelopes.",
            "Robot meshes are also study geometry in one static deployed configuration; no full arm deployment/retraction/stowage or platform insertion trajectory is tested.",
            "Tube screens use centreline-to-object OBB distance minus assumed tube radius; box screens use OBB SAT; ellipsoid screens use AABB envelopes. Positive bounds do not prove real installed clearance or tolerances.",
            "No floor unevenness, suspension travel, vehicle load, tire deformation, elastic deflection, measurement uncertainty or tolerance stack is included.",
            "The candidate Rz(pi) base placement is inferred from CAD frame reconciliation; it is not a physical survey or approved robot mounting pose.",
            "P0-02 remains PARTIAL; ROB-02, MOB-01 and VEH-04 remain BLOCKED; INT-02 remains PARTIAL.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, default=DEFAULT_SCENE)
    parser.add_argument("--build-report", type=Path, default=DEFAULT_BUILD_REPORT)
    parser.add_argument("--base-frames", type=Path, default=DEFAULT_BASE_FRAMES)
    parser.add_argument("--underbody", type=Path, default=DEFAULT_UNDERBODY)
    parser.add_argument("--underbody-alignment", type=Path, default=DEFAULT_UNDERBODY_ALIGNMENT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    report = audit(args.scene, args.build_report, args.base_frames, args.underbody, args.underbody_alignment)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    summary = {
        "output": str(args.output),
        "robot_mesh_count": report["robot_inventory"]["mesh_count"],
        "underbody_component_count": report["underbody_proxy_inventory"]["component_count"],
        "pair_count": report["summary"]["robot_underbody_pair_count"],
        "aabb_overlap_count": report["summary"]["robot_object_aabb_component_aabb_overlap_count"],
        "aabb_overlap_candidates_refined_clear": report["summary"]["all_aabb_broadphase_candidates_refined_to_positive_gap"],
        "nonpositive_refined_gap_count": report["summary"]["nonpositive_refined_proxy_screen_gap_count"],
        "minimum_proxy_screen_gap_mm": report["summary"]["minimum_proxy_screen_gap_mm"],
        "minimum_proxy_screen_gap_pair": report["summary"]["minimum_proxy_screen_gap_pair"],
        "checks": report["checks"],
        "all_checks_passed": report["all_checks_passed"],
    }
    print(json.dumps(summary, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
