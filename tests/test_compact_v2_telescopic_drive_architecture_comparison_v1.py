import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/compare_compact_v2_telescopic_drive_architectures_v1.py"
REPORT = ROOT / "simulation/results/compact_v2_telescopic_drive_architecture_comparison_v1.json"

spec = importlib.util.spec_from_file_location("telescopic_drive_architecture_comparison", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def test_independent_stage_screws_reach_the_target_with_24_turns_each():
    report = module.build_report()
    kinematics = report["independent_screw_pair_kinematics"]
    assert kinematics["stage1_screw_revolutions_for_full_stroke"] == 24.0
    assert kinematics["stage2_screw_revolutions_for_full_stroke"] == 24.0
    assert kinematics["turn_count_match"] is True
    assert len(kinematics["deployment_sequence"]) == 3


def test_all_four_architectures_have_distinct_and_conservative_statuses():
    report = module.build_report()
    statuses = {row["id"]: row["status"] for row in report["architecture_options"]}
    assert len(statuses) == 4
    assert statuses["A_NESTED_DUAL_SCREWS_SHARED_SPLINE"] == "REJECTED_WITHIN_CURRENT_NESTED_CHANNEL"
    assert statuses["B_INDEPENDENT_STAGE_ACTUATORS"] == "NEXT_PACKAGING_CANDIDATE_NOT_SELECTED"
    assert statuses["C_COMPOUND_RACK_CASCADE"] == "REJECTED_NO_COMMON_FULL_STROKE_ENGAGEMENT_WINDOW"
    assert statuses["D_FLEXIBLE_CABLE_OR_CHAIN_CASCADE"] == "OPEN_TOPOLOGY_REQUIRES_EXPLICIT_REEVING_AND_LENGTH_PROOF"


def test_screw_sidecar_does_not_claim_to_fit_current_internal_channel():
    report = module.build_report()
    package = report["packaging_constraints"]
    assert package["remaining_internal_width_mm"] == 2.0
    assert package["remaining_internal_height_mm"] == 1.0
    assert package["side_bay_residual_after_8mm_shaft_mm"] == 0.0
    assert "external sidecar" in package["conclusion"]


def test_two_motor_count_and_flexible_service_loop_are_explicit():
    report = module.build_report()
    assert report["source_telescope_geometry"]["arm_modules"] == 8
    independent = next(x for x in report["architecture_options"] if x["id"] == "B_INDEPENDENT_STAGE_ACTUATORS")
    assert "16 across eight modules" in " ".join(independent["blocking_issues"])
    assert "flexible electrical harness" in " ".join(independent["blocking_issues"]).lower()


def test_no_drive_or_manufacturing_release_is_authorized():
    report = module.build_report()
    assert report["status"] == "DUAL_STAGE_INDEPENDENT_ACTUATION_IS_NEXT_PACKAGING_CANDIDATE_NOT_SELECTED"
    assert all(value is False for value in report["authorizations"].values())
    assert REPORT.is_file()
    disk = json.loads(REPORT.read_text(encoding="utf-8"))
    assert disk["recommended_next_step"]["architecture"] == "B_INDEPENDENT_STAGE_ACTUATORS"
