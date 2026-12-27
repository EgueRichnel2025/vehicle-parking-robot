"""Regression checks for the selected Manifold solver deterministic replay probes."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_manifold_solver_repeatability_v1.json"


def test_four_boundary_and_interference_probes_repeat_three_times():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["status"] == "MANIFOLD_BOOLEAN_REPEATABILITY_CHECK_COMPLETED_GEOMETRY_ONLY"
    assert report["probe_count"] == 4
    assert report["repeat_count_per_probe"] == 3
    assert report["boolean_replays_total"] == 12
    assert report["passed_probes"] == 4
    assert report["all_probes_passed"] is True
    for probe in report["probes"]:
        assert probe["passed"] is True
        assert probe["classification_stable"] is True
        assert probe["volume_spread_mm3"] <= report["repeatability_tolerance_mm3"]
        assert probe["maximum_delta_from_full_matrix_report_mm3"] <= report["repeatability_tolerance_mm3"]
        assert len(probe["repeats"]) == 3


def test_repeatability_includes_positive_zero_clearance_and_clear_boundary_examples():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    by_id = {probe["probe_id"]: probe for probe in report["probes"]}
    assert by_id["D1_NEAR_CONTACT_POSITIVE"]["full_matrix_reference_classification"] == "VOLUMETRIC_INTERFERENCE"
    assert by_id["D1_NEAR_CONTACT_EMPTY"]["full_matrix_reference_classification"] == "EMPTY_NO_INTERSECTION"
    assert by_id["D2_ZERO_CLEARANCE_NEAR_CONTACT"]["full_matrix_reference_classification"] == "VOLUMETRIC_INTERFERENCE"
    assert by_id["D3_LARGER_INTERFERENCE_ROTATED"]["full_matrix_reference_classification"] == "VOLUMETRIC_INTERFERENCE"


def test_source_scene_and_release_authorizations_remain_unchanged():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["candidate_scene_unchanged"] is True
    assert report["candidate_scene_sha256_before"] == report["candidate_scene_sha256_after"]
    auth = report["authorizations"]
    assert auth["solver_repeatability_check_completed"] is True
    assert auth["continuous_tolerance_proof"] is False
    assert auth["drawing_tolerances_selected"] is False
    assert auth["manufacturing_fit_approved"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
