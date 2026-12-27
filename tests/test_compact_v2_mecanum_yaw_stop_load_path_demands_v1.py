import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_load_path_demands_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_load_path_demands_v1.csv"
IMPACT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_impact_energy_v1.json"
GEOMETRY = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_load_path_geometry_audit_v1.json"
BOSS_OVERLAP = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json"
REGISTER = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_load_input_register_v1.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-yaw-stop-load-path-demands-v1.md"


def read():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_load_path_demand_ledger_is_linked_to_passed_geometry_and_energy_screens():
    report = read()
    geometry = json.loads(GEOMETRY.read_text())
    overlap = json.loads(BOSS_OVERLAP.read_text())
    impact = json.loads(IMPACT.read_text())
    assert report["geometry_audit_status"] == "LOAD_PATH_GEOMETRY_INVENTORY_PASS_PHYSICAL_JOINTS_UNQUALIFIED"
    assert geometry["all_checks_passed"] is True
    assert overlap["all_checks_passed"] is True
    assert impact["all_checks_passed"] is True
    assert report["boss_bridge_overlap_audit"].endswith("compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json")
    overlap_geometry = report["boss_bridge_overlap_geometry"]
    assert overlap_geometry["boss_nominal_footprint_mm2"] == 48.0
    assert math.isclose(overlap_geometry["nominal_boolean_overlap_depth_mm"], 0.1)
    assert all(
        4.79 < bounds[0] < 4.81 and 4.79 < bounds[1] < 4.81
        for bounds in overlap_geometry["measured_intersection_volume_range_by_variant_mm3"].values()
    )
    assert report["case_count"] == len(impact["results"]) == 768
    assert report["all_checks_passed"] is True


def test_every_dynamic_scenario_maps_to_one_force_and_wrench_demand_record():
    rows = read()["results"]
    assert len(rows) == 768
    assert len({(
        row["variant"], row["polar_inertia_kg_m2"], row["contact_speed_deg_s"],
        row["equivalent_stop_stiffness_nm_rad"], row["drive_torque_into_stop_nm"],
    ) for row in rows}) == 768
    assert all(row["peak_stop_force_n"] >= 0.0 for row in rows)
    assert all(row["peak_stop_yaw_torque_nm"] >= 0.0 for row in rows)


def test_force_times_thirteen_millimetre_radius_reconstructs_peak_yaw_torque():
    for row in read()["results"]:
        reconstructed = row["peak_stop_force_n"] * 0.013
        assert math.isclose(reconstructed, row["peak_stop_yaw_torque_nm"], rel_tol=1e-12, abs_tol=1e-12)
        assert abs(row["force_torque_consistency_error_nm"]) <= 1e-10


def test_dog_and_face_nominal_demands_match_upstream_energy_screen():
    report = read()
    impact = json.loads(IMPACT.read_text())
    keyed = {
        (row["variant"], row["polar_inertia_kg_m2"], row["contact_speed_deg_s"],
         row["equivalent_stop_stiffness_nm_rad"], row["drive_torque_into_stop_nm"]): row
        for row in impact["results"]
    }
    for row in report["results"]:
        key = (row["variant"], row["polar_inertia_kg_m2"], row["contact_speed_deg_s"],
               row["equivalent_stop_stiffness_nm_rad"], row["drive_torque_into_stop_nm"])
        source = keyed[key]
        assert math.isclose(row["dog_root_nominal_bending_mpa"], source["nominal_root_bending_stress_mpa"], rel_tol=1e-12)
        assert math.isclose(row["dog_root_average_shear_mpa"], source["nominal_root_average_shear_mpa"], rel_tol=1e-12)
        assert math.isclose(row["dog_to_stop_nominal_average_face_pressure_mpa"], source["average_stop_face_pressure_mpa"], rel_tol=1e-12)


