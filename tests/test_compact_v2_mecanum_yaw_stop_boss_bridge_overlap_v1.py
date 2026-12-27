import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json"
BUILD_REPORTS = {
    "4x2-baseline": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json",
    "6x3": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1.json",
    "8x4": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1.json",
    "6x3-deep-root-1p5": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1.json",
}
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-yaw-stop-boss-bridge-overlap-v1.md"


def read():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_overlap_audit_is_tied_to_all_three_validated_stop_scenes():
    report = read()
    assert report["status"] == "EXACT_BOOLEAN_STOP_BOSS_BRIDGE_OVERLAP_AUDITED_GEOMETRY_ONLY"
    assert report["all_checks_passed"] is True
    assert all(report["checks"].values())
    assert {item["variant"] for item in report["variants"]} == set(BUILD_REPORTS)
    for item in report["variants"]:
        build = json.loads(BUILD_REPORTS[item["variant"]].read_text())
        assert item["scene_sha256"] == build["output_scene_sha256"]


def test_every_variant_has_sixteen_exact_stop_boss_intersections():
    for variant in read()["variants"]:
        assert variant["module_count"] == 8
        assert variant["fixed_boss_count"] == 16
        assert len(variant["boss_intersections"]) == 16
        assert len(variant["bridge_volume_balance"]) == 8
        assert variant["independent_geometry_validation_passed"] is True
        assert all(row["exact_source_bridge_intersection_volume_mm3"] > 0.0 for row in variant["boss_intersections"])


def test_measured_intersection_matches_each_variants_footprint_times_embed_depth():
    for variant in read()["variants"]:
        embed = variant["nominal_overlap_setting_mm"]
        radial, tangential, height = variant["boss_dimensions_mm"]
        expected = radial * tangential * embed
        assert variant["boss_lower_z_datum_mm"] == -1.0
        assert math.isclose(variant["boss_upper_z_datum_mm"], -1.0 + height)
        for row in variant["boss_intersections"]:
            assert math.isclose(row["exact_source_bridge_intersection_volume_mm3"], expected, abs_tol=1e-3)
            assert math.isclose(row["boss_gross_block_volume_mm3"], radial * tangential * height, rel_tol=1e-12)
            assert row["nominal_boolean_overlap_setting_mm"] == embed
            assert row["overlap_is_structural_attachment_rating"] is False


def test_deep_root_variant_increases_overlap_fifteenfold_without_changing_exposed_boss_volume():
    report = read()
    baseline = next(item for item in report["variants"] if item["variant"] == "6x3")
    deep = next(item for item in report["variants"] if item["variant"] == "6x3-deep-root-1p5")
    assert baseline["nominal_overlap_setting_mm"] == 0.1
    assert deep["nominal_overlap_setting_mm"] == 1.5
    assert deep["nominal_overlap_setting_mm"] / baseline["nominal_overlap_setting_mm"] == 15.0
    assert deep["boss_dimensions_mm"] == [6.0, 8.0, 5.5]
    assert baseline["boss_dimensions_mm"] == [6.0, 8.0, 4.1]
    baseline_net_add = baseline["boss_gross_block_volume_mm3_each"] - baseline["expected_rectangular_intersection_volume_mm3"]
    deep_net_add = deep["boss_gross_block_volume_mm3_each"] - deep["expected_rectangular_intersection_volume_mm3"]
    assert math.isclose(baseline_net_add, deep_net_add, abs_tol=1e-3)
    assert math.isclose(baseline_net_add, 6.0 * 8.0 * 4.0, abs_tol=1e-3)


def test_exact_boolean_union_volume_accounting_closes_for_all_eight_bridges():
    for variant in read()["variants"]:
        assert variant["summary"]["maximum_bridge_union_volume_residual_mm3"] < 0.01
        for row in variant["bridge_volume_balance"]:
            assert row["bosses"] == 2
            assert abs(row["volume_balance_residual_mm3"]) < 0.01
            assert math.isclose(
                row["final_bridge_volume_mm3"],
                row["expected_final_volume_from_boolean_union_mm3"],
                abs_tol=0.01,
            )


def test_boolean_overlap_is_not_misrepresented_as_a_physical_joint_or_capacity():
    report = read()
    auth = report["authorizations"]
    assert auth["exact_geometric_overlap_measured"] is True
    for key in (
        "boss_root_structural_capacity_verified", "bridge_local_capacity_verified",
        "physical_boss_bridge_joint_defined", "impact_capacity_verified",
        "structural_release_authorized", "loaded_yaw_motion_authorized",
        "vehicle_lifting_authorized", "manufacturing_release_authorized",
    ):
        assert auth[key] is False
    assert any("it is not a weld throat" in item for item in report["limitations"])


def test_documentation_keeps_the_boolean_overlap_as_a_geometry_only_allowance():
    text = DOC.read_text(encoding="utf-8")
    for phrase in (
        "4.8 mm³", "72 mm³", "0.1 mm", "1.5 mm", "48 mm²", "15×",
        "define a weld throat", "physical joint", "No boss-root capacity", "manufacturing release",
    ):
        assert phrase in text
