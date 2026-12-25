import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_v3_axial_tool_screen_is_tied_to_saved_headwell_and_head_sources():
    d = read()
    assert d['geometry']['headwell_diameter_mm'] == 12.0
    assert d['geometry']['headwell_count'] == 4
    assert d['geometry']['head_envelope_scenarios_mm'] == {
        'rendered_low_profile_head_proxy': 11.0,
        'inherited_hardware_across_corners_metadata': 11.54,
    }


def test_head_proxy_is_recessed_two_mm_below_the_cap_top():
    g = read()['geometry']
    assert g['cap_outer_top_z_mm'] == 13.0
    assert g['head_proxy_top_z_mm'] == 11.0
    assert g['head_top_recess_below_cap_surface_mm'] == 2.0


def test_axial_tool_sweep_contains_both_head_cases_and_all_parameter_pairs():
    d = read()
    assert d['case_count'] == 2 * 4 * 10 == 80
    with CSV.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 80
    assert {r['head_envelope_case'] for r in rows} == set(d['summary_by_head_envelope'])


def test_inherited_metadata_leaves_only_point_eighteen_mm_wall_budget_at_fifty_micron_inner_clearance():
    s = read()['summary_by_head_envelope']['inherited_hardware_across_corners_metadata']
    assert s['head_to_headwell_radial_clearance_mm'] == 0.23
    assert s['max_tool_wall_at_0p05mm_inner_radial_clearance_mm'] == 0.18
    assert s['max_tool_wall_at_0p10mm_inner_radial_clearance_mm'] == 0.13


def test_two_tenths_wall_fails_metadata_envelope_with_fifty_micron_inner_clearance():
    d = read()
    row = next(r for r in d['rows'] if r['head_envelope_case'] == 'inherited_hardware_across_corners_metadata'
               and r['inner_radial_clearance_mm'] == 0.05 and r['tool_radial_wall_thickness_mm'] == 0.20)
    assert row['tool_outer_diameter_mm'] == 12.04
    assert row['nominal_radial_clearance_to_headwell_mm'] == -0.02
    assert row['nominal_axial_envelope_pass'] is False


def test_rendered_proxy_budget_is_not_conflated_with_hardware_metadata_budget():
    s = read()['summary_by_head_envelope']
    assert s['rendered_low_profile_head_proxy']['max_tool_wall_at_0p05mm_inner_radial_clearance_mm'] == 0.45
    assert s['inherited_hardware_across_corners_metadata']['max_tool_wall_at_0p05mm_inner_radial_clearance_mm'] == 0.18


def test_tool_access_and_release_authorizations_remain_false():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('does not select or validate a socket' in x for x in d['limitations'])
