import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_dual_platform_presentation_synchronization_audit_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_sensor_layout_v1.blend"


def audit():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_dual_platform_audit_is_tied_to_the_current_presentation_scene():
    data = audit()
    assert data["study"] == "compact_v2_dual_platform_presentation_synchronization_audit_v1"
    assert data["status"] == "DUAL_PLATFORM_VISUAL_PAIR_AND_ARM_PROXY_TIMELINE_MATCHED_NOT_MISSION_SYNCHRONIZED"
    assert SCENE.is_file()
    assert data["scene"] == str(SCENE.relative_to(ROOT))
    assert data["scene_sha256"] == sha256(SCENE)
    assert data["all_checks_passed"] is True
    assert all(data["checks"].values())


def test_two_static_platform_bases_are_at_the_front_and_rear_axle_stations():
    data = audit()
    assert data["cross_platform"]["platform_count"] == 2
    assert data["cross_platform"]["front_to_rear_station_spacing_mm"] == 2720.0
    for name, expected_x in (("Front", -1360.0), ("Rear", 1360.0)):
        base = data["platforms"][name]["base"]
        assert base["object_count"] == base["mesh_count"] == 28
        assert abs(base["center_mm"]["x"] - expected_x) <= 0.05
        assert all(abs(a - b) <= 0.05 for a, b in zip(base["envelope_mm"], [620.0, 384.0, 90.0]))
        assert base["animated_object_names"] == []


def test_each_platform_has_four_complete_arm_proxy_chains():
    for platform in ("Front", "Rear"):
        arms = audit()["platforms"][platform]["arm_proxies"]
        assert arms["object_count"] == 16
        assert arms["mesh_count"] == 12
        assert arms["empty_pivot_count"] == 4
        assert arms["four_corner_groups"] == 4
        assert arms["complete_corner_groups"] == 4
        assert arms["pivot_empty_animated_names"] == []


def test_both_platform_arm_meshes_share_the_same_seven_keyframe_schedule():
    data = audit()
    expected = [1.0, 31.0, 76.0, 91.0, 106.0, 151.0, 181.0]
    for platform in ("Front", "Rear"):
        arms = data["platforms"][platform]["arm_proxies"]
        assert arms["animated_mesh_count"] == 12
        assert arms["common_keyframes"] == expected
        assert arms["unique_keyframe_schedule_count"] == 1
        assert len(arms["animation_actions"]) == 12
    assert data["cross_platform"]["shared_scene_frame_drives_both_platform_arm_proxy_animations"] is True
    assert data["cross_platform"]["front_arm_keyframe_schedules"] == data["cross_platform"]["rear_arm_keyframe_schedules"]


def test_visual_sensor_layer_is_present_on_both_platforms():
    for platform in ("Front", "Rear"):
        sensors = audit()["platforms"][platform]["sensor_visual_layer"]
        assert sensors == {"object_count": 40, "mesh_count": 36, "curve_count": 4}
    assert audit()["cross_platform"]["sensor_layer_technical_camera_count"] == 2


def test_four_vehicle_tyres_are_part_of_the_presentation_copy():
    names = audit()["cross_platform"]["explicitly_named_vehicle_tyre_meshes"]
    assert len(names) == 4
    assert len(set(names)) == 4
    assert all("Tyre_195_65_R15" in name for name in names)


def test_audit_does_not_overstate_mission_sync_or_mechanical_release():
    missing = audit()["not_demonstrated"]
    assert all(value is True for value in missing.values())
    assert missing["mission_level_synchronization_or_controller_coordination"] is True
    assert missing["independent_robot_base_motion_or_insertion_trajectory"] is True
    assert missing["complete_detailed_four_arm_mechanisms"] is True
    assert missing["vehicle_lifting_or_manufacturing_release"] is True
