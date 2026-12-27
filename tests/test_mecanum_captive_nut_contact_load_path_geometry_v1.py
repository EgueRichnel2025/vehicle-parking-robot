"""Regression tests for the V4 Mecanum stack contact/load-path geometry audit."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_contact_load_path_geometry_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_v4_contact_audit_covers_all_interfaces_and_seat_sites():
    data = report()
    assert data["status"] == "V4_STACK_CONTACT_PATCHES_MEASURED_GEOMETRY_ONLY"
    assert data["counts"] == {
        "interfaces": 16,
        "fastener_sites": 144,
        "plate_to_monoblock_interfaces": 16,
        "monoblock_to_cap_interfaces": 16,
        "head_to_sideplate_seats": 144,
        "nut_to_cap_seats": 144,
    }


def test_all_four_nominal_bearing_interfaces_have_positive_projected_area():
    summary = report()["summary"]
    keys = (
        "plate_to_monoblock_bearing_area_mm2",
        "monoblock_to_cap_bearing_area_mm2",
        "bolt_head_to_sideplate_bearing_area_per_fastener_mm2",
        "captive_nut_to_cap_seat_bearing_area_per_fastener_mm2",
    )
    for key in keys:
        values = summary[key]
        assert values["minimum_mm2"] > 0.0
        assert values["mean_mm2"] >= values["minimum_mm2"]
        assert values["maximum_mm2"] >= values["mean_mm2"]


def test_fastener_clearances_are_explicit_contact_sequence_gaps():
    data = report()["clearance_and_contact_sequence"]
    assert abs(data["fastener_shank_radial_clearance_mm"] - 0.1) < 1e-9
    assert abs(data["head_radial_counterbore_clearance_mm"] - 0.2) < 1e-9
    assert abs(data["nut_to_pocket_clearance_per_flat_mm"] - 0.05) < 1e-9
    assert abs(data["nominal_nut_axial_free_clearance_mm"] - 0.1) < 1e-9
    assert "requires relative motion to consume the clearance" in data["interpretation_shank"]
    assert "begins only after angular clearance is taken up" in data["interpretation_hex"]
    assert abs(data["nominal_rigid_hex_total_angular_backlash_deg"] - 3.858086) < 1e-5


def test_contact_coverage_ratios_are_reported_for_each_bearing_interface():
    coverage = report()["summary"]["contact_coverage_of_smaller_planar_face"]
    assert 0.95 < coverage["plate_to_monoblock"]["mean"] < 0.97
    assert 0.84 < coverage["monoblock_to_cap"]["mean"] < 0.86
    assert 0.97 < coverage["bolt_head_to_sideplate_seat"]["mean"] < 0.99
    assert 0.82 < coverage["captive_nut_to_cap_seat"]["mean"] < 0.85


def test_each_interface_records_complete_face_and_seat_coverage():
    data = report()
    assert len(data["interfaces"]) == 16
    for interface in data["interfaces"]:
        assert interface["fastener_sites"] == 9
        assert interface["plate_to_monoblock_projected_bearing_area_mm2"] > 0
        assert interface["monoblock_to_cap_projected_bearing_area_mm2"] > 0
        assert len(interface["seat_contacts"]) == 9
        for site in interface["seat_contacts"]:
            assert site["head_to_sideplate_projected_bearing_area_mm2"] > 0
            assert site["nut_to_cap_projected_bearing_area_mm2"] > 0
            assert site["head_to_sideplate_seat_plane_deviation_mm"] <= 1e-3
            assert site["nut_to_cap_seat_plane_deviation_mm"] <= 1e-3


def test_geometry_audit_does_not_authorize_a_structural_joint():
    auth = report()["authorizations"]
    assert all(value is False for value in auth.values())
