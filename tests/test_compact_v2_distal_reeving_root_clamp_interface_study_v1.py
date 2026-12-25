import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend"
PARENT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1_validation.json"
RENDER = ROOT / "assets/renders/compact_v2_distal_reeving_root_clamp_interface_study_v1/root_clamp_lateral_bridge_closeup.png"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_root_clamp_variant_is_saved_and_parent_scene_is_unchanged():
    build = read(BUILD)
    validation = read(VALIDATION)
    assert SCENE.is_file() and PARENT_SCENE.is_file()
    assert digest(SCENE) == build["output_scene_sha256"] == validation["scene_sha256"]
    assert digest(PARENT_SCENE) == build["input_scene_sha256"] == validation["source_scene_sha256"]
    assert validation["checks"]["source_scene_unchanged"] is True
    assert RENDER.is_file() and RENDER.stat().st_size > 10000


def test_independent_reopened_scene_validation_passes():
    validation = read(VALIDATION)
    assert validation["status"] == "ROOT_CLAMP_SCENE_REOPENED_GEOMETRY_AND_INTERFACE_SCREEN_PASSED_STUDY_ONLY"
    assert validation["all_checks_passed"] is True
    assert all(validation["checks"].values())
    assert validation["inventory"] == {"generated_meshes": 20, "bolt_shafts": 4, "bolt_heads": 4, "nuts": 4}
    assert len(validation["mesh_quality"]) == 20
    for quality in validation["mesh_quality"].values():
        assert quality["closed_manifold"] is True
        assert quality["single_component"] is True
        assert quality["positive_volume"] is True


def test_root_clamp_packaging_clearances_are_reproduced_on_reopen():
    data = read(VALIDATION)["root_interface_clearances_mm"]
    assert 4.0 - 0.02 <= data["clamp_to_extension_return_housing_x_mm"] <= 4.0 + 0.02
    assert 4.0 - 0.02 <= data["clamp_to_retraction_return_housing_x_mm"] <= 4.0 + 0.02
    assert 6.0 - 0.02 <= data["positive_bridge_to_extension_return_housing_y_mm"] <= 6.0 + 0.02
    assert 6.0 - 0.02 <= data["negative_bridge_to_retraction_return_housing_y_mm"] <= 6.0 + 0.02
    assert abs(data["clamp_negative_cheek_to_beam_y_mm"] - 1.0) < 0.02
    assert abs(data["clamp_positive_cheek_to_beam_y_mm"] - 1.0) < 0.02
    assert abs(data["top_cap_to_beam_z_mm"]) < 0.02
    assert abs(data["bottom_cap_to_beam_z_mm"]) < 0.02


def test_candidate_hardware_inventory_and_no_release_flags():
    build = read(BUILD)
    validation = read(VALIDATION)
    assert build["inventory"]["generated_meshes"] == 20
    assert build["inventory"]["clamp_caps"] == 2
    assert build["inventory"]["side_cheeks"] == 2
    assert build["inventory"]["lateral_bridge_rails"] == 2
    assert build["inventory"]["bridge_links"] == 2
    assert build["inventory"]["m6_bolt_shafts"] == 4
    assert build["inventory"]["m6_heads"] == 4
    assert build["inventory"]["m6_nuts"] == 4
    assert build["clamp_geometry_mm"]["minimum_clearance_hole_edge_margin_mm"] >= 4.5
    assert validation["checks"]["clearance_hole_edge_margin_at_least_4p5mm"] is True
    assert all(value is False for value in build["authorizations"].values())
    assert all(value is False for value in validation["authorizations"].values())
    limitations = " ".join(build["limitations"]).lower()
    assert "packaging/interface candidate" in limitations
    assert "no clamp preload" in limitations
    assert "no dynamic yaw sweep" in limitations
