import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_v3_fit_screen_uses_the_shifted_v3_base_geometry():
    d = read()
    assert d['source_geometry_report'].endswith('compact_v2_external_axial_key_cap_interlock_study_v3_base.json')
    assert d['geometry']['tongue_y_centres_mm'] == [-29.5, 29.5]
    assert d['geometry']['tongue_size_mm'] == [4.0, 2.0, 2.55]
    assert d['geometry']['mortise_size_mm'] == [4.4, 2.4, 2.8]


def test_v3_fit_sweep_covers_position_and_size_tolerances_for_each_axis():
    d = read()
    assert d['case_count'] == 3 * 7 * 6 == 126
    with CSV.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 126
    assert {r['axis'] for r in rows} == {'X', 'Y', 'Z'}


def test_combined_worst_case_gap_equations_are_explicit_and_correct():
    d = read()
    row = next(r for r in d['rows'] if r['axis'] == 'Z'
               and r['independent_feature_position_tolerance_plus_minus_mm'] == 0.01
               and r['independent_feature_size_tolerance_plus_minus_mm'] == 0.01)
    assert row['nominal_one_sided_gap_mm'] == 0.125
    assert row['worst_case_minimum_one_sided_gap_mm'] == 0.095
    assert row['worst_case_maximum_one_sided_gap_mm'] == 0.155
    assert row['worst_case_gap_spread_between_interfaces_mm'] == 0.06


def test_loose_position_and_size_tolerances_can_create_z_interference():
    row = next(r for r in read()['rows'] if r['axis'] == 'Z'
               and r['independent_feature_position_tolerance_plus_minus_mm'] == 0.05
               and r['independent_feature_size_tolerance_plus_minus_mm'] == 0.05)
    assert row['worst_case_minimum_one_sided_gap_mm'] == -0.025
    assert row['interference_possible'] is True


def test_candidate_common_tolerance_pairs_meet_all_axis_noninterference_and_spread_target():
    d = read()
    candidates = d['candidate_common_tolerance_pairs_meeting_no_interference_and_0p05mm_spread']
    assert candidates
    assert all(min(c['minimum_gap_by_axis_mm'].values()) >= 0 for c in candidates)
    assert all(c['worst_case_gap_spread_mm'] <= 0.05 for c in candidates)


def test_fit_tolerance_screen_does_not_release_manufacturing_or_equal_load_sharing():
    assert all(v is False for v in read()['authorizations'].values())
