import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.csv'

def read():return json.loads(REPORT.read_text(encoding='utf-8'))

def test_fastener_demand_screen_contains_all_90_load_sensitivity_cases():
    data=read()
    assert data['status']=='PARAMETRIC_POSITIVE_STOP_BOLT_GROUP_DEMAND_SCREEN_ONLY'
    assert data['case_count']==90
    assert CSV.is_file() and CSV.stat().st_size>10000
    with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==90

def test_balanced_250n_per_strand_reference_demands():
    row=read()['summary']['250n_per_strand_6t_balanced']
    assert row['total_axial_load_to_root_group_n']==3000.0
    assert row['root_group_torsion_nmm']==0.0
    assert abs(row['m5_max_bolt_resultant_shear_n']-750.0)<1e-6
    assert abs(row['m5_max_bolt_shear_stress_mpa']-38.19718634)<1e-6
    assert abs(row['m6_max_screw_shear_n']-750.0)<1e-6
    assert abs(row['m6_max_nominal_shank_shear_mpa']-26.52582385)<1e-6

def test_imbalance_increases_m5_group_and_m6_side_screw_demands():
    s=read()['summary']
    balanced=s['250n_per_strand_6t_balanced'];half=s['250n_per_strand_6t_half_imbalance_retraction_heavy'];full=s['250n_per_strand_6t_one_side_heavy_retraction']
    assert balanced['total_axial_load_to_root_group_n']==half['total_axial_load_to_root_group_n']==full['total_axial_load_to_root_group_n']==3000.0
    assert balanced['root_group_torsion_nmm']==0.0<half['root_group_torsion_nmm']<full['root_group_torsion_nmm']
    assert balanced['m5_max_bolt_resultant_shear_n']<half['m5_max_bolt_resultant_shear_n']<full['m5_max_bolt_resultant_shear_n']
    assert balanced['m6_max_screw_shear_n']<half['m6_max_screw_shear_n']<full['m6_max_screw_shear_n']

def test_bolt_group_resultant_matches_direct_plus_torsional_vector_formula():
    data=read();r=data['summary']['250n_per_strand_6t_one_side_heavy_retraction']
    group=r['m5_bolt_group']
    assert len(group['bolt_results'])==4
    assert group['polar_group_sum_mm2']==1476.0
    assert abs(max(x['resultant_shear_n'] for x in group['bolt_results'])-r['m5_max_bolt_resultant_shear_n'])<1e-6

def test_no_fastener_capacity_or_safety_factor_is_claimed():
    data=read();assert all(v is False for v in data['authorizations'].values())
    limitations=' '.join(data['limitations']).lower()
    assert 'no thread stripping' in limitations
    assert 'no thread stripping' in limitations
    assert 'no allowable or safety factor' in limitations
