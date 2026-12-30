#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit a stow-pack bias candidate against intermodule and underbody proxy constraints.

The candidate keeps three modules at 85 degrees, one Front/sy-1 module at 75 degrees,
two Rear/sx-1 modules at 10 degrees, one Front/sx+1/sy-1 module at 0 degrees,
and the remaining module at 72.5 degrees. The angle map is a test candidate only. It runs (1) the full 241-integer-frame intermodule BVH screen and
(2) the V3 time-correlated two-platform insertion/deployment screen against
25 estimated underbody proxy components. It also records V6 pad-origin motion.

The underbody auditor is compiled in memory with narrowly scoped per-module yaw
substitutions; its committed source is not modified. The 24 independent raised-
path meshes receive the same per-module fold bias through a persistent Blender
frame handler. No production .blend or builder source is saved or modified.

Run with Blender:
  blender -b -t 2 --python <this-file>
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import re
import sys
import types
from pathlib import Path
from typing import Any

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend"
BUILDER_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json"
BUILDER_SOURCE = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.py"
INTERMODULE_CORE = ROOT / "cad/vehicle/tools/audit_compact_v2_intermodule_self_collision_v1.py"
INTERMODULE_BASELINE = ROOT / "cad/reports/robot/compact_v2_intermodule_self_collision_v1.json"
FOLD_REPORT = ROOT / "cad/reports/robot/compact_v2_intra_platform_fold_candidates_v1.json"
PAD_REGISTRATION_REPORT = ROOT / "cad/reports/robot/compact_v2_wheel_contact_target_registration_v1.json"
UNDERBODY_CORE = ROOT / "cad/vehicle/tools/audit_dual_platform_underbody_contact_follow_sweep_v3.py"
V6_FOLD_CONTROLLER = ROOT / "cad/vehicle/tools/audit_compact_v2_asymmetric_fold_transition_v1.py"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_low_angle_stow_pack_v1.json"
UNDERBODY_OUTPUT = ROOT / "cad/reports/vehicle/compact_v2_low_angle_stow_pack_underbody_v1.json"

MODULE_KEYS = [
    (side, sx, sy)
    for side in ("Front", "Rear")
    for sx in (-1, 1)
    for sy in (-1, 1)
]
SELECTED_0_DEG_MODULES = {
    ("Front", 1, 1),
    ("Front", 1, -1),
}
SELECTED_10_DEG_MODULES = {
    ("Rear", -1, 1),
    ("Rear", -1, -1),
}
SELECTED_40_DEG_MODULES = {
    ("Rear", 1, 1),
    ("Rear", 1, -1),
}
SELECTED_60_DEG_MODULES = {
    ("Front", -1, 1),
    ("Front", -1, -1),
}
BIAS_BY_MODULE = {
    key: (0.0 if key in SELECTED_0_DEG_MODULES
          else 10.0 if key in SELECTED_10_DEG_MODULES
          else 40.0 if key in SELECTED_40_DEG_MODULES
          else 60.0 if key in SELECTED_60_DEG_MODULES
          else float("nan"))
    for key in MODULE_KEYS
}
PATH_RE = re.compile(r"^(Front|Rear)_Arm_([+-]?1)_([+-]?1)_RAISED_PATH_(pad|slide|tip_drop_carriage)$")
FRAME_MARKERS = [1, 121]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def module_label(key: tuple[str, int, int]) -> str:
    return f"{key[0]}/sx{key[1]:+d}/sy{key[2]:+d}"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def pose_weight(core, frame: float) -> tuple[float, float]:
    base_yaw, lift = core.pivot_pose(frame)
    weight = max(0.0, min(1.0, 1.0 - base_yaw / 90.0))
    return weight, lift


def effective_yaw_deg(core, frame: float, key: tuple[str, int, int]) -> float:
    base_yaw, _lift = core.pivot_pose(frame)
    weight, _ = pose_weight(core, frame)
    return base_yaw + BIAS_BY_MODULE[key] * weight


