import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_mecanum_m6_thread_strip_preload_v1.json'
V3 = ROOT / 'simulation/results/compact_v2_mecanum_m6_tap_runout_variant_v3.json'
SCENE_V3 = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v3.blend'


def data():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_v3_tap_runout_geometry_covers_all_eight_shafts():
    v3 = json.loads(V3.read_text(encoding='utf-8'))
    assert v3['corner_count'] == 8
    assert v3['source_scene_unchanged'] is True
    assert SCENE_V3.is_file()
    assert all(x['shaft_mesh_quality']['closed_manifold'] for x in v3['per_corner'])
    assert all(abs(x['new_straight_drill_depth_mm'] - 13.2) < 1e-9 for x in v3['per_corner'])
    assert all(abs(x['target_full_form_engagement_mm'] - 10.0) < 1e-9 for x in v3['per_corner'])
    assert all(abs(x['straight_depth_runout_allowance_mm'] - 3.2) < 1e-9 for x in v3['per_corner'])


def test_m6_internal_and_external_thread_shear_areas_reproduce():
    d = data()['thread_strip_method']
    assert abs(d['internal_thread_shear_area_at_10mm_mm2'] - 121.9088505) < 1e-6
    assert abs(d['external_thread_shear_area_at_10mm_mm2'] - 86.4575745) < 1e-6


def test_material_benchmarks_are_not_assigned_to_the_actual_shaft():
    d = data()['shaft_internal_thread_material_sensitivity']
    s355 = next(x for x in d['cases'] if x['shaft_strength_benchmark'] == 'S355_like' and x['factor_of_safety'] == 2.0)
    assert abs(s355['internal_thread_strip_capacity_at_10mm_N'] - 12493.1791) < 0.01
    assert s355['status'] == 'PARAMETRIC_BENCHMARK_ONLY_NOT_ASSIGNED_TO_SHAFT'
    assert data()['authorizations']['material_strength_assigned'] is False


def test_preload_and_torque_sensitivities_are_reproducible():
    cases = {x['property_class']: x for x in data()['m6_fastener_preload_sensitivity']['cases']}
    assert cases['8.8']['M6_proof_load_N'] == 11600
    assert abs(cases['8.8']['target_preload_N'] - 8120) < 1e-6
    assert abs(cases['8.8']['torque_estimates_Nm']['0.2'] - 9.744) < 1e-9
    assert cases['10.9']['M6_proof_load_N'] == 16700
    assert cases['12.9']['M6_proof_load_N'] == 19500
    assert abs(cases['8.8']['remaining_proof_load_margin_N'] - 3480) < 1e-6


def test_external_axial_upper_bound_identifies_proof_load_overrun():
    rows = data()['m6_fastener_preload_sensitivity']['external_axial_bolt_tension_sensitivity']
    row = next(x for x in rows if x['property_class'] == '8.8' and x['assumed_external_axial_load_N'] == 5000)
    assert row['within_proof_load'] is False
    assert row['upper_bound_bolt_tension_N'] == 13120
    assert '100%' in row['assumption']


def test_10mm_engagement_is_explicitly_outside_normal_m6_range():
    d = data()['thread_geometry_basis']
    assert d['iso_965_normal_engagement_range_for_M6x1_mm'] == [3.0, 9.0]
    assert d['10mm_target_exceeds_normal_engagement_range'] is True


def test_standard_references_and_limitations_are_present():
    refs = data()['reference_standards']
    assert 'ISO_16224_2026' in refs
    assert 'ISO_898_1_2013' in refs
    assert 'ISO_965_2_2024' in refs
    assert 'low-head' in data()['m6_fastener_preload_sensitivity']['low_head_warning']


def test_source_is_not_released_for_manufacture_or_loaded_use():
    a = data()['authorizations']
    assert a['material_strength_assigned'] is False
    assert a['bolt_grade_selected'] is False
    assert a['tap_process_released'] is False
    assert a['structural_release'] is False
    assert a['manufacturing_release'] is False
    assert a['loaded_operation'] is False
