# SPDX-License-Identifier: Apache-2.0
"""Tests for the preliminary geometric member takeoff and supplier quote lines."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_preliminary_member_takeoff_v1.py"
RESULT = ROOT / "simulation/results/tr24x5_preliminary_member_takeoff_v1/tr24x5_preliminary_member_takeoff_v1.json"
CSV = ROOT / "simulation/results/tr24x5_preliminary_member_takeoff_v1/tr24x5_preliminary_member_takeoff_v1.csv"
QUOTE = ROOT / "simulation/inputs/mechanical-design/tr24x5_profile_supplier_quote_lines_v1.csv"


def load():
    assert RESULT.is_file()
    return json.loads(RESULT.read_text(encoding="utf-8"))


def item(data, designation: str):
    return next(x for x in data["supplier_quote_line_items"] if x["catalogue_designation"] == designation)


def test_takeoff_uses_physical_end_offsets_from_source_model():
    data = load()
    lengths = data["physical_net_member_lengths"]
    assert lengths["crosshead"]["quantity"] == 1
    assert lengths["crosshead"]["net_member_length_mm"] == 1000.0
    assert lengths["columns"]["quantity"] == 2
    assert lengths["columns"]["net_member_length_mm"] == 1080.0
    assert lengths["base_x"]["quantity"] == 2
    assert lengths["base_x"]["net_member_length_mm"] == 1000.0
    assert lengths["base_y_continuous"]["quantity"] == 2
    assert lengths["base_y_continuous"]["net_member_length_mm"] == 590.0


def test_fem_half_member_split_is_equivalent_length_not_forced_fabrication_splice():
    data = load()
    half = data["physical_net_member_lengths"]["base_y_fem_half_segments"]
    continuous = data["physical_net_member_lengths"]["base_y_continuous"]
    assert half["quantity"] == 4
    assert half["net_member_length_mm"] == 295.0
    assert half["quantity"] * half["net_member_length_mm"] == continuous["quantity"] * continuous["net_member_length_mm"]
    assert "not a required physical splice" in half["basis"]
    assert data["transverse_base_rail_alternative"]["status"].startswith("ANALYTICAL_HALF_SEGMENT_ALTERNATIVE")


def test_seven_unique_quote_items_include_correct_role_length_schedules():
    data = load()
    assert len(data["supplier_quote_line_items"]) == 7
    assert item(data, "RHS 80/60 x 4.0 mm")["total_net_member_length_m"] == 1.0
    assert item(data, "SHS 100/100 x 6.0 mm")["total_net_member_length_m"] == 2.16
    assert item(data, "SHS 50/50 x 4.0 mm")["total_net_member_length_m"] == 3.18
    assert item(data, "SHS 60/60 x 4.0 mm")["total_net_member_length_m"] == 5.34
    assert item(data, "SHS 80/80 x 5.0 mm")["total_net_member_length_m"] == 5.34
    assert item(data, "SHS 60/60 x 4.0 mm")["roles"] == ["base_members", "columns"]


def test_theoretical_mass_uses_explicit_sharp_corner_area_and_density():
    data = load()
    section = item(data, "SHS 50/50 x 4.0 mm")
    expected_area = 50.0 * 50.0 - 42.0 * 42.0
    expected_mass_per_m = expected_area * 1e-6 * 7850.0
    assert section["ideal_sharp_corner_area_mm2"] == expected_area
    assert section["theoretical_mass_kg_per_m"] == expected_mass_per_m
    assert section["mass_density_kg_m3"] == 7850.0
    assert "no corner radii" in section["mass_method"]


def test_takeoff_is_preliminary_and_does_not_claim_cut_or_fabrication_release():
    data = load()
    assert data["status"] == "PRELIMINARY_NET_MEMBER_TAKEOFF_NO_CUTTING_OR_PROCUREMENT_RELEASE"
    assert data["fabrication_release"] is False
    assert data["procurement_decision"] == "REQUEST_BUDGETARY_QUOTES_ONLY_NET_MEMBER_LENGTHS_NOT_FINAL_CUTTING_INSTRUCTIONS"
    combined = " ".join(data["limitations"])
    for phrase in ("saw kerf", "stock optimization", "connection plates", "all seven line-item masses"):
        assert phrase in combined
    assert all(x["selected"] is False for x in data["supplier_quote_line_items"])


def test_supplier_quote_sheet_is_populated_with_net_lengths_but_keeps_commercial_fields_empty():
    with QUOTE.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 7
    assert all(float(row["preliminary_total_net_member_length_m"]) > 0 for row in rows)
    assert all(row["supplier_response_status"] == "NOT_REQUESTED" for row in rows)
    assert all(row["unit_price"] == "" and row["stock_and_delivery_to_cotonou"] == "" for row in rows)
    assert any("base_y_continuous" in row["preliminary_net_member_schedule"] for row in rows)


def test_builder_reproduces_takeoff_and_quote_lines():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    data = load()
    assert CSV.is_file()
    assert len(data["detail_rows"]) == 12
