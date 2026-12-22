import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/sweep_tr24x5_nut_travel_buckling_v1.py"
OUT = ROOT / "simulation/results/tr24x5_nut_travel_buckling_v1"

spec = importlib.util.spec_from_file_location("nut_travel_buckling_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_euler_formula_matches_historical_300mm_pinned_reference():
    assert mod.euler_critical_load_n(18.5, 300.0, 1.0) == pytest.approx(132413.8286, rel=1e-6)


def test_cad_motion_extraction_covers_full_nut_travel_and_spacing():
    data = mod.build()
    summary = data["travel_summary"]
    assert summary["analyzed_frames"] == 36
    assert summary["nut_travel_mm"] == pytest.approx(284.6148, abs=0.002)
    assert summary["nut_block_spacing_mm"] == pytest.approx(76.0, abs=0.002)
    assert summary["retracted_nut_centres_y_mm"] == pytest.approx([-180.3074, -104.3074], abs=0.002)
    assert summary["full_lift_nut_centres_y_mm"] == pytest.approx([104.3074, 180.3074], abs=0.002)


def test_full_course_nut_blocks_remain_inside_defined_threaded_section():
    data = mod.build()
    summary = data["travel_summary"]
    assert summary["all_sampled_nut_blocks_within_threaded_section"] is True
    assert summary["minimum_thread_entry_margin_mm_over_motion"] == pytest.approx(37.6926, abs=0.002)
    assert summary["minimum_thread_exit_margin_mm_over_motion"] == pytest.approx(27.6926, abs=0.002)


def test_maximum_compression_span_is_taken_at_full_lift_far_nut_face():
    summary = mod.build()["travel_summary"]
    assert summary["maximum_compression_length_frame"] == 36
    assert summary["maximum_compression_length_to_far_nut_outer_face_mm"] == pytest.approx(516.3074, abs=0.002)
    assert summary["maximum_compression_length_to_nut_centre_mm"] == pytest.approx(499.3074, abs=0.002)
    assert summary["full_lift_span_from_fixed_pressure_plane_1_to_nut_face_mm"] == pytest.approx(523.3074, abs=0.002)
    assert summary["full_lift_span_from_fixed_pressure_plane_2_to_nut_face_mm"] == pytest.approx(509.3074, abs=0.002)
    assert summary["conservative_maximum_span_from_fixed_pair_to_nut_face_mm"] == pytest.approx(523.3074, abs=0.002)
    assert summary["distal_bearing_centre_minus_farthest_nut_face_at_full_lift_mm"] == pytest.approx(42.6926, abs=0.002)


def test_full_lift_euler_sensitivities_use_explicit_boundary_factors():
    data = mod.build()
    result = data["euler_sensitivity_at_full_lift_from_pair_centroid"]
    conservative = data["euler_sensitivity_at_full_lift_conservative_fixed_row_span"]
    assert result["fixed_pinned_ideal"]["K_factor"] == 0.7
    assert result["pinned_pinned_ideal"]["K_factor"] == 1.0
    assert result["fixed_free_boundary"]["K_factor"] == 2.0
    assert result["fixed_free_boundary"]["critical_load_N"] == pytest.approx(11176.33, rel=1e-4)
    assert result["fixed_free_boundary"]["critical_load_over_axial_load"] == pytest.approx(7.9611, rel=1e-4)
    assert conservative["fixed_free_boundary"]["effective_span_mm"] == pytest.approx(523.3074, abs=0.002)
    assert conservative["fixed_free_boundary"]["critical_load_N"] == pytest.approx(10879.33, rel=1e-4)
    assert conservative["fixed_free_boundary"]["critical_load_over_axial_load"] == pytest.approx(7.7496, rel=1e-4)
    assert conservative["pinned_pinned_ideal"]["critical_load_over_axial_load"] > conservative["fixed_free_boundary"]["critical_load_over_axial_load"]


def test_old_cassette_screw_geometry_is_flagged_as_incompatible_with_updated_supports():
    data = mod.build()
    legacy = data["legacy_cassette_geometry"]
    current = data["updated_bearing_detail_geometry"]
    assert legacy["source_screw_axis_length_mm"] == pytest.approx(520.0)
    assert legacy["updated_fixed_pair_envelope_outside_legacy_shaft_envelope"] is True
    assert legacy["updated_fixed_pair_centres_outside_legacy_shaft_envelope_y_mm"] == [-326.0, -312.0]
    assert current["shaft_root_core_length_mm"] == pytest.approx(620.0)
    assert current["threaded_length_mm"] == pytest.approx(460.0)
    assert current["fixed_7204_pair_centres_y_mm"] == [-326.0, -312.0]
    assert current["distal_NU204_centre_y_mm"] == pytest.approx(240.0)


def test_frame_sweep_reports_monotonic_compression_span_growth():
    rows = mod.build()["frame_sweep"]
    spans = [row["compression_length_to_nut_outer_face_mm"] for row in rows]
    assert all(a <= b for a, b in zip(spans, spans[1:]))
    assert all(row["nut_group_within_threaded_section"] for row in rows)


def test_invalid_euler_inputs_are_rejected():
    with pytest.raises(ValueError):
        mod.euler_critical_load_n(0, 300, 1)
    with pytest.raises(ValueError):
        mod.euler_critical_load_n(18.5, -1, 1)
    with pytest.raises(ValueError):
        mod.euler_critical_load_n(18.5, 300, 0)


def test_output_files_are_written():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_nut_travel_buckling_v1.json").is_file()
    assert (OUT / "nut_travel_buckling_frame_sweep.csv").is_file()
    layout = OUT / "nut_travel_bearing_layout.svg"
    assert layout.is_file()
    svg_text = layout.read_text(encoding="utf-8")
    assert "TR24×5" in svg_text
    assert "523.3 mm" in svg_text
    assert "520 mm" in svg_text
