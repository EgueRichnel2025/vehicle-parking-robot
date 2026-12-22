import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_floating_bearing_mount_v1.py"
OUT = ROOT / "simulation/results/tr24x5_floating_bearing_mount_v1"

spec = importlib.util.spec_from_file_location("floating_bearing_mount_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_scene_audit_finds_nominal_20mm_end_journals_at_bearing_stations():
    data = mod.build()
    g = data["geometry"]
    assert g["shaft_main_bar_core_diameter_mm"] == 18.0
    assert g["end_journal_nominal_diameters_mm"] == [20.0, 20.0]
    assert g["end_journal_widths_mm"] == pytest.approx([14.0, 14.0])
    assert g["end_journal_centres_x_mm"] == [-420.0, -20.0]


def test_journals_nominally_match_bearing_bore_but_fit_is_not_defined():
    data = mod.build()
    interface = data["6204_catalogue_interface"]
    assert interface["bore_min_mm"] == pytest.approx(19.992)
    assert interface["bore_max_mm"] == 20.0
    assert interface["journal_nominal_matches_bore"] is True
    assert interface["journal_tolerance"] == "not specified; interference fit cannot be approved from nominal geometry"
    row = next(x for x in data["interface_audit"] if x["interface"] == "inner-ring fit")
    assert row["status"] == "OPEN"


def test_journals_are_separate_meshes_and_physical_continuity_remains_open():
    data = mod.build()
    assert data["geometry"]["journal_meshes_are_separate_objects"] is True
    row = next(x for x in data["interface_audit"] if x["interface"] == "journal-to-core continuity")
    assert row["status"] == "OPEN"
    assert "separate Blender mesh objects" in row["current_geometry"]


def test_fixed_pair_midpoint_and_end_spans_are_taken_from_v3_stations():
    g = mod.build()["geometry"]
    assert g["central_locating_pair_centres_x_mm"] == [-250.0, -236.0]
    assert g["central_locating_pair_midpoint_x_mm"] == -243.0
    assert g["spans_from_locating_pair_mm"] == {"left": 177.0, "right": 223.0}


def test_6204_shoulder_envelopes_match_catalogue_installation_dimensions():
    i = mod.build()["6204_catalogue_interface"]
    assert i["shaft_abutment_diameter_min_mm"] == 25.6
    assert i["housing_abutment_diameter_max_mm"] == 41.4
    assert i["maximum_shoulder_fillet_radius_mm"] == 1.0


def test_existing_shoulder_and_spacer_meshes_have_nonzero_axial_gaps():
    gaps = mod.build()["geometry"]["axial_gaps_at_shoulders_and_spacers_mm"]
    assert gaps["left_shoulder_to_journal_gap_mm"] == pytest.approx(1.0)
    assert gaps["left_journal_to_spacer_gap_mm"] == pytest.approx(1.5)
    assert gaps["right_journal_to_shoulder_gap_mm"] == pytest.approx(1.0, abs=1e-5)
    assert gaps["right_shoulder_to_spacer_gap_mm"] == pytest.approx(6.5)


def test_outer_ring_float_budget_and_seat_width_are_consistent():
    f = mod.build()["floating_mount_concept"]
    assert f["illustrative_float_budget_each_side_mm"] == 0.5
    assert f["illustrative_total_float_range_mm"] == 1.0
    assert f["illustrative_housing_seat_axial_width_min_mm"] == 15.0


def test_steel_shaft_and_steel_housing_at_same_delta_temperature_have_zero_relative_growth():
    value = mod.relative_thermal_growth_mm(223.0, 12.0, 80.0, 12.0, 80.0)
    assert value == pytest.approx(0.0, abs=1e-12)


def test_aluminium_housing_differential_growth_is_swept_and_sign_is_preserved():
    value = mod.relative_thermal_growth_mm(223.0, 12.0, 80.0, 23.0, 80.0)
    assert value == pytest.approx(-0.19624, rel=1e-9)


def test_worst_selected_thermal_sensitivity_is_below_float_allowance_but_not_release_proof():
    data = mod.build()
    f = data["floating_mount_concept"]
    assert f["thermal_sensitivity_max_magnitude_mm"] == pytest.approx(0.2676, rel=1e-9)
    assert f["remaining_one_sided_budget_after_thermal_sensitivity_mm"] == pytest.approx(0.2324, rel=1e-9)


def test_fit_classes_and_anti_creep_device_are_deliberately_unselected():
    data = mod.build()
    f = data["floating_mount_concept"]
    assert "no ISO fit class selected" in f["outer_ring_fit"]
    assert "no ISO fit class selected" in f["inner_ring_fit"]
    limitations = " ".join(data["limitations"]).lower()
    assert "creep/fretting" in limitations
    assert "material" in limitations


def test_output_files_include_blender_geometry_audit_and_thermal_sweep():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "v3_crossshaft_scene_geometry_v1.json").is_file()
    assert (OUT / "tr24x5_floating_bearing_mount_v1.json").is_file()
    assert (OUT / "bearing_interface_audit_v1.csv").is_file()
    assert (OUT / "floating_travel_thermal_sensitivity_v1.csv").is_file()
