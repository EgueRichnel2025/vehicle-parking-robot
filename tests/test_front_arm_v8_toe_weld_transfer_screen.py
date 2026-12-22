import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/front_arm_v8_toe_weld_transfer_screen_v1.json"
TOE_REPORT = ROOT / "cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1.json"
TOE_VALIDATION = ROOT / "cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def toe_report():
    return json.loads(TOE_REPORT.read_text(encoding="utf-8"))


def row_for(rows, **criteria):
    return next(item for item in rows if all(item.get(key) == value for key, value in criteria.items()))


def test_transfer_screen_covers_all_weld_and_fastener_sensitivities():
    data = report()
    assert data["status"] == "first_order_weld_group_and_fastener_transfer_screen_no_code_pass_fail"
    assert len(data["toe_weld_rows"]) == 216
    assert len(data["fastener_rows"]) == 8
    assert len(data["m5_geometry_by_toe"]) == 3
    assert len(data["short_toe_summary_grid"]) == 9


def test_toe_only_weld_has_much_higher_line_group_indicator_than_legacy_c_group():
    result = report()["comparison_representative_case"]
    assert result["toe_only_weld_VM_indicator_MPa"] == 468.2561646016608
    assert result["legacy_C_weld_VM_indicator_MPa_same_line_group_assumptions"] == 70.28080731398407
    assert result["toe_only_to_legacy_C_indicator_ratio"] > 6.6
    assert result["toe_only_path_length_both_sides_mm"] == 44.0
    assert result["legacy_C_path_length_both_sides_mm"] == 130.0
    assert "not a code failure" in result["interpretation"]


def test_short_toe_sensitivity_increases_as_path_length_and_leg_shrink():
    rows = report()["toe_weld_rows"]
    def get(length, leg):
        return row_for(rows, load_case="legacy_high_2p176kN", distribution="one_side_full",
                       toe_z_mm=30.0, weld_length_per_side_mm=length,
                       leg_mm_assumed_not_selected=leg, eY_case_mm=12.0)["peak_von_mises_indicator_MPa"]
    assert get(12.0, 3.0) > get(16.0, 3.0) > get(22.0, 3.0)
    assert get(22.0, 2.5) > get(22.0, 3.0) > get(22.0, 3.5)


def test_no_weld_code_allowable_or_pass_fail_is_assigned():
    data = report()
    assert all(item["allowable_MPa"] is None and item["screen_pass"] is None for item in data["toe_weld_rows"])
    assert all(item["screen_pass"] is None for item in data["fastener_rows"])
    assert data["thread_preload_sensitivity"]["screen_pass"] is None
    assert all(value is False for value in data["authorization"].values())


def test_m5_shoulder_fastener_high_case_remains_proxy_only():
    rows = report()["fastener_rows"]
    one = row_for(rows, load_case="legacy_high_2p176kN", distribution="one_side_full",
                  fastener_case="one_fastener_takes_side_load")
    two = row_for(rows, load_case="legacy_high_2p176kN", distribution="one_side_full",
                  fastener_case="two_fasteners_share_side_load")
    assert abs(one["shoulder_combined_von_mises_MPa"] - 420.574404) < 1e-5
    assert abs(one["shoulder_combined_utilization_vs_bending_comparator"] - 0.764681) < 1e-6
    assert abs(two["shoulder_combined_von_mises_MPa"] - 210.287202) < 1e-5
    assert one["screen_pass"] is None
    assert "supplier tolerances" in one["note"]


def test_m5_thread_result_is_only_a_preload_sensitivity():
    item = report()["thread_preload_sensitivity"]
    assert item["engagement_mm_nominal"] == 9.5
    assert abs(item["preload_N_sensitivity_not_recommendation"] - 6900.0) < 1e-9
    assert abs(item["average_thread_shear_stress_MPa"] - 52.84424) < 1e-4
    assert item["screen_pass"] is None
    assert "no torque is prescribed" in item["note"]


def test_m5_blind_hole_radial_ligament_and_toe_edge_distances_are_explicit():
    cases = {item["toe_z_mm"]: item for item in report()["m5_geometry_by_toe"]}
    assert abs(cases[28.0]["estimated_radial_ligament_to_inner_cavity_mm"] - 2.00263245) < 1e-6
    assert abs(cases[30.0]["distance_from_pilot_lower_edge_to_toe_mm"] - 12.4) < 1e-9
    assert abs(cases[32.0]["distance_from_pilot_lower_edge_to_toe_mm"] - 10.4) < 1e-9
    assert cases[30.0]["minimum_X_edge_distance_after_radius_mm"] == 4.9
    assert "2D cross-section" in cases[30.0]["geometry_note"]


def test_tapered_bead_volume_report_matches_corrected_scale_squared_integral_and_blender_mesh():
    data = toe_report()
    assert data["assumptions"]["taper_area_scaling"] == "scale_squared because both non-anchor triangle vertices are scaled linearly"
    for item in data["cases"]:
        assert abs(item["mesh_deposited_volume_per_side_mm3"] - item["ideal_deposited_volume_per_side_mm3"]) < 1e-3
        assert item["mesh_vs_ideal_volume_abs_error_mm3"] < 1e-3
    by_length = {item["weld_path_length_per_side_mm"]: item for item in data["cases"] if item["toe_z_mm"] == 30.0}
    assert abs(by_length[12.0]["ideal_deposited_volume_both_sides_mm3"] - 72.3672) < 1e-4
    assert abs(by_length[16.0]["ideal_deposited_volume_both_sides_mm3"] - 108.3672) < 1e-4
    assert abs(by_length[22.0]["ideal_deposited_volume_both_sides_mm3"] - 162.3672) < 1e-4
    correction = {item["path_length_per_side_mm"]: item for item in report()["taper_volume_correction"]["cases"]}
    assert abs(correction[12.0]["previous_report_overstatement_pct_vs_corrected_ideal"] - 11.9291613) < 1e-5
    assert abs(correction[16.0]["previous_report_overstatement_pct_vs_corrected_ideal"] - 7.9662481) < 1e-5
    assert abs(correction[22.0]["previous_report_overstatement_pct_vs_corrected_ideal"] - 5.3168374) < 1e-5


def test_report_explicitly_withholds_fea_and_manufacturing_authorization():
    data = report()
    assert "No physical metrology" in data["limitations"][-1]
    assert data["authorization"]["FEA_authorized"] is False
    assert data["authorization"]["manufacturing_release_authorized"] is False
    assert data["authorization"]["vehicle_lifting_authorized"] is False
