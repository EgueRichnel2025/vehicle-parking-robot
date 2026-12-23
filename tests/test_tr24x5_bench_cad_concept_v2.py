import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASE=ROOT/'cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v2'
MANIFEST=CASE/'tr24x5_dual_screw_bench_portal_concept_v2.json'
def data(): return json.loads(MANIFEST.read_text(encoding='utf-8'))
def test_v2_cad_artifacts_exist_and_remain_concept_only():
 d=data();assert d['status'].startswith('CONCEPT_GEOMETRY_NOT_STRUCTURAL_SIZING')
 assert d['structural_rating'] is None and d['safe_working_load'] is None and d['proof_load'] is None
 for key in ('blend','glb','render'):
  p=ROOT/d['files'][key];assert p.is_file() and p.stat().st_size>10000
def test_v2_preserves_280mm_measurement_support_span_and_440mm_screw_spacing():
 g=data()['geometry'];assert g['support_span_mm']==280.0
 assert g['screw_axis_spacing_mm']==440.0
 assert g['support_span_axis']=='X' and g['screw_spacing_axis']=='Y'
 assert g['screw_and_support_axes_orthogonal'] is True
 assert g['screw_axis_direction_portal']==[-1.0,0.0,0.0]
def test_v2_module_transform_and_base_rail_mounting_datums_are_explicit():
 g=data()['geometry'];t=g['module_to_portal_transform']
 assert t['rotation_about_portal_z_deg']==90.0
 assert t['translation_xyz_mm']==[-100.0,220.0,128.0]
 assert g['module_standoff_centres_portal_mm']==[[x,y,68.0] for x in (-355.0,355.0) for y in (-300.0,300.0)]
 assert g['base_rail_centres_y_mm']==[-300.0,300.0]
 assert g['module_plate_overhang_each_side_y_mm']==15.0


def test_v2_reducer_box_overlap_is_exposed_as_unresolved_packaging_issue():
 g=data()['geometry'];assert g['central_reducer_envelope_portal_centre_xyz_mm']==[345.0,0.0,128.0]
 assert g['central_reducer_envelope_size_mm']==[96.0,84.0,72.0]
 assert g['central_reducer_plate_penetration_mm']==4.0