def register_independent_path_handler(core) -> dict[str, int]:
    state = {"callbacks": 0, "transformed_meshes": 0, "last_frame": -1}

    @persistent
    def apply_per_module_fold_to_paths(scene, _depsgraph=None):
        frame = float(scene.frame_current) + float(scene.frame_subframe)
        weight, _lift = pose_weight(core, frame)
        transformed = 0
        for obj in bpy.data.objects:
            match = PATH_RE.match(obj.name)
            if not match or obj.type != "MESH":
                continue
            side, sx_text, sy_text, _part = match.groups()
            sx, sy = int(sx_text), int(sy_text)
            key = (side, sx, sy)
            pivot_name = f"{side}_Arm_{sx}_{sy}_RAISED_PATH_pivot_lift_datum"
            pivot = bpy.data.objects.get(pivot_name)
            if pivot is None:
                raise KeyError(f"Missing pivot datum for {obj.name}: {pivot_name}")
            signed_delta = sx * sy * math.radians(BIAS_BY_MODULE[key] * weight)
            if abs(signed_delta) > 1e-12:
                center = pivot.matrix_world.translation.copy()
                rotation = Matrix.Rotation(signed_delta, 4, "Z")
                obj.matrix_world = (
                    Matrix.Translation(center)
                    @ rotation
                    @ Matrix.Translation(-center)
                    @ obj.matrix_world
                )
            transformed += 1
        if transformed != 24:
            raise RuntimeError(f"Expected 24 independent raised-path meshes, got {transformed}")
        state["callbacks"] += 1
        state["transformed_meshes"] = transformed
        state["last_frame"] = frame

    handlers = bpy.app.handlers.frame_change_post
    for old in list(handlers):
        if getattr(old, "__name__", "") == "apply_per_module_fold_to_paths":
            handlers.remove(old)
    handlers.append(apply_per_module_fold_to_paths)
    return state


def load_patched_underbody_core():
    source = UNDERBODY_CORE.read_text(encoding="utf-8")
    replacements = [
        (
            'rotor.rotation_euler = (0.0, 0.0, module["initial"] + sx * sy * math.radians(yaw_deg))',
            'rotor.rotation_euler = (0.0, 0.0, module["initial"] + sx * sy * math.radians(effective_yaw_deg(frame, key)))',
        ),
        (
            'delta_yaw = yaw_rad - previous_yaw_rad',
            'delta_yaw = math.radians(effective_yaw_deg(core_frame_placeholder, key) - effective_yaw_deg(core_previous_placeholder, key))',
        ),
        (
            '(yaw1 - yaw0) if group == "rotor" else 0.0,',
            'math.radians(effective_yaw_deg(t1, module_key) - effective_yaw_deg(t0, module_key)) if group == "rotor" else 0.0,',
        ),
    ]
    for old, new in replacements:
        if source.count(old) != 1:
            raise RuntimeError(f"Expected one exact patch anchor, found {source.count(old)}: {old}")
        source = source.replace(old, new, 1)
    # The interval loop has both times and the module key in scope. Replace
    # placeholders in the generated replacement with the audited variables.
    source = source.replace("core_frame_placeholder", "time_value")
    source = source.replace("core_previous_placeholder", "previous_time")

    core = types.ModuleType("compact_v2_per_module_underbody_mixed_core")
    core.__file__ = str(Path(__file__).resolve())
    core.__package__ = ""
    exec(compile(source, str(Path(__file__).resolve()), "exec"), core.__dict__)
    core.ROOT = ROOT
    core.FOLD_BIAS_BY_MODULE = {}

    def effective_yaw(frame: float, module_key: tuple[str, int, int]) -> float:
        base_yaw, _lift = core.pivot_pose(frame)
        weight = max(0.0, min(1.0, 1.0 - base_yaw / 90.0))
        return base_yaw + core.FOLD_BIAS_BY_MODULE[module_key] * weight

    core.effective_yaw_deg = effective_yaw
    return core


