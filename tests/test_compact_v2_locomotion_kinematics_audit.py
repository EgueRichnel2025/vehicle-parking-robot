import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_locomotion_kinematics_audit_v1/compact_v2_locomotion_kinematics_audit_v1.json"
CSV = ROOT / "simulation/results/compact_v2_locomotion_kinematics_audit_v1/compact_v2_locomotion_wheel_inventory_v1.csv"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_audit_exposes_the_legacy_omniwheel_comment_as_unsubstantiated():
    data = report()
    assert data["status"] == "CURRENT_FIXED_WHEEL_CONCEPT_NOT_HOLONOMIC_MECANUM_CANDIDATE_KINEMATICS_PASS"
    assert data["checks"]["legacy_omni_comment_exists"] is True
    assert data["checks"]["legacy_omni_comment_is_not_supported_by_roller_geometry"] is True
    assert data["checks"]["compact_v2_wheel_proxies_have_no_roller_geometry"] is True


def test_both_platforms_have_four_single_mesh_fixed_axis_wheels():
    inventory = report()["scene_inventory"]
    assert inventory["front_plain_drive_wheel_count"] == 4
    assert inventory["rear_plain_drive_wheel_count"] == 4
    assert inventory["total_plain_drive_wheel_count"] == 8
    assert inventory["wheel_objects_are_single_meshes"] is True
    assert inventory["front_wheel_axis_is_y_for_all_four"] is True
    rows = report()["wheel_rows"]
    assert len(rows) == 8
    assert {row["robot"] for row in rows} == {"front", "rear"}
    assert all(row["mesh_vertices"] == 160 and row["mesh_faces"] == 156 for row in rows)
    assert all(row["roller_meshes_in_same_wheel_object"] == 0 for row in rows)


def test_current_fixed_axis_wheel_layout_is_nonholonomic_without_scrub_or_steering():
    current = report()["kinematics"]["existing_fixed_axis_wheel_model"]
    assert current["constraint_matrix_rank"] == 2
    assert current["remaining_body_twist_dof_under_ideal_no_slip"] == 1
    assert current["only_ideal_body_twist_subspace"].startswith("pure longitudinal translation")
    assert current["scenarios"]["pure_forward"]["all_wheels_satisfy_no_slip_lateral_constraint"] is True
    assert current["scenarios"]["pure_lateral"]["all_wheels_satisfy_no_slip_lateral_constraint"] is False
    assert current["scenarios"]["pure_yaw"]["all_wheels_satisfy_no_slip_lateral_constraint"] is False


def test_mecanum_candidate_has_full_rank_three_dof_inverse_kinematics():
    candidate = report()["kinematics"]["candidate_four_wheel_mecanum_model"]
    assert candidate["roller_angle_deg"] == 45.0
    assert candidate["matrix_rank"] == 3
    assert candidate["body_twist_dof"] == 3
    assert candidate["supports_lateral_translation_kinematically"] is True
    assert candidate["supports_yaw_kinematically"] is True
    assert candidate["wheel_orientation_pattern"] == {
        "front_left": "LEFT",
        "front_right": "RIGHT",
        "rear_left": "RIGHT",
        "rear_right": "LEFT",
    }


def test_mecanum_forward_lateral_yaw_and_diagonal_cases_round_trip():
    scenarios = report()["kinematics"]["candidate_four_wheel_mecanum_model"]["scenarios"]
    assert set(scenarios) == {"forward_0p1mps", "lateral_0p1mps", "yaw_0p2radps", "diagonal_0p1mps_plus_yaw_0p2"}
    for item in scenarios.values():
        expected = item["body_twist_vx_vy_omega"]
        recovered = item["recovered_body_twist"]
        assert all(abs(a - b) < 1e-10 for a, b in zip(expected, recovered))
        assert item["maximum_inverse_kinematic_residual_rad_s"] < 1e-9


def test_audit_does_not_select_or_release_mecanum_hardware():
    data = report()
    assert data["architecture_selection"].startswith("NOT_SELECTED_")
    assert all(value is False for value in data["authorizations"].values())
    limitations = " ".join(data["limitations"]).lower()
    for phrase in ("material", "load capacity", "traction", "braking", "manufacturing"):
        assert phrase in limitations


def test_wheel_inventory_csv_has_all_eight_platform_wheels():
    rows = CSV.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 9
    assert rows[0].startswith("robot,wheel_position,object_name")
