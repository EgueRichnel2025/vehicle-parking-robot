import math

from src.simulation.mecanum_inboard_sideplate_pickup import InboardSidePlatePickupScenario


def test_sideplate_hole_centre_matches_existing_diagonal_axle_geometry() -> None:
    scenario = InboardSidePlatePickupScenario()
    assert math.isclose(scenario.hole_centre_radius_mm, 39.034, abs_tol=0.002)


def test_existing_3p2mm_hole_retains_approximately_three_mm_outer_ligament() -> None:
    scenario = InboardSidePlatePickupScenario()
    assert scenario.existing_outer_ligament_mm >= 3.0
    assert math.isclose(scenario.existing_outer_ligament_mm, 3.0658, abs_tol=0.002)


def test_8p0885mm_redesigned_bore_fails_three_mm_outer_ligament_screen() -> None:
    scenario = InboardSidePlatePickupScenario()
    assert math.isclose(scenario.redesigned_outer_ligament_mm, 0.6215, abs_tol=0.002)
    assert not scenario.existing_plate_passes_new_bore_screen


def test_maximum_hole_diameter_at_three_mm_ligament_stays_near_existing_hole() -> None:
    scenario = InboardSidePlatePickupScenario()
    assert math.isclose(scenario.maximum_hole_diameter_at_minimum_ligament_mm, 3.3316, abs_tol=0.003)
    assert scenario.maximum_hole_diameter_at_minimum_ligament_mm < scenario.redesigned_pin_bore_diameter_mm


def test_growing_the_plate_enough_would_exceed_the_tread_envelope() -> None:
    scenario = InboardSidePlatePickupScenario()
    assert math.isclose(scenario.required_plate_outer_radius_mm, 46.0785, abs_tol=0.003)
    assert scenario.required_radius_excess_beyond_tread_mm > 1.8


def test_inboard_pickup_would_need_an_offset_or_different_carrier_topology() -> None:
    scenario = InboardSidePlatePickupScenario()
    assert math.isclose(scenario.required_inward_hole_shift_mm, 2.3785, abs_tol=0.003)
    report = scenario.as_report()
    assert report["roller_axis_relocation_authorized"] is False
    assert report["carrier_load_path_validated"] is False


def test_screen_does_not_authorize_material_or_manufacturing_release() -> None:
    report = InboardSidePlatePickupScenario().as_report()
    assert report["material_strength_validated"] is False
    assert report["structural_release"] is False
    assert report["manufacturing_release_authorized"] is False
