import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_root_flare_decision_record_v1.json'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_decision_record_includes_every_sharp_flare_workstream():
    d = read()
    assert d['status'] == 'SHARP_V1_EVIDENCE_ASSEMBLED'
    assert d['all_sharp_v1_checks_passed'] is True
    assert all(d['checks'].values())


def test_sharp_geometry_and_discrete_envelope_checks_pass_independently():
    c = read()['checks']
    assert c['sharp_build_report_exists'] is True
    assert c['sharp_independent_geometry_validation_passes'] is True
    assert c['sharp_scene_hashes_aligned_across_build_validation_and_audits'] is True
    assert c['sharp_all_telescope_envelope_passes'] is True
    assert c['sharp_vehicle_envelope_passes'] is True
    assert c['sharp_m6_tool_access_corridors_clear'] is True


def test_expanded_sampled_envelope_evidence_is_included_in_the_decision_record():
    d = read()
    c = d['checks']
    assert c['sharp_all_241_frame_envelope_passes'] is True
    assert c['sharp_yaw_envelope_integrity_passes'] is True
    assert c['sharp_yaw_selected_proxy_samples_collision_free'] is True
    assert d['sharp_v1']['all_241_frame_summary']['frames'] == 241
    assert d['sharp_v1']['all_241_frame_summary']['pairs'] == 61_696
    assert d['sharp_v1']['all_241_frame_summary']['collisions'] == 0
    assert d['sharp_v1']['yaw_scenario_summary']['samples'] == 91
    assert d['sharp_v1']['yaw_scenario_summary']['pairs'] == 20_384
    assert d['sharp_v1']['yaw_scenario_summary']['operating_range_established'] is False


def test_sharp_analytical_workstreams_have_expected_case_coverage():
    c = read()['checks']
    assert c['sharp_anisotropic_beam_has_180_groups'] is True
    assert c['sharp_geometry_variation_has_14580_cases'] is True
    assert c['sharp_section_tradeoff_has_six_candidates'] is True
    assert c['sharp_xy_tradeoff_has_nine_candidates'] is True
    assert c['sharp_partial_contact_has_2700_subsets'] is True
    assert c['sharp_rank_tolerance_is_robust'] is True


def test_rounded_v2_is_kept_separate_and_only_accepted_with_green_provenance_gate():
    d = read()['rounded_v2']
    assert d['status'] in {'ROUNDED_PROFILE_REVALIDATED', 'ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED', 'MISSING_OR_UNREADABLE'}
    assert d['accepted_as_current_rounded_profile'] is (d['status'] == 'ROUNDED_PROFILE_REVALIDATED')
    assert d['report'].endswith('compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1.json')


def test_decision_record_does_not_authorize_strength_loaded_motion_or_manufacturing():
    limits = read()['engineering_decision_limits']
    assert any('not FEA' in item for item in limits)
    assert any('No physical M6' in item for item in limits)
    assert any('continuous motion' in item.lower() for item in limits)
