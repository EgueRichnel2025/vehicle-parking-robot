# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_wheel_contact_target_registration_v1.json"
EXPECTED_WHEELS = {"Front_Left", "Front_Right", "Rear_Left", "Rear_Right"}
EXPECTED_ANGLES = [30.0, 45.0, 75.0, 90.0]


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_target_registration_reconciles_eight_pads_with_four_tyre_meshes():
    report = load_report()
    assert report["schema_version"] == "1.0"
    assert report["status"] == "WHEEL_CONTACT_TARGETS_REGISTERED_TO_V6_NOMINAL_STANDOFF"
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert len(report["pad_registrations"]) == 8
    assert set(report["wheel_pad_counts"]) == EXPECTED_WHEELS
    assert set(report["wheel_pad_counts"].values()) == {2}
    assert set(report["tyre_inventory"]) == EXPECTED_WHEELS


def test_all_pads_match_the_v6_two_millimetre_standoff_and_edge_relief():
    report = load_report()
    for row in report["pad_registrations"]:
        scene = row["current_stage2_follow_scene"]
        face = scene["front_face_gap_mm"]
        assert abs(face["min"] - 2.0) <= 0.01
        assert abs(face["p95"] - 5.74) <= 0.02
        assert abs(face["max"] - 6.0) <= 0.02
        assert scene["rubber_tyre_triangle_overlap_pairs"] == 0
        assert abs(scene["backing_all_vertex_gap_mm"]["min"] - 6.0) <= 0.02
        assert scene["nearest_nonassigned_tyre_gap_mm"] > 1_000.0


def test_all_pad_centres_match_the_nominal_v6_contact_patch_targets():
    report = load_report()
    for row in report["pad_registrations"]:
        measured = row["measured_target_center_relative_to_tyre_mm"]
        nominal = row["v6_nominal_target"]
        assert abs(measured["longitudinal_x_mm"] - nominal["patch_center_x_offset_from_wheel_axis_mm"]) <= 0.1
        assert 94.0 <= measured["inboard_side_y_mm"] <= 96.0
        assert abs(measured["height_world_z_mm"] - nominal["patch_center_z_mm"]) <= 0.1
        assert 250.0 <= measured["radial_xz_mm"] <= 256.0
        assert nominal["patch_projected_dimensions_mm"] == [70, 50]


def test_all_contact_meshes_follow_full_extension_and_share_the_deployed_yaw_endpoint():
    report = load_report()
    pose = report["pose"]
    assert pose["frame"] == 121
    assert pose["pivot_yaw_deg"] == 90.0
    assert pose["pivot_lift_mm"] == 47.0
    assert pose["stage2_absolute_extension_mm"] == 286.0
    assert pose["stage2_parented_contact_mesh_count"] == 32
    assert pose["stage2_parentage_mismatches"] == []
    assert len(pose["stage_offsets_by_module_mm"]) == 8
    for offsets in pose["stage_offsets_by_module_mm"].values():
        assert abs(offsets["stage1_local_x_mm"] - 96.0) <= 0.02
        assert abs(offsets["stage2_local_x_mm"] - 286.0) <= 0.02
    assert pose["fold_candidate_angles_deg"] == EXPECTED_ANGLES
    assert all(value == 0.0 for value in pose["additional_fold_yaw_at_frame_121_deg"].values())


def test_reference_v6_validation_is_reconciled_and_source_hashes_match():
    report = load_report()
    validation = json.loads((ROOT / "cad/reports/robot/wheel_contact_shoes_prototype_v6_validation.json").read_text(encoding="utf-8"))
    assert len(validation["tire_contact_bvh_checks"]) == 8
    for row in validation["tire_contact_bvh_checks"]:
        rubber = row["parts"]["_Contact_Rubber"]
        assert rubber["mesh_overlap_triangle_pairs"] == 0
        assert rubber["contact_face_vertex_gap_mm"] == {"min": 2.0, "p95": 5.74, "max": 6.0}
    for key in ("scene", "two_stage_builder_report", "two_stage_builder_source",
                "v6_prototype_builder", "v6_prototype_report", "v6_validation_report",
                "fold_candidate_aggregate", "auditor_source"):
        item = report["source_files"][key]
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key


def test_target_registration_is_not_a_loaded_contact_or_mechanical_release():
    report = load_report()
    assert report["engineering_release"] == "NOT_RELEASED"
    assert report["authorizations"]["production_scene_modified"] is False
    assert not report["authorizations"]["loaded_tyre_contact_authorized"]
    assert not report["authorizations"]["contact_pressure_validated"]
    assert not report["authorizations"]["tyre_deformation_validated"]
    assert not report["authorizations"]["vehicle_lifting_authorized"]
    assert not report["authorizations"]["structural_design_approved"]
    assert not report["authorizations"]["manufacturing_release_authorized"]
    limitations = " ".join(report["limitations"]).lower()
    assert "idealized" in limitations
    assert "physical tyre scan" in limitations
    assert "contact pressure" in limitations
