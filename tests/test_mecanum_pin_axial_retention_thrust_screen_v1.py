"""Regression tests for the Mecanum pin-retention/thrust geometry screen."""
from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.py"
SPEC = importlib.util.spec_from_file_location("pin_retention_thrust_screen", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_report_reconciles_source_geometry_and_hashes() -> None:
    report = MODULE.build_report()
    assert report["all_checks_passed"] is True
    assert all(report["checks"].values())
    assert report["source_reports"]["source_scene_sha256"] == (
        "d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2"
    )


def test_pin_end_is_flush_not_projecting_beyond_support_faces() -> None:
    geometry = MODULE.build_report()["baseline_geometry"]
    assert geometry["pin_length_mm"] == geometry["support_outer_face_span_mm"]
    assert geometry["pin_end_overhang_beyond_support_outer_face_each_side_mm"] == 0.0


def test_nominal_roller_to_support_gap_is_only_quarter_millimetre() -> None:
    geometry = MODULE.build_report()["baseline_geometry"]
    assert geometry["roller_end_to_support_inner_face_gap_each_side_mm"] == 0.25


def test_020_mm_washer_leaves_010_mm_total_nominal_endplay() -> None:
    rows = MODULE.build_report()["roller_thrust_concept_screen"]["symmetric_washer_thickness_sensitivity"]
    row = next(item for item in rows if item["washer_thickness_mm"] == 0.20)
    assert row["nominal_residual_gap_each_side_mm"] == 0.05
    assert row["nominal_total_endplay_mm"] == 0.10
    assert row["status"] == "POSITIVE_NOMINAL_CLEARANCE"


def test_025_mm_washer_consumes_all_nominal_clearance() -> None:
    rows = MODULE.build_report()["roller_thrust_concept_screen"]["symmetric_washer_thickness_sensitivity"]
    row = next(item for item in rows if item["washer_thickness_mm"] == 0.25)
    assert row["nominal_total_endplay_mm"] == 0.0
    assert row["status"] == "ZERO_NOMINAL_CLEARANCE_NO_TOLERANCE_MARGIN"


def test_030_mm_washer_requires_axial_relayout() -> None:
    rows = MODULE.build_report()["roller_thrust_concept_screen"]["symmetric_washer_thickness_sensitivity"]
    row = next(item for item in rows if item["washer_thickness_mm"] == 0.30)
    assert row["nominal_total_endplay_mm"] == -0.10
    assert row["status"] == "NOMINAL_INTERFERENCE_REQUIRES_RELAYOUT"


def test_no_retention_or_thrust_option_is_authorized() -> None:
    report = MODULE.build_report()
    assert all(value is False for value in report["authorizations"].values())
    assert all(item["selection"] is False for item in report["pin_retention_concept_screen"])
    assert all(item["selection"] is False for item in report["roller_thrust_concept_screen"]["concepts"])
