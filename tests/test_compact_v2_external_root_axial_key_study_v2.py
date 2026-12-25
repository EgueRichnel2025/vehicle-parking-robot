import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2_validation.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_root_axial_key_study_v2.blend'
RENDER=ROOT/'assets/renders/compact_v2_external_root_axial_key_study_v2/external_root_axial_keys.png'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def test_v2_keys_and_pockets_are_shifted_to_minus_one_mm():
 g=read(BUILD)['geometry_mm']
 assert g['key_centres_z_mm']==[-1.0]
 assert all(abs(p['pocket_bounds_root_local_mm']['z'][0]+5.0)<1e-9 and abs(p['pocket_bounds_root_local_mm']['z'][1]-3.0)<1e-9 for p in g['pockets'])
 assert all(abs(k['key_bounds_root_local_mm']['z'][0]+4.7)<1e-9 and abs(k['key_bounds_root_local_mm']['z'][1]-2.7)<1e-9 for k in g['integrated_keys'])
def test_v2_balances_top_and_bottom_channel_ligaments():
 g=read(BUILD)['geometry_mm']
 assert abs(g['pocket_top_clearance_to_channel_inner_face_mm']-2.024)<1e-9
 assert abs(g['pocket_bottom_clearance_to_channel_inner_face_mm']-2.04)<1e-9
 assert min(g['pocket_top_clearance_to_channel_inner_face_mm'],g['pocket_bottom_clearance_to_channel_inner_face_mm'])>2.0
def test_v2_retains_side_web_and_guide_channel_clearances():
 g=read(BUILD)['geometry_mm']
 assert abs(g['residual_side_wall_after_pocket_mm']-3.304)<1e-9
 assert abs(g['key_inner_edge_clearance_to_guide_channel_mm']-3.512)<1e-9
def test_independent_reopen_and_exact_telescope_clearance_passes():
 d=read(VALIDATION)
 assert d['status']=='EXTERNAL_AXIAL_KEY_SCENE_REOPENED_AND_TELESCOPE_CLEARANCE_PASSED_STUDY_ONLY'
 assert d['all_checks_passed'] is True and all(d['checks'].values())
 assert d['inventory']['exact_boolean_pairs']==210 and d['inventory']['collision_pairs']==0
 assert all(x['collision_pairs']==0 for x in d['frame_summary'])
def test_v2_meshes_remain_valid_and_keycheeks_do_not_intersect_the_beam():
 d=read(VALIDATION)
 assert all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in d['mesh_quality'].values())
 assert all(v==0.0 for v in d['key_cheek_vs_beam_intersection_mm3'].values())
def test_v2_scene_and_render_exist():
 assert SCENE.is_file() and SCENE.stat().st_size>5_000_000
 assert RENDER.is_file() and RENDER.stat().st_size>100_000
def test_v2_remains_a_study_not_a_released_joint():
 for p in (BUILD,VALIDATION):assert all(v is False for v in read(p)['authorizations'].values())
