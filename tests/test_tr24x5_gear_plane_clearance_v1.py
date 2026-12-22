import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/sweep_tr24x5_gear_plane_clearance_v1.py"
OUT = ROOT / "simulation/results/tr24x5_gear_plane_clearance_v1"

spec = importlib.util.spec_from_file_location("gear_plane_clearance_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_sweep_covers_a_bounded_range_around_the_integrated_v2_plane():
    data = mod.build()
    assert data["sweep_definition"]["baseline_gear_plane_y_mm"] == -263.0
    assert [row["drive_group_shift_mm"] for row in data["sweep"]] == [-6, -3, 0, 3, 6, 9, 12]
    assert [row["gear_plane_y_mm"] for row in data["sweep"]] == [-269, -266, -263, -260, -257, -254, -251]


def test_aabb_clearances_translate_linearly_with_the_drive_group():
    rows = mod.build()["sweep"]
    assert [row["minimum_AABB_clearance_mm"] for row in rows] == [-2, 1, 4, 7, 10, 13, 16]
    assert rows[0]["all_AABB_clearances_nonnegative"] is False
    assert all(row["all_AABB_clearances_nonnegative"] for row in rows[1:])


def test_baseline_reproduces_v3_bearing_reactions():
    rows = mod.build()["sweep"]
    baseline = next(row for row in rows if row["drive_group_shift_mm"] == 0)
    assert baseline["screw_7204_A_reaction_N"] == pytest.approx(429.455065, rel=1e-6)
    assert baseline["screw_7204_B_reaction_N"] == pytest.approx(568.611005, rel=1e-6)
    assert baseline["screw_NU204_distal_reaction_N"] == pytest.approx(7.948325, rel=1e-6)
    assert baseline["motor_input_6204_reaction_N"] == pytest.approx(256.587907, rel=1e-6)
    assert baseline["motor_input_NU204_reaction_N"] == pytest.approx(539.349030, rel=1e-6)


def test_more_positive_drive_shift_increases_local_bearing_reactions():
    rows = mod.build()["sweep"]
    a = next(row for row in rows if row["drive_group_shift_mm"] == 0)
    b = next(row for row in rows if row["drive_group_shift_mm"] == 6)
    assert b["screw_7204_A_reaction_N"] == pytest.approx(471.7929995, rel=1e-6)
    assert b["screw_7204_B_reaction_N"] == pytest.approx(610.7288211, rel=1e-6)
    assert b["motor_input_6204_reaction_N"] == pytest.approx(288.0046428, rel=1e-6)
    assert b["motor_input_NU204_reaction_N"] == pytest.approx(570.7680592, rel=1e-6)
    assert b["screw_7204_A_reaction_N"] > a["screw_7204_A_reaction_N"]
    assert b["screw_7204_B_reaction_N"] > a["screw_7204_B_reaction_N"]
    assert b["motor_input_6204_reaction_N"] > a["motor_input_6204_reaction_N"]


def test_pair_equivalent_load_changes_little_while_local_reactions_change():
    rows = mod.build()["sweep"]
    a = next(row for row in rows if row["drive_group_shift_mm"] == 0)
    b = next(row for row in rows if row["drive_group_shift_mm"] == 6)
    assert a["screw_pair_external_Fr_N"] == pytest.approx(139.9728894, rel=1e-6)
    assert b["screw_pair_external_Fr_N"] == pytest.approx(139.5328193, rel=1e-6)
    assert a["screw_pair_P_dynamic_N"] == pytest.approx(1418.150886, rel=1e-6)
    assert b["screw_pair_P_dynamic_N"] == pytest.approx(1417.900046, rel=1e-6)
    assert b["max_local_7204_radial_reaction_N"] > a["max_local_7204_radial_reaction_N"]


def test_all_sweep_rows_preserve_the_fixed_support_and_load_basis():
    rows = mod.build()["sweep"]
    assert all(row["screw_NU204_distal_reaction_N"] < 10.0 for row in rows)
    assert all(row["screw_pair_s0"] > 18.0 for row in rows)
    assert all(row["motor_input_span_mm"] == pytest.approx(150.0 + row["drive_group_shift_mm"]) for row in rows)


def test_output_files_and_limitations_are_explicit():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_gear_plane_clearance_v1.json").is_file()
    assert (OUT / "gear_plane_sweep.csv").is_file()
    limitations = " ".join(data["limitations"]).lower()
    assert "does not build or move the blender model" in limitations
    assert "tolerance" in limitations
    assert "no structure, motor" in limitations
