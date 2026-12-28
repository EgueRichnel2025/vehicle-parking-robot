import json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_screen_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_bearing_pressure_v1.csv'
def data(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_iso7380_m6_reference_dimensions_and_loadability_are_recorded():
    d=data()['iso7380_1_m6_reference']
    assert (d['head_diameter_min_mm'],d['head_diameter_max_mm'])==(10.07,10.50)
    assert d['bearing_face_diameter_min_mm']==9.26
    assert (d['head_height_min_mm'],d['head_height_max_mm'])==(3.0,3.3)
    assert d['socket_depth_max_mm']==2.26
    assert d['head_loadability_fraction_of_thread_ultimate']==0.80

def test_existing_proxy_is_not_mislabelled_as_iso7380():
    d=data()
    assert d['mechanical_implications']['head_geometry_proxy_matches_iso7380_1_m6'] is False
    assert abs(d['mechanical_implications']['proxy_head_diameter_below_standard_minimum_mm']-0.07)<1e-9
    assert abs(d['mechanical_implications']['proxy_socket_depth_above_standard_maximum_mm']-0.24)<1e-9

def test_bearing_annulus_corrects_legacy_pressure_understatement():
    d=data()
    assert abs(d['legacy_projected_bearing_area_mm2']-45.357)<0.01
    assert abs(d['iso7380_minimum_bearing_face_annulus_mm2']-34.1629)<0.01
    assert d['legacy_to_iso7380_pressure_understatement_factor']>1.32
    assert abs(d['axial_pressure_sensitivity'][-1]['iso7380_min_bearing_face_average_pressure_MPa']-146.36)<0.1

def test_csv_load_sweep_and_no_release_flags():
    assert CSV.is_file()
    rows=CSV.read_text(encoding='utf-8').splitlines()
    assert len(rows)==9
    a=data()['authorization']
    assert a['fastener_selected'] is False
    assert a['cap_bearing_capacity_approved'] is False
    assert a['structural_release'] is False
    assert a['manufacturing_release'] is False
    assert a['loaded_operation'] is False
