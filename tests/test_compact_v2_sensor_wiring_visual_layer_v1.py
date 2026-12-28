import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_sensor_layout_v1.blend"
OVERVIEW = ROOT / "assets/renders/compact_v2_sensor_wiring_visual_layer_v1/compact_v2_sensor_wiring_visual_layer_v1.png"
DETAIL = ROOT / "assets/renders/compact_v2_sensor_wiring_visual_layer_v1/compact_v2_sensor_wiring_module_detail_v1.png"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1_validation.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1_validation.json"
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_sensor_visual_layer_report_and_scene_are_created_as_a_separate_copy():
    data = report()
    assert data["study"] == "compact_v2_sensor_wiring_visual_layer_v1"
    assert data["status"] == "VISUAL_SENSOR_AND_WIRING_LAYER_BUILT_PRESENTATION_ONLY"
    assert SOURCE.is_file() and SCENE.is_file()
    assert data["source_scene"] == str(SOURCE.relative_to(ROOT))
    assert data["output_scene"] == str(SCENE.relative_to(ROOT))
    assert data["source_scene_sha256"] == sha256(SOURCE)
    assert data["output_scene_sha256"] == sha256(SCENE)


def test_platform_base_and_arm_proxy_collections_are_preserved():
    item = report()["source_object_counts_preserved"]
    assert item["base_cad_objects_before"] == item["base_cad_objects_after"] == 56
    assert item["animated_arm_proxy_objects_before"] == item["animated_arm_proxy_objects_after"] == 32
    assert item["vehicle_body_object_present"] is True


def test_expected_visual_component_envelopes_are_present_for_both_platforms():
    layer = report()["visual_layer"]
    roles = layer["role_counts"]
    assert layer["collection"] == "Compact_v2_Visual_Sensor_and_Wiring_Proxies"
    assert layer["platforms"] == ["Front", "Rear"]
    assert roles["mission_controller_enclosure"] == 2
    assert roles["front_rear_range_sensor_envelope"] == 4
    assert roles["corner_proximity_sensor_envelope"] == 8
    assert roles["sensor_mount_and_guard"] == 26
    assert roles["cable_harness_route"] == 8
    assert roles["cable_clip"] == 16
    assert roles["status_indicator"] == 2
    assert layer["mesh_object_count"] == 72
    assert layer["cable_curve_count"] == 8
    assert layer["technical_camera_count"] == 2
    assert layer["new_object_count"] == 82


def test_both_technical_renders_are_saved_and_hash_tracked():
    data = report()
    for path, hash_key in ((OVERVIEW, "render_sha256"), (DETAIL, "detail_render_sha256")):
        assert path.is_file()
        assert path.stat().st_size > 10_000
        assert sha256(path) == data[hash_key]
    assert data["render"] == str(OVERVIEW.relative_to(ROOT))
    assert data["detail_render"] == str(DETAIL.relative_to(ROOT))


def test_solid_sensor_envelopes_have_no_sampled_aabb_overlap_with_arm_proxies():
    screen = report()["arm_proxy_screen"]
    assert screen["tested_frames"] == [1, 46, 91, 136, 181]
    assert screen["all_sampled_solid_visual_arm_aabb_checks_clear"] is True
    assert len(screen["results"]) == 5
    assert all(item["solid_visual_arm_aabb_overlap_count"] == 0 for item in screen["results"])
    assert screen["cable_curves_included"] is False


def test_generic_visual_layer_does_not_claim_hardware_electrical_or_mechanical_release():
    scope = report()["presentation_only_scope"]
    assert scope["generic_sensor_envelopes_only"] is True
    assert all(value is False for key, value in scope.items() if key != "generic_sensor_envelopes_only")
    assert any("No wheel encoder" in item for item in report()["limitations"])


def test_rob05_is_recorded_as_partial_and_references_its_evidence():
    path = ROOT / "docs/project/project-task-register-v1.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream))
    assert rows and all(len(row) == len(rows[0]) for row in rows)
    row = next(row for row in rows[1:] if row[0] == "ROB-05")
    assert row[3] == "PARTIAL"
    evidence = row[-1]
    assert "compact-v2-sensor-wiring-visual-layer-v1.md" in evidence
    assert "compact_v2_sensor_wiring_visual_layer_v1.json" in evidence
    assert "elantra_se_2025_robot_presentation_sensor_layout_v1.blend" in evidence


def test_saved_blend_scene_passes_independent_reopen_inventory():
    data = json.loads(VALIDATION.read_text(encoding="utf-8"))
    assert data["status"] == "INDEPENDENT_REOPEN_SCENE_INVENTORY_PASSED_PRESENTATION_ONLY"
    assert data["all_checks_passed"] is True
    assert data["counts"] == {
        "collection_objects": 82,
        "visual_proxy_objects": 80,
        "mesh_objects": 72,
        "cable_curve_objects": 8,
        "technical_cameras": 2,
        "base_cad_objects": 56,
        "animated_arm_proxy_objects": 32,
    }
    assert all(data["checks"].values())
    assert all(value is False for value in data["scope"].values() if isinstance(value, bool) and value is not True)


def test_saved_blend_passes_independent_reopen_inventory_validation():
    data = json.loads(VALIDATION.read_text(encoding="utf-8"))
    assert data["validation"] == "compact_v2_sensor_wiring_visual_layer_v1_independent_reopen"
    assert data["status"] == "INDEPENDENT_REOPEN_SCENE_INVENTORY_PASSED_PRESENTATION_ONLY"
    assert data["all_checks_passed"] is True
    assert all(data["checks"].values())
    assert data["counts"] == {
        "collection_objects": 82,
        "visual_proxy_objects": 80,
        "mesh_objects": 72,
        "cable_curve_objects": 8,
        "technical_cameras": 2,
        "base_cad_objects": 56,
        "animated_arm_proxy_objects": 32,
    }
    assert data["scope"]["independent_scene_reopen_and_inventory"] is True
    assert all(value is False for key, value in data["scope"].items() if key != "independent_scene_reopen_and_inventory")
