import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json"
BUILD_REPORTS = {
    "4x2-baseline": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json",
    "6x3": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1.json",
    "8x4": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1.json",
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
        assert all(row["exact_source_bridge_intersection_volume_mm3"] > 0.0 for row in variant["boss_intersections"])


def test_measured_intersection_matches_0p1_mm_over_the_6_by_8_footprint():
    expected = 6.0 * 8.0 * 0.1
    for variant in read()["variants"]:
        for row in variant["boss_intersections"]:
            assert math.isclose(row["exact_source_bridge_intersection_volume_mm3"], expected, abs_tol=1e-4)
            assert math.isclose(row["boss_gross_block_volume_mm3"], 6.0 * 8.0 * 4.1, rel_tol=1e-12)
            assert math.isclose(row["overlap_volume_fraction_of_boss_percent"], 100.0 * expected / (6.0 * 8.0 * 4.1), abs_tol=1e-5)
            assert row["overlap_is_structural_attachment_rating"] is False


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
        "4.8 mm³", "0.1 mm", "48 mm²", "define a weld throat",
        "physical joint", "No boss-root capacity", "manufacturing release",
    ):
        assert phrase in text
