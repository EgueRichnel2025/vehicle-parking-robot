import math

from src.simulation.mecanum_support_cartridge import InboardSupportCartridgeScenario


def test_cartridge_support_station_preserves_end_face_gap() -> None:
    scenario = InboardSupportCartridgeScenario()
    assert math.isclose(scenario.support_station_mm, 14.246622638208743, abs_tol=1e-9)
    assert math.isclose(scenario.inner_face_gap_mm, 0.25, abs_tol=1e-9)


def test_support_span_matches_inboard_beam_screen() -> None:
    scenario = InboardSupportCartridgeScenario()
    assert math.isclose(scenario.support_span_mm, 28.493245276417486, abs_tol=1e-9)


def test_pin_and_bore_keep_assumed_diametral_clearance() -> None:
    scenario = InboardSupportCartridgeScenario()
    assert math.isclose(scenario.bore_to_pin_diametral_clearance_mm, 0.2, abs_tol=1e-9)
    assert scenario.pin_diameter_mm < scenario.roller_bore_diameter_mm


def test_cartridge_wall_and_tread_clearance_are_positive_in_uniform_load_case() -> None:
    scenario = InboardSupportCartridgeScenario()
    assert math.isclose(scenario.cartridge_radial_wall_mm, 1.9557347743836022, abs_tol=1e-9)
    assert scenario.clearance_to_tread_envelope_mm > 1.5


def test_adjacent_cartridge_envelopes_do_not_overlap_in_radial_screen() -> None:
    scenario = InboardSupportCartridgeScenario()
    assert scenario.adjacent_cartridge_centre_distance_mm > scenario.cartridge_outer_diameter_mm
    assert scenario.adjacent_cartridge_outer_clearance_mm > 13.0


def test_eight_wheel_layout_has_144_conceptual_positions() -> None:
    assert InboardSupportCartridgeScenario().total_cartridge_positions == 144


def test_scenario_never_claims_a_selected_or_released_carrier() -> None:
    report = InboardSupportCartridgeScenario().as_report()
    assert report["bearing_selected"] is False
    assert report["carrier_load_path_validated"] is False
    assert report["structural_release"] is False
    assert report["manufacturing_release_authorized"] is False
