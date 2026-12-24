import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_traction_drive_interface_audit_v1/compact_v2_traction_drive_interface_audit_v1.json"
CSV = ROOT / "simulation/results/compact_v2_traction_drive_interface_audit_v1/compact_v2_traction_drive_corner_inventory_v1.csv"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_audit_is_fail_closed_for_eight_unresolved_compact_v2_drive_corners():
    data = report()
    assert data["case"] == "compact_v2_traction_drive_interface_audit_v1"
    assert data["status"] == "BLOCKED_AXLE_TO_HUB_CONTINUITY_AND_CONTROLLER_PACKAGING"
    assert data["traction_corner_count"] == 8
    assert data["all_current_interfaces_accepted"] is False


def test_all_eight_axles_stop_31mm_before_their_hub_proxy():
    data = report()
    assert data["system_summary"]["axle_to_hub_axial_gap_corner_count"] == 8
    assert abs(data["system_summary"]["axle_to_hub_gap_min_mm"] - 31.0) < 0.01
    assert abs(data["system_summary"]["axle_to_hub_gap_max_mm"] - 31.0) < 0.01
    assert data["system_summary"]["axle_to_hub_gap_consistent_at_31mm"] is True
    assert all(abs(corner["interface_diagnostics_mm"]["existing_axle_to_hub_axial_gap"] - 31.0) < 0.01 for corner in data["corners"])


def test_all_continuous_shaft_candidates_conflict_with_current_controller_aabbs():
    data = report()
    assert data["system_summary"]["candidate_shaft_controller_aabb_conflict_corner_count"] == 8
    assert all(corner["interface_diagnostics_mm"]["controller_clearance_screen_status"] == "AABB_OVERLAP" for corner in data["corners"])


def test_compact_v2_drive_has_envelopes_but_not_a_complete_motor_hub_interface():
    info = report()["builder_classification"]
    assert info["motor_gearbox_created_as_box_envelope"] is True
    assert info["motor_controller_created_as_box_envelope"] is True
    assert info["traction_motor_catalogue_reference_present"] is False
    assert info["actual_motor_internal_geometry_present"] is False
    assert info["output_bearing_geometry_present"] is False
    assert info["wheel_bearing_geometry_present"] is False
    assert info["hub_bore_or_keyway_geometry_present"] is False
    assert info["axial_retention_geometry_present"] is False


def test_audit_does_not_authorize_motor_or_loaded_drive_design():
    data = report()
    assert all(value is False for value in data["authorizations"].values())
    assert "not a target shaft extension length" in " ".join(data["limitations"]).lower()


def test_audit_csv_contains_one_row_per_drive_corner():
    assert CSV.is_file()
    rows = CSV.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 9
    assert rows[0].startswith("robot,corner_id,wheel_object,hub_object")
