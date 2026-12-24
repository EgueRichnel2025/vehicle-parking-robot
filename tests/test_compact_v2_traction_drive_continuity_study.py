import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_drive_continuity_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_traction_drive_continuity_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_traction_drive_continuity_study_v1_validation.json"
RENDER = ROOT / "assets/renders/compact_v2_traction_drive_continuity_study_v1/drive_corner_front_positive_y.png"


def build_report():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_study_is_a_separate_variant_and_does_not_modify_the_source_scene():
    data = build_report()
    assert data["status"] == "GEOMETRY_VARIANT_BUILT_PENDING_INDEPENDENT_VALIDATION"
    assert SCENE.is_file()
    assert SOURCE_SCENE.is_file()
    assert hashlib.sha256(SOURCE_SCENE.read_bytes()).hexdigest() == data["source_scene_sha256"]
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == data["output_scene_sha256"]
    assert data["preservation"]["source_scene_modified"] is False


def test_eight_corner_variant_replaces_the_31mm_gap_with_a_continuous_98mm_shaft_scenario():
    data = build_report()
    assert data["corner_count"] == 8
    for corner in data["corners"]:
        scenario = corner["scenario"]
        assert abs(scenario["shaft_length_mm"] - 98.0) < 0.02
        assert abs(scenario["gearbox_insertion_mm"] - 13.0) < 1e-6
        assert abs(scenario["hub_engagement_mm"] - 8.0) < 0.02


def test_wheel_hub_and_shaft_use_unselected_0p2mm_diametral_clearance_scenarios():
    data = build_report()
    params = data["scenario_parameters"]
    assert abs(params["nominal_wheel_to_hub_diametral_clearance_mm"] - 0.2) < 1e-9
    assert abs(params["nominal_hub_to_shaft_diametral_clearance_mm"] - 0.2) < 1e-9
    assert params["all_clearances_are_unselected_scenario_values"] is True


def test_independent_reopen_validator_passes_all_eight_corner_geometry_checks():
    data = validation_report()
    assert data["status"] == "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY"
    assert data["all_checks_passed"] is True
    assert len(data["corners"]) == 8
    assert all(item["all_checks_passed"] for item in data["corners"])


def test_all_exact_wheel_hub_shaft_intersections_are_zero_and_meshes_are_manifold():
    data = validation_report()
    assert data["system_summary"]["maximum_pair_intersection_mm3"] == 0.0
    for corner in data["corners"]:
        for pair in corner["exact_pair_intersections_mm3"].values():
            assert pair == 0.0
        for key in ("wheel", "hub", "shaft"):
            mesh = corner["mesh_statistics"][key]
            assert mesh["closed_manifold"] is True
            assert mesh["one_connected_component"] is True
            assert mesh["positive_volume"] is True


def test_controller_clearance_and_legacy_proxy_preservation_pass():
    data = validation_report()
    assert data["source_original_drive_proxy_objects_preserved_hidden"] == 40
    assert data["system_summary"]["minimum_controller_to_shaft_aabb_gap_mm"] >= 14.9
    for corner in data["corners"]:
        assert corner["controller_to_shaft_aabb_gap_mm"] >= 14.9
        assert corner["checks"]["controller_shift_toward_tunnel"] is True


def test_variant_keeps_all_mechanical_and_manufacturing_authorizations_false():
    build = build_report()
    validation = validation_report()
    assert all(value is False for value in build["authorizations"].values())
    assert all(value is False for value in validation["authorizations"].values())
    limitations = " ".join(build["limitations"] + validation["limitations"]).lower()
    for phrase in ("bearing", "axial retention", "torque transfer", "manufacturing"):
        assert phrase in limitations


def test_corner_render_exists():
    assert RENDER.is_file()
    assert RENDER.stat().st_size > 10000
