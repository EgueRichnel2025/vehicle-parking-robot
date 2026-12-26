import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5_validation.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v5.blend'
RENDER=ROOT/'assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5/beam_root_fastener_interface.png'
def test_v5_artifacts_and_module_relocation_are_recorded():
    b=json.loads(BUILD.read_text());d=json.loads(VALIDATION.read_text())
    assert SCENE.is_file() and RENDER.is_file()
    assert b['design_scenario']['front_sx_plus_pivot_relocation_world_x_mm']==100.0
    assert [m['pivot_x_mm'] for m in b['system']['modules'] if m['robot']=='Front' and m['sx']==1]==[-1468.0,-1468.0]
    assert d['inventory']['total_topology_meshes']==112
    assert d['dynamic_summary']['sampled_frames']==181
def test_all_geometry_screens_pass_with_positive_clearance():
    d=json.loads(VALIDATION.read_text())
    assert d['all_checks_passed'] is True
    assert all(d['checks'].values())
    assert d['dynamic_summary']['drive_aabb_collision_pairs_all_frames']==0
    assert d['dynamic_summary']['underbody_precise_or_proxy_collision_pairs_all_frames']==0
    assert d['dynamic_summary']['minimum_drive_aabb_gap_mm']>=2.4
    assert d['dynamic_summary']['minimum_underbody_precise_or_proxy_gap_mm']>=4.5
    assert len(d['interface_pair_checks'])==120
    assert all(x['clear'] for x in d['interface_pair_checks'])
def test_no_structural_or_manufacturing_authorization():
    b=json.loads(BUILD.read_text())
    assert all(v is False for v in b['authorizations'].values())
