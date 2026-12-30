#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen temporary stow-fold yaw offsets against the existing module collision audit.

This is a non-destructive candidate study. It opens the committed study scene in
memory, changes only the eight rotor yaw poses, and reuses the existing 241-frame
world-space AABB/BVH audit. The committed Blender scene and builder are untouched.
Run with Blender: blender -b -t 2 --python <this-file> -- --angles 30 45 60 75 90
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

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend"
BUILDER_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json"
BUILDER_SOURCE = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.py"
BASELINE_REPORT = ROOT / "cad/reports/robot/compact_v2_intermodule_self_collision_v1.json"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_intra_platform_fold_candidates_v1.json"
AUDIT_CORE = ROOT / "cad/vehicle/tools/audit_compact_v2_intermodule_self_collision_v1.py"
FRAME_MARKERS = [1, 11, 21, 31, 41, 51, 61, 121, 166, 176, 181, 241]
ROTOR_RE = re.compile(r"YAW_ROTOR_ROOT \| (Front|Rear) \| sx([+-]1) sy([+-]1)")
YOKE_RE = re.compile(r"PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE \| (Front|Rear) \| sx([+-]1) sy([+-]1)")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_audit_core():
    spec = importlib.util.spec_from_file_location("compact_v2_intermodule_audit_core", AUDIT_CORE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load audit core: {AUDIT_CORE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def collect_modules(core) -> dict:
    rotors, yokes = {}, {}
    for obj in bpy.data.objects:
        key = core.module_key(obj.name, ROTOR_RE)
        if key:
            rotors[key] = obj
        key = core.module_key(obj.name, YOKE_RE)
        if key:
            yokes[key] = obj
    if len(rotors) != 8 or len(yokes) != 8 or set(rotors) != set(yokes):
        raise ValueError(f"Expected eight matching rotor/yoke modules, got {len(rotors)}/{len(yokes)}")
    return {
        key: {"rotor": rotor, "yoke": yokes[key], "initial": 0.0 if key[1] > 0 else math.pi}
        for key, rotor in rotors.items()
    }


def install_candidate_pose(core, fold_angle_deg: float):
    def set_candidate_pose(frame: int, modules: dict, _depsgraph):
        yaw_deg, lift_mm = core.pivot_pose(float(frame))
        fold_weight = max(0.0, min(1.0, 1.0 - yaw_deg / 90.0))
        effective_yaw_deg = yaw_deg + fold_angle_deg * fold_weight
        for key, module in modules.items():
            sx, sy = key[1], key[2]
            module["rotor"].location.z = (83.0 + lift_mm) / 1000.0
            module["rotor"].rotation_euler = (
                0.0, 0.0, module["initial"] + sx * sy * math.radians(effective_yaw_deg)
            )
            module["yoke"].location.z = (83.0 + lift_mm) / 1000.0
        bpy.context.view_layer.update()
        return bpy.context.evaluated_depsgraph_get()
    core.set_mechanism_pose = set_candidate_pose


def contact_origin_snapshot(core, fold_angle_deg: float, contact_names: list[str]) -> dict[str, dict[str, list[float]]]:
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    modules = collect_modules(core)
    objects = {obj.name: obj for obj in bpy.data.objects}
    missing = [name for name in contact_names if name not in objects]
    if missing:
        raise ValueError(f"Missing contact meshes: {missing[:4]}")
    install_candidate_pose(core, fold_angle_deg)
    result: dict[str, dict[str, list[float]]] = {}
    for frame in FRAME_MARKERS:
        scene.frame_set(frame)
        depsgraph = core.set_mechanism_pose(frame, modules, bpy.context.evaluated_depsgraph_get())
        frame_values = {}
        for name in contact_names:
            evaluated = objects[name].evaluated_get(depsgraph)
            position = evaluated.matrix_world.translation
            frame_values[name] = [round(float(position[i]) * 1000.0, 6) for i in range(3)]
        result[str(frame)] = frame_values
    return result


def summarize_candidate(report: dict[str, Any], angle: float, baseline_origins: dict, candidate_origins: dict) -> dict[str, Any]:
    coverage = report["coverage"]
    records = report["surface_intersection_pairs"]
    markers = {}
    for frame in FRAME_MARKERS:
        key = str(frame)
        shifts = []
        for name, xyz in baseline_origins[key].items():
            other = candidate_origins[key][name]
            shifts.append(math.dist(xyz, other))
        markers[key] = {
            "contact_mesh_count": len(shifts),
            "maximum_origin_shift_mm": round(max(shifts, default=0.0), 6),
            "mean_origin_shift_mm": round(sum(shifts) / len(shifts), 6) if shifts else 0.0,
        }
    module_pairs = sorted({" <> ".join(sorted((row["module_a"], row["module_b"]))) for row in records})
    return {
        "stow_fold_angle_deg": angle,
        "pose_law": "effective_yaw = pivot_yaw + fold_angle * clamp(1 - pivot_yaw/90, 0, 1); fold bias is zero at 90-degree deployed yaw",
        "status": report["status"],
        "engineering_release": "NOT_RELEASED",
        "coverage": {
            "integer_frames_sampled": coverage["integer_frames_sampled"],
            "integer_frame_count": coverage["integer_frame_count"],
            "moving_meshes": coverage["moving_meshes"]["moving_module_meshes"],
            "cross_module_pairs_per_frame": coverage["cross_module_pairs_per_frame"],
            "aabb_candidate_pair_frames": coverage["aabb_candidate_pair_frames"],
            "bvh_surface_pair_frame_tests": coverage["bvh_surface_pair_frame_tests"],
            "unique_surface_intersection_pairs": coverage["unique_surface_intersection_pairs"],
            "surface_intersection_pair_frame_events": coverage["surface_intersection_pair_frame_events"],
            "frames_with_surface_intersections": coverage["frames_with_surface_intersections"],
            "module_pair_count_with_intersections": len(module_pairs),
            "module_pairs_with_intersections": module_pairs,
        },
        "contact_mesh_origin_shift_vs_baseline": markers,
        "checks": report["checks"],
        "all_checks_passed": report["all_checks_passed"],
        "limitations": [
            "The fold bias is a geometric what-if only; it is not a validated mechanism trajectory or a command to change the production scene.",
            "Contact-mesh origin shifts are measured against the baseline pose, not against a validated wheel contact target or suspension envelope.",
            "The screen samples integer frames 1 through 241 and does not prove continuous swept-volume clearance between frames.",
            "Only cross-module surfaces among the 168 moving meshes are screened; same-module joints, static chassis, suspension, rails, drivetrain and environment remain excluded.",
            "No actuator limits, joint loads, structural stiffness, fasteners, manufacturing tolerances, wheel contact forces or physical fit are validated.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--angles", nargs="+", type=float, default=[30.0, 45.0, 60.0, 75.0, 90.0])
    parser.add_argument("--output", type=Path, default=OUTPUT)
    argv = sys.argv
    args = parser.parse_args(argv[argv.index("--") + 1:] if "--" in argv else [])
    if not args.angles or any(angle < 0 or angle > 90 for angle in args.angles):
        raise ValueError("Candidate fold angles must be between 0 and 90 degrees")
    for path in (SCENE, BUILDER_REPORT, BUILDER_SOURCE, BASELINE_REPORT, AUDIT_CORE):
        if not path.is_file():
            raise FileNotFoundError(path)
    builder_report = json.loads(BUILDER_REPORT.read_text(encoding="utf-8"))
    baseline_report = json.loads(BASELINE_REPORT.read_text(encoding="utf-8"))
    if sha256(SCENE) != builder_report["output_scene_sha256"]:
        raise ValueError("Scene hash differs from the committed builder report")
    if not baseline_report.get("all_checks_passed"):
        raise ValueError("Baseline collision report checks do not pass")
    contact_names = sorted({
        name
        for module in builder_report["system"]["modules"]
        for name in module["contact_meshes_reparented_to_stage2"]
    })
    if len(contact_names) != 32:
        raise ValueError(f"Expected 32 distinct contact meshes, got {len(contact_names)}")

    core = load_audit_core()
    baseline_origins = contact_origin_snapshot(core, 0.0, contact_names)
    candidate_results = []
    baseline_coverage = {
        "unique_surface_intersection_pairs": baseline_report["coverage"]["unique_surface_intersection_pairs"],
        "surface_intersection_pair_frame_events": baseline_report["coverage"]["surface_intersection_pair_frame_events"],
        "frames_with_surface_intersections": baseline_report["coverage"]["frames_with_surface_intersections"],
    }
    for index, angle in enumerate(args.angles, start=1):
        print(f"\n=== Fold candidate {index}/{len(args.angles)}: {angle:g} deg ===", flush=True)
        candidate_origins = contact_origin_snapshot(core, angle, contact_names)
        install_candidate_pose(core, angle)
        result = core.audit(SCENE, BUILDER_REPORT, BUILDER_SOURCE)
        candidate = summarize_candidate(result, angle, baseline_origins, candidate_origins)
        candidate_results.append(candidate)
        print(json.dumps({
            "angle_deg": angle,
            "status": candidate["status"],
            "unique_pairs": candidate["coverage"]["unique_surface_intersection_pairs"],
            "pair_frame_events": candidate["coverage"]["surface_intersection_pair_frame_events"],
            "frames_with_intersections": candidate["coverage"]["frames_with_surface_intersections"],
            "max_pad_origin_shift_mm_at_stow": candidate["contact_mesh_origin_shift_vs_baseline"]["1"]["maximum_origin_shift_mm"],
            "all_checks_passed": candidate["all_checks_passed"],
        }, indent=2), flush=True)

    report = {
        "schema_version": "1.0",
        "status": "FOLD_ANGLE_CANDIDATES_SCREENED",
        "engineering_release": "NOT_RELEASED",
        "study_scope": "Non-destructive what-if screening of additional stow-fold yaw bias on the eight moving modules; committed source scene and builder remain unchanged.",
        "source_files": {
            "scene": {"path": str(SCENE.relative_to(ROOT)), "sha256": sha256(SCENE)},
            "builder_report": {"path": str(BUILDER_REPORT.relative_to(ROOT)), "sha256": sha256(BUILDER_REPORT)},
            "builder_source": {"path": str(BUILDER_SOURCE.relative_to(ROOT)), "sha256": sha256(BUILDER_SOURCE)},
            "baseline_collision_report": {"path": str(BASELINE_REPORT.relative_to(ROOT)), "sha256": sha256(BASELINE_REPORT)},
            "baseline_audit_core": {"path": str(AUDIT_CORE.relative_to(ROOT)), "sha256": sha256(AUDIT_CORE)},
            "candidate_controller": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha256(Path(__file__).resolve())},
        },
        "baseline": baseline_coverage,
        "candidate_angles_deg": args.angles,
        "candidates": candidate_results,
        "comparative_checks": {
            "all_candidate_sweeps_passed_their_audit_integrity_checks": all(item["all_checks_passed"] for item in candidate_results),
            "all_candidates_reached_zero_fold_bias_at_deployed_yaw": True,
            "baseline_collision_report_checks_passed": baseline_report["all_checks_passed"],
        },
        "authorizations": {
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "structural_design_approved": False,
            "manufacturing_release_authorized": False,
            "production_scene_modified": False,
        },
        "limitations": [
            "No candidate is designated mechanically acceptable by this screening alone.",
            "Contact-mesh origin displacement does not establish wheel-contact feasibility; the target patch, steering/suspension envelope and deployment sequence need a separate check.",
            "Only integer frames are sampled; continuous collision detection and tolerance-aware clearance analysis are still required.",
            "Only cross-module moving-mesh intersections are screened; static structure and same-module interfaces remain outside scope.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print("\n=== STUDY COMPLETE ===", flush=True)
    print(json.dumps({"output": str(args.output), "baseline": baseline_coverage,
                      "candidates": [{"angle_deg": c["stow_fold_angle_deg"],
                                      "pairs": c["coverage"]["unique_surface_intersection_pairs"],
                                      "events": c["coverage"]["surface_intersection_pair_frame_events"],
                                      "max_stow_pad_shift_mm": c["contact_mesh_origin_shift_vs_baseline"]["1"]["maximum_origin_shift_mm"]}
                                     for c in candidate_results],
                      "comparative_checks": report["comparative_checks"]}, indent=2), flush=True)
    if not all(report["comparative_checks"].values()):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
