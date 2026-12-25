import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3_validation.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v3.blend'
RENDER=ROOT/'assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3/beam_root_fastener_interface.png'
def test_v3_artifacts_and_coaxial_spindle_clearance_are_recorded():
    b=json.loads(BUILD.read_text());d=json.loads(VALIDATION.read_text())
    assert SCENE.is_file() and RENDER.is_file()
    assert b['design_scenario']['spindle_clearance_bore_diameter_mm']==10.4
    assert b['design_scenario']['spindle_radial_clearance_mm']==0.2
    assert d['inventory']['total_topology_meshes']==112
    assert d['dynamic_summary']['sampled_frames']==181
    assert not any(not x['clear'] for x in d['interface_pair_checks'] if 'spindle' in x['interface'])
def test_root_interface_and_mecanum_sweep_pass_but_underbody_guard_stays_blocked():
    d=json.loads(VALIDATION.read_text());c=d['checks']
    assert all(v for k,v in c.items() if 'underbody' not in k)
    assert d['dynamic_summary']['drive_aabb_collision_pairs_all_frames']==0
    assert d['dynamic_summary']['underbody_precise_or_proxy_collision_pairs_all_frames']==666
    assert d['dynamic_summary']['underbody_collision_pairs_by_obstacle']=={'front_engine_sump_guard':666}
    assert d['dynamic_summary']['worst_underbody_pair']['gap_mm'] < -5.0
    assert d['status']=='BEAM_ROOT_INTERFACE_SCREEN_BLOCKED'
def test_no_structural_or_manufacturing_authorization():
    b=json.loads(BUILD.read_text())
    assert all(v is False for v in b['authorizations'].values())
