import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_existing_m6_stack_v1.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_existing_m6_stack_is_four_vertical_through_bolts_not_side_screws():
 d=read();g=d['fastener_architecture']
 assert d['status']=='EXISTING_VERTICAL_M6_STACK_ALIGNS_AND_CLEAR_AT_SAMPLED_STATES'
 assert g['axis']=='Z' and g['centres_root_local_mm']==[[112,-36],[112,36],[130,-36],[130,36]]
 assert g['pitch_x_mm']==18.0 and g['row_spacing_y_mm']==72.0
 assert g['shaft_diameter_mm']==6.0 and g['clearance_bore_diameter_mm']==6.5
def test_both_caps_have_coincident_through_bores_and_top_counterbores():
 c=read()['cap_bore_metadata']
 expected=[[112.0,-36.0],[112.0,36.0],[130.0,-36.0],[130.0,36.0]]
 for cap in ('ROOT_CLAMP_TOP_CAP','ROOT_CLAMP_BOTTOM_CAP'):
  assert c[cap]['bore_pattern']=='4x Ø6.5 through holes'
  assert c[cap]['bore_centres_root_local_mm']==expected
 assert c['ROOT_CLAMP_TOP_CAP']['counterbore_pattern']=='4x Ø11.5 x 3.2 mm nominal low-profile head recesses'
def test_vertical_m6_fasteners_stay_outboard_of_keyed_cheeks():
 d=read();assert d['observations']['bolt_row_is_outboard_of_cheek_faces'] is True
 assert d['observations']['keys_remain_in_side_cheek_meshes'] is True
 assert d['inventory']['cheeks_with_integrated_axial_keys']==2
def test_all_four_m6_stacks_are_clear_of_both_stages_at_five_key_frames():
 d=read();assert d['inventory']['exact_moving_stage_pairs']==120
 assert d['inventory']['collision_pairs']==0
 assert all(x['tested']==24 and x['collisions']==0 for x in d['frame_summary'])
def test_existing_m6_stack_is_not_mistaken_for_a_qualified_positive_load_path():
 d=read();assert d['observations']['M6_is_existing_clamp_fastener_not_added_side_screw_group'] is True
 assert d['authorizations']['bridge_link_to_cap_joint_qualified'] is False
 assert d['authorizations']['cheek_to_cap_positive_axial_transfer_qualified'] is False
 assert d['authorizations']['loaded_motion_authorized'] is False
