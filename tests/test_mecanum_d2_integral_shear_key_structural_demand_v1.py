"""Tests for the current D2 Mecanum key torque-demand and one-mission spectrum screen."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'simulation/experiments/mechanical-design/screen_compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.py'
_spec=importlib.util.spec_from_file_location('d2_key_screen',SCRIPT)
_module=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
rainflow_four_point=_module.rainflow_four_point

REPORT=ROOT/'simulation/results/compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.json'
DOC=ROOT/'docs/mechanical/compact-v2-mecanum-d2-integral-shear-key-structural-demand-v1.md'
REGISTER=ROOT/'docs/project/project-task-register-v1.csv'


def data():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_current_d2_geometry_is_reconciled_to_the_saved_reports():
    r=data();g=r['geometry']
    assert r['status']=='D2_TORQUE_ONLY_STRUCTURAL_DEMAND_SCREEN_COMPLETE_NOT_CAPACITY'
    assert g['dimension_state']=='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO'
    assert abs(g['key_radial_length_mm']-5.15)<1e-12
    assert abs(g['key_tangential_width_mm']-3.15)<1e-12
    assert abs(g['male_projection_mm']-1.10)<1e-12
    assert abs(g['actual_fill_start_q_mm']-0.191)<1e-12
    assert abs(g['straight_flank_engagement_below_fill_transition_mm']-0.909)<1e-12
    assert abs(g['projected_flank_bearing_area_mm2']-4.68135)<1e-8
    assert g['nominal_side_clearance_per_side_mm']==0.0
    assert r['authorizations']['D2_geometry_reconciled_to_source_reports'] is True


def test_all_torque_cases_satisfy_equilibrium_and_proxies():
    r=data();g=r['geometry'];radius=g['key_pitch_radius_mm']
    assert [x['applied_wheel_output_torque_nm'] for x in r['scenarios']] == [
        r['baseline_torque']['nominal_mission_peak_wheel_output_torque_nm']*x for x in (1.0,1.5,2.0)]
    for scenario in r['scenarios']:
        assert [x['keys_assumed_engaged'] for x in scenario['assumed_key_engagement_cases']]==[1,2,4,9]
        for row in scenario['assumed_key_engagement_cases']:
            force=row['tangential_force_per_key_n']
            torque_rebuilt=force*row['keys_assumed_engaged']*radius/1000
            assert abs(torque_rebuilt-row['applied_wheel_output_torque_nm'])<1e-10
            assert abs(row['average_projected_flank_pressure_mpa']-force/g['projected_flank_bearing_area_mm2'])<1e-10
            assert abs(row['average_root_direct_shear_mpa']-force/g['root_shear_area_mm2'])<1e-10
            assert abs(row['nominal_root_bending_stress_uniform_flank_mpa']-
                       row['root_bending_moment_uniform_flank_nmm']/g['rectangular_root_section_modulus_mm3'])<1e-10


def test_two_times_one_key_case_is_only_a_demand_proxy():
    r=data();row=r['scenarios'][-1]['assumed_key_engagement_cases'][0]
    assert abs(row['tangential_force_per_key_n']-220.2837363778465)<1e-8
    assert abs(row['average_projected_flank_pressure_mpa']-47.0556007087371)<1e-6
    assert abs(row['average_root_direct_shear_mpa']-13.5789)<1e-3
    assert abs(row['nominal_root_bending_stress_uniform_flank_mpa']-16.696)<1e-3
    assert abs(row['nominal_root_bending_stress_tip_edge_bound_mpa']-28.451)<1e-3
    assert row['local_peak_stress_mpa'] is None
    assert 'not local peak stresses or capacities' in row['interpretation']


def test_rainflow_algorithm_counts_known_simple_sequence():
    cycles=rainflow_four_point([0.0,1.0,0.0,1.0,0.0])
    assert len(cycles)==4
    assert all(abs(x['range']-1.0)<1e-12 for x in cycles)
    assert all(x['count']==0.5 for x in cycles)
    assert abs(sum(x['count'] for x in cycles)-2.0)<1e-12


def test_one_mission_spectrum_is_sparse_and_not_a_life_prediction():
    r=data();s=r['mission_torque_spectrum']
    assert s['status']=='ONE_SIMULATED_NOMINAL_MISSION_SPECTRUM_EXTRACTED_NOT_LIFE_PREDICTION'
    assert s['full_mission_logged_rows']==919
    for wheel in s['wheels'].values():
        assert wheel['sample_count']==126
        assert abs(wheel['sample_interval_s']-0.02)<1e-12
        assert abs(wheel['recorded_active_segment_duration_s']-2.5)<1e-12
        assert wheel['mission_phases_with_torque_samples']==['TRANSPORT','WAIT_FOR_PARKING_SURFACE']
        assert wheel['torque_sign_reversals']==0
        assert wheel['rainflow_cycle_count_equivalent']>0
        assert abs(sum(wheel['rainflow_range_histogram_equivalent_cycles'].values())-
                   wheel['rainflow_cycle_count_equivalent'])<1e-10
        for cycle in wheel['rainflow_cycles']:
            assert cycle['one_key_nominal_root_bending_range_uniform_flank_mpa']>=0
    fatigue=r['fatigue_status']
    assert fatigue['one_synthetic_nominal_mission_torque_history_available'] is True
    assert fatigue['full_service_torque_spectrum_available'] is False
    assert fatigue['fatigue_life_cycles'] is None
    assert fatigue['fatigue_damage_or_life_prediction'] is None


def test_material_multiaxial_and_release_gaps_are_not_hidden():
    r=data()
    assert r['material_status']['material_selected'] is False
    assert r['material_status']['yield_strength_mpa'] is None
    assert r['vertical_and_multiaxial_load_context']['vertical_load_allocated_to_keys'] is False
    assert r['baseline_torque']['wheel_output_torque_limit_configured'] is False
    a=r['authorizations']
    for key in ('local_contact_pressure_validated','root_local_stress_validated','material_allowables_selected',
                'fatigue_validated','joint_strength_validated','structural_release','manufacturing_release',
                'loaded_operation_authorized'):
        assert a[key] is False
    assert '47,1 MPa' in DOC.read_text(encoding='utf-8')
    assert '36,914 MPa' in DOC.read_text(encoding='utf-8')
    assert 'BLOCKED' in DOC.read_text(encoding='utf-8')


def test_rob02_remains_blocked_and_evidence_is_registered():
    import csv
    with REGISTER.open(newline='',encoding='utf-8-sig') as f:
        row=next(x for x in csv.DictReader(f) if x['id']=='ROB-02')
    assert row['statut']=='BLOCKED'
    assert 'compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.json' in row['preuves_et_limites']
