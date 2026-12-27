"""Regression tests for the Mecanum shear-key root-fillet radius sweep."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SWEEP_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_radius_sweep_v1.json"
V1_VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sweep():
    return read_json(SWEEP_REPORT)


def accepted_by_radius(data):
    return {round(float(row["root_fillet_radius_mm"]), 2): row for row in data["accepted_variants"]}


def test_sweep_traces_every_candidate_to_independently_validated_v1_source():
    data = sweep()
    v1 = read_json(V1_VALIDATION)
    assert v1["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY"
    assert data["source_validation"].endswith("compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json")
    assert data["authorizations"]["all_built_variants_from_independently_validated_v1_source"] is True
    assert data["authorizations"]["all_requested_radii_evaluated"] is True


def test_r015_r025_and_r035_are_saved_geometry_candidates_with_complete_screens():
    data = sweep()
    accepted = accepted_by_radius(data)
    assert set(accepted) == {0.15, 0.25, 0.35}
    for radius, row in accepted.items():
        scene = ROOT / row["scene"]
        build_path = ROOT / row["build_report"]
        validation_path = ROOT / row["independent_validation"]
        assert scene.is_file() and scene.stat().st_size > 0
        assert build_path.is_file()
        assert validation_path.is_file()
        build = read_json(build_path)
        validation = read_json(validation_path)
        assert abs(build["geometry"]["root_fillet_radius_mm"] - radius) < 1e-9
        assert build["counts"]["total_root_fillets"] == 144
        assert build["counts"]["total_mortise_entry_reliefs"] == 144
        assert row["all_modified_meshes_closed_manifold_single_component"] is True
        assert row["minimum_entry_relief_ring_samples_per_interface"] == 360
        assert row["minimum_counterbore_edge_gap_mm"] >= 1.0
        assert row["minimum_outer_radial_ligament_mm"] >= 2.0
        assert row["minimum_inner_radial_ligament_mm"] >= 2.0
        expected_validation_status = (
            "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V2_GEOMETRY_ONLY"
            if radius == 0.25
            else "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_RADIUS_VARIANT_GEOMETRY_ONLY"
        )
        assert validation["status"] == expected_validation_status
        counts = validation["counts"]
        assert counts["interfaces"] == 16
        assert counts["fastener_envelopes_preserved"] == 144
        assert counts["captive_nut_envelopes_preserved"] == 144
        for check in ("root_fillet_rays_checked", "tongue_tip_rays_checked", "main_mortise_floor_rays_checked", "entry_relief_floor_rays_checked"):
            assert counts[check] == 144
        assert validation["failures"] == []


def test_larger_radius_increases_geometry_edit_and_reduces_clearance_margin():
    accepted = accepted_by_radius(sweep())
    r015, r025, r035 = (accepted[r] for r in (0.15, 0.25, 0.35))
    assert r015["mean_monoblock_volume_delta_mm3_per_interface"] < r025["mean_monoblock_volume_delta_mm3_per_interface"]
    assert r025["mean_monoblock_volume_delta_mm3_per_interface"] < r035["mean_monoblock_volume_delta_mm3_per_interface"]
    assert r015["minimum_counterbore_edge_gap_mm"] > r025["minimum_counterbore_edge_gap_mm"]
    assert r025["minimum_counterbore_edge_gap_mm"] > r035["minimum_counterbore_edge_gap_mm"]
    assert r015["minimum_outer_radial_ligament_mm"] > r025["minimum_outer_radial_ligament_mm"]
    assert r025["minimum_outer_radial_ligament_mm"] > r035["minimum_outer_radial_ligament_mm"]


def test_r050_is_explicitly_rejected_before_scene_or_build_report_is_saved():
    data = sweep()
    rejected = data["rejected_variants"]
    assert len(rejected) == 1
    row = rejected[0]
    assert row["variant_id"] == "r050"
    assert row["root_fillet_radius_mm"] == 0.50
    assert row["status"] == "REJECTED_GEOMETRY_SCREEN"
    assert "crosses a face opening" in row["rejection_reason"]
    assert row["screen"] == "enlarged mortise entry-relief ring face-support ray-cast"
    assert row["scene_created"] is False
    assert row["build_report_created"] is False
    assert row["entry_relief_radial_length_mm"] == 6.3
    assert row["entry_relief_tangential_width_mm"] == 4.3
    assert row["entry_relief_depth_mm"] == 0.5
    rejected_scene = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_r050.blend"
    rejected_report = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_r050.json"
    assert not rejected_scene.exists()
    assert not rejected_report.exists()


def test_sweep_does_not_infer_strength_or_authorize_use():
    data = sweep()
    assert data["status"] == "ROOT_FILLET_RADIUS_GEOMETRY_SWEEP_COMPLETE_WITH_REJECTED_VARIANTS"
    auth = data["authorizations"]
    assert auth["all_built_variants_closed_manifold_single_component"] is True
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
    assert any("not a strength" in item for item in data["comparative_limitations"])
