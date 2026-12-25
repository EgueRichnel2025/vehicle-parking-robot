import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v2.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v2_validation.json'
V1=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v1.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v2.blend'
RENDER=ROOT/'assets/renders/compact_v2_external_axial_key_cap_interlock_study_v2/external_axial_key_cap_interlock.png'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def test_v2_increases_top_mortise_roof_by_two_millimetres():
 d=read(BUILD);v1=read(V1)
 assert d['status']=='EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_UPPER_ROOF_THICKENED_STUDY_ONLY'
 assert abs(v1['geometry_mm']['remaining_cap_wall_thickness_mm']['top_cap_over_mortise']-0.25)<1e-9
 assert abs(d['geometry_mm']['upper_mortise_roof_thickness_mm']-2.25)<1e-9
 assert abs(d['geometry_mm']['increase_vs_v1_mm']-2.0)<1e-9

def test_upper_cap_outer_envelope_is_five_mm_thick():
 g=read(BUILD)['geometry_mm']
 assert g['upper_cap_outer_z_mm']==[8.0,13.0]
 assert g['upper_cap_total_thickness_mm']==5.0
 assert abs(g['mortise_depth_mm']-2.75)<1e-9

def test_existing_m6_through_hole_pattern_is_preserved():
 g=read(BUILD)['geometry_mm']
 assert g['M6_centres_root_local_mm']==[[112.0,-36.0],[112.0,36.0],[130.0,-36.0],[130.0,36.0]]
 assert g['M6_base_clearance_diameter_mm']==6.5
 assert g['M6_doubler_headwell_diameter_mm']==11.5
 assert g['M6_headwell_continuous_z_mm']==[9.5,13.1]

def test_all_four_primary_solids_remain_closed_single_component():
 q=read(BUILD)['mesh_quality']
 assert len(q)==4
 assert all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in q.values())

def test_builder_keeps_all_m6_fasteners_and_cheeks_clear_of_cap_solids():
 d=read(BUILD)
 assert all(v==0.0 for p in d['fastener_cap_intersections_mm3'].values() for v in p.values())
 assert all(v==0.0 for p in d['cheek_cap_intersections_mm3'].values() for v in p.values())

def test_independent_reopen_validator_passes_every_check():
 d=read(VALIDATION)
 assert d['status']=='EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_V2_SCENE_REOPENED_AND_CLEARANCE_PASSED_STUDY_ONLY'
 assert d['all_checks_passed'] is True and all(d['checks'].values())
 assert d['inventory']['exact_moving_stage_pairs']==160
 assert d['inventory']['collision_pairs']==0
 assert all(x['pairs_tested']==32 and x['collisions']==0 for x in d['frame_summary'])

def test_saved_geometry_bounds_confirm_thirteen_mm_upper_surface():
 b=read(VALIDATION)['upper_cap_bounds_root_local_mm']
 assert abs(b['z'][1]-13.0)<0.05

def test_vehicle_chassis_and_moving_stage_checks_are_not_overstated():
 d=read(BUILD)
 assert all(v is False for v in d['authorizations'].values())
 assert any('Five discrete states' in x for x in d['limitations'])
 assert any('head seating' in x for x in d['limitations'])

def test_scene_and_render_are_persisted():
 assert SCENE.is_file() and SCENE.stat().st_size>5_000_000
 assert RENDER.is_file() and RENDER.stat().st_size>100_000
