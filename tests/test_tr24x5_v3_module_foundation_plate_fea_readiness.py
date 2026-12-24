import json, runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
AUDIT=runpy.run_path(str(ROOT/'simulation/experiments/mechanical-design/audit_tr24x5_v3_module_foundation_plate_fea_readiness_v1.py'))
TEMPLATE=json.loads((ROOT/'simulation/inputs/mechanical-design/tr24x5_v3_module_foundation_plate_fea_input_template_v1.json').read_text())

def test_plate_readiness_fails_closed_on_unresolved_engineering_inputs():
    result=AUDIT['audit'](TEMPLATE)
    assert result['status']=='BLOCKED_MISSING_INTERFACE_LOAD_AND_ANALYSIS_INPUTS'
    assert result['solver_execution_performed'] is False
    assert result['missing_field_count']==56
    assert result['decision']=='DO_NOT_START_LOCAL_FEA_OR_CLAIM_PLATE_STRENGTH'

def test_known_plate_geometry_matches_v3_manifest_without_inventing_connections():
    manifest=json.loads((ROOT/'cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json').read_text())
    g=manifest['geometry']; t=TEMPLATE['geometry']
    assert t['plate_bounds_xyz_mm']==g['module_foundation_plate_bounds_portal_mm']
    assert t['remaining_local_thickness_mm']==g['module_plate_reducer_relief_portal_mm']['remaining_plate_thickness_mm']==13.9
    assert t['reducer_relief_bounds_xyz_mm']==g['module_plate_reducer_relief_portal_mm']['bounds_xyz_mm']
    assert t['standoff_centres_xyz_mm']==g['module_standoff_centres_portal_mm']
    assert TEMPLATE['connected_components']['reducer_mount']['mounting_topology'] is None

def test_readiness_gate_accepts_complete_fields_only_for_review_not_solver_release():
    import copy
    data=copy.deepcopy(TEMPLATE)
    required=AUDIT['REQUIRED']
    for group,fields in required.items():
        node=data
        for part in group.split('.'):
            node=node[part]
        for field in fields:
            node[field]='SUPPLIED_FOR_TEST_ONLY'
    result=AUDIT['audit'](data)
    assert result['missing_field_count']==0
    assert result['status']=='READY_FOR_INDEPENDENT_MODEL_FORMULATION_REVIEW'
    assert result['decision']=='REVIEW_MODEL_FORMULATION_AND_BOUNDARY_CONDITIONS_BEFORE_SOLVER_RUN'
    assert result['solver_execution_performed'] is False


def test_foundation_plate_gate_requires_real_base_frame_and_floor_interfaces():
    required=AUDIT['REQUIRED']
    fields=required['connected_components.portal_base_frame']
    assert len(fields)==5
    assert 'member_section_and_material_register' in fields
    assert 'rail_to_transverse_joint_definition_reference' in fields
    assert 'transverse_to_upright_joint_definition_reference' in fields
    assert 'base_foot_interface_definition_reference' in fields
    assert 'physical_floor_slab_anchor_and_support_load_path_reference' in fields

def test_base_frame_inputs_missing_prevent_readiness_even_when_other_fields_are_filled():
    import copy
    data=copy.deepcopy(TEMPLATE)
    for group,fields in AUDIT['REQUIRED'].items():
        if group=='connected_components.portal_base_frame':
            continue
        node=data
        for part in group.split('.'):
            node=node[part]
        for field in fields:
            node[field]='SUPPLIED_FOR_TEST_ONLY'
    result=AUDIT['audit'](data)
    assert result['status']=='BLOCKED_MISSING_INTERFACE_LOAD_AND_ANALYSIS_INPUTS'
    assert result['missing_field_count']==5
    assert all(item.startswith('connected_components.portal_base_frame.') for item in result['missing_fields'])
    assert result['solver_execution_performed'] is False
