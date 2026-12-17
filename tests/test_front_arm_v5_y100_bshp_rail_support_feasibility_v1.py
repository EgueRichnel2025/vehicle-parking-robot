import json
from pathlib import Path

REPORT=Path(__file__).resolve().parents[1]/'cad/reports/robot/front_arm_v5_y100_bshp_rail_support_feasibility_v1.json'


def report():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_current_rails_penetrate_crossmember_by_fourteen_mm():
    r=report()['current_rail_interference_with_crossmember']
    for side in ('rail_A','rail_B'):
        assert abs(r[side]['overlap_mm'][0]-20.55)<0.001
        assert abs(r[side]['overlap_mm'][1]-20.0)<0.001
        assert abs(r[side]['overlap_mm'][2]-14.0)<0.001
        assert 5753.9 < r[side]['intersection_volume_mm3'] < 5754.2


def test_r1605_size20_two_hole_rail_pattern_is_116mm_at_sixty_mm_pitch():
    d=report()['catalogue_size20_R1605_data']
    assert d['recommended_length_mm']==116.0
    assert d['number_of_holes']==2
    assert d['T_mm']==60.0
    assert d['T1S_preferred_mm']==28.0
    assert d['nominal_world_hole_z_mm']==[62.0,122.0]


def test_crossmember_face_does_not_support_either_rail_hole():
    c=report()['candidate_mounting_surfaces']['crossmember_outboard_x_face']['candidates']
    assert [x['hole_centres_supported_by_crossmember_z_range'] for x in c]==[0,0]
    assert c[0]['block_envelope_intersection_with_nearby_side_member']['overlap_mm'][0] > 4.9
    assert c[1]['block_envelope_intersection_with_nearby_side_member']['overlap_mm'][0] > 2.4


def test_side_member_faces_only_support_one_or_zero_holes():
    c=report()['candidate_mounting_surfaces']['longitudinal_side_member_outboard_faces']['candidates']
    assert [x['supported_hole_count'] for x in c]==[1,0]
    assert c[0]['block_to_host_gap_mm']==4.65
    assert c[1]['block_to_host_gap_mm']==4.65


def test_no_fixed_support_or_vehicle_lift_is_authorized():
    r=report()
    assert r['status']=='FIXED_RAIL_SUPPORT_INTERFACE_UNRESOLVED_STATIC_GEOMETRIC_CONFLICT'
    gates=r['validation_gates']
    assert gates['full_rail_support_created'] is False
    assert gates['physical_chassis_section_verified'] is False
    assert gates['vehicle_lift_authorized'] is False
