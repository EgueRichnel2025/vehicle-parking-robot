# SPDX-License-Identifier: Apache-2.0
"""Checks topology alternatives and process-aware local FEA preflight."""
from __future__ import annotations
import json, importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ATLAS=ROOT/"cad/assemblies/test-benches/tr24x5_connection_architecture_study_v1"
MANIFEST=ATLAS/"tr24x5_connection_architecture_study_v1.json"
TEMPLATE=ROOT/"simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json"
VALIDATOR=ROOT/"simulation/experiments/mechanical-design/audit_tr24x5_connection_local_fea_readiness_v1.py"

def load_module():
    spec=importlib.util.spec_from_file_location("tr24x5_fea_readiness",VALIDATOR)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module

def make_complete_input():
    module=load_module(); data=json.loads(TEMPLATE.read_text(encoding="utf-8"))
    for group,fields in module.STATIC_REQUIRED.items():
        node=data
        for part in group.split("."): node=node[part]
        for field in fields: node[field]="TEST_VALUE_ONLY"
    data["top_joint"].update({"selected_topology":"external_side_plates","connection_process":"welded","plate_thickness_mm":8,"weld_specification_and_size":"WELD TEST ONLY"})
    data["base_column_joint"].update({"selected_topology":"seat_saddle","connection_process":"bolted","seat_thickness_mm":8,"bolt_specification_and_grade":"BOLT TEST ONLY","bolt_coordinates_mm":[[0,0]],"bolt_preload_and_hole_type":"TEST ONLY"})
    data["floor_support"].update({"selected_topology":"shear_key_assisted","shear_key_geometry_reference":"TEST ONLY","shear_key_dimensions_mm":[1,1,1]})
    return data

def test_manifest_has_nine_topology_options_and_none_selected():
    d=json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert len(d["alternatives"])==9
    assert {x["interface"] for x in d["alternatives"]}=={"TOP_FRAME_JOINT","BASE_COLUMN_JOINT","FLOOR_SUPPORT"}
    assert d["selection_status"]=="ALL_UNSELECTED"
    assert d["decision"]=="DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_ATLAS"

def test_every_topology_option_contains_benefits_and_failure_modes_to_check():
    for item in json.loads(MANIFEST.read_text(encoding="utf-8"))["alternatives"]:
        assert item["potential_benefits"] and item["risks_and_checks"] and item["principle"]

def test_screening_demands_reference_rigid_offset_register_and_not_capacity():
    d=json.loads(MANIFEST.read_text(encoding="utf-8"))
    demands=d["screening_demands_at_reference_nodes_not_connector_capacities"]
    assert demands["TOP_FRAME_JOINT"]["max_resultant_force_N"]>9000
    assert demands["BASE_COLUMN_JOINT"]["max_resultant_force_N"]>13000
    assert demands["FLOOR_SUPPORT"]["max_resultant_force_N"]>13000
    assert all(x["max_force_and_moment_may_be_from_different_cases"] for x in demands.values())

def test_atlas_does_not_define_fabricated_hardware_or_dimensions():
    excluded=" ".join(json.loads(MANIFEST.read_text(encoding="utf-8"))["not_included"]).lower()
    for term in ("plate thicknesses","gusset dimensions","weld beads","bolt holes","anchor holes","materials and grades"):
        assert term in excluded

def test_atlas_exports_exist():
    d=json.loads(MANIFEST.read_text(encoding="utf-8"))
    for key in ("blend","glb","render"):
        p=ROOT/d["exports"][key]; assert p.is_file() and p.stat().st_size>10000

def test_blank_input_template_blocks_local_fea():
    result=load_module().audit(json.loads(TEMPLATE.read_text(encoding="utf-8")))
    assert result["status"]=="BLOCKED_MISSING_ENGINEERING_INPUTS"
    assert result["solver_execution_performed"] is False
    assert result["decision"]=="LOCAL_FEA_MUST_NOT_START"
    assert result["missing_field_count"]>70

def test_complete_input_only_unlocks_independent_model_review():
    result=load_module().audit(make_complete_input())
    assert result["status"]=="READY_FOR_INDEPENDENT_MODEL_REVIEW"
    assert result["missing_field_count"]==0 and result["solver_execution_performed"] is False
    assert result["decision"]=="REVIEW_MODEL_FORMULATION_AND_BOUNDARY_CONDITIONS_BEFORE_SOLVER_RUN"

def test_welded_joint_does_not_require_irrelevant_bolt_fields():
    data=make_complete_input(); data["top_joint"]["bolt_specification_and_grade"]=None
    data["top_joint"]["bolt_coordinates_mm"]=None; data["top_joint"]["bolt_preload_and_hole_type"]=None
    result=load_module().audit(data)
    assert not any(x.startswith("top_joint.bolt_") for x in result["missing_fields"])

def test_bolted_joint_does_not_require_irrelevant_weld_fields():
    data=make_complete_input(); data["base_column_joint"]["weld_specification_and_size"]=None
    result=load_module().audit(data)
    assert "base_column_joint.weld_specification_and_size" not in result["missing_fields"]

def test_hybrid_joint_requires_both_weld_and_bolt_details():
    data=make_complete_input(); data["top_joint"]["connection_process"]="hybrid"
    data["top_joint"]["bolt_specification_and_grade"]=None
    result=load_module().audit(data)
    assert "top_joint.bolt_specification_and_grade" in result["missing_fields"]

def test_selected_floor_shear_key_requires_geometry_and_dimensions():
    data=make_complete_input(); data["floor_support"]["shear_key_dimensions_mm"]=None
    result=load_module().audit(data)
    assert "floor_support.shear_key_dimensions_mm" in result["missing_fields"]

def test_zero_is_a_valid_numeric_value_for_presence_check():
    module=load_module()
    assert module.is_missing(0) is False and module.is_missing(0.0) is False
    assert module.is_missing(None) is True and module.is_missing("") is True

def test_generated_readiness_report_is_blocked_and_records_no_solver_run():
    report=ROOT/"simulation/results/tr24x5_connection_local_fea_readiness_v1/tr24x5_connection_local_fea_readiness_v1.json"
    data=json.loads(report.read_text(encoding="utf-8"))
    assert data["status"]=="BLOCKED_MISSING_ENGINEERING_INPUTS"
    assert data["solver_execution_performed"] is False
    assert data["decision"]=="LOCAL_FEA_MUST_NOT_START"
