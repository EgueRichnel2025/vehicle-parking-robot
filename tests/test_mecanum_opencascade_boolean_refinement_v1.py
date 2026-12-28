"""Regression checks for third-kernel Open CASCADE Mecanum Boolean verification."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_opencascade_boolean_refinement_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
REGISTER = ROOT / "docs/project/project-task-register-v1.csv"


def read_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_representative_dimension_pose_pilot_scope_is_explicit():
    report = read_report()
    assert report["status"] == "OPEN_CASCADE_THIRD_KERNEL_REFINEMENT_PARTIAL_OR_WITH_FAILURES"
    scope = report["scope"]
    assert scope["interfaces"] == 16
    assert scope["unique_mesh_pair_templates"] == 4
    assert scope["interfaces_covered_by_templates"] == 16
    assert scope["key_sites"] == 144
    assert scope["dimension_states"] == 5
    assert scope["pose_states"] == 7
    assert scope["cases_checked_by_open_cascade"] == 20
    assert scope["cases_targeted"] == 20
    assert len(report["cases"]) == 20
    assert len({case["case_id"] + "::" + "/".join(case["representative_interface"]) for case in report["cases"]}) == 20
    assert report["authorizations"]["all_140_cases_checked"] is False


def test_third_kernel_inputs_are_reconstructed_as_valid_closed_solids():
    report = read_report()
    assert report["kernel"]["name"] == "Open CASCADE Technology"
    assert report["kernel"]["python_binding_version"] == "8.0.1.2.0"
    assert report["kernel"]["algorithm"] == "BRepAlgoAPI_Common"
    assert report["kernel"]["boolean_fuzzy_tolerance_mm"] == 1e-6
    assert report["source_scene_unchanged"] is True
    assert report["scope"]["all_input_solids_valid"] is True
    assert report["scope"]["unique_male_stl_meshes_reconstructed"] == 20
    assert report["scope"]["unique_female_stl_meshes_reconstructed"] == 20
    assert report["scope"]["maximum_male_stl_to_brep_relative_volume_delta"] < 0.001
    assert report["scope"]["maximum_female_stl_to_brep_relative_volume_delta"] < 0.001
    for item in report["input_reconstruction"]:
        for side in ("male_rebuild", "female_rebuild"):
            rebuilt = item[side]
            assert rebuilt["free_edges"] == 0
            assert rebuilt["multiple_edges"] == 0
            assert rebuilt["solids_valid"] is True
            assert rebuilt["sewn_shells"] > 0


def test_every_occt_boolean_is_valid_and_agrees_with_blender_manifold():
    report = read_report()
    assert report["counts"]["occt_boolean_failures"] == 0
    assert report["counts"]["occt_robust_interference_cases"] == 16
    assert report["counts"]["occt_empty_cases"] == 4
    assert report["counts"]["manifold_classification_agreements"] == 20
    assert report["cases_with_classification_disagreement_vs_manifold"] == []
    for case in report["cases"]:
        occt = case["open_cascade"]
        assert occt["kernel_is_done"] is True
        assert occt["result_valid"] is True
        assert occt["all_result_solids_valid"] is True
        assert case["occt_vs_manifold_classification_agreement"] is True
        if occt["classification"] == "VOLUMETRIC_INTERFERENCE":
            assert occt["intersection_volume_mm3"] > 0
            assert occt["result_solid_components"] > 0
            assert len(occt["solid_components"]) == occt["result_solid_components"]
            assert all(component["valid"] and component["volume_mm3"] > 0 for component in occt["solid_components"])
        elif occt["classification"] == "EMPTY_NO_INTERSECTION":
            assert occt["intersection_volume_mm3"] == 0
            assert occt["result_solid_components"] == 0
        else:
            raise AssertionError(f"Unexpected OCCT classification: {occt['classification']}")


def test_volume_comparison_and_scope_counts_are_self_consistent():
    report = read_report()
    counts = report["counts"]
    assert counts["occt_robust_interference_cases"] + counts["occt_empty_cases"] == 20
    assert counts["occt_contact_or_topology_only_cases"] == 0
    assert counts["occt_positive_topology_uncertain_cases"] == 0
    assert counts["occt_robust_interference_cases"] == counts["occt_vs_manifold_positive_shared_cases"]
    assert counts["occt_vs_manifold_positive_shared_median_volume_delta_mm3"] >= 0
    assert counts["occt_vs_manifold_positive_shared_maximum_volume_delta_mm3"] >= counts["occt_vs_manifold_positive_shared_median_volume_delta_mm3"]
    assert report["occt_summary_by_dimension_state"].keys() == {
        "D0_NOMINAL",
        "D1_SIDE_CLEARANCE_005_AXIAL_ZERO",
        "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO",
        "D3_NEGATIVE_SIDE_001_AXIAL_002",
        "D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002",
    }
    assert sum(row["cases"] for row in report["occt_summary_by_dimension_state"].values()) == 20


def test_candidate_scene_and_release_gate_are_unchanged():
    report = read_report()
    assert SCENE.is_file()
    assert report["source_scene_unchanged"] is True
    assert report["source_scene_sha256"]
    auth = report["authorizations"]
    assert auth["third_party_cad_kernel_used"] is True
    assert auth["all_140_cases_checked"] is False
    assert auth["all_input_solids_closed_and_valid"] is True
    assert auth["candidate_scene_unchanged"] is True
    assert auth["continuous_tolerance_proof"] is False
    assert auth["drawing_tolerances_selected"] is False
    assert auth["manufacturing_fit_approved"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
    with REGISTER.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    rob02 = next(row for row in rows if row["id"] == "ROB-02")
    assert rob02["statut"] == "BLOCKED"
    assert "compact_v2_mecanum_opencascade_boolean_refinement_v1.json" in rob02["preuves_et_limites"]


RUNNER = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_opencascade_boolean_refinement_v1.py"
PARTIAL_PER_KEY_REPORT = ROOT / "simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v1.json"


def test_updated_runner_uses_non_destructive_per_key_boolean_and_single_build():
    source = RUNNER.read_text(encoding="utf-8")
    assert "from OCP.collections import List_TopoDS_Shape" in source
    assert "for male_index, male_item in enumerate(male_solids, start=1):" in source
    assert "OCCT_KEY_START" in source and "OCCT_KEY_PROGRESS" in source
    assert "common = BRepAlgoAPI_Common()" in source
    assert "common.SetNonDestructive(True)" in source
    assert "common.SetArguments(common_arguments)" in source
    assert "common.SetTools(common_tools)" in source
    assert "BRepAlgoAPI_Common(male_compound, posed_female)" not in source
    build = source.index("common.Build()")
    for option in ("common.SetArguments(common_arguments)", "common.SetTools(common_tools)", "common.SetNonDestructive(True)", "common.SetFuzzyValue(args.boolean_fuzzy_mm)", "common.SetRunParallel(False)"):
        assert source.index(option) < build
    assert "--checkpoint-jsonl" in source


def test_partial_per_key_diagnostic_scope_and_execution_limit_are_explicit():
    report = json.loads(PARTIAL_PER_KEY_REPORT.read_text(encoding="utf-8"))
    assert report["status"] == "PARTIAL_OCCT_PER_KEY_DIAGNOSTIC_33_OF_140"
    assert report["scope"]["matrix_cases_targeted"] == 140
    assert report["scope"]["cases_completed"] == 33
    assert report["scope"]["templates_with_completed_cases"] == 1
    assert report["scope"]["all_nine_key_operations_recorded_per_completed_case"] is True
    assert len(report["cases"]) == 33
    assert report["execution_diagnostics"]["first_uncompleted_case_id"] == "D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002__P5_FULL_POSE_POS"
    assert report["execution_diagnostics"]["classification_of_timed_out_case"] == "UNRESOLVED_EXECUTION_TIMEOUT_NOT_A_GEOMETRIC_CLASSIFICATION"
    assert report["authorizations"]["all_140_cases_checked"] is False
    assert report["authorizations"]["manufacturing_release"] is False


PARTIAL_PER_KEY_REPORT_V2 = ROOT / "simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v2.json"


def test_consolidated_138_case_report_preserves_two_unresolved_native_timeouts():
    report = json.loads(PARTIAL_PER_KEY_REPORT_V2.read_text(encoding="utf-8"))
    assert report["status"] == "PARTIAL_OCCT_PER_KEY_NON_DESTRUCTIVE_138_OF_140_TWO_UNRESOLVED"
    assert report["scope"]["matrix_cases_targeted"] == 140
    assert report["scope"]["cases_completed"] == 138
    assert report["scope"]["cases_unresolved_execution"] == 2
    assert report["scope"]["male_key_boolean_operations_completed"] == 1242
    assert len(report["cases"]) == 138
    assert len({(tuple(r["representative_interface"]), r["case_id"]) for r in report["cases"]}) == 138
    assert len(report["execution_diagnostics"]["unresolved_cases"]) == 2
    assert all(r["status"] == "UNRESOLVED_EXECUTION_TIMEOUT_NOT_A_GEOMETRIC_CLASSIFICATION" for r in report["execution_diagnostics"]["unresolved_cases"])
    assert report["counts"]["occt_boolean_failures"] == 0
    assert report["authorizations"]["all_140_cases_completed"] is False
    assert report["authorizations"]["manufacturing_release"] is False



def test_runner_normalizes_negative_solid_orientation_and_gates_female_unification():
    source = RUNNER.read_text(encoding="utf-8")
    assert "from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain" in source
    assert "def unify_female_coplanar_faces(" in source
    assert "candidate if valid else shape" in source
    assert "--unify-female-coplanar-faces" in source
    assert "raw_signed_volume = volume_of_solid(solid)" in source
    assert "orientation_normalized = raw_signed_volume < -VOLUME_EPSILON_MM3" in source
    assert "solid.Reverse()" in source
    assert "raw_signed_volume_mm3" in source


PARTIAL_PER_KEY_REPORT_V3 = ROOT / "simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v3.json"


def test_consolidated_139_case_report_records_recovered_case_and_one_unresolved_case():
    report = json.loads(PARTIAL_PER_KEY_REPORT_V3.read_text(encoding="utf-8"))
    assert report["status"] == "PARTIAL_OCCT_PER_KEY_FEMALE_COPLANAR_REFINEMENT_139_OF_140_ONE_UNRESOLVED"
    assert report["scope"]["matrix_cases_targeted"] == 140
    assert report["scope"]["cases_completed"] == 139
    assert report["scope"]["cases_unresolved_execution"] == 1
    assert report["scope"]["male_key_boolean_operations_completed_for_case_level_results"] == 1251
    assert len(report["cases"]) == 139
    assert len({(tuple(r["representative_interface"]), r["case_id"]) for r in report["cases"]}) == 139
    recovered = next(r for r in report["cases"] if r["case_id"] == "D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002__P5_FULL_POSE_POS" and r["representative_interface"] == ["Front", "front_left", "LEFT"])
    assert recovered["open_cascade"]["classification"] == "VOLUMETRIC_INTERFERENCE"
    assert recovered["open_cascade"]["female_coplanar_unification"]["accepted"] is True
    assert recovered["open_cascade"]["male_key_boolean_operations"] == 9
    assert len(report["execution_diagnostics"]["unresolved_cases"]) == 1
    assert report["execution_diagnostics"]["unresolved_cases"][0]["case_id"] == "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P0_NOMINAL"
    assert report["authorizations"]["all_140_cases_completed"] is False
    assert report["authorizations"]["manufacturing_release"] is False


PARTIAL_PER_KEY_REPORT_V4 = ROOT / "simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v4.json"
LOCAL_WINDOW_DIAGNOSTIC = ROOT / "simulation/results/compact_v2_mecanum_opencascade_template2_D2_P0_local_window_diagnostic_v1.json"


def test_runner_supports_safe_local_key_windows_and_template_scoping():
    source = RUNNER.read_text(encoding="utf-8")
    assert "def clip_female_to_male_key_bounds(" in source
    assert "BRepBndLib.AddOptimal_s(male_key_shape, bounds, False, False)" in source
    assert "--clip-female-to-male-key-bounds" in source
    assert "--local-bounds-padding-mm" in source
    assert "--template-index" in source
    assert "--output-json" in source
    assert "The padded AABB contains the entire male key" in source


def test_target_case_local_window_diagnostic_completes_all_keys_but_retains_uncertainty():
    report = json.loads(LOCAL_WINDOW_DIAGNOSTIC.read_text(encoding="utf-8"))
    assert report["scope"]["cases_checked_by_open_cascade"] == 1
    assert report["scope"]["cases_targeted"] == 1
    case = report["cases"][0]
    assert case["representative_interface"] == ["Front", "front_left", "RIGHT"]
    assert case["case_id"] == "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P0_NOMINAL"
    occt = case["open_cascade"]
    assert occt["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    assert occt["male_key_boolean_operations"] == 9
    assert len(occt["male_key_results"]) == 9
    assert sum(not row["all_result_solids_valid"] for row in occt["male_key_results"]) == 4
    assert all(row["female_local_window"]["applied"] for row in occt["male_key_results"])
    assert all(row["female_local_window"]["female_local_shape_valid"] for row in occt["male_key_results"])
    assert case["occt_vs_manifold_classification_agreement"] is False
    assert case["occt_vs_exact_classification_agreement"] is True
    assert occt["result_valid"] is False
    assert occt["all_result_solids_valid"] is False


def test_consolidated_140_case_report_records_completed_uncertain_case_and_keeps_release_blocked():
    report = json.loads(PARTIAL_PER_KEY_REPORT_V4.read_text(encoding="utf-8"))
    assert report["status"] == "OCCT_PER_KEY_LOCAL_WINDOW_MATRIX_140_OF_140_WITH_TOPOLOGY_UNCERTAINTY"
    assert report["scope"]["matrix_cases_targeted"] == 140
    assert report["scope"]["cases_completed"] == 140
    assert report["scope"]["cases_unresolved_execution"] == 0
    assert report["scope"]["cases_remaining_without_case_level_result"] == 0
    assert report["scope"]["male_key_boolean_operations_completed_for_case_level_results"] == 1260
    assert len(report["cases"]) == 140
    assert len({(tuple(r["representative_interface"]), r["case_id"]) for r in report["cases"]}) == 140
    counts = report["counts"]
    assert counts["occt_robust_volumetric_interference_cases"] == 107
    assert counts["occt_empty_no_intersection_cases"] == 28
    assert counts["occt_positive_volume_topology_uncertain_cases"] == 5
    assert counts["occt_boolean_failures"] == 0
    assert counts["manifold_classification_agreements"] == 132
    assert counts["exact_classification_agreements"] == 69
    target = next(r for r in report["cases"] if r["case_id"] == "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P0_NOMINAL" and r["representative_interface"] == ["Front", "front_left", "RIGHT"])
    assert target["open_cascade"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    assert target["open_cascade"]["male_key_boolean_operations"] == 9
    assert target["open_cascade"]["intersection_volume_mm3"] > 0.5
    assert target["occt_vs_manifold_classification_agreement"] is False
    assert all(k["female_local_window"]["applied"] for k in target["open_cascade"]["male_key_results"])
    assert report["execution_diagnostics"]["unresolved_cases"] == []
    assert len(report["execution_diagnostics"]["completed_topology_uncertain_cases"]) == 1
    assert report["authorizations"]["all_140_cases_completed"] is True
    assert report["authorizations"]["manufacturing_release"] is False
    with REGISTER.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    rob02 = next(row for row in rows if row["id"] == "ROB-02")
    assert rob02["statut"] == "BLOCKED"
    assert "compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v4.json" in rob02["preuves_et_limites"]


TOPOLOGY_REPAIR_REPORT = ROOT / "simulation/results/compact_v2_mecanum_opencascade_template2_D2_P0_topology_repair_diagnostic_v1.json"
PARTIAL_PER_KEY_REPORT_V5 = ROOT / "simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v5.json"


def test_target_topology_repairs_preserve_geometry_and_leave_key3_uncertain():
    report = json.loads(TOPOLOGY_REPAIR_REPORT.read_text(encoding="utf-8"))
    assert report["target_case"] == "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P0_NOMINAL"
    assert report["representative_interface"] == ["Front", "front_left", "RIGHT"]
    assert report["all_nine_key_operations_completed"] is True
    assert report["all_final_components_valid"] is False
    assert report["decision"]["accepted_repaired_keys"] == [1, 6, 8]
    assert report["decision"]["unresolved_key"] == [3]
    assert report["decision"]["case_classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    assert report["decision"]["no_tolerance_inflation"] is True
    for key_index, max_delta in ((1, 1e-12), (6, 1e-12), (8, 1e-12)):
        row = next(r for r in report["keys"] if r["key"] == key_index)
        assert row["all_final_components_valid"] is True
        comp = row["components"][0]
        assert comp["repair"] is not None
        assert comp["repaired_before_orientation_normalization"]["valid"] is True
        assert comp["repaired_before_orientation_normalization"]["relative_absolute_volume_delta"] < max_delta
        assert comp["final"]["valid"] is True
    key3 = next(r for r in report["keys"] if r["key"] == 3)
    assert key3["all_final_components_valid"] is False
    assert len(key3["components"]) == 2
    assert sum(c["final"]["absolute_volume_mm3"] for c in key3["components"]) < 1e-6


def test_v5_matrix_keeps_case_uncertain_after_three_per_key_repairs():
    report = json.loads(PARTIAL_PER_KEY_REPORT_V5.read_text(encoding="utf-8"))
    assert report["status"] == "OCCT_PER_KEY_LOCAL_WINDOW_MATRIX_140_OF_140_WITH_THREE_VALIDATED_FACE_REPAIRS_ONE_KEY_UNCERTAIN"
    assert len(report["cases"]) == 140
    assert report["scope"]["cases_completed"] == 140
    assert report["counts"]["occt_robust_volumetric_interference_cases"] == 107
    assert report["counts"]["occt_empty_no_intersection_cases"] == 28
    assert report["counts"]["occt_positive_volume_topology_uncertain_cases"] == 5
    target = next(r for r in report["cases"] if r["case_id"] == "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P0_NOMINAL" and r["representative_interface"] == ["Front", "front_left", "RIGHT"])
    assert target["open_cascade"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    assert target["open_cascade"]["all_result_solids_valid"] is False
    assert [r["male_key_solid_index"] for r in target["open_cascade"]["male_key_results"] if r["all_result_solids_valid"] and r.get("topology_repair")] == [1, 6, 8]
    assert [r["male_key_solid_index"] for r in target["open_cascade"]["male_key_results"] if not r["all_result_solids_valid"]] == [3]
    assert target["occt_vs_manifold_classification_agreement"] is False
    assert report["authorizations"]["manufacturing_release"] is False

COPLANAR_SENSITIVITY_REPORT = ROOT / "simulation/results/compact_v2_mecanum_opencascade_coplanar_sensitivity_diagnostic_v1.json"


def test_exact_coplanar_d2_p0_divergence_is_isolated_from_perturbed_poses():
    report = json.loads(COPLANAR_SENSITIVITY_REPORT.read_text(encoding="utf-8"))
    assert report["status"] == "D2_P0_EXACT_COPLANAR_DIVERGENCE_ISOLATED_BY_SIX_PERTURBED_POSES_PER_TEMPLATE"
    assert report["scope"]["representative_templates"] == 4
    assert report["scope"]["nominal_coplanar_cases"] == 4
    assert report["scope"]["perturbed_pose_cases"] == 24
    assert len(report["nominal_coplanar_cases"]) == 4
    for case in report["nominal_coplanar_cases"]:
        assert case["occt_classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
        assert case["manifold_classification"] == "VOLUMETRIC_INTERFERENCE"
        assert case["relative_delta_vs_manifold"] > 90
        assert case["occt_vs_manifold_classification_agreement"] is False
    for template in report["perturbed_pose_agreement"]:
        assert template["pose_cases"] == 6
        assert template["occt_robust_pose_count"] >= 5
        assert template["all_manifold_classifications_robust"] is True
        assert template["maximum_relative_volume_delta"] < 0.002
        for uncertain_pose in template["occt_topology_uncertain_pose_ids"]:
            case = next(row for row in template["poses"] if row["pose_state_id"] == uncertain_pose)
            assert case["relative_delta_vs_manifold"] < 0.002
    uncertain_perturbed = [
        (template["representative_interface"], pose_id)
        for template in report["perturbed_pose_agreement"]
        for pose_id in template["occt_topology_uncertain_pose_ids"]
    ]
    assert uncertain_perturbed == [(["Front", "front_left", "LEFT"], "P4_YAW_TILTX_NEG_010")]
    target_template = next(item for item in report["perturbed_pose_agreement"] if item["representative_interface"] == ["Front", "front_left", "RIGHT"])
    assert target_template["occt_robust_pose_count"] == 6
    target = report["target_interface_detail"]
    assert max(abs(value) for value in target["analytical_clearances_mm"].values()) < 5e-16
    assert target["input_reconstruction"]["male_closed_solids"] == 9
    assert target["input_reconstruction"]["male_all_solids_valid"] is True
    assert target["input_reconstruction"]["female_closed_solids"] == 1
    assert target["input_reconstruction"]["female_all_solids_valid"] is True
    assert target["input_reconstruction"]["male_stl_to_brep_relative_volume_delta"] < 1e-5
    assert target["input_reconstruction"]["female_stl_to_brep_relative_volume_delta"] < 1e-5
    assert target["occt_keys_1_2_6_8_volume_sum_mm3"] > 0.54
    assert target["manifold_per_site_volume_sum_mm3"] < 0.006
    assert target["topology_repairs_accepted"] == [1, 6, 8]
    assert target["topology_key_still_uncertain"] == [3]
    assert report["interpretation"]["decision"].startswith("Keep all four D2/P0 cases topology-uncertain")
    assert report["authorizations"]["scene_geometry_modified"] is False
    assert report["authorizations"]["manufacturing_release"] is False
    with REGISTER.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    rob02 = next(row for row in rows if row["id"] == "ROB-02")
    assert rob02["statut"] == "BLOCKED"
    assert "compact_v2_mecanum_opencascade_coplanar_sensitivity_diagnostic_v1.json" in rob02["preuves_et_limites"]
