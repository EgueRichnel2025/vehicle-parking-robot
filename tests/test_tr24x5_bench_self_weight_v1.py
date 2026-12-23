"""Tests for consistent self-weight loading on the TR24x5 V2 frame model."""
from __future__ import annotations
import importlib.util
import math
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_SCRIPT = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py"
SCREEN_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bench_self_weight_v1.py"
model = runpy.run_path(str(MODEL_SCRIPT), run_name="tr24x5_self_weight_tests_model")
SPEC = importlib.util.spec_from_file_location("tr24x5_self_weight_screen", SCREEN_SCRIPT)
assert SPEC is not None and SPEC.loader is not None
screen = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(screen)


def specs():
    return (
        model["CROSSHEAD_CANDIDATES"][0],
        model["COLUMN_CANDIDATES"][0],
        model["BASE_CANDIDATES"][0],
    )


def test_consistent_uniform_local_load_vector_contains_axial_shear_and_end_moments():
    vector = model["uniform_member_load_consistent_vector"]([2.0, -3.0, 4.0], 10.0)
    expected = [10.0, -15.0, 20.0, 0.0, -100.0 / 3.0, -25.0, 10.0, -15.0, 20.0, 0.0, 100.0 / 3.0, 25.0]
    assert vector.shape == (12,)
    assert all(math.isclose(float(a), b, rel_tol=0.0, abs_tol=1e-10) for a, b in zip(vector, expected))


def test_default_solver_path_remains_payload_only_and_has_no_self_weight():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base)
    assert result["self_weight_load_applied"] is False
    assert result["self_weight_total_mass_kg"] == 0.0
    assert result["self_weight_centre_of_mass_xyz_mm"] is None
    assert math.isclose(sum(x["reaction_force_N"][2] for x in result["support_reactions"].values()), 7063.2, abs_tol=1e-6)


def test_profile_member_mass_matches_previous_takeoff_for_one_candidate_group():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base, self_weight_density_kg_m3=7850.0)
    expected = 8.2896 + 15.192576 + 18.372768
    assert math.isclose(result["self_weight_total_mass_kg"], expected, rel_tol=0.0, abs_tol=1e-9)
    assert math.isclose(result["self_weight_mass_by_role_kg"]["base_x"] + result["self_weight_mass_by_role_kg"]["base_y"], 18.372768, abs_tol=1e-9)


def test_self_weight_centre_of_mass_is_on_frame_symmetry_axes():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 0.0, "fixed", cross, column, base, self_weight_density_kg_m3=7850.0)
    x, y, z = result["self_weight_centre_of_mass_xyz_mm"]
    assert abs(x) < 1e-9 and abs(y) < 1e-9
    assert 100.0 < z < 1100.0


def test_self_weight_load_is_included_in_global_force_and_moment_equilibrium():
    cross, column, base = specs()
    for boundary in ("pinned", "fixed"):
        for ex in (-120.0, 0.0, 120.0):
            result = model["solve_space_frame"](7063.2, ex, boundary, cross, column, base, self_weight_density_kg_m3=7850.0)
            total_weight = result["self_weight_total_mass_kg"] * 9.80665
            assert math.isclose(sum(r["reaction_force_N"][2] for r in result["support_reactions"].values()), 7063.2 + total_weight, abs_tol=1e-5)
            assert max(abs(v) for v in result["global_force_residual_N"]) < 1e-5
            assert max(abs(v) for v in result["global_moment_residual_Nm"]) < 1e-4


def test_self_weight_screen_covers_all_candidate_combinations_and_balances():
    report = screen.build_report()
    assert report["case_count"] == 162
    assert report["section_combinations"] == 27
    assert report["summary"]["all_vertical_equilibria_pass"] is True
    assert report["summary"]["all_global_equilibria_pass"] is True
    assert math.isclose(report["summary"]["member_mass_range_kg"]["minimum"], 41.854944, abs_tol=1e-9)
    assert math.isclose(report["summary"]["member_mass_range_kg"]["maximum"], 89.042236, abs_tol=1e-9)
    assert report["decision"]["measured_frame_mass_available"] is False
    assert report["decision"]["fabrication_or_loading_authorized"] is False
