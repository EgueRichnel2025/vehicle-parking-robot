"""Regression tests for the standard through-pin end-retainer compatibility screen."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_end_retainer_screen_v1.json"
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend"


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_identity_and_source_scene_is_read_only() -> None:
    data = load_report()
    assert data["audit"] == "compact_v2_mecanum_through_pin_end_retainer_screen_v1"
    assert data["source_candidate_scene_unchanged"] is True
    assert data["source_candidate_scene_sha256_before"] == data["source_candidate_scene_sha256_after"]
    assert len(data["source_candidate_scene_sha256_before"]) == 64
    assert len(data["source_pin_report_sha256"]) == 64
    assert len(data["source_site_report_sha256"]) == 64
    assert SOURCE_SCENE.exists()


def test_all_72_shafts_and_144_end_sites_are_screened() -> None:
    data = load_report()
    assert data["counts"] == {"shafts": 72, "pin_end_sites": 144, "shared_side_carriers": 16}
    assert len(data["per_pin_end_records"]) == 144


def test_din471_size8_axial_envelope_fails_as_a_complete_two_end_solution() -> None:
    summary = load_report()["axial_packaging_summary"]["din471_size_8"]
    assert summary["simplified_minimum_projection_mm"] == pytest.approx(1.5)
    assert summary["ends_passing"] == 48
    assert summary["ends_total"] == 144
    assert summary["ends_failing"] == 96
    assert summary["shafts"] == {
        "shafts_with_both_ends_passing": 0,
        "shafts_with_one_end_passing": 48,
        "shafts_with_neither_end_passing": 24,
        "shafts_total": 72,
    }
    assert summary["minimum_additional_extension_to_reach_threshold_mm"] == pytest.approx(0.7699833318)


def test_din6799_size6_axial_envelope_fails_at_every_pin_end() -> None:
    summary = load_report()["axial_packaging_summary"]["din6799_size6"]
    assert summary["simplified_minimum_projection_mm"] == pytest.approx(1.94)
    assert summary["ends_passing"] == 0
    assert summary["ends_total"] == 144
    assert summary["shafts"]["shafts_with_both_ends_passing"] == 0
    assert summary["shafts"]["shafts_with_one_end_passing"] == 0
    assert summary["shafts"]["shafts_with_neither_end_passing"] == 72
    assert summary["minimum_additional_extension_to_reach_threshold_mm"] == pytest.approx(1.2099833318)


def test_every_outboard_carrier_face_is_sampled_with_24_radial_rays() -> None:
    data = load_report()
    seat = data["outboard_carrier_seat_screen"]
    assert seat["ends_with_all_24_rays_hit"] == 144
    assert seat["ends_total"] == 144
    assert seat["all_radial_rays_hit"] is True
    assert seat["median_of_per_end_median_normal_angles_deg"] == pytest.approx(45.0000445, abs=0.001)
    low, high = seat["per_end_median_normal_angle_range_deg"]
    assert low == pytest.approx(45.0, abs=0.001)
    assert high == pytest.approx(45.0, abs=0.001)
    for record in data["per_pin_end_records"]:
        probe = record["outboard_seat_probe"]
        assert probe["radial_probe_count"] == 24
        assert probe["radial_probe_hits"] == 24
        assert probe["radial_probe_misses"] == 0
        assert len(probe["samples"]) == 24
        assert probe["surface_normal_to_shaft_angle_median_deg"] == pytest.approx(45.0, abs=0.001)


def test_idealized_plane_mismatch_is_consistent_with_the_45_degree_seat() -> None:
    mismatch = load_report()["outboard_carrier_seat_screen"]["idealized_inclined_plane_envelope"]
    assert mismatch["din471_8"]["outside_diameter_mm"] == pytest.approx(14.7)
    assert mismatch["din471_8"]["idealized_axial_plane_offset_across_diameter_mm"] == pytest.approx(10.394, abs=0.002)
    assert mismatch["din6799_size6"]["outside_diameter_mm"] == pytest.approx(12.3)
    assert mismatch["din6799_size6"]["idealized_axial_plane_offset_across_diameter_mm"] == pytest.approx(8.697, abs=0.002)


def test_no_retainer_groove_seat_or_structural_release_is_selected() -> None:
    data = load_report()
    assert data["decision"]["din471_size_8_compatible_as_complete_current_geometry"] is False
    assert data["decision"]["din6799_size6_compatible_as_complete_current_geometry"] is False
    assert all(value is False for value in data["authorizations"].values())
    assert "ROB-02 and MOB-01 remain BLOCKED" in data["authorization_summary"]
