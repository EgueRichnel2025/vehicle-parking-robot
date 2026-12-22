import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_rounded_joint_fea_screen_v1.py"
BASELINE_REPORT = ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh28.json"
PREFLIGHT_REPORT = ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh28.json"
FINE_PREFLIGHT_ONLY = ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh14_preflight.json"


def _load_solver(monkeypatch):
    monkeypatch.setenv("V8_FEA_MAX_SIZE_MM", "2.8")
    monkeypatch.setenv("V8_FEA_RHS_WALL_MAX_SIZE_MM", "1.5")
    monkeypatch.setenv("V8_FEA_WELD_MAX_SIZE_MM", "1.5")
    monkeypatch.setenv("V8_ROUNDED_FEA_OUTPUT_TAG", "test")
    spec = importlib.util.spec_from_file_location("front_arm_v8_rounded_joint_fea_screen_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_rounded_mesh_volume_preflight_is_within_five_percent():
    report = json.loads(PREFLIGHT_REPORT.read_text(encoding="utf-8"))
    assert report["volume_preflight"]["status"] == "volume_error_within_5_percent"
    errors = report["volume_preflight"]["relative_error_percent"]
    assert set(errors) == {"RHS_host_mm3", "saddle_mm3", "welds_mm3"}
    assert max(abs(value) for value in errors.values()) < 5.0
    assert report["mesh"]["active_elements"] == 29296


def test_rounded_fea_report_has_two_converged_load_distributions():
    report = json.loads(BASELINE_REPORT.read_text(encoding="utf-8"))
    assert report["study"] == "front_arm_v8_rounded_joint_fea_screen_v1"
    assert report["status"] == "rounded_voxel_explicit_weld_screen_completed_mesh_convergence_pending"
    assert len(report["load_cases"]) == 2
    assert {case["distribution"] for case in report["load_cases"]} == {"one_side_full", "symmetric_half_each"}
    for case in report["load_cases"]:
        assert case["relative_residual"] < 2e-7
        assert case["force_balance_error_percent"] < 1e-5
        assert case["maximum_displacement_mm"] > 0
        assert case["cg_iterations"] < case["cg_iteration_limit"]


def test_rounded_fea_report_has_no_weld_allowable_or_pass_fail():
    report = json.loads(BASELINE_REPORT.read_text(encoding="utf-8"))
    weld_rows = [row for row in report["stress_results"] if row["part"] == "fillet_weld_solid"]
    assert weld_rows
    assert all(row["weld_allowable_MPa"] is None for row in weld_rows)
    assert all(row["weld_pass_fail"] is None for row in weld_rows)
    assert all(value is False for value in report["authorization"].values())


def test_rounded_report_records_staircase_boundary_approximation():
    report = json.loads(BASELINE_REPORT.read_text(encoding="utf-8"))
    method = report["mesh"]["rounded_boundary_treatment"].lower()
    assert "staircase" in method
    assert "not exact" in method
    assert report["mesh"]["host_saddle_direct_contact"].startswith("No shared nodes")


def test_rounded_cell_classifier_identifies_host_saddle_weld_and_void(monkeypatch):
    module = _load_solver(monkeypatch)
    classify = module.cell_material_rounded
    # RHS wall, on a flat side section.
    assert classify(10.0, 37.0, 0.0, 9.0, 11.0, 36.0, 38.0, -1.0, 1.0)[0] == 1
    # Solid saddle leg outside the RHS side wall.
    assert classify(10.0, 45.0, 25.0, 9.0, 11.0, 44.0, 46.0, 24.0, 26.0)[0] == 2
    # Lower triangular fillet at a side leg.
    mat, fraction = classify(14.0, 39.0, 17.0, 13.0, 15.0, 38.0, 40.0, 16.0, 18.0)
    assert mat == 3 and 0.0 < fraction <= 1.0
    # Interior void and space outside the joint.
    assert classify(10.0, 0.0, 0.0, 9.0, 11.0, -1.0, 1.0, -1.0, 1.0)[0] == 0
    assert classify(10.0, 60.0, 0.0, 9.0, 11.0, 59.0, 61.0, -1.0, 1.0)[0] == 0


def test_rounded_mesh_builder_preserves_separate_host_saddle_and_explicit_welds(monkeypatch):
    module = _load_solver(monkeypatch)
    mesh = module.fe.build_mesh()
    counts = mesh["material_counts"]
    assert counts["RHS_host"] > 0
    assert counts["V8_saddle"] > 0
    assert counts["fillet_weld"] > 0
    assert mesh["fractional_weld_elements"] > 0
    assert "not fused" in mesh["split_interface_policy"]
    assert max(abs(v) for v in module.mesh_volumes(mesh).values()) > 0


def test_load_vector_distributes_high_load_to_existing_m5_patch(monkeypatch):
    module = _load_solver(monkeypatch)
    mesh = module.fe.build_mesh()
    force, patches = module.fe.load_vector(mesh, module.fe.F_HIGH, "one_side_full")
    assert abs(force[0::3].sum() - module.fe.F_HIGH) < 1e-6
    assert len(patches) == 1
    assert patches[0]["area_mm2"] > 0
    assert abs(patches[0]["force_N"] - module.fe.F_HIGH) < 1e-8


def test_aborted_14mm_mesh_attempt_is_recorded_as_preflight_only_not_fea():
    report = json.loads(FINE_PREFLIGHT_ONLY.read_text(encoding="utf-8"))
    assert report["status"] == "rounded_voxel_mesh_preflight_only_no_solve"
    assert report["load_cases"] == []
    assert report["stress_results"] == []
    assert report["mesh"]["active_elements"] == 180904
    assert report["authorization"]["structural_design_approval"] is False
