import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.json'
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.blend'


def data():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_eight_corner_variant_is_saved_and_source_unchanged():
    d = data()
    assert d['corner_count'] == 8
    assert d['source_scene_unchanged'] is True
    assert SCENE.is_file()
    assert len(d['per_corner']) == 8


def test_all_candidate_solids_are_closed_manifold():
    for row in data()['per_corner']:
        assert set(row['mesh_quality']) == {'hub', 'spider', 'shaft', 'key', 'retainer', 'screw'}
        for quality in row['mesh_quality'].values():
            assert quality['closed_manifold'] is True
            assert quality['non_manifold_edges'] == 0


def test_key_and_keyways_have_consistent_nominal_dimensions():
    for row in data()['per_corner']:
        k = row['keyway']
        assert k['key_dimensions_mm'] == [6.0, 6.0, 14.0]
        assert k['width_mm'] == 6.1
        assert k['shaft_depth_mm'] == 3.5
        assert k['hub_depth_mm'] == 2.8
        assert k['length_mm'] == 14.0


def test_axial_retainer_has_thread_engagement_and_compact_geometry():
    for row in data()['per_corner']:
        a = row['axial_retention']
        assert a['type'] == 'shouldered_pilot_cap_plus_M6_screw'
        assert a['pilot_diameter_mm'] == 21.8
        assert a['pilot_length_mm'] == 2.0
        assert a['flange_od_mm'] == 26.0
        assert a['flange_thickness_mm'] == 2.0
        assert a['screw_nominal'] == 'M6x1'
        assert a['thread_engagement_mm'] == 10.0
        assert a['total_outboard_projection_from_monoblock_face_mm'] == 6.0


def test_critical_interfaces_have_no_significant_positive_volume():
    threshold = 1e-5
    for row in data()['per_corner']:
        for result in row['intersections'].values():
            assert result['classification_threshold_mm3'] == threshold
            assert result['volume_mm3'] < threshold
            assert result['positive_volume'] is False
