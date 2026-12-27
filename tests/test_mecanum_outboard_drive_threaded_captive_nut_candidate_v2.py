"""Regression tests for the M3x0.5 threaded captive-nut V2 geometry candidate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v2_validation.json"
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v2.json"


def validation():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def build():
    return json.loads(BUILD_REPORT.read_text(encoding="utf-8"))


def test_threaded_candidate_contains_all_144_captive_fastener_sites():
    data = validation()
    counts = data["counts"]
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_GEOMETRY_ONLY"
    assert counts["caps"] == 16
    assert counts["monoblocks"] == 16
    assert counts["side_plates"] == 16
    assert counts["captive_nut_envelopes"] == 144
    assert counts["outboard_head_and_shank_envelopes"] == 144


def test_m3_thread_interface_is_measured_at_all_144_sites():
    thread = validation()["thread_interface"]
    assert thread["designation"] == "M3x0.5"
    assert thread["pitch_mm"] == 0.5
    assert thread["major_diameter_mm"] == 3.0
    assert thread["internal_tap_drill_bore_diameter_mm"] == 2.5
    assert thread["external_thread_root_core_diameter_mm"] == 2.387
    assert abs(thread["root_to_bore_radial_clearance_mm"] - 0.0565) < 1e-9
    assert thread["engagement_length_mm"] == 2.5
    assert thread["nominal_pitch_count"] == 5.0
    assert thread["all_144_thread_interface_envelopes_pass"] is True
    assert thread["thread_geometry_failures"] == []


def test_reopened_thread_bores_roots_and_engagement_are_within_geometry_tolerances():
    thread = validation()["thread_interface"]
    bore = thread["measured_nut_bore_diameter_range_mm"]
    core = thread["measured_thread_root_core_diameter_range_mm"]
    engagement = thread["measured_engagement_length_range_mm"]
    assert max(abs(value - 2.5) for value in bore) < 0.001
    assert max(abs(value - 2.387) for value in core) < 0.001
    assert max(abs(value - 2.5) for value in engagement) < 0.001


def test_threaded_fasteners_do_not_interpenetrate_the_tapped_nut_envelopes():
    counts = validation()["counts"]
    collisions = validation()["collisions"]
    assert counts["bolt_to_nut_intersections"] == 0
    assert collisions["bolt_nut_intersections"] == []
    assert collisions["nut_monoblock_intersections"] == []


def test_outer_layer_clearance_and_drive_access_are_preserved():
    data = validation()
    assert abs(data["clearance_budgets"]["shank_to_layer_bore_radial_mm"] - 0.1) < 1e-9
    assert data["tool_access"]["total_rays"] == 144 * 13
    assert data["tool_access"]["obstacle_hits"] == 0
    assert data["tool_access"]["all_sampled_rays_clear"] is True
    assert data["raised_arm_sweep"]["frames_checked"] == 181
    assert data["raised_arm_sweep"]["aabb_candidate_pairs"] == 0


def test_all_outer_layers_and_fastener_envelopes_remain_watertight():
    topology = validation()["topology"]
    assert topology["all_caps_watertight_single_component"] is True
    assert topology["all_monoblocks_watertight_single_component"] is True
    assert topology["all_sideplates_watertight_single_component"] is True
    assert topology["all_captive_nuts_watertight_single_component"] is True
    assert topology["all_outboard_fasteners_watertight_single_component"] is True


def test_thread_is_specified_as_an_envelope_not_a_helical_thread_release():
    auth = validation()["authorizations"]
    thread = validation()["thread_interface"]
    assert auth["thread_defined"] is True
    assert auth["helical_thread_profile_modelled"] is False
    assert auth["material_selected"] is False
    assert auth["preload_defined"] is False
    assert auth["joint_capacity_validated"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release_authorized"] is False
    assert thread["thread_fit_class_candidate"] == "6H_UNCONFIRMED"
    assert thread["thread_strength_validated"] is False
    assert build()["authorizations"]["thread_defined"] is True
