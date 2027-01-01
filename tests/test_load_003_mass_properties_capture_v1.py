import importlib.util
import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "simulation/experiments/mechanical-design/validate_load_003_mass_properties_capture_v1.py"
)
SPEC = importlib.util.spec_from_file_location("load003", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
TEMPLATE_PATH = ROOT / "cad/reports/robot/load_003_mass_properties_capture_template_v1.json"


def review(state="pending"):
    data = {"state": state}
    if state in ("accepted", "rejected"):
        data.update({
            "reviewer_name": "Qualified reviewer",
            "reviewer_qualification": "Mechanical engineering qualification",
            "organization": "Review organization",
            "review_date": "2027-01-01",
            "review_record_ref": "reviews/load-003-record.pdf",
        })
    if state == "accepted":
        data["checklist"] = {
            field: True for field in MODULE.REVIEW_CHECKLIST_FIELDS
        }
    return data


def entity_record(entity_type, record_id, method):
    source = {
        "method_type": method,
        "method_description": "Controlled source method description.",
        "source_report_ref": f"reports/{record_id}.pdf",
        "supporting_evidence_refs": [f"evidence/{record_id}.pdf"],
        "uncertainty_method_ref": f"uncertainty/{record_id}.pdf",
        "build_match_rationale": "Exact entity and configuration match documented.",
    }
    if method == "oem_build_specific_mass_properties":
        source.update({
            "issuer": "Vehicle manufacturer",
            "source_document_date": "2026-12-01",
        })
    elif method == "qualified_measurement_report":
        source.update({
            "method_procedure_ref": f"procedures/{record_id}.pdf",
            "instrumentation_and_calibration_refs": [f"calibration/{record_id}.pdf"],
        })
    elif method == "qualified_calculation_report":
        source.update({
            "model_revision_ref": f"models/{record_id}-revision.json",
            "input_evidence_refs": [f"inputs/{record_id}.json"],
        })

    if entity_type == "vehicle":
        entity_build_id = "VEHICLE-BUILD-001"
        configuration_revision = "VEH-REV-A"
    elif entity_type == "robot_system":
        entity_build_id = "ROBOT-ASSEMBLY-001"
        configuration_revision = "ROBOT-REV-A"
    else:
        entity_build_id = f"BUILD-{record_id}"
        configuration_revision = "REV-A"

    return {
        "record_id": record_id,
        "entity_type": entity_type,
        "entity_build_or_assembly_id": entity_build_id,
        "configuration_revision": configuration_revision,
        "load_state_ref": f"load-states/{record_id}.json",
        "configuration_evidence_ref": f"configurations/{record_id}.pdf",
        "reference_frame": {
            "frame_id": f"{record_id}_base_link",
            "origin_definition_ref": f"frames/{record_id}-origin.pdf",
            "axis_convention_ref": (
                "docs/project/specifications/units-frames-and-naming-conventions-v1.md"
            ),
            "datum_registration_evidence_ref": f"frames/{record_id}-registration.pdf",
        },
        "mass_properties": {
            "mass_kg": 1200.0,
            "expanded_mass_uncertainty_kg": 1.5,
            "mass_uncertainty_basis_ref": f"uncertainty/{record_id}-mass.pdf",
        },
        "center_of_gravity": {
            "frame_id": f"{record_id}_base_link",
            "x_m": 0.1,
            "y_m": -0.02,
            "z_m": 0.65,
            "expanded_uncertainty_x_m": 0.002,
            "expanded_uncertainty_y_m": 0.002,
            "expanded_uncertainty_z_m": 0.01,
            "uncertainty_basis_ref": f"uncertainty/{record_id}-cg.pdf",
            "source_evidence_refs": [f"cg/{record_id}.pdf"],
        },
        "source": source,
        "mass_distribution": {
            "status": "complete",
            "method_type": "qualified_distribution_report",
            "inventory_scope_ref": f"inventory/{record_id}-scope.pdf",
            "completeness_evidence_ref": f"inventory/{record_id}-completeness.pdf",
            "unresolved_items_disposition": (
                "All exclusions and unresolved mass items listed and dispositioned."
            ),
            "distribution_report_ref": f"distribution/{record_id}.pdf",
            "components": [],
        },
        "review": review(),
    }


def complete_record():
    return {
        "schema_id": MODULE.SCHEMA_ID,
        "schema_version": 1,
        "record_status": "CAPTURED",
        "authority": "MASS_PROPERTIES_EVIDENCE_CAPTURE_ONLY_NOT_DESIGN_AUTHORITY",
        "required_entity_types": ["vehicle", "robot_system"],
        "study_context": {
            "scope_definition_ref": "scope/load-003-scope.pdf",
            "vehicle_build_id": "VEHICLE-BUILD-001",
            "vehicle_configuration_revision": "VEH-REV-A",
            "robot_assembly_id": "ROBOT-ASSEMBLY-001",
            "robot_assembly_revision": "ROBOT-REV-A",
            "mission_or_load_state_scope_ref": "states/load-state-register.json",
            "coordinate_convention_ref": (
                "docs/project/specifications/units-frames-and-naming-conventions-v1.md"
            ),
        },
        "records": [
            entity_record("vehicle", "VEHICLE-001", "oem_build_specific_mass_properties"),
            entity_record("robot_system", "ROBOT-001", "qualified_calculation_report"),
        ],
    }


def test_empty_template_remains_unestablished_and_unapproved():
    data = json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))
    result = MODULE.validate(data)
    assert result["status"] == "TEMPLATE_EMPTY"
    assert result["issues"] == []
    assert not result["load_003_evidence_accepted"]
    assert not result["load_004_load_cases_approved"]
    assert not result["design_authorized"]


