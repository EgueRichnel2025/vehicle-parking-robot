import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/'simulation/results/tr24x5_support_reaction_envelope_v2/tr24x5_support_reaction_envelope_v2.json'
def data(): return json.loads(RESULT.read_text(encoding='utf-8'))
def test_v2_reaction_extraction_uses_relocated_four_foot_coordinates():
 d=data();assert d['geometry']['portal_longitudinal_rail_centres_y_mm']==[-300.0,300.0]
 assert set(tuple(x) for x in d['geometry']['support_positions_xyz_mm'].values())=={(-470.0,-300.0,5.0),(470.0,-300.0,5.0),(-470.0,300.0,5.0),(470.0,300.0,5.0)}
def test_v2_reaction_envelope_has_162_complete_simultaneous_cases():
 d=data();assert d['case_count']==162 and d['support_state_rows']==648
 assert len(d['cases'])==162
 assert all(set(c['supports'])=={'front_left','front_right','rear_left','rear_right'} for c in d['cases'])
def test_v2_reactions_include_frame_member_self_weight_and_balance():
 d=data();assert d['load_basis']['frame_self_weight_included'] is True
 assert d['equilibrium']['all_vertical_equilibria_pass'] is True
 assert d['equilibrium']['maximum_absolute_vertical_error_N']<1e-5
 assert d['equilibrium']['maximum_global_force_residual_N']<1e-5
 assert d['equilibrium']['maximum_global_moment_residual_Nm']<1e-4
 for c in d['cases']:
  assert abs(c['sum_four_vertical_reactions_N']-c['total_applied_vertical_load_N'])<1e-5
