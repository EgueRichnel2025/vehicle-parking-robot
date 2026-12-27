"""Tests for the annular and nine-lobe external clamp-cap geometry screen."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_annular_clamp_cap_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def cap_style(name):
    return next(row for row in report()["cap_style_aggregate"] if row["cap_style"] == name)


def head_scenario(style, diameter):
    return next(
        row for row in cap_style(style)["head_envelope_scenarios"]
        if row["illustrative_head_or_washer_envelope_diameter_mm"] == diameter
    )


def thickness(value):
    return next(
        row for row in report()["axial_thickness_sweep"]
        if row["cap_thickness_per_side_mm"] == value
    )


def test_all_sixteen_interfaces_and_144_reference_holes_are_screened():
    data = report()
    assert data["counts"] == {
        "monoblocks": 16,
        "side_plates": 16,
        "interfaces": 16,
        "reference_holes_per_cap": 9,
        "reference_centres_total": 144,
    }


def test_each_cap_style_is_a_single_connected_planform():
    for style in report()["cap_style_aggregate"]:
        assert style["connected_planform_regions_minimum"] == 1
        assert style["connected_planform_regions_maximum"] == 1


def test_full_annular_bridge_has_large_unsupported_spans():
    style = cap_style("full_annular_bridge")
    assert 0.40 <= style["minimum_underside_supported_fraction"] <= 0.43
    assert 0.40 <= style["maximum_underside_supported_fraction"] <= 0.43


def test_nine_lobe_radius_4_5_supports_six_millimetre_heads_only():
    assert head_scenario("nine_lobe_cap_r4.5mm", 6.0)["sites_with_head_envelope"] == 144
    assert head_scenario("nine_lobe_cap_r4.5mm", 8.0)["sites_with_head_envelope"] == 0


def test_nine_lobe_radius_5_supports_eight_millimetre_heads_at_all_sites():
    style = cap_style("nine_lobe_cap_r5.0mm")
    assert style["minimum_underside_supported_fraction"] >= 0.88
    assert style["connected_planform_regions_minimum"] == 1
    eight = head_scenario("nine_lobe_cap_r5.0mm", 8.0)
    assert eight["sites_with_head_envelope"] == 144
    assert eight["interfaces_with_all_nine"] == 16


def test_nine_lobe_radius_5_has_only_small_central_aperture_intrusion():
    style = cap_style("nine_lobe_cap_r5.0mm")
    assert 0.15 <= style["maximum_central_aperture_intrusion_mm"] <= 0.20


def test_nine_lobe_radius_6_supports_ten_millimetre_head_but_encroaches_more():
    style = cap_style("nine_lobe_cap_r6.0mm")
    ten = head_scenario("nine_lobe_cap_r6.0mm", 10.0)
    assert ten["sites_with_head_envelope"] == 144
    assert style["maximum_central_aperture_intrusion_mm"] > 1.0


def test_nine_lobe_cap_does_not_claim_twelve_millimetre_head_clearance():
    for style in ("nine_lobe_cap_r4.5mm", "nine_lobe_cap_r5.0mm", "nine_lobe_cap_r6.0mm"):
        assert head_scenario(style, 12.0)["sites_with_head_envelope"] == 0


def test_one_point_five_millimetre_caps_fit_axially_but_with_tight_margin():
    row = thickness(1.5)
    assert row["axial_package_fits"]
    assert abs(row["resulting_maximum_axial_width_mm"] - 43.741875767707825) < 1e-6
    assert 0.25 <= row["remaining_axial_margin_mm"] <= 0.27


def test_one_point_seven_five_millimetre_caps_exceed_the_axial_package():
    row = thickness(1.75)
    assert not row["axial_package_fits"]
    assert row["remaining_axial_margin_mm"] < 0


def test_one_point_two_five_millimetre_caps_leave_more_package_margin():
    row = thickness(1.25)
    assert row["axial_package_fits"]
    assert 0.75 <= row["remaining_axial_margin_mm"] <= 0.77


def test_nine_lobe_caps_remain_inside_tread_radial_envelope():
    package = report()["radial_package"]
    assert package["maximum_nine_lobe_cap_radius_mm"] < package["nominal_tread_radius_mm"]
    assert package["maximum_nine_lobe_cap_radius_mm"] < 32.0


def test_no_cap_or_structural_architecture_is_authorized():
    assert report()["authorizations"] == {
        "annular_cap_architecture_selected": False,
        "nine_lobe_cap_architecture_selected": False,
        "fastener_family_selected": False,
        "cap_stiffness_validated": False,
        "joint_capacity_validated": False,
        "loaded_motion_authorized": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_result_is_geometry_only():
    assert report()["status"] == "ANNULAR_AND_NINE_LOBE_CLAMP_CAP_GEOMETRY_SCREEN_COMPLETED_NO_STRUCTURAL_RELEASE"
