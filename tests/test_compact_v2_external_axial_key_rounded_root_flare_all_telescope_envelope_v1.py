import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend'
BUILD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1.json'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_all_telescope_audit_is_tied_to_the_saved_rounded_flare_scene():
    d = read()
    digest = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert digest == d['scene_sha256']
    assert digest == json.loads(BUILD.read_text(encoding='utf-8'))['output_scene_sha256']


def test_all_sixteen_stage_proxies_and_sixteen_clamp_components_are_included():
    d = read()
    assert d['telescope_stage_count'] == 16
    assert d['clamp_component_count'] == 16
    assert d['pairs_per_frame'] == 256
    stages = {row['telescope_stage'] for frame in d['frames'] for row in frame['stage_pairs']}
    assert len(stages) == 16
    assert any('Front' in stage for stage in stages)
    assert any('Rear' in stage for stage in stages)
    assert any('STAGE1_OUTER' in stage for stage in stages)
    assert any('STAGE2_INNER' in stage for stage in stages)


def test_exact_intersection_sweep_covers_1280_pairs_across_five_frames():
    d = read()
    assert d['frame_list'] == [1, 61, 121, 181, 241]
    assert d['total_pairs_screened'] == 1280
    assert d['total_aabb_candidate_pairs'] == 9
    assert d['total_exact_intersection_pairs'] == 9
    assert d['aabb_disjoint_pairs_excluded_from_exact_phase'] == 1271
    assert len(d['frames']) == 5
    assert all(len(frame['stage_pairs']) == 256 for frame in d['frames'])
    assert all(frame['pairs_screened'] == 256 for frame in d['frame_summary'])


def test_all_saved_telescope_stage_pairs_are_collision_free():
    d = read()
    assert d['collision_count'] == 0
    assert d['collisions'] == []
    assert d['total_exact_intersection_pairs'] == 9
    assert all(frame['collision_count'] == 0 for frame in d['frames'])
    assert d['all_checks_passed'] is True


def test_every_clamp_component_was_tested_against_each_stage_at_each_frame():
    d = read()
    expected = {
        'ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH',
        'ROOT_CLAMP_BOTTOM_CAP',
        'ROOT_CLAMP_NEGATIVE_SIDE_CHEEK',
        'ROOT_CLAMP_POSITIVE_SIDE_CHEEK',
    }
    for index, suffix in ((1, 'N'), (1, 'P'), (2, 'N'), (2, 'P')):
        expected.update({
            f'ROOT_CLAMP_M6_BOLT_SHAFT_{index}{suffix}',
            f'ROOT_CLAMP_M6_HEAD_{index}{suffix}',
            f'ROOT_CLAMP_M6_NUT_{index}{suffix}',
        })
    for frame in d['frames']:
        assert {row['clamp_component'] for row in frame['stage_pairs']} == expected


def test_audit_does_not_claim_continuous_yaw_or_loaded_motion_clearance():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('continuous collision detection' in limitation for limitation in d['limitations'])
    assert any('dynamic yaw sweep' in limitation for limitation in d['limitations'])
