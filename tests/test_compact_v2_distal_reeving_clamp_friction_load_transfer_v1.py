import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_clamp_friction_load_transfer_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_clamp_friction_load_transfer_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_clamp_friction_screen_is_parametric_and_non_released():
    data=read()
    assert data['status']=='PARAMETRIC_CLAMP_FRICTION_AND_ROOT_SUPPORT_LOAD_SCREEN_ONLY'
    assert data['case_count']==90
    assert data['geometry_assumptions']['clamp_bolt_count']==4
    assert data['geometry_assumptions']['contact_faces_count']==2
    assert 17.08 < data['geometry_assumptions']['uniform_pressure_mean_friction_radius_mm'] < 17.12
    assert all(value is False for value in data['authorizations'].values())


def test_balanced_reference_load_reproduces_previous_support_stiffness_case():
    row=read()['summary']['100n_per_strand_6t_balanced']
    assert abs(row['max_boom_deflection_mm']-1.5317751978)<1e-6
    assert abs(row['max_boom_stress_mpa']-24.05247813)<1e-6
    assert row['clamp_axial_load_n']==1200.0
    assert row['clamp_torsion_nmm']==0.0
    assert abs(row['required_preload_per_bolt_at_mu0p12_n']-1250.0)<1e-6


def test_high_tension_balanced_case_exceeds_two_mm_boom_screen():
    row=read()['summary']['250n_per_strand_6t_balanced']
    assert row['max_boom_deflection_mm']>2.0
    assert row['clamp_axial_load_n']==3000.0
    assert row['clamp_torsion_nmm']==0.0
    assert abs(row['required_preload_per_bolt_at_mu0p12_n']-3125.0)<1e-6


def test_load_imbalance_increases_clamp_torsion_and_required_preload():
    data=read()['summary']
    balanced=data['250n_per_strand_6t_balanced']
    half=data['250n_per_strand_6t_half_imbalance_retraction_heavy']
    full=data['250n_per_strand_6t_one_side_heavy_retraction']
    assert half['clamp_axial_load_n']==balanced['clamp_axial_load_n']
    assert full['clamp_axial_load_n']==balanced['clamp_axial_load_n']
    assert 0.0 < half['clamp_torsion_nmm'] < full['clamp_torsion_nmm']
    assert half['required_preload_per_bolt_at_mu0p12_n'] > balanced['required_preload_per_bolt_at_mu0p12_n']
    assert full['required_preload_per_bolt_at_mu0p12_n'] > half['required_preload_per_bolt_at_mu0p12_n']
    assert full['retraction_boom_deflection_mm'] > 2.0


def test_load_screen_csv_has_all_ninety_cases_and_friction_columns():
    assert CSV.is_file() and CSV.stat().st_size>10000
    with CSV.open(newline='',encoding='utf-8') as f:
        reader=csv.DictReader(f)
        rows=list(reader)
        assert len(rows)==90
        assert 'required_preload_per_bolt_mu0.12_n' in reader.fieldnames
        assert 'linear_friction_utilization_mu0.12_preload4kn' in reader.fieldnames


def test_no_positive_stop_or_friction_parameters_are_claimed_as_selected():
    data=read()
    limitations=' '.join(data['limitations']).lower()
    assert 'no positive axial stop' in limitations
    assert 'no bolt grade' in limitations
    assert 'no bolt grade' in limitations
    assert data['authorizations']['positive_axial_stop_designed'] is False
    assert data['authorizations']['bolt_preload_selected'] is False
    assert data['authorizations']['friction_coefficient_measured'] is False
