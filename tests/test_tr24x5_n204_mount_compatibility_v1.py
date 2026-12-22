import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_n204_mount_compatibility_v1.py"
OUT = ROOT / "simulation/results/tr24x5_n204_mount_compatibility_v1"

spec = importlib.util.spec_from_file_location("n204_mount_compatibility_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_n204_catalogue_envelope_and_internal_float_are_correct():
    data = mod.build()["bearing_catalogue_data"]
    assert (data["d_mm"], data["D_mm"], data["B_mm"]) == (20.0, 47.0, 14.0)
    assert data["permissible_axial_displacement_mm"] == 1.0
    assert data["inner_ring_flanges"] == 2
    assert data["outer_ring_flanges"] == 0


def test_v3_journals_match_n204_nominal_bore_and_width():
    g = mod.build()["v3_geometry"]
    assert g["left_journal_diameter_mm"] == 20.0
    assert g["right_journal_diameter_mm"] == 20.0
    assert g["left_journal_width_mm"] == 14.0
    assert g["right_journal_width_mm"] == pytest.approx(14.0)


def test_v3_spacer_sleeves_are_at_n204_minimum_catalogue_diameter():
    g = mod.build()["v3_geometry"]
    assert g["left_spacer_diameter_mm"] == 25.0
    assert g["right_spacer_diameter_mm"] == 25.0
    assert mod.build()["bearing_catalogue_data"]["spacer_diameter_min_mm"] == 25.0


def test_n204_housing_abutment_is_not_defined_in_current_v3_envelope():
    data = mod.build()
    row = next(x for x in data["interface_audit"] if x["interface"] == "outer-ring housing seat")
    assert row["status"] == "NOT_DEFINED_IN_V3"
    assert data["bearing_catalogue_data"]["housing_abutment_diameter_min_mm"] == 43.0
    assert data["bearing_catalogue_data"]["housing_abutment_diameter_max_mm"] == 43.5


def test_n204_minimum_load_still_fails_420kg_and_passes_720kg():
    data = mod.build()
    rows = data["minimum_load_checks"]
    case420 = [r for r in rows if r["case_id"] == "mujoco_420kg_sf2"]
    case720 = [r for r in rows if r["case_id"] == "mujoco_720kg_sf2"]
    assert len(case420) == len(case720) == 2
    assert all(not r["meets_minimum_load"] for r in case420)
    assert all(r["meets_minimum_load"] for r in case720)


def test_thermal_travel_is_less_than_catalogue_s_value_but_not_released():
    f = mod.build()["thermal_travel"]
    assert f["maximum_absolute_illustrative_thermal_shift_mm"] == pytest.approx(0.2676)
    assert f["remaining_one_direction_displacement_envelope_mm"] == pytest.approx(0.7324)
    assert "do not assume ±1 mm" in f["note"]


def test_internal_float_avoids_external_outer_ring_sliding_seat():
    data = mod.build()
    conclusions = " ".join(data["conclusions"]).lower()
    assert "outer ring need not slide" in conclusions
    assert "creep/fretting conflict" in conclusions


def test_fit_classes_remain_screening_guidance_not_selected():
    data = mod.build()
    assert "j6" in data["fit_guidance"]["inner_ring_shaft"]["screening_start"]
    assert "M7" in data["fit_guidance"]["outer_ring_housing"]["screening_start"]
    assert data["fit_guidance"]["not_selected"] is True


def test_output_files_are_written():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_n204_mount_compatibility_v1.json").is_file()
    assert (OUT / "n204_interface_audit_v1.csv").is_file()
    assert (OUT / "n204_minimum_load_checks_v1.csv").is_file()
