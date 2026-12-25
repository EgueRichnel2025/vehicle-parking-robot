import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v1.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v1_validation.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_root_axial_key_study_v1.blend'
RENDER=ROOT/'assets/renders/compact_v2_external_root_axial_key_study_v1/external_root_axial_keys.png'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def test_build_has_four_side_keys_and_four_matching_blind_pockets():
 d=read(BUILD);g=d['geometry_mm']
 assert d['status']=='EXTERNAL_ROOT_AXIAL_KEY_PACKAGING_GEOMETRY_BUILT_STUDY_ONLY'
 assert len(g['pockets'])==4 and len(g['integrated_keys'])==4
 assert g['key_centres_x_mm']==[112.0,130.0]
 assert abs(g['pocket_external_breakout_mm']-0.3)<1e-9
def test_key_lugs_preserve_channel_clearance_and_residual_side_web():
 g=read(BUILD)['geometry_mm']
 assert abs(g['residual_side_wall_after_pocket_mm']-3.304)<1e-9
 assert abs(g['key_inner_edge_clearance_to_guide_channel_mm']-3.512)<1e-9
 assert abs(g['pocket_top_clearance_to_channel_inner_face_mm']-1.024)<1e-9
 assert abs(g['pocket_bottom_clearance_to_channel_inner_face_mm']-3.04)<1e-9
def test_key_and_parent_meshes_remain_closed_single_solids():
 q=read(BUILD)['mesh_quality']
 assert set(q)=={'Front_Arm_-1_-1_RAISED_PATH_beam','ROOT_CLAMP_POSITIVE_SIDE_CHEEK','ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'}
 assert all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in q.values())
def test_independent_reopen_and_exact_collision_sweep_passes():
 d=read(VALIDATION)
 assert d['status']=='EXTERNAL_AXIAL_KEY_SCENE_REOPENED_AND_TELESCOPE_CLEARANCE_PASSED_STUDY_ONLY'
 assert d['all_checks_passed'] is True and all(d['checks'].values())
 assert d['inventory']['exact_boolean_pairs']==210
 assert d['inventory']['collision_pairs']==0
 assert all(x['pairs_tested']==42 and x['collision_pairs']==0 for x in d['frame_summary'])
def test_keyed_cheeks_do_not_intersect_the_beam_or_telescopic_stages():
 d=read(VALIDATION)
 assert all(v==0.0 for v in d['key_cheek_vs_beam_intersection_mm3'].values())
 assert not [r for r in d['results'] if r['collision']]
def test_scene_and_render_are_persisted():
 assert SCENE.is_file() and SCENE.stat().st_size>5_000_000
 assert RENDER.is_file() and RENDER.stat().st_size>100_000
def test_concept_has_no_strength_or_manufacturing_release():
 for path in (BUILD,VALIDATION):
  d=read(path);assert all(v is False for v in d['authorizations'].values())
