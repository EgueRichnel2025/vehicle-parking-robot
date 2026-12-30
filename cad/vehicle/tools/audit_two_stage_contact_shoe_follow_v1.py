#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify that all V6 tyre-contact meshes follow the two-stage telescope.

The audit checks direct stage-2 parentage and the rotor-local transforms at
frames 1, 61, 121, 181 and 241. It does not qualify contact loads or hardware.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend"
BUILDER_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json"
BUILDER_SOURCE = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.py"
OUTPUT = ROOT / "cad/reports/robot/two_stage_contact_shoe_follow_audit_v1.json"

RETRACTION_MM = 286.0
FRAME_SCHEDULE = {
    1: (0.0, 0.0),
    61: (96.0, 0.0),
    121: (96.0, 286.0),
    181: (96.0, 0.0),
    241: (0.0, 0.0),
}
COMPONENT_KEYS = ("contact_rubber", "contact_backing", "contact_stem", "contact_seat")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def matrix_from_flat(values: list[float]) -> Matrix:
    if len(values) != 16:
        raise ValueError(f"Expected 16 matrix values, got {len(values)}")
    return Matrix(tuple(tuple(float(values[row * 4 + col]) for col in range(4)) for row in range(4)))


def matrix_max_abs_delta(a: Matrix, b: Matrix) -> float:
    return max(abs(float(a[row][col]) - float(b[row][col])) for row in range(4) for col in range(4))


