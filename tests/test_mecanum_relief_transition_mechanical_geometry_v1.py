"""Regression checks for the D2 relief-transition geometric support trade-off."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_relief_transition_mechanical_geometry_v1.json'
RUNNER=ROOT/'simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_transition_mechanical_geometry_v1.py'
DOC=ROOT/'docs/mechanical/compact-v2-mecanum-relief-transition-mechanical-geometry-v1.md'
REGISTER=ROOT/'docs/project/project-task-register-v1.csv'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'


def report():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_all_temporary_d2_plates_are_closed_and_source_unchanged():
    r=report()
    assert r['status']=='D2_RELIEF_TRANSITION_GEOMETRIC_SUPPORT_SCREEN_COMPLETE_NOT_STRUCTURAL'
    assert r['source_scene_unchanged'] is True
    assert len(r['templates'])==4
    assert r['geometry']['keys_in_full_assembly']==144
    assert r['geometry']['nominal_remaining_floor_mm']==1.9
    assert r['geometry']['maximum_entry_mouth_dimensions_unchanged_mm']==[5.65,3.65]
    assert SCENE.is_file()
    for template in r['templates']:
        assert len(template['variants'])==5
        for v in template['variants']:
            top=v['female_topology']
            assert top['components']==1
            assert top['boundary_edges']==0
            assert top['nonmanifold_edges']==0
            assert v['female_geometry_check']['passed'] is True
            assert v['residual_wall_screen']['missing_opposing_surface_samples']==0
            assert v['residual_wall_screen']['below_exploratory_0_15mm_count']==0
            assert v['residual_wall_screen']['minimum_residual_wall_mm']>=0.15


def test_entry_mouth_straight_slot_transition_and_floor_are_measured():
    r=report()
    for template in r['templates']:
        for v in template['variants']:
            probes=v['q_probe_rays']
            for site in probes:
                mouth=site['q_probe_half_opening_mm']['0.05']
                assert abs(mouth['radial_half_opening_mm']-2.825)<1e-4
                assert abs(mouth['tangential_half_opening_mm']-1.825)<1e-4
                if v['transition_parameter_mm']==0.19:
                    wide=site['q_probe_half_opening_mm']['0.18']
                    narrow=site['q_probe_half_opening_mm']['0.195']
                    assert abs(wide['radial_half_opening_mm']-2.65)<1e-4
                    assert abs(wide['tangential_half_opening_mm']-1.65)<1e-4
                    assert abs(narrow['radial_half_opening_mm']-2.575)<1e-4
                    assert abs(narrow['tangential_half_opening_mm']-1.575)<1e-4
            assert v['female_geometry_check']['maximum_absolute_dimension_error_mm']<0.005
            assert abs(v['female_geometry_check']['sites'][0]['measured_mm']['floor_depth_mm']-1.1)<0.005


def test_0190_tradeoff_is_small_but_nonzero():
    r=report();summary=r['summary_by_transition']['0.19']
    assert summary['closed_manifold_variants']==4
    assert abs(summary['actual_fill_start_q_mm']-0.191)<1e-12
    assert abs(summary['mean_plate_volume_delta_vs_original_mm3']+0.171111)<1e-5
    assert abs(summary['mean_sidewall_area_per_key_mm2']-15.0894)<1e-6
    assert abs(summary['mean_lost_sidewall_area_per_key_mm2']-0.249)<1e-6
    assert abs(summary['mean_lost_sidewall_area_144_keys_mm2']-35.856)<1e-6
    assert abs(summary['mean_straight_wall_engagement_loss_percent']-1.6233766)<1e-5
    assert summary['all_floor_rays_passed'] is True
    assert summary['minimum_residual_wall_mm']>0.25
    assert summary['missing_residual_wall_samples']==0
    assert summary['residual_wall_samples_below_0_15mm']==0


def test_tradeoff_monotonicity_and_zero_clearance_caveat():
    r=report();rows=[r['summary_by_transition'][str(x)] for x in (0.175,0.18,0.185,0.19,0.1935)]
    areas=[x['mean_sidewall_area_per_key_mm2'] for x in rows]
    volumes=[x['mean_plate_volume_delta_vs_original_mm3'] for x in rows]
    assert all(a>b for a,b in zip(areas,areas[1:]))
    assert all(a>b for a,b in zip(volumes,volumes[1:]))
    assert r['geometry']['D2_straight_side_clearance_per_side_after_transition_mm']==0.0
    assert 'not actual loaded contact area' in r['assumptions_and_limits']['sidewall_area_metric']
    assert 'does not validate a size/position tolerance stack' in r['assumptions_and_limits']['tolerance']
    assert 'No material allowables' in r['assumptions_and_limits']['structure']


def test_release_gate_remains_blocked_and_report_is_documented():
    r=report()
    assert r['decision'].startswith('The 0.190 mm transition variant')
    with REGISTER.open(newline='',encoding='utf-8-sig') as stream:
        rows=list(csv.DictReader(stream))
    rob02=next(row for row in rows if row['id']=='ROB-02')
    assert rob02['statut']=='BLOCKED'
    assert 'compact_v2_mecanum_relief_transition_mechanical_geometry_v1.json' in rob02['preuves_et_limites']
    text=DOC.read_text(encoding='utf-8')
    assert '1,623 %' in text
    assert '0,2588 mm' in text
    assert 'jeu nominal nul' in text
    assert 'ROB-02' in text and 'BLOCKED' in text
    src=RUNNER.read_text(encoding='utf-8')
    assert 'Q_PROBES_MM=(0.050,0.180,0.185,0.190,0.195,0.200,0.600)' in src
    assert 'WALL_SAMPLE_PITCH=0.025' in src
