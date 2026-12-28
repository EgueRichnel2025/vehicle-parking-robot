import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_mecanum_axial_retainer_assembly_clearance_and_load_v1.json'
SWEEP = ROOT / 'simulation/results/compact_v2_mecanum_axial_retainer_axial_load_sweep_v1.csv'
BASE_SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'


def data():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_audit_covers_all_eight_corners_and_preserves_source_scenes():
    d = data()
    assert d['corner_count'] == 8
    assert len(d['per_corner']) == 8
    assert d['source_scene_unchanged'] is True
    assert d['original_base_scene_unchanged'] is True
    assert BASE_SCENE.is_file()


def test_no_significant_positive_clearance_interference():
    d = data()
    assert d['status'] == 'NO_SIGNIFICANT_CLEARANCE_INTERFERENCES_FOUND'
    assert d['candidate_pair_checks']['AABB_candidate_pairs'] == 64
    assert d['candidate_pair_checks']['exact_boolean_pairs'] == 64
    assert d['candidate_pair_checks']['positive_intersections_above_1e_6_mm3'] == 0
    assert d['candidate_pair_checks']['max_intersection_mm3'] == 0.0
    assert len(d['clearance_pairs']) == 64
    assert all(p['exact_intersection']['positive_above_threshold'] is False for p in d['clearance_pairs'])


def test_sampled_clearances_remain_positive_for_all_corners():
    for row in data()['per_corner']:
        assert len(row['candidate_clearance']) == 2
        for candidate in row['candidate_clearance']:
            assert candidate['minimum_vertex_to_surface_distance_mm'] > 0
            groups = candidate['surface_clearance_by_group']
            assert groups['robot_base']['minimum_vertex_to_surface_distance_mm'] > 0
            assert groups['vehicle_underbody_keepouts']['minimum_vertex_to_surface_distance_mm'] > 0
            assert groups['gearbox_controller_envelopes']['minimum_vertex_to_surface_distance_mm'] > 0
            assert groups['adjacent_wheel_parts']['minimum_vertex_to_surface_distance_mm'] > 0


def test_expected_clearance_minima_match_saved_mesh_audit():
    d = data()
    caps = [c for row in d['per_corner'] for c in row['candidate_clearance'] if 'RETAINER_CAP' in c['candidate']]
    screws = [c for row in d['per_corner'] for c in row['candidate_clearance'] if 'RETAINING_SCREW' in c['candidate']]
    assert abs(min(c['minimum_vertex_to_surface_distance_mm'] for c in caps) - 3.5056981724) < 1e-5
    assert abs(min(c['minimum_vertex_to_surface_distance_mm'] for c in screws) - 8.6952811107) < 1e-5


def test_axial_sensitivity_calculations_are_reproducible():
    load = data()['axial_load_sensitivity']
    cases = {x['assumed_axial_load_n']: x for x in load['cases']}
    expected_area = math.pi / 4 * (6 - 0.9382) ** 2
    assert abs(load['m6x1_tensile_stress_area_mm2'] - expected_area) < 1e-9
    assert abs(cases[1000]['nominal_screw_tensile_stress_mpa'] - 1000 / expected_area) < 1e-9
    assert abs(cases[2000]['screw_head_to_cap_average_bearing_pressure_mpa'] - 44.0948760081) < 1e-8
    assert abs(cases[2000]['cap_to_hub_average_bearing_pressure_mpa'] - 13.9030306261) < 1e-8
    assert 'not ISO thread stripping area' in cases[2000]['interpretation']


def test_csv_contains_all_assumed_axial_load_cases():
    with SWEEP.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    assert [int(r['assumed_axial_load_n']) for r in rows] == [50, 100, 250, 500, 1000, 2000, 3000, 5000]
