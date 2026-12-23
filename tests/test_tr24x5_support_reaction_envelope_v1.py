"""Tests for coherent four-foot reaction extraction from the TR24x5 beam model."""
from __future__ import annotations
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/extract_tr24x5_support_reaction_envelope_v1.py"
SPEC = importlib.util.spec_from_file_location("tr24x5_support_reaction_envelope", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def report():
    return MODULE.build_report()


def test_all_service_sweep_cases_are_preserved_with_four_supports():
    r = report()
    assert r["scope"]["source_main_case_count"] == 162
    assert r["scope"]["cases_by_boundary_condition"] == {"pinned": 81, "fixed": 81}
    assert r["scope"]["support_case_rows"] == 648
    assert all(len(case["supports"]) == 4 for case in r["simultaneous_cases"])


def test_vertical_reaction_equilibrium_passes_in_every_simultaneous_case():
    r = report()
    assert r["scope"]["all_cases_vertical_equilibrium_pass"] is True
    for case in r["simultaneous_cases"]:
        assert abs(case["sum_of_four_vertical_reactions_N"] - case["applied_vertical_payload_N"]) < 1e-6


def test_pinned_and_fixed_support_idealisations_remain_separate():
    r = report()
    for foot in ("front_left", "front_right", "rear_right", "rear_left"):
        pinned = r["component_extrema_by_support_and_boundary_condition"]["pinned"][foot]
        fixed = r["component_extrema_by_support_and_boundary_condition"]["fixed"][foot]
        assert pinned["resultant_peaks"]["moment"]["value_Nm"] < 1e-8
        assert fixed["resultant_peaks"]["moment"]["value_Nm"] > 0.0


def test_component_extrema_keep_governing_case_ids():
    r = report()
    ids = {case["case_id"] for case in r["simultaneous_cases"]}
    for boundary in ("pinned", "fixed"):
        for foot in ("front_left", "front_right", "rear_right", "rear_left"):
            for component in ("Fx_N", "Fy_N", "Fz_N", "Mx_Nm", "My_Nm", "Mz_Nm"):
                extrema = r["component_extrema_by_support_and_boundary_condition"][boundary][foot][component]
                assert extrema["minimum"]["case_id"] in ids
                assert extrema["maximum"]["case_id"] in ids


def test_transverse_offset_cases_are_separate_and_not_in_main_envelope():
    r = report()
    offset = r["out_of_plane_offset_sensitivity_separate"]
    assert offset["source_case_count"] == 18
    assert offset["load_line_eccentricity_y_sensitivity_mm"] == [-50.0, 0.0, 50.0]
    assert offset["status"] == "ILLUSTRATIVE_REFERENCE_SECTION_ONLY_NOT_PART_OF_MAIN_SWEEP"
    assert all(case["load_line_eccentricity_y_mm"] == 0.0 for case in r["simultaneous_cases"])


def test_limits_prevent_anchor_design_or_release_claims():
    r = report()
    assert r["status"] == "SIMULTANEOUS_SUPPORT_REACTION_EXTRACTION_ONLY_NO_ANCHOR_DESIGN"
    assert r["decision"]["anchor_group_actions_approved"] is False
    assert r["decision"]["anchor_or_plate_design_authorized"] is False
    assert r["decision"]["drilling_fabrication_or_loading_authorized"] is False
    assert r["scope"]["all_main_screen_vertical_reactions_nonnegative"] is True
    assert any("must not be assembled" in item for item in r["limitations"])
