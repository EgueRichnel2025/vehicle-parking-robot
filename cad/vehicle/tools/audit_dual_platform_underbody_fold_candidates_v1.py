#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the V3 continuous underbody screen with temporary stow-fold yaw candidates.

The original V3 auditor is imported unchanged. Its pivot pose function is
wrapped in memory to add a temporary stow-fold yaw bias; a persistent Blender
frame handler applies the same incremental rotation to the 24 independently
animated raised-path meshes around their per-module pivot datum. Rotor children
(including both telescope stages and the 32 contact-shoe meshes) inherit the
candidate yaw through the existing rotor root. No committed .blend, builder,
or source motion law is edited.

Run with Blender:
  blender -b -t 2 --python <this-file> -- --angles 30 45 75 90
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
CORE = ROOT / "cad/vehicle/tools/audit_dual_platform_underbody_contact_follow_sweep_v3.py"
INTRA_REPORT = ROOT / "cad/reports/robot/compact_v2_intra_platform_fold_candidates_v1.json"
OUTPUT_DIR = ROOT / "cad/reports/vehicle"
AGGREGATE = OUTPUT_DIR / "compact_v2_static_obstacle_fold_candidates_v1.json"
PATH_RE = re.compile(r"^(Front|Rear)_Arm_([+-]?1)_([+-]?1)_RAISED_PATH_(pad|slide|tip_drop_carriage)$")
ANGLES_DEFAULT = [30.0, 45.0, 75.0, 90.0]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_core():
    spec = importlib.util.spec_from_file_location("dual_platform_underbody_v3_core", CORE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import the V3 underbody auditor: {CORE}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def make_candidate_pose(base_pivot_pose, fold_angle_deg: float):
    def candidate_pivot_pose(frame: float):
        base_yaw_deg, lift_mm = base_pivot_pose(frame)
        weight = max(0.0, min(1.0, 1.0 - base_yaw_deg / 90.0))
        return base_yaw_deg + fold_angle_deg * weight, lift_mm
    return candidate_pivot_pose


def register_path_fold_handler(core, base_pivot_pose, fold_angle_deg: float):
    state: dict[str, Any] = {"last_frame": None, "transformed_meshes": 0, "callbacks": 0}

    @persistent
    def apply_candidate_to_independent_path_meshes(scene, _depsgraph=None):
        frame = float(scene.frame_current) + float(scene.frame_subframe)
        base_yaw_deg, _lift_mm = base_pivot_pose(frame)
        weight = max(0.0, min(1.0, 1.0 - base_yaw_deg / 90.0))
        transformed = 0
        for obj in bpy.data.objects:
            match = PATH_RE.match(obj.name)
            if not match or obj.type != "MESH":
                continue
            side, sx_text, sy_text, _part = match.groups()
            sx, sy = int(sx_text), int(sy_text)
            pivot_name = f"{side}_Arm_{sx}_{sy}_RAISED_PATH_pivot_lift_datum"
            pivot = bpy.data.objects.get(pivot_name)
            if pivot is None:
                raise KeyError(f"Missing pivot datum for {obj.name}: {pivot_name}")
            signed_delta = sx * sy * math.radians(fold_angle_deg * weight)
            if abs(signed_delta) <= 1e-12:
                transformed += 1
                continue
            center = pivot.matrix_world.translation.copy()
            to_origin = Matrix.Translation(center)
            from_origin = Matrix.Translation(-center)
            rotation = Matrix.Rotation(signed_delta, 4, "Z")
            obj.matrix_world = to_origin @ rotation @ from_origin @ obj.matrix_world
            transformed += 1
        state["last_frame"] = frame
        state["transformed_meshes"] = transformed
        state["callbacks"] += 1
        if transformed != 24:
            raise RuntimeError(f"Expected to transform 24 independent raised-path meshes, got {transformed}")

    handlers = bpy.app.handlers.frame_change_post
    for handler in list(handlers):
        if getattr(handler, "__name__", "") == "apply_candidate_to_independent_path_meshes":
            handlers.remove(handler)
    handlers.append(apply_candidate_to_independent_path_meshes)
    core.pivot_pose = make_candidate_pose(base_pivot_pose, fold_angle_deg)
    return state, apply_candidate_to_independent_path_meshes


def summarize(report: dict[str, Any], angle: float, state: dict[str, Any], report_path: Path) -> dict[str, Any]:
    summary = report["summary"]
    return {
        "fold_angle_deg": angle,
        "report_path": str(report_path.relative_to(ROOT)),
        "status": report["status"],
        "clearance_screen_passes": report["clearance_screen_passes"],
        "all_checks_passed": report["all_checks_passed"],
        "underbody_component_count": report["underbody_inventory"]["component_count"],
        "robot_mesh_count": report["robot_inventory"]["mesh_count"],
        "independent_path_mesh_count": report["robot_inventory"]["independently_animated_raised_path_meshes"],
        "contact_shoe_stage2_parented_count": report["contact_shoe_follow"]["stage2_parented_mesh_count"],
        "engineering_release_status": report["engineering_release"].get("status"),
        "candidate_path_mesh_count_per_frame_callback": state["transformed_meshes"],
        "frame_handler_callback_count": state["callbacks"],
        "unique_robot_underbody_pairs": summary["unique_robot_underbody_pairs"],
        "insertion_phase_pair_evaluations": summary["insertion_phase_pair_evaluations"],
        "deployment_interval_pair_evaluations": summary["deployment_interval_pair_evaluations"],
        "deployment_intervals": summary["deployment_intervals"],
        "unresolved_nonpositive_pair_count": summary["unresolved_nonpositive_pair_count"],
        "minimum_swept_clearance_lower_bound_mm": summary["minimum_swept_clearance_lower_bound_mm"],
        "minimum_pair": summary["minimum_pair"],
        "minimum_by_robot_category": summary["minimum_by_robot_category"],
        "exact_mesh_bvh_total_refinements": summary["exact_mesh_bvh_total_refinements"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--angles", nargs="+", type=float, default=ANGLES_DEFAULT)
    parser.add_argument("--output", type=Path, default=AGGREGATE)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    if not args.angles or any(not math.isfinite(a) or a < 0.0 or a > 90.0 for a in args.angles):
        raise ValueError("Fold angles must be finite values from 0 to 90 degrees")
    if not CORE.is_file() or not INTRA_REPORT.is_file():
        raise FileNotFoundError("Required baseline auditor or fold-candidate report is missing")
    intra = json.loads(INTRA_REPORT.read_text(encoding="utf-8"))
    allowed = set(intra["candidate_angles_deg"])
    intra_by_angle = {row["stow_fold_angle_deg"]: row for row in intra["candidates"]}
    if any(a not in allowed for a in args.angles):
        raise ValueError(f"Requested angles must be in the already screened family: {sorted(allowed)}")

    core = load_core()
    base_pivot_pose = core.pivot_pose
    baseline_report = json.loads((OUTPUT_DIR / "dual_platform_underbody_contact_follow_sweep_v3.json").read_text(encoding="utf-8"))
    candidate_summaries = []
    for index, angle in enumerate(args.angles, start=1):
        print(f"\n=== Static-obstacle candidate {index}/{len(args.angles)}: {angle:g} deg ===", flush=True)
        state, handler = register_path_fold_handler(core, base_pivot_pose, angle)
        report = core.audit()
        bpy.app.handlers.frame_change_post.remove(handler)
        report["fold_candidate"] = {
            "angle_deg": angle,
            "pose_law": "effective_yaw = pivot_yaw + sx*sy*fold_angle*clamp(1 - pivot_yaw/90, 0, 1)",
            "independent_raised_path_meshes_rotated_about_matching_pivot_datum": 24,
            "frame_handler_callbacks": state["callbacks"],
            "last_callback_mesh_count": state["transformed_meshes"],
            "source_motion_law_preserved": True,
            "source_blend_modified": False,
            "builder_source_modified": False,
        }
        report["engineering_release"] = dict(report.get("engineering_release", {}))
        report["engineering_release"]["candidate_pose_status"] = "WHAT_IF_SCREEN_ONLY_NOT_RELEASED"
        report["engineering_release"]["static_obstacle_candidate_validated"] = False
        report["authorizations"] = {
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "structural_design_approved": False,
            "manufacturing_release_authorized": False,
        }
        report["candidate_controller_source"] = {
            "path": str(Path(__file__).resolve().relative_to(ROOT)),
            "sha256": sha256(Path(__file__).resolve()),
        }
        angle_label = f"{int(angle):02d}deg" if float(angle).is_integer() else f"{angle:g}deg"
        report_path = OUTPUT_DIR / f"dual_platform_underbody_fold_candidate_{angle_label}_v1.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        summary = summarize(report, angle, state, report_path)
        previous = intra_by_angle[angle]
        summary["intermodule_unique_intersection_pairs"] = previous["coverage"]["unique_surface_intersection_pairs"]
        summary["intermodule_pair_frame_events"] = previous["coverage"]["surface_intersection_pair_frame_events"]
        summary["contact_pad_origin_max_shift_stowed_mm"] = previous["contact_mesh_origin_shift_vs_baseline"]["1"]["maximum_origin_shift_mm"]
        candidate_summaries.append(summary)
        print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)

    aggregate = {
        "schema_version": "1.0",
        "status": "STATIC_OBSTACLE_FOLD_CANDIDATES_SCREENED",
        "engineering_release": "NOT_RELEASED",
        "scope": "Existing V3 conservative interval underbody screen replayed with additional stow-fold yaw bias; each candidate rotates all 24 independent raised-path meshes around the matching pivot datum while the rotor descendants inherit the same signed yaw increment.",
        "candidate_angles_deg": args.angles,
        "baseline": {
            "source_report": "cad/reports/vehicle/dual_platform_underbody_contact_follow_sweep_v3.json",
            "status": baseline_report["status"],
            "clearance_screen_passes": baseline_report["clearance_screen_passes"],
            "minimum_swept_clearance_lower_bound_mm": baseline_report["summary"]["minimum_swept_clearance_lower_bound_mm"],
            "unresolved_nonpositive_pair_count": baseline_report["summary"]["unresolved_nonpositive_pair_count"],
        },
        "source_files": {
            "underbody_auditor_v3": {"path": str(CORE.relative_to(ROOT)), "sha256": sha256(CORE)},
            "intra_platform_fold_candidates": {"path": str(INTRA_REPORT.relative_to(ROOT)), "sha256": sha256(INTRA_REPORT)},
            "controller": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha256(Path(__file__).resolve())},
        },
        "candidates": candidate_summaries,
        "checks": {
            "all_requested_angles_belong_to_previous_fold_candidate_screen": all(a in allowed for a in args.angles),
            "every_candidate_report_contains_all_v3_checks": all(item["all_checks_passed"] for item in candidate_summaries),
            "all_24_independent_raised_path_meshes_transformed_each_frame": all(item["candidate_path_mesh_count_per_frame_callback"] == 24 and item["frame_handler_callback_count"] > 0 for item in candidate_summaries),
            "all_32_contact_shoe_meshes_remain_stage2_parented": all(item["contact_shoe_stage2_parented_count"] == 32 for item in candidate_summaries),
            "all_candidates_preserve_not_released_status": all(item["engineering_release_status"] == "NOT_RELEASED" for item in candidate_summaries),
        },
        "authorizations": {
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "structural_design_approved": False,
            "manufacturing_release_authorized": False,
            "production_scene_modified": False,
        },
        "limitations": [
            "The 25 underbody components are estimated proxies, not OEM CAD or a surveyed installed vehicle envelope.",
            "The V3 interval method uses conservative swept AABB bounds and exact mesh-to-tube BVH refinements for selected near-zero intervals; it is not a complete exact mesh-mesh swept-volume proof.",
            "The audit does not validate contact pressure, tyre deformation, pad placement on the wheel target, structural load transfer, bearings, fasteners, actuators or manufacturing tolerances.",
            "Only the candidate yaw law and its independent raised-path meshes are changed in memory; the scene and builder sources remain untouched.",
            "The previous inter-module BVH results remain a separate constraint; candidates with residual module-to-module intersections are not mechanically acceptable even if this underbody screen passes.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(aggregate, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print("\n=== STATIC-OBSTACLE SCREEN COMPLETE ===", flush=True)
    print(json.dumps({"output": str(args.output), "checks": aggregate["checks"],
                      "candidates": [{"angle_deg": row["fold_angle_deg"],
                                      "passes": row["clearance_screen_passes"],
                                      "unresolved": row["unresolved_nonpositive_pair_count"],
                                      "minimum_mm": row["minimum_swept_clearance_lower_bound_mm"],
                                      "report": row["report_path"]} for row in candidate_summaries]}, indent=2), flush=True)
    if not all(aggregate["checks"].values()):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
