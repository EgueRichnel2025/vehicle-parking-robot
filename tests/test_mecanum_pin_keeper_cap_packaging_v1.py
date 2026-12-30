"""Regression tests for the negative Mecanum pin keeper-cap packaging screen."""
from __future__ import annotations

import json
import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_pin_keeper_cap_packaging_v1.json"


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_identifies_negative_packaging_result() -> None:
    data = load_report()
    assert data["audit"] == "compact_v2_mecanum_pin_keeper_cap_packaging_v1"
    assert data["status"] == "KEEPER_CAP_LAYOUT_BLOCKED_BY_EXISTING_ASSEMBLY_COLLISIONS"
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_sha256_before"] == data["source_scene_sha256_after"]


def test_all_72_pins_and_144_ends_are_covered() -> None:
    data = load_report()
    counts = data["counts"]
    assert counts["roller_pins"] == 72
    assert counts["pin_end_sites"] == 144
    assert counts["keeper_caps"] == 144
    assert counts["fastener_envelopes"] == 576
    assert counts["wheel_interfaces"] == 8
    assert len(data["site_records"]) == 144


def test_boss_preserves_positive_sampled_pin_end_clearance() -> None:
    data = load_report()["reconciled_pin_and_support_geometry"]
    assert 7.88 < data["pin_diameter_min_max_mm"][0] < 7.90
    assert 7.88 < data["pin_diameter_min_max_mm"][1] < 7.90
    lo, hi = data["resulting_pin_end_clearance_min_max_mm"]
    assert 0.099 <= lo <= 0.101
    assert 0.103 <= hi <= 0.106


def test_cap_and_fastener_meshes_are_closed_single_components() -> None:
    data = load_report()
    for key in ("cap_mesh", "fastener_mesh"):
        stats = data[key]
        assert stats["nonmanifold_edges"] == 0
        assert stats["connected_components"] == 1
        assert stats["faces"] > 0
        assert stats["volume_mm3"] > 0


def test_boss_has_positive_sampled_tunnel_clearance() -> None:
    data = load_report()["boss_bore_radial_screen"]
    assert data["sampled_rays"] > 19_000
    assert data["sampled_minimum_radial_clearance_mm"] >= 0.05
    assert data["negative_clearance_sample_count"] == 0
    assert data["sampling_is_discrete_not_a_continuous_clearance_proof"] is True


def test_every_cap_site_has_existing_assembly_surface_overlaps() -> None:
    data = load_report()["same_wheel_mesh_collision_screen"]
    assert data["caps_with_triangle_surface_overlaps"] == 144
    assert data["triangle_pair_count"] > 70_000
    totals = data["obstacle_triangle_pair_totals"]
    assert any(name.startswith("MECANUM_SIDE_PLATE | ") for name in totals)
    assert any(name.startswith("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | ") for name in totals)
    assert any(name.startswith("DRIVE_WHEEL_RING | ") for name in totals)
    exact = data["representative_blender_exact_intersection_probes"]
    assert len(exact) == 3
    assert data["representative_positive_closed_volume_intersection_count"] == 3
    assert all(item["positive_closed_volume_intersection"] for item in exact)
    assert all(item["intersection_mesh"]["nonmanifold_edges"] == 0 for item in exact)
    volumes = [item["intersection_mesh"]["volume_mm3"] for item in exact]
    assert volumes == pytest.approx([177.441735, 81.137544, 764.669945], abs=0.001)


def test_four_fastener_locations_have_no_supported_mesh_seats() -> None:
    data = load_report()["fastener_seat_material_screen"]
    assert data["proposed_fastener_hole_sites"] == 576
    assert data["sites_with_center_and_1_20mm_ring_inside_support_at_all_three_depths"] == 0
    assert data["failed_sites"] == 576
    assert data["method"].startswith("Odd/even ray parity")


def test_no_design_or_operation_authorization_is_granted() -> None:
    assert all(value is False for value in load_report()["authorizations"].values())
