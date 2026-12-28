import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "simulation/results/compact_v2_mecanum_relief_local_plate_thickness_v1.json"
BUILD = ROOT / "simulation/results/compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1_validation.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_wall_thickness_audit_is_read_only_and_covers_all_144_sites():
    report = read(AUDIT)
    assert report["status"] == "R0_402_DEPTH_RELIEF_LOCAL_WALL_THICKNESS_SCREEN_FAILED_NOT_STRUCTURAL"
    assert report["source_scene_unchanged"] is True
    assert report["source_scene_sha256_before"] == report["source_scene_sha256_after"] == sha256(SCENE)
    assert report["counts"]["interfaces"] == 16
    assert report["counts"]["site_interface_pairs"] == 144
    assert report["counts"]["rectangular_relief_samples"] == 335440


def test_mouth_depth_exceeds_sampled_local_wall_in_many_key_sites():
    report = read(AUDIT)
    assert report["geometry"]["relief_depth_mm"] == 0.402
    assert report["geometry"]["minimum_exploratory_residual_floor_mm"] == 0.15
    assert report["geometry"]["local_wall_thickness_threshold_mm"] == 0.552
    assert report["counts"]["rectangular_reliefs_with_sampled_breakthrough_risk"] == 104
    assert report["counts"]["rectangular_reliefs_below_0_15mm_residual_floor_screen"] == 112
    assert report["authorizations"]["local_wall_thickness_validated_for_all_reliefs"] is False
    assert report["authorizations"]["all_relief_floors_preserved"] is False


def test_each_site_index_retains_expected_risk_counts():
    summary = read(AUDIT)["summary_by_site_index"]
    expected = {
        "1": (16, 16, 0.0245),
        "2": (16, 16, 0.0355),
        "3": (16, 16, 0.0),
        "4": (8, 8, 0.2953),
        "5": (8, 8, 0.2858),
        "6": (16, 16, 0.3680),
        "7": (8, 8, 0.2858),
        "8": (8, 8, 0.2953),
        "9": (8, 16, 0.0254),
    }
    for index, (breakthrough, floor, minimum) in expected.items():
        row = summary[index]
        assert row["sites_with_sampled_breakthrough_risk"] == breakthrough
        assert row["sites_below_0_15mm_residual_floor_screen"] == floor
        assert abs(row["minimum_local_plate_thickness_mm"] - minimum) < 0.001


def test_site3_clipback_010_fails_but_085_is_only_a_diagnostic_trial():
    report = read(AUDIT)
    trials = report["site3_corner_clipback_trials_summary"]
    assert trials["0.10"]["sites_with_sampled_breakthrough_risk"] == 16
    assert trials["0.10"]["sites_below_0_15mm_residual_floor_screen"] == 16
    assert trials["0.85"]["sites_with_sampled_breakthrough_risk"] == 0
    assert trials["0.85"]["sites_below_0_15mm_residual_floor_screen"] == 0
    assert trials["0.85"]["minimum_local_plate_thickness_mm"] > 0.552
    assert any("0.85 mm site-3 corner clipback is a diagnostic trial only" in item for item in report["limitations"])


def test_reopened_site3_candidate_is_explicitly_rejected_on_corner_floor_ray():
    build = read(BUILD)
    validation = read(VALIDATION)
    assert build["disposition"]["candidate_accepted"] is False
    assert validation["status"] == "INDEPENDENT_REOPEN_VALIDATION_FAILED_MECANUM_SHEAR_KEY_SITE3_LOCAL_RELIEF_V1"
    assert validation["counts"]["root_fillet_rays_checked"] == 144
    assert validation["counts"]["clipped_corner_floor_rays_checked"] == 0
    assert validation["authorizations"]["structural_release"] is False
    assert validation["authorizations"]["manufacturing_release"] is False
    assert validation["authorizations"]["loaded_operation_authorized"] is False
