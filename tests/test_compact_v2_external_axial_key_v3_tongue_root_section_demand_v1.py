import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_root_section_screen_uses_the_v3_group_reaction_source():
    d = read()
    assert d['source_group_report'].endswith('compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json')
    assert d['status'] == 'V3_TONGUE_ROOT_NOMINAL_SECTION_DEMAND_SENSITIVITY_ONLY'


def test_root_section_geometry_and_nominal_rectangular_section_properties_are_explicit():
    g = read()['geometry']
    assert g['tongue_root_section_proxy_mm'] == [4.0, 2.0]
    assert g['root_area_mm2'] == 8.0
    assert g['root_plane_abs_z_mm'] == 8.0
    assert g['load_centroid_abs_z_mm'] == 9.225
    assert abs(g['cantilever_lever_mm'] - 1.225) < 1e-12
    assert abs(g['section_modulus_x_mm3'] - 2.6666666666666665) < 1e-12
    assert abs(g['section_modulus_y_mm3'] - 5.333333333333333) < 1e-12


def test_all_nonempty_contact_subsets_are_swept_for_all_source_cheek_groups():
    d = read()
    assert d['sweeps']['source_group_count'] == 180
    assert d['sweeps']['subsets_per_group'] == 15
    assert d['case_count'] == 2700
    assert d['sweeps']['compatible_rows'] == 1260
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 2700


def test_full_contact_worst_section_demand_matches_the_saved_reactions():
    d = read()
    w = d['worst_full_contact_root_section_case']
    assert w['active_tongue_ids'] == '1-2-3-4'
    assert w['active_count'] == 4
    assert w['wrench_compatible'] is True
    assert abs(w['max_root_normal_stress_proxy_mpa'] - 444.4785201075856) < 1e-8
    t = w['worst_tongue_root_result']
    assert abs(t['axial_normal_demand_mpa']
               + t['bending_normal_demand_about_x_mpa']
               + t['bending_normal_demand_about_y_mpa']
               - t['conservative_corner_normal_stress_proxy_mpa']) < 1e-8


def test_partial_contact_case_exposes_the_larger_two_tongue_root_demand():
    d = read()
    w = d['worst_partial_contact_root_section_case']
    assert w['active_tongue_ids'] == '1-3'
    assert w['active_count'] == 2
    assert w['equilibrium_rank'] == 5
    assert w['wrench_compatible'] is True
    assert abs(w['max_active_reaction_n'] - 5703.704157375709) < 1e-8
    assert abs(w['max_root_normal_stress_proxy_mpa'] - 1519.4537672022122) < 1e-8
    assert abs(w['worst_tongue_root_result']['required_normal_strength_by_screening_factor_mpa']['2.0']
               - 3038.9075344044245) < 1e-8


def test_three_tongue_partial_engagement_is_between_two_and_four_tongue_results():
    s = read()['summary_by_active_count']
    assert s['3']['compatible_rows'] == 720
    assert s['3']['max_root_normal_stress_proxy_mpa'] == 702.4984174441639
    assert s['2']['max_root_normal_stress_proxy_mpa'] > s['3']['max_root_normal_stress_proxy_mpa']
    assert s['3']['max_root_normal_stress_proxy_mpa'] > s['4']['max_root_normal_stress_proxy_mpa']


def test_root_section_demand_remains_a_sensitivity_not_a_strength_or_release_claim():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('not an FEA result' in x for x in d['limitations'])
    assert any('No material strength' in x for x in d['limitations'])
