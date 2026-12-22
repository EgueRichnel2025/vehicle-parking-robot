import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v8_rounded_joint_family_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_rounded_joint_family_v1.blend"
RENDER = ROOT / "assets/renders/front_arm_v8_rounded_joint_family_v1/rounded_joint_family_gallery.png"


def test_blender_family_scene_and_preview_exist():
    assert SCENE.is_file() and SCENE.stat().st_size > 10_000
    assert RENDER.is_file() and RENDER.stat().st_size > 100_000


def test_generated_report_contains_seven_expected_radius_scenarios():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["status"] == "rounded_geometry_scenario_gallery_generated"
    assert report["scenario_parameters"]["outer_radii_mm"] == [0.0, 2.25, 4.5, 6.75, 9.0, 13.5, 18.0]
    assert [s["outer_radius_mm"] for s in report["scenarios"]] == [0.0, 2.25, 4.5, 6.75, 9.0, 13.5, 18.0]


def test_every_variant_has_a_matched_rounded_saddle_and_six_weld_segments():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    for scenario in report["scenarios"]:
        assert scenario["bead_count"] == 6
        assert scenario["geometry"]["geometry_metrics"]["saddle_boundary_match_max_error_mm"] == 0.0
        assert scenario["geometry"]["geometry_metrics"]["M5_patch_within_flat_outer_sidewall"] is True
        assert scenario["geometry"]["geometry_metrics"]["saddle_outer_sidewall_top_z_mm"] == 56.0
        assert scenario["geometry"]["parameters"]["saddle_interface_gap_scenario_mm"] == 0.0
        assert scenario["geometry"]["scope"]["fit_acceptance"] is False
        assert len(scenario["mesh_statistics"]) == 8


def test_all_56_mesh_objects_are_closed_manifold_meshes():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert len(report["mesh_statistics"]) == 56
    assert report["validation"]["all_mesh_objects_manifold"] is True
    assert all(item["non_manifold_edges"] == 0 for item in report["mesh_statistics"])
    assert all(item["boundary_edges"] == 0 for item in report["mesh_statistics"])
    assert all(item["wire_edges"] == 0 for item in report["mesh_statistics"])


def test_radius_increase_reduces_straight_return_and_c_weld_path():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    returns = [s["geometry"]["weld_layout"]["return_length_each_mm"] for s in report["scenarios"]]
    paths = [s["geometry"]["weld_layout"]["total_C_path_both_sides_mm"] for s in report["scenarios"]]
    assert all(a > b for a, b in zip(returns, returns[1:]))
    assert all(a > b for a, b in zip(paths, paths[1:]))


def test_termination_runout_sensitivity_is_reported_separately():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert len(report["termination_runout_sensitivity"]) == 7
    for scenario in report["termination_runout_sensitivity"]:
        cases = scenario["runout_scenarios"]
        assert [case["runout_mm"] for case in cases] == [1.5, 3.0]
        assert cases[1]["idealized_bead_volume_mm3"] < cases[0]["idealized_bead_volume_mm3"]


def test_report_does_not_claim_fit_fea_or_manufacturing_acceptance():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["validation"]["physical_fit_checked"] is False
    assert report["validation"]["weld_continuity_or_code_checked"] is False
    assert report["validation"]["fea_performed"] is False
    assert all(value is False for value in report["authorization"].values())
    assert report["scenario_parameters"]["interface_gap_scenario_mm"] == 0.0
