"""Regression checks for Blender-native D2/P0 provenance and Boolean uncertainty."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
NATIVE=ROOT/'simulation/results/compact_v2_mecanum_native_surface_contact_v1.json'
BLENDER_BOOLEAN=ROOT/'simulation/results/compact_v2_mecanum_blender_native_boolean_v1.json'
PENETRATION=ROOT/'simulation/results/compact_v2_mecanum_surface_penetration_v3.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
DOC=ROOT/'docs/mechanical/compact-v2-mecanum-opencascade-boolean-refinement-v1.md'
REGISTER=ROOT/'docs/project/project-task-register-v1.csv'


def test_native_operands_reproduce_archived_production_stl_byte_for_byte():
    report=json.loads(NATIVE.read_text(encoding='utf-8'))
    assert report['source_scene_unchanged'] is True
    assert report['counts']=={
      'templates':4,'key_sites':36,'all_native_operands_closed':True,
      'male_stl_hash_matches':4,'female_stl_hash_matches':4,'source_scene_unchanged':True}
    assert report['geometry_representation'].startswith('Blender MESH polygon surfaces, not analytic NURBS/B-Rep')
    assert len(report['templates'])==4
    for row in report['templates']:
        assert row['native_d2_operands']['male_stats']['connected_components']==9
        assert row['native_d2_operands']['male_stats']['boundary_edges']==0
        assert row['native_d2_operands']['male_stats']['nonmanifold_edges']==0
        assert row['native_d2_operands']['female_stats']['connected_components']==1
        assert row['native_d2_operands']['female_stats']['boundary_edges']==0
        assert row['native_d2_operands']['female_stats']['nonmanifold_edges']==0
        stl=row['stl_reexport_comparison']
        assert stl['male_hash_matches_archived_stl'] is True
        assert stl['female_hash_matches_archived_stl'] is True
        assert stl['male_reexport_sha256']==stl['male_archived_sha256']
        assert stl['female_reexport_sha256']==stl['female_archived_sha256']
    assert report['surface_penetration_adjudication']['summary']['keys_with_resolved_penetration_samples']==36
    assert report['surface_penetration_adjudication']['summary']['estimated_penetration_volume_mm3']==0.013784717280835626
    assert report['overall_interpretation']['decision'].startswith('Keep D2/P0')
    assert SCENE.is_file()


def test_native_blender_exact_boolean_is_topology_uncertain_not_a_robust_volume():
    report=json.loads(BLENDER_BOOLEAN.read_text(encoding='utf-8'))
    totals=report['totals']
    assert report['source_scene_unchanged'] is True
    assert totals['templates']==4 and totals['keys']==36
    assert totals['intersections_with_positive_volume']==4
    assert totals['robust_volumetric_interference']==0
    assert totals['topology_uncertain_positive_volume']==4
    assert totals['empty']==0
    for row in report['templates']:
        assert row['classification']=='VOLUME_PRESENT_TOPOLOGY_UNCERTAIN'
        mesh=row['blender_exact_intersection']
        assert mesh['absolute_component_volume_sum_mm3']>0
        assert mesh['boundary_edges']>0
        assert mesh['nonmanifold_edges']>0


def test_dense_vtk_surface_estimate_remains_controlled_and_source_bound():
    report=json.loads(PENETRATION.read_text(encoding='utf-8'))
    summary=report['summary']
    assert report['source_scene_unchanged'] is True
    assert summary['keys']==36 and summary['keys_with_resolved_penetration_samples']==36
    assert summary['positive_control_detected'] is True
    assert summary['negative_control_clear'] is True
    assert 0.012<summary['estimated_penetration_volume_mm3']<0.016
    assert 0.0024<summary['max_signed_surface_penetration_depth_mm']<0.0029


def test_release_gate_and_documentation_remain_conservative():
    with REGISTER.open(newline='',encoding='utf-8-sig') as stream:
        rows=list(csv.DictReader(stream))
    rob02=next(row for row in rows if row['id']=='ROB-02')
    assert rob02['statut']=='BLOCKED'
    assert 'compact_v2_mecanum_native_surface_contact_v1.json' in rob02['preuves_et_limites']
    doc=DOC.read_text(encoding='utf-8')
    assert 'Vérification de provenance sur les maillages Blender natifs D2/P0' in doc
    assert '4/4 gabarits mâles et 4/4 gabarits femelles' in doc
    assert 'topologiquement invalides' in doc
    assert 'Aucune géométrie n\'est corrigée' in doc
