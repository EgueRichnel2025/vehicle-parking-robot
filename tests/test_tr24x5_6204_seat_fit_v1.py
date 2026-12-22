import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_6204_seat_fit_v1.py"
OUT = ROOT / "simulation/results/tr24x5_6204_seat_fit_screen_v1"

spec = importlib.util.spec_from_file_location("6204_seat_fit_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def row_for(rows, fit):
    return next(row for row in rows if row["fit_class"] == fit)


def test_j6_limits_reproduce_6204_bore_transition_fit_envelope():
    row = row_for(mod.build()["shaft_seat_fit_options"], "j6")
    assert row["shaft_min_mm"] == pytest.approx(19.996)
    assert row["shaft_max_mm"] == pytest.approx(20.009)
    assert row["minimum_clearance_mm"] == pytest.approx(-0.017)
    assert row["maximum_clearance_mm"] == pytest.approx(0.004)
    assert row["maximum_interference_mm"] == pytest.approx(0.017)


def test_k5_is_tighter_than_j6_and_requires_internal_clearance_review():
    rows = mod.build()["shaft_seat_fit_options"]
    j6, k5 = row_for(rows, "j6"), row_for(rows, "k5")
    assert k5["minimum_clearance_mm"] < j6["minimum_clearance_mm"]
    assert k5["maximum_interference_mm"] == pytest.approx(0.019)
    assert "larger-than-normal radial clearance" in k5["recommendation_context"]


def test_h7_and_h8_outer_ring_fit_envelopes_are_clearance_fits():
    rows = mod.build()["housing_seat_fit_options"]
    h7, h8 = row_for(rows, "H7"), row_for(rows, "H8")
    assert h7["minimum_clearance_mm"] == pytest.approx(0.0)
    assert h7["maximum_clearance_mm"] == pytest.approx(0.034)
    assert h8["minimum_clearance_mm"] == pytest.approx(0.0)
    assert h8["maximum_clearance_mm"] == pytest.approx(0.048)
    assert h8["maximum_clearance_mm"] > h7["maximum_clearance_mm"]


def test_all_existing_end_support_loads_are_below_six_hundred_twenty_four_minimum_load_threshold_basis():
    data = mod.build()
    assert data["load_classification"]["all_end_support_radial_loads_below_0_05C"] is True
    assert data["load_classification"]["maximum_P_over_C"] < 0.05
    assert data["load_classification"]["SKF_0_05C_threshold_N"] == pytest.approx(675.0)


def test_reversal_and_outer_ring_creep_conflict_is_recorded():
    data = mod.build()
    concepts = data["float_and_cartridge_concept"]
    assert "reversals" in data["load_classification"]["reversing_motor_note"]
    assert "fretting" in concepts["plain_6204"]["risk"]
    assert concepts["anti_rotation_floating_cartridge"]["status"] == "concept only; requires separate load, fit, wear and structural design"


def test_nu204_internal_float_remains_comparator_but_minimum_load_open():
    data = mod.build()
    nu = data["float_and_cartridge_concept"]["NU204_internal_float"]
    assert "minimum radial load" in nu["unresolved_issue"]


def test_output_files_are_written():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_6204_seat_fit_screen_v1.json").is_file()
    assert (OUT / "6204_shaft_seat_fit_envelope_v1.csv").is_file()
    assert (OUT / "6204_housing_seat_fit_envelope_v1.csv").is_file()
    assert (OUT / "6204_end_load_ratio_v1.csv").is_file()
