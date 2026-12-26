import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1_validation.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.blend"
RENDER_DIR = ROOT / "assets/renders/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1"


def build_report():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_sidecar_scene_and_three_renders_are_reproducibly_recorded():
    build = build_report()
    validation = validation_report()
    assert SCENE.is_file()
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == build["output_scene_sha256"]
    assert build["output_scene_sha256"] == validation["source_scene_sha256"]
    expected = (
        "dual_actuator_stowed_iso.png",
        "dual_actuator_fully_extended_iso.png",
        "dual_actuator_cross_section.png",
    )
    assert all((RENDER_DIR / name).is_file() and (RENDER_DIR / name).stat().st_size > 10000
               for name in expected)


def test_independent_actuator_layout_and_turn_count_targets_are_explicit():
    drive = build_report()["drive_layout"]
    assert drive["arm_modules_modelled"] == 1
    assert drive["stage1_stroke_mm"] == 96.0
    assert drive["stage2_relative_stroke_mm"] == 192.0
    assert drive["total_tip_stroke_mm"] == 288.0
    assert drive["stage1_screw_revolutions"] == 24.0
    assert drive["stage2_screw_revolutions"] == 24.0
    assert drive["stage1_and_stage2_motor_envelopes_per_arm"] == 2
    assert drive["equivalent_motor_envelopes_for_8_arms"] == 16
    assert drive["required_flexible_service_loop_translation_mm"] == 96.0


def test_external_sidecar_envelope_is_reported_as_a_packaging_penalty():
    geom = build_report()["geometry_mm"]
    assert geom["external_sidecar_total_width_mm"] == 90.0
    assert geom["base_root_beam_width_mm"] == 54.0
    assert geom["additional_width_vs_root_beam_mm"] == 36.0
    assert geom["external_package_height_mm"] == 28.0
    assert geom["screw_shaft_diameter_mm"] == 8.0


def test_independent_reopen_validation_passes_key_poses_and_topology():
    data = validation_report()
    assert data["status"] == "REOPENED_DUAL_ACTUATOR_SIDECAR_GEOMETRY_AND_KEY_POSE_SCREEN_PASSED_STUDY_ONLY"
    assert data["all_checks_passed"] is True
    assert all(data["checks"].values())
    assert data["inventory"]["required_objects"] == 17
    assert data["inventory"]["mesh_objects"] == 18
    for stats in data["inventory"]["mesh_quality"].values():
        assert stats["closed_manifold"] is True
        assert stats["single_component"] is True
        assert stats["positive_volume"] is True
    assert len(data["key_pose_checks"]) == 5
    assert len(data["nut_screw_alignment_checks"]) == 10
    assert len(data["actuator_parenting_checks"]) == 14


def test_stage_travel_retains_root_and_interstage_overlap():
    data = validation_report()
    for row in data["key_pose_checks"]:
        assert row["passed"] is True
        assert row["root_stage1_overlap_mm"] >= 49.95
        assert row["stage1_stage2_overlap_mm"] >= 68.95
    full = next(row for row in data["key_pose_checks"] if row["frame"] == 121)
    assert abs(full["stage2_relative_to_stage1_mm"] + 192.0) < 0.05
    assert abs(full["root_stage1_overlap_mm"] - 50.0) < 0.05
    assert abs(full["stage1_stage2_overlap_mm"] - 69.0) < 0.05


def test_mockup_does_not_authorize_vehicle_integration_or_manufacture():
    build = build_report()
    validation = validation_report()
    assert all(value is False for value in build["authorizations"].values())
    assert all(value is False for value in validation["authorizations"].values())
    limitations = " ".join(validation["limitations"]).lower()
    assert "complete vehicle" in limitations
    assert "no flexible service loop" in limitations
    assert "no screw force" in limitations
