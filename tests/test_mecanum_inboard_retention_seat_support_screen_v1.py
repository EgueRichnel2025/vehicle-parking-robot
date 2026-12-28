"""Tests for planar inboard side-plate bearing-seat support."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_retention_seat_support_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def scenario(diameter):
    return next(
        row for row in report()["aggregate_scenarios"]
        if row["illustrative_outer_diameter_mm"] == diameter
    )


def test_all_sixteen_inboard_faces_and_144_candidate_seats_are_checked():
    data = report()
    assert data["counts"] == {
        "side_plates": 16,
        "inboard_interfaces": 16,
        "candidate_sites": 144,
    }


def test_55mm_and_larger_annular_seats_are_fully_supported_everywhere():
    for diameter in (5.5, 6.0, 7.0, 8.0, 10.0):
        row = scenario(diameter)
        assert row["candidate_sites_with_full_sampled_annular_seat"] == 144
        assert row["interfaces_with_all_nine_seats"] == 16
        assert row["minimum_supported_fraction"] == 1.0


def test_seven_millimetre_seat_has_more_than_minimal_supported_area():
    row = scenario(7.0)
    assert row["minimum_supported_area_mm2"] >= 15.0
    assert row["minimum_supported_fraction"] == 1.0


def test_eight_millimetre_seat_has_larger_supported_annulus_than_seven():
    assert scenario(8.0)["minimum_supported_area_mm2"] > scenario(7.0)["minimum_supported_area_mm2"]


def test_ten_millimetre_envelope_is_supported_by_the_planar_face():
    row = scenario(10.0)
    assert row["candidate_sites_with_full_sampled_annular_seat"] == 144
    assert row["minimum_supported_area_mm2"] >= 54.0


def test_small_diameters_are_not_accepted_by_the_conservative_grid_screen():
    assert scenario(4.0)["candidate_sites_with_full_sampled_annular_seat"] == 0
    assert scenario(5.0)["candidate_sites_with_full_sampled_annular_seat"] == 0


def test_annular_seat_inner_diameter_and_grid_buffer_are_explicit():
    data = report()
    assert data["parameters"]["hole_diameter_mm"] == 3.2
    assert data["parameters"]["annular_inner_diameter_mm"] == 3.6
    assert 0.35 < data["parameters"]["annular_cell_buffer_mm"] < 0.36
    assert data["parameters"]["grid_step_mm"] == 0.5


def test_full_support_requires_every_sampled_annular_cell_on_the_plate_face():
    text = " ".join(report()["interpretation"])
    assert "every sampled annulus cell lies on the inboard planar side-plate face" in text


def test_no_actual_washer_nut_or_structural_capacity_is_selected():
    assert report()["authorizations"] == {
        "washer_or_nut_seat_selected": False,
        "continuous_bearing_face_proven": False,
        "fastener_selected": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_status_remains_a_geometry_screen():
    assert report()["status"] == "INBOARD_RETENTION_SEAT_GEOMETRY_SCREEN_COMPLETED_NO_HARDWARE_SELECTED"
