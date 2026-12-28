import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
V3=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v3.blend'
def data(): return json.loads(REPORT.read_text(encoding='utf-8'))
def test_v4_is_separate_and_preserves_v3_source():
    d=data()
    assert SCENE.is_file() and V3.is_file()
    assert d['source_scene_unchanged'] is True
    assert d['corner_count']==8
    assert d['variant_scene'].endswith('compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend')
def test_all_eight_head_envelopes_match_max_iso7380_dimensions():
    d=data()['design_parameters']
    assert d['head_diameter_max_mm']==10.5
    assert d['head_height_max_mm']==3.3
    assert d['bearing_face_diameter_min_mm']==9.26
    assert d['socket_across_flats_max_mm']==4.095
    assert d['socket_depth_max_mm']==2.26
    assert len(data()['per_corner'])==8
    assert all(x['object'].endswith(('Front_13','Front_18','Front_23','Front_8','Rear_13','Rear_18','Rear_23','Rear_8')) for x in data()['per_corner'])
    assert all(abs(x['head_geometry']['socket_bottom_wall_min_mm']-1.04)<1e-9 for x in data()['per_corner'])
def test_each_screw_mesh_is_closed_and_has_no_positive_interface_intersection():
    d=data()
    assert d['all_screws_closed_manifold'] is True
    assert all(x['mesh_quality']['non_manifold_edges']==0 for x in d['per_corner'])
    assert all(x['exact_intersections']['head_to_cap']['positive_above_1e-6_mm3'] is False for x in d['per_corner'])
    assert all(x['exact_intersections']['screw_to_shaft']['positive_above_1e-6_mm3'] is False for x in d['per_corner'])
def test_no_fastener_or_structural_release_is_claimed():
    a=data()['authorization']
    assert a['fastener_product_selected'] is False
    assert a['preload_or_torque_selected'] is False
    assert a['structural_release'] is False
    assert a['manufacturing_release'] is False
    assert a['loaded_operation'] is False
