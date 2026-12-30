"""Regression tests for the geometry-only shared-carrier through-pin screen."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
BASE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_standoff_root_integrated_candidate_v1.blend"
CANDIDATE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend"


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_identity_and_source_preservation() -> None:
    data = load_report()
    assert data["audit"] == "compact_v2_mecanum_through_pin_carrier_screen_v1"
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_sha256_before"] == data["source_scene_sha256_after"]
    assert len(data["source_scene_sha256_before"]) == 64
    assert len(data["base_candidate_scene_sha256"]) == 64
    assert len(data["site_report_sha256"]) == 64


def test_complete_coverage_of_all_pins_carriers_and_bores() -> None:
    counts = load_report()["counts"]
    assert counts == {
        "roller_pins": 72,
        "pin_end_sites": 144,
        "shared_side_carriers": 16,
        "bored_carrier_interfaces": 16,
        "through_bores": 144,
        "representative_exact_pin_to_carrier_probes": 16,
        "wheel_roots": 8,
    }


def test_every_final_carrier_is_closed_and_single_component() -> None:
    records = load_report()["carrier_records"]
    assert len(records) == 16
    for record in records:
        stats = record["combined_carrier"]
        assert record["single_closed_manifold_carrier"] is True
        assert stats["connected_components"] == 1
        assert stats["nonmanifold_edges"] == 0
        assert stats["boundary_edges"] == 0
        assert stats["closed_manifold"] is True
        assert stats["volume_mm3"] > 0


def test_boolean_cleanup_removes_only_four_reported_zero_volume_slivers() -> None:
    data = load_report()
    cleanup = data["boolean_cleanup_summary"]
    assert cleanup["carriers_with_zero_volume_slivers_removed"] == 4
    assert cleanup["zero_volume_slivers_removed"] == 4
    assert cleanup["total_removed_sliver_surface_area_mm2"] == pytest.approx(0.016118626, abs=1e-9)
    assert cleanup["maximum_removed_sliver_volume_mm3"] <= 1e-8
    removed = [item for row in data["carrier_records"] for item in row["zero_volume_boolean_slivers_removed"]]
    assert len(removed) == 4
    for item in removed:
        assert item["vertices"] <= 8
        assert item["faces"] <= 5
        assert item["volume_mm3"] <= 1e-8
        assert item["surface_area_mm2"] <= 0.01
        assert max(item["bbox_extents_mm"]) <= 0.4


def test_through_bore_and_shaft_dimensions_are_geometry_only() -> None:
    data = load_report()
    assert data["parameters"]["carrier_bore_diameter_mm"] == pytest.approx(8.088530451232796)
    shafts = data["shaft_records"]
    assert len(shafts) == 72
    diameters = [item["diameter_mm"] for item in shafts]
    lengths = [item["length_mm"] for item in shafts]
    assert min(diameters) > 7.88
    assert max(diameters) < 7.90
    assert min(lengths) > 71.0
    assert max(lengths) < 71.2
    assert data["parameters"]["through_pin_geometry_is_a_cylindrical_proxy_without_grooves_threads_or_heads"] is True


def test_all_pin_ends_project_beyond_the_carrier_but_no_retainer_is_selected() -> None:
    data = load_report()
    summary = data["pin_end_protrusion_summary_mm"]
    assert summary["all_ends_positive"] is True
    assert summary["minimum_beyond_carrier"] == pytest.approx(0.730017, abs=1e-6)
    assert summary["maximum_beyond_carrier"] == pytest.approx(1.703954, abs=1e-6)
    assert len(data["pin_end_protrusion_records"]) == 144
    assert all(item["shaft_protrusion_beyond_carrier_mm"] > 0 for item in data["pin_end_protrusion_records"])
    assert data["authorizations"]["pin_groove_or_thread_selected"] is False
    assert data["authorizations"]["retention_hardware_selected"] is False


def test_representative_exact_pin_carrier_probes_have_no_positive_volume() -> None:
    probes = load_report()["representative_exact_pin_carrier_intersections"]
    assert len(probes) == 16
    for item in probes:
        assert item["intersection_volume_mm3"] <= 1e-4
        assert item["intersection_mesh"]["nonmanifold_edges"] == 0


def test_same_wheel_bvh_screen_has_no_shaft_surface_overlaps() -> None:
    data = load_report()["all_pin_environment_surface_screen"]
    assert data["shafts_total"] == 72
    assert data["shafts_with_surface_overlaps"] == 0
    assert data["surface_triangle_pair_count"] == 0
    assert data["blocker_triangle_pair_totals"] == {}
    assert "not a continuous clearance or vehicle-global service-access proof" in data["scope"]
    assert "vehicle-global" in data["scope"]


def test_no_structural_or_manufacturing_release_is_authorized() -> None:
    authorizations = load_report()["authorizations"]
    assert authorizations
    assert all(value is False for value in authorizations.values())


def test_source_base_and_candidate_scenes_exist() -> None:
    assert SOURCE_SCENE.exists()
    assert BASE_SCENE.exists()
    assert CANDIDATE_SCENE.exists()
