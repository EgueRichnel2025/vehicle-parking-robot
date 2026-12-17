import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
JSON_PATH=ROOT/'cad/reports/robot/front_arm_v5_y100_bshp_rail_anchorage_survey_template_v1.json'
CSV_PATH=ROOT/'cad/reports/robot/front_arm_v5_y100_bshp_rail_anchorage_capture_v1.csv'


def test_survey_is_blank_and_does_not_claim_a_physical_sample():
    r=json.loads(JSON_PATH.read_text(encoding='utf-8'))
    assert r['status']=='NOT_STARTED_NO_PHYSICAL_ROBOT_CHASSIS'
    assert r['physical_sample']['available'] is False
    assert r['physical_datums']['datum_frame_confirmed'] is False
    assert r['physical_datums']['cad_to_physical_transform_recorded'] is False
    assert all(v=='unknown' for z in r['zones'] for v in z['attachment_permissions'].values())


def test_survey_captures_both_rail_hole_levels_and_all_candidate_zones():
    r=json.loads(JSON_PATH.read_text(encoding='utf-8'))
    assert r['catalogue_context']['nominal_scene_rail_hole_z_mm']==[62.0,122.0]
    assert [z['id'] for z in r['zones']]==[
        'CROSSMEMBER_RAIL_A','CROSSMEMBER_MID','CROSSMEMBER_RAIL_B',
        'ROBOT_SIDE_RAIL_L','ROBOT_SIDE_RAIL_R','CLEARANCE_DRIVE_WHEEL_A',
        'CLEARANCE_MOTOR_GEARBOX_B','UPPER_ANCHOR_A','UPPER_ANCHOR_B']
    assert r['robot_base_component_mapping']['Front_Compact_v2_deployed_13'].startswith('drive_wheel')
    assert r['robot_base_component_mapping']['Front_Compact_v2_deployed_15'].startswith('motor_gearbox')
    assert r['review']['two_rail_mounting_holes_supported_each_rail'] is False
    assert r['review']['continuous_load_path_verified'] is False


def test_all_numeric_measurements_start_empty_with_provenance_fields():
    r=json.loads(JSON_PATH.read_text(encoding='utf-8'))
    for zone in r['zones']:
        for measurement in zone['measurements'].values():
            assert measurement['observations']==[]
            assert measurement['method'] is None
            assert measurement['instrument_id'] is None
            assert measurement['expanded_uncertainty_mm'] is None


def test_csv_contains_three_readings_for_each_numeric_zone_feature():
    with CSV_PATH.open(encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)>700
    assert {r['zone_id'] for r in rows}=={
        'CROSSMEMBER_RAIL_A','CROSSMEMBER_MID','CROSSMEMBER_RAIL_B',
        'ROBOT_SIDE_RAIL_L','ROBOT_SIDE_RAIL_R','CLEARANCE_DRIVE_WHEEL_A',
        'CLEARANCE_MOTOR_GEARBOX_B','UPPER_ANCHOR_A','UPPER_ANCHOR_B'}
    assert all(r['reading_or_decision']=='' for r in rows)
    for row in rows:
        if row['unit']=='mm': assert row['observation_index'] in {'1','2','3'}


def test_support_sizing_and_manufacturing_gates_remain_closed():
    r=json.loads(JSON_PATH.read_text(encoding='utf-8'))
    for key in ('support_geometry_generation_allowed','fastener_or_weld_sizing_authorized',
                'fea_authorized','manufacturing_release_authorized','loaded_motion_authorized',
                'vehicle_lifting_authorized'):
        assert r['review'][key] is False
