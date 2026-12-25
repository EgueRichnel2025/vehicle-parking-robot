import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1.json'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_profile_integrity_report_is_explicit_and_versioned():
    d = read()
    assert d['schema_version'] == '1.0'
    assert d['study'] == 'compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1'
    assert d['status'] in {'ROUNDED_PROFILE_REVALIDATED', 'ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED'}


def test_endpoint_and_source_scene_provenance_checks_are_reported_separately():
    d = read()
    assert 'rounded_rectangle_arc_endpoints_are_included' in d['checks']
    assert 'builder_scene_hash_matches_current_scene' in d['checks']
    assert 'independent_validation_hash_matches_current_scene' in d['checks']
    assert 'independent_validation_all_checks_passed' in d['checks']


def test_revalidated_status_requires_every_check_and_current_source_order():
    d = read()
    expected = all(d['checks'].values()) and not d['builder_source_newer_than_scene']
    assert d['all_checks_passed'] is expected
    assert (d['status'] == 'ROUNDED_PROFILE_REVALIDATED') is expected


def test_scene_hash_cannot_be_claimed_current_when_builder_hash_disagrees():
    d = read()
    if d['scene_sha256'] != d['builder_report_scene_sha256']:
        assert d['checks']['builder_scene_hash_matches_current_scene'] is False
        assert d['status'] == 'ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED'


def test_validation_hash_must_match_the_saved_scene_before_acceptance():
    d = read()
    if d['scene_sha256'] != d['independent_validation_scene_sha256']:
        assert d['checks']['independent_validation_hash_matches_scene'] is False
        assert d['status'] == 'ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED'


def test_report_never_misrepresents_profile_provenance_as_strength_verification():
    d = read()
    assert any('not a geometry-strength' in x for x in d['limitations'])
    assert any('material capacity' in x for x in d['limitations'])
