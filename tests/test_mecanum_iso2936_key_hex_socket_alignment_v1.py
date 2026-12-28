import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.csv'
def data(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_worst_case_key_and_socket_limits_are_combined():
    d=data()
    assert d['key_limits']['maximum_AF_mm']==4.0
    assert d['key_limits']['maximum_across_corners_mm']==4.53
    assert d['socket_limits']['minimum_AF_mm']==4.020
    assert d['profile_model']['vertex_count']==12
    assert d['profile_model']['key_af_used_mm']==4.0
    assert d['profile_model']['key_across_corners_used_mm']==4.53

def test_zero_angle_minimum_flat_clearance_is_ten_micrometres_per_side():
    w=data()['worst_case_clearance']
    assert abs(w['flat_clearance_per_side_at_zero_misalignment_mm']-0.01)<1e-12
    assert abs(w['key_support_radius_at_zero_mm']-2.0)<1e-12
    assert abs(w['socket_apothem_min_mm']-2.01)<1e-12

def test_angular_capture_limit_and_remaining_clearance_are_monotonic_near_alignment():
    d=data(); w=d['worst_case_clearance']; c=d['angular_checkpoints']
    assert abs(w['maximum_angular_misalignment_deg_before_geometric_interference']-0.5438027001)<1e-8
    assert c['0.5']['fits_without_interference'] is True
    assert c['0.5']['remaining_flat_clearance_mm']>0
    assert c['0.75']['fits_without_interference'] is False
    assert c['0.75']['remaining_flat_clearance_mm']<0
    assert c['1.0']['fits_without_interference'] is False
    sweep=d['sweep']['rows']
    assert len(sweep)==81
    clearances=[x['remaining_flat_clearance_mm'] for x in sweep]
    assert all(b<a for a,b in zip(clearances,clearances[1:]))

def test_angular_limit_is_a_profile_proxy_not_a_tool_release():
    d=data()
    assert d['decisions']['profile_fit_screened'] is True
    assert d['decisions']['manufacturer_tool_fit_accepted'] is False
    assert d['decisions']['tool_access_accepted'] is False
    assert d['decisions']['manufacturing_release'] is False
    assert d['decisions']['loaded_operation'] is False
    assert CSV.is_file()
