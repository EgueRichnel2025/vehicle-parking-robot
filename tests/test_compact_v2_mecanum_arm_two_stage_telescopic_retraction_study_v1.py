import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'cad/reports/robot/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.json'
VALIDATION = ROOT / 'cad/reports/robot/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1_validation.json'
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.blend'
RENDER_DIR = ROOT / 'assets/renders/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1'
DOC = ROOT / 'docs/mechanical/compact-v2-mecanum-arm-two-stage-telescopic-retraction-study-v1.md'


def build_report():
    return json.loads(BUILD.read_text(encoding='utf-8'))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding='utf-8'))


def test_v1_artifacts_and_blend_hash_are_reproducible():
    build = build_report()
    validation = validation_report()
    assert SCENE.is_file() and DOC.is_file()
    assert all((RENDER_DIR / f'{pose}.png').is_file()
               for pose in ('stowed', 'stage1_extended', 'fully_extended'))
    digest = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert digest == build['output_scene_sha256']
    assert digest == validation['source_scene_sha256']
    assert build['system']['robots'] == 2
    assert build['system']['arms'] == 8
    assert build['system']['moving_stage1_members'] == 8
    assert build['system']['moving_stage2_members'] == 8
    assert build['system']['distal_brackets_reparented_to_stage2'] == 8


def test_two_stage_envelopes_and_sequence_are_recorded():
    build = build_report()
    design = build['design_scenario']
    assert design['stage_length_mm'] == 259.0
    assert design['stage1_section_mm'] == [34.0, 7.0]
    assert design['stage1_channel_mm'] == [28.0, 5.5]
    assert design['stage2_section_mm'] == [22.0, 3.0]
    assert design['stage1_stroke_mm'] == 96.0
    assert design['stage2_relative_stroke_mm'] == 190.0
    assert design['total_tip_retraction_mm'] == 286.0
    assert design['root_minimum_overlap_mm'] == 50.0
    assert design['interstage_minimum_overlap_mm'] == 69.0
    assert design['root_channel_mm'] == [40.0, 12.0]
    timeline = build['timeline']
    assert timeline['poses'] == {
        'stowed': 1, 'stage1_extended': 61, 'fully_extended': 121,
        'stage2_retracted': 181, 'fully_retracted': 241,
    }
    assert timeline['extension_order'] == [
        'stage1 outer: 0 -> 96mm', 'stage2 inner: 0 -> 190mm relative to stage1'
    ]
    assert timeline['retraction_order'] == [
        'stage2 inner: 190 -> 0mm', 'stage1 outer: 96 -> 0mm'
    ]
    assert all(m['stowed_bracket_max_x_mm'] < 300 for m in build['system']['modules'])
    assert all(m['extended_bracket_max_x_mm'] > 560 for m in build['system']['modules'])


def test_full_sweep_validation_passes_without_proxy_collisions():
    data = validation_report()
    assert data['status'] == 'REOPENED_FULL_SWEEP_TWO_STAGE_RETRACTION_SCREEN_PASSED_STUDY_ONLY'
    assert data['all_checks_passed'] is True
    assert all(data['checks'].values())
    assert data['inventory']['moving_stage_and_bracket_meshes'] == 24
    assert data['inventory']['mecanum_drive_meshes'] == 176
    assert data['inventory']['side_rail_and_cover_meshes'] == 8
    assert data['inventory']['underbody_proxy_models'] == 25
    assert data['inventory']['sampled_animation_frames'] == 21
    assert data['drive_collision_pair_count'] == 0
    assert data['rail_access_collision_pair_count'] == 0
    assert data['underbody_collision_pair_count'] == 0
    assert data['drive_minimum_aabb_gap_mm'] > 49.0
    assert data['minimum_underbody_proxy_gap_mm'] > 3.0
    assert len(data['exact_interface_checks']) == 56
    assert all(item['passed'] for item in data['exact_interface_checks'])
    assert len(data['tyre_bvh_checks']) == 40
    assert all(part['triangle_overlap_pairs'] == 0
               for row in data['tyre_bvh_checks']
               for part in row['parts'].values())


def test_retraction_and_stage_engagement_are_preserved_at_all_samples():
    data = validation_report()
    assert len(data['engagement_and_extension_sweep']) == 21 * 8
    for row in data['engagement_and_extension_sweep']:
        assert row['root_stage1_overlap_mm'] >= 50.0 - 0.05
        assert row['stage1_stage2_overlap_mm'] >= 69.0 - 0.05
    stowed = data['key_pose_metrics']['fully_retracted']
    deployed = data['key_pose_metrics']['fully_extended']
    assert len(stowed) == len(deployed) == 8
    for a, b in zip(stowed, deployed):
        assert abs(b['bracket_tip_x_mm'] - a['bracket_tip_x_mm'] - 286.0) < 0.05
        assert abs(b['stage1_x_mm'] - 96.0) < 0.05
        assert abs(b['stage2_x_mm'] - 286.0) < 0.05


def test_no_actuator_or_structural_authorization_is_claimed():
    build = build_report()
    validation = validation_report()
    assert all(value is False for value in build['authorizations'].values())
    assert all(value is False for value in validation['authorizations'].values())
