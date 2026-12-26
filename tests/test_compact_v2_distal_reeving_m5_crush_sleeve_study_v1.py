import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v1.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v1_validation.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_m5_crush_sleeve_study_v1.blend'
RENDER=ROOT/'assets/renders/compact_v2_distal_reeving_m5_crush_sleeve_study_v1/m5_internal_crush_sleeves.png'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def test_four_crush_sleeves_match_m5_hole_pattern_and_proxy_gap():
 d=read(BUILD);g=d['geometry_mm']
 assert d['status']=='FOUR_M5_CRUSH_SLEEVE_PACKAGING_GEOMETRY_BUILT_STUDY_ONLY'
 assert len(g['centres_root_local_mm'])==4
 assert {(x,y) for x,y,z in g['centres_root_local_mm']}=={(7.0,-15.0),(7.0,15.0),(31.0,-15.0),(31.0,15.0)}
 assert abs(g['sleeve_length']-12.064)<1e-9
 assert abs(g['outer_diameter']-8.0)<1e-9 and abs(g['inner_diameter']-5.5)<1e-9
def test_sleeves_clear_bolts_and_inner_side_webs():
 g=read(BUILD)['geometry_mm']
 assert abs(g['radial_clearance_between_sleeve_id_and_m5_shank_mm']-0.25)<1e-9
 assert g['minimum_radial_clearance_to_inner_side_web_mm']>1.0
 assert g['annular_end_contact_area_mm2']>25.0
def test_independent_scene_reopen_validation_passes_every_check():
 d=read(VALIDATION);assert d['status']=='M5_CRUSH_SLEEVE_SCENE_REOPENED_GEOMETRY_CHECKED_STUDY_ONLY'
 assert d['all_checks_passed'] is True
 assert all(d['checks'].values())
 assert len(d['positions'])==4
 assert d['computed_minimum_side_clearance_mm']>1.0
def test_scene_and_render_are_persisted():
 assert SCENE.is_file() and SCENE.stat().st_size>5_000_000
 assert RENDER.is_file() and RENDER.stat().st_size>100_000

def test_no_structural_or_manufacturing_release_is_claimed():
 for p in (BUILD,VALIDATION):
  d=read(p);assert all(v is False for v in d['authorizations'].values())