def test_unresolved_boss_bridge_spindle_bearing_and_yoke_capacities_are_not_fabricated():
    report = read()
    for row in report["results"]:
        assert row["boss_root_local_stress"].startswith("NOT_CALCULATED")
        assert row["bridge_yoke_joint_capacity"].startswith("NOT_CALCULABLE")
        assert row["spindle_rotor_joint_capacity"].startswith("NOT_CALCULABLE")
        assert row["bearing_reaction_couple"].startswith("NOT_CALCULATED")
        assert row["yoke_carriage_joint_capacity"].startswith("NOT_CALCULABLE")
    auth = report["authorizations"]
    for key in (
        "boss_root_capacity_verified", "bridge_yoke_joint_capacity_verified",
        "spindle_rotor_torque_capacity_verified", "bearing_reactions_verified",
        "yoke_carriage_joint_capacity_verified", "impact_capacity_verified",
        "structural_release_authorized", "loaded_yaw_motion_authorized",
        "vehicle_lifting_authorized", "manufacturing_release_authorized",
    ):
        assert auth[key] is False


def test_blender_parent_links_are_not_misrepresented_as_mechanical_joints():
    geometry = json.loads(GEOMETRY.read_text())
    for variant in geometry["variants"]:
        assert variant["bridge_parent_relationship_is_transform_hierarchy_only"] == "all_bridges_parented_to_yokes"
        assert variant["spindle_parent_relationship_is_transform_hierarchy_only"] == "all_spindles_parented_to_rotor_roots"
        assert len(variant["modules"]) == 8
        for module in variant["modules"]:
            assert module["support_bridge"]["parent_name"] == module["lift_yoke"]["name"]
            assert module["rotating_spindle"]["parent_name"] == module["rotor_root"]["name"]
            assert module["support_bridge"]["parent_is_transform_tree_only_not_a_physical_joint_definition"] is True
            assert module["rotating_spindle"]["parent_is_transform_tree_only_not_a_physical_joint_definition"] is True
            release = module["lift_yoke_release_metadata"]
            assert release["physical_component"] is False
            assert release["dimensioned_for_fabrication"] is False
            assert release["structural_release"] is False
            assert release["rotary_joint_structurally_approved"] is False
    assert geometry["authorizations"]["physical_joint_definitions_complete"] is False


def test_geometry_audit_keeps_overall_bounding_boxes_distinct_from_effective_sections():
    report = read()
    geometry = json.loads(GEOMETRY.read_text())
    assert report["geometry_inventory_interpretation"]["support_bridge_overall_bbox_mm"] == [64.0, 34.0, 8.0]
    assert report["geometry_inventory_interpretation"]["lift_yoke_overall_bbox_mm"] == [112.0, 34.0, 14.0]
    assert report["geometry_inventory_interpretation"]["dimensions_are_effective_structural_sections"] is False
    assert any("overall mesh bounding-box envelopes" in text for text in geometry["limitations"])


def test_csv_and_variant_summary_cover_the_three_candidate_sections():
    report = read()
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 768
    assert {row["variant"] for row in rows} == {"4x2-baseline", "6x3", "8x4"}
    summary = {item["variant"]: item for item in report["summary_by_variant"]}
    assert set(summary) == {"4x2-baseline", "6x3", "8x4"}
    assert math.isclose(summary["4x2-baseline"]["maximum_contact_force_n"], 1277.2621077521003, rel_tol=1e-10)
    assert summary["4x2-baseline"]["maximum_contact_force_n"] == summary["6x3"]["maximum_contact_force_n"] == summary["8x4"]["maximum_contact_force_n"]


def test_load_input_register_keeps_unmeasured_system_properties_unset():
    register = json.loads(REGISTER.read_text())
    assert register["status"] == "LOAD_INPUTS_NOT_SPECIFIED_DYNAMIC_SCREEN_SCENARIOS_ONLY"
    assert all(item["status"] == "NOT_SPECIFIED" for item in register["required_inputs"])


def test_documentation_covers_all_unresolved_physical_load_path_interfaces():
    text = DOC.read_text(encoding="utf-8")
    for phrase in (
        "Integral dog root → spindle", "Dog → fixed stop face", "Boss root → support bridge",
        "Support bridge → lift yoke", "Spindle → rotor root", "Bearing pair",
        "No boss-root stress is calculated", "No CAD candidate is selected",
    ):
        assert phrase in text
