"""Regression checks for the independent VTK surface-contact adjudication."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_independent_surface_contact_v1.json'
FRAMES=ROOT/'simulation/results/compact_v2_mecanum_surface_contact_frame_metadata_v1.json'
RUNNER=ROOT/'simulation/experiments/mechanical-design/audit_compact_v2_mecanum_independent_surface_contact_v1.py'


def test_four_d2_p0_templates_partition_into_36_closed_keys_and_four_closed_plates():
    r=json.loads(REPORT.read_text())
    assert r['status']=='GEOMETRY_PARTITION_AND_SURFACE_SAMPLING_COMPLETE_INTERPRETATION_LIMITED'
    assert r['kernel']=='VTK 9.5.2 (independent of OCCT Boolean and Manifold)'
    assert r['source_scene_unchanged'] is True
    assert r['counts']=={'templates':4,'male_keys_expected':36,'male_keys_closed':36,'female_shells_closed':4,'key_site_sample_groups_with_surface_contact':36,'near_surface_sample_points_le_0_01mm':3168}
    for t in r['templates']:
        assert t['male_key_count']==9
        assert t['male_keys_all_closed_two_manifold'] is True
        assert t['female_closed_two_manifold'] is True
        assert [k['triangles'] for k in t['male_key_components']]==[84]*9
        assert all(k['boundary_edges']==0 and k['nonmanifold_edges']==0 for k in t['male_key_components'])
        assert all(k['near_surface_samples_le_0_01mm']>0 for k in t['contact_samples_by_key'])
        assert all((k['enclosed_max_unsigned_distance_mm'] or 0)<0.001 for k in t['contact_samples_by_key'])


def test_local_world_transform_is_recorded_and_runner_avoids_boolean_classification():
    frames=json.loads(FRAMES.read_text())
    assert len(frames['templates'])==4
    assert all(len(t['matrix_world'])==4 and len(t['sites'])==9 for t in frames['templates'])
    source=RUNNER.read_text()
    assert 'transform_world_mm_to_local' in source
    assert 'vtkSelectEnclosedPoints' in source
    assert 'vtkImplicitPolyDataDistance' in source
    assert 'BRepAlgoAPI_Common' not in source
    assert 'signed orientation is intentionally not trusted' in source
