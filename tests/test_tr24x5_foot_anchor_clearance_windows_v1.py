"""Tests for the TR24x5 floor-foot anchor exclusion-window screen."""
from __future__ import annotations
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_foot_anchor_clearance_windows_v1.py"
SPEC = importlib.util.spec_from_file_location("tr24x5_foot_windows", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def report():
    return MODULE.build_report()


def test_three_sections_create_two_clearance_windows_each():
    r = report()
    assert r["summary"]["candidate_sections"] == 3
    assert r["summary"]["candidate_unobstructed_side_zones"] == 6
    assert [c["central_outboard_window_each_side"]["raw_width_mm"] for c in r["configurations"]] == [55.0, 50.0, 40.0]


def test_window_lengths_follow_rail_spacing():
    assert [c["central_outboard_window_each_side"]["raw_length_mm"] for c in report()["configurations"]] == [490.0, 480.0, 460.0]


def test_both_old_markers_intersect_both_member_envelopes():
    r = report()
    assert r["summary"]["all_inherited_markers_overlap_both_member_envelopes"] is True
    for c in r["configurations"]:
        assert len(c["old_marker_checks"]) == 2
        assert all(m["intersects_transverse_member_envelope"] for m in c["old_marker_checks"])
        assert all(m["intersects_longitudinal_member_envelope"] for m in c["old_marker_checks"])
        assert all(not m["usable_anchor_location"] for m in c["old_marker_checks"])


def test_site_survey_empty_and_no_anchor_selected():
    r = report()
    assert r["inputs"]["survey_status"] == "UNSURVEYED"
    assert r["inputs"]["populated_slab_fields"] == 0
    assert r["summary"]["anchors_located"] == r["summary"]["anchors_selected"] == 0
    assert all(not c["anchor_hole_or_axis_positions_defined"] for c in r["configurations"])


def test_anchor_selection_and_drilling_remain_blocked():
    r = report()
    assert r["status"] == "PLAN_ENVELOPE_EXCLUSION_SCREEN_ONLY_NO_ANCHOR_DESIGN"
    assert r["decision"] == "DO_NOT_DRILL_OR_SELECT_ANCHORS_FROM_THIS_SCREEN"


def test_svg_shows_clear_zones_and_invalid_old_markers():
    svg = MODULE.render_svg(report())
    assert "<svg" in svg and "#b8dfc2" in svg and "#d62828" in svg
    assert "SHS_80x80x5" in svg
