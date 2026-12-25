import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_m5_root_edge_tearout_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_m5_root_edge_tearout_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_m5_edge_tearout_screen_has_full_parametric_grid():
 d=read();assert d['status']=='M5_ROOT_EDGE_TEAROUT_DEMAND_SENSITIVITY_ONLY'
 assert d['summary']['case_count']==7*3*3==63
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==63
def test_existing_m5_hole_edge_ligament_is_explicit():
 g=read()['geometry'];assert g['existing_hole_centerline_to_beam_edge_mm']==7.0
 assert g['M5_clearance_hole_mm']==5.5
 assert abs(g['clear_edge_ligament_mm']-4.25)<1e-12
 assert abs(read()['summary']['edge_distance_shortfall_to_1p5d_mm']-0.5)<1e-12
def test_required_parent_shear_strength_scales_with_wall_and_safety_factor():
 s=read()['summary']
 assert abs(s['required_shear_strength_mpa_at_2mm_and_sf2']-222.8127907190075)<1e-9
 assert abs(s['required_shear_strength_mpa_at_4mm_and_sf2']*2-s['required_shear_strength_mpa_at_2mm_and_sf2'])<1e-9
 assert abs(s['required_shear_strength_mpa_at_16mm_and_sf2']*8-s['required_shear_strength_mpa_at_2mm_and_sf2'])<1e-9
 rows=read()['rows'];r2=next(x for x in rows if x['effective_wall_thickness_mm']==2 and x['hypothetical_parent_ultimate_strength_mpa']==350 and x['screening_safety_factor']==2)
 r4=next(x for x in rows if x['effective_wall_thickness_mm']==4 and x['hypothetical_parent_ultimate_strength_mpa']==350 and x['screening_safety_factor']==2)
 assert r2['required_parent_shear_strength_mpa']>r4['required_parent_shear_strength_mpa']
def test_no_material_capacity_or_release_is_claimed():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('not establish capacity' in x for x in d['limitations'])
