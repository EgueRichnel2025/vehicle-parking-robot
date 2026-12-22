import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v8_attachment_architecture_family_v1.json"
VALIDATION = ROOT / "cad/reports/robot/front_arm_v8_attachment_architecture_family_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def validation():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def by_id(data, name):
    return next(item for item in data["architectures"] if item["id"] == name)


def test_three_architectures_are_present_and_keep_physical_measurement_false():
    data = report()
    assert {item["id"] for item in data["architectures"]} == {"split_clamp", "external_ears", "toe_edge_weld"}
    assert data["scenario_assumptions"]["physical_measurement"] is False


def test_all_reported_meshes_are_closed_manifold_and_positive_volume():
    for architecture in validation()["mesh_topology"].values():
        for checks in architecture.values():
            assert checks["closed_manifold"]
            assert checks["positive_volume"]
            assert checks["boundary_edges"] == 0
            assert checks["non_manifold_edges"] == 0
            assert checks["loose_edges"] == 0
            assert checks["connected_components"] == 1


def test_split_clamp_uses_a_mechanical_not_welded_rhs_interface():
    item = by_id(report(), "split_clamp")
    assert "No weld is required" in item["weld_access"]
    assert all(x["no_positive_area_overlap_detected"] for x in item["RHS_cheek_and_bridge_intersections_section_screen"].values())
    assert item["unresolved"]


def test_external_ears_move_the_mount_interface_and_leave_weld_process_unqualified():
    item = by_id(report(), "external_ears")
    assert item["mount_pattern_change"]["delta_z_mm"] == -19.5
    assert item["mount_pattern_change"]["fastener_hole_and_mating_frame_redesign_required"]
    assert item["ear_rhs_section_overlap_screen"]["left_ear_rhs"]["no_positive_area_overlap_detected"]
    assert item["ear_rhs_section_overlap_screen"]["right_ear_rhs"]["no_positive_area_overlap_detected"]
    assert "not proven" in item["weld_access"]


def test_toe_edge_candidate_is_clear_in_20_rays_but_has_shorter_weld_path():
    item = by_id(report(), "toe_edge_weld")
    access = item["side_access_screen"]
    assert access["sample_count"] == 20
    assert access["saddle_obstructions"] == 0
    assert access["all_samples_clear_of_saddle"]
    assert item["total_weld_path_length_mm"] == 44.0
    assert item["legacy_C_path_total_length_mm_scenario"] == 130.0
    assert item["path_length_reduction_vs_legacy_pct"] == 66.15


def test_toe_edge_contact_screens_show_no_positive_area_overlap():
    item = by_id(report(), "toe_edge_weld")
    screens = item["section_intersection_screens"]
    assert screens["saddle_rhs"]["no_positive_area_overlap_detected"]
    assert all(x["no_positive_area_overlap_detected"] for group in ("weld_rhs", "weld_saddle") for x in screens[group])
    assert all(x["below_tolerance"] for x in item["coplanar_boolean_diagnostics_not_used_as_acceptance"]["weld_saddle"])


def test_scene_validation_and_all_authorizations_remain_closed():
    data = report()
    result = validation()
    assert result["status"] == "passed_geometry_and_scene_integrity_screen"
    assert result["toe_edge_side_access"]["all_clear"]
    assert all(value is False for value in data["authorization"].values())
