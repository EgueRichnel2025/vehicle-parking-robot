# SPDX-License-Identifier: Apache-2.0
"""Verification tests for the limited analytical portal-member screen."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bench_portal_members_v1.py"
OUT = ROOT / "simulation/results/tr24x5_bench_portal_members_v1"
REPORT = OUT / "tr24x5_bench_portal_members_v1.json"
CROSSHEAD = OUT / "crosshead_section_sweep_v1.csv"
COLUMNS = OUT / "column_section_sweep_v1.csv"

module = runpy.run_path(str(SCRIPT))


def pytest_approx(value, tol=1e-9):
    class Approx:
        def __eq__(self, other):
            return math.isclose(float(other), float(value), rel_tol=tol, abs_tol=tol)
    return Approx()


def test_rhs_properties_are_positive_and_dimensionally_consistent():
    props = module["rhs_properties"](80.0, 60.0, 4.0)
    assert props["area_mm2"] > 0
    assert props["I_bending_mm4"] > 0
    assert props["W_bending_mm3"] == pytest_approx(props["I_bending_mm4"] / 30.0)
    assert props["radius_gyration_min_mm"] > 0


def test_central_point_load_reactions_and_bending_moment_balance():
    result = module["simply_supported_point_load"](7063.2, 940.0, 0.0)
    assert result["left_column_reaction_N"] == pytest_approx(3531.6)
    assert result["right_column_reaction_N"] == pytest_approx(3531.6)
    assert result["left_column_reaction_N"] + result["right_column_reaction_N"] == pytest_approx(7063.2)
    assert result["maximum_bending_moment_Nm"] == pytest_approx(1659.852)


def test_eccentric_point_load_reactions_are_asymmetric_and_balance_force():
    result = module["simply_supported_point_load"](7063.2, 940.0, 120.0)
    assert result["left_column_reaction_N"] == pytest_approx(2629.914893617)
    assert result["right_column_reaction_N"] == pytest_approx(4433.285106383)
    assert result["left_column_reaction_N"] + result["right_column_reaction_N"] == pytest_approx(7063.2)
    assert result["load_line_moment_about_portal_midline_Nm"] == pytest_approx(847.584)


def test_opposite_eccentricities_mirror_the_column_reactions():
    calc = module["simply_supported_point_load"]
    left = calc(7063.2, 940.0, -120.0)
    right = calc(7063.2, 940.0, 120.0)
    assert left["left_column_reaction_N"] == pytest_approx(right["right_column_reaction_N"])
    assert left["right_column_reaction_N"] == pytest_approx(right["left_column_reaction_N"])
    assert left["maximum_bending_moment_Nm"] == pytest_approx(right["maximum_bending_moment_Nm"])


def test_load_and_span_inputs_reject_invalid_values():
    calc = module["simply_supported_point_load"]
    for args in ((0, 940, 0), (-1, 940, 0), (7063, 0, 0), (7063, 940, 470), (7063, 940, -470)):
        try:
            calc(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid load case accepted: {args}")


def test_report_keeps_model_support_reactions_separate_from_portal_column_reactions():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["loads"]["support_cell_reactions_are_not_portal_column_reactions"] is True
    assert data["loads"]["maximum_total_specimen_support_reaction_N_includes_assumed_mechanism_mass"] > data["loads"]["maximum_actuator_payload_force_N"]
    assert data["geometry"]["support_span_under_test_article_mm"] == 280.0
    assert data["geometry"]["crosshead_simple_support_span_mm"] == 940.0


def test_report_uses_the_actual_cad_builder_span_and_sensor_envelope_inputs():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["geometry"]["portal_column_centres_x_mm"] == [-470.0, 470.0]
    assert data["geometry"]["ram_eccentricity_cases_mm"] == [-120.0, 0.0, 120.0]
    assert data["input_basis"]["cad_builder_sha256"]
    assert data["input_basis"]["instrumentation_load_envelope_sha256"]


def test_sensitivity_multipliers_are_not_misrepresented_as_design_factors():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["loads"]["sensitivity_multipliers"] == [1.0, 1.5, 2.0]
    assert data["loads"]["multipliers_are_not_code_or_design_factors"] is True
    assert data["material_benchmark_only"]["material_selected"] is False
    assert data["material_benchmark_only"]["design_allowable_or_code_factor"] is None


def test_crosshead_sweep_contains_all_candidate_load_cases_and_no_pass_release():
    with CROSSHEAD.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5 * 3 * 3
    assert {float(r["eccentricity_mm"]) for r in rows} == {-120.0, 0.0, 120.0}
    assert {float(r["load_multiplier_sensitivity"]) for r in rows} == {1.0, 1.5, 2.0}
    assert all(r["screen_status"] == "ANALYTICAL_BEAM_ONLY_NOT_A_MEMBER_SELECTION" for r in rows)


def test_crosshead_stress_and_deflection_scale_linearly_with_load_multiplier():
    with CROSSHEAD.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    selected = [r for r in rows if r["name"] == "RHS_80x60x4" and float(r["eccentricity_mm"]) == 0.0]
    by_factor = {float(r["load_multiplier_sensitivity"]): r for r in selected}
    assert float(by_factor[2.0]["bending_stress_MPa"]) == pytest_approx(2 * float(by_factor[1.0]["bending_stress_MPa"]))
    assert float(by_factor[2.0]["deflection_at_load_mm"]) == pytest_approx(2 * float(by_factor[1.0]["deflection_at_load_mm"]))


def test_column_sweep_applies_each_multiplier_to_the_reported_axial_load():
    with COLUMNS.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 3 * 2 * 2 * 4
    sample = [r for r in rows if r["name"] == "SHS_60x60x4" and r["column_side"] == "right" and float(r["eccentricity_mm"]) == 120.0]
    assert {float(r["load_multiplier_sensitivity"]) for r in sample} == {1.0, 1.5, 2.0}
    by_factor = {float(r["load_multiplier_sensitivity"]): r for r in sample}
    assert float(by_factor[2.0]["column_axial_load_N"]) == pytest_approx(2 * float(by_factor[1.0]["column_axial_load_N"]))


def test_structural_release_is_explicitly_withheld():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["status"] == "PRELIMINARY_MEMBER_SCREEN_NO_STRUCTURAL_RELEASE"
    assert data["decision"]["status"] == "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING"
    assert "anchor" in " ".join(data["not_analyzed"]).lower()
    assert "fatigue" in " ".join(data["not_analyzed"]).lower()
