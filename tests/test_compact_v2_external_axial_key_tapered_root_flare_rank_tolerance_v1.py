import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.csv'
PARTIAL = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.json'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_rank_tolerance_study_covers_all_2700_partial_contact_subsets():
    d = read()
    assert d['subset_count'] == 2700
    assert d['relative_rank_tolerances'] == [1e-12, 1e-10, 1e-8]
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 2700


def test_rank_values_are_stable_across_three_relative_svd_thresholds():
    d = read()
    assert d['classification_consistency']['rank_invariant'] is True
    for row in d['rows']:
        assert row['rank_1e-12'] == row['rank_1e-10'] == row['rank_1e-08']


def test_wrench_compatibility_labels_are_stable_across_three_rank_tolerances():
    d = read()
    assert d['classification_consistency']['wrench_compatibility_invariant'] is True
    for row in d['rows']:
        assert row['compatible_1e-12'] == row['compatible_1e-10'] == row['compatible_1e-08']


def test_default_threshold_reproduces_partial_contact_summary_counts():
    d = read()
    partial = json.loads(PARTIAL.read_text(encoding='utf-8'))
    default = d['summaries_by_rank_tolerance']['1e-10']
    assert default['compatible_count'] == partial['summary']['compatible_subsets']
    assert default['incompatible_count'] == partial['summary']['incompatible_subsets']


def test_rank_pattern_matches_one_two_three_and_four_support_geometry():
    d = read()['summaries_by_rank_tolerance']['1e-10']['rank_counts_by_active_support_count']
    assert set(d['1']) == {'3'}
    assert set(d['2']) == {'5'}
    assert set(d['3']) == {'6'}
    assert set(d['4']) == {'6'}


def test_tolerance_study_does_not_claim_physical_contact_validation():
    d = read()
    assert d['all_checks_passed'] is True
    assert any('not a physical contact model' in item for item in d['limitations'])
    assert any('does not resolve unilateral contact' in item for item in d['limitations']) or any('initial gaps' in item for item in d['limitations'])
