"""Regression tests for the ISO 4032 M3 nut fit against the Mecanum monoblocks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_iso4032_m3_pocket_size_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_iso4032_m3_pocket_screen_covers_six_sizes_and_all_16_interfaces():
    data = report()
    assert data["status"] == "ISO4032_M3_NUT_POCKET_TOPOLOGY_SCREEN_GEOMETRY_ONLY"
    assert data["interfaces"] == 16
    assert data["fastening_sites"] == 144
    assert [row["pocket_across_flats_mm"] for row in data["pocket_sizes"]] == [
        5.55, 5.60, 5.65, 5.70, 5.75, 5.80
    ]


def test_5p55mm_is_the_only_full_assembly_topology_passing_size_in_this_sweep():
    rows = report()["pocket_sizes"]
    passing = [row["pocket_across_flats_mm"] for row in rows
               if row["all_16_monoblocks_single_component_watertight"]]
    assert passing == [5.55]


def test_5p55mm_only_leaves_0p025mm_per_flat_for_a_maximum_width_iso4032_m3_nut():
    row = report()["pocket_sizes"][0]
    assert row["pocket_across_flats_mm"] == 5.55
    assert row["nut_across_flats_mm"] == 5.5
    assert abs(row["nominal_across_flats_clearance_mm"] - 0.05) < 1e-9
    assert abs(row["clearance_per_flat_mm"] - 0.025) < 1e-9
    assert row["all_16_monoblocks_single_component_watertight"] is True


def test_larger_standard_nut_clearance_pockets_fragment_at_least_one_monoblock():
    for row in report()["pocket_sizes"][1:]:
        assert row["nominal_across_flats_clearance_mm"] >= 0.1
        assert row["all_16_monoblocks_single_component_watertight"] is False
        assert row["maximum_connected_components"] >= 2


def test_standard_nut_screen_does_not_authorize_a_pocket_size_or_strength():
    auth = report()["authorizations"]
    assert auth["pocket_size_selected"] is False
    assert auth["anti_rotation_capacity_validated"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
