import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json'
BASE_VALIDATION=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base_validation.json'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_validation.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3.blend'
RENDER=ROOT/'assets/renders/compact_v2_external_axial_key_cap_interlock_study_v3/external_axial_key_cap_interlock.png'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def test_v3_base_moves_all_tongues_and_mortises_inboard_one_mm():
 d=read(BASE);g=d['geometry_mm']
 assert d['status']=='EXTERNAL_AXIAL_KEY_INTERLOCK_V3_BASE_MORTISE_SHIFTED_HEADWELL_12MM_STUDY_ONLY'
 assert g['tongue_y_centres_mm']==[-29.5,29.5]
 assert abs(g['tongue_inboard_cheek_ligament_mm']-0.5)<1e-12
 assert len(d['tongues'])==8 and len(d['mortises'])==8
 assert all(abs(abs(t['centre_root_local_mm'][1])-29.5)<1e-12 for t in d['tongues'])
def test_v3_base_uses_twelve_mm_m6_headwell_with_point_five_two_land_estimate():
 g=read(BASE)['geometry_mm']
 assert g['M6_head_counterbore_diameter_mm']==12.0
 assert g['M6_clearance_hole_diameter_mm']==6.5
 assert abs(g['source_head_across_corners_metadata_mm']-11.54)<1e-12
 assert abs(g['mortise_to_headwell_minimum_land_estimate_mm']-0.5215028942721478)<1e-9
def test_v3_base_independent_reopen_and_five_frame_clearance_passes():
 d=read(BASE_VALIDATION)
 assert d['all_checks_passed'] is True and all(d['checks'].values())
 assert d['inventory']['exact_moving_stage_pairs']==160
 assert d['inventory']['collision_pairs']==0
 assert all(x['collisions']==0 for x in d['frame_summary'])
def test_v3_final_uses_same_twelve_mm_headwell_through_roof_doubler():
 g=read(BUILD)['geometry_mm']
 assert g['M6_doubler_headwell_diameter_mm']==12.0
 assert g['M6_base_clearance_diameter_mm']==6.5
 assert g['M6_headwell_continuous_z_mm']==[9.5,13.1]
 assert abs(g['upper_mortise_roof_thickness_mm']-2.25)<1e-12

def test_v3_final_roof_and_cap_outer_envelope_match_five_mm_cap():
 g=read(BUILD)['geometry_mm']
 assert g['upper_cap_outer_z_mm']==[8.0,13.0]
 assert g['upper_cap_total_thickness_mm']==5.0
 assert g['increase_vs_v1_mm']==2.0

def test_v3_final_builder_rechecks_mesh_topology_and_stage_clearance():
 d=read(BUILD)
 assert all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in d['mesh_quality'].values())
 assert all(v==0.0 for x in d['fastener_cap_intersections_mm3'].values() for v in x.values())
 assert all(v==0.0 for x in d['cheek_cap_intersections_mm3'].values() for v in x.values())
 assert all(x['collisions']==0 for x in d['frame_summary'])

def test_v3_independent_reopen_validation_passes_all_checks():
 d=read(VALIDATION)
 assert d['status']=='EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_V3_SCENE_REOPENED_AND_CLEARANCE_PASSED_STUDY_ONLY'
 assert d['all_checks_passed'] is True and all(d['checks'].values())
 assert d['inventory']['exact_moving_stage_pairs']==160
 assert d['inventory']['collision_pairs']==0
 assert all(x['pairs_tested']==32 and x['collisions']==0 for x in d['frame_summary'])

def test_v3_never_claims_physical_head_fit_or_structural_capacity():
 for p in (BUILD,VALIDATION):
  a=read(p)['authorizations']
  assert all(v is False for v in a.values())

def test_v3_scene_and_render_are_persisted():
 assert SCENE.is_file() and SCENE.stat().st_size>5_000_000
 assert RENDER.is_file() and RENDER.stat().st_size>100_000
