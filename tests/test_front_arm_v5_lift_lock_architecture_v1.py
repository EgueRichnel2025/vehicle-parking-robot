import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_front_arm_v5_lift_lock_architecture_v1.py"
CARRIAGE = ROOT / "cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1.json"
LOAD = ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json"
spec = importlib.util.spec_from_file_location("v5_lift_lock_screen", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def current_report():
    carriage = json.loads(CARRIAGE.read_text(encoding="utf-8"))
    load = json.loads(LOAD.read_text(encoding="utf-8"))
    return module.evaluate(carriage, load)


def test_existing_v5_reference_is_read_without_promoting_hypothetical_loads():
    report = current_report()
    ref = report["existing_v5_reference"]
    assert ref["vertical_stroke_mm"] == 36.0
    assert ref["guide_rod_diameter_mm"] == 8.0
    assert ref["guide_rod_pitch_mm"] == 30.0
    assert ref["current_guide_pair_rejected_for_service_moment"] is True
    assert ref["historical_load_basis_verified"] is False


def test_static_service_lock_and_full_stroke_fall_protection_are_distinct():
    report = current_report()
    layers = {item["id"]: item for item in report["required_safety_layers"]}
    assert layers["service_positive_lock"]["required"] is True
    assert layers["independent_travel_fall_protection"]["required"] is True
    assert layers["normally_applied_drive_brake"]["purpose"].startswith("secondary restraint")
    assert layers["service_positive_lock"]["hardware_selected"] is False


def test_architecture_screen_does_not_promote_friction_or_drive_train_as_positive_lock():
    candidates = {x["id"]: x for x in current_report()["candidate_architectures"]}
    assert candidates["paired_transverse_lock_pins"]["positive_geometric_engagement"] is True
    assert candidates["paired_drop_in_support_dogs"]["full_stroke_fall_protection"] is False
    assert candidates["paired_rack_and_pawl_catch"]["full_stroke_fall_protection"] == "potentially_yes_but_unverified"
    assert candidates["spring_applied_friction_rail_clamp"]["positive_geometric_engagement"] is False
    assert candidates["self_locking_screw_or_motor_brake_only"]["status"] == "rejected_as_the_only_service_load_lock"


def test_service_release_sequence_requires_drive_support_before_unlocking():
    seq = current_report()["state_sequence_requirements"]
    states = [item["state"] for item in seq]
    assert states.index("TRANSFER_LOAD_TO_DRIVE") < states.index("RELEASE_SERVICE_LOCKS")
    transfer = seq[states.index("TRANSFER_LOAD_TO_DRIVE")]
    assert "drive support proven" in transfer["required_conditions"]
    assert "unlocking under unknown or residual load" in transfer["prohibited"]
    assert "both locks confirmed retracted" in seq[states.index("RELEASE_SERVICE_LOCKS")]["required_conditions"]


def test_lock_command_is_not_accepted_as_proof_and_no_release_is_authorized():
    report = current_report()
    assert report["design_decisions"]["lock_command_alone_proves_engagement"] is False
    assert report["candidate_for_next_concept_iteration"] is None
    assert all(value is False for value in report["authorization"].values())
    assert report["readiness_gates_open"] == 0


def test_missing_guidance_dimensions_reject_the_input_report():
    carriage = json.loads(CARRIAGE.read_text(encoding="utf-8"))
    load = json.loads(LOAD.read_text(encoding="utf-8"))
    del carriage["fixed_frame"]["guide_rod_spacing_mm"]
    try:
        module.evaluate(carriage, load)
    except ValueError as exc:
        assert "stroke / guide spacing / rod diameter" in str(exc)
    else:
        raise AssertionError("Missing geometric input should be rejected")
