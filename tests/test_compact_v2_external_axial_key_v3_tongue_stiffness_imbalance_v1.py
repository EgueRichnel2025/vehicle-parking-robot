import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_stiffness_sweep_uses_all_v3_cheek_group_wrenches_and_81_patterns():
    d = read()
    assert d['source_group_report'].endswith('compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json')
    assert d['sweeps']['source_group_count'] == 180
    assert d['sweeps']['stiffness_patterns_per_group'] == 81
    assert d['sweeps']['rows'] == 14580
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 14580


def test_equal_stiffness_reproduces_the_existing_v3_group_screen_exactly():
    d = read()
    assert d['summary']['max_equal_stiffness_reproduction_error_mpa'] == 0.0
    assert d['summary_by_max_to_min_stiffness_ratio']['1']['max_root_normal_stress_proxy_mpa'] == 444.4785201075855


def test_ratio_groups_cover_all_assignments_and_report_sensible_case_counts():
    s = read()['summary_by_max_to_min_stiffness_ratio']
    assert s['1']['pattern_rows'] == 540
    assert s['2']['pattern_rows'] == 5040
    assert s['4']['pattern_rows'] == 9000


def test_relative_stiffness_variation_preserves_static_equilibrium():
    d = read()
    assert d['summary']['max_force_equilibrium_error_n'] < 1e-8
    assert d['summary']['max_moment_equilibrium_error_nmm'] < 1e-7


def test_four_to_one_stiffness_ratio_can_raise_root_demand_above_equal_stiffness():
    d = read()
    worst = d['worst_case']
    assert worst['max_to_min_stiffness_ratio'] == 4.0
    assert abs(worst['max_root_normal_stress_proxy_mpa'] - 653.5611426798935) < 1e-8
    assert worst['root_normal_stress_amplification_vs_equal'] > 1.4
    assert d['summary']['max_amplification_vs_equal'] > 1.5


def test_max_amplification_case_is_recorded_separately_from_max_absolute_demand():
    w = read()['max_amplification_case']
    assert w['max_to_min_stiffness_ratio'] == 4.0
    assert w['k_tongue_1'] == 0.5
    assert w['k_tongue_2'] == 2.0
    assert w['k_tongue_3'] == 0.5
    assert w['k_tongue_4'] == 2.0
    assert abs(w['root_normal_stress_amplification_vs_equal'] - 1.5798566411348933) < 1e-10


def test_stiffness_inputs_remain_unmeasured_and_release_flags_false():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('not measured' in x.lower() for x in d['limitations'])
