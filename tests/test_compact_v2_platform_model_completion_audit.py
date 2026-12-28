import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_platform_model_completion_audit_v1/compact_v2_platform_model_completion_audit_v1.json"
CSV = ROOT / "simulation/results/compact_v2_platform_model_completion_audit_v1/compact_v2_platform_model_object_inventory_v1.csv"
EXPECTED_SCENES = {
    "retracted_master": (198, 176),
    "deployed_master": (208, 184),
    "platforms_only_presentation": (233, 187),
}


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_audit_distinguishes_scene_inventory_from_engineering_release():
    data = report()
    assert data["case"] == "compact_v2_platform_model_completion_audit_v1"
    assert data["status"] == "INVENTORY_PASS_ENGINEERING_INTEGRATION_BLOCKED"
    assert data["inventory_checks_passed"] is True
    assert data["authoritative_released_full_platform_assembly_present"] is False


def test_retracted_and_deployed_master_scenes_contain_both_robot_mesh_groups():
    data = report()
    by_key = {item["scene_key"]: item for item in data["compact_v2_master_scenes"]}
    for key in ("retracted_master", "deployed_master"):
        item = by_key[key]
        assert (item["object_count"], item["mesh_count"]) == EXPECTED_SCENES[key]
        assert item["inventory_checks_passed"] is True
        assert len(item["vehicle_tyre_mesh_names"]) == 4
        assert len(item["vehicle_lower_body_mesh_names"]) == 1
        assert all(value > 0 for value in item["robot_mesh_prefix_counts"].values())


def test_platforms_only_scene_does_not_misclassify_animated_arm_proxies_as_actual_cad():
    data = report()
    item = next(x for x in data["compact_v2_master_scenes"] if x["scene_key"] == "platforms_only_presentation")
    collections = item["focused_collection_counts"]
    assert (item["object_count"], item["mesh_count"]) == EXPECTED_SCENES["platforms_only_presentation"]
    assert collections["Compact_v2_Actual_Base_CAD"]["objects"] == 56
    assert collections["Compact_v2_Animated_Arm_Proxies"]["objects"] == 32
    assert item["selected_scene_properties"]["scene_purpose"].lower().startswith("presentation-only")
    assert item["checks"]["animated_arm_collection_explicitly_proxy"] is True


def test_detailed_v5_scene_is_only_one_front_left_arm_and_not_four_validated_arms():
    item = report()["latest_detailed_front_left_arm_scene"]
    assert item["object_count"] == 385
    assert item["mesh_count"] == 345
    assert item["front_left_arm_controls_present"] is True
    assert item["vehicle_tyre_count"] == 4
    assert "not four completed arms" in item["scope"].lower()
    gate = report()["engineering_gates"]["v5_mechanical_readiness"]
    assert gate["gate_count"] == 6
    assert gate["gates_blocked"] == 6
    assert gate["vehicle_lifting_authorized"] is False


def test_v8_joint_isolated_and_not_directly_compatible_with_v5():
    data = report()
    scene = data["isolated_v8_joint_scene"]
    assert scene["object_count"] == 8
    assert scene["mesh_count"] == 4
    gates = data["engineering_gates"]
    assert gates["v5_v8_interface_registration"]["direct_v8_to_v5_compatibility"] is False
    assert gates["v8_joint_assembly"]["status"] == "assembled_but_saddle_weld_interference_detected_redesign_required"
    assert "overlap" in gates["v8_joint_assembly"]["weld_to_saddle_interference_finding"].lower()
    assert gates["v8_joint_assembly"]["authorization"]["manufacturing_release_authorized"] is False
    disposition = gates["v5_v8_interface_disposition"]
    assert disposition["status"] == "P2_GEOMETRIC_RELIEF_VERIFIED_IN_ISOLATED_V8_SCENARIO_HOST_MISMATCH_AND_ACCESS_UNRESOLVED"
    assert disposition["all_checks_passed"] is True
    assert disposition["static_saddle_weld_relief"]["static_intersection_screen_passed_for_isolated_variant"] is True
    assert disposition["host_section_comparison"]["direct_section_substitution_possible"] is False
    assert disposition["disposition"]["v8_to_v5_adapter"] == "NOT_STARTED_NOT_AUTHORIZED"
    assert data["next_work"][1]["priority"] == "P2"
    assert "Do not integrate an adapter" in data["next_work"][1]["task"]


def test_four_wheel_tr24x5_simulation_is_reported_as_a_separate_model():
    item = report()["engineering_gates"]["separate_four_wheel_tr24x5_simulation"]
    assert item["model"] == "four_wheel_vehicle_lift_v1"
    assert item["all_checks_passed"] is True
    assert item["classification"].startswith("SEPARATE_TR24X5")
    assert len(item["limitations"]) >= 5


def test_blend_hashes_and_object_level_inventory_csv_are_consistent():
    data = report()
    scenes = data["compact_v2_master_scenes"]
    scenes.extend([
        {"source_path": data["latest_detailed_front_left_arm_scene"]["source_path"], "sha256": data["latest_detailed_front_left_arm_scene"]["sha256"]},
        {"source_path": data["isolated_v8_joint_scene"]["source_path"], "sha256": data["isolated_v8_joint_scene"]["sha256"]},
    ])
    for item in scenes:
        path = ROOT / item["source_path"]
        assert path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
    assert CSV.is_file()
    rows = CSV.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 640
    assert rows[0].startswith("scene_key,object_name,object_type")


DECISION_REPORT = ROOT / "cad/reports/robot/compact_v2_lifting_architecture_baseline_v1.json"
DECISION_DOC = ROOT / "docs/decisions/compact-v2-lifting-architecture-baseline-v1.md"


def test_compact_v2_lifting_architecture_p0_is_closed_without_claiming_mechanical_release():
    data = report()
    decision = json.loads(DECISION_REPORT.read_text(encoding="utf-8"))
    assert decision["status"] == "PROVISIONAL_WORKING_BASELINE_FROZEN_GEOMETRY_ONLY"
    assert decision["selected_working_baseline"]["architecture_id"] == "RAISED_PIVOT_TELESCOPIC_SIDEWALL_ARM"
    assert decision["separate_alternative"]["architecture_id"] == "TR24X5_WEDGE_TREAD_ROLLER_LIFT"
    assert decision["separate_alternative"]["status"] == "SEPARATE_TEST_BENCH_AND_ALTERNATIVE_NOT_TRANSFERRED_TO_COMPACT_V2"
    assert decision["supersession_scope"]["historical_reference_deleted_or_invalidated"] is False
    assert decision["supersession_scope"]["sidewall_contact_pressure_or_tire_damage_risk_resolved"] is False
    assert DECISION_DOC.is_file()
    assert data["lifting_architecture_decision"]["status"] == decision["status"]
    assert all(item["priority"] != "P0" for item in data["next_work"])
    assert data["next_work"][0]["priority"] == "P1"
    assert decision["decision_gates"]["compact_v2_geometry_family_selected"] is True
    for gate in (
        "tire_sidewall_contact_pressure_validated",
        "vehicle_design_loads_verified",
        "physical_chassis_interface_measured",
        "pivot_load_path_accepted",
        "telescopic_support_and_drive_selected",
        "independent_positive_load_locks_designed",
        "four_arm_mechanical_integration_validated",
        "manufacturing_release_authorized",
        "loaded_motion_authorized",
        "vehicle_lifting_authorized",
    ):
        assert decision["decision_gates"][gate] is False
