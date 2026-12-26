import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'
VALIDATION=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1_validation.json'
CLEARANCE=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_vehicle_clearance_v1.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_positive_axial_stop_study_v1.blend'


def read(path):return json.loads(path.read_text(encoding='utf-8'))


def test_positive_axial_stop_scene_reopened_and_validated():
    build=read(BUILD);validation=read(VALIDATION)
    assert SCENE.is_file()
    assert build['status']=='POSITIVE_AXIAL_STOP_GEOMETRY_AND_ROOT_BOLT_PATH_SCREEN_PASSED_STUDY_ONLY'
    assert validation['status']=='POSITIVE_AXIAL_STOP_SCENE_REOPENED_AND_VEHICLE_PROXY_SCREEN_PASSED_STUDY_ONLY'
    assert validation['all_checks_passed'] is True
    assert all(validation['checks'].values())


def test_existing_four_m5_pad_beam_pattern_is_reused():
    build=read(BUILD);validation=read(VALIDATION)
    assert build['existing_root_fastener_pattern']['pattern']=='4x_M5_clearance_24x30mm_pitch'
    assert build['existing_root_fastener_pattern']['pitch_mm']==[24.0,30.0]
    assert build['geometry_mm']['backing_plate']['x']==[-1.0,39.0]
    assert build['geometry_mm']['clamp_cheeks']['x']==[100.0,140.0]
    assert build['geometry_mm']['side_straps']['x']==[32.0,140.75]
    assert validation['checks']['existing_pad_bolt_pattern_metadata_corrected_to_actual_coordinates'] is True
    assert validation['checks']['m5_pattern_coordinate_pitch_is_24x30mm'] is True
    assert len(build['existing_root_fastener_pattern']['centres_root_local_mm'])==4
    assert build['geometry_mm']['m5_stack']['shaft_diameter_mm']==5.0
    assert build['geometry_mm']['m5_stack']['head_recess_depth_mm']==1.5
    assert validation['checks']['m5_pattern_matches_existing_adapter_pad_holes'] is True
    assert validation['checks']['m5_pad_and_beam_hole_centres_are_coaxial'] is True
    assert validation['checks']['m5_head_recess_stack_is_flush_and_nuts_seat_below_backing_plate'] is True
    assert validation['checks']['m5_fastener_axes_match_existing_root_pattern'] is True
    assert validation['checks']['m6_screw_heads_are_outboard_and_clear_of_bridge_vertical_envelope'] is True
    assert validation['checks']['pad_head_recess_metadata_present'] is True


def test_u_bracket_is_one_connected_body_and_bypasses_clamp_friction():
    build=read(BUILD);validation=read(VALIDATION)
    assert build['inventory']['fused_reaction_bracket_meshes']==1
    assert validation['checks']['single_fused_reaction_bracket_is_closed_one_component'] is True
    assert build['load_path']['clamp_friction_required_for_positive_axial_retention'] is False
    assert validation['checks']['recorded_load_path_bypasses_clamp_friction'] is True
    assert validation['checks']['four_m6_side_screws_connect_both_cheeks_to_bracket'] is True
    assert validation['checks']['m5_backing_plate_edge_distance_at_least_1p5d'] is True
    assert validation['checks']['m6_cheek_edge_distance_at_least_1p5d'] is True
    assert validation['checks']['m6_strap_edge_distance_at_least_1p5d'] is True
    assert validation['checks']['inherited_m5_beam_root_edge_shortfall_is_recorded'] is True
    assert validation['checks']['m6_screw_spacing_below_4d_nominal_is_recorded'] is True
    edges=read(BUILD)['fastener_edge_distances_mm']
    assert edges['m5_backing_plate_min_centerline_to_edge']>=7.98
    assert edges['m6_cheek_min_centerline_to_edge']>=9.98
    assert edges['m6_strap_min_centerline_to_edge']>=10.73
    assert abs(edges['m5_beam_root_edge_shortfall']-0.5)<0.02
    assert edges['m6_screw_pitch_mm']==20.0
    assert edges['m6_nominal_4d_pitch_mm']==24.0


def test_vehicle_proxy_screen_has_no_collisions_and_retains_margin():
    clear=read(CLEARANCE);validation=read(VALIDATION)
    assert clear['status']=='POSITIVE_AXIAL_STOP_VEHICLE_PROXY_CLEARANCE_SCREEN_PASSED_STUDY_ONLY'
    assert clear['inventory']['total_screened_meshes']==42
    assert clear['inventory']['sampled_frames']==21
    assert clear['clearance_results']['drive_collision_pairs']==0
    assert clear['clearance_results']['rail_collision_pairs']==0
    assert clear['clearance_results']['underbody_collision_pairs']==0
    assert clear['clearance_results']['minimum_underbody_proxy_gap_mm']>=2.5
    assert validation['checks']['vehicle_proxy_screen_has_zero_collisions'] is True


def test_no_structural_or_manufacturing_release_is_claimed():
    build=read(BUILD);validation=read(VALIDATION);clear=read(CLEARANCE)
    assert all(v is False for v in build['authorizations'].values())
    assert all(v is False for v in validation['authorizations'].values())
    assert all(v is False for v in clear['authorizations'].values())
    limitations=' '.join(build['limitations']).lower()
    assert 'no fastener grade' in limitations
    assert 'm6 side joint' in limitations
