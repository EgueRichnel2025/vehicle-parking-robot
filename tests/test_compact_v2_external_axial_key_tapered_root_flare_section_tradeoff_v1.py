import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_section_tradeoff_covers_all_six_requested_root_size_candidates():
    d = read()
    assert d['assumptions']['root_size_scale_levels'] == [0.85, 0.9, 0.95, 1.0, 1.05, 1.1]
    assert d['summary']['candidate_count'] == 6
    assert len(d['rows']) == 6
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 6


def test_each_candidate_reuses_all_180_v3_wrench_groups():
    assert all(row['source_group_count'] == 180 for row in read()['rows'])


def test_candidate_mortise_reliefs_preserve_the_assumed_side_clearance():
    for row in read()['rows']:
        assert abs(row['mortise_entry_relief_x_mm'] - row['root_footprint_x_mm'] - 0.4) < 1e-12
        assert abs(row['mortise_entry_relief_y_mm'] - row['root_footprint_y_mm'] - 0.4) < 1e-12


def test_x_station_web_is_recomputed_for_every_flare_size():
    d = read()
    for row in d['rows']:
        assert abs(row['nominal_web_between_x_station_reliefs_mm'] - (6.0 - row['mortise_entry_relief_x_mm'])) < 1e-12
        assert row['web_positive'] is (row['nominal_web_between_x_station_reliefs_mm'] > 0)
    assert d['summary']['candidate_count_with_positive_web'] == sum(row['web_positive'] for row in d['rows'])


def test_nominal_v1_geometry_is_reproduced_at_unit_scale():
    d = read()
    row = next(row for row in d['rows'] if row['root_section_scale'] == 1.0)
    assert row['root_footprint_x_mm'] == 5.0
    assert row['root_footprint_y_mm'] == 3.0
    assert row['mortise_entry_relief_x_mm'] == 5.4
    assert row['mortise_entry_relief_y_mm'] == 3.4
    assert abs(row['nominal_web_between_x_station_reliefs_mm'] - 0.6) < 1e-12
    assert row['stress_ratio_vs_nominal_scale_1'] == 1.0


def test_all_candidates_report_finite_positive_stiffness_and_section_demands():
    for row in read()['rows']:
        assert math.isfinite(row['beam_kx_normalized']) and row['beam_kx_normalized'] > 0
        assert math.isfinite(row['beam_ky_normalized']) and row['beam_ky_normalized'] > 0
        assert math.isfinite(row['beam_kz_normalized']) and row['beam_kz_normalized'] > 0
        assert math.isfinite(row['max_root_normal_stress_proxy_mpa']) and row['max_root_normal_stress_proxy_mpa'] > 0


def test_force_and_moment_equilibrium_close_for_every_geometry_candidate():
    for row in read()['rows']:
        assert row['max_force_equilibrium_residual_n'] < 1e-7
        assert row['max_moment_equilibrium_residual_nmm'] < 1e-6


def test_tradeoff_screen_does_not_claim_web_strength_or_manufacturing_release():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('no minimum structural or manufacturing web criterion' in x for x in d['limitations'])
    assert any('No local stress concentration' in x for x in d['limitations'])
