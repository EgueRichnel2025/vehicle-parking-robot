"""Tests for the integrated TR24x5 bench interface fit-up audit."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_bench_integrated_fitup_v1.py"
SPEC = importlib.util.spec_from_file_location("tr24x5_integrated_fitup", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def _report():
    return MODULE.build_report()


def test_reconciles_only_physically_continuous_section_combinations():
    report = _report()
    rows = report["records"]
    assert len(rows) == 45
    assert len({row["system_configuration_id"] for row in rows}) == 45
    assert all(row["column_section_at_top"] == row["column_section_at_base"] for row in rows)
    assert all(row["base_member_section"] == row["floor_base_member_section"] for row in rows)


def test_all_candidate_families_are_retained_without_selection():
    report = _report()
    summary = report["summary"]
    assert summary["unique_crosshead_sections"] == [
        "RHS_100x80x5",
        "RHS_80x60x4",
        "RHS_80x80x4",
    ]
    assert summary["unique_column_sections"] == [
        "SHS_100x100x6",
        "SHS_60x60x4",
        "SHS_80x80x5",
    ]
    assert summary["unique_base_member_sections"] == [
        "SHS_50x50x4",
        "SHS_60x60x4",
        "SHS_80x80x5",
    ]
    assert summary["selection_count"] == 0
    assert summary["fabrication_release_count"] == 0
    assert all(row["selection_status"] == "UNSELECTED_CANDIDATE" for row in report["records"])


def test_anchor_markers_remain_blocked_in_every_integrated_combination():
    report = _report()
    rows = report["records"]
    assert all(row["anchor_markers_inside_longitudinal_member"] for row in rows)
    assert all(row["anchor_markers_require_wall_penetrations"] for row in rows)
    assert report["summary"]["rows_with_anchor_markers_inside_longitudinal_member"] == 45
    assert report["summary"]["rows_requiring_undefined_anchor_wall_penetrations"] == 45


def test_floor_and_plate_intersections_are_explicitly_counted():
    summary = _report()["summary"]
    assert summary["rows_with_base_member_below_floor_datum"] == 15
    assert summary["rows_with_foot_envelope_overlap"] == 45
    assert summary["rows_with_base_column_envelope_interference"] == 30


def test_no_fabrication_or_loading_release_is_encoded():
    report = _report()
    assert report["decision"] == "DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_AUDIT"
    assert all(
        row["release_status"] == "NO_FABRICATION_OR_LOADING_RELEASE"
        for row in report["records"]
    )
