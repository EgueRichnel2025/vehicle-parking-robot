import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_mecanum_62_22_inner_race_retention_access_v1.json'


def load_report():
    return json.loads(REPORT.read_text())


def test_inner_race_retention_access_inventory_and_source_integrity():
    data = load_report()
    assert data['status'] == 'INNER_RACE_RETENTION_ACCESS_NOT_DEMONSTRATED_AABB_SCREEN_ONLY'
    assert data['inventory']['shafts'] == 8
    assert data['inventory']['bearing_positions'] == 16
    assert data['inventory']['candidate_envelopes'] == 640
    assert data['source_scene_unchanged'] is True
    assert data['source_scene_sha256_before'] == data['source_scene_sha256_after']
    assert data['inventory']['envelopes_with_possible_aabb_clash'] == 120


def test_outer_side_nominal_corridor_limits_candidate_width_sweep():
    data = load_report()
    outboard = [x for x in data['candidate_sweep'] if x['bearing_side'] == 'OUTBOARD']
    at_16 = [x for x in outboard if x['diagnostic_width_mm'] == 1.6]
    at_17 = [x for x in outboard if x['diagnostic_width_mm'] == 1.7]
    assert len(at_16) == len(at_17) == 40
    assert all(x['clear_by_aabb'] for x in at_16)
    assert all(not x['clear_by_aabb'] for x in at_17)
    gaps = [b['nearest_adjacent_axial_corridor']['axial_gap_mm']
            for s in data['sites'] for b in s['bearing_sites'] if b['side'] == 'OUTBOARD']
    assert min(gaps) > 1.62 and max(gaps) < 1.64


def test_inboard_side_has_larger_but_unvalidated_nominal_corridor():
    data = load_report()
    inboard = [x for x in data['candidate_sweep'] if x['bearing_side'] == 'INBOARD']
    assert all(x['clear_by_aabb'] for x in inboard)
    gaps = [b['nearest_adjacent_axial_corridor']['axial_gap_mm']
            for s in data['sites'] for b in s['bearing_sites'] if b['side'] == 'INBOARD']
    assert min(gaps) > 4.99 and max(gaps) < 5.01


def test_no_inner_race_hardware_or_fit_is_selected():
    decision = load_report()['decision']
    assert decision['inner_race_retention_selected'] is False
    assert decision['shaft_fit_selected'] is False
    assert decision['circlip_or_groove_selected'] is False
    assert decision['locknut_or_thread_selected'] is False
    assert decision['clamp_collar_selected'] is False
    assert decision['assembly_access_validated'] is False
