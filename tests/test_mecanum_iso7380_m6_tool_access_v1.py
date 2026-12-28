import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_tool_access_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_tool_access_v1.csv'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
def data(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_tool_access_report_covers_all_eight_corners_and_preserves_scene():
    d=data()
    assert SCENE.is_file()
    assert d['source_scene_unchanged'] is True
    assert d['corner_count']==8
    assert len(d['per_corner'])==8
def test_four_mm_bit_clearance_and_25mm_straight_corridor_are_explicit():
    t=data()['tool_definition']
    assert t['tool_standard']=='ISO 2936:2014'
    assert t['nominal_across_flats_mm']==4.0
    assert t['across_flats_limits_mm']==[3.95,4.0]
    assert t['across_corners_max_mm']==4.53
    assert t['short_leg_nominal_mm']==29.0
    assert t['short_leg_minimum_mm']==27.0
    assert t['straight_access_length_beyond_head_mm']==25.0
    fit=t['tool_length_compatibility']
    assert abs(fit['minimum_short_leg_projection_after_insert_and_standoff_mm']-24.64)<1e-9
    assert abs(fit['corridor_extra_length_beyond_minimum_key_mm']-0.36)<1e-9
    assert abs(fit['corridor_extra_length_beyond_nominal_key_mm']+1.64)<1e-9
    assert fit['interpretation_status']=='STRAIGHT_CORRIDOR_NOT_A_KEY_REACH_REQUIREMENT'
    assert t['socket_across_flats_reference_mm']==[4.020,4.095]
    assert abs(t['minimum_flat_clearance_per_side_mm']-0.01)<1e-12
    assert t['minimum_flat_clearance_per_side_mm']>0
    assert t['socket_depth_reference_mm']==[2.08,2.26]
def test_all_aabb_overlap_cases_are_checked_with_exact_booleans():
    d=data()
    assert d['aabb_overlap_pair_count']==13
    assert d['exact_boolean_count']==13
    assert d['positive_interference_count']==0
    assert len(d['interference_pairs'])==13
    assert all(x['exact_intersection']['positive_above_threshold'] is False for x in d['interference_pairs'])
    assert all(x['positive_interference_count']==0 for x in d['per_corner'])
def test_vehicle_obstacle_sets_are_included():
    o=data()['obstacle_inventory']
    assert o['base_cad_meshes']==16
    assert o['underbody_keepout_meshes_including_hidden']==13
    assert o['gearbox_controller_envelopes']==16
def test_tool_access_is_not_accepted_and_no_release_is_claimed():
    a=data()['authorization']
    assert a['straight_hex_bit_corridor_screened'] is True
    assert a['tool_access_accepted'] is False
    assert a['fastener_product_selected'] is False
    assert a['structural_release'] is False
    assert a['manufacturing_release'] is False
    assert a['loaded_operation'] is False
    assert CSV.is_file()
