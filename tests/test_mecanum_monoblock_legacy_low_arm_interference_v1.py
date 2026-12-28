"""Tests preserving the known low-pivot arm/Mecanum interference as a baseline failure."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_legacy_low_arm_interference_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_sixteen_legacy_arm_beams_are_screened():
    data = report()
    assert data["counts"] == {
        "caps": 16,
        "monoblocks": 16,
        "legacy_low_pivot_beams_screened": 16,
        "cap_to_beam_intersections": 16,
        "monoblock_to_beam_intersections": 16,
    }
    assert len(data["interfaces"]) == 16


def test_every_cap_intersects_its_mapped_legacy_beam():
    assert all(row["cap_surface_intersection_pairs"] > 0 for row in report()["interfaces"])


def test_every_source_monoblock_already_intersects_the_same_beam():
    assert all(row["monoblock_surface_intersection_pairs"] > 0 for row in report()["interfaces"])


def test_representative_boolean_volumes_prove_overlapping_solids():
    result = report()["representative_exact_intersection_volume"]
    assert result["cap_beam_boolean_intersection_volume_mm3"] > 0
    assert result["monoblock_beam_boolean_intersection_volume_mm3"] > 0
    assert abs(result["cap_beam_boolean_intersection_volume_mm3"] - 170.01780682435634) < 1e-6
    assert abs(result["monoblock_beam_boolean_intersection_volume_mm3"] - 415.1289136111143) < 1e-6


def test_audit_keeps_the_legacy_layout_blocked():
    data = report()
    assert data["status"] == "LEGACY_LOW_PIVOT_ARM_PATH_COLLISION_BLOCKED_GEOMETRY_ONLY"
    assert data["authorizations"] == {
        "low_pivot_arm_layout_accepted": False,
        "arm_to_mecanum_joint_defined": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_report_does_not_reclassify_the_overlap_as_an_intended_joint():
    text = " ".join(report()["interpretation"])
    assert "does not classify the overlaps as an intended joint" in text
