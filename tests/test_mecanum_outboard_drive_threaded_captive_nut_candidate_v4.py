"""Regression tests for the V4 AF5.4 threaded captive-nut candidate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4_validation.json"


def build():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_v4_build_contains_all_144_threaded_fastener_sites():
    data = build()
    counts = data["counts"]
    assert data["status"] == "OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V4_GEOMETRY_BUILT_VALIDATION_PENDING"
    assert counts["interfaces"] == 16
    assert counts["total_sites"] == 144
    assert counts["captive_nut_envelopes"] == 144
    assert counts["outboard_fastener_envelopes"] == 144


def test_v4_pocket_reduces_nominal_af_clearance_to_0p05_per_flat():
    data = build()
    dims = data["dimensions"]
    budgets = data["clearance_budgets"]
    assert dims["monoblock_hex_pocket_across_flats_mm"] == 5.4
    assert dims["captive_nut_across_flats_mm"] == 5.3
    assert abs(budgets["captive_nut_to_pocket_across_flats_clearance_mm"] - 0.05) < 1e-9


def test_v4_retains_thread_and_axial_capture_geometry_from_v3():
    dims = build()["dimensions"]
    budgets = build()["clearance_budgets"]
    assert dims["thread_designation"] == "M3x0.5"
    assert dims["thread_tolerance_pair"] == "6H/6g"
    assert dims["thread_engagement_group"] == "N"
    assert dims["captive_nut_thickness_mm"] == 2.4
    assert dims["total_captive_nut_pocket_depth_mm"] == 2.5
    assert abs(budgets["nominal_captive_nut_axial_clearance_mm"] - 0.1) < 1e-9


def test_v4_independent_reopen_validation_passes_all_144_interfaces():
    data = validation()
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V4_GEOMETRY_ONLY"
    counts = data["counts"]
    assert counts["captive_nut_envelopes"] == 144
    assert counts["outboard_head_and_shank_envelopes"] == 144
    assert counts["bolt_to_nut_intersections"] == 0
    assert counts["driver_bit_ray_samples"] == 144 * 13
    assert counts["driver_bit_ray_hits"] == 0
    assert counts["raised_arm_frames_checked"] == 181


def test_v4_outer_layers_and_fasteners_are_watertight_without_structural_release():
    data = validation()
    topology = data["topology"]
    assert topology["all_caps_watertight_single_component"]
    assert topology["all_monoblocks_watertight_single_component"]
    assert topology["all_sideplates_watertight_single_component"]
    assert topology["all_captive_nuts_watertight_single_component"]
    assert topology["all_outboard_fasteners_watertight_single_component"]
    assert data["authorizations"]["structural_release"] is False
    assert data["authorizations"]["manufacturing_release_authorized"] is False
