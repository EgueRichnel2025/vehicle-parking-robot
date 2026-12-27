import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_external_spider_reinforcement_candidate_v1.json"


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_external_spider_candidate_is_not_accepted_due_to_interference() -> None:
    report = load_report()
    assert report["status"] == "EXTERNAL_SPIDER_GEOMETRY_REQUIRES_REDESIGN"
    assert report["collision_screen"]["reinforcement_to_existing_mecanum_components"]["surface_intersection_object_pairs"] == 432


def test_reinforcement_exceeds_tread_envelope_by_reported_amount() -> None:
    geometry = load_report()["geometry"]
    assert geometry["maximum_reinforcement_outer_diameter_mm"] > geometry["nominal_tread_envelope_diameter_mm"]
    assert 0.07 < geometry["actual_reinforcement_radial_overshoot_beyond_tread_envelope_mm"] < 0.08
    assert geometry["reinforcement_outer_envelope_passes"] is False


def test_axial_width_remains_inside_44mm_reference_package() -> None:
    geometry = load_report()["geometry"]
    assert geometry["total_axial_wheel_width_mm"] < geometry["axial_packaging_limit_mm"]
    assert 3.2 < geometry["remaining_axial_margin_mm"] < 3.3


def test_new_roller_bores_and_pins_use_inboard_support_sizing_case() -> None:
    geometry = load_report()["geometry"]
    assert geometry["rollers"] == 72
    assert geometry["new_axle_pins"] == 72
    assert abs(geometry["roller_bore_diameter_mm"] - 8.088530451232796) < 1e-9
    assert abs(geometry["roller_pin_diameter_mm"] - 7.888530451232796) < 1e-9
    assert abs(geometry["roller_pin_length_mm"] - 30.493245276417486) < 1e-9


def test_replacement_pins_clear_rebored_rollers() -> None:
    screen = load_report()["collision_screen"]["replacement_pin_to_rebored_roller"]
    assert screen["surface_intersection_object_pairs"] == 0


def test_candidate_does_not_claim_a_validated_load_path_or_release() -> None:
    report = load_report()
    auth = report["authorizations"]
    assert auth["carrier_load_path_validated"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release_authorized"] is False
