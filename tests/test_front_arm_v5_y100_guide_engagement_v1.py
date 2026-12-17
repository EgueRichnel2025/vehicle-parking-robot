import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_guide_engagement_v1.json"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_front_arm_v5_y100_guide_engagement_v1.py"
DOC = ROOT / "docs/mechanical/front-arm-v5-y100-guide-engagement-screen-v1.md"
SVG = ROOT / "assets/diagrams/mechanical/front-arm-v5-y100-guide-engagement-screen-v1.svg"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_is_from_independent_scene_reopen_and_source_was_not_modified():
    data = report()
    assert data["status"] == "PASS_ENVELOPE_CONTAINMENT_ONLY"
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_sha256_before"] == data["source_scene_sha256_after"]


def test_full_nominal_lift_stroke_is_sampled_in_one_mm_steps():
    data = report()
    assert data["nominal_stroke_mm"] == 36.0
    assert data["sampled_states"] == 37
    assert [state["travel_mm"] for state in data["states"]] == list(range(37))


def test_both_guide_blocks_remain_fully_inside_their_rail_spans():
    data = report()
    assert len(data["rail_bounds_mm"]) == 2
    for state in data["states"]:
        assert len(state["blocks"]) == 2
        assert all(row["block_fully_within_rail_span"] for row in state["blocks"])
        assert all(row["axial_overlap_mm"] > 0 for row in state["blocks"])


def test_engagement_and_rail_end_margins_match_independent_blender_results():
    summary = report()["summary"]
    assert abs(summary["rail_axial_length_mm"] - 84.0) < 0.001
    assert abs(summary["guide_block_axial_height_mm"] - 16.0) < 0.001
    assert abs(summary["stroke_plus_block_height_mm"] - 52.0) < 0.001
    assert abs(summary["unused_rail_length_after_stroke_and_block_mm"] - 32.0) < 0.001
    assert abs(summary["minimum_axial_overlap_per_block_mm"] - 16.0) < 0.001
    assert abs(summary["minimum_bottom_end_margin_over_sweep_mm"] - 10.0) < 0.001
    assert abs(summary["minimum_top_end_margin_over_sweep_mm"] - 22.0) < 0.001


def test_nominal_clearance_is_not_misrepresented_as_a_tolerance_or_rating():
    summary = report()["summary"]
    assert summary["nominal_rail_cross_section_mm"] == [20.0, 20.0]
    assert summary["nominal_block_window_mm"] == [21.0, 21.0]
    assert summary["nominal_side_clearance_each_side_mm"] == 0.5
    limitations = " ".join(report()["limitations"]).lower()
    assert "not a rated bearing engagement length" in limitations
    assert "tolerance stack" in limitations


def test_no_supplier_or_lifting_authority_is_granted():
    authorization = report()["authorization"]
    assert all(value is False for value in authorization.values())


def test_script_document_and_svg_are_present_and_consistent():
    assert SCRIPT.is_file()
    document = DOC.read_text(encoding="utf-8")
    assert "PASS limité au maintien de l'enveloppe" in document
    assert "16 mm" in document
    assert "Aucun choix de composant" in document
    ET.parse(SVG)
