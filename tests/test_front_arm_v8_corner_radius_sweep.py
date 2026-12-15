import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_corner_radius_sweep_v1.py"
RHS_REPORT = ROOT / "cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json"
WELD_REPORT = ROOT / "cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json"


def _module():
    spec = importlib.util.spec_from_file_location("front_arm_v8_corner_radius_sweep", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _reports():
    return json.loads(RHS_REPORT.read_text()), json.loads(WELD_REPORT.read_text())


def test_default_sweep_reproduces_legacy_weld_path_and_bead_volume():
    module = _module()
    rhs, weld = _reports()
    report = module.analyze(rhs, weld)
    assert report["status"] == "parametric_geometric_sensitivity_only"
    assert report["scenario_generation"]["radius_over_wall_factors"] == [0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0]
    assert report["legacy_geometry_consistency"]["legacy_path_and_bead_volume_reproduced"] is True
    legacy = next(row for row in report["scenarios"] if math.isclose(row["outer_corner_radius_mm"], 4.5))
    assert legacy["available_return_length_each_mm"] == 21.5
    assert legacy["total_C_weld_path_both_sides_mm"] == 130.0
    assert legacy["ideal_triangular_bead_volume_mm3_at_assumed_leg"] == 585.0


def test_larger_outer_radius_reduces_straight_return_availability():
    module = _module()
    rhs, weld = _reports()
    reference = module.load_reference(rhs, weld)
    small = module.evaluate_radius(reference, 2.25)
    large = module.evaluate_radius(reference, 13.5)
    assert small["available_return_length_each_mm"] > large["available_return_length_each_mm"]
    assert small["total_C_weld_path_both_sides_mm"] > large["total_C_weld_path_both_sides_mm"]
    assert small["ideal_triangular_bead_volume_mm3_at_assumed_leg"] > large["ideal_triangular_bead_volume_mm3_at_assumed_leg"]


def test_explicit_radius_list_adds_legacy_baseline_for_comparison():
    module = _module()
    rhs, weld = _reports()
    report = module.analyze(rhs, weld, [0.0, 9.0])
    assert report["scenario_generation"]["explicit_radius_scenarios_mm"] == [0.0, 9.0]
    assert report["scenario_generation"]["legacy_baseline_radius_added_when_missing_mm"] == 4.5
    assert [row["outer_corner_radius_mm"] for row in report["scenarios"]] == [0.0, 4.5, 9.0]


def test_invalid_radius_is_rejected():
    module = _module()
    rhs, weld = _reports()
    reference = module.load_reference(rhs, weld)
    for invalid in (-1.0, float("nan"), True):
        try:
            module.evaluate_radius(reference, invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid radius was accepted: {invalid!r}")


def test_radius_that_eliminates_all_rounded_rectangle_flats_is_rejected():
    module = _module()
    rhs, weld = _reports()
    reference = module.load_reference(rhs, weld)
    try:
        module.evaluate_radius(reference, 38.0)
    except ValueError as exc:
        assert "no straight side/crown flats" in str(exc)
    else:
        raise AssertionError("geometrically impossible radius was accepted")


def test_sweep_keeps_all_engineering_authorizations_false():
    module = _module()
    rhs, weld = _reports()
    authorization = module.analyze(rhs, weld)["authorization"]
    assert authorization
    assert all(value is False for value in authorization.values())
