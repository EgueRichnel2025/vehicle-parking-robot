"""Regression tests for the Mecanum output-shaft and hub coupling geometry screen."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json'
DOC=ROOT/'docs/mechanical/compact-v2-mecanum-output-hub-coupling-study-v1.md'
REGISTER=ROOT/'docs/project/project-task-register-v1.csv'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'


def data():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_all_eight_output_shaft_and_hub_proxy_pairs_exist():
    r=data();g=r['current_interface']
    assert r['status']=='OUTPUT_SHAFT_AND_HUB_ENVELOPES_FOUND_COUPLINGS_UNDEFINED_GEOMETRY_SCREEN_ONLY'
    assert r['counts']['shaft']==8 and r['counts']['hub']==8
    assert r['counts']['monoblock']==16 and r['counts']['gearbox']==8
    assert g['continuous_output_shaft_object_exists'] is True
    assert g['real_motor_gearbox_output_shaft_exists_in_scene'] is False
    assert g['corner_count']==8 and g['all_corners_share_same_nominal_interface'] is True
    assert abs(g['minimum_current_shaft_hub_axial_overlap_mm']-8.0)<2e-4
    assert abs(g['current_shaft_hub_radial_clearance_mm']-0.1)<1e-3
    assert abs(g['current_hub_sideplate_radial_clearance_mm']-0.1)<1e-3


def test_hub_does_not_reach_monoblock_annular_ring():
    r=data();g=r['current_interface']
    assert abs(g['current_hub_to_spider_radial_gap_mm']-0.6)<1e-3
    assert abs(g['current_hub_to_spider_axial_gap_mm']-0.37093)<1e-4
    assert abs(g['current_spider_radial_wall_mm']-2.9)<1e-8
    assert abs(g['current_spider_web_outboard_thickness_mm']-2.0)<1e-4
    for row in r['per_corner_geometry']:
        assert abs(row['shaft_hub_axial_overlap_mm']-8.0)<2e-4
        assert abs(row['hub_outboard_end_to_monoblock_base_gap_mm']-0.37093)<1e-4
        assert row['monoblock_drive_ring']['hub_spider_contact_exists_in_current_proxy'] is False


def test_parallel_key_reference_case_and_short_length_are_reconciled():
    r=data();k=r['candidate_A_keyed_shaft_to_hub']
    assert k['parallel_key_section_b_x_h_mm']==[6.0,6.0]
    assert k['tabulated_minimum_key_length_mm']==14.0
    assert abs(k['current_hub_shaft_engagement_mm']-8.0)<2e-4
    assert abs(k['key_length_shortfall_vs_tabulated_minimum_mm']-6.0)<2e-4
    assert abs(k['hub_radial_wall_after_nominal_keyway_mm']-5.1)<1e-3
    rows=k['nominal_demand_cases']
    at_2x_short=next(x for x in rows if x['torque_nm']>7 and x['effective_key_length_mm']==8.0)
    at_2x_long=next(x for x in rows if x['torque_nm']>7 and x['effective_key_length_mm']==14.0)
    assert abs(at_2x_short['nominal_key_shear_demand_mpa']-14.60214)<1e-4
    assert abs(at_2x_short['nominal_key_bearing_demand_mpa']-29.20428)<1e-4
    assert abs(at_2x_long['nominal_key_shear_demand_mpa']-8.34408)<1e-4
    assert abs(at_2x_long['nominal_key_bearing_demand_mpa']-16.68816)<1e-4
    assert 'nominal diameter' in k['critical_nominal_diameter_boundary_note']


def test_six_dog_candidate_demands_keep_unequal_load_sharing_sensitivity():
    r=data();b=r['candidate_B_six_lug_hub_to_monoblock']
    assert b['status']=='GEOMETRY_CONCEPT_ONLY_NOT_BUILT_OR_SELECTED'
    assert b['proposed_lug_count']==6
    assert abs(b['proposed_step_spigot_od_mm']-39.2)<1e-9
    assert abs(b['proposed_spigot_axial_engagement_mm']-2.0)<1e-4
    assert abs(b['remaining_monoblock_radial_ligament_after_slot_mm']-1.9)<1e-9
    case=next(x for x in b['torque_demand_sensitivity'] if x['torque_nm']>7)
    vals={x['assumed_lugs_engaged']:x for x in case['engagement_sensitivity']}
    assert abs(vals[1]['average_projected_flank_pressure_mpa']-191.7893)<1e-3
    assert abs(vals[6]['average_projected_flank_pressure_mpa']-31.9649)<1e-3
    assert case['interpretation'].startswith('Tangential flank-pressure demand only')


def test_press_fit_and_fastener_circle_are_only_screened_not_selected():
    r=data();c=r['candidate_C_cylindrical_press_fit_sensitivity'];f=r['fastener_circle_geometry_screen']
    assert c['status']=='FRICTION_PRESSURE_SENSITIVITY_ONLY_NOT_A_FIT_SPECIFICATION'
    pressures={x['assumed_friction_coefficient']:x['required_uniform_interface_pressure_at_2x_torque_mpa'] for x in c['required_uniform_contact_pressure_mpa_by_assumed_mu']}
    assert abs(pressures[0.1]-15.9708)<1e-3
    assert abs(pressures[0.2]-7.9854)<1e-3
    assert abs(f['monoblock_annular_radial_width_mm']-2.9)<1e-9
    assert abs(f['M3_hole_exceeds_annular_radial_width_mm']-0.5)<1e-9
    assert abs(f['remaining_radial_ligament_each_side_for_centered_M2_hole_mm']-0.35)<1e-9


def test_din471_retention_package_does_not_fit_as_a_simple_external_addition():
    r=data();x=r['axial_retention_screen']
    assert abs(x['required_shaft_projection_beyond_hub_face_mm']-2.8)<1e-9
    assert abs(x['available_projection_inside_44mm_reference_wheel_width_mm']-1.62906)<1e-4
    assert abs(x['projection_shortfall_mm']-1.17094)<1e-4
    assert 'not selected hardware or thrust capacity' in x['interpretation']


def test_no_coupling_or_structural_release_is_authorized_and_rob02_blocked():
    r=data();a=r['authorizations']
    assert a['continuous_output_shaft_proxy_identified'] is True
    for key in ('physical_gearbox_output_defined','shaft_hub_torque_coupling_defined','hub_monoblock_torque_coupling_defined',
                'axial_retention_defined','coupling_candidate_selected','strength_capacity_validated',
                'structural_release','manufacturing_release','loaded_operation_authorized'):
        assert a[key] is False
    assert r['source_scene_unchanged'] is True
    text=DOC.read_text(encoding='utf-8')
    for phrase in ('8,000 mm','0,600 mm','14 mm','six ergots','ROB-02 reste `BLOCKED`'):
        assert phrase in text
    with REGISTER.open(newline='',encoding='utf-8-sig') as f:
        row=next(x for x in csv.DictReader(f) if x['id']=='ROB-02')
    assert row['statut']=='BLOCKED'
    assert row['date_revue']=='2026-12-30'
    assert 'compact_v2_mecanum_output_hub_coupling_v1.json' in row['preuves_et_limites']
    assert SCENE.is_file()
