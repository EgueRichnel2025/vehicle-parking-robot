"""Regression tests for the representative captive-nut pocket-size topology screen."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_pocket_size_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_screen_covers_seven_hex_pocket_sizes_on_nine_sites():
    data = report()
    assert data["representative_interface"]["sites"] == 9
    assert [row["pocket_across_flats_mm"] for row in data["results"]] == [
        6.2, 5.8, 5.5, 5.2, 5.0, 4.8, 4.6
    ]


def test_6p2mm_and_5p8mm_pockets_fragment_the_sampled_monoblock():
    rows = {row["pocket_across_flats_mm"]: row for row in report()["results"]}
    assert rows[6.2]["components"] == 5
    assert rows[5.8]["components"] == 2


def test_5p5mm_is_the_largest_tested_pocket_preserving_one_watertight_component():
    rows = report()["results"]
    passing = [
        row["pocket_across_flats_mm"]
        for row in rows
        if row["components"] == 1
        and row["boundary_edges"] == 0
        and row["nonmanifold_edges"] == 0
        and row["signed_volume_mm3"] > 0
    ]
    assert min(passing) == 4.6
    assert max(passing) == 5.5
    assert report()["selected_screen_size_mm"] == 5.5


def test_screen_is_a_representative_topology_sensitivity_not_strength_release():
    data = report()
    assert data["status"] == "SAMPLED_POCKET_SIZE_TOPOLOGY_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert len(data["limitations"]) >= 2
