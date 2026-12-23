import json, runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
AUDIT=runpy.run_path(str(ROOT/'simulation/experiments/mechanical-design/audit_tr24x5_v3_module_foundation_plate_fea_readiness_v1.py'))
TEMPLATE=json.loads((ROOT/'simulation/inputs/mechanical-design/tr24x5_v3_module_foundation_plate_fea_input_template_v1.json').read_text())

def test_plate_readiness_fails_closed_on_unresolved_engineering_inputs():
    result=AUDIT['audit'](TEMPLATE)
    assert result['status']=='BLOCKED_MISSING_INTERFACE_LOAD_AND_ANALYSIS_INPUTS'
    assert result['solver_execution_performed'] is False
    assert result['missing_field_count']==51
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
