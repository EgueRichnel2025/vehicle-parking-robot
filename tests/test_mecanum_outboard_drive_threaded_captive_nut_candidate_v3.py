"""Regression tests for the V3 axial-clearance threaded captive-nut candidate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v3.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v3_validation.json"


def test_v3_builder_records_144_m3_threaded_capture_sites():
    data = json.loads(BUILD.read_text(encoding="utf-8"))
    assert data["status"] == "OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V3_GEOMETRY_BUILT_VALIDATION_PENDING"
    assert data["counts"]["total_sites"] == 144
    assert data["counts"]["captive_nut_envelopes"] == 144
    assert data["dimensions"]["captive_nut_thickness_mm"] == 2.4
    assert data["dimensions"]["total_captive_nut_pocket_depth_mm"] == 2.5
    assert data["dimensions"]["thread_engagement_length_mm"] == 2.4


def test_v3_independent_reopen_validation_passes_all_threaded_envelopes():
    data = json.loads(VALIDATION.read_text(encoding="utf-8"))
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V3_GEOMETRY_ONLY"
    assert data["thread_interface"]["all_144_thread_interface_envelopes_pass"] is True
    assert data["thread_interface"]["nominal_pitch_count"] == 4.8
    assert data["thread_interface"]["thread_tolerance_pair"] == "6H/6g"
    assert data["thread_interface"]["engagement_group_N_for_all_144_sites"] is True


def test_v3_has_nominal_axial_clearance_and_no_fastener_collision():
    data = json.loads(VALIDATION.read_text(encoding="utf-8"))
    assert abs(data["captive_nut"]["nominal_axial_clearance_mm"] - 0.1) < 1e-6
    assert data["captive_nut"]["all_nut_axial_clearances_match_nominal"] is True
    assert data["counts"]["bolt_to_nut_intersections"] == 0
    assert data["collisions"]["bolt_nut_intersections"] == []


def test_v3_geometry_validation_keeps_release_gates_false():
    data = json.loads(VALIDATION.read_text(encoding="utf-8"))
    auth = data["authorizations"]
    assert auth["thread_defined"] is True
    assert auth["helical_thread_profile_modelled"] is False
    assert auth["material_selected"] is False
    assert data["thread_interface"]["thread_strength_validated"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release_authorized"] is False
