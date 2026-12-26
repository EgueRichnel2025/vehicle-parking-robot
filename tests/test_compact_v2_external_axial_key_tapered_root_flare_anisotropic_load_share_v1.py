import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.json'
CSV = ROOT / 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.csv'
CAD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_beam_model_is_tied_to_the_verified_sharp_tapered_cad_study():
    d = read()
    assert d['sources']['verified_sharp_flare_geometry_report'].endswith('compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json')
    cad = json.loads(CAD.read_text(encoding='utf-8'))
    assert d['geometry']['root_footprint_mm'] == [5.0, 3.0]
    assert d['geometry']['tongue_body_footprint_mm'] == [4.0, 2.0]
    assert d['geometry']['flare_z_bounds_mm'] == [7.95, 8.5]
    assert cad['status'] == d['status'] or cad.get('all_checks_passed') is True


def test_tapered_rectangular_root_section_properties_are_positive_and_consistent():
    s = read()['geometry']['root_section_at_cheek_surface']
    assert 4.9 < s['width_x_mm'] < 5.0
    assert 2.9 < s['width_y_mm'] < 3.0
    assert s['area_mm2'] == s['width_x_mm'] * s['width_y_mm']
    assert s['Ixx_mm4'] > 0 and s['Iyy_mm4'] > s['Ixx_mm4']
    assert s['Sx_mm3'] > 0 and s['Sy_mm3'] > s['Sx_mm3']


def test_geometry_derived_axial_and_transverse_stiffnesses_are_positive_and_anisotropic():
    k = read()['beam_stiffness']
    assert k['stiffness_x_normalized'] > 0
    assert k['stiffness_y_normalized'] > 0
    assert k['stiffness_z_normalized'] > 0
    assert not math.isclose(k['stiffness_x_normalized'], k['stiffness_y_normalized'], rel_tol=1e-4)
    assert k['integration_steps_in_flare'] == 400
    assert k['poisson_ratio_assumption'] == 0.30


def test_compliance_includes_flare_and_constant_body_segments_to_load_centroid():
    k = read()['beam_stiffness']
    assert abs(k['load_application_lever_mm'] - 1.225) < 1e-12
    assert k['flare_length_inside_beam_mm'] > 0
    assert k['body_length_to_load_centroid_mm'] > 0


def test_all_180_v3_cheek_group_wrenches_are_recomputed():
    d = read()
    assert d['case_count'] == 180
    assert d['summary']['group_count'] == 180
    with CSV.open(newline='', encoding='utf-8') as f:
        assert len(list(csv.DictReader(f))) == 180


def test_equal_isotropic_reference_reproduces_saved_v3_point_support_reactions():
    assert read()['summary']['equal_isotropic_reproduction_error_n'] < 1e-7


def test_anisotropic_group_solver_closes_force_and_moment_equilibrium():
    s = read()['summary']
    assert s['max_force_equilibrium_residual_n'] < 1e-7
    assert s['max_moment_equilibrium_residual_nmm'] < 1e-6


def test_anisotropic_stress_results_are_finite_and_compared_to_equal_isotropic():
    d = read()
    assert math.isfinite(d['summary']['anisotropic_max_root_normal_stress_proxy_mpa'])
    assert d['summary']['anisotropic_max_root_normal_stress_proxy_mpa'] > 0
    assert d['summary']['maximum_stress_ratio_anisotropic_to_equal_isotropic'] > 0
    assert d['worst_anisotropic_case']['anisotropic_reactions']


def test_analytical_screen_does_not_claim_fea_strength_or_release_authorization():
    d = read()
    assert all(v is False for v in d['authorizations'].values())
    assert any('no FEA' in x for x in d['limitations'])
    assert any('No material allowable' in x for x in d['limitations'])


def test_rectangular_section_inertia_matches_closed_form_geometry():
    import importlib.util
    path = ROOT / 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py'
    spec = importlib.util.spec_from_file_location('sharp_flare_model_unit', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    z0, z1 = 7.95, 8.55
    result = module.section(8.0, z0, z1)
    fraction = (8.0 - z0) / (z1 - z0)
    wx = 5.0 + fraction * (4.0 - 5.0)
    wy = 3.0 + fraction * (2.0 - 3.0)
    assert math.isclose(result['width_x_mm'], wx, rel_tol=1e-12)
    assert math.isclose(result['width_y_mm'], wy, rel_tol=1e-12)
    assert math.isclose(result['Ixx_mm4'], wx * wy**3 / 12.0, rel_tol=1e-12)
    assert math.isclose(result['Iyy_mm4'], wy * wx**3 / 12.0, rel_tol=1e-12)


def test_uniformly_larger_flare_and_tongue_sections_increase_all_three_stiffnesses():
    import importlib.util
    path = ROOT / 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py'
    spec = importlib.util.spec_from_file_location('sharp_flare_model_scale_unit', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    original_root = module.FLARE_ROOT_DIMS_MM
    original_body = module.TONGUE_BODY_DIMS_MM
    try:
        base = module.integrate_beam_stiffness(7.95, 8.55)
        module.FLARE_ROOT_DIMS_MM = tuple(v * 1.05 for v in original_root)
        module.TONGUE_BODY_DIMS_MM = tuple(v * 1.05 for v in original_body)
        larger = module.integrate_beam_stiffness(7.95, 8.55)
        for direction in ('stiffness_x_normalized', 'stiffness_y_normalized', 'stiffness_z_normalized'):
            assert larger[direction] > base[direction]
    finally:
        module.FLARE_ROOT_DIMS_MM = original_root
        module.TONGUE_BODY_DIMS_MM = original_body


def test_flare_compliance_is_directionally_anisotropic_for_a_non_square_section():
    import importlib.util
    path = ROOT / 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py'
    spec = importlib.util.spec_from_file_location('sharp_flare_model_anisotropy_unit', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.integrate_beam_stiffness(7.95, 8.55)
    assert not math.isclose(result['stiffness_x_normalized'], result['stiffness_y_normalized'], rel_tol=1e-4)
    assert result['stiffness_z_normalized'] > 0


def test_midpoint_compliance_integration_is_converged_between_400_and_800_steps():
    import importlib.util
    path = ROOT / 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py'
    spec = importlib.util.spec_from_file_location('sharp_flare_model_convergence_unit', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        module.INTEGRATION_STEPS = 400
        coarse = module.integrate_beam_stiffness(7.95, 8.55)
        module.INTEGRATION_STEPS = 800
        fine = module.integrate_beam_stiffness(7.95, 8.55)
        for direction in ('stiffness_x_normalized', 'stiffness_y_normalized', 'stiffness_z_normalized'):
            relative_error = abs(fine[direction] - coarse[direction]) / fine[direction]
            assert relative_error < 1e-5
    finally:
        module.INTEGRATION_STEPS = 400
