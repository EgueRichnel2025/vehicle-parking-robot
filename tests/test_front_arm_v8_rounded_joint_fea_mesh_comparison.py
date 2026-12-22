import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPARISON = ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_mesh_comparison_v1.json"
MESH_28 = ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh28.json"
MESH_225 = ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh225.json"
LOCAL_FINE = ROOT / "simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh225_localfine.json"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_three_rounded_fea_mesh_levels_exist_and_have_identical_joint_scenario():
    reports = [_read(path) for path in (MESH_28, MESH_225, LOCAL_FINE)]
    assert [r["mesh"]["active_elements"] for r in reports] == [29296, 54472, 112898]
    parameters = [r["geometry_scenario"]["parameters"] for r in reports]
    for item in parameters[1:]:
        assert item == parameters[0]
    assert all(len(r["load_cases"]) == 2 for r in reports)


def test_all_rounded_fea_mesh_levels_have_volume_errors_below_five_percent():
    for path in (MESH_28, MESH_225, LOCAL_FINE):
        report = _read(path)
        errors = report["mesh"]["material_volume_relative_error_percent"]
        assert max(abs(value) for value in errors.values()) < 5.0
        assert report["volume_preflight"]["status"] == "volume_error_within_5_percent"


def test_all_load_cases_converged_and_force_balanced_on_all_three_levels():
    for path in (MESH_28, MESH_225, LOCAL_FINE):
        report = _read(path)
        assert {c["distribution"] for c in report["load_cases"]} == {"one_side_full", "symmetric_half_each"}
        for case in report["load_cases"]:
            assert case["relative_residual"] < 2e-7
            assert case["force_balance_error_percent"] < 1e-5
            assert case["maximum_displacement_mm"] > 0


def test_mesh_comparison_flags_unresolved_peak_stress_sensitivity():
    report = _read(COMPARISON)
    assert report["status"] == "mesh_sensitivity_remains_unresolved"
    assessment = report["last_refinement_assessment"]
    assert assessment["displacement_stable_by_screen"] is True
    assert assessment["peak_stress_stable_by_screen"] is False
    assert assessment["maximum_absolute_peak_stress_delta_percent"] > 10.0
    assert assessment["maximum_absolute_displacement_delta_percent"] < 5.0


def test_weld_and_saddle_peak_increase_on_local_refinement():
    coarse = _read(MESH_225)
    fine = _read(LOCAL_FINE)
    for distribution in ("one_side_full", "symmetric_half_each"):
        ca = next(c for c in coarse["load_cases"] if c["distribution"] == distribution)
        cb = next(c for c in fine["load_cases"] if c["distribution"] == distribution)
        for part in ("V8_saddle", "fillet_weld_solid"):
            a = next(r for r in ca["stress_summary"] if r["part"] == part and r["region"] == "all")
            b = next(r for r in cb["stress_summary"] if r["part"] == part and r["region"] == "all")
            assert b["von_mises_max_gauss_MPa"] > a["von_mises_max_gauss_MPa"]


def test_comparison_report_keeps_manufacturing_and_lifting_approval_false():
    report = _read(COMPARISON)
    assert report["authorization"]["structural_design_approval"] is False
    assert report["authorization"]["weld_code_approval"] is False
    assert report["authorization"]["manufacturing_release_authorized"] is False
    assert report["authorization"]["vehicle_lifting_or_loaded_telescope_operation_authorized"] is False
