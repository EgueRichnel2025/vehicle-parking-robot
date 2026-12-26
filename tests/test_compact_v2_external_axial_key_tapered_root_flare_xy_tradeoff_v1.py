import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_xy_tradeoff_covers_nine_independent_width_and_thickness_candidates():
    d = read()
    assert d['assumptions']['root_x_scale_levels'] == [0.9, 1.0, 1.1]
    assert d['assumptions']['root_y_scale_levels'] == [0.9, 1.0, 1.1]
    assert d['summary']['candidate_count'] == 9
    assert len(d['rows']) == 9
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 9


def test_nominal_xy_candidate_reproduces_v1_root_footprint_and_mortise_web():
    row = next(r for r in read()['rows'] if r['root_x_scale'] == r['root_y_scale'] == 1.0)
    assert row['root_footprint_x_mm'] == 5.0
    assert row['root_footprint_y_mm'] == 3.0
    assert row['relief_x_mm'] == 5.4
    assert row['relief_y_mm'] == 3.4
    assert math.isclose(row['remaining_x_web_mm'], 0.6, abs_tol=1e-12)
    assert row['stress_ratio_vs_nominal'] == 1.0


def test_x_station_web_changes_only_with_root_x_dimension():
    rows = read()['rows']
    for row in rows:
        assert math.isclose(row['remaining_x_web_mm'], 6.0 - row['relief_x_mm'], abs_tol=1e-12)
    for x_scale in (0.9, 1.0, 1.1):
        web_values = {r['remaining_x_web_mm'] for r in rows if r['root_x_scale'] == x_scale}
        assert len(web_values) == 1
    web_by_x = {x: next(r['remaining_x_web_mm'] for r in rows if r['root_x_scale'] == x) for x in (0.9, 1.0, 1.1)}
    assert web_by_x[0.9] > web_by_x[1.0] > web_by_x[1.1]


def test_each_candidate_has_positive_anisotropic_stiffness_and_finite_load_demand():
    for row in read()['rows']:
        for key in ('beam_kx_normalized', 'beam_ky_normalized', 'beam_kz_normalized'):
            assert math.isfinite(row[key]) and row[key] > 0
        assert math.isfinite(row['max_root_normal_stress_proxy_mpa'])
        assert row['max_root_normal_stress_proxy_mpa'] > 0
        assert math.isfinite(row['max_reaction_n']) and row['max_reaction_n'] > 0


def test_force_and_moment_equilibrium_close_for_all_xy_design_candidates():
    for row in read()['rows']:
        assert row['max_force_residual_n'] < 1e-7
        assert row['max_moment_residual_nmm'] < 1e-6


def test_xy_tradeoff_does_not_claim_allowables_web_strength_or_release():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('not a structural web allowable' in item for item in d['limitations'])
    assert any('No local stress concentration' in item for item in d['limitations'])
