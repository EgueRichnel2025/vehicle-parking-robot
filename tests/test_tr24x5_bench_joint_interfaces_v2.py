# SPDX-License-Identifier: Apache-2.0
"""Tests for the V2 rigid-offset joint register and physical/reference actions."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REGISTER_SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_bench_joint_interface_register_v2.py"
SOLVER_SCRIPT = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py"
OUT = ROOT / "simulation/results/tr24x5_bench_joint_interfaces_v2"
REPORT = OUT / "tr24x5_bench_joint_interface_register_v2.json"
DEMANDS = OUT / "joint_demand_envelope_v2.csv"
GAPS = OUT / "cad_fem_interface_gap_audit_v2.csv"
registry_builder = runpy.run_path(str(REGISTER_SCRIPT))
solver = runpy.run_path(str(SOLVER_SCRIPT))


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def force_moment_to_n_nmm(values):
    return np.asarray(values[:3] + [v * 1000.0 for v in values[3:]], dtype=float)


def test_register_contains_eight_structural_interfaces_and_only_those_eight():
    data = load_report()
    assert len(data["interfaces"]) == 8
    assert {x["interface_id"] for x in data["interfaces"]} == {
        "TOP_LEFT", "TOP_RIGHT",
        "BASE_COLUMN_LEFT", "BASE_COLUMN_RIGHT",
        "FOOT_FRONT_LEFT", "FOOT_FRONT_RIGHT",
        "FOOT_REAR_LEFT", "FOOT_REAR_RIGHT",
    }


def test_five_rigid_offset_families_are_recorded_in_register():
    data = load_report()
    assert len(data["rigid_offsets_applied"]) == 5
    offsets = {x["interface"]: x["offsets_mm"] for x in data["rigid_offsets_applied"]}
    assert offsets["floor_support_to_base_x_end"] == [[-30.0, 0.0, 30.0], [30.0, 0.0, 30.0]]
    assert offsets["floor_support_to_base_y_end"] == [[0.0, -25.0, 30.0], [0.0, 25.0, 30.0]]
    assert offsets["base_member_to_column_base"] == [0.0, 0.0, -25.0]
    assert offsets["column_top"] == [0.0, 0.0, 40.0]
    assert offsets["crosshead_ends"] == [[-30.0, 0.0, 0.0], [30.0, 0.0, 0.0]]


def test_column_base_reference_nodes_are_on_the_physical_contact_plane():
    data = load_report()
    items = {x["interface_id"]: x for x in data["interfaces"]}
    for name, x in (("BASE_COLUMN_LEFT", -470.0), ("BASE_COLUMN_RIGHT", 470.0)):
        item = items[name]
        assert item["fem_node_xyz_mm"] == [x, 0.0, 60.0]
        assert item["physical_contact_plane_z_mm"] == 60.0
        assert item["fem_to_physical_contact_vertical_offset_mm"] == 0.0
        assert item["base_member_physical_centreline_z_mm"] == 35.0
        assert item["base_member_endpoint_rigid_offset_to_reference_mm"] == [0.0, 0.0, -25.0]


def test_floor_reference_nodes_coincide_with_the_foot_plate_bottom_plane():
    data = load_report()
    feet = [x for x in data["interfaces"] if x["interface_id"].startswith("FOOT_")]
    assert len(feet) == 4
    for item in feet:
        assert item["fem_support_node_xyz_mm"][2] == 5.0
        assert item["physical_foot_plate_bottom_z_mm"] == 5.0
        assert item["fem_support_to_floor_vertical_offset_mm"] == 0.0
        assert item["base_member_physical_centreline_z_mm"] == 35.0
        assert item["base_member_endpoint_rigid_offset_from_floor_reference_mm"] == [0.0, 0.0, 30.0]


def test_visual_anchor_markers_remain_distinct_from_floor_support_nodes():
    data = load_report()
    feet = [x for x in data["interfaces"] if x["interface_id"].startswith("FOOT_")]
    for item in feet:
        delta_y = item["fem_support_to_visual_marker_offset_mm"][1]
        assert abs(delta_y) == 5.0
        assert item["fem_support_to_visual_marker_offset_mm"][2] == 22.0
        assert item["visual_anchor_marker_fully_inside_base_member_envelope"] is True
        assert item["visual_anchor_marker_overlap_with_base_member"]["overlap_dimensions_mm"] == [20.0, 20.0, 5.0]
        assert item["visual_anchor_marker_overlap_with_base_member"]["overlap_volume_mm3"] == 2000.0


def test_only_genuinely_unresolved_geometry_items_remain_in_gap_audit():
    data = load_report()
    gap_ids = {x["id"] for x in data["key_discrepancies"]}
    assert gap_ids == {
        "ANCHOR_MARKER_Y",
        "ANCHOR_MARKER_INSIDE_BASE_MEMBER",
        "CROSSHEAD_CANDIDATE_SECTION_ENVELOPE",
        "COLUMN_CANDIDATE_SECTION_ENVELOPE",
        "BASE_CANDIDATE_SECTION_ENVELOPE",
    }
    assert len(gap_ids) == 5


def test_candidate_profile_envelope_mismatches_are_flagged_without_selecting_profiles():
    data = load_report()
    gaps = {x["id"]: x for x in data["key_discrepancies"]}
    assert gaps["CROSSHEAD_CANDIDATE_SECTION_ENVELOPE"]["cad_visual_envelope_mm"] == [80.0, 60.0]
    assert gaps["COLUMN_CANDIDATE_SECTION_ENVELOPE"]["cad_visual_envelope_mm"] == [60.0, 60.0]
    assert gaps["BASE_CANDIDATE_SECTION_ENVELOPE"]["cad_visual_envelope_mm"] == [50.0, 50.0]
    for item in data["interfaces"]:
        for value in item["connection_definition"].values():
            assert value is None or value == "UNSELECTED"


def test_demand_sweep_has_1458_cases_and_20412_detail_rows():
    data = load_report()
    assert data["joint_demands"]["case_count"] == 1458
    with DEMANDS.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 20412
    assert len(rows) == 1458 * 14


def test_detail_csv_retains_both_reference_and_physical_member_end_actions():
    with DEMANDS.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    sample = next(row for row in rows if row["interface_id"] == "BASE_COLUMN_LEFT" and row["member_role"] == "base_y")
    assert sample["reference_node_action_basis"] == "reference_node_wrench"
    assert sample["physical_end_z_mm"] == "35.0"
    assert sample["rigid_offset_z_mm"] == "-25.0"
    for field in ("Fx_N", "Mx_Nm", "physical_Fx_N", "physical_Mx_Nm"):
        assert field in sample
    assert sample["physical_resultant_moment_Nm"] != sample["resultant_moment_Nm"]


def test_base_and_column_end_roles_are_all_present_at_lower_joint():
    with DEMANDS.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    roles = {
        row["member_role"]
        for row in rows
        if row["interface_id"] == "BASE_COLUMN_LEFT"
    }
    assert roles == {"column", "base_y"}


def test_top_joint_demand_has_column_and_crosshead_end_actions():
    with DEMANDS.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    roles = {
        row["member_role"]
        for row in rows
        if row["interface_id"] == "TOP_LEFT"
    }
    assert roles == {"column", "crosshead"}


def test_reference_and_physical_wrenches_obey_the_offset_transform_in_detail_csv():
    with DEMANDS.open(encoding="utf-8", newline="") as stream:
        row = next(
            row for row in csv.DictReader(stream)
            if row["interface_id"] == "BASE_COLUMN_LEFT" and row["member_role"] == "base_y"
        )
    offset = [float(row[f"rigid_offset_{axis}_mm"]) for axis in ("x", "y", "z")]
    physical = [float(row[f"physical_{name}"]) for name in ("Fx_N", "Fy_N", "Fz_N", "Mx_Nm", "My_Nm", "Mz_Nm")]
    expected_ref = solver["rigid_offset_kinematic_transform"](offset).T @ force_moment_to_n_nmm(physical)
    actual_ref = force_moment_to_n_nmm([float(row[name]) for name in ("Fx_N", "Fy_N", "Fz_N", "Mx_Nm", "My_Nm", "Mz_Nm")])
    assert np.allclose(expected_ref, actual_ref, atol=1e-7, rtol=1e-10)


def test_floor_rows_are_reactions_at_the_actual_floor_reference_nodes():
    with DEMANDS.open(encoding="utf-8", newline="") as stream:
        row = next(row for row in csv.DictReader(stream) if row["interface_id"] == "FOOT_FRONT_LEFT")
    assert row["reference_node_action_basis"] == "floor_support_reaction"
    assert row["physical_end_z_mm"] == ""
    assert row["physical_Fz_N"] == ""
    assert row["physical_resultant_moment_Nm"] == ""


def test_new_joint_and_floor_demand_envelopes_are_nonzero_and_keep_case_metadata():
    data = load_report()
    for group in (
        data["joint_demands"]["internal_joint_demand_envelopes"],
        data["joint_demands"]["floor_support_demand_envelopes"],
    ):
        for item in group.values():
            assert item["max_resultant_force_N"] > 0.0
            assert item["max_resultant_moment_Nm"] >= 0.0
            assert item["critical_force_case"]["load_multiplier"] == 2.0
            assert item["critical_moment_case"]["load_multiplier"] == 2.0


def test_full_register_still_withholds_connection_dimensions_and_fabrication_release():
    data = load_report()
    assert data["status"] == "INTERFACE_GEOMETRY_AND_DEMAND_REGISTER_WITH_RIGID_OFFSETS_NO_CONNECTION_SIZING"
    assert data["decision"] == "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING"
    missing = " ".join(data["not_defined"]).lower()
    for term in ("plate thickness", "gusset", "weld", "bolt", "anchor", "concrete"):
        assert term in missing


def test_gap_csv_contains_exactly_the_five_open_geometry_items():
    with GAPS.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5
    assert {row["gap_id"] for row in rows} == {
        "ANCHOR_MARKER_Y",
        "ANCHOR_MARKER_INSIDE_BASE_MEMBER",
        "CROSSHEAD_CANDIDATE_SECTION_ENVELOPE",
        "COLUMN_CANDIDATE_SECTION_ENVELOPE",
        "BASE_CANDIDATE_SECTION_ENVELOPE",
    }
