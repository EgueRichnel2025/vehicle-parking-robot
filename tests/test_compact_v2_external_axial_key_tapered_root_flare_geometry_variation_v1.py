import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_geometry_sensitivity_uses_180_v3_source_groups_and_81_patterns():
    d = read()
    assert d['sweeps']['source_group_count'] == 180
    assert d['sweeps']['geometry_patterns_per_group'] == 81
    assert d['sweeps']['total_rows'] == 14580
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 14580


def test_geometry_scale_levels_are_explicit_and_all_three_ratio_classes_are_present():
    d = read()
    assert d['geometry']['geometry_scale_levels'] == [0.95, 1.0, 1.05]
    counts = d['sweeps']['configuration_counts_by_max_min_scale_ratio']
    assert counts == {'1.000000': 540, '1.050000': 2520, '1.052632': 2520, '1.105263': 9000}
    assert set(d['summary_by_geometry_scale_ratio']) == set(counts)


def test_geometry_derived_stiffness_uses_directional_bending_shear_and_axial_compliance():
    d = read()
    assert 'bending' in d['model']['per_tongue_stiffness']
    assert 'axial' in d['model']['per_tongue_stiffness']
    assert 'transverse shear' in d['model']['per_tongue_stiffness']
    assert d['model']['poisson_ratio_assumption'] == 0.30
    assert d['model']['shear_correction_assumption'] == 5.0 / 6.0


def test_equal_geometry_baseline_is_distinguished_from_the_older_v3_reaction_split():
    d = read()
    delta = d['summary']['max_delta_vs_original_v3_equal_isotropic_reactions_n']
    assert math.isfinite(delta) and delta > 1e-6
    assert any('not expected to match' in item for item in d['limitations'])


def test_all_geometry_variants_preserve_force_and_moment_equilibrium():
    s = read()['summary']
    assert s['max_force_equilibrium_residual_n'] < 1e-7
    assert s['max_moment_equilibrium_residual_nmm'] < 1e-6


def test_each_case_has_a_finite_positive_reaction_and_section_demand():
    d = read()
    assert math.isfinite(d['summary']['max_root_normal_stress_proxy_mpa'])
    assert d['summary']['max_root_normal_stress_proxy_mpa'] > 0
    assert d['summary']['max_reaction_n'] > 0
    assert d['summary']['max_stress_amplification_vs_equal_geometry'] > 0
    assert d['worst_case']['max_to_min_geometry_scale_ratio'] >= 1.0
    assert d['maximum_amplification_case']['stress_amplification_vs_equal_geometry'] > 0


def test_model_does_not_claim_measured_tolerances_material_capacity_or_release():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('not selected drawing tolerances' in x for x in d['limitations'])
    assert any('not FEA' in x for x in d['limitations'])
