import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_all_nonempty_four_tongue_contact_subsets_are_enumerated_for_180_groups():
    d = read()
    assert d['method']['group_count'] == 180
    assert d['method']['subsets_per_group'] == 15
    assert d['summary']['total_subsets'] == 2700
    assert len(d['rows']) == 2700
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 2700


def test_subset_counts_cover_one_two_three_and_four_active_tongues():
    by_count = read()['summary_by_active_tongue_count']
    assert {key: value['subset_count'] for key, value in by_count.items()} == {
        '1': 720, '2': 1080, '3': 720, '4': 180,
    }
    assert sum(value['subset_count'] for value in by_count.values()) == 2700


def test_contact_matrix_rank_matches_the_number_of_engaged_support_points():
    by_count = read()['summary_by_active_tongue_count']
    assert by_count['1']['rank_values'] == [3]
    assert by_count['2']['rank_values'] == [5]
    assert by_count['3']['rank_values'] == [6]
    assert by_count['4']['rank_values'] == [6]


def test_every_compatible_subset_closes_the_source_wrench_within_threshold():
    d = read()
    compatible = [row for row in d['rows'] if row['compatible']]
    assert len(compatible) == d['summary']['compatible_subsets']
    assert compatible
    for row in compatible:
        assert row['wrench_residual_norm'] <= row['wrench_compatibility_threshold']
        assert math.isfinite(row['force_equilibrium_residual_n'])
        assert math.isfinite(row['moment_equilibrium_residual_nmm'])


def test_incompatible_subsets_are_reported_without_fabricating_support_reactions():
    d = read()
    incompatible = [row for row in d['rows'] if not row['compatible']]
    assert len(incompatible) == d['summary']['incompatible_subsets']
    assert incompatible
    assert all(row['wrench_residual_norm'] > row['wrench_compatibility_threshold'] for row in incompatible)
    assert all(row['rank'] < 6 for row in incompatible)


def test_compatible_reaction_and_nominal_root_demand_results_are_finite():
    d = read()
    valid = [row for row in d['rows'] if row['compatible']]
    assert all(math.isfinite(row['max_reaction_n']) and row['max_reaction_n'] > 0 for row in valid)
    assert all(math.isfinite(row['max_root_normal_stress_proxy_mpa']) and row['max_root_normal_stress_proxy_mpa'] > 0 for row in valid)
    assert d['worst_compatible_case'] is not None


def test_partial_contact_model_discloses_missing_unilateral_clearance_and_friction():
    d = read()
    assert all(value is False for value in d['authorizations'].values())
    assert any('not a unilateral contact solver' in item for item in d['limitations'])
    assert any('initial gaps, friction and preload' in item for item in d['limitations'])
