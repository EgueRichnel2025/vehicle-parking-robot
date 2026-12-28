"""Regression checks for the D2/P0 root-fillet / female-slot transition-depth probe."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BLENDER_REPORT=ROOT/'simulation/results/compact_v2_mecanum_relief_depth_sweep_v1.json'
VTK_REPORT=ROOT/'simulation/results/compact_v2_mecanum_relief_depth_vtk_sweep_v1.json'
BLENDER_RUNNER=ROOT/'simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_depth_sweep_v1.py'
VTK_RUNNER=ROOT/'simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_depth_vtk_sweep_v1.py'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
REGISTER=ROOT/'docs/project/project-task-register-v1.csv'


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def test_temporary_relief_depth_variants_are_closed_and_source_is_unchanged():
    report=load(BLENDER_REPORT)
    assert report['status']=='D2_RELIEF_DEPTH_SWEEP_EXPORTED_NON_DESTRUCTIVELY'
    assert report['source_scene_unchanged'] is True
    assert report['counts']=={'templates':4,'female_variants':16,'all_variants_closed_manifold':True,'source_scene_unchanged':True}
    assert report['depth_sweep_mm']==[0.18,0.185,0.19,0.1935]
    assert report['D2_stack']['male_key_dimensions_mm']==[5.15,3.15]
    assert report['D2_stack']['female_main_mortise_dimensions_mm']==[5.15,3.15]
    assert report['D2_stack']['male_projection_mm']==1.1
    assert report['D2_stack']['female_main_mortise_depth_mm']==1.1
    assert report['D2_stack']['original_mouth_relief_depth_mm']==0.175
    assert SCENE.is_file()
    for template in report['templates']:
        assert template['male_mesh_stats']['connected_components']==9
        assert template['male_mesh_stats']['boundary_edges']==0
        assert template['male_mesh_stats']['nonmanifold_edges']==0
        assert len(template['relief_depth_variants'])==4
        for variant in template['relief_depth_variants']:
            assert variant['closed_manifold_single_solid'] is True
            assert variant['female_geometry_check']['passed'] is True
            assert variant['female_mesh_stats']['connected_components']==1
            assert variant['female_mesh_stats']['boundary_edges']==0
            assert variant['female_mesh_stats']['nonmanifold_edges']==0


def test_d1_positive_clearance_is_clear_and_d2_baseline_overlaps_all_keys():
    report=load(VTK_REPORT)
    totals=report['summary_by_relief_depth']
    assert report['D1_dimension_state']=='D1_SIDE_CLEARANCE_005_AXIAL_ZERO'
    assert report['D2_dimension_state']=='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO'
    assert report['source_scene_unchanged'] is True
    for threshold in ('0.0001','0.00025'):
        d1=totals['D1_positive_clearance'][threshold]
        assert d1['keys']==36
        assert d1['keys_with_inside_samples']==0
        assert d1['inside_samples']==0
        d2=totals['baseline'][threshold]
        assert d2['keys']==36
        assert d2['keys_with_inside_samples']==36
    assert totals['baseline']['0.0001']['inside_samples']==12150
    assert 0.014<totals['baseline']['0.0001']['estimated_overlap_volume_mm3']<0.017
    for template in report['templates']:
        assert len(template['keys'])==9
        assert all(key['D1_positive_clearance']['0.0001']['inside_samples']==0 for key in template['keys'])
        assert all(key['baseline']['0.0001']['inside_samples']>0 for key in template['keys'])


def test_increasing_the_female_transition_depth_suppresses_the_overlap():
    totals=load(VTK_REPORT)['summary_by_relief_depth']
    volumes=[totals[str(depth)]['0.0001']['estimated_overlap_volume_mm3'] for depth in (0.18,0.185,0.19,0.1935)]
    assert volumes[0]>volumes[1]>volumes[2]>0
    assert volumes[2]-volumes[3] < 1e-7
    assert 0.007<volumes[0]<0.009
    assert 0.002<volumes[1]<0.003
    assert 3e-5<volumes[2]<4e-5
    assert volumes[2] < 0.003 * totals['baseline']['0.0001']['estimated_overlap_volume_mm3']
    for depth in ('0.19','0.1935'):
        assert totals[depth]['0.0001']['keys_with_inside_samples']==4
        assert totals[depth]['0.0001']['inside_samples']<=54
        assert totals[depth]['0.00025']['keys_with_inside_samples']==0
        assert totals[depth]['0.00025']['inside_samples']==0
        assert totals[depth]['0.00025']['estimated_overlap_volume_mm3']==0


def test_release_gate_remains_blocked_and_report_is_explicitly_diagnostic():
    report=load(VTK_REPORT)
    assert 'diagnostic' in report['status'].lower() or 'sensitivity' in report['status'].lower()
    assert 'not a validated design dimension' in report['interpretation']['caution'].lower()
    with REGISTER.open(newline='',encoding='utf-8-sig') as stream:
        rows=list(csv.DictReader(stream))
    rob02=next(row for row in rows if row['id']=='ROB-02')
    assert rob02['statut']=='BLOCKED'
    assert 'compact_v2_mecanum_relief_depth_vtk_sweep_v1.json' in rob02['preuves_et_limites']
    doc=(ROOT/'docs/mechanical/compact-v2-mecanum-opencascade-boolean-refinement-v1.md').read_text(encoding='utf-8')
    assert 'Balayage du raccordement congé de racine / mortaise D2/P0' in doc
    assert 'ROB-02' in doc and 'BLOCKED' in doc


def test_runner_tracks_projection_scaling_and_enclosed_point_confirmation():
    source=BLENDER_RUNNER.read_text(encoding='utf-8')
    assert 'RELIEF_DEPTHS_MM=(0.180,0.185,0.190,0.1935)' in source
    assert 'dim.MOUTH_RELIEF_DEPTH_MM=depth' in source
    assert 'finally:' in source
    vtk_source=VTK_RUNNER.read_text(encoding='utf-8')
    assert 'vtkSelectEnclosedPoints' in vtk_source
    assert 'vtkImplicitPolyDataDistance' in vtk_source
    assert 'THRESHOLDS_MM=(0.0001,0.00025)' in vtk_source
