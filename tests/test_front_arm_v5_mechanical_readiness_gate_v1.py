import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v5_mechanical_readiness_gate_v1.py"
METROLOGY = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_validation_v1.json"
LOAD_PATH = ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json"

spec = importlib.util.spec_from_file_location("v5_readiness", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def complete_metrology():
    return {
        "physical_interface_input_complete": True,
        "status": "measurements_complete_pending_engineering_review",
        "errors": [],
        "measurement_definitions_complete": 17,
        "measurement_definitions_expected": 17,
    }


def complete_load_path():
    return {
        "load_basis": {
            "vehicle_mass_verified": True,
            "design_load_cases_verified": True,
            "status": "verified_engineering_load_basis",
        },
        "mechanical_architecture_gates": {
            "linear_guidance": {
                "status": "APPROVED",
                "supplier_ratings_verified": True,
                "guide_spacing_verified": True,
            },
            "pivot_axial_retention": {
                "status": "APPROVED",
                "supplier_installation_reviewed": True,
            },
            "chassis_mount": {
                "status": "APPROVED",
                "joint_calculation_status": "APPROVED",
            },
            "anti_backdrive": {
                "status": "APPROVED",
                "hardware_defined": True,
                "lock_state_sensing_verified": True,
            },
        },
        "pivot_interface_candidate": {"selected_for_this_V5_assembly": True},
    }


def test_current_repository_evidence_blocks_each_required_gate():
    metrology = json.loads(METROLOGY.read_text(encoding="utf-8"))
    load_path = json.loads(LOAD_PATH.read_text(encoding="utf-8"))
    report = module.evaluate(metrology, load_path)
    assert report["status"] == "BLOCKED_PREREQUISITES_MISSING"
    assert report["gate_count"] == 6
    assert report["gates_with_inputs_present"] == 0
    assert set(report["blocked_gate_ids"]) == {
        "physical_chassis_interface",
        "verified_design_loads",
        "linear_guidance",
        "pivot_and_axial_retention",
        "chassis_attachment",
        "positive_load_locks",
    }


def test_complete_input_manifest_means_review_required_not_approved():
    report = module.evaluate(complete_metrology(), complete_load_path())
    assert report["status"] == "INPUTS_PRESENT_ENGINEERING_REVIEW_REQUIRED"
    assert report["preliminary_mechanical_design_inputs_complete"] is True
    assert report["gates_with_inputs_present"] == 6
    assert all(g["status"] == "INPUTS_PRESENT_REVIEW_REQUIRED" for g in report["gates"])
    assert report["manufacturing_release_authorized"] is False
    assert report["fea_authorized"] is False
    assert report["loaded_motion_authorized"] is False
    assert report["vehicle_lifting_authorized"] is False


def test_metrology_boolean_cannot_override_invalid_status_or_errors():
    metrology = complete_metrology()
    metrology["status"] = "invalid_measurement_record"
    metrology["errors"] = ["synthetic invalid record"]
    report = module.evaluate(metrology, complete_load_path())
    assert "physical_chassis_interface" in report["blocked_gate_ids"]
    assert "chassis_attachment" in report["blocked_gate_ids"]
    assert report["preliminary_mechanical_design_inputs_complete"] is False


def test_historical_load_basis_cannot_pass_with_verified_mass_flag_only():
    load_path = complete_load_path()
    load_path["load_basis"]["status"] = "historical_hypothetical_sensitivity_case_not_verified_vehicle_data"
    load_path["load_basis"]["design_load_cases_verified"] = False
    report = module.evaluate(complete_metrology(), load_path)
    assert "verified_design_loads" in report["blocked_gate_ids"]


def test_input_flags_never_grant_manufacturing_or_lifting_authority():
    load_path = complete_load_path()
    load_path["decision"] = {
        "fea_authorized": True,
        "manufacturing_release_authorized": True,
        "loaded_motion_authorized": True,
        "vehicle_lifting_authorized": True,
    }
    report = module.evaluate(complete_metrology(), load_path)
    assert report["preliminary_mechanical_design_inputs_complete"] is True
    assert report["manufacturing_release_authorized"] is False
    assert report["fea_authorized"] is False
    assert report["loaded_motion_authorized"] is False
    assert report["vehicle_lifting_authorized"] is False


def test_missing_architecture_evidence_remains_blocked():
    load_path = complete_load_path()
    del load_path["mechanical_architecture_gates"]["anti_backdrive"]["lock_state_sensing_verified"]
    report = module.evaluate(complete_metrology(), load_path)
    assert "positive_load_locks" in report["blocked_gate_ids"]
