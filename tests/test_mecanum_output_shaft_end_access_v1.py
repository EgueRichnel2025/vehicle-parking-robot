import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_end_access_v1.json'


def load_report():
    return json.loads(REPORT.read_text())


def test_all_eight_shafts_and_sixteen_carrier_interfaces_are_checked():
    data = load_report()
    assert data['status'] == 'OUTPUT_SHAFT_ENDS_RECESSED_NO_EXTERNAL_RETENTION_LAND_DEMONSTRATED'
    assert data['inventory']['output_shafts'] == 8
    assert data['inventory']['carrier_plates_checked'] == 16
    assert data['inventory']['shaft_meshes_closed_manifold'] == 8
    assert data['inventory']['carrier_intersections_clear'] == 16
    assert data['inventory']['carrier_intersection_errors'] == 0
    assert data['source_scene_unchanged'] is True
    assert data['source_scene_sha256_before'] == data['source_scene_sha256_after']


def test_inboard_shaft_ends_are_inside_gearbox_proxy_aabb():
    data = load_report()
    values = [site['inboard_end_setback_inside_gearbox_aabb_mm'] for site in data['sites']]
    assert len(values) == 8
    assert all(12.99 < value < 13.01 for value in values)
    assert all(site['inboard_setback_is_only_aabb_evidence'] for site in data['sites'])
    assert all(site['gearbox_proxy_topology']['nonmanifold_edges'] > 0 for site in data['sites'])


def test_outboard_shaft_ends_are_recessed_inside_outer_carrier_aabb():
    data = load_report()
    values = [site['outboard_end_setback_inside_carrier_aabb_mm'] for site in data['sites']]
    assert len(values) == 8
    assert all(2.36 < value < 2.38 for value in values)
    assert all(site['outboard_exact_shaft_carrier_intersection']['classification'] == 'NO_POSITIVE_VOLUME_INTERSECTION'
               for site in data['sites'])
    assert all(not site['shaft_end_protrudes_beyond_gearbox_or_outboard_carrier'] for site in data['sites'])


def test_no_external_retention_feature_is_selected():
    decision = load_report()['decision']
    assert decision['shaft_end_retention_selected'] is False
    assert decision['shaft_end_thread_or_bore_selected'] is False
    assert decision['shaft_shoulder_or_groove_selected'] is False
    assert decision['retention_land_demonstrated'] is False
    assert decision['assembly_tool_access_validated'] is False