def audit_intermodule() -> dict[str, Any]:
    core = load_module(INTERMODULE_CORE, "compact_v2_per_module_intermodule_mixed_core")

    def set_pose(frame: int, modules: dict, _depsgraph):
        base_yaw_deg, lift_mm = core.pivot_pose(float(frame))
        weight = max(0.0, min(1.0, 1.0 - base_yaw_deg / 90.0))
        for key, module in modules.items():
            sx, sy = key[1], key[2]
            yaw = base_yaw_deg + BIAS_BY_MODULE[key] * weight
            module["rotor"].location.z = (83.0 + lift_mm) / 1000.0
            module["rotor"].rotation_euler = (
                0.0, 0.0, module["initial"] + sx * sy * math.radians(yaw)
            )
            module["yoke"].location.z = (83.0 + lift_mm) / 1000.0
        bpy.context.view_layer.update()
        return bpy.context.evaluated_depsgraph_get()

    core.set_mechanism_pose = set_pose
    report = core.audit(SCENE, BUILDER_REPORT, BUILDER_SOURCE)
    return report


def capture_contact_origins(core, contact_names: list[str], frame: int) -> dict[str, list[float]]:
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    rotors, yokes = {}, {}
    for obj in bpy.data.objects:
        key = core.module_key(obj.name, core.ROTOR_RE)
        if key:
            rotors[key] = obj
        key = core.module_key(obj.name, core.YOKE_RE)
        if key:
            yokes[key] = obj
    modules = {
        key: {"rotor": rotor, "yoke": yokes[key], "initial": 0.0 if key[1] > 0 else math.pi}
        for key, rotor in rotors.items()
    }
    if len(modules) != 8:
        raise RuntimeError("Expected eight modules while capturing pad origins")
    core.set_mechanism_pose = lambda f, m, _d: _set_intermodule_pose(core, f, m)
    scene.frame_set(frame)
    depsgraph = core.set_mechanism_pose(frame, modules, bpy.context.evaluated_depsgraph_get())
    origins = {}
    for name in contact_names:
        obj = bpy.data.objects.get(name)
        if obj is None:
            raise KeyError(f"Missing contact mesh {name}")
        point = obj.evaluated_get(depsgraph).matrix_world.translation
        origins[name] = [round(float(point[i]) * 1000.0, 6) for i in range(3)]
    return origins


def _set_intermodule_pose(core, frame, modules):
    base_yaw_deg, lift_mm = core.pivot_pose(float(frame))
    weight = max(0.0, min(1.0, 1.0 - base_yaw_deg / 90.0))
    for key, module in modules.items():
        sx, sy = key[1], key[2]
        yaw = base_yaw_deg + BIAS_BY_MODULE[key] * weight
        module["rotor"].location.z = (83.0 + lift_mm) / 1000.0
        module["rotor"].rotation_euler = (
            0.0, 0.0, module["initial"] + sx * sy * math.radians(yaw)
        )
        module["yoke"].location.z = (83.0 + lift_mm) / 1000.0
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


