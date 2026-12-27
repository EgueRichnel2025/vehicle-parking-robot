import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_face_support_boundary_refinement_v1.json"
COARSE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"


def load(path=REPORT):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows_by_radius(data):
    return {round(float(row["root_fillet_radius_mm"]), 3): row for row in data["results"]}


def test_boundary_refinement_is_tied_to_the_unchanged_validated_v1_source():
    data = load()
    assert data["study"] == "compact_v2_mecanum_shear_key_root_fillet_face_support_boundary_refinement_v1"
    assert data["status"] == "R0401_R0402_FACE_SUPPORT_BOUNDARY_REFINED_AT_0P10_MM_GRID_GEOMETRY_ONLY"
    assert data["source_scene_sha256"] == sha256(SCENE)
    assert data["authorizations"]["source_scene_modified"] is False
    assert data["authorizations"]["source_v1_independent_validation_passed"] is True
    assert data["authorizations"]["all_16_side_plate_bvhs_reopened"] is True
    assert data["authorizations"]["cad_variant_scene_created"] is False


def test_boundary_refinement_uses_001mm_radius_steps_and_010mm_spatial_pitch():
    data = load()
    radii = data["method"]["candidate_radii_mm"]
    assert radii == [round(value / 1000, 3) for value in range(400, 411)]
    assert data["method"]["sample_grid_step_mm"] == 0.1
    assert "0.10 mm" in data["method"]["spatial_sampling"]
    assert "0.10 mm pitch" in data["boundary"]["interpretation"]


def test_r0400_and_r0401_pass_all_144_sites_and_r0402_fails_once_per_interface():
    rows = rows_by_radius(load())
    for radius in (0.400, 0.401):
        row = rows[radius]
        assert row["all_144_relief_rings_supported"] is True
        assert row["sites_passed"] == row["site_count"] == 144
        assert row["ring_samples_missing"] == 0
    first_fail = rows[0.402]
    assert first_fail["all_144_relief_rings_supported"] is False
    assert first_fail["sites_passed"] == 128
    assert first_fail["ring_samples_missing"] == 16
    assert first_fail["first_failure"]["interface"] == ["Front", "front_left", "LEFT"]
    assert first_fail["first_failure"]["site_index"] == 3
    assert first_fail["first_failure"]["ring_sample_count"] == 960
    assert first_fail["first_failure"]["ring_sample_missing_count"] == 1
    assert first_fail["first_failure"]["first_missing_points_local_xz_mm"] == [[-26.6636, 27.22531]]


def test_boundary_is_a_sampled_geometry_limit_not_a_released_design_radius():
    data = load()
    assert data["boundary"]["largest_sampled_radius_passing_all_144_sites_mm"] == 0.401
    assert data["boundary"]["next_sampled_radius_failing_any_site_mm"] == 0.402
    for row in data["results"]:
        assert row["minimum_counterbore_edge_gap_mm"] >= 1.0
        assert row["minimum_outer_radial_ligament_mm"] >= 2.0
        assert row["minimum_inner_radial_ligament_mm"] >= 2.0
    auth = data["authorizations"]
    assert auth["root_fillet_radius_selected_for_release"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
    assert data["limitations"]


def test_r0401_minimum_geometric_margins_are_recorded_explicitly():
    row = rows_by_radius(load())[0.401]
    assert abs(row["entry_relief_radial_length_mm"] - 6.102) < 1e-9
    assert abs(row["entry_relief_tangential_width_mm"] - 4.102) < 1e-9
    assert abs(row["side_plate_residual_floor_outside_main_mortise_mm"] - 2.599) < 1e-9
    assert abs(row["minimum_counterbore_edge_gap_mm"] - 2.4507787186529635) < 1e-9
    assert abs(row["minimum_outer_radial_ligament_mm"] - 5.023697237712867) < 1e-9
    assert abs(row["minimum_inner_radial_ligament_mm"] - 12.223697237712866) < 1e-9


def test_coarse_grid_audit_is_retained_and_not_overwritten():
    data = load(COARSE_REPORT)
    assert data["study"] == "compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1"
    assert data["method"]["sample_grid_step_mm"] == 0.25
    assert data["boundary"]["largest_sampled_radius_passing_all_144_sites_mm"] == 0.4
    assert data["boundary"]["next_sampled_radius_failing_any_site_mm"] == 0.41
