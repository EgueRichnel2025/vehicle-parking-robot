import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_actual_L_key_access_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso2936_actual_L_key_access_v1.csv'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
def data(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_six_orientation_iso2936_sweep_covers_all_eight_m6_heads():
    d=data()
    assert SCENE.is_file()
    assert d['source_scene_unchanged'] is True
    assert d['corner_count']==8
    assert d['orientation_count_per_corner']==6
    assert d['case_count']==48
    assert len(d['per_case'])==48
    assert all(len(x['tool_mesh_quality'])>0 and x['tool_mesh_quality']['closed_manifold'] for x in d['per_case'])
def test_standard_key_geometry_limits_are_applied_conservatively():
    d=data()['iso2936_key_reference']
    assert d['AF_nominal_mm']==4.0
    assert d['AF_limits_mm']==[3.95,4.0]
    assert d['across_corners_max_mm']==4.53
    assert d['l1_standard_nominal_mm']==74.0
    assert d['l1_standard_min_mm']==70.0
    assert d['l2_nominal_mm']==29.0
    assert d['l2_min_mm']==27.0
    assert d['inner_bend_radius_min_mm']==4.0
    assert d['socket_engagement_depth_max_mm']==2.26
    assert abs(d['minimum_flat_clearance_per_side_mm']-0.01)<1e-12
def test_all_candidate_aabb_intersections_are_exactly_excluded():
    d=data()
    assert d['aabb_overlap_pair_count']==78
    assert d['exact_boolean_count']==78
    assert d['positive_interference_count']==0
    assert all(x['positive_interference_count']==0 for x in d['per_case'])
    assert all(x['tool_mesh_quality']['non_manifold_edges']==0 for x in d['per_case'])
def test_surface_proximity_screens_the_nearest_candidates():
    d=data()
    assert d['minimum_sampled_vertex_surface_clearance_mm'] is not None
    assert d['minimum_sampled_vertex_surface_clearance_mm']>0
    assert all('sampled_vertex_surface_nearest_by_group' in x for x in d['per_case'])
def test_tool_access_remains_a_geometric_screen_not_a_release():
    a=data()['authorization']
    assert a['standard_L_key_geometric_envelope_screened'] is True
    assert a['tool_access_accepted'] is False
    assert a['structural_release'] is False
    assert a['manufacturing_release'] is False
    assert a['loaded_operation'] is False
    assert CSV.is_file()
