import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_L_key_bend_angle_tolerance_v1.json'
BASELINE=ROOT/'simulation/results/compact_v2_mecanum_iso2936_actual_L_key_access_v1.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso2936_L_key_bend_angle_tolerance_v1.csv'
def data(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_iso2936_bend_angle_sweep_covers_all_corners_and_limits():
    d=data()
    assert SCENE.is_file()
    assert d['source_scene_unchanged'] is True
    assert d['corner_count']==8
    assert d['orientation_count_per_corner']==6
    assert d['bend_angle_values_deg']==[89.0,90.0,92.0]
    assert d['bend_deviation_values_deg']==[-1.0,0.0,2.0]
    assert d['case_count']==144
    assert len(d['per_case'])==144
    assert d['iso2936_key_reference']['bend_angle_limits_deg']==[89.0,92.0]
def test_all_144_tool_meshes_are_closed_manifold():
    assert all(x['tool_mesh_quality']['closed_manifold'] for x in data()['per_case'])
    assert all(x['tool_mesh_quality']['non_manifold_edges']==0 for x in data()['per_case'])
def test_every_candidate_box_overlap_has_an_exact_boolean_and_no_positive_volume():
    d=data()
    assert d['aabb_overlap_pair_count']==234
    assert d['exact_boolean_count']==234
    assert d['positive_interference_count']==0
    assert len(d['interference_pairs'])==234
    assert all(x['exact_intersection']['positive_above_threshold'] is False for x in d['interference_pairs'])
    assert all(x['positive_interference_count']==0 for x in d['per_case'])
def test_sampled_clearance_remains_positive_at_both_angle_limits():
    d=data()
    by_angle={a:[x for x in d['per_case'] if x['bend_angle_deg']==a] for a in (89.0,90.0,92.0)}
    expected={89.0:2.0365417004,90.0:1.9418513402,92.0:1.7524985597}
    for angle,rows in by_angle.items():
        value=min(v['vertex_to_surface_distance_mm'] for row in rows for v in row['sampled_vertex_surface_nearest_by_group'].values())
        assert abs(value-expected[angle])<1e-6
        assert value>0
    assert abs(d['minimum_sampled_vertex_surface_clearance_mm']-expected[92.0])<1e-6
def test_nominal_90_degree_cases_reproduce_previous_l_key_screen():
    old=json.loads(BASELINE.read_text(encoding='utf-8'))
    current=[x for x in data()['per_case'] if x['bend_angle_deg']==90.0]
    assert len(current)==len(old['per_case'])==48
    old_map={(x['corner'],x['orientation_deg']):x for x in old['per_case']}
    for row in current:
        prior=old_map[(row['corner'],row['orientation_deg'])]
        assert row['aabb_overlap_pair_count']==prior['aabb_overlap_pair_count']
        assert row['positive_interference_count']==prior['positive_interference_count']
        assert row['tool_mesh_quality']['closed_manifold'] is True
        old_nearest=prior['sampled_vertex_surface_nearest_by_group']
        new_nearest=row['sampled_vertex_surface_nearest_by_group']
        assert set(old_nearest)==set(new_nearest)
        for group in old_nearest:
            assert abs(old_nearest[group]['vertex_to_surface_distance_mm']-new_nearest[group]['vertex_to_surface_distance_mm'])<1e-6

def test_no_actual_tool_or_mechanical_release_is_claimed():
    a=data()['authorization']
    assert a['standard_L_key_geometric_envelope_screened'] is True
    assert a['tool_access_accepted'] is False
    assert a['structural_release'] is False
    assert a['manufacturing_release'] is False
    assert a['loaded_operation'] is False
    assert CSV.is_file()
