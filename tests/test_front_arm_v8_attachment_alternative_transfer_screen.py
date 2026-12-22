import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/front_arm_v8_attachment_alternative_transfer_screen_v1.json"
VALIDATION = ROOT / "cad/reports/robot/front_arm_v8_attachment_alternative_family_v1_validation.json"
CAD_REPORT = ROOT / "cad/reports/robot/front_arm_v8_attachment_alternative_family_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def validation():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def cad_report():
    return json.loads(CAD_REPORT.read_text(encoding="utf-8"))


def row(**criteria):
    return next(item for item in report()["rows"] if all(item.get(k) == v for k, v in criteria.items()))


def test_transfer_report_has_both_architectures_and_102_line_group_cases():
    data = report()
    assert data["status"] == "comparative_first_order_weld_group_screen_no_code_pass_fail"
    assert len(data["rows"]) == 102
    assert {x["architecture"] for x in data["rows"]} == {
        "short_toe_plus_end_returns", "external_ears_12mm", "legacy_C_uniform_line_group_comparator"
    }


def test_short_return_lengths_stay_inside_rhs_flat_sidewall_band():
    variants = {x["return_height_mm"]: x for x in report()["short_return_variants"]}
    assert variants[4.0]["path_both_sides_mm"] == 60.0
    assert variants[6.0]["path_both_sides_mm"] == 68.0
    assert variants[8.0]["path_both_sides_mm"] == 76.0
    assert variants[6.0]["remaining_margin_to_flat_tangent_mm"] == 3.5
    assert variants[8.0]["remaining_margin_to_flat_tangent_mm"] == 1.5
    assert all(x["flat_wall_top_z_mm"] <= 39.5 for x in variants.values())


def test_short_returns_reduce_toe_only_group_indicator_but_remain_proxy_only():
    comp = report()["comparison"]
    assert abs(comp["uniform_method_toe_only_indicator_MPa"] - 362.27754) < 1e-4
    assert abs(comp["short_toe_plus_6mm_returns_indicator_MPa"] - 137.09261) < 1e-4
    assert abs(comp["short_toe_plus_8mm_returns_indicator_MPa"] - 111.88197) < 1e-4
    assert comp["short_toe_plus_6mm_returns_path_both_sides_mm"] == 68.0
    assert comp["short_toe_plus_8mm_returns_path_both_sides_mm"] == 76.0
    assert abs(comp["legacy_C_uniform_indicator_MPa"] - 70.29564) < 1e-4
    short6 = row(architecture="short_toe_plus_end_returns", variant_id="toe22_return6",
                 load_case="legacy_high_2p176kN", distribution="one_side_full",
                 assumed_weld_leg_mm_not_selected=3.0, out_of_plane_eccentricity_mm=12.0)
    assert abs(short6["peak_indicator"]["von_mises_indicator_MPa"] - 137.09261) < 1e-4
    assert short6["allowable_MPa"] is None and short6["screen_pass"] is None


def test_external_ear_only_improves_when_mount_pattern_moves_down_to_z25():
    comp = report()["comparison"]
    assert abs(comp["ear_12mm_mount_shift_to_Z25_indicator_MPa"] - 26.29677) < 1e-4
    assert abs(comp["ear_12mm_keep_legacy_Z44p5_load_indicator_MPa"] - 53.71754) < 1e-4
    assert comp["external_ear_perimeter_path_both_sides_mm"] == 184.0
    assert comp["ear_12mm_mount_shift_to_Z25_indicator_MPa"] < comp["ear_12mm_keep_legacy_Z44p5_load_indicator_MPa"]


def test_external_ear_geometry_retains_nominal_m5_engagement_and_mount_shift_is_explicit():
    g = report()["ear_geometry_checks"]
    assert g["ear_thickness_mm"] == 12.0
    assert g["M5_engagement_mm_assumed"] == 9.5
    assert g["bottom_residual_wall_mm"] == 2.5
    assert g["mount_center_shift_from_legacy_mm"] == -19.5
    assert g["minimum_x_edge_distance_to_hole_surface_mm"] == 4.9
    assert g["M5_lower_and_upper_edge_distance_to_hole_surface_mm"] == 9.9


def test_axial_contact_friction_is_not_credited_without_preload_definition():
    data = report()
    assert data["method"]["contact_credit"].startswith("0 N credited")
    assert data["contact_surfaces"]["short_saddle"]["sidewall_nominal_contact_area_each_mm2"] == 209.0
    assert data["contact_surfaces"]["short_saddle"]["crown_nominal_contact_area_mm2"] == 1672.0
    assert data["contact_surfaces"]["external_ear"]["nominal_pad_contact_area_each_mm2"] == 528.0


def test_no_code_allowables_or_authorizations_are_assigned():
    data = report()
    assert all(x["allowable_MPa"] is None and x["screen_pass"] is None for x in data["rows"])
    assert all(value is False for value in data["authorization"].values())


def test_blender_validation_checks_all_19_solids_and_visual_m5_markers():
    v = validation()
    assert v["status"] == "passed_independent_topology_m5_marker_and_midpoint_tool_proxy_validation"
    assert v["solid_mesh_count"] == 19
    assert v["all_solids_closed_manifold"] and v["all_solids_positive_volume"] and v["all_solids_single_component"]
    assert v["M5_visual_marker_count"] == 4
    assert v["all_authorizations_false"]


def test_generic_tool_proxy_midpoint_samples_clear_both_alternatives():
    v = validation()
    assert v["short_return_tool_samples_total"] == 6
    assert v["short_return_tool_samples_clear_2mm"] == 6
    assert v["external_ear_tool_samples_total"] == 8
    assert v["external_ear_tool_samples_clear_2mm"] == 8
    assert min(x["minimum_sampled_gap_mm"] for x in v["short_return_tool_proxy_samples"]) >= 2.0
    assert min(x["minimum_sampled_gap_mm"] for x in v["external_ear_tool_proxy_samples"]) >= 2.0


def test_cad_report_records_weld_only_and_m5_visual_marker_caveats():
    data = cad_report()
    assert data["status"] == "concept_geometry_family_pending_independent_validation"
    assert len(data["architectures"]) == 2
    assert any("M5 cylinders are visual markers" in x for x in data["limitations"])
    assert all(value is False for value in data["authorization"].values())
