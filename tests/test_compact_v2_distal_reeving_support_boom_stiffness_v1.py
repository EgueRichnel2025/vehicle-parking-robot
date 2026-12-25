import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_support_boom_stiffness_v1.py'
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_support_boom_stiffness_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_support_boom_stiffness_sweep_v1.csv'
spec=importlib.util.spec_from_file_location('distal_support_boom_stiffness',SCRIPT)
module=importlib.util.module_from_spec(spec);assert spec and spec.loader;spec.loader.exec_module(module)

def test_current_8x8_boom_stiffness_is_reported_for_both_spans():
    report,_=module.build_report();summary=report['summary']
    assert summary['8x8_retraction_boom_deflection_at_10n_per_strand_and_6t_reaction_mm']>1.0
    assert summary['8x8_retraction_boom_stress_at_10n_per_strand_and_6t_reaction_mpa']>0.0
    assert summary['8x8_retraction_boom_deflection_at_25n_per_strand_and_6t_reaction_mm']>2.0

def test_load_sweep_is_parameterized_not_a_claim_about_actual_cable_tension():
    report,_=module.build_report();load=report['load_sweep']
    assert load['rope_tension_per_strand_n']==[5.0,10.0,25.0,50.0,100.0,250.0]
    assert load['block_reaction_multipliers']==[2.0,4.0,6.0]
    assert load['parallel_boom_counts']==[1,2,4]
    assert report['model']['block_force_eccentricity_mm']==16.0

def test_required_section_sizing_reports_both_deflection_and_stress_constraints():
    report,_=module.build_report();rows=report['required_section_sizing']
    assert len(rows)==2*6*3
    for row in rows:
        assert row['min_square_side_for_1mm_deflection_mm']>=row['min_square_side_for_2mm_deflection_mm']
        assert row['min_square_side_for_150mpa_stress_mm']>0.0

def test_no_material_or_support_section_is_approved():
    report,_=module.build_report()
    assert report['status']=='PARAMETRIC_ECCENTRIC_CANTILEVER_STIFFNESS_SCREEN_ONLY'
    assert all(value is False for value in report['authorizations'].values())
    assert 'actual fixed-block reaction vector' in ' '.join(report['limitations'])
    assert REPORT.is_file() and CSV.is_file()
    disk=json.loads(REPORT.read_text(encoding='utf-8'))
    assert disk['authorizations']['support_boom_section_selected'] is False
