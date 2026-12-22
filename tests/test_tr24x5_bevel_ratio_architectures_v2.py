import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bevel_ratio_architectures_v2.py"
OUT = ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v2"

spec = importlib.util.spec_from_file_location("bevel_architectures_v2", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_bevel_tangential_force_uses_mean_gear_pitch_diameter():
    mesh = mod.bevel_pair(1.5, 20, 47, 1.9305, face_width_mm=8.0)
    expected_dm = 70.5 - 8.0 * __import__("math").sin(__import__("math").radians(mesh["pitch_cone_gear_deg"]))
    assert mesh["mean_pitch_diameter_gear_mm"] == pytest.approx(expected_dm)
    assert mesh["tangential_tooth_force_N"] == pytest.approx(2 * 1.9305 / (expected_dm / 1000.0))


def test_v3_lateral_and_central_face_widths_are_used_for_load_cases():
    data = mod.build()
    architecture = next(
        row for row in data["architectures"]
        if row["architecture_id"] == "reduction_at_two_lateral_outputs" and row["module_mm"] == 1.5
    )
    assert architecture["face_width_mm"] == 8.0
    for case in architecture["load_cases"]:
        assert case["reduction_mesh"]["face_width_mm"] == 8.0
        assert case["central_1to1_mesh"]["face_width_mm"] == 10.0


def test_mean_diameter_force_exceeds_old_outer_pitch_diameter_force():
    torque = 1.9305
    mesh = mod.bevel_pair(1.5, 20, 47, torque, face_width_mm=8.0)
    old_outer_diameter_force = 2 * torque / (70.5 / 1000.0)
    assert mesh["tangential_tooth_force_N"] > old_outer_diameter_force
    assert mesh["mean_pitch_diameter_gear_mm"] < mesh["pitch_diameter_gear_mm"]


def test_central_20_20_mean_pitch_diameter_uses_the_ten_mm_face_width():
    mesh = mod.bevel_pair(2.5, 20, 20, 1.7820606332719817, face_width_mm=10.0)
    expected = 50.0 - 10.0 * __import__("math").sin(__import__("math").radians(45.0))
    assert mesh["mean_pitch_diameter_gear_mm"] == pytest.approx(expected)
    assert mesh["face_width_mm"] == 10.0


def test_v2_results_are_written_with_mean_pitch_diameter_fields():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_bevel_ratio_architectures_v2.json").is_file()
    selected = next(
        row for row in data["architectures"]
        if row["architecture_id"] == "reduction_at_two_lateral_outputs" and row["module_mm"] == 1.5
    )
    mesh = selected["load_cases"][0]["reduction_mesh"]
    assert mesh["mean_pitch_diameter_gear_mm"] < mesh["pitch_diameter_gear_mm"]
