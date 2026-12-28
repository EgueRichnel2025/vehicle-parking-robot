import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_mecanum_output_hub_six_lug_variant_v1.json'
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_hub_six_lug_variant_v1.blend'


def data():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_eight_corner_candidates_exist_and_source_is_unchanged():
    d = data()
    assert d['corner_count'] == 8
    assert d['source_scene_unchanged'] is True
    assert SCENE.is_file()
    assert len(d['per_corner']) == 8


def test_all_candidate_solids_are_closed_manifold():
    for row in data()['per_corner']:
        assert row['hub_mesh']['closed_manifold'] is True
        assert row['spider_mesh']['closed_manifold'] is True
        assert row['hub_mesh']['non_manifold_edges'] == 0
        assert row['spider_mesh']['non_manifold_edges'] == 0


def test_six_lug_interface_has_nominal_clearance_without_positive_interference():
    for row in data()['per_corner']:
        assert row['lug_count'] == 6
        assert row['lug_tangential_width_mm'] == 2.5
        assert row['mortise_tangential_width_mm'] == 2.7
        assert abs(row['pilot_engagement_mm'] - 2.0) < 2e-5
        assert row['keyed_sleeve_length_mm'] == 14.0
        assert row['hub_spider_intersection']['volume_mm3'] < 1e-7
        assert row['hub_spider_intersection']['positive_volume'] is False
