import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1.csv'
def data(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_combined_budget_uses_worst_case_key_and_socket_dimensions():
    d=data()['dimensional_basis']
    assert d['key_AF_max_mm']==4.0
    assert d['key_across_corners_max_mm']==4.53
    assert d['socket_AF_min_mm']==4.020
    assert d['socket_apothem_min_mm']==2.010

def test_safe_radial_offset_allowance_shrinks_with_angular_error():
    d=data(); r=d['sweep']['rows']
    by_angle={x['absolute_angular_misalignment_deg']:x for x in r}
    assert abs(by_angle[0.0]['conservative_all_direction_radial_offset_allowance_mm']-0.01)<1e-12
    assert abs(by_angle[0.25]['conservative_all_direction_radial_offset_allowance_mm']-0.0053803154154)<1e-10
    assert abs(by_angle[0.5]['conservative_all_direction_radial_offset_allowance_mm']-0.0007987959000)<1e-10
    assert by_angle[0.75]['centred_section_fits'] is False
    assert by_angle[0.75]['conservative_all_direction_radial_offset_allowance_mm']==0
    feasible=[x['conservative_all_direction_radial_offset_allowance_mm'] for x in r if x['centred_section_fits']]
    assert all(b<a for a,b in zip(feasible,feasible[1:]))

def test_angular_limit_and_interference_checkpoint_match_source_screen():
    d=data(); src=json.loads((ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.json').read_text())
    assert abs(d['critical_values']['maximum_geometric_angular_misalignment_deg']-src['worst_case_clearance']['maximum_angular_misalignment_deg_before_geometric_interference'])<1e-12
    assert abs(d['critical_values']['0p75deg_centred_interference_mm']-0.00374447132064)<1e-10

def test_combined_alignment_screen_is_not_a_release():
    d=data()['decisions']
    assert d['combined_tolerance_screened'] is True
    assert d['key_socket_fit_accepted'] is False
    assert d['tool_access_accepted'] is False
    assert d['manufacturing_release'] is False
    assert d['loaded_operation'] is False
    assert CSV.is_file()
