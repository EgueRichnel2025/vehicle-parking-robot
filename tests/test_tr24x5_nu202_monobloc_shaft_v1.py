import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_monobloc_shaft_v1.py"
OUT = ROOT / "simulation/results/tr24x5_nu202_monobloc_shaft_screen_v1"

spec = importlib.util.spec_from_file_location("nu202_monobloc_shaft_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_outer_nu202_journals_match_15x11_catalogue_envelope():
    rows = [r for r in mod.shaft_features() if r["feature"] == "nu202_bearing_journal"]
    assert [(r["x_min_mm"], r["x_max_mm"], r["diameter_mm"]) for r in rows] == [
        (-425.5, -414.5, 15.0),
        (-25.5, -14.5, 15.0),
    ]


def test_each_nu202_inner_ring_is_flanked_by_two_integral_abutment_shoulders():
    rows = [r for r in mod.shaft_features() if r["feature"].endswith("abutment_collar") and r["feature"].startswith("nu202_")]
    assert len(rows) == 4
    assert all(r["diameter_mm"] == 22.0 for r in rows)
    assert all(r["x_max_mm"] - r["x_min_mm"] == pytest.approx(5.0) for r in rows)
    for centre in mod.NU202_JOURNAL_CENTRES_MM:
        j0 = centre - mod.NU202_JOURNAL_WIDTH_MM / 2
        j1 = centre + mod.NU202_JOURNAL_WIDTH_MM / 2
        intervals = sorted((r["x_min_mm"], r["x_max_mm"]) for r in rows
                           if r["x_max_mm"] == pytest.approx(j0) or r["x_min_mm"] == pytest.approx(j1))
        assert intervals == sorted([
            (j0 - mod.NU202_COLLAR_WIDTH_MM, j0),
            (j1, j1 + mod.NU202_COLLAR_WIDTH_MM),
        ])


def test_central_7204_pair_has_two_integral_20x14_seats_and_28mm_abutments():
    features = mod.shaft_features()
    seats = [r for r in features if r["feature"] == "fixed_7204_bearing_journal"]
    collars = [r for r in features if r["feature"] == "fixed_7204_abutment_collar"]
    assert [(r["x_min_mm"], r["x_max_mm"], r["diameter_mm"]) for r in seats] == [
        (-257.0, -243.0, 20.0),
        (-243.0, -229.0, 20.0),
    ]
    assert len(collars) == 2
    assert all(r["diameter_mm"] == 28.0 for r in collars)
    assert all(r["x_max_mm"] - r["x_min_mm"] == pytest.approx(3.0) for r in collars)
    assert mod.FIXED_7204_ABUTMENT_D_MM >= 25.6


def test_section_diameter_changes_at_all_bearing_interfaces():
    expected = {
        -432.0: 18.0, -428.0: 22.0, -420.0: 15.0, -412.0: 22.0, -400.0: 18.0,
        -259.0: 28.0, -250.0: 20.0, -236.0: 20.0, -228.0: 28.0, -220.0: 18.0,
        -32.0: 18.0, -28.0: 22.0, -20.0: 15.0, -12.0: 22.0, -8.0: 18.0,
    }
    for x, diameter in expected.items():
        assert mod.diameter_at(x) == diameter


def test_variable_section_beam_mesh_contains_each_step_boundary():
    samples = mod.solve_beam({}, include_self_weight=True)["moment_samples"]
    xs = {round(row["x_mm"], 6) for row in samples}
    for x in (-430.5, -425.5, -414.5, -409.5, -260.0, -257.0,
              -243.0, -229.0, -226.0, -30.5, -25.5, -14.5, -9.5):
        assert round(x, 6) in xs


def test_all_shoulder_bending_concentration_factors_are_within_correlation_range():
    roots = [r for r in mod.shaft_features() if r["feature"] == "filleted_step_root"]
    assert len(roots) == 12
    for root in roots:
        kt = mod.kt_bending_shoulder(root["D_mm"], root["d_mm"], root["r_mm"])
        assert kt >= 1.0
        assert mod.kt_torsion_shoulder(root["D_mm"], root["d_mm"], root["r_mm"]) is None or root["r_mm"] > 0


def test_monobloc_screen_has_four_load_cases_and_reports_all_notch_roots():
    data = mod.build()
    assert data["status"] == "MONOBLOC_GEOMETRY_CANDIDATE_STRESS_SENSITIVITY_ONLY_NOT_RELEASED"
    assert len(data["load_cases"]) == 4
    assert len(data["step_root_stresses"]) == 48
    for row in data["load_cases"]:
        assert row["maximum_root_vm_MPa_at_Kts3"] > 0
        assert row["maximum_stress_root_x_mm"] in (
            -430.5, -425.5, -414.5, -409.5, -260.0, -257.0, -229.0, -226.0,
            -30.5, -25.5, -14.5, -9.5,
        )
    geometry = data["geometry"]
    assert geometry["fixed_7204_journal_diameter_mm"] == 20.0
    assert geometry["nu202_journal_diameter_mm"] == 15.0
    assert geometry["fixed_7204_abutment_shoulder_diameter_mm"] == 28.0


def test_output_files_are_written_and_json_matches_the_geometry_screen():
    data = mod.build()
    mod.write_outputs(data)
    json_path = OUT / "tr24x5_nu202_monobloc_shaft_screen_v1.json"
    assert json_path.is_file()
    saved = json.loads(json_path.read_text(encoding="utf-8"))
    assert saved["geometry"]["fixed_7204_journal_diameter_mm"] == 20.0
    assert saved["geometry"]["nu202_journal_diameter_mm"] == 15.0
    assert (OUT / "monobloc_shaft_case_summary_v1.csv").is_file()
    assert (OUT / "monobloc_shaft_step_root_stress_v1.csv").is_file()
    assert (OUT / "monobloc_fatigue_sensitivity_v1.csv").is_file()
    assert (OUT / "monobloc_yield_sensitivity_v1.csv").is_file()
