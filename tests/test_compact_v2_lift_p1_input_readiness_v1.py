"""Regression tests for compact V2 P1 physical-input readiness audit."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_lift_p1_input_readiness_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_p1_audit_is_bound_to_the_provisional_compact_v2_architecture_decision():
    data = report()
    selected = data["selected_working_architecture"]
    assert selected["architecture_id"] == "RAISED_PIVOT_TELESCOPIC_SIDEWALL_ARM"
    assert selected["decision_status"] == "PROVISIONAL_WORKING_BASELINE_FROZEN_GEOMETRY_ONLY"
    assert selected["decision_document"] == "docs/decisions/compact-v2-lifting-architecture-baseline-v1.md"


def test_p1_audit_detects_the_existing_empty_robot_host_metrology_record():
    data = report()
    metrology = data["robot_host_member_metrology"]
    assert metrology["status"] == "incomplete_physical_interface_inputs"
    assert metrology["measurement_definitions_expected"] == 17
    assert metrology["measurement_definitions_complete"] == 0
    assert metrology["measurement_definitions_incomplete"] == 17
    assert metrology["observation_count_in_input"] == 0
    assert metrology["physical_measurement_available"] is False
    assert metrology["sample_id"] is None
    assert metrology["structure_type"] == "unknown"
    assert metrology["source_builder_uses_nominal_solid_box"] is True
    assert metrology["measured_envelope_status"] == "BLOCKED_INCOMPLETE_PHYSICAL_METROLOGY"
    assert metrology["measured_envelope_generation_allowed"] is False
    assert metrology["measured_support_geometry_generation_allowed"] is False


def test_p1_audit_detects_missing_material_permissions_and_physical_photos():
    data = report()
    metrology = data["robot_host_member_metrology"]
    assert metrology["material_identification"]["status"] == "unverified"
    assert metrology["material_identification"]["grade"] is None
    assert metrology["attachment_permissions"] == {"drilling": "unknown", "welding": "unknown"}
    assert metrology["photo_reference_count"] == 0
    blocker = next(x for x in data["blockers"] if x["gate_id"] == "P1_ROBOT_HOST_MEMBER_METROLOGY")
    assert blocker["status"] == "BLOCKED"
    assert "at least two traceable photographs" in " ".join(blocker["required_evidence"])


def test_vehicle_identity_mass_and_underbody_authority_remain_provisional():
    vehicle = report()["vehicle_identity_and_mass"]
    assert vehicle["working_candidate"] == "Hyundai Elantra SE 2025, United States market (provisional in source registry)"
    assert vehicle["candidate_status_provisional"] is True
    assert vehicle["mass_range_kg_across_2025_Elantra_lineup"] == [1236.0, 1301.0]
    assert vehicle["exact_SE_curb_mass_verified"] is False
    assert vehicle["length_conflict_in_source_registry_mm"] == [4676, 4710]
    assert vehicle["GVWR_or_maximum_loaded_mass_recorded"] is False
    assert vehicle["measured_axle_or_corner_weights_recorded"] is False
    assert vehicle["vehicle_underbody_geometry_authoritative"] is False


def test_legacy_1600kg_wedge_load_case_is_not_relabelled_as_sidewall_arm_load_basis():
    data = report()
    basis = data["legacy_load_basis"]
    assert basis["status"] == "historical_hypothetical_sensitivity_case_not_verified_vehicle_data"
    assert basis["vehicle_mass_assumption_kg"] == 1600.0
    assert basis["vehicle_mass_verified"] is False
    assert basis["worst_arm_load_N"] == 4237.92
    assert basis["pivot_screening_moment_Nm"] == 3680.0
    assert basis["originating_architecture"] == "tread-supported roller cassette with wedge lift carriage"
    assert basis["shared_mass_assumption_matches_V5_gate"] is True
    assert basis["reconciled_to_current_sidewall_arm"] is False
    assert "not verified vehicle data" in basis["interpretation"]


def test_required_load_evidence_covers_asymmetry_transients_and_sidewall_contact():
    blocker = next(x for x in report()["blockers"] if x["gate_id"] == "P1_VERIFIED_VEHICLE_AND_DESIGN_LOAD_BASIS")
    required = blocker["required_evidence"]
    ids = {x["id"] for x in required}
    assert ids == {
        "vehicle_configuration_and_mass",
        "axle_and_wheel_reactions",
        "centre_of_gravity_and_geometry",
        "operational_and_transient_load_cases",
        "asymmetric_sharing_and_single_fault_cases",
        "selected_sidewall_pad_contact",
        "design_criteria_and_review",
    }
    contact = next(x for x in required if x["id"] == "selected_sidewall_pad_contact")
    assert "manufacturer" in contact["description"].lower()
    assert "normal_pressure_basis" in contact["required_records"]
    transients = next(x for x in required if x["id"] == "operational_and_transient_load_cases")
    assert "emergency-stop" in transients["description"]


def test_p1_remains_blocked_and_never_authorizes_structural_or_loaded_use():
    data = report()
    assert data["status"] == "P1_BLOCKED_PHYSICAL_CHASSIS_METROLOGY_AND_VERIFIED_LOAD_BASIS_MISSING"
    assert data["authorizations"]["P1_input_evidence_complete"] is False
    for key in (
        "vehicle_design_loads_approved",
        "host_fit_accepted",
        "structural_sizing_authorized",
        "fea_authorized",
        "manufacturing_release_authorized",
        "loaded_motion_authorized",
        "vehicle_lifting_authorized",
    ):
        assert data["authorizations"][key] is False
    assert data["readiness_checks"]["P1_chassis_and_load_inputs_complete"] is False
    assert {x["gate_id"] for x in data["blockers"]} == {
        "P1_ROBOT_HOST_MEMBER_METROLOGY",
        "P1_VERIFIED_VEHICLE_AND_DESIGN_LOAD_BASIS",
    }
