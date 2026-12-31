# SPDX-License-Identifier: Apache-2.0
"""Regression checks for the 144-site oblique stationary-pin retention candidate."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
CANDIDATE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.blend"
BUILDER = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.py"
VALIDATOR = ROOT / "simulation/experiments/mechanical-design/validate_compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.py"
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.json"
VALIDATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1_validation.json"
CSV_REPORT = ROOT / "simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.csv"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-oblique-pin-retention-neck-boss-candidate-v1.md"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def test_candidate_sources_and_reproduction_artifacts_exist():
    for path in (SOURCE_SCENE, CANDIDATE_SCENE, BUILDER, VALIDATOR, BUILD_REPORT, VALIDATION_REPORT, CSV_REPORT, DOC):
        assert path.is_file()


def test_source_and_candidate_scene_hashes_are_traceable_and_source_is_unchanged():
    build = load_json(BUILD_REPORT)
    validation = load_json(VALIDATION_REPORT)
    assert sha256(SOURCE_SCENE) == build["source"]["scene_sha256_before"]
    assert build["source"]["scene_sha256_before"] == build["source"]["scene_sha256_after"]
    assert sha256(CANDIDATE_SCENE) == build["candidate_scene_sha256"]
    assert validation["source"]["candidate_scene_sha256"] == sha256(CANDIDATE_SCENE)
    assert validation["source"]["source_scene_unchanged"] is True


def test_all_144_pin_ends_and_16_monoblock_groups_are_present():
    build = load_json(BUILD_REPORT)
    validation = load_json(VALIDATION_REPORT)
    assert len(build["site_records"]) == 144
    assert len({row["site_id"] for row in build["site_records"]}) == 144
    assert build["counts"]["source_pins"] == 72
    assert build["counts"]["candidate_monoblocks"] == 16
    assert build["counts"]["candidate_sideplates"] == 16
    assert build["counts"]["candidate_tapped_pins"] == 72
    assert build["counts"]["sites_per_monoblock"] == [9]
    assert validation["counts"]["pass"] is True
    assert validation["counts"]["actual"]["sites_per_monoblock"] == [9]


def test_reopened_candidate_mesh_families_are_all_watertight_and_connected():
    validation = load_json(VALIDATION_REPORT)
    topology = validation["topology"]
    assert topology["pass"] is True
    assert all(row["watertight_manifold_one_component"] for row in topology["monoblocks"].values())
    assert all(row["watertight_manifold_one_component"] for row in topology["sideplates"].values())
    assert all(row["watertight_manifold_one_component"] for row in topology["pins"].values())
    assert len(topology["monoblocks"]) == 16
    assert len(topology["sideplates"]) == 16
    assert len(topology["pins"]) == 72


def test_all_144_head_seats_have_full_192_point_support():
    validation = load_json(VALIDATION_REPORT)
    support = validation["head_seat_support"]
    assert support["pass"] is True
    assert support["site_count"] == 144
    assert support["samples_per_site"] == 192
    assert support["fully_supported_site_count"] == 144
    assert all(row["sample_count"] == row["supported_sample_count"] == 192 for row in support["sites"])


def test_projected_monoblock_sideplate_interfaces_remain_aligned_and_supported():
    validation = load_json(VALIDATION_REPORT)
    projected = validation["projected_interface_overlap"]
    assert projected["pass"] is True
    assert projected["interface_count"] == 16
    assert projected["maximum_plane_deviation_mm"] <= 1e-4
    assert projected["minimum_projected_overlap_area_mm2"] > 1500.0
    assert projected["minimum_overlap_fraction_of_monoblock_face"] >= 0.95
    assert projected["maximum_unbacked_monoblock_area_mm2"] <= projected["maximum_source_unbacked_area_mm2"]
    assert projected["minimum_unbacked_area_improvement_mm2"] > 0.0


def test_nominal_clearances_walls_and_package_margin_are_positive():
    validation = load_json(VALIDATION_REPORT)
    geometry = validation["geometry_clearances"]
    package = validation["package_screen"]
    assert geometry["pass"] is True
    assert geometry["minimum_sideplate_estimated_outer_edge_ligament_mm"] > 0.5
    assert geometry["minimum_neck_radial_wall_mm"] >= 0.5
    assert geometry["minimum_boss_radial_wall_mm"] >= 0.5
    assert geometry["minimum_pin_remaining_radial_wall_mm"] > 3.0
    assert geometry["minimum_shank_radial_clearance_mm"] > 0.0
    assert geometry["minimum_head_radial_clearance_mm"] > 0.0
    assert geometry["minimum_thread_root_radial_clearance_mm"] > 0.0
    assert package["pass"] is True
    assert package["candidate_wheel_width_screen_mm"] < package["reference_package_limit_mm"]
    assert package["remaining_reference_package_margin_mm"] == pytest.approx(0.713, abs=0.01)


def test_representative_fastener_checks_pass_and_all_release_flags_remain_false():
    validation = load_json(VALIDATION_REPORT)
    checks = validation["representative_fastener_intersections"]
    assert checks["pass"] is True
    assert checks["sample_site_count"] == 8
    authorizations = validation["authorizations"]
    assert authorizations
    assert all(value is False for value in authorizations.values())


def test_csv_contains_exactly_the_144_unique_pin_end_register_rows():
    with CSV_REPORT.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 144
    ids = [(row["pin_source"], row["end"]) for row in rows]
    assert len(set(ids)) == 144


def test_validation_status_is_geometry_only_and_keeps_all_release_flags_closed():
    build = load_json(BUILD_REPORT)
    validation = load_json(VALIDATION_REPORT)
    assert validation["status"] == "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_STRUCTURAL_VALIDATION"
    assert validation["limitations"]
    assert all(value is False for value in build["authorizations"].values())
