import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_m6_head_seat_clearance_v1.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_four_saved_m6_head_meshes_are_simplified_11mm_cylinders():
 d=read();assert len(d['head_meshes'])==4
 assert all(abs(h['mesh_diameter_x_mm']-11.0)<0.02 and abs(h['mesh_diameter_y_mm']-11.0)<0.02 for h in d['head_meshes'])
 assert all(abs(h['mesh_head_height_mm']-1.5)<0.02 for h in d['head_meshes'])
def test_saved_proxy_mesh_has_point_two_five_mm_radial_clearance():
 c=read()['comparison']
 assert c['counterbore_diameter_mm']==11.5
 assert c['actual_saved_head_mesh_max_diameter_mm']==11.0
 assert abs(c['saved_head_mesh_radial_clearance_mm']-0.25)<1e-12
def test_stored_across_corners_dimension_is_larger_than_the_counterbore():
 d=read();c=d['comparison']
 assert c['source_head_across_corners_metadata_mm']==11.54
 assert abs(c['clearance_if_metadata_represents_outer_head_envelope_mm']+0.04)<1e-12
 assert d['status']=='M6_HEAD_PROXY_AND_STORED_ACROSS_CORNERS_METADATA_DISAGREE'
def test_v2_recess_leaves_head_two_mm_below_upper_cap_surface():
 c=read()['comparison']
 assert c['head_mesh_z_bounds_mm']==[9.5,11.0]
 assert c['counterbore_z_bounds_mm']==[9.5,13.1]
 assert abs(c['head_top_recess_below_new_cap_surface_mm']-2.0)<1e-12
def test_no_physical_fastener_fit_or_tool_access_is_claimed():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert 'not validated' in d['interpretation']['depth']
