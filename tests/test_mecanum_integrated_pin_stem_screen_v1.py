"""Regression tests for the negative integrated pin-stem retrofit screen."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_integrated_pin_stem_screen_v1.json"
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
CANDIDATE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_integrated_pin_stem_screen_v1.blend"


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_is_explicitly_a_rejected_retrofit_screen() -> None:
    data = load_report()
    assert data["audit"] == "compact_v2_mecanum_integrated_pin_stem_screen_v1"
    assert data["status"] == "STEM_ONLY_RETROFIT_REJECTED_BY_STRUCTURAL_INTERSECTION_AND_DISCONNECTED_SUPPORT"
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_sha256_before"] == data["source_scene_sha256_after"]


def test_all_72_pins_and_144_end_sites_are_present() -> None:
    counts = load_report()["counts"]
    assert counts == {
        "roller_pins": 72,
        "pin_end_sites": 144,
        "candidate_stems": 144,
        "wheel_interfaces": 8,
    }


def test_candidate_stem_is_closed_and_single_component() -> None:
    stats = load_report()["candidate_stem_mesh"]
    assert stats["nonmanifold_edges"] == 0
    assert stats["connected_components"] == 1
    assert stats["volume_mm3"] == pytest.approx(532.101832, abs=0.001)


def test_stem_does_not_connect_to_existing_standoff() -> None:
    data = load_report()["representative_support_union"]
    assert data["closed_manifold"] is True
    assert data["mesh"]["nonmanifold_edges"] == 0
    assert data["mesh"]["connected_components"] == 2
    assert data["single_connected_component"] is False


def test_exact_intersections_confirm_side_plate_and_wheel_ring_conflicts() -> None:
    probes = load_report()["representative_exact_intersections"]
    by_prefix = {item["target"].split(" | ")[0]: item for item in probes}
    assert by_prefix["MECANUM_SIDE_PLATE"]["positive_volume"] is True
    assert by_prefix["MECANUM_SIDE_PLATE"]["mesh"]["volume_mm3"] == pytest.approx(129.310313, abs=0.001)
    assert by_prefix["DRIVE_WHEEL_RING"]["positive_volume"] is True
    assert by_prefix["DRIVE_WHEEL_RING"]["mesh"]["volume_mm3"] == pytest.approx(532.101832, abs=0.001)


def test_monoblock_boolean_transform_sensitivity_is_not_overstated() -> None:
    data = load_report()["representative_boolean_transform_sensitivity"]
    assert data["classification_sensitive_targets"] == [
        "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | Front | front_left | LEFT"
    ]
    original = next(
        item for item in load_report()["representative_exact_intersections"]
        if item["target"].startswith("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | ")
    )
    applied = next(
        item for item in data["rotation_applied_results"]
        if item["target"].startswith("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | ")
    )
    assert original["positive_volume"] is True
    assert applied["positive_volume"] is False


def test_all_sites_show_surface_overlap_with_side_plate_and_monoblock() -> None:
    data = load_report()["all_site_surface_collision_screen"]
    assert data["candidate_stems_with_surface_overlaps"] == 144
    assert data["candidate_stems_with_side_plate_surface_overlaps"] == 144
    assert data["candidate_stems_with_spider_monoblock_surface_overlaps"] == 144
    assert data["surface_triangle_pair_count"] > 50_000


def test_representative_stem_does_not_intersect_pin_or_cartridge() -> None:
    probes = load_report()["representative_exact_intersections"]
    by_prefix = {item["target"].split(" | ")[0]: item for item in probes}
    for prefix in ("MECANUM_ROLLER_AXLE_PIN", "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE"):
        assert by_prefix[prefix]["positive_volume"] is False
        assert by_prefix[prefix]["mesh"]["volume_mm3"] == 0.0


def test_no_design_or_operation_authorization_is_granted() -> None:
    assert all(value is False for value in load_report()["authorizations"].values())


def test_source_and_candidate_scenes_exist() -> None:
    assert SOURCE.exists()
    assert CANDIDATE.exists()


def test_inherited_tunnel_clearance_is_discrete_not_a_fit_qualification() -> None:
    data = load_report()["inherited_support_tunnel_screen"]
    assert data["sampled_rays"] == 19_904
    assert data["candidate_stem_radius_mm"] == pytest.approx(3.975)
    assert data["minimum_sampled_radial_clearance_mm"] == pytest.approx(0.060442, abs=1e-6)
    assert "not a tolerance fit" in load_report()["parameters"]["fit_basis"]
