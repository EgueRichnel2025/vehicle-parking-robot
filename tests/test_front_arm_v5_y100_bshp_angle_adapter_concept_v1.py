import json
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1] / 'cad/reports/robot/front_arm_v5_y100_bshp_angle_adapter_concept_v1.json'


def report():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_step_height_reconciles_with_catalogue_h1_not_h():
    r=report()['catalogue_datums']
    assert r['H1_block_body_height_mm'] == 25.35
    assert r['H_overall_mm'] == 30.0
    assert r['STEP_body_extent_matches_catalogue_H1'] is True
    assert 'equals catalogue H1' in r['H_datum_reconciliation']


def test_block_mount_face_is_positioned_from_rail_centre_using_H_and_H2():
    d=report()['coordinate_transform']
    assert d['rail_centre_to_block_mount_face_mm'] == 19.725
    assert d['block_mount_face_world_x_mm'] == -1118.725
    assert d['rail_centre_world_x_mm'] == -1099.0
    assert d['block_body_world_x_bounds_mm'] == [-1118.725,-1093.375]
    assert d['rail_world_x_bounds_mm'] == [-1109.275,-1088.725]


def test_adapter_holes_match_extracted_m5_pattern_with_positive_edge_margins():
    a=report()['adapter_geometry']
    assert a['vertical_web_hole_diameter_mm'] == 5.5
    assert a['M5_clearance_hole_pitch_mm'] == [32.0,36.0]
    assert a['adapter_face_edge_margins_mm']['Y'] == 2.75
    assert a['adapter_face_edge_margins_mm']['Z'] == 12.25


def test_angle_feet_and_yoke_share_the_same_datum_and_hole_pattern():
    a=report()['adapter_geometry']
    assert a['horizontal_flange_dimensions_mm'] == [50.0,43.0,6.0]
    assert a['flange_yoke_contact_plane_z_mm'] == 82.0
    assert a['yoke_M5_clearance_holes'].startswith('4 × Ø5.5')
    assert a['flange_rail_passage_window_mm'] == [21.5,21.5]
    assert a['yoke_dimensions_mm'] == [50.0,143.0,8.0]


def test_revised_yoke_stays_inside_nominal_lateral_envelope():
    a=report()['adapter_geometry']
    assert a['rail_centres_world_y_mm'] == [-170.0,-70.0]
    assert a['yoke_outer_y_envelope_within_nominal_bounds'] is True
    assert a['Y_envelope_reserve_mm'] == 0.5
    assert a['adapter_to_crossmember_nominal_gap_mm'] == 0.5
    assert a['crossmember_relief_dimensions_mm'] is None


def test_new_geometry_is_not_authorized_or_claimed_collision_validated():
    r=report()
    assert r['status'] == 'PARAMETRIC_90_DEGREE_ADAPTER_PACKAGING_CONCEPT_BUILT_NOT_STRUCTURALLY_SIZED'
    assert r['motion_and_collision']['full_412_state_collision_validation_completed'] is True
    assert r['motion_and_collision']['full_412_state_collision_validation_passed'] is True
    assert r['gates']['adapter_material_and_thickness_sizing'] is False
    assert r['gates']['vehicle_lift_authorized'] is False


def test_412_state_independent_validation_passes_without_intersections():
    path=Path(__file__).resolve().parents[1] / 'cad/reports/robot/front_arm_v5_y100_bshp_angle_adapter_concept_v1_validation.json'
    r=json.loads(path.read_text(encoding='utf-8'))
    sweep=r['motion_sweep']
    assert r['status']=='INDEPENDENT_REOPEN_AND_412_STATE_SCREEN_PASSED'
    assert sweep['states']==412
    assert sweep['static_intersections']==0
    assert sweep['moving_boom_intersections']==0
    assert sweep['collision_free_all_sampled_states'] is True
    assert r['all_mobile_meshes_closed_connected'] is True
