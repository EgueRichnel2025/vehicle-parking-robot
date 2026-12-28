"""Regression tests for the Mecanum torque-only captive-nut bolt-group screen."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_screen_covers_all_sixteen_interfaces_and_one_hundred_forty_four_sites():
    data = report()
    assert data["status"] == "TORQUE_ONLY_FASTENER_GROUP_SENSITIVITY_COMPLETED_NOT_STRUCTURAL"
    assert data["geometry"]["interfaces"] == 16
    assert data["geometry"]["fasteners_per_interface"] == 9
    assert data["geometry"]["total_fastener_sites"] == 144
    assert len(data["interfaces"]) == 16
    assert all(row["fastener_count"] == 9 for row in data["interfaces"])


def test_torque_source_is_nominal_simulated_demand_not_a_configured_limit():
    torque = report()["torque_input"]
    assert abs(torque["screening_torque_nm_used_for_all_groups"] - 3.8549653866) < 1e-8
    assert torque["wheel_output_torque_limit_configured"] is False
    assert torque["configured_wheel_output_torque_limit_nm"] is None
    assert "not a motor/reducer stall torque" in torque["interpretation"]


def test_pure_couple_distribution_reconstructs_moment_and_zero_resultant():
    for interface in report()["interfaces"]:
        response = interface["base_full_torque_one_face_response"]
        assert abs(response["resultant_force_x_n"]) < 1e-10
        assert abs(response["resultant_force_z_n"]) < 1e-10
        assert abs(response["reconstructed_moment_nmm"] - response["applied_moment_nmm"]) < 1e-8
        assert response["maximum_fastener_shear_n"] >= response["mean_fastener_shear_n"]


def test_sensitivity_is_linear_with_face_share_and_torque_multiplier():
    rows = report()["scenarios"]
    one_face_1x = next(
        row for row in rows
        if row["scenario"] == "single_face_takes_full_wheel_torque"
        and row["torque_sensitivity_multiplier"] == 1.0
    )
    one_face_2x = next(
        row for row in rows
        if row["scenario"] == "single_face_takes_full_wheel_torque"
        and row["torque_sensitivity_multiplier"] == 2.0
    )
    two_faces_1x = next(
        row for row in rows
        if row["scenario"] == "two_faces_share_torque_equally"
        and row["torque_sensitivity_multiplier"] == 1.0
    )
    assert abs(one_face_2x["maximum_fastener_in_plane_shear_across_16_interfaces_n"] /
               one_face_1x["maximum_fastener_in_plane_shear_across_16_interfaces_n"] - 2.0) < 1e-9
    assert abs(two_faces_1x["maximum_fastener_in_plane_shear_across_16_interfaces_n"] /
               one_face_1x["maximum_fastener_in_plane_shear_across_16_interfaces_n"] - 0.5) < 1e-9


def test_vertical_load_is_preserved_as_unallocated_and_release_is_blocked():
    data = report()
    context = data["vehicle_load_context"]
    assert context["front_platform_wheel_normal_load_n"] > 0
    assert context["rear_platform_wheel_normal_load_n"] > 0
    assert "not converted into M3 tension" in context["normal_load_interpretation"]
    assert all(value is False for value in data["authorizations"].values())
