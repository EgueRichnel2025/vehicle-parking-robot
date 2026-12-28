"""Tests for the axial package budget of outboard fastener-head envelopes."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_fastener_head_axial_budget_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def scenario(head_thickness, floor):
    return next(
        row for row in report()["scenarios"]
        if row["illustrative_head_thickness_mm"] == head_thickness
        and row["minimum_remaining_cap_floor_mm"] == floor
    )


def test_base_package_is_measured_from_sixteen_cap_monoblock_plate_interfaces():
    data = report()
    base = data["base_package"]
    assert abs(base["measured_existing_axial_width_mm"] - 43.24187710881233) < 1e-6
    assert base["package_limit_mm"] == 44.0
    assert abs(base["remaining_axial_margin_without_heads_mm"] - 0.7581228911876678) < 1e-6


def test_head_envelope_has_full_site_support():
    seat = report()["head_seat_geometry"]
    assert seat["illustrative_head_diameter_mm"] == 8.0
    assert seat["eight_mm_head_envelope_sites_supported"] == 144
    assert seat["total_reference_sites"] == 144


def test_counterbore_envelope_fits_inside_the_five_mm_cap_lobe():
    seat = report()["head_seat_geometry"]
    assert seat["illustrative_counterbore_diameter_mm"] == 8.4
    assert abs(seat["radial_head_to_counterbore_clearance_mm"] - 0.2) < 1e-9
    assert abs(seat["counterbore_to_lobe_radial_margin_mm"] - 0.8) < 1e-9


def test_head_without_recess_has_only_0379mm_projection_per_side():
    base = report()["base_package"]
    assert abs(base["maximum_external_head_protrusion_per_side_without_recess_mm"] - 0.3790614455938339) < 1e-6


def test_one_mm_head_with_075mm_recess_and_05mm_floor_fits():
    row = scenario(1.0, 0.5)
    assert row["maximum_counterbore_depth_mm"] == 0.75
    assert row["external_head_protrusion_per_side_mm"] == 0.25
    assert row["axial_package_fits"]
    assert abs(row["resulting_axial_width_mm"] - 43.74187710881233) < 1e-6
    assert 0.25 < row["remaining_axial_margin_mm"] < 0.27


def test_one_point_25mm_head_with_05mm_floor_exceeds_package():
    row = scenario(1.25, 0.5)
    assert not row["axial_package_fits"]
    assert abs(row["remaining_axial_margin_mm"] + 0.24187710881233215) < 1e-6


def test_one_mm_head_with_075mm_minimum_floor_exceeds_package():
    row = scenario(1.0, 0.75)
    assert not row["axial_package_fits"]
    assert row["maximum_counterbore_depth_mm"] == 0.5


def test_half_mm_floor_limits_head_thickness_to_about_1129mm():
    assert abs(report()["maximum_head_thickness_at_floor_0_5mm_mm"] - 1.129061445593834) < 1e-9


def test_thicker_head_envelopes_never_improve_package_margin_for_same_floor():
    data = report()
    for floor in (0.5, 0.75, 1.0):
        values = [
            row["remaining_axial_margin_mm"]
            for row in sorted(
                (item for item in data["scenarios"] if item["minimum_remaining_cap_floor_mm"] == floor),
                key=lambda item: item["illustrative_head_thickness_mm"],
            )
        ]
        assert values == sorted(values, reverse=True)


def test_no_fastener_or_counterbore_is_selected_or_structurally_released():
    assert report()["authorizations"] == {
        "head_geometry_selected": False,
        "counterbore_geometry_released": False,
        "minimum_cap_floor_structurally_justified": False,
        "fastener_standard_selected": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_report_status_is_only_a_package_budget_screen():
    assert report()["status"] == "OUTBOARD_HEAD_AXIAL_BUDGET_SCREEN_COMPLETED_NO_HARDWARE_SELECTED"
