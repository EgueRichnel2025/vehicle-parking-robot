import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json'
VALIDATION = ROOT / 'cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2_validation.json'
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend'
RENDER = ROOT / 'assets/renders/compact_v2_mecanum_arm_reach_integration_study_v2/front_left_deployed_reach.png'


def build_report():
    return json.loads(BUILD.read_text(encoding='utf-8'))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding='utf-8'))


def test_v2_artifacts_and_scene_hash_are_reproducible():
    build = build_report()
    validation = validation_report()
    assert SCENE.is_file() and RENDER.is_file()
    actual = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert actual == build['output_scene_sha256']
    assert actual == validation['source_scene_sha256']
    assert build['system']['robots'] == 2
    assert build['system']['arms'] == 8
    assert build['system']['tyre_contact_shoes'] == 8
    assert build['system']['telescopic_sliders'] == 8
    assert build['system']['distal_brackets'] == 8
    assert build['pose'].startswith('static deployed')


def test_reach_dimensions_and_suspension_relief_are_recorded():
    build = build_report()
    scenario = build['design_scenario']
    assert scenario['root_beam_nominal_section_mm'] == [54.0, 16.0]
    assert scenario['root_beam_length_mm'] == 146.0
    assert scenario['slider_section_mm'] == [30.0, 6.0]
    assert scenario['guide_channel_mm'] == [40.0, 10.0]
    assert scenario['slider_overlap_mm'] == 30.0
    assert scenario['front_right_lower_arm_relief_radial_margin_mm'] == 4.0
    assert scenario['contact_shoe_source'] == 'V6 axle-specific 70x50mm conformal pads with 2mm nominal central stand-off'
    modules = build['system']['modules']
    assert len(modules) == 8
    assert all(m['slider_length_mm'] > 390 for m in modules)
    assert all(m['slider_overlap_mm'] == 30.0 for m in modules)
    relief = next(m['suspension_clearance_relief'] for m in modules if m['suspension_clearance_relief'])
    assert relief['obstacle'] == 'front_right_lower_arm_outer'
    assert relief['segment_count'] == 2
    assert relief['cutter_diameter_mm'] == 76.0
    assert relief['radial_clearance_margin_mm'] == 4.0


def test_all_deployed_pose_geometry_screens_pass():
    data = validation_report()
    assert data['status'] == 'REOPENED_DEPLOYED_ARM_REACH_GEOMETRY_SCREEN_PASSED_STUDY_ONLY'
    assert data['all_checks_passed'] is True
    assert all(data['checks'].values())
    assert data['inventory']['topology_meshes_checked'] == 64
    assert data['inventory']['mecanum_drive_meshes'] == 176
    assert data['inventory']['side_rail_and_cover_meshes'] == 8
    assert data['drive_aabb_collision_pair_count'] == 0
    assert data['rail_access_cover_collision_pair_count'] == 0
    assert data['underbody_collision_pair_count'] == 0
    assert data['minimum_drive_aabb_gap_mm'] > 47.0
    assert data['minimum_underbody_proxy_screen_gap_mm'] > 0.9
    assert len(data['exact_interface_checks']) == 24
    assert all(row['passed'] for row in data['exact_interface_checks'])
    assert len(data['tyre_bvh_checks']) == 8
    assert all(part['triangle_overlap_pairs'] == 0
               for row in data['tyre_bvh_checks']
               for part in row['parts'].values())


def test_no_structural_or_manufacturing_authorization_is_open():
    build = build_report()
    validation = validation_report()
    assert all(value is False for value in build['authorizations'].values())
    assert all(value is False for value in validation['authorizations'].values())
