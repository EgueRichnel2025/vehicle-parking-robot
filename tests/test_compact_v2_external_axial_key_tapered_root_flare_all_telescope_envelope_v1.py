import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend'
BUILD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.json'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_audit_is_tied_to_the_saved_sharp_flare_scene_hash():
    d = read()
    digest = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert digest == d['scene_sha256']
    assert digest == json.loads(BUILD.read_text(encoding='utf-8'))['output_scene_sha256']


def test_every_telescope_stage_and_clamp_proxy_is_screened():
    d = read()
    assert d['clamp_component_count'] == 16
    assert d['telescope_stage_count'] == 16
    assert d['total_pairs_screened'] == 1280
    assert len(d['frame_results']) == 5
    assert all(frame['pairs_screened'] == 256 for frame in d['frame_results'])
    stage_names = {row['telescope_stage'] for frame in d['frame_results'] for row in frame['pairs']}
    assert len(stage_names) == 16
    assert any('Front' in x for x in stage_names)
    assert any('Rear' in x for x in stage_names)
    assert any('STAGE1_OUTER' in x for x in stage_names)
    assert any('STAGE2_INNER' in x for x in stage_names)


def test_aabb_broad_phase_and_exact_boolean_narrow_phase_are_consistent():
    d = read()
    assert d['total_pairs_screened'] == d['total_aabb_candidates'] + d['aabb_disjoint_pairs']
    assert d['total_aabb_candidates'] == d['total_exact_tests']
    assert sum(frame['exact_tests'] for frame in d['frame_summary']) == d['total_exact_tests']
    for frame in d['frame_results']:
        assert all(row['exact_intersection_run'] for row in frame['pairs'] if not row['aabb_disjoint'])
        assert all(not row['exact_intersection_run'] for row in frame['pairs'] if row['aabb_disjoint'])


def test_no_telescope_proxy_collision_is_reported():
    d = read()
    assert d['collision_count'] == 0
    assert d['collisions'] == []
    assert all(frame['collisions'] == 0 for frame in d['frame_summary'])
    assert d['all_checks_passed'] is True
    assert all(d['checks'].values())


def test_five_saved_frame_ids_are_the_expected_stowed_and_extended_positions():
    assert read()['frames'] == [1, 61, 121, 181, 241]


def test_envelope_audit_does_not_claim_continuous_yaw_or_loaded_clearance():
    d = read()
    assert all(value is False for value in d['authorizations'].values())
    assert any('not continuous collision detection' in item for item in d['limitations'])
    assert any('not physical metrology' in item for item in d['limitations'])
