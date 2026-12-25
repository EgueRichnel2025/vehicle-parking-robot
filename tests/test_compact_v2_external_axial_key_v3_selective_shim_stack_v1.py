import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_selective_shim_stack_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_selective_shim_stack_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_v3_shim_screen_uses_v3_combined_fit_tolerance_report():
    d = read()
    assert d['source_fit_tolerance_report'].endswith('compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.json')
    assert d['sweeps']['rows'] == 768
    assert d['sweeps']['configurations'] == 256
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 768


def test_v3_shim_screen_records_illustrative_all_axis_candidate():
    d = read()
    c = d['illustrative_candidate']
    assert c['position_tolerance_plus_minus_mm'] == 0.05
    assert c['size_tolerance_plus_minus_mm'] == 0.01
    assert c['shim_increment_mm'] == 0.025
    assert c['measurement_uncertainty_plus_minus_mm'] == 0.005
    assert c['all_axes_fit_without_interference'] is True
    assert c['all_axes_meet_0p05mm_residual_target'] is True


def test_v3_shim_candidate_stack_and_residual_are_calculated_per_axis():
    c = read()['illustrative_candidate']
    assert c['maximum_safe_shim_stack_by_axis_mm'] == {'X': 0.3, 'Y': 0.3, 'Z': 0.225}
    assert c['conservative_residual_by_axis_mm'] == {'X': 0.035, 'Y': 0.035, 'Z': 0.035}


def test_residual_bound_is_one_increment_plus_twice_measurement_uncertainty():
    rows = [r for r in read()['rows'] if r['position_tolerance_plus_minus_mm'] == 0.05
            and r['size_tolerance_plus_minus_mm'] == 0.01 and r['shim_increment_mm'] == 0.025]
    assert rows
    assert all(abs(r['conservative_residual_backlash_mm'] - (0.025 + 2*r['measurement_uncertainty_plus_minus_mm'])) < 1e-12 for r in rows)


def test_coarse_increment_and_uncertainty_can_miss_internal_residual_target():
    group = next(g for g in read()['groups'] if g['position_tolerance_plus_minus_mm'] == 0.05
                 and g['size_tolerance_plus_minus_mm'] == 0.01
                 and g['shim_increment_mm'] == 0.05
                 and g['measurement_uncertainty_plus_minus_mm'] == 0.01)
    assert group['all_axes_fit_without_interference'] is True
    assert group['all_axes_meet_0p05mm_residual_target'] is False
    assert set(group['conservative_residual_by_axis_mm'].values()) == {0.07}


def test_negative_minimum_gap_cannot_be_corrected_with_positive_shims():
    row = next(r for r in read()['rows'] if r['axis'] == 'Z'
               and r['position_tolerance_plus_minus_mm'] == 0.075
               and r['size_tolerance_plus_minus_mm'] == 0.025
               and r['shim_increment_mm'] == 0.025
               and r['measurement_uncertainty_plus_minus_mm'] == 0.005)
    assert row['worst_case_minimum_gap_mm'] == -0.05
    assert row['interference_possible_before_shim'] is True
    assert row['requires_rework_or_rejection_for_interference'] is True


def test_shim_screen_does_not_select_hardware_or_release_structure():
    d = read()
    assert len(d['candidate_configurations_meeting_all_axis_target']) == 84
    assert all(v is False for v in d['authorizations'].values())
