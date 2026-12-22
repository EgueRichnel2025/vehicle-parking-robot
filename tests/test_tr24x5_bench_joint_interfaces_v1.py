# SPDX-License-Identifier: Apache-2.0
"""Tests for the TR24x5 joint interface register and end-action envelopes."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_bench_joint_interface_register_v1.py"
SOLVER = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v1.py"
OUT = ROOT / "simulation/results/tr24x5_bench_joint_interfaces_v1"
REPORT = OUT / "tr24x5_bench_joint_interface_register_v1.json"
DEMANDS = OUT / "joint_demand_envelope_v1.csv"
GAPS = OUT / "cad_fem_interface_gap_audit_v1.csv"

registry_builder = runpy.run_path(str(SCRIPT))
solver = runpy.run_path(str(SOLVER))


def test_register_has_two_top_joints_two_column_base_joints_and_four_feet():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert len(data["interfaces"]) == 8
    ids = {item["interface_id"] for item in data["interfaces"]}
    assert ids == {
        "TOP_LEFT", "TOP_RIGHT",
        "BASE_COLUMN_LEFT", "BASE_COLUMN_RIGHT",
        "FOOT_FRONT_LEFT", "FOOT_REAR_LEFT",
        "FOOT_FRONT_RIGHT", "FOOT_REAR_RIGHT",
    }


def test_top_joint_overlap_geometry_is_explicit_and_not_a_plate_design():
    geom = registry_builder["cad_geometry"]()
    left = geom["top_joint_overlap"]["left"]
    right = geom["top_joint_overlap"]["right"]
    assert left["overlap_dimensions_mm"] == [60.0, 60.0, 80.0]
    assert right["overlap_dimensions_mm"] == [60.0, 60.0, 80.0]
    assert left["overlap_volume_mm3"] == 288000.0
    assert right["overlap_volume_mm3"] == 288000.0


def test_column_to_base_contact_is_a_50_by_60_mm_bearing_envelope():
    geom = registry_builder["cad_geometry"]()
    for side in ("left", "right"):
        contact = geom["column_to_base_contact"][side]
        assert contact["overlap_dimensions_mm"] == [50.0, 60.0, 0.0]
        assert contact["overlap_volume_mm3"] == 0.0


def test_base_plate_and_crossmember_overlap_is_reported_as_visual_proxy_only():
    geom = registry_builder["cad_geometry"]()
    for side in ("left", "right"):
        overlap = geom["foot_plate_to_base_member_overlap"][side]
        assert overlap["overlap_dimensions_mm"] == [50.0, 590.0, 15.0]
        assert overlap["overlap_volume_mm3"] == 442500.0


def test_base_corner_member_overlap_is_explicit():
    geom = registry_builder["cad_geometry"]()
    for name in ("front_left", "front_right", "rear_left", "rear_right"):
        overlap = geom["base_corner_overlap"][name]
        assert overlap["overlap_dimensions_mm"] == [50.0, 50.0, 50.0]
        assert overlap["overlap_volume_mm3"] == 125000.0


def test_model_to_cad_column_base_and_floor_offsets_are_not_silently_hidden():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    items = {x["interface_id"]: x for x in data["interfaces"]}
    assert items["BASE_COLUMN_LEFT"]["fem_to_physical_contact_vertical_offset_mm"] == 25.0
    assert items["BASE_COLUMN_RIGHT"]["fem_to_physical_contact_vertical_offset_mm"] == 25.0
    for name in ("FOOT_FRONT_LEFT", "FOOT_FRONT_RIGHT", "FOOT_REAR_LEFT", "FOOT_REAR_RIGHT"):
        assert items[name]["fem_support_to_floor_vertical_offset_mm"] == -30.0
        assert items[name]["visual_anchor_marker_fully_inside_base_member_envelope"] is True
        assert items[name]["visual_anchor_marker_overlap_with_base_member"]["overlap_dimensions_mm"] == [20.0, 20.0, 5.0]
        assert items[name]["visual_anchor_marker_overlap_with_base_member"]["overlap_volume_mm3"] == 2000.0


def test_anchor_visual_markers_are_not_confused_with_fem_support_coordinates():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    items = {x["interface_id"]: x for x in data["interfaces"]}
    assert items["FOOT_FRONT_LEFT"]["fem_support_to_visual_marker_offset_mm"] == [0.0, -5.0, -8.0]
    assert items["FOOT_REAR_LEFT"]["fem_support_to_visual_marker_offset_mm"] == [0.0, 5.0, -8.0]
    assert items["FOOT_FRONT_RIGHT"]["fem_support_to_visual_marker_offset_mm"] == [0.0, -5.0, -8.0]
    assert items["FOOT_REAR_RIGHT"]["fem_support_to_visual_marker_offset_mm"] == [0.0, 5.0, -8.0]


def test_top_and_base_member_end_extensions_are_recorded():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    gaps = {x["id"]: x for x in data["key_discrepancies"]}
    assert gaps["COLUMN_TOP_END"]["offset_mm"] == 40.0
    assert gaps["CROSSHEAD_END_EXTENSION"]["extension_each_end_mm"] == 30.0
    assert gaps["BASE_MEMBER_END_EXTENSION"]["cad_base_y_ends_mm"] == [-295.0, 295.0]
    assert gaps["BASE_MEMBER_END_EXTENSION"]["fem_base_y_ends_mm"] == [-270.0, 270.0]


def test_all_connection_capacity_parameters_remain_unselected():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    for interface in data["interfaces"]:
        for value in interface["connection_definition"].values():
            assert value is None or value == "UNSELECTED"
    assert data["decision"] == "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING"


def test_demand_sweep_covers_1458_declared_combinations():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    plan = data["joint_demands"]["case_definition"]
    assert data["joint_demands"]["case_count"] == 1458
    assert len(plan["crosshead_candidates"]) == 3
    assert len(plan["column_candidates"]) == 3
    assert len(plan["base_candidates"]) == 3
    assert plan["eccentricity_x_mm"] == [-120.0, 0.0, 120.0]
    assert plan["eccentricity_y_sensitivity_mm"] == [-50.0, 0.0, 50.0]
    assert plan["load_multipliers"] == [1.0, 1.5, 2.0]


def test_end_demand_csv_contains_each_connected_member_and_each_floor_support():
    with DEMANDS.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 1458 * 14
    ids = {row["interface_id"] for row in rows}
    assert "TOP_LEFT" in ids and "TOP_RIGHT" in ids
    assert "BASE_COLUMN_LEFT" in ids and "BASE_COLUMN_RIGHT" in ids
    assert "FOOT_FRONT_LEFT" in ids and "FOOT_REAR_RIGHT" in ids
    assert {row["member_role"] for row in rows if row["interface_id"] == "TOP_LEFT"} == {"crosshead", "column"}
    assert {row["member_role"] for row in rows if row["interface_id"] == "BASE_COLUMN_LEFT"} == {"column", "base_y"}


def test_joint_demand_maxima_include_the_declared_peak_sensitivity_case():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    for group in (
        data["joint_demands"]["internal_joint_demand_envelopes"],
        data["joint_demands"]["floor_support_demand_envelopes"],
    ):
        for demand in group.values():
            assert demand["critical_force_case"]["load_multiplier"] == 2.0
            assert demand["critical_moment_case"]["load_multiplier"] == 2.0
            assert demand["max_resultant_force_N"] > 0
            assert demand["max_resultant_moment_Nm"] >= 0


def test_connection_action_moments_are_reported_in_nm_not_nmm():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    for demand in data["joint_demands"]["internal_joint_demand_envelopes"].values():
        assert demand["max_resultant_moment_Nm"] < 5000.0
        vector = demand["critical_moment_vector_global"]
        assert len(vector) == 6
        assert all(math.isfinite(float(v)) for v in vector)


def test_internal_joint_member_end_actions_balance_at_top_and_column_base_nodes():
    cross = solver["CROSSHEAD_CANDIDATES"][0]
    column = solver["COLUMN_CANDIDATES"][0]
    base = solver["BASE_CANDIDATES"][1]
    result = solver["solve_space_frame"](
        7063.2, 0.0, "pinned", cross, column, base, eccentricity_y_mm=0.0
    )
    for point in ((-470.0, 0.0, 1100.0), (470.0, 0.0, 1100.0),
                  (-470.0, 0.0, 35.0), (470.0, 0.0, 35.0)):
        total = np.zeros(6)
        count = 0
        for element in result["element_end_actions_global"]:
            if tuple(element["start_node_xyz_mm"]) == point:
                total += element["start_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"]
                count += 1
            if tuple(element["end_node_xyz_mm"]) == point:
                total += element["end_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"]
                count += 1
        assert count in (2, 3)
        assert np.linalg.norm(total[:3]) < 1e-7
        assert np.linalg.norm(total[3:]) < 1e-7


def test_floor_support_member_actions_match_the_solver_reactions():
    cross = solver["CROSSHEAD_CANDIDATES"][0]
    column = solver["COLUMN_CANDIDATES"][0]
    base = solver["BASE_CANDIDATES"][1]
    result = solver["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base)
    for reaction in result["support_reactions"].values():
        point = tuple(reaction["position_mm"])
        member_sum = np.zeros(6)
        for element in result["element_end_actions_global"]:
            if tuple(element["start_node_xyz_mm"]) == point:
                member_sum += element["start_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"]
            if tuple(element["end_node_xyz_mm"]) == point:
                member_sum += element["end_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"]
        expected = np.asarray(reaction["reaction_force_N"] + reaction["reaction_moment_Nm"])
        assert np.allclose(member_sum, expected, atol=1e-7, rtol=0.0)


def test_geometry_gap_audit_csv_lists_all_seven_known_discrepancies():
    with GAPS.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 7
    assert {r["gap_id"] for r in rows} == {
        "BASE_COLUMN_NODE_Z", "FLOOR_SUPPORT_NODE_Z", "ANCHOR_MARKER_Y",
        "COLUMN_TOP_END", "CROSSHEAD_END_EXTENSION", "BASE_MEMBER_END_EXTENSION",
        "ANCHOR_MARKER_INSIDE_BASE_MEMBER",
    }


def test_report_never_claims_connection_or_floor_capacity():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["status"] == "INTERFACE_GEOMETRY_AND_DEMAND_REGISTER_NO_CONNECTION_SIZING"
    missing = " ".join(data["not_defined"]).lower()
    for item in ("weld", "bolt", "anchor", "concrete", "plate thickness"):
        assert item in missing
    assert "no_connection_sizing" in data["status"].lower()



def test_joint_interface_blender_atlas_exports_are_present_and_explicitly_conceptual():
    atlas = ROOT / "cad/assemblies/test-benches/tr24x5_bench_joint_interface_atlas_v1"
    manifest = json.loads((atlas / "tr24x5_bench_joint_interface_atlas_v1.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "INTERFACE_LOCATION_ONLY_NOT_CONNECTION_DETAIL"
    for relative in (
        "tr24x5_bench_joint_interface_atlas_v1.blend",
        "tr24x5_bench_joint_interface_atlas_v1.glb",
        "renders/tr24x5_bench_joint_interface_atlas_v1_front.png",
        "renders/tr24x5_bench_joint_interface_atlas_v1_foot_plan.png",
    ):
        path = atlas / relative
        assert path.is_file(), f"Missing Blender atlas export: {relative}"
        assert path.stat().st_size > 10_000
    assert manifest["not_included"]
