import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_assembly_v1.blend"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_assembly_fusion_relief_v1.blend"
BUILD_REPORT = ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1.json"
VALIDATION_REPORT = ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1_validation.json"
RENDER = ROOT / "assets/renders/front_arm_v8_joint_assembly_fusion_relief_v1/joint_assembly_fusion_relief.png"


def build_report():
    return json.loads(BUILD_REPORT.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION_REPORT.read_text(encoding="utf-8"))


def test_fusion_relief_is_separate_from_and_preserves_the_baseline_scene():
    data = build_report()
    assert data["status"] == "GEOMETRIC_RELIEF_SCENARIO_CREATED_PENDING_INDEPENDENT_REOPEN_VALIDATION"
    assert data["baseline_scene"] == str(BASELINE.relative_to(ROOT))
    assert data["output_scene"] == str(SCENE.relative_to(ROOT))
    assert SCENE.is_file()
    assert hashlib.sha256(BASELINE.read_bytes()).hexdigest() == data["baseline_scene_sha256"]
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == data["output_scene_sha256"]


def test_relief_removes_only_the_reported_baseline_weld_to_saddle_intrusion_volume():
    relief = build_report()["relief_operation"]
    assert relief["method"].startswith("Two sequential Blender Exact Boolean DIFFERENCE")
    assert abs(relief["removed_saddle_volume_mm3"] - 9.4506588577) < 0.02
    assert abs(relief["removed_volume_per_side_mm3"] - 4.7253294289) < 0.02
    assert relief["relieved_saddle_volume_mm3"] < relief["baseline_saddle_volume_mm3"]


def test_reopened_meshes_are_closed_positive_and_single_component():
    data = validation_report()
    assert data["status"] == "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_ENGINEERING_RELEASE"
    assert data["all_checks_passed"] is True
    for item in data["mesh_statistics"].values():
        assert item["closed_manifold"] is True
        assert item["positive_volume"] is True
    saddle = data["mesh_statistics"]["SADDLE_U_R12_MATCHED_FUSION_RELIEF_SCENARIO"]
    assert saddle["connected_components"] == 1


def test_independent_exact_intersection_screen_removes_all_pair_volumetric_overlaps():
    data = validation_report()
    expected = {
        "rhs_to_saddle",
        "saddle_to_left_weld",
        "saddle_to_right_weld",
        "left_weld_to_right_weld",
    }
    assert set(data["pair_intersection_results"]) == expected
    for item in data["pair_intersection_results"].values():
        assert item["intersection_volume_mm3"] < 1e-6
    assert data["rhs_side_plane_checks"]["LEFT"]["all_bead_vertices_on_or_outside_rhs_outer_side_plane"] is True
    assert data["rhs_side_plane_checks"]["RIGHT"]["all_bead_vertices_on_or_outside_rhs_outer_side_plane"] is True


def test_builder_and_validator_keep_all_engineering_authorizations_false():
    data = build_report()
    assert all(value is False for value in data["scope"].values())
    validation = validation_report()
    assert all(value is False for value in validation["authorization"].values())
    assert "does not establish weld penetration" in " ".join(data["limitations"]).lower()
    assert "no physical dimensions" in " ".join(validation["limitations"]).lower()


def test_preview_render_is_present():
    assert RENDER.is_file()
    assert RENDER.stat().st_size > 10000
