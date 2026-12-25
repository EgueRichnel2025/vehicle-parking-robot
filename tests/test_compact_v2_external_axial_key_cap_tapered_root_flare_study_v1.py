import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
VALIDATION = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1_validation.json'
RENDER = ROOT / 'assets/renders/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1/tapered_root_flare.png'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def test_tapered_root_flare_scene_report_and_render_exist():
    assert SCENE.is_file() and SCENE.stat().st_size > 100_000
    assert REPORT.is_file()
    assert VALIDATION.is_file()
    assert RENDER.is_file() and RENDER.stat().st_size > 100_000


def test_scene_hash_matches_the_builder_report_and_independent_reopen_validation():
    digest = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert digest == read(REPORT)['output_scene_sha256']
    assert digest == read(VALIDATION)['scene_sha256']
    assert read(VALIDATION)['checks']['saved_scene_hash_matches_source_report'] is True


def test_eight_tapered_flares_and_eight_matching_reliefs_are_recorded():
    d = read(REPORT)
    assert len(d['root_flare_inventory']) == 8
    assert len(d['mortise_entry_relief_inventory']) == 8
    assert d['geometry_mm']['flare_height_mm'] == 0.5
    assert d['geometry_mm']['root_footprint_mm'] == [5.0, 3.0]
    assert d['geometry_mm']['entry_relief_footprint_mm'] == [5.4, 3.4]


def test_cap_web_and_headwell_separation_remain_positive():
    g = read(REPORT)['geometry_mm']
    assert abs(g['remaining_cap_web_between_entry_reliefs_mm'] - 0.6) < 1e-12
    assert abs(g['vertical_separation_to_headwell_start_mm'] - 0.95) < 1e-12
    assert g['nominal_upper_mortise_headwell_land_unchanged_mm'] == 0.5215028942721478


def test_all_four_modified_structural_meshes_are_closed_single_positive_solids():
    for q in read(REPORT)['mesh_quality'].values():
        assert q['closed_manifold'] is True
        assert q['components'] == 1
        assert q['positive_volume'] is True


def test_exact_cheek_cap_and_fastener_intersections_are_zero():
    d = read(REPORT)
    assert len(d['cheek_cap_exact_intersection_mm3']) == 4
    assert all(v == 0.0 for v in d['cheek_cap_exact_intersection_mm3'].values())
    assert len(d['M6_fastener_to_upper_cap_exact_intersection_mm3']) == 12
    assert all(v == 0.0 for v in d['M6_fastener_to_upper_cap_exact_intersection_mm3'].values())


def test_five_frame_exact_collision_sweep_has_160_pairs_and_zero_collisions():
    d = read(REPORT)
    assert d['frame_summary'] == [
        {'frame': 1, 'pairs_tested': 32, 'collisions': 0},
        {'frame': 61, 'pairs_tested': 32, 'collisions': 0},
        {'frame': 121, 'pairs_tested': 32, 'collisions': 0},
        {'frame': 181, 'pairs_tested': 32, 'collisions': 0},
        {'frame': 241, 'pairs_tested': 32, 'collisions': 0},
    ]
    assert sum(x['pairs_tested'] for x in d['frame_summary']) == 160


def test_independent_reopen_validation_passes_all_geometry_checks():
    d = read(VALIDATION)
    assert d['all_checks_passed'] is True
    assert all(d['checks'].values())
    assert sum(x['pairs_tested'] for x in d['frame_summary']) == 160


def test_flare_study_does_not_authorize_stress_or_manufacturing_release():
    d = read(REPORT)
    assert all(v is False for v in d['authorizations'].values())
    assert any('not a rounded fillet' in x for x in d['limitations'])
    assert any('Load redistribution' in x for x in d['limitations'])
