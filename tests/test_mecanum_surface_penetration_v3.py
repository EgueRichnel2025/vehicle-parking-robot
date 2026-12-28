"""Regression checks for dense, signed-distance Mecanum D2/P0 surface sampling."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_surface_penetration_v3.json'
RESOLUTION_CHECK=ROOT/'simulation/results/compact_v2_mecanum_surface_penetration_v3_resolution_check.json'
BOOLEAN_REPORT=ROOT/'simulation/results/compact_v2_mecanum_opencascade_coplanar_sensitivity_diagnostic_v1.json'
RUNNER=ROOT/'simulation/experiments/mechanical-design/audit_compact_v2_mecanum_surface_penetration_v3.py'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
REGISTER=ROOT/'docs/project/project-task-register-v1.csv'


def load_report(path=REPORT):
    return json.loads(path.read_text(encoding='utf-8'))


def test_dense_signed_distance_sampling_finds_small_overlap_on_all_36_keys():
    report=load_report()
    summary=report['summary']
    assert report['status']=='MICRON_SCALE_LOCAL_INTERFERENCE_ESTIMATED_WITH_DENSE_SURFACE_SAMPLING'
    assert report['kernel']=='VTK 9.5.2'
    assert report['dimension_state']=='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO'
    assert report['pose_state']=='P0_NOMINAL'
    assert report['source_scene_unchanged'] is True
    assert report['source_scene_sha256']==report['expected_source_scene_sha256']
    assert SCENE.is_file()
    assert report['sampling']['barycentric_subdivisions']==32
    assert report['sampling']['interior_samples_per_triangle']==465
    assert report['sampling']['samples_per_key']==39_060
    assert summary['keys']==36
    assert summary['keys_with_resolved_penetration_samples']==36
    assert summary['surface_points_confirmed_inside_female']>60_000
    assert summary['surface_points_negative_signed_candidates'] >= summary['surface_points_confirmed_inside_female']
    assert 0 < summary['negative_sign_samples_rejected_by_enclosure_check'] < 500
    assert summary['negative_sign_samples_rejected_by_enclosure_check'] == summary['surface_points_negative_signed_candidates']-summary['surface_points_confirmed_inside_female']
    assert 9.5 < summary['estimated_penetration_contact_area_mm2'] < 11.5
    assert 0.012 < summary['estimated_penetration_volume_mm3'] < 0.016
    assert 0.0024 < summary['max_signed_surface_penetration_depth_mm'] < 0.0029
    assert 0.0026 < summary['max_inward_normal_ray_exit_depth_mm'] < 0.0031
    assert report['controls']['positive_control_detected'] is True
    assert report['controls']['negative_control_clear'] is True
    assert report['controls']['positive_control']['surface_points_confirmed_inside_female']>0
    assert report['controls']['negative_control']['surface_points_confirmed_inside_female']==0
    assert all('negative_signed_outside_distance_mm' in key['penetration'] for t in report['templates'] for key in t['keys'])
    assert len(report['templates'])==4
    for template in report['templates']:
        assert template['male_stl_triangles']==756
        assert template['female_stl_triangles']>7000
        assert len(template['keys'])==9
        assert all(key['penetration']['triangles']==84 for key in template['keys'])
        assert all(key['penetration']['surface_points_confirmed_inside_female']>0 for key in template['keys'])



def test_integrated_volume_is_resolution_stable_and_controlled():
    report=load_report()
    coarse=load_report(RESOLUTION_CHECK)
    assert coarse['sampling']['barycentric_subdivisions']==24
    assert coarse['controls']['positive_control_detected'] is True
    assert coarse['controls']['negative_control_clear'] is True
    volume_delta=abs(report['summary']['estimated_penetration_volume_mm3']-coarse['summary']['estimated_penetration_volume_mm3'])/report['summary']['estimated_penetration_volume_mm3']
    area_delta=abs(report['summary']['estimated_penetration_contact_area_mm2']-coarse['summary']['estimated_penetration_contact_area_mm2'])/report['summary']['estimated_penetration_contact_area_mm2']
    assert volume_delta < 0.03
    assert area_delta < 0.05


def test_vtk_estimate_is_much_smaller_than_occt_and_close_in_order_to_manifold():
    report=load_report()
    boolean=load_report(BOOLEAN_REPORT)
    assert len(report['boolean_volume_comparison'])==4
    for comparison in report['boolean_volume_comparison']:
        reference=next(x for x in boolean['nominal_coplanar_cases'] if x['representative_interface']==comparison['representative_interface'])
        assert comparison['manifold_boolean_volume_mm3']==reference['manifold_volume_mm3']
        assert comparison['occt_boolean_volume_mm3']==reference['occt_volume_mm3']
        assert 0.55 < comparison['vtk_estimate_over_manifold_ratio'] < 0.75
        assert comparison['occt_over_vtk_estimate_ratio']>100


def test_source_scene_and_rob02_release_gate_remain_unchanged():
    report=load_report()
    assert report['source_scene_unchanged'] is True
    assert SCENE.is_file()
    with REGISTER.open(newline='',encoding='utf-8-sig') as stream:
        rows=list(csv.DictReader(stream))
    rob02=next(row for row in rows if row['id']=='ROB-02')
    assert rob02['statut']=='BLOCKED'
    assert 'compact_v2_mecanum_surface_penetration_v3.json' in rob02['preuves_et_limites']
    docs=(ROOT/'docs/mechanical/compact-v2-mecanum-opencascade-boolean-refinement-v1.md').read_text(encoding='utf-8')
    assert 'Micro-interférence locale mesurée par distance signée' in docs
    assert 'quadrature surfacique' in docs.lower()
    assert 'ROB-02' in docs and 'BLOCKED' in docs


def test_runner_uses_signed_distance_and_enclosure_not_boolean_classification():
    source=RUNNER.read_text(encoding='utf-8')
    assert 'vtkImplicitPolyDataDistance' in source
    assert 'vtkSelectEnclosedPoints' in source
    assert 'vtkPolyDataNormals' in source
    assert '--barycentric-subdivisions' in source
    assert '--output-json' in source
    assert 'BRepAlgoAPI_Common' not in source
