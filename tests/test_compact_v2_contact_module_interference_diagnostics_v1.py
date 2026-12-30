# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_contact_module_interference_diagnostics_v1.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_eight_arm_modules_map_to_eight_distinct_v6_contact_pads():
    report = load_report()
    mapping = report["contact_module_mapping"]
    assert mapping["module_count"] == 8
    assert mapping["unique_v6_pads_used"] == 8
    assert mapping["contact_mesh_count"] == 32
    assert mapping["errors"] == []
    assert len(mapping["modules"]) == 8
    assert all(row["mapping_passed"] for row in mapping["modules"])


def test_contact_side_and_longitudinal_pad_sign_are_consistent():
    report = load_report()
    for row in report["contact_module_mapping"]["modules"]:
        _, sx, sy = row["module"].split("/")
        expected_side = "Left" if sy == "sy-1" else "Right"
        expected_pad = f"{row['module'].split('/')[0]}_{expected_side}_sx{-int(sx[2:]):+d}"
        assert row["wheel_side"] == expected_side
        assert row["v6_pad"] == expected_pad


def test_surface_intersections_are_localized_to_same_platform_modules():
    report = load_report()
    diag = report["interference_classification"]
    relationships = diag["pairs_by_module_relationship"]
    assert diag["unique_surface_intersection_pairs"] == 190
    assert relationships["same_axle_same_wheel_side_different_longitudinal_station"] == 160
    assert relationships["same_axle_same_longitudinal_station_opposite_wheel_sides"] == 30
    assert relationships.get("cross_axle", 0) == 0
    assert diag["pairs_by_platform"] == {"Front": 94, "Rear": 96}
    assert diag["module_pair_count"] == 7


def test_pair_frame_events_reconcile_to_the_source_surface_collision_report():
    report = load_report()
    diag = report["interference_classification"]
    assert diag["surface_intersection_pair_frame_events"] == 6462
    assert diag["frames_with_intersections"] == 119
    assert diag["first_intersection_frame"] == 1
    assert diag["pair_frame_events_at_frame_1"] == 60
    assert diag["pair_frame_events_by_module_relationship"] == {
        "same_axle_same_longitudinal_station_opposite_wheel_sides": 2329,
        "same_axle_same_wheel_side_different_longitudinal_station": 4133,
    }


def test_analysis_does_not_claim_that_the_interference_is_resolved():
    report = load_report()
    assert report["status"] == "CONTACT_MODULE_MAPPING_RECONCILES_INTERFERENCE_LOCALIZED_WITHIN_EACH_PLATFORM"
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["engineering_release"] == "NOT_RELEASED"
    assert all(value is False for value in report["authorizations"].values())
    assert len(report["diagnostic_conclusion"]) >= 4


def test_report_hashes_all_input_reports_and_the_analyzer_source():
    report = load_report()
    for key in ("module_builder_report", "v6_contact_prototype_report",
                "contact_follow_audit", "intermodule_self_collision_report", "analyzer_source"):
        item = report["source_files"][key]
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key
