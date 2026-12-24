import json
import math
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDER = runpy.run_path(str(ROOT / "simulation/experiments/mechanical-design/build_tr24x5_v3_interface_load_evidence_register_v1.py"))
RESULT = json.loads((ROOT / "simulation/results/tr24x5_v3_interface_load_evidence_register_v1/tr24x5_v3_interface_load_evidence_register_v1.json").read_text())


def _assert_nested_numeric_close(actual, expected, path="$", *, rel_tol=1e-12, abs_tol=1e-12):
    """Compare rebuilt JSON with tolerance for floating-point solver round-off."""
    if isinstance(expected, dict):
        assert isinstance(actual, dict), path
        assert actual.keys() == expected.keys(), path
        for key in expected:
            _assert_nested_numeric_close(
                actual[key], expected[key], f"{path}.{key}", rel_tol=rel_tol, abs_tol=abs_tol
            )
    elif isinstance(expected, list):
        assert isinstance(actual, list), path
        assert len(actual) == len(expected), path
        for index, (actual_item, expected_item) in enumerate(zip(actual, expected)):
            _assert_nested_numeric_close(
                actual_item, expected_item, f"{path}[{index}]", rel_tol=rel_tol, abs_tol=abs_tol
            )
    elif isinstance(expected, float):
        assert isinstance(actual, (int, float)) and not isinstance(actual, bool), path
        assert math.isclose(actual, expected, rel_tol=rel_tol, abs_tol=abs_tol), path
    else:
        assert actual == expected, path


def test_v3_cross_shaft_geometry_matches_current_assembly_but_only_as_beam_evidence():
    audit = RESULT["geometry_applicability_audit"]["v3_cross_shaft_screen"]
    assert audit["geometry_match_to_v3_assembly"] is True
    assert audit["source_length_mm"] == 516.5
    assert audit["source_support_stations_x_mm"] == [-420.0, -250.0, -236.0, -20.0]
    assert audit["reuse_scope"] == "PRELIMINARY_SIGNED_BEAM_REACTION_EVIDENCE_ONLY"
    assert RESULT["candidate_cross_shaft_load_cases"]["case_count"] == 4
    assert all(case["interface_wrench_population_authorized"] is False for case in RESULT["candidate_cross_shaft_load_cases"]["cases"])


def test_legacy_bearing_screen_is_not_mixed_into_current_v3_cross_shaft_cases():
    legacy = RESULT["geometry_applicability_audit"]["legacy_bearing_screen"]
    assert legacy["screw_support_geometry_matches_v3"] is True
    assert legacy["motor_input_geometry_matches_v3"] is True
    assert legacy["cross_shaft_geometry_matches_v3"] is False
    assert legacy["source_cross_shaft_length_mm"] == 496.0
    assert legacy["v3_cross_shaft_length_mm"] == 516.5
    assert legacy["cross_shaft_length_difference_mm"] == 20.5
    assert "LEGACY LOAD BASIS UNRECONCILED" in legacy["reuse_scope"]
    assert legacy["cross_shaft_reuse"].startswith("EXCLUDED_GEOMETRY_SPAN_MISMATCH")


def test_nine_bearing_feet_have_no_synthetic_six_component_wrenches():
    feet = RESULT["bearing_foot_interface_inventory"]
    assert len(feet) == 9
    assert {x["interface_id"] for x in feet} == {
        "screw_1_fixed_7204_db_o_pair", "screw_1_floating_nu204",
        "screw_2_fixed_7204_db_o_pair", "screw_2_floating_nu204",
        "cross_shaft_left_nu204", "cross_shaft_central_7204_db_o",
        "cross_shaft_right_nu204", "motor_input_6204_locating_support",
        "motor_input_nu204_floating_support",
    }
    for foot in feet:
        wrench = foot["six_component_wrench"]
        assert wrench["status"] == "NOT_ESTABLISHED"
        assert all(value is None for value in wrench["force_N"].values())
        assert all(value is None for value in wrench["moment_Nm"].values())


def test_four_standoffs_keep_both_joint_wrenches_unassigned():
    stands = RESULT["standoff_interface_inventory"]
    assert len(stands) == 4
    for stand in stands:
        for key in ("plate_to_standoff_wrench", "standoff_to_portal_frame_wrench"):
            wrench = stand[key]
            assert wrench["status"] == "NOT_ESTABLISHED"
            assert all(v is None for v in wrench["force_N"].values())
            assert all(v is None for v in wrench["moment_Nm"].values())


def test_portal_floor_reactions_are_not_module_standoff_reactions():
    portal = RESULT["other_load_evidence"]["portal_frame_support_reactions"]
    assert portal["case_count"] == 162
    assert portal["support_positions_match_module_standoffs"] is False
    assert "different physical boundary" in portal["use_restriction"]


def test_incomplete_load_governance_blocks_fea_and_connection_dimensioning():
    gate = RESULT["completion_gate"]
    assert gate["load_action_register_complete"] is False
    assert gate["load_combinations_authorized"] is False
    assert gate["connection_dimensioning_authorized"] is False
    assert gate["local_plate_fea_authorized"] is False
    assert gate["decision"] == "DO_NOT_POPULATE_FEA_WITH_SYNTHETIC_OR_MIXED_SOURCE_LOADS"


def test_builder_fails_closed_and_rebuilds_same_structural_inventory():
    rebuilt = BUILDER["build_register"]()
    assert rebuilt["status"] == RESULT["status"]
    assert rebuilt["completion_gate"] == RESULT["completion_gate"]
    _assert_nested_numeric_close(rebuilt["geometry_applicability_audit"], RESULT["geometry_applicability_audit"])
