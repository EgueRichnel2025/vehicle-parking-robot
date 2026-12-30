#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen an asymmetric per-module fold-yaw candidate on the compact V2 study.

The candidate uses a 75-degree fold bias on all eight modules, with a 90-degree
bias on three modules that remain involved in the uniform-75-degree collision
screen. The bias returns to zero at the 90-degree deployed rotor yaw, preserving
the registered V6 tyre-pad endpoint. This script changes only an in-memory
Blender scene and writes an audit report; it never saves the scene.

Run with Blender:
  blender -b -t 2 --python <this-file>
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
FOLD_REPORT = ROOT / "cad/reports/robot/compact_v2_intra_platform_fold_candidates_v1.json"
AUDIT_CORE = ROOT / "cad/vehicle/tools/audit_compact_v2_intermodule_self_collision_v1.py"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_asymmetric_fold_transition_v1.json"
FRAME_MARKERS = [1, 11, 21, 31, 41, 51, 61, 121, 166, 176, 181, 241]
ROTOR_RE = re.compile(r"YAW_ROTOR_ROOT \| (Front|Rear) \| sx([+-]1) sy([+-]1)")
YOKE_RE = re.compile(r"PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE \| (Front|Rear) \| sx([+-]1) sy([+-]1)")
MODULE_KEYS = [
    (axle, sx, sy)
    for axle in ("Front", "Rear")
    for sx in (-1, 1)
    for sy in (-1, 1)
]
BASE_FOLD_BIAS_DEG = 75.0
OVERRIDE_FOLD_BIAS_DEG = 90.0
OVERRIDE_MODULES = {
    ("Front", 1, 1),
    ("Rear", 1, 1),
    ("Rear", 1, -1),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def module_label(key: tuple[str, int, int]) -> str:
    return f"{key[0]}/sx{key[1]:+d}/sy{key[2]:+d}"


def fold_bias_map() -> dict[tuple[str, int, int], float]:
    return {
        key: OVERRIDE_FOLD_BIAS_DEG if key in OVERRIDE_MODULES else BASE_FOLD_BIAS_DEG
        for key in MODULE_KEYS
    }


def load_audit_core():
    spec = importlib.util.spec_from_file_location("compact_v2_inter_module_audit_core", AUDIT_CORE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load collision-audit core: {AUDIT_CORE}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def collect_modules(core) -> dict[tuple[str, int, int], dict[str, Any]]:
    rotors, yokes = {}, {}
    for obj in bpy.data.objects:
        key = core.module_key(obj.name, ROTOR_RE)
        if key:
            rotors[key] = obj
        key = core.module_key(obj.name, YOKE_RE)
        if key:
            yokes[key] = obj
    if len(rotors) != 8 or len(yokes) != 8 or set(rotors) != set(yokes):
        raise ValueError(f"Expected eight matching rotor/yoke roots, found {len(rotors)}/{len(yokes)}")
    return {
        key: {"rotor": rotor, "yoke": yokes[key], "initial": 0.0 if key[1] > 0 else math.pi}
        for key, rotor in rotors.items()
    }


def install_candidate_pose(core, biases: dict[tuple[str, int, int], float]) -> None:
    def set_pose(frame: int, modules: dict, _depsgraph):
        pivot_yaw_deg, lift_mm = core.pivot_pose(float(frame))
        fold_weight = max(0.0, min(1.0, 1.0 - pivot_yaw_deg / 90.0))
        for key, module in modules.items():
            sx, sy = key[1], key[2]
            effective_yaw_deg = pivot_yaw_deg + biases[key] * fold_weight
            module["rotor"].location.z = (83.0 + lift_mm) / 1000.0
            module["rotor"].rotation_euler = (
                0.0, 0.0, module["initial"] + sx * sy * math.radians(effective_yaw_deg)
            )
            module["yoke"].location.z = (83.0 + lift_mm) / 1000.0
        bpy.context.view_layer.update()
        return bpy.context.evaluated_depsgraph_get()

    core.set_mechanism_pose = set_pose


def contact_mesh_inventory(builder_report: dict) -> tuple[list[str], dict[str, str]]:
    names: list[str] = []
    owner_by_name: dict[str, str] = {}
    for row in builder_report["system"]["modules"]:
        label = module_label((row["robot"], int(row["sx"]), int(row["sy"])))
        for name in row["contact_meshes_reparented_to_stage2"]:
            if name in owner_by_name:
                raise ValueError(f"Contact mesh is assigned more than once: {name}")
            names.append(name)
            owner_by_name[name] = label
    if len(names) != 32 or len(set(names)) != 32:
        raise ValueError(f"Expected 32 unique V6 contact meshes, found {len(names)}")
    return sorted(names), owner_by_name


def contact_origin_snapshot(core, contact_names: list[str], biases: dict) -> dict[str, dict[str, list[float]]]:
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    modules = collect_modules(core)
    missing = [name for name in contact_names if bpy.data.objects.get(name) is None]
    if missing:
        raise ValueError(f"Missing V6 contact meshes: {missing[:5]}")
    install_candidate_pose(core, biases)
    snapshot: dict[str, dict[str, list[float]]] = {}
    for frame in FRAME_MARKERS:
        scene.frame_set(frame)
        depsgraph = core.set_mechanism_pose(frame, modules, bpy.context.evaluated_depsgraph_get())
        snapshot[str(frame)] = {}
        for name in contact_names:
            obj = bpy.data.objects[name].evaluated_get(depsgraph)
            position = obj.matrix_world.translation
            snapshot[str(frame)][name] = [round(float(position[i]) * 1000.0, 6) for i in range(3)]
    return snapshot


def shift_summary(
    baseline: dict[str, dict[str, list[float]]],
    candidate: dict[str, dict[str, list[float]]],
    owner_by_name: dict[str, str],
) -> tuple[dict[str, Any], dict[str, Any]]:
    by_frame: dict[str, Any] = {}
    for frame in map(str, FRAME_MARKERS):
        shifts = [
            {"name": name, "shift_mm": round(math.dist(base_xyz, candidate[frame][name]), 6)}
            for name, base_xyz in baseline[frame].items()
        ]
        values = [row["shift_mm"] for row in shifts]
        by_frame[frame] = {
            "contact_mesh_count": len(values),
            "maximum_origin_shift_mm": max(values, default=0.0),
            "mean_origin_shift_mm": round(sum(values) / len(values), 6) if values else 0.0,
        }
    stowed_rows = [
        {"name": name, "module": owner_by_name[name],
         "shift_mm": round(math.dist(baseline["1"][name], candidate["1"][name]), 6)}
        for name in sorted(baseline["1"])
    ]
    per_module: dict[str, list[float]] = {}
    for row in stowed_rows:
        per_module.setdefault(row["module"], []).append(row["shift_mm"])
    stowed_module_summary = {
        label: {
            "contact_mesh_count": len(values),
            "maximum_origin_shift_mm": max(values),
            "mean_origin_shift_mm": round(sum(values) / len(values), 6),
        }
        for label, values in sorted(per_module.items())
    }
    return by_frame, {
        "at_stow_frame_1": stowed_rows,
        "by_module_at_stow_frame_1": stowed_module_summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    argv = sys.argv
    args = parser.parse_args(argv[argv.index("--") + 1:] if "--" in argv else [])
    required = (SCENE, BUILDER_REPORT, BUILDER_SOURCE, BASELINE_REPORT, FOLD_REPORT, AUDIT_CORE)
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)
    builder_report = json.loads(BUILDER_REPORT.read_text(encoding="utf-8"))
    baseline_report = json.loads(BASELINE_REPORT.read_text(encoding="utf-8"))
    fold_report = json.loads(FOLD_REPORT.read_text(encoding="utf-8"))
    if sha256(SCENE) != builder_report.get("output_scene_sha256"):
        raise ValueError("Source scene hash differs from the committed builder report")
    if not baseline_report.get("all_checks_passed"):
        raise ValueError("Baseline collision report integrity checks do not pass")
    fold_by_angle = {float(row["stow_fold_angle_deg"]): row for row in fold_report["candidates"]}
    if 75.0 not in fold_by_angle or 90.0 not in fold_by_angle:
        raise ValueError("Expected 75-degree and 90-degree comparison candidates")
    if fold_by_angle[75.0]["coverage"]["unique_surface_intersection_pairs"] != 11:
        raise ValueError("The 75-degree reference no longer has the expected 11 residual pairs")
    if fold_by_angle[90.0]["coverage"]["unique_surface_intersection_pairs"] != 0:
        raise ValueError("The 90-degree reference no longer screens zero surface intersections")

    contact_names, owner_by_name = contact_mesh_inventory(builder_report)
    core = load_audit_core()
    source_scene_hash_before = sha256(SCENE)
    zero_bias = {key: 0.0 for key in MODULE_KEYS}
    biases = fold_bias_map()
    baseline_origins = contact_origin_snapshot(core, contact_names, zero_bias)
    candidate_origins = contact_origin_snapshot(core, contact_names, biases)
    displacement_by_frame, displacement_detail = shift_summary(
        baseline_origins, candidate_origins, owner_by_name
    )

    print("=== ASYMMETRIC FOLD-BIAS CONFIGURATION ===", flush=True)
    print(json.dumps({"base_bias_deg": BASE_FOLD_BIAS_DEG,
                      "override_bias_deg": OVERRIDE_FOLD_BIAS_DEG,
                      "override_modules": sorted(module_label(key) for key in OVERRIDE_MODULES)}, indent=2), flush=True)
    print("=== 241-FRAME INTERMODULE BVH AUDIT ===", flush=True)
    install_candidate_pose(core, biases)
    collision_result = core.audit(SCENE, BUILDER_REPORT, BUILDER_SOURCE)
    source_scene_hash_after = sha256(SCENE)

    coverage = collision_result["coverage"]
    checks = dict(collision_result["checks"])
    checks.update({
        "baseline_collision_report_integrity_passed": baseline_report["all_checks_passed"],
        "uniform_75_degree_reference_has_three_residual_module_pairs": len(
            fold_by_angle[75.0]["coverage"]["module_pairs_with_intersections"]
        ) == 3,
        "candidate_bias_map_covers_exactly_eight_modules": set(biases) == set(MODULE_KEYS),
        "deployed_frame_121_contact_mesh_origins_unchanged":
            displacement_by_frame["121"]["maximum_origin_shift_mm"] <= 1e-6,
        "every_aabb_candidate_received_a_bvh_test":
            coverage["aabb_candidate_pair_frames"] == coverage["bvh_surface_pair_frame_tests"],
        "production_scene_file_unchanged": source_scene_hash_before == source_scene_hash_after,
        "no_intermodule_surface_intersections_at_sampled_integer_frames":
            coverage["unique_surface_intersection_pairs"] == 0
            and coverage["surface_intersection_pair_frame_events"] == 0,
    })
    no_intersections = coverage["unique_surface_intersection_pairs"] == 0
    output_report = {
        "schema_version": "1.0",
        "status": "NO_INTERMODULE_SURFACE_INTERSECTIONS_DETECTED_AT_SAMPLED_FRAMES"
        if no_intersections else "INTERMODULE_SURFACE_INTERSECTION_CANDIDATES_DETECTED",
        "engineering_release": "NOT_RELEASED",
        "scope": (
            "Asymmetric per-module fold-yaw candidate screen for cross-module triangle-surface "
            "intersections among the eight moving rotor/yoke modules over integer frames 1..241."
        ),
        "candidate": {
            "base_fold_bias_deg": BASE_FOLD_BIAS_DEG,
            "override_fold_bias_deg": OVERRIDE_FOLD_BIAS_DEG,
            "override_modules": sorted(module_label(key) for key in OVERRIDE_MODULES),
            "fold_bias_by_module": {module_label(key): biases[key] for key in MODULE_KEYS},
            "pose_law": (
                "effective_yaw = pivot_yaw + module_fold_bias * clamp(1 - pivot_yaw/90, 0, 1); "
                "fold bias is zero at the deployed 90-degree pivot yaw"
            ),
            "reference_75_degree_residual_module_pairs": fold_by_angle[75.0]["coverage"]["module_pairs_with_intersections"],
        },
        "coverage": coverage,
        "pad_origin_displacement_vs_zero_fold_bias": {
            "by_frame_markers": displacement_by_frame,
            "stowed_detail": displacement_detail,
            "deployed_frame_121_maximum_shift_mm": displacement_by_frame["121"]["maximum_origin_shift_mm"],
        },
        "surface_intersection_pairs": collision_result["surface_intersection_pairs"],
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "source_files": {
            "scene": {"path": str(SCENE.relative_to(ROOT)), "sha256": source_scene_hash_before},
            "builder_report": {"path": str(BUILDER_REPORT.relative_to(ROOT)), "sha256": sha256(BUILDER_REPORT)},
            "builder_source": {"path": str(BUILDER_SOURCE.relative_to(ROOT)), "sha256": sha256(BUILDER_SOURCE)},
            "baseline_collision_report": {"path": str(BASELINE_REPORT.relative_to(ROOT)), "sha256": sha256(BASELINE_REPORT)},
            "fold_candidate_report": {"path": str(FOLD_REPORT.relative_to(ROOT)), "sha256": sha256(FOLD_REPORT)},
            "baseline_audit_core": {"path": str(AUDIT_CORE.relative_to(ROOT)), "sha256": sha256(AUDIT_CORE)},
            "candidate_controller": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha256(Path(__file__).resolve())},
        },
        "authorizations": {
            "production_scene_modified": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "structural_design_approved": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "Only integer frames 1 through 241 are sampled; collisions between frames are not ruled out. This is not a continuous swept-volume proof.",
            "Only the 168 meshes descending from the eight yaw-rotor and pivot-yoke roots are included; same-module interfaces are excluded.",
            "Static chassis, suspension, tyre, drivetrain, rail, underbody and environment geometry are excluded from this intermodule-only audit.",
            "342 broad-phase AABB candidate pair-frame cases were BVH-tested. A zero AABB gap indicates overlapping bounds, not a measured zero surface gap; positive clearance is not certified.",
            "The stowed V6 contact-mesh origins move substantially relative to the zero-fold pose; this candidate is not a compact-stow solution.",
            "The deployed frame-121 contact-mesh origins return to the zero-fold reference, but this preserves only the existing idealized V6 target registration, not tyre deformation or loaded contact.",
            "No actuator, joint limits, structural stiffness, load path, fasteners, tolerances, fatigue, physical fit or safe lifting operation is qualified.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output_report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print("=== ASYMMETRIC FOLD TRANSITION SCREEN COMPLETE ===", flush=True)
    print(json.dumps({
        "output": str(args.output.relative_to(ROOT)) if args.output.is_relative_to(ROOT) else str(args.output),
        "status": output_report["status"],
        "all_checks_passed": output_report["all_checks_passed"],
        "unique_surface_intersection_pairs": coverage["unique_surface_intersection_pairs"],
        "surface_intersection_pair_frame_events": coverage["surface_intersection_pair_frame_events"],
        "integer_frames": coverage["integer_frame_count"],
        "aabb_candidate_pair_frames": coverage["aabb_candidate_pair_frames"],
        "bvh_surface_pair_frame_tests": coverage["bvh_surface_pair_frame_tests"],
        "maximum_stowed_pad_origin_shift_mm": displacement_by_frame["1"]["maximum_origin_shift_mm"],
        "mean_stowed_pad_origin_shift_mm": displacement_by_frame["1"]["mean_origin_shift_mm"],
        "deployed_frame_121_pad_origin_shift_mm": displacement_by_frame["121"]["maximum_origin_shift_mm"],
        "all_checks": checks,
    }, indent=2), flush=True)
    if not output_report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
