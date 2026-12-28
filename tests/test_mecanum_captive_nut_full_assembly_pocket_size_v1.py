"""Regression tests for full-assembly captive-nut pocket-size sensitivity."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_full_assembly_pocket_size_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_full_assembly_screen_covers_all_interfaces_and_sites():
    data = report()
    assert data["status"] == "FULL_ASSEMBLY_POCKET_SIZE_TOPOLOGY_AND_BACKLASH_SCREEN_GEOMETRY_ONLY"
    assert data["interfaces"] == 16
    assert data["fastening_sites"] == 144
    assert len(data["pocket_sizes"]) == 4


def test_all_tested_pocket_sizes_preserve_all_16_watertight_monoblocks():
    for row in report()["pocket_sizes"]:
        assert len(row["interfaces"]) == 16
        assert row["all_16_monoblocks_single_component_watertight"] is True
        for interface in row["interfaces"]:
            assert interface["sites"] == 9
            assert interface["connected_components"] == 1
            assert interface["watertight"] is True
            assert interface["signed_volume_mm3"] > 0


def test_5p4mm_pocket_halves_nominal_backlash_vs_current_5p5mm_candidate():
    rows = {row["pocket_across_flats_mm"]: row for row in report()["pocket_sizes"]}
    current = rows[5.5]
    tighter = rows[5.4]
    assert abs(current["total_bidirectional_backlash_deg"] - 7.976887) < 1e-6
    assert abs(tighter["total_bidirectional_backlash_deg"] - 3.858086) < 1e-6
    assert tighter["all_16_monoblocks_single_component_watertight"] is True


def test_5p35mm_is_the_lowest_clearance_variant_and_remains_geometry_only():
    rows = report()["pocket_sizes"]
    smallest = min(rows, key=lambda row: row["pocket_across_flats_mm"])
    assert smallest["pocket_across_flats_mm"] == 5.35
    assert abs(smallest["nominal_across_flats_clearance_mm"] - 0.05) < 1e-9
    assert abs(smallest["total_bidirectional_backlash_deg"] - 1.899801) < 1e-6
    assert report()["authorizations"]["pocket_size_selected"] is False


def test_screen_does_not_claim_strength_or_manufacturing_release():
    data = report()
    assert data["authorizations"]["anti_rotation_capacity_validated"] is False
    assert data["authorizations"]["structural_release"] is False
    assert data["authorizations"]["manufacturing_release"] is False
    assert len(data["limitations"]) >= 4