def test_complete_records_pending_review_do_not_accept_load_003():
    result = MODULE.validate(complete_record())
    assert result["status"] == "COMPLETE_PENDING_INDEPENDENT_REVIEW"
    assert result["captured_record_count"] == 2
    assert result["accepted_record_count"] == 0
    assert not result["load_003_evidence_accepted"]


def test_all_required_entities_reviewed_does_not_authorize_design():
    data = complete_record()
    for record in data["records"]:
        record["review"] = review("accepted")
    result = MODULE.validate(data)
    assert result["status"] == "MASS_PROPERTIES_REVIEWED_NOT_DESIGN_APPROVED"
    assert result["load_003_evidence_accepted"]
    assert result["load_001_mass_evidence_accepted"] is False
    assert result["load_002_corner_reactions_accepted"] is False
    assert result["load_004_load_cases_approved"] is False
    assert result["component_sizing_authorized"] is False
    assert result["wheel_sizing_authorized"] is False
    assert result["structural_fea_authorized"] is False
    assert result["fabrication_authorized"] is False
    assert result["physical_operation_authorized"] is False
    assert result["design_authorized"] is False


def test_missing_robot_system_record_blocks_completion():
    data = complete_record()
    data["records"] = data["records"][:1]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any(
        "required entity type robot_system is missing" in issue
        for issue in result["issues"]
    )


def test_reference_frame_mismatch_blocks_record():
    data = complete_record()
    data["records"][0]["center_of_gravity"]["frame_id"] = "another_frame"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("center_of_gravity.frame_id" in issue for issue in result["issues"])


def test_coordinate_uncertainty_must_be_present_and_nonnegative():
    data = complete_record()
    data["records"][0]["center_of_gravity"]["expanded_uncertainty_z_m"] = -0.01
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("expanded_uncertainty_z_m" in issue for issue in result["issues"])