def audit(scene_path: Path = SCENE, builder_report_path: Path = BUILDER_REPORT,
          builder_source_path: Path = BUILDER_SOURCE) -> dict[str, Any]:
    for path in (scene_path, builder_report_path, builder_source_path):
        if not path.is_file():
            raise FileNotFoundError(path)
    builder_report = json.loads(builder_report_path.read_text(encoding="utf-8"))
    if sha256(scene_path) != builder_report.get("output_scene_sha256"):
        raise ValueError("Contact-follow scene hash differs from its builder report")
    if builder_report.get("system", {}).get("contact_shoe_meshes_reparented_to_stage2") != 32:
        raise ValueError("Builder report does not declare all 32 contact meshes parented to stage 2")
    if builder_report.get("contact_shoe_follow", {}).get("retraction_offset_mm") != RETRACTION_MM:
        raise ValueError("Unexpected contact-shoe retraction offset")

    bpy.ops.wm.open_mainfile(filepath=str(scene_path))
    scene = bpy.context.scene
    if scene.frame_start != 1 or scene.frame_end != 241:
        raise ValueError("Unexpected scene frame range")
    if not scene.get("contact_shoes_follow_stage2"):
        raise ValueError("Scene flag contact_shoes_follow_stage2 is not set")

    modules = builder_report["system"]["modules"]
    records = {row["name"]: row for row in builder_report["contact_shoe_follow"]["transform_records"]}
    if len(modules) != 8 or len(records) != 32:
        raise ValueError(f"Expected 8 modules and 32 mesh transform records, got {len(modules)} / {len(records)}")

    parentage_rows = []
    for module in modules:
        if len(module.get("contact_meshes_reparented_to_stage2", [])) != 4:
            raise ValueError(f"Module {module['robot']} {module['sx']} {module['sy']} does not list four contact meshes")
        rotor = bpy.data.objects.get(module["rotor"])
        stage2 = bpy.data.objects.get(module["stage2"])
        if rotor is None or stage2 is None:
            raise KeyError(f"Missing rotor/stage2 objects for {module['robot']} {module['sx']} {module['sy']}")
        if stage2.parent != rotor:
            raise ValueError(f"Stage 2 is not parented to its matching rotor: {stage2.name}")
        expected_key = f"{module['robot']}_sx{int(module['sx']):+d}_sy{int(module['sy']):+d}"
        for key in COMPONENT_KEYS:
            name = module[key]
            obj = bpy.data.objects.get(name)
            if obj is None:
                raise KeyError(f"Missing contact mesh {name}")
            if obj.parent != stage2:
                raise ValueError(f"{name} is not a direct child of {stage2.name}")
            if obj.get("contact_source") != "wheel_contact_shoes_prototype_v6":
                raise ValueError(f"{name} lost its V6 contact source marker")
            if obj.get("paired_robot_module") != expected_key:
                raise ValueError(f"{name} has incorrect paired_robot_module")
            if not obj.get("contact_shoe_following_stage2"):
                raise ValueError(f"{name} has no contact_shoe_following_stage2 marker")
            if abs(float(obj.get("contact_shoe_stage2_retraction_offset_mm", -1.0)) - RETRACTION_MM) > 1e-9:
                raise ValueError(f"{name} has an incorrect stage-2 retraction offset")
            parentage_rows.append({"object": name, "stage2_parent": stage2.name, "module": expected_key})

    frame_rows = []
    max_transform_residual_m = 0.0
    max_stage_position_error_mm = 0.0
    all_frame_checks = True
    for frame, (expected_stage1_mm, expected_stage2_mm) in FRAME_SCHEDULE.items():
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        frame_max_residual = 0.0
        stage1_errors = []
        stage2_errors = []
        for module in modules:
            rotor = bpy.data.objects[module["rotor"]]
            stage1 = bpy.data.objects[module["stage1"]]
            stage2 = bpy.data.objects[module["stage2"]]
            inverse = rotor.matrix_world.inverted_safe()
            stage1_local = inverse @ stage1.matrix_world
            stage2_local = inverse @ stage2.matrix_world
            stage1_x_mm = float(stage1_local.translation.x) * 1000.0
            stage2_x_mm = float(stage2_local.translation.x) * 1000.0
            stage1_errors.append(abs(stage1_x_mm - expected_stage1_mm))
            stage2_errors.append(abs(stage2_x_mm - expected_stage2_mm))
            for key in COMPONENT_KEYS:
                name = module[key]
                obj = bpy.data.objects[name]
                record = records[name]
                original = matrix_from_flat(record["original_rotor_local_matrix"])
                expected = original.copy()
                expected.translation.x += (expected_stage2_mm - RETRACTION_MM) * 0.001
                actual = inverse @ obj.matrix_world
                residual = matrix_max_abs_delta(actual, expected)
                frame_max_residual = max(frame_max_residual, residual)
        stage1_error = max(stage1_errors)
        stage2_error = max(stage2_errors)
        max_transform_residual_m = max(max_transform_residual_m, frame_max_residual)
        max_stage_position_error_mm = max(max_stage_position_error_mm, stage1_error, stage2_error)
        frame_passes = frame_max_residual <= 1e-6 and stage1_error <= 0.02 and stage2_error <= 0.02
        all_frame_checks = all_frame_checks and frame_passes
        frame_rows.append({
            "frame": frame,
            "expected_stage1_x_mm": expected_stage1_mm,
            "observed_stage1_x_mm_mean": sum(stage1_errors) / len(stage1_errors) + expected_stage1_mm,
            "expected_stage2_x_mm": expected_stage2_mm,
            "observed_stage2_x_mm_mean": sum(stage2_errors) / len(stage2_errors) + expected_stage2_mm,
            "max_stage1_position_error_mm": stage1_error,
            "max_stage2_position_error_mm": stage2_error,
            "max_contact_transform_residual_m": frame_max_residual,
            "contact_meshes_checked": len(modules) * 4,
            "passed": frame_passes,
        })

    checks = {
        "builder_report_matches_output_scene_sha256": sha256(scene_path) == builder_report["output_scene_sha256"],
        "eight_stage2_modules_found": len(modules) == 8,
        "all_32_contact_meshes_directly_parented_to_matching_stage2": len(parentage_rows) == 32,
        "four_contact_meshes_per_module": all(len(m["contact_meshes_reparented_to_stage2"]) == 4 for m in modules),
        "stage1_and_stage2_keyframes_match_sequential_motion_law": max_stage_position_error_mm <= 0.02,
        "contact_mesh_transforms_follow_stage2_at_all_five_keyframes": all_frame_checks,
        "full_extension_restores_original_wheel_side_datum": next(r for r in frame_rows if r["frame"] == 121)["max_contact_transform_residual_m"] <= 1e-6,
        "stowed_and_retracted_frames_hold_contact_meshes_back_by_286mm": all(
            next(r for r in frame_rows if r["frame"] == frame)["passed"] for frame in (1, 61, 181, 241)
        ),
    }
    return {
        "schema_version": "1.0",
        "status": "TWO_STAGE_CONTACT_SHOE_FOLLOW_AUDIT_PASSES_KINEMATIC_TRANSFORMS" if all(checks.values()) else "TWO_STAGE_CONTACT_SHOE_FOLLOW_AUDIT_HAS_UNRESOLVED_CHECKS",
        "engineering_release": "NOT_RELEASED",
        "scope": "Direct parentage and rotor-local transform audit for the four V6 contact-shoe meshes on each of eight two-stage telescope modules.",
        "source_files": {
            "scene": {"path": str(scene_path.relative_to(ROOT)), "sha256": sha256(scene_path)},
            "builder_report": {"path": str(builder_report_path.relative_to(ROOT)), "sha256": sha256(builder_report_path)},
            "builder_source": {"path": str(builder_source_path.relative_to(ROOT)), "sha256": sha256(builder_source_path)},
        },
        "coverage": {"modules": len(modules), "contact_meshes": len(parentage_rows),
                     "meshes_per_module": 4, "keyframes_checked": list(FRAME_SCHEDULE),
                     "retraction_offset_mm": RETRACTION_MM},
        "frame_results": frame_rows,
        "parentage": parentage_rows,
        "maximum_contact_transform_residual_m": max_transform_residual_m,
        "maximum_stage_position_error_mm": max_stage_position_error_mm,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "The audit verifies kinematic transforms only; it does not establish the physical attachment, bearing design, fasteners or load path between the shoe assembly and stage 2.",
            "The V6 pads remain generated from idealized tyre meshes. Contact pressure, tyre deformation, friction, sidewall loading and retention under load are not modelled.",
            "The 286 mm stage-2 motion is an imposed keyframe law, not actuator dynamics or a closed-loop controller.",
            "No underbody or self-collision, structural FEA, fatigue, stability, loaded lifting or manufacturing qualification is performed by this audit.",
        ],
        "authorizations": {"loaded_motion_authorized": False, "vehicle_lifting_authorized": False,
                           "structural_design_approved": False, "manufacturing_release_authorized": False},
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
    print(json.dumps({"output": str(args.output), "status": report["status"],
                      "contact_meshes": report["coverage"]["contact_meshes"],
                      "keyframes": report["coverage"]["keyframes_checked"],
                      "max_transform_residual_m": report["maximum_contact_transform_residual_m"],
                      "max_stage_position_error_mm": report["maximum_stage_position_error_mm"],
                      "checks": report["checks"], "all_checks_passed": report["all_checks_passed"]}, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
