import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.csv"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def candidate(name):
    return next(row for row in report()["bearing_candidates"] if row["designation"] == name)


def test_source_reports_use_same_scene_and_load_basis():
    data = report()
    sources = data["source_reports"]
    assert sources["source_scene_sha256_match"] is True
    assert sources["front_load_basis_matches"] is True
    assert sources["rear_load_basis_matches"] is True
    assert len(sources["source_scene_sha256"]) == 64


def test_phase_distribution_is_sourced_and_reconciles():
    data = report()["contact_distribution"]
    assert data["cases_total"] == 324
    assert data["one_active_roller"] == 320
    assert data["two_active_rollers"] == 4
    assert data["more_than_two_active_rollers"] == 0
    assert data["all_equilibrium_screens_pass"] is True
    assert data["wheel_roller_count"] == 9


def test_current_envelope_matches_the_8_49_mm_axial_screen():
    geometry = report()["current_support_envelope"]
    assert math.isclose(geometry["available_axial_length_from_roller_inner_face_to_sideplate_inner_face_mm"], 8.491166341582547, abs_tol=1e-9)
    assert math.isclose(geometry["current_bearing_support_span_mm"], 28.493245276417486, abs_tol=1e-9)
    assert math.isclose(geometry["current_pin_diameter_mm"], 7.888530451232796, abs_tol=1e-9)


def test_mr128zz_fits_radially_but_basic_static_rating_is_below_nominal_reaction():
    row = candidate("EZO MR128ZZ")
    assert (row["bore_or_Fw_mm"], row["outer_diameter_mm"], row["width_mm"]) == (8.0, 12.0, 3.5)
    assert row["static_load_C0_N"] == 274.0
    assert row["static_dynamic_load_sensitivity"]["1.0"]["C0_over_P0_basic_static_ratio"] < 1.0
    assert row["fits_current_nominal_tread_envelope"] is True


def test_hk0808_is_too_close_axially_and_fails_schaeffler_static_factor():
    row = candidate("INA HK0808")
    assert row["fits_current_axial_envelope"] is True
    assert 0.48 < row["axial_margin_to_sideplate_mm"] < 0.50
    assert row["static_dynamic_load_sensitivity"]["1.0"]["C0_over_P0_basic_static_ratio"] < 3.0
    assert row["needle_bearing_static_gate"] == "FAILS_S0_3_AT_NOMINAL"


def test_hk0810_is_only_static_factor_compliant_at_nominal_factor():
    row = candidate("INA HK0810")
    metrics = row["static_dynamic_load_sensitivity"]
    assert row["fits_current_axial_envelope"] is False
    assert math.isclose(row["axial_relayout_required_mm"], 1.508833658417453, abs_tol=1e-9)
    assert metrics["1.0"]["C0_over_P0_basic_static_ratio"] >= 3.0
    assert metrics["1.5"]["C0_over_P0_basic_static_ratio"] < 3.0
    assert metrics["2.0"]["C0_over_P0_basic_static_ratio"] < 3.0


def test_hk0810_relayout_changes_support_span_pin_and_plate_width():
    row = candidate("INA HK0810")
    assert math.isclose(row["support_station_shift_vs_current_mm"], 4.0, abs_tol=1e-9)
    assert math.isclose(row["support_span_growth_vs_current_mm"], 8.0, abs_tol=1e-9)
    assert math.isclose(row["pin_length_growth_vs_current_mm"], 8.0, abs_tol=1e-9)
    assert math.isclose(row["sideplate_normal_translation_required_per_side_mm"], 1.0669065115494878, abs_tol=1e-9)
    assert math.isclose(row["total_wheel_width_growth_if_both_sideplates_move_outward_mm"], 2.1338130230989756, abs_tol=1e-9)


def test_hk0810_boss_wall_competes_with_tread_clearance():
    rows = report()["HK0810_housing_boss_screen"]
    boss13 = next(row for row in rows if row["housing_boss_outer_diameter_mm"] == 13.0)
    boss14 = next(row for row in rows if row["housing_boss_outer_diameter_mm"] == 14.0)
    assert math.isclose(boss13["nominal_wall_around_12mm_cup_mm"], 0.5, abs_tol=1e-9)
    assert boss13["clearance_to_nominal_tread_envelope_mm"] > 0.0
    assert boss13["clearance_to_nominal_tread_envelope_mm"] < 0.25
    assert boss14["clearance_to_nominal_tread_envelope_mm"] < 0.0


def test_hk_bearings_are_radial_only_and_require_engineered_raceway_and_housing():
    data = report()
    for name in ("INA HK0808", "INA HK0810"):
        row = candidate(name)
        assert row["radial_only"] is True
        assert row["requires_hardened_ground_shaft_raceway"] is True
    guidance = data["design_guidance"]
    assert "radial-only" in guidance["Schaeffler_drawn_cup_load_type"]
    assert "h6" in guidance["Schaeffler_direct_raceway"]
    assert "670 HV" in guidance["Schaeffler_direct_raceway"]
    assert "full circumference and full width" in guidance["Schaeffler_drawn_cup_support"]


def test_skf_608_does_not_fit_nominal_radial_tread_envelope():
    row = candidate("SKF 608")
    assert row["outer_diameter_mm"] == 22.0
    assert row["tread_clearance_to_nominal_envelope_mm"] < -3.9
    assert row["fits_current_nominal_tread_envelope"] is False


def test_no_bearing_or_structural_release_is_authorized():
    data = report()
    assert data["status"] == "NO_BEARING_SELECTED_CATALOG_SCREEN_IDENTIFIES_HK0810_AS_RELAYOUT_CANDIDATE_ONLY"
    for key, value in data["authorizations"].items():
        assert value is False, (key, value)
    assert all(row["bearing_selected"] is False for row in data["bearing_candidates"])


def test_csv_contains_each_candidate_at_each_dynamic_sensitivity_factor():
    import csv
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 12
    assert {row["bearing"] for row in rows} == {"EZO MR128ZZ", "INA HK0808", "INA HK0810", "SKF 608"}
    assert {float(row["factor"]) for row in rows} == {1.0, 1.5, 2.0}