def main() -> None:
    for path in (SCENE, BUILDER_REPORT, BUILDER_SOURCE, INTERMODULE_CORE,
                 INTERMODULE_BASELINE, FOLD_REPORT, PAD_REGISTRATION_REPORT,
                 UNDERBODY_CORE, V6_FOLD_CONTROLLER):
        if not path.is_file():
            raise FileNotFoundError(path)
    builder_report = json.loads(BUILDER_REPORT.read_text(encoding="utf-8"))
    baseline = json.loads(INTERMODULE_BASELINE.read_text(encoding="utf-8"))
    fold_report = json.loads(FOLD_REPORT.read_text(encoding="utf-8"))
    registration = json.loads(PAD_REGISTRATION_REPORT.read_text(encoding="utf-8"))
    if sha256(SCENE) != builder_report["output_scene_sha256"]:
        raise ValueError("Source scene hash differs from two-stage builder report")
    if not baseline.get("all_checks_passed") or not registration.get("all_checks_passed"):
        raise ValueError("Baseline collision and V6 target registration reports must pass")
    reference_75 = next(row for row in fold_report["candidates"] if row["stow_fold_angle_deg"] == 75.0)
    if reference_75["coverage"]["unique_surface_intersection_pairs"] != 11:
        raise ValueError("Expected the uniform 75-degree reference to retain 11 surface-intersection pairs")

    scene_hash_before = sha256(SCENE)
    builder_modules = builder_report["system"]["modules"]
    contact_names = sorted({name for row in builder_modules for name in row["contact_meshes_reparented_to_stage2"]})
    owner = {}
    for row in builder_modules:
        label = module_label((row["robot"], int(row["sx"]), int(row["sy"])))
        for name in row["contact_meshes_reparented_to_stage2"]:
            owner[name] = label
    if len(contact_names) != 32 or len(owner) != 32:
        raise ValueError("Expected 32 distinct V6 contact meshes")

    # Record per-frame pad-origin displacement against the zero-fold pose.
    inter_core = load_module(INTERMODULE_CORE, "compact_v2_pad_snapshot_mixed_core")
    baseline_origins = {}
    candidate_origins = {}
    for frame in FRAME_MARKERS:
        zero_bias = {key: 0.0 for key in MODULE_KEYS}
        bpy.ops.wm.open_mainfile(filepath=str(SCENE))
        scene = bpy.context.scene
        rotors, yokes = {}, {}
        for obj in bpy.data.objects:
            key = inter_core.module_key(obj.name, inter_core.ROTOR_RE)
            if key:
                rotors[key] = obj
            key = inter_core.module_key(obj.name, inter_core.YOKE_RE)
            if key:
                yokes[key] = obj
        modules = {key: {"rotor": rotor, "yoke": yokes[key], "initial": 0.0 if key[1] > 0 else math.pi}
                   for key, rotor in rotors.items()}
        scene.frame_set(frame)
        _set_intermodule_pose_map(inter_core, frame, modules, zero_bias)
        dg = bpy.context.evaluated_depsgraph_get()
        baseline_origins[str(frame)] = {
            name: [round(float((p := bpy.data.objects[name].evaluated_get(dg).matrix_world.translation)[i]) * 1000.0, 6) for i in range(3)]
            for name in contact_names
        }
        # Reopen before measuring candidate so no prior transform can accumulate.
        bpy.ops.wm.open_mainfile(filepath=str(SCENE))
        scene = bpy.context.scene
        rotors, yokes = {}, {}
        for obj in bpy.data.objects:
            key = inter_core.module_key(obj.name, inter_core.ROTOR_RE)
            if key:
                rotors[key] = obj
            key = inter_core.module_key(obj.name, inter_core.YOKE_RE)
            if key:
                yokes[key] = obj
        modules = {key: {"rotor": rotor, "yoke": yokes[key], "initial": 0.0 if key[1] > 0 else math.pi}
                   for key, rotor in rotors.items()}
        scene.frame_set(frame)
        _set_intermodule_pose_map(inter_core, frame, modules, BIAS_BY_MODULE)
        dg = bpy.context.evaluated_depsgraph_get()
        candidate_origins[str(frame)] = {
            name: [round(float((p := bpy.data.objects[name].evaluated_get(dg).matrix_world.translation)[i]) * 1000.0, 6) for i in range(3)]
            for name in contact_names
        }

    pad_shift_by_frame = {}
    for frame in map(str, FRAME_MARKERS):
        values = [math.dist(baseline_origins[frame][name], candidate_origins[frame][name]) for name in contact_names]
        pad_shift_by_frame[frame] = {
            "contact_mesh_count": len(values),
            "maximum_origin_shift_mm": round(max(values), 6),
            "mean_origin_shift_mm": round(sum(values) / len(values), 6),
        }
    per_module = {}
    for name in contact_names:
        label = owner[name]
        shift = math.dist(baseline_origins["1"][name], candidate_origins["1"][name])
        per_module.setdefault(label, []).append(shift)
    stowed_by_module = {
        label: {"contact_mesh_count": len(values), "maximum_origin_shift_mm": round(max(values), 6),
                "mean_origin_shift_mm": round(sum(values) / len(values), 6)}
        for label, values in sorted(per_module.items())
    }

    print("=== INTERMODULE BVH SCREEN ===", flush=True)
    intermodule_report = audit_intermodule()
    print("=== PER-MODULE UNDERBODY INTERVAL SCREEN ===", flush=True)
    under_core = load_patched_underbody_core()
    under_core.FOLD_BIAS_BY_MODULE = BIAS_BY_MODULE
    path_state = register_independent_path_handler(under_core)
    underbody_report = under_core.audit(
        SCENE,
        under_core.DEFAULT_TELESCOPE_REPORT,
        under_core.DEFAULT_BASE_FRAMES,
        under_core.DEFAULT_UNDERBODY,
        under_core.DEFAULT_ALIGNMENT,
        under_core.DEFAULT_TELESCOPE_SOURCE,
        under_core.DEFAULT_YAW_SOURCE,
        under_core.DEFAULT_ARM_PATH_SOURCE,
        1.0,
    )
    underbody_report["stow_pack_candidate"] = {
        "bias_groups_deg": {
            "0": sorted(module_label(key) for key in SELECTED_0_DEG_MODULES),
            "10": sorted(module_label(key) for key in SELECTED_10_DEG_MODULES),
            "40": sorted(module_label(key) for key in SELECTED_40_DEG_MODULES),
            "60": sorted(module_label(key) for key in SELECTED_60_DEG_MODULES),
        },
        "bias_by_module": {module_label(key): BIAS_BY_MODULE[key] for key in MODULE_KEYS},
        "path_handler_last_callback_mesh_count": path_state["transformed_meshes"],
        "path_handler_callback_count": path_state["callbacks"],
        "path_handler_last_frame": path_state["last_frame"],
        "source_scene_modified": False,
        "builder_source_modified": False,
    }
    UNDERBODY_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    UNDERBODY_OUTPUT.write_text(json.dumps(underbody_report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")

    scene_hash_after = sha256(SCENE)
    inter_cov = intermodule_report["coverage"]
    under_summary = underbody_report["summary"]
    checks = {
        "source_scene_matches_builder_report": scene_hash_before == builder_report["output_scene_sha256"],
        "source_scene_unchanged_after_both_audits": scene_hash_before == scene_hash_after,
        "eight_module_bias_map_complete": set(BIAS_BY_MODULE) == set(MODULE_KEYS),
        "only_0_10_40_60_degree_biases_are_used": set(BIAS_BY_MODULE.values()) == {0.0, 10.0, 40.0, 60.0},
        "two_front_sx_plus_one_modules_use_zero_bias": SELECTED_0_DEG_MODULES == {("Front", 1, 1), ("Front", 1, -1)} and sum(v == 0.0 for v in BIAS_BY_MODULE.values()) == 2,
        "two_rear_sx_minus_one_modules_use_10_degree_bias": SELECTED_10_DEG_MODULES == {("Rear", -1, 1), ("Rear", -1, -1)} and sum(v == 10.0 for v in BIAS_BY_MODULE.values()) == 2,
        "two_rear_sx_plus_one_modules_use_40_degree_bias": SELECTED_40_DEG_MODULES == {("Rear", 1, 1), ("Rear", 1, -1)} and sum(v == 40.0 for v in BIAS_BY_MODULE.values()) == 2,
        "two_front_sx_minus_one_modules_use_60_degree_bias": SELECTED_60_DEG_MODULES == {("Front", -1, 1), ("Front", -1, -1)} and sum(v == 60.0 for v in BIAS_BY_MODULE.values()) == 2,
        "all_241_intermodule_frames_sampled": inter_cov["integer_frame_count"] == 241,
        "all_aabb_candidates_received_bvh_tests": inter_cov["aabb_candidate_pair_frames"] == inter_cov["bvh_surface_pair_frame_tests"],
        "no_sampled_intermodule_surface_intersections": inter_cov["unique_surface_intersection_pairs"] == 0 and inter_cov["surface_intersection_pair_frame_events"] == 0,
        "underbody_audit_all_checks_passed": underbody_report["all_checks_passed"],
        "underbody_audit_all_pairs_reconciled": under_summary["unique_robot_underbody_pairs"] == 12_900,
        "underbody_insertion_phase_pairs_screened": under_summary["insertion_phase_pair_evaluations"] == 12_900,
        "underbody_deployment_intervals_screened": under_summary["deployment_intervals"] == 2_400 and under_summary["deployment_interval_pair_evaluations"] == 11_520_000,
        "underbody_all_24_raised_path_meshes_transformed": path_state["transformed_meshes"] == 24 and path_state["callbacks"] > 0,
        "all_32_v6_contact_meshes_stage2_parented": underbody_report["contact_shoe_follow"]["stage2_parented_mesh_count"] == 32,
        "all_32_deployed_pad_origins_unchanged": pad_shift_by_frame["121"]["maximum_origin_shift_mm"] <= 1e-6,
    }
    report = {
        "schema_version": "1.0",
        "status": "LOW_ANGLE_STOW_PACK_INTERMODULE_AND_UNDERBODY_SCREENED",
        "engineering_release": "NOT_RELEASED",
        "candidate": {
            "bias_groups_deg": {
                "0": sorted(module_label(key) for key in SELECTED_0_DEG_MODULES),
                "10": sorted(module_label(key) for key in SELECTED_10_DEG_MODULES),
                "40": sorted(module_label(key) for key in SELECTED_40_DEG_MODULES),
                "60": sorted(module_label(key) for key in SELECTED_60_DEG_MODULES),
            },
            "bias_by_module": {module_label(key): BIAS_BY_MODULE[key] for key in MODULE_KEYS},
            "pose_law": "effective_yaw = pivot_yaw + module_bias * clamp(1 - pivot_yaw/90, 0, 1); added fold bias returns to zero at deployed 90-degree pivot yaw",
            "selection_basis": "Candidate map shortlisted through incremental frame-1 pairwise BVH sweeps: Front/sx+1 modules at 0 degrees, Front/sx-1 modules at 60 degrees, Rear/sx+1 modules at 40 degrees, and Rear/sx-1 modules at 10 degrees. The map still requires the full 241-frame intermodule and underbody proxy screens.",
        },
        "intermodule": {
            "status": intermodule_report["status"],
            "all_checks_passed": intermodule_report["all_checks_passed"],
            "coverage": inter_cov,
            "surface_intersection_pairs": intermodule_report["surface_intersection_pairs"],
        },
        "underbody": {
            "report_path": str(UNDERBODY_OUTPUT.relative_to(ROOT)),
            "status": underbody_report["status"],
            "clearance_screen_passes": underbody_report["clearance_screen_passes"],
            "all_checks_passed": underbody_report["all_checks_passed"],
            "component_count": underbody_report["underbody_inventory"]["component_count"],
            "robot_mesh_count": underbody_report["robot_inventory"]["mesh_count"],
            "summary": {key: under_summary[key] for key in (
                "unique_robot_underbody_pairs", "insertion_phase_pair_evaluations",
                "deployment_interval_pair_evaluations", "deployment_intervals",
                "unresolved_nonpositive_pair_count", "minimum_swept_clearance_lower_bound_mm",
                "minimum_pair", "minimum_by_robot_category", "exact_mesh_bvh_total_refinements",
                "maximum_interval_point_path_bound_mm",
            )},
            "contact_shoe_follow": underbody_report["contact_shoe_follow"],
            "path_handler": underbody_report["stow_pack_candidate"],
        },
        "pad_origin_displacement_vs_zero_fold": {
            "by_frame_markers": pad_shift_by_frame,
            "stowed_by_module": stowed_by_module,
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "source_files": {
            "scene": {"path": str(SCENE.relative_to(ROOT)), "sha256": scene_hash_before},
            "builder_report": {"path": str(BUILDER_REPORT.relative_to(ROOT)), "sha256": sha256(BUILDER_REPORT)},
            "builder_source": {"path": str(BUILDER_SOURCE.relative_to(ROOT)), "sha256": sha256(BUILDER_SOURCE)},
            "intermodule_auditor": {"path": str(INTERMODULE_CORE.relative_to(ROOT)), "sha256": sha256(INTERMODULE_CORE)},
            "intermodule_baseline": {"path": str(INTERMODULE_BASELINE.relative_to(ROOT)), "sha256": sha256(INTERMODULE_BASELINE)},
            "fold_candidate_report": {"path": str(FOLD_REPORT.relative_to(ROOT)), "sha256": sha256(FOLD_REPORT)},
            "v6_registration_report": {"path": str(PAD_REGISTRATION_REPORT.relative_to(ROOT)), "sha256": sha256(PAD_REGISTRATION_REPORT)},
            "underbody_auditor_source": {"path": str(UNDERBODY_CORE.relative_to(ROOT)), "sha256": sha256(UNDERBODY_CORE)},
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
            "The 25 underbody parts remain estimated proxies, not OEM CAD or a surveyed installed vehicle; positive proxy lower bounds do not prove real-vehicle fitment.",
            "The V3 underbody method uses conservative swept AABB bounds with BVH refinement to sampled tube centrelines for nonpositive and positive near-zero intervals; it is not a complete exact mesh-mesh continuous collision proof.",
            "The intermodule audit samples integer frames 1 through 241; sub-frame intermodule intersections are not ruled out.",
            "AABB candidate overlaps in the intermodule audit are BVH-tested for triangle-surface intersection, but no positive minimum intermodule surface clearance or tolerance margin is established.",
            "Same-module telescope, bearing, joint and contact interfaces are not qualified by the cross-module audit.",
            "The 32 V6 contact meshes remain idealized geometry following their matching stage-2 members; tyre deformation, loaded contact pressure, retention, fasteners and load transfer are not validated.",
            "The stowed pad-origin offsets remain large; this is a relative optimization among tested fold-bias assignments, not a compact or mechanically approved stow solution.",
            "No actuator dynamics, structural strength, fatigue, tolerance stack, physical fit, loaded motion or lifting operation is qualified.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print("=== LOW-ANGLE STOW-PACK FOLD SCREEN COMPLETE ===", flush=True)
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "underbody_report": str(UNDERBODY_OUTPUT.relative_to(ROOT)),
        "all_checks_passed": report["all_checks_passed"],
        "intermodule": {"status": intermodule_report["status"],
                        "pairs": inter_cov["unique_surface_intersection_pairs"],
                        "events": inter_cov["surface_intersection_pair_frame_events"],
                        "frames": inter_cov["integer_frame_count"],
                        "aabb_candidates": inter_cov["aabb_candidate_pair_frames"],
                        "bvh_tests": inter_cov["bvh_surface_pair_frame_tests"]},
        "underbody": {"status": underbody_report["status"],
                       "clearance_screen_passes": underbody_report["clearance_screen_passes"],
                       "unresolved": under_summary["unresolved_nonpositive_pair_count"],
                       "minimum_lower_bound_mm": under_summary["minimum_swept_clearance_lower_bound_mm"],
                       "refinements": under_summary["exact_mesh_bvh_total_refinements"]},
        "pad_shift_stowed_max_mm": pad_shift_by_frame["1"]["maximum_origin_shift_mm"],
        "pad_shift_stowed_mean_mm": pad_shift_by_frame["1"]["mean_origin_shift_mm"],
        "pad_shift_deployed_mm": pad_shift_by_frame["121"]["maximum_origin_shift_mm"],
        "checks": checks,
    }, indent=2, ensure_ascii=False), flush=True)
    if not report["all_checks_passed"]:
        raise SystemExit(2)


def _set_intermodule_pose_map(core, frame, modules, biases):
    base_yaw_deg, lift_mm = core.pivot_pose(float(frame))
    weight = max(0.0, min(1.0, 1.0 - base_yaw_deg / 90.0))
    for key, module in modules.items():
        sx, sy = key[1], key[2]
        yaw = base_yaw_deg + biases[key] * weight
        module["rotor"].location.z = (83.0 + lift_mm) / 1000.0
        module["rotor"].rotation_euler = (0.0, 0.0, module["initial"] + sx * sy * math.radians(yaw))
        module["yoke"].location.z = (83.0 + lift_mm) / 1000.0
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


if __name__ == "__main__":
    main()
