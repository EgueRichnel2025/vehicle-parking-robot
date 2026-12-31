import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1.json'
VALIDATION = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1_validation.json'


def load(path):
    return json.loads(path.read_text())


def test_eight_shaft_extension_probes_clear_all_closed_solids():
    data = load(REPORT)
    summary = data['summary']
    assert summary['output_shafts'] == 8
    assert summary['extension_probe_count'] == 8
    assert summary['closed_manifold_neighbour_checks'] == 72
    assert summary['closed_manifold_positive_intersections'] == 0
    assert summary['closed_manifold_boolean_errors'] == 0
    assert summary['all_closed_manifold_checks_clear'] is True
    assert data['source_scene_unchanged'] is True
    assert data['source_scene_sha256_before'] == data['source_scene_sha256_after']


def test_extension_reaches_eight_millimetres_beyond_each_spider_cap():
    data = load(REPORT)
    assert len(data['sites']) == 8
    for site in data['sites']:
        assert 3.60 < site['extension_to_cap_outer_face_mm'] < 3.64
        assert site['maximum_probe_protrusion_beyond_cap_mm'] == 8.0
        assert 11.60 < site['extension_length_to_max_probe_end_mm'] < 11.64
        assert 1.24 < site['cap_axial_bbox_thickness_mm'] < 1.26
        assert any('MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP' in x['object']
                   and x['exact_boolean']['classification'] == 'NO_POSITIVE_VOLUME_INTERSECTION'
                   for x in site['neighbour_checks'])


def test_legacy_open_base_proxy_intersections_are_preexisting_and_ambiguous():
    data = load(REPORT)
    assert data['summary']['legacy_open_proxy_baseline_checks'] == 4
    assert data['summary']['legacy_open_proxy_baseline_positive_intersections'] == 4
    assert data['summary']['open_proxy_positive_intersections'] == 4
    assert all(not x['legacy_proxy_topology']['closed_manifold']
               for x in data['legacy_open_proxy_baseline_checks'])
    assert all(x['interpretation'] == 'PREEXISTING_INTERSECTION_WITH_OPEN_NONMANIFOLD_PROXY_AMBIGUOUS'
               for x in data['legacy_open_proxy_baseline_checks'])
    assert all(x['interpretation'] == 'OPEN_OR_NONMANIFOLD_PROXY_BOOLEAN_AMBIGUOUS'
               for x in data['candidate_object_checks']
               if x['interpretation'] != 'CLOSED_SOLID_EXACT_BOOLEAN')


def test_independent_reopen_validator_rechecks_all_closed_solids():
    data = load(VALIDATION)
    assert data['status'] == 'INDEPENDENT_REOPEN_VALIDATION_PASSED_CLOSED_SOLIDS_ONLY'
    assert data['extension_probes_recreated'] == 8
    assert data['closed_manifold_exact_checks'] == 72
    assert data['positive_intersections'] == 0
    assert data['boolean_errors'] == 0
    assert data['all_closed_manifold_checks_clear'] is True
    assert len(data['legacy_open_proxy_baseline_checks']) == 4
    assert data['legacy_open_proxy_baseline_positive_intersections'] == 4
    assert all(x['baseline_shaft_intersection']['classification'] == 'POSITIVE_VOLUME_INTERSECTION'
               for x in data['legacy_open_proxy_baseline_checks'])
    assert data['source_scene_unchanged'] is True


def test_no_retention_feature_or_manufacturing_release_is_selected():
    decision = load(REPORT)['decision']
    assert decision['shaft_extension_selected'] is False
    assert decision['shaft_diameter_or_fit_selected'] is False
    assert decision['retention_groove_thread_or_nut_selected'] is False
    assert decision['assembly_sequence_validated'] is False
