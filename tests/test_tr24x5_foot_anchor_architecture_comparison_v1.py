"""Tests for the TR24x5 floor-foot anchor topology comparison."""
from __future__ import annotations
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/compare_tr24x5_foot_anchor_architectures_v1.py"
SPEC = importlib.util.spec_from_file_location("tr24x5_foot_architectures", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def report():
    return MODULE.build_report()


def test_three_distinct_architectures_and_load_paths_are_present():
    r = report()
    assert [a["id"] for a in r["architectures"]] == ["A_EXTERNAL_EARS", "B_CONTINUOUS_BASE_PLATE", "C_INDEPENDENT_SUPPORT_SHOES"]
    assert all(a["load_path"] and a["required_checks"] for a in r["architectures"])


def test_comparison_does_not_invent_weighted_score_or_winner():
    r = report()
    assert "No weighted score" in r["comparison_basis"]
    assert r["decision"]["selected_architecture"] is None


def test_survey_and_geometry_remain_explicitly_unverified():
    r = report()
    assert r["inputs"]["survey_status"] == "UNSURVEYED"
    assert r["inputs"]["populated_slab_fields"] == 0
    assert r["inputs"]["raw_side_window_widths_mm"] == {"SHS_50x50x4": 55.0, "SHS_60x60x4": 50.0, "SHS_80x80x5": 40.0}


def test_no_anchor_dimensions_drilling_or_fabrication_are_authorized():
    r = report()
    assert r["decision"]["anchor_positions_defined"] is False
    assert r["decision"]["plate_or_ear_dimensions_defined"] is False
    assert r["decision"]["drilling_or_fabrication_authorized"] is False
    assert "DO_NOT" not in r["status"]  # status is a concept comparison, not a false approval


def test_output_summary_is_reproducible_and_contains_three_concepts():
    r = report()
    assert r["status"] == "CONCEPT_TOPOLOGY_COMPARISON_NO_SELECTION_NO_ANCHOR_DESIGN"
    assert len(r["architectures"]) == 3
    assert len(r["blocking_evidence"]) >= 6
