import json, runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
AUDIT=runpy.run_path(str(ROOT/'simulation/experiments/mechanical-design/audit_tr24x5_v3_module_foundation_plate_fea_readiness_v1.py'))
TEMPLATE=json.loads((ROOT/'simulation/inputs/mechanical-design/tr24x5_v3_module_foundation_plate_fea_input_template_v1.json').read_text())

def test_plate_readiness_fails_closed_on_unresolved_engineering_inputs():
    result=AUDIT['audit'](TEMPLATE)
    assert result['status']=='BLOCKED_MISSING_INTERFACE_LOAD_AND_ANALYSIS_INPUTS'
    assert result['solver_execution_performed'] is False
    assert result['missing_field_count']==57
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
    assert len(fields)==6
    assert 'member_section_and_material_register' in fields
    assert 'rail_to_transverse_joint_definition_reference' in fields
    assert 'transverse_to_upright_joint_definition_reference' in fields
    assert 'upper_crosshead_to_upright_joint_definition_reference' in fields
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
    assert result['missing_field_count']==6
    assert all(item.startswith('connected_components.portal_base_frame.') for item in result['missing_fields'])
    assert result['solver_execution_performed'] is False


def test_readiness_report_exposes_base_frame_proxy_interference_and_floor_gap():
    register=json.loads((ROOT/'simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json').read_text())
    result=AUDIT['audit'](TEMPLATE, register)
    geometry=result['known_geometry']['base_frame_support_path']
    assert geometry['bearing_foot_count']==9
    assert geometry['minimum_bearing_foot_to_reducer_relief_planar_clearance_mm']==15.0
    assert geometry['minimum_bearing_foot_to_plate_outer_edge_clearance_mm']==42.0
    assert geometry['rail_to_transverse_proxy_overlap_count']==4
    assert geometry['transverse_to_upright_geometric_contact_count']==2
    assert geometry['base_foot_interface_definition_slot_count']==2
    assert geometry['base_foot_proxy_interference_count']==6
    assert geometry['base_foot_proxy_interference_member_groups']=={'longitudinal_base':4,'transverse_base':2}
    assert geometry['base_foot_proxy_interference_dimensions_xyz_mm']==[[80.0,680.0,15.0],[80.0,680.0,15.0],[110.0,80.0,15.0],[110.0,80.0,15.0],[110.0,80.0,15.0],[110.0,80.0,15.0]]
    assert geometry['studio_floor_gap_to_base_foot_proxy_mm']==11.0
    assert geometry['anchor_marker_count']==4
    assert geometry['anchor_markers_embedded_inside_transverse_proxy'] is True
    assert geometry['interpretation']=='CAD_PROXY_GEOMETRY_ONLY_NOT_A_PHYSICAL_SUPPORT_OR_ANCHOR_MODEL'
    assert result['status']=='BLOCKED_MISSING_INTERFACE_LOAD_AND_ANALYSIS_INPUTS'


def test_top_crosshead_joint_missing_blocks_plate_readiness():
    import copy
    data=copy.deepcopy(TEMPLATE)
    for group,fields in AUDIT['REQUIRED'].items():
        node=data
        for part in group.split('.'):
            node=node[part]
        for field in fields:
            node[field]='SUPPLIED_FOR_TEST_ONLY'
    data['connected_components']['portal_base_frame']['upper_crosshead_to_upright_joint_definition_reference']=None
    result=AUDIT['audit'](data)
    assert result['missing_field_count']==1
    assert result['missing_fields']==['connected_components.portal_base_frame.upper_crosshead_to_upright_joint_definition_reference']
    assert result['status']=='BLOCKED_MISSING_INTERFACE_LOAD_AND_ANALYSIS_INPUTS'

def test_readiness_geometry_summary_includes_upper_crosshead_joint_proxies():
    register=json.loads((ROOT/'simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json').read_text())
    geometry=AUDIT['geometry_summary'](register)
    assert geometry['upper_crosshead_to_upright_proxy_overlap_count']==2
    assert geometry['upper_crosshead_to_upright_proxy_overlap_dimensions_xyz_mm']==[[60.0,60.0,80.0],[60.0,60.0,80.0]]


def test_readiness_report_separates_interface_geometry_from_structural_joint_definition():
    register=json.loads((ROOT/'simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json').read_text())
    summary=AUDIT['interface_definition_summary'](register)
    assert summary['bearing_foot_to_plate']=={'interface_count':9,'connection_method_missing_count':9}
    assert summary['standoff_to_plate_and_frame']=={'interface_count':8,'connection_method_missing_count':8}
    assert summary['longitudinal_to_transverse_base']=={'interface_count':4,'connection_method_missing_count':4}
    assert summary['base_transverse_to_upright']=={'interface_count':2,'connection_method_missing_count':2}
    assert summary['upper_crosshead_to_upright']=={'interface_count':2,'connection_method_missing_count':2}
    assert summary['base_foot_to_frame']=={'interface_count':2,'connection_method_missing_count':2,'proxy_interaction_count':6,'structural_joint_design_count':0}
    assert summary['foundation_anchor_marker_references']=={'visual_marker_count':4,'actual_anchor_definitions_present_count':0}
    assert summary['member_section_register']=={'proxy_member_count':9,'selected_structural_section_count':0}
    assert summary['status']=='GEOMETRY_REGISTERED_STRUCTURAL_CONNECTION_DEFINITIONS_MISSING'
