import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1.json"
VALIDATION = ROOT / "cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def validation():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def case(toe, length):
    return next(x for x in report()["cases"] if x["toe_z_mm"] == toe and x["weld_path_length_per_side_mm"] == length)


def test_nine_toe_and_weld_length_combinations_are_present():
    data = report()
    assert len(data["cases"]) == 9
    assert {x["toe_z_mm"] for x in data["cases"]} == {28.0, 30.0, 32.0}
    assert {x["weld_path_length_per_side_mm"] for x in data["cases"]} == {12.0, 16.0, 22.0}
    assert data["assumptions"]["physical_measurement"] is False
    assert data["assumptions"]["taper_area_scaling"].startswith("scale_squared")


def test_tapered_runouts_reduce_full_section_length_and_volume_as_recorded():
    for length, full_length, two_side_volume in ((12.0, 6.0, 72.3672), (16.0, 10.0, 108.3672), (22.0, 16.0, 162.3672)):
        item = case(30.0, length)
        assert item["runout_mm_each_end"] == 3.0
        assert item["full_section_length_mm"] == full_length
        assert abs(item["ideal_deposited_volume_both_sides_mm3"] - two_side_volume) < 1e-4
        assert item["taper_area_scaling"] == "scale_squared"
        assert item["mesh_vs_ideal_volume_abs_error_mm3"] < 1e-3
        assert abs(item["mesh_deposited_volume_per_side_mm3"] - item["ideal_deposited_volume_per_side_mm3"]) < 1e-3
        assert len(item["visual_weld_path_guides"]) == 2


def test_total_weld_path_shrinks_against_legacy_c_path():
    expected = {12.0: (24.0, 81.54), 16.0: (32.0, 75.38), 22.0: (44.0, 66.15)}
    for length, (total, reduction) in expected.items():
        item = case(30.0, length)
        assert item["weld_path_total_mm"] == total
        assert item["weld_path_reduction_pct_vs_legacy_130mm"] == reduction


def test_higher_toe_position_reduces_sidewall_engagement_and_section_area():
    expected = {28.0: (11.5, 13.10), 30.0: (9.5, 15.71), 32.0: (7.5, 18.33)}
    for toe, (engagement, area_loss) in expected.items():
        item = case(toe, 22.0)
        assert item["straight_sidewall_engagement_to_tangent_mm"] == engagement
        assert item["saddle_section_area_reduction_pct_vs_legacy"] == area_loss


def test_m5_pilot_markers_keep_nominal_edge_distance_and_residual_wall_explicit():
    expected = {28.0: 14.4, 30.0: 12.4, 32.0: 10.4}
    for toe, edge_distance in expected.items():
        item = case(toe, 22.0)
        assert round(item["pilot_bore_lower_edge_distance_mm_nominal"], 1) == edge_distance
        assert item["pilot_bore_residual_wall_mm_nominal"] == 2.5
    assert any("M5 hole cut/thread" in item for item in report()["not_performed"])


def test_all_section_geometry_screens_report_no_positive_area_overlap():
    for item in report()["cases"]:
        screens = item["section_overlap_screens"]
        assert screens["saddle_rhs"]["no_positive_area_overlap_detected"]
        assert all(x["no_positive_area_overlap_detected"] for key in ("weld_rhs", "weld_saddle") for x in screens[key])


def test_generic_torch_proxy_requires_at_least_30_degree_upward_approach_for_2mm_gap():
    angles = report()["tool_access"]["angle_summary"]
    assert angles["15"]["collision_free"] == 0
    assert angles["20"]["collision_free"] == 2 and angles["20"]["clearance_ge_2mm"] == 0
    assert angles["25"]["collision_free"] == 2 and angles["25"]["clearance_ge_2mm"] == 0
    for angle in ("30", "35", "40"):
        assert angles[angle]["collision_free"] == 2
        assert angles[angle]["clearance_ge_2mm"] == 2


def test_independent_blender_validation_repeats_all_12_tool_cases():
    data = validation()
    assert data["status"] == "passed_independent_scene_topology_section_and_proxy_tool_recheck"
    assert data["case_count"] == 9
    assert data["solid_component_mesh_count"] == 36
    assert data["m5_visual_markers"] == 18
    assert data["visual_weld_path_guides"] == 18
    assert data["tool_access_samples_recomputed"] == 12
    assert data["tool_summary_matches_generation_report"]


def test_all_solid_meshes_are_closed_and_authorizations_remain_false():
    data = validation()
    assert data["all_component_meshes_closed_manifold"]
    assert data["all_component_meshes_positive_volume"]
    assert data["all_component_meshes_single_component"]
    assert data["tapered_bead_volumes_match_analytic_integral"]
    assert data["max_bead_volume_error_mm3"] < 1e-3
    assert all(value is False for value in report()["authorization"].values())
