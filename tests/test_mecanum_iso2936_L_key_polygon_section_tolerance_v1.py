import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1.json'
CIRCULAR=ROOT/'simulation/results/compact_v2_mecanum_iso2936_L_key_bend_angle_tolerance_v1.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1.csv'
def data(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_polygon_section_is_constrained_by_iso_af_and_across_corners():
    d=data()['cross_section_model']
    assert d['type']=='12-vertex clipped regular-hex envelope'
    assert d['vertex_count']==12
    assert d['key_AF_max_mm']==4.0
    assert d['key_across_corners_max_mm']==4.53
    assert d['apothem_mm']==2.0
    assert d['circumradius_mm']==2.265

def test_144_polygon_key_cases_are_closed_and_collision_free():
    d=data()
    assert SCENE.is_file() and d['source_scene_unchanged'] is True
    assert d['corner_count']==8 and d['orientation_count_per_corner']==6
    assert d['bend_angle_values_deg']==[89.0,90.0,92.0]
    assert d['case_count']==144 and len(d['per_case'])==144
    assert all(x['tool_mesh_quality']['closed_manifold'] for x in d['per_case'])
    assert all(x['tool_mesh_quality']['non_manifold_edges']==0 for x in d['per_case'])
    assert d['aabb_overlap_pair_count']==234
    assert d['exact_boolean_count']==234
    assert d['positive_interference_count']==0
    assert all(x['positive_interference_count']==0 for x in d['per_case'])

def test_polygonal_clearance_minimum_matches_circular_envelope_within_two_micrometres():
    poly=data(); circ=json.loads(CIRCULAR.read_text(encoding='utf-8'))
    assert len(poly['per_case'])==len(circ['per_case'])==144
    for angle in (89.0,90.0,92.0):
        old=[x for x in circ['per_case'] if x['bend_angle_deg']==angle]
        new=[x for x in poly['per_case'] if x['bend_angle_deg']==angle]
        assert len(old)==len(new)==48
        assert sum(x['aabb_overlap_pair_count'] for x in old)==sum(x['aabb_overlap_pair_count'] for x in new)
        assert all(x['positive_interference_count']==0 for x in old+new)
        old_min=min(v['vertex_to_surface_distance_mm'] for row in old for v in row['sampled_vertex_surface_nearest_by_group'].values())
        new_min=min(v['vertex_to_surface_distance_mm'] for row in new for v in row['sampled_vertex_surface_nearest_by_group'].values())
        assert abs(old_min-new_min)<0.002
    assert abs(poly['minimum_sampled_vertex_surface_clearance_mm']-1.7508310266)<1e-6

def test_polygon_model_remains_a_screen_not_a_product_or_release():
    a=data()['authorization']
    assert a['standard_L_key_geometric_envelope_screened'] is True
    assert a['tool_access_accepted'] is False
    assert a['structural_release'] is False
    assert a['manufacturing_release'] is False
    assert a['loaded_operation'] is False
    assert CSV.is_file()
