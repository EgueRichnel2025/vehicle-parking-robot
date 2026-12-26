import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_root_clamp_vehicle_clearance_v1.json'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1.json'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def test_revised_clamp_clears_vehicle_proxy_families_over_full_sample_sweep():
    result=read(REPORT)
    assert result['status']=='ROOT_CLAMP_VEHICLE_PROXY_CLEARANCE_SCREEN_PASSED_STUDY_ONLY'
    clearance=result['clearance_results']
    assert clearance['drive_collision_pairs']==0
    assert clearance['rail_collision_pairs']==0
    assert clearance['underbody_collision_pairs']==0
    assert clearance['minimum_drive_aabb_gap_mm']>=2.5
    assert clearance['minimum_rail_aabb_gap_mm']>=2.5
    assert clearance['minimum_underbody_proxy_gap_mm']>=2.5
    assert result['inventory']['generated_root_clamp_meshes']==20
    assert result['inventory']['sampled_frames']>=20


def test_proxy_clearance_report_is_bound_to_the_current_clamp_scene():
    result=read(REPORT)
    build=read(BUILD)
    assert result['source_scene_sha256']==build['output_scene_sha256']
    assert all(value is False for value in result['authorizations'].values())
    limitations=' '.join(result['limitations']).lower()
    assert 'proxy vehicle geometry' in limitations
    assert 'dynamic yaw-angle sweep' in limitations
