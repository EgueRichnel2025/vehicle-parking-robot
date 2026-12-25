import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1.csv'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_root_flare_screen_uses_saved_v3_root_load_vectors_and_geometry():
    d = read()
    assert d['sources']['root_section_demand_report'].endswith('compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.json')
    assert d['base_geometry']['tongue_size_mm'] == [4.0, 2.0, 2.55]
    assert d['base_geometry']['mortise_size_mm'] == [4.4, 2.4, 2.8]
    assert d['base_geometry']['tongue_x_station_pitch_mm'] == 6.0


def test_flare_sweep_covers_zero_to_point_seven_five_mm_in_point_zero_five_steps():
    d = read()
    assert d['sweep']['row_count'] == 16
    assert d['sweep']['flare_height_mm'][0] == 0.0
    assert d['sweep']['flare_height_mm'][-1] == 0.75
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 16


def test_half_mm_candidate_expands_root_and_matching_mortise_entry_relief():
    c = read()['illustrative_half_mm_candidate']
    assert c['root_section_width_x_mm'] == 5.0
    assert c['root_section_width_y_mm'] == 3.0
    assert c['root_section_area_mm2'] == 15.0
    assert c['mortise_entry_relief_width_x_mm'] == 5.4
    assert c['mortise_entry_relief_width_y_mm'] == 3.4


def test_half_mm_candidate_preserves_positive_x_station_web_and_headwell_z_separation():
    c = read()['illustrative_half_mm_candidate']
    assert abs(c['remaining_cap_web_between_x_stations_mm'] - 0.6) < 1e-12
    assert abs(c['vertical_separation_to_M6_headwell_start_mm'] - 0.9) < 1e-12
    assert c['geometrically_separate_x_reliefs'] is True
    assert c['geometrically_separate_from_headwell_in_z'] is True


def test_fixed_load_section_sensitivity_reports_reduced_nominal_demands():
    c = read()['illustrative_half_mm_candidate']
    assert abs(c['full_contact_root_normal_proxy_mpa'] - 172.74668366201323) < 1e-8
    assert abs(c['partial_contact_root_normal_proxy_mpa'] - 685.5484962466663) < 1e-8
    assert c['full_contact_reduction_vs_original_fraction'] > 0.60
    assert c['partial_contact_reduction_vs_original_fraction'] > 0.54


def test_relief_sizing_does_not_claim_boolean_or_structural_verification():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('fixed-load arithmetic only' in x for x in d['limitations'])
    assert any('exact Boolean' in x for x in d['limitations'])