def test_unknown_cg_uncertainty_is_not_accepted_as_zero_or_blank():
    data = complete_record()
    data["records"][0]["center_of_gravity"]["expanded_uncertainty_x_m"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("expanded_uncertainty_x_m" in issue for issue in result["issues"])


def test_measurement_method_requires_procedure_and_calibration_evidence():
    data = complete_record()
    source = data["records"][1]["source"]
    source["method_type"] = "qualified_measurement_report"
    source["method_procedure_ref"] = None
    source["instrumentation_and_calibration_refs"] = []
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("method_procedure_ref" in issue for issue in result["issues"])
    assert any("instrumentation_and_calibration_refs" in issue for issue in result["issues"])


def test_calculation_method_requires_revision_and_input_evidence():
    data = complete_record()
    source = data["records"][1]["source"]
    source["model_revision_ref"] = None
    source["input_evidence_refs"] = []
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("model_revision_ref" in issue for issue in result["issues"])
    assert any("input_evidence_refs" in issue for issue in result["issues"])


def test_oem_build_specific_report_requires_valid_document_date():
    data = complete_record()
    data["records"][0]["source"]["source_document_date"] = "01/01/2027"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("source_document_date" in issue for issue in result["issues"])


def test_component_mass_ledger_requires_common_frame_and_complete_component_fields():
    data = complete_record()
    distribution = data["records"][0]["mass_distribution"]
    distribution.update({
        "method_type": "component_mass_ledger",
        "distribution_report_ref": None,
        "components": [{
            "component_id": "BODY-001",
            "description": "Mass ledger component",
            "mass_kg": 500.0,
            "expanded_mass_uncertainty_kg": 0.5,
            "cg_x_m": 0.1,
            "cg_y_m": 0.0,
            "cg_z_m": 0.4,
            "expanded_cg_uncertainty_x_m": 0.001,
            "expanded_cg_uncertainty_y_m": 0.001,
            "expanded_cg_uncertainty_z_m": 0.002,
            "reference_frame_id": "VEHICLE-001_base_link",
            "source_evidence_ref": "components/body.pdf",
            "uncertainty_basis_ref": "uncertainty/body.pdf",
        }],
    })
    result = MODULE.validate(data)
    assert result["status"] == "COMPLETE_PENDING_INDEPENDENT_REVIEW"

    distribution["components"][0]["reference_frame_id"] = "wrong_frame"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("reference_frame_id" in issue for issue in result["issues"])


def test_component_mass_ledger_rejects_duplicate_component_ids():
    data = complete_record()
    distribution = data["records"][0]["mass_distribution"]
    distribution["method_type"] = "component_mass_ledger"
    distribution["distribution_report_ref"] = None
    item = {
        "component_id": "DUPLICATE",
        "description": "Ledger item",
        "mass_kg": 10.0,
        "expanded_mass_uncertainty_kg": 0.1,
        "cg_x_m": 0.0,
        "cg_y_m": 0.0,
        "cg_z_m": 0.0,
        "expanded_cg_uncertainty_x_m": 0.001,
        "expanded_cg_uncertainty_y_m": 0.001,
        "expanded_cg_uncertainty_z_m": 0.001,
        "reference_frame_id": "VEHICLE-001_base_link",
        "source_evidence_ref": "components/item.pdf",
        "uncertainty_basis_ref": "uncertainty/item.pdf",
    }
    distribution["components"] = [deepcopy(item), deepcopy(item)]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("duplicate ID" in issue for issue in result["issues"])


def test_qualified_distribution_report_reference_is_required():
    data = complete_record()
    data["records"][0]["mass_distribution"]["distribution_report_ref"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("distribution_report_ref" in issue for issue in result["issues"])


def test_distribution_completeness_evidence_is_mandatory():
    data = complete_record()
    data["records"][1]["mass_distribution"]["completeness_evidence_ref"] = None
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("completeness_evidence_ref" in issue for issue in result["issues"])


def test_review_acceptance_requires_identity_qualification_and_iso_date():
    data = complete_record()
    data["records"][0]["review"] = review("accepted")
    data["records"][0]["review"]["review_date"] = "01/01/2027"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("review_date" in issue for issue in result["issues"])


def test_duplicate_record_ids_are_rejected():
    data = complete_record()
    data["records"][1]["record_id"] = data["records"][0]["record_id"]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("duplicate ID" in issue for issue in result["issues"])


def test_invalid_required_entity_type_input_does_not_raise():
    data = complete_record()
    data["required_entity_types"] = [{"unexpected": "mapping"}]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("required_entity_types" in issue for issue in result["issues"])


def test_non_finite_and_boolean_mass_or_cg_values_are_rejected():
    data = complete_record()
    data["records"][0]["mass_properties"]["mass_kg"] = True
    data["records"][1]["center_of_gravity"]["z_m"] = float("nan")
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("mass_kg" in issue for issue in result["issues"])
    assert any("center_of_gravity.z_m" in issue for issue in result["issues"])


def test_rejected_review_cannot_complete_record():
    data = complete_record()
    data["records"][0]["review"] = review("rejected")
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert not result["load_003_evidence_accepted"]


def test_mixed_accepted_and_pending_reviews_remain_complete_pending_review():
    data = complete_record()
    data["records"][0]["review"] = review("accepted")
    result = MODULE.validate(data)
    assert result["status"] == "COMPLETE_PENDING_INDEPENDENT_REVIEW"
    assert result["accepted_record_count"] == 1
    assert not result["load_003_evidence_accepted"]


def test_duplicate_required_entity_types_are_rejected():
    data = complete_record()
    data["required_entity_types"] = ["vehicle", "vehicle", "robot_system"]
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("required_entity_types" in issue for issue in result["issues"])


def test_vehicle_record_must_match_study_build_and_revision():
    data = complete_record()
    data["records"][0]["entity_build_or_assembly_id"] = "OTHER-VEHICLE"
    data["records"][0]["configuration_revision"] = "OTHER-REV"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("does not match study vehicle build" in issue for issue in result["issues"])
    assert any("does not match study vehicle revision" in issue for issue in result["issues"])


def test_robot_record_must_match_study_assembly_and_revision():
    data = complete_record()
    data["records"][1]["entity_build_or_assembly_id"] = "OTHER-ROBOT"
    data["records"][1]["configuration_revision"] = "OTHER-REV"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("does not match study robot assembly" in issue for issue in result["issues"])
    assert any("does not match study robot revision" in issue for issue in result["issues"])


def test_acceptance_requires_all_independent_review_checklist_items():
    data = complete_record()
    data["records"][0]["review"] = review("accepted")
    data["records"][0]["review"]["checklist"][
        "mass_distribution_completeness_verified"
    ] = False
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any(
        "mass_distribution_completeness_verified" in issue
        for issue in result["issues"]
    )


def test_acceptance_without_review_checklist_is_rejected():
    data = complete_record()
    data["records"][0]["review"] = review("accepted")
    data["records"][0]["review"].pop("checklist")
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("review.checklist: object required" in issue for issue in result["issues"])
