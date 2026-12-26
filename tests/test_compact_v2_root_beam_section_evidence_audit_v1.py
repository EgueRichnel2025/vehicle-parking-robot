import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json'
def read(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_all_eight_root_beam_proxies_are_measured():
 d=read();assert d['beam_count']==8
 assert len(d['beams'])==8
 assert d['checks']['eight_beam_proxy_meshes_present'] is True
 assert d['checks']['all_outer_sections_are_54x16'] is True
 for b in d['beams']:
  assert abs(b['outer_dimensions_mm'][0]-149.0)<0.1
  assert abs(b['outer_dimensions_mm'][1]-54.0)<0.1
  assert abs(b['outer_dimensions_mm'][2]-16.0)<0.1
  assert b['mesh_volume_fraction']>0.35
  assert b['mesh_volume_fraction']<0.55

def test_m5_bolts_cross_two_separated_proxy_skins_not_a_solid_16mm_wall():
 d=read();assert d['checks']['all_eight_have_hollow_central_region_at_m5_rows'] is True
 assert d['checks']['all_eight_have_approximately_1mm_bottom_skin'] is True
 assert d['checks']['all_eight_have_approximately_3mm_top_skin'] is True
 for b in d['beams']:
  assert len(b['m5_row_wall_layers'])==4
  for row in b['m5_row_wall_layers']:
   layers=row['wall_layers_3mm_axially_clear_of_hole']
   assert {x['position'] for x in layers}=={'top','bottom'}
   assert all(x['thickness_mm']<4.0 for x in layers)

def test_hole_rows_are_inside_the_proxy_cavity_and_sleeves_are_not_defined():
 d=read();assert d['load_path_observation']['m5_hole_transverse_locations_root_local_y_mm']==[-15.0,15.0]
 assert 'central cavity' in d['load_path_observation']['hole_locations_relative_to_section']
 assert 'No crush sleeve' in d['load_path_observation']['missing_interface_detail']
 assert d['authorizations']['crush_sleeves_selected'] is False

def test_proxy_geometry_is_not_misrepresented_as_a_physical_section():
 d=read();assert d['status']=='ROOT_GUIDE_CHANNEL_PROXY_AUDITED_PHYSICAL_SECTION_UNVERIFIED'
 assert all(v is False for v in d['authorizations'].values())
 assert any('manufactured arm' in x for x in d['limitations'])
 assert d['source_evidence']['section_class']=='Channelled solid proxy; not a standard RHS tube and not a measured physical section.'
 assert d['source_evidence']['physical_drawing_or_measurement_found'] is False
 assert d['load_path_observation']['root_channel_proxy_mm']==[40.0,12.0]
 assert 'intersect Stage 1' in d['load_path_observation']['telescope_interference']
