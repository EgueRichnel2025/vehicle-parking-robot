import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/'simulation/results/tr24x5_portal_module_integration_v1/tr24x5_portal_module_integration_v1.json'
def data(): return json.loads(RESULT.read_text(encoding='utf-8'))
def test_support_span_and_screw_spacing_are_orthogonal_not_equal():
 d=data();assert d['measurement_supports']['span_mm']==280.0;assert d['screw_axes']['spacing_mm']==440.0;assert d['orthogonality']['axes_are_perpendicular'] is True
 assert d['screw_axes']['portal_axis']=='-X';assert d['measurement_supports']['axis']=='X';assert d['orthogonality']['screw_spacing_axis']=='Y'
def test_candidate_transform_maps_module_screw_and_cross_shaft_axes():
 d=data();assert d['transform']['rotation_about_z_deg']==90.0
 assert d['screw_axes']['reference_points_xyz_mm']==[[190.0,-220.0,140.0],[190.0,220.0,140.0]]
 assert d['cross_shaft']['portal_axis_point_xyz_mm']==[163.0,0.0,140.0]
 assert d['cross_shaft']['portal_axis_direction']==[0.0,1.0,0.0]
def test_transformed_mounting_feet_align_with_candidate_base_rails():
 d=data();assert d['mounting_feet']['candidate_base_rail_centres_y_mm']==[-300.0,300.0]
 assert d['mounting_feet']['minimum_transverse_overlap_mm']==42.0
 assert d['checks']['feet_fully_within_50mm_rail_width'] is True
def test_module_plate_overhang_is_explicit_and_blocks_fit_release():
 d=data();assert d['module_plate']['overhang_y_each_side_mm']==15.0
 assert d['checks']['module_plate_fits_650mm_base_depth'] is False
 assert 'not' not in d['decision'].lower() or 'candidate' in d['decision'].lower()


def test_central_reducer_packaging_interferes_with_foundation_plate_and_blocks_fitup():
 d=data();assert d['central_reducer_envelope']['penetration_into_plate_mm']==4.0
 assert d['checks']['central_reducer_clear_of_module_plate'] is False
 assert 'intrudes 4 mm' in d['decision']
