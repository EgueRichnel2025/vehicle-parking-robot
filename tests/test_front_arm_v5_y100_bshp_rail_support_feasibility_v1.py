import json
from pathlib import Path

REPORT=Path(__file__).resolve().parents[1]/'cad/reports/robot/front_arm_v5_y100_bshp_rail_support_feasibility_v1.json'

def report(): return json.loads(REPORT.read_text(encoding='utf-8'))

def test_current_rails_penetrate_front_cross_tie_by_fourteen_mm():
    r=report()['current_rail_interference_with_crossmember']
    for side in ('rail_A','rail_B'):
        assert abs(r[side]['overlap_mm'][0]-20.55)<0.001
        assert abs(r[side]['overlap_mm'][1]-20.0)<0.001
        assert abs(r[side]['overlap_mm'][2]-14.0)<0.001
        assert 5753.9<r[side]['intersection_volume_mm3']<5754.2

def test_size20_two_hole_rail_pattern_is_116mm_at_sixty_mm_pitch():
    d=report()['catalogue_size20_R1605_data']
    assert d['recommended_length_mm']==116.0 and d['number_of_holes']==2
    assert d['T_mm']==60.0 and d['T1S_preferred_mm']==28.0
    assert d['nominal_world_hole_z_mm']==[62.0,122.0]

def test_blender_numeric_mapping_identifies_actual_frame_and_clearance_parts():
    m=report()['robot_base_component_mapping']
    assert m['Front_Compact_v2_deployed_03']['source_part']=='side_rail_L'
    assert m['Front_Compact_v2_deployed_06']['source_part']=='end_cross_tie_-1'
    assert m['Front_Compact_v2_deployed_13']['source_part']=='drive_wheel_-1_+1'
    assert m['Front_Compact_v2_deployed_15']['source_part']=='motor_gearbox_-1_+1'
    assert 'side_rail' not in m['Front_Compact_v2_deployed_13']['source_part']

def test_outboard_cross_tie_candidate_hits_wheel_and_gearbox():
    c=report()['outboard_end_tie_face_candidate']['candidates']
    assert [x['obstacle_source_part'] for x in c]==['drive_wheel_-1_+1','motor_gearbox_-1_+1']
    assert abs(c[0]['block_obstacle_intersection']['overlap_mm'][0]-5.0)<0.01
    assert abs(c[1]['block_obstacle_intersection']['overlap_mm'][0]-2.5)<0.01
    assert [x['holes_within_end_tie_vertical_range'] for x in c]==[0,0]

def test_actual_robot_side_rails_are_too_short_for_both_rail_hole_levels():
    s=report()['actual_robot_base_side_rail_screen']['direct_two_hole_support_screen']
    assert s['side_rail_L_object_03']['hole_count']==0
    assert s['side_rail_R_object_00']['hole_count']==0
    assert s['front_end_tie_object_06']['hole_count']==0

def test_invalid_side_member_candidate_is_removed_and_support_is_not_authorized():
    r=report()
    assert r['removed_invalid_candidate']=='longitudinal_side_member_outboard_faces on objects13/15'
    assert r['status']=='FIXED_RAIL_SUPPORT_INTERFACE_UNRESOLVED_COMPONENT_MAPPING_CORRECTED'
    assert r['engineering_decision']['create_fixed_support_geometry_now'] is False
    assert r['validation_gates']['physical_robot_base_section_verified'] is False
    assert r['validation_gates']['vehicle_lift_authorized'] is False
