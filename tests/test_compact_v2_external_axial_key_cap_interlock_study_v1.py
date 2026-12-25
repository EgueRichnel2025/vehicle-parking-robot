import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v1.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v1_validation.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v1.blend'
RENDER=ROOT/'assets/renders/compact_v2_external_axial_key_cap_interlock_study_v1/external_axial_key_cap_interlock.png'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def test_builder_creates_eight_integral_cheek_tongues_and_eight_cap_mortises():
 d=read(BUILD);assert d['status']=='EXTERNAL_AXIAL_KEY_CHEEK_CAP_INTERLOCK_AND_BRIDGE_MONOLITH_BUILT_STUDY_ONLY'
 assert d['checks']['eight_cheek_tongues_integrated'] is True
 assert d['checks']['eight_matching_cap_mortises_cut'] is True
 assert len(d['tongues'])==8 and len(d['mortises'])==8
def test_tongue_and_mortise_clearances_are_positive_and_reconstructed():
 d=read(BUILD);g=d['geometry_mm'];c=g['nominal_clearance_each_side_mm']
 assert abs(c['x']-0.2)<1e-12 and abs(c['y']-0.2)<1e-12 and abs(c['z']-0.125)<1e-12
 assert g['tongue_x_centres_mm']==[118.0,124.0]
 assert g['tongue_y_centres_mm']==[-30.5,30.5]
def test_upper_bridge_is_one_closed_manifold_solid_and_bottom_cap_remains_separate():
 q=read(BUILD)['mesh_quality']
 assert set(q)=={'ROOT_CLAMP_NEGATIVE_SIDE_CHEEK','ROOT_CLAMP_POSITIVE_SIDE_CHEEK',
  'ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH','ROOT_CLAMP_BOTTOM_CAP'}
 assert all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in q.values())
def test_existing_vertical_m6_stack_is_preserved_with_no_solid_intersection():
 d=read(BUILD);g=d['geometry_mm']
 assert g['M6_centres_root_local_mm']==[[112.0,-36.0],[112.0,36.0],[130.0,-36.0],[130.0,36.0]]
 assert g['M6_clearance_hole_diameter_mm']==6.5
 assert g['M6_head_counterbore_diameter_mm']==11.5
 assert all(v==0.0 for pair in read(VALIDATION)['M6_fastener_to_cap_intersection_mm3'].values() for v in pair.values())
def test_independent_reopen_validation_confirms_mortise_fit_and_cap_interfaces():
 d=read(VALIDATION)
 assert d['status']=='EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_SCENE_REOPENED_AND_CLEARANCE_PASSED_STUDY_ONLY'
 assert d['all_checks_passed'] is True and all(d['checks'].values())
 assert all(v==0.0 for x in d['cheek_to_cap_intersection_mm3'].values() for v in x.values())
 c=d['tongue_mortise_nominal_clearance_mm'];assert abs(c['x_mm']-0.2)<1e-12 and abs(c['y_mm']-0.2)<1e-12 and abs(c['z_mm']-0.125)<1e-12
def test_full_assembly_is_clear_of_both_telescopic_stages_at_all_five_key_states():
 d=read(VALIDATION);assert d['inventory']['exact_moving_stage_pairs']==160
 assert d['inventory']['collision_pairs']==0
 assert all(x['pairs_tested']==32 and x['collisions']==0 for x in d['frame_summary'])
def test_top_mortise_roof_is_explicitly_flagged_as_thin_proxy_geometry():
 g=read(BUILD)['geometry_mm']['remaining_cap_wall_thickness_mm']
 assert g['top_cap_over_mortise']==0.25
 assert g['bottom_cap_outside_mortise']==2.25
 assert any('0.25 mm nominal cap skin' in x for x in read(BUILD)['limitations'])
def test_saved_scene_and_render_exist():
 assert SCENE.is_file() and SCENE.stat().st_size>5_000_000
 assert RENDER.is_file() and RENDER.stat().st_size>100_000
def test_no_structural_or_manufacturing_release_is_claimed():
 for path in (BUILD,VALIDATION):assert all(v is False for v in read(path)['authorizations'].values())
