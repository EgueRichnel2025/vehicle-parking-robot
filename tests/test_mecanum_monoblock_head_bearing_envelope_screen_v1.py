"""Tests for the projected head/washer bearing-envelope screen."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_head_bearing_envelope_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def scenario(interface, diameter, margin):
    return next(
        row for row in interface["scenarios"]
        if row["illustrative_head_or_washer_envelope_diameter_mm"] == diameter
        and row["minimum_planar_edge_margin_mm"] == margin
    )


def test_all_sixteen_interfaces_and_144_reference_sites_are_checked():
    data = report()
    assert data["counts"] == {"monoblocks": 16, "side_plates": 16, "candidate_sites": 144}
    assert len(data["interfaces"]) == 16
    assert all(row["candidate_site_count"] == 9 for row in data["interfaces"])


def test_four_millimetre_head_envelope_only_passes_at_half_millimetre_margin():
    data = report()
    row = next(
        item for item in data["aggregate_scenarios"]
        if item["illustrative_head_or_washer_envelope_diameter_mm"] == 4.0
        and item["minimum_planar_edge_margin_mm"] == 0.5
    )
    assert row["candidate_sites_with_head_support"] == 144
    assert row["interfaces_with_all_nine_supported"] == 16


def test_one_millimetre_margin_eliminates_four_millimetre_head_support():
    data = report()
    row = next(
        item for item in data["aggregate_scenarios"]
        if item["illustrative_head_or_washer_envelope_diameter_mm"] == 4.0
        and item["minimum_planar_edge_margin_mm"] == 1.0
    )
    assert row["candidate_sites_with_head_support"] == 0


def test_five_to_eight_millimetre_head_envelopes_do_not_fit_any_reference_site():
    data = report()
    for item in data["aggregate_scenarios"]:
        diameter = item["illustrative_head_or_washer_envelope_diameter_mm"]
        if diameter >= 5.0:
            assert item["candidate_sites_with_head_support"] == 0
            assert item["interfaces_with_any_supported"] == 0


def test_head_support_is_monotonic_with_diameter_and_edge_margin():
    data = report()
    for margin in data["scenario_inputs"]["planar_edge_margins_mm"]:
        values = [
            next(item["candidate_sites_with_head_support"] for item in data["aggregate_scenarios"]
                 if item["illustrative_head_or_washer_envelope_diameter_mm"] == diameter
                 and item["minimum_planar_edge_margin_mm"] == margin)
            for diameter in data["scenario_inputs"]["illustrative_head_or_washer_envelope_diameters_mm"]
        ]
        assert values == sorted(values, reverse=True)
    for diameter in data["scenario_inputs"]["illustrative_head_or_washer_envelope_diameters_mm"]:
        values = [
            next(item["candidate_sites_with_head_support"] for item in data["aggregate_scenarios"]
                 if item["illustrative_head_or_washer_envelope_diameter_mm"] == diameter
                 and item["minimum_planar_edge_margin_mm"] == margin)
            for margin in data["scenario_inputs"]["planar_edge_margins_mm"]
        ]
        assert values == sorted(values, reverse=True)


def test_every_site_reports_a_boolean_fit_result_for_every_scenario():
    data = report()
    for interface in data["interfaces"]:
        for item in interface["scenarios"]:
            assert len(item["candidate_sites"]) == 9
            assert all(isinstance(site["head_envelope_fits_common_planar_face"], bool)
                       for site in item["candidate_sites"])


def test_report_explicitly_describes_conservative_full_disk_method():
    data = report()
    interpretation = " ".join(data["interpretation"])
    assert "full circular planar footprint" in interpretation
    assert "not a detailed annular head-contact pressure model" in interpretation


def test_no_hardware_or_structural_approval_is_granted():
    assert report()["authorizations"] == {
        "head_or_washer_hardware_selected": False,
        "head_seat_or_counterbore_defined": False,
        "tool_access_validated": False,
        "blind_thread_feasibility_validated": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_status_remains_geometry_only():
    assert report()["status"] == "HEAD_BEARING_ENVELOPE_GEOMETRY_SCREEN_COMPLETED_NO_HARDWARE_SELECTED"
