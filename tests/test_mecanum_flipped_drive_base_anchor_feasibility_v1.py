"""Regression tests for the flipped outboard-drive / base-anchor feasibility screen."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_flipped_drive_and_base_anchor_feasibility_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_144_outboard_head_locations_are_screened():
    data = report()
    assert data["counts"]["interfaces"] == 16
    assert data["counts"]["fastening_sites"] == 144


def test_outboard_bit_corridor_is_clear_at_every_screened_site():
    counts = report()["counts"]
    assert counts["driver_bit_ray_samples"] == 144 * 13
    assert counts["driver_bit_ray_hits"] == 0
    assert counts["sites_with_all_driver_bit_rays_clear"] == 144


def test_outboard_heads_clear_roller_surfaces():
    counts = report()["counts"]
    assert counts["sites_with_outboard_head_clear_of_rollers"] == 144
    assert counts["outboard_head_to_roller_collision_sites"] == 0
    assert counts["head_to_roller_surface_overlap_pairs"] == 0


def test_actual_base_geometry_supports_eight_millimetre_anchor_depth_only_at_46_sites():
    counts = report()["counts"]
    assert counts["sites_with_base_intersection"] == 46
    assert counts["sites_with_8mm_nominal_blind_anchor_depth"] == 46


def test_base_anchor_is_not_accepted_as_a_uniform_144_site_solution():
    data = report()
    assert data["status"] == "FLIPPED_FASTENER_ARCHITECTURE_REQUIRES_GEOMETRY_REDESIGN"
    assert data["counts"]["sites_with_8mm_nominal_blind_anchor_depth"] < data["counts"]["fastening_sites"]


def test_screen_is_geometry_only_not_a_tapped_hole_or_joint_validation():
    assert report()["method"]["limitations"]
    assert report()["authorizations"] == {
        "fastener_standard_selected": False,
        "thread_defined": False,
        "material_selected": False,
        "preload_defined": False,
        "drive_tool_selected": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }
