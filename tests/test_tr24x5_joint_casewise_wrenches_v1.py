# SPDX-License-Identifier: Apache-2.0
"""Tests for concurrent case-by-case TR24x5 joint wrench export."""
from __future__ import annotations
import csv, json, math
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"simulation/results/tr24x5_joint_casewise_wrenches_v1"
REPORT=OUT/"tr24x5_joint_casewise_wrenches_v1.json"
CSV_PATH=OUT/"tr24x5_joint_casewise_wrenches_v1.csv"
TEMPLATE=ROOT/"simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json"

def summary(): return json.loads(REPORT.read_text(encoding="utf-8"))
def rows():
    with CSV_PATH.open(newline="",encoding="utf-8") as f: return list(csv.DictReader(f))

def test_export_has_all_1458_cases_eight_interfaces_and_expected_rows():
    d=summary()
    assert d["source_cases"]["case_count"]==1458
    assert d["row_count"]==20412
    assert d["interface_count"]==8
    assert d["source_cases"]["base_force_N"]>7000
    assert d["outputs"]["summary_json"]=="simulation/results/tr24x5_joint_casewise_wrenches_v1/tr24x5_joint_casewise_wrenches_v1.json"
    assert len(rows())==20412

def test_casewise_internal_wrench_equilibrium_closes_at_common_reference_nodes():
    q=summary()["equilibrium_verification"]
    assert q["passed"] is True
    assert q["maximum_force_residual_N"]<1e-5
    assert q["maximum_moment_residual_Nmm"]<1e-3

def test_every_internal_case_has_all_member_end_actions():
    grouped=defaultdict(list)
    for r in rows():
        if r["interface_id"].startswith(("TOP_","BASE_COLUMN_")):
            grouped[(r["case_index"],r["interface_id"])].append(r)
    assert len(grouped)==4*1458
    for (case_id,interface_id),group in grouped.items():
        assert len(group)==(2 if interface_id.startswith("TOP_") else 3)
        assert all(r["action_source"]=="ELEMENT_END_ACTION_GLOBAL" for r in group)

def test_support_rows_are_floor_reactions_without_fake_physical_member_ends():
    support=[r for r in rows() if r["interface_id"].startswith("FOOT_")]
    assert len(support)==4*1458
    assert all(r["action_source"]=="FLOOR_SUPPORT_REACTION_GLOBAL" for r in support)
    assert all(r["physical_end_x_mm"]=="" and r["physical_end_Mx_Nmm"]=="" for r in support)

def test_moment_units_are_normalized_to_n_mm():
    d=summary()
    assert d["units"]["moment"]=="N.mm"
    member=next(r for r in rows() if r["action_source"]=="ELEMENT_END_ACTION_GLOBAL")
    # The physical and reference values can differ because of rigid-arm transport;
    # both must remain finite and are expressed in N.mm.
    for field in ("reference_Mx_Nmm","reference_My_Nmm","reference_Mz_Nmm",
                  "physical_end_Mx_Nmm","physical_end_My_Nmm","physical_end_Mz_Nmm"):
        assert math.isfinite(float(member[field]))

def test_each_row_contains_concurrent_force_and_moment_at_same_reference():
    r=next(r for r in rows() if r["action_source"]=="ELEMENT_END_ACTION_GLOBAL")
    assert all(r[k] not in ("",None) for k in (
        "case_index","interface_id","reference_x_mm","reference_y_mm","reference_z_mm",
        "reference_Fx_N","reference_Fy_N","reference_Fz_N",
        "reference_Mx_Nmm","reference_My_Nmm","reference_Mz_Nmm"))

def test_critical_force_and_moment_summaries_keep_the_co_occurring_other_vector():
    d=summary()
    for interface in d["interfaces"].values():
        for channel in interface["channels"].values():
            for key in ("maximum_force_case_with_concurrent_moment","maximum_moment_case_with_concurrent_force"):
                critical=channel[key]
                assert len(critical["force_vector_N"])==3
                assert len(critical["moment_vector_Nmm"])==3
                assert critical["warning"].startswith("Force and moment vectors in this record are concurrent")

def test_sensitivity_multipliers_are_not_labelled_as_code_load_factors():
    d=summary()
    assert d["source_cases"]["load_sensitivity_multipliers"]==[1.0,1.5,2.0]
    assert "not code load factors" in d["warning"]
    assert d["decision"].endswith("NO_STRUCTURAL_RELEASE")

def test_input_template_references_casewise_vectors_and_preserves_code_combo_blocker():
    d=json.loads(TEMPLATE.read_text(encoding="utf-8"))["load_cases"]
    assert d["source_register_and_case_ids"]["case_count"]==1458
    assert d["physical_interface_force_vectors_N"]["record_key"]==["case_index","interface_id","member_role","member_end"]
    assert d["physical_interface_moment_vectors_Nmm"]["concurrency_rule"].startswith("Use force and moment vectors from the same CSV row")
    assert d["sign_convention_and_coordinate_system"]["coordinate_system"].startswith("Global Cartesian")
    assert d["load_combinations_and_factors"] is None

def test_rigid_offset_transport_is_verified_for_every_physical_member_end():
    d=summary()["rigid_offset_transport_verification"]
    assert d["passed"] is True
    assert d["maximum_position_offset_residual_mm"]<=1e-8
    assert d["maximum_force_transport_residual_N"]<=1e-8
    assert d["maximum_moment_transport_residual_Nmm"]<=1e-6

def test_moment_transport_matches_r_cross_f_for_all_member_end_rows():
    for r in rows():
        if r["action_source"]!="ELEMENT_END_ACTION_GLOBAL":
            continue
        off=[float(r[f"rigid_offset_{a}_mm"]) for a in "xyz"]
        f=[float(r[f"physical_end_F{a}_N"]) for a in "xyz"]
        mp=[float(r[f"physical_end_M{a}_Nmm"]) for a in "xyz"]
        mr=[float(r[f"reference_M{a}_Nmm"]) for a in "xyz"]
        rx,ry,rz=off; fx,fy,fz=f
        cross=[ry*fz-rz*fy,rz*fx-rx*fz,rx*fy-ry*fx]
        assert max(abs(mr[i]-mp[i]-cross[i]) for i in range(3))<1e-6
