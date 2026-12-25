import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_all_four_mortise_headwell_void_pairs_are_exactly_disjoint():
 d=read();assert d['status']=='V3_MORTISE_AND_HEADWELL_VOID_CUTS_EXACTLY_DISJOINT'
 assert d['tested_pair_count']==4 and d['summary']['disjoint_pair_count']==4
 assert d['summary']['maximum_exact_void_intersection_volume_mm3']==0.0
 assert all(r['voids_disjoint'] and r['exact_void_intersection_volume_mm3']==0.0 for r in d['results'])
def test_each_pair_has_point_five_two_mm_minimum_planar_land():
 d=read();assert abs(d['summary']['minimum_planar_land_mm']-0.5215028942721478)<1e-9
 assert all(abs(r['minimum_planar_land_mm']-0.5215028942721478)<1e-9 for r in d['results'])
def test_v3_uses_29p5mm_mortise_y_centres_and_12mm_headwells():
 d=read();assert all(abs(abs(r['slot_y_mm'])-29.5)<1e-12 for r in d['results'])
 assert all(r['headwell_diameter_mm']==12.0 for r in d['results'])
def test_audit_is_nominal_geometry_not_strength_or_tolerance_release():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('tolerance' in x.lower() for x in d['limitations'])
