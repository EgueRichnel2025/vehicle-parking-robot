import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v2.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v2_validation.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_m5_crush_sleeve_study_v2.blend'
RENDER=ROOT/'assets/renders/compact_v2_distal_reeving_m5_crush_sleeve_study_v2/m5_internal_crush_sleeves.png'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def test_v2_bore_is_58mm_and_outer_package_remains_8mm():
 g=read(BUILD)['geometry_mm'];assert g['outer_diameter']==8.0
 assert g['inner_diameter']==5.8 and abs(g['radial_wall_thickness']-1.1)<1e-9
 assert abs(g['radial_clearance_between_sleeve_id_and_m5_shank_mm']-0.4)<1e-9
def test_v2_retains_four_existing_m5_positions_and_proxy_gap():
 g=read(BUILD)['geometry_mm'];assert len(g['centres_root_local_mm'])==4
 assert {(x,y) for x,y,z in g['centres_root_local_mm']}=={(7.0,-15.0),(7.0,15.0),(31.0,-15.0),(31.0,15.0)}
 assert abs(g['sleeve_length']-12.064)<1e-9
 assert g['minimum_radial_clearance_to_inner_side_web_mm']>1.0
def test_independent_v2_reopen_validation_passes():
 d=read(VALIDATION);assert d['status']=='M5_CRUSH_SLEEVE_SCENE_REOPENED_GEOMETRY_CHECKED_STUDY_ONLY'
 assert all(d['checks'].values()) and d['all_checks_passed'] is True
 assert d['authorizations']['manufacturing_release_authorized'] is False
def test_v2_scene_and_render_are_persisted():
 assert SCENE.is_file() and SCENE.stat().st_size>5_000_000
 assert RENDER.is_file() and RENDER.stat().st_size>100_000
def test_v2_stays_study_only():
 d=read(BUILD);assert all(v is False for v in d['authorizations'].values())
