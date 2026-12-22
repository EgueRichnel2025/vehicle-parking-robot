import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_wide_guide_packaging_screen_v1.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def candidate(report, axis, pitch):
    return next(x for x in report["candidate_results"] if x["axis"] == axis and x["center_spacing_mm"] == pitch)


def test_screen_contains_both_axes_and_ten_spacing_candidates():
    report = load_report()
    assert len(report["candidate_results"]) == 20
    assert {x["axis"] for x in report["candidate_results"]} == {"X", "Y"}
    assert report["method"]["pitches_mm"] == [30, 50, 75, 100, 120, 130, 150, 184, 200, 245]


def test_longitudinal_guide_pairs_are_blocked_by_the_moving_pivot_or_nominal_envelope():
    report = load_report()
    for pitch in report["method"]["pitches_mm"]:
        item = candidate(report, "X", pitch)
        assert item["geometric_package_screen_pass"] is False
        assert item["moving_boom_sweep"]["colliding_states"] > 0 or item["static_scene_checks"]["exact_triangle_intersections"] > 0 or not item["within_nominal_x_envelope"]
    assert candidate(report, "X", 30)["moving_boom_sweep"]["exact_triangle_intersections"] > 0


def test_transverse_100mm_pair_is_the_next_packaging_comparator_only():
    report = load_report()
    item = candidate(report, "Y", 100)
    assert item["geometric_package_screen_pass"] is True
    assert item["within_nominal_xy_envelope"] is True
    assert item["static_scene_checks"]["exact_triangle_intersections"] == 0
    assert item["moving_boom_sweep"]["sampled_states"] == 412
    assert item["moving_boom_sweep"]["exact_triangle_intersections"] == 0
    assert item["crossmember_footprint_projection_only"][0]["projected_fraction_on_crossmember"] == 1.0
    assert item["crossmember_footprint_projection_only"][1]["projected_fraction_on_crossmember"] == 1.0
    assert report["recommended_for_next_packaging_iteration"]["center_spacing_mm"] == 100
    assert report["recommended_for_next_packaging_iteration"]["status"] == "PACKAGING_COMPARATOR_ONLY_NOT_AN_ARCHITECTURE_SELECTION"


def test_transverse_120mm_pair_is_clear_but_has_small_outer_margin_and_partial_projection():
    report = load_report()
    item = candidate(report, "Y", 120)
    assert item["moving_boom_sweep"]["exact_triangle_intersections"] == 0
    assert item["within_nominal_xy_envelope"] is True
    assert item["rails"][0]["bounds_mm"][1] == [-190.0, -170.0]
    projection = item["crossmember_footprint_projection_only"]
    assert projection[0]["projected_fraction_on_crossmember"] == 0.75
    assert projection[1]["projected_fraction_on_crossmember"] == 1.0


def test_transverse_130mm_and_larger_exceed_the_current_nominal_envelope():
    report = load_report()
    for pitch in (130, 150, 184, 200, 245):
        item = candidate(report, "Y", pitch)
        assert item["within_nominal_xy_envelope"] is False
        assert item["geometric_package_screen_pass"] is False


def test_mounting_projection_is_not_mistaken_for_contact_or_a_load_path():
    report = load_report()
    host = report["host_geometry"]
    assert host["vertical_gap_to_longeron_top_mm"] == 2.0
    assert host["vertical_gap_to_crossmember_top_mm"] == 8.0
    assert host["physical_section_and_material_verified"] is False
    assert host["rail_footprint_projection_does_not_prove_support"] is True
    for pitch in (100, 120, 130):
        item = candidate(report, "Y", pitch)
        assert all(row["projected_fraction_on_longeron"] == 0.0 for row in item["crossmember_footprint_projection_only"])


def test_historical_moment_reactions_are_labelled_unverified_and_no_authority_is_granted():
    report = load_report()
    assert candidate(report, "Y", 100)["historical_moment_sensitivity"]["ideal_opposing_reaction_per_rail_N"] == 36800.0
    assert candidate(report, "Y", 120)["historical_moment_sensitivity"]["ideal_opposing_reaction_per_rail_N"] == 30666.7
    assert candidate(report, "Y", 245)["historical_moment_sensitivity"]["ideal_opposing_reaction_per_rail_N"] == 15020.4
    assert candidate(report, "Y", 100)["historical_moment_sensitivity"]["verified"] is False
    assert all(value is False for value in report["authorization"].values())
