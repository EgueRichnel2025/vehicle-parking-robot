import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COARSE = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1.json'
FINE = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p75.json'
CONVERGENCE = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v1.json'


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def test_v8_fea_models_have_converged_linear_solves_and_force_balance():
    for path in (COARSE, FINE):
        report = _load(path)
        assert report['status'] == 'linear_elastic_solution_converged_mesh_convergence_pending'
        assert len(report['load_case_results']) == 2
        for case in report['load_case_results']:
            assert case['relative_residual'] < 2e-7
            assert case['force_balance_error_percent'] < 1e-5
            assert case['applied_force_sum_N'] > 2000


def test_fine_mesh_resolves_three_elements_through_rhs_wall_and_reports_hotspots():
    report = _load(FINE)
    assert report['mesh']['active_elements'] == 44040
    assert report['mesh']['nodes'] == 57000
    assert report['mesh']['minimum_RHS_wall_through_thickness_elements'] == 3
    case = next(x for x in report['load_case_results'] if x['distribution'] == 'one_side_full')
    saddle = next(x for x in case['stress_summary'] if x['part'] == 'V8_saddle' and x['region'] == 'all')
    host = next(x for x in case['stress_summary'] if x['part'] == 'RHS_host' and x['region'] == 'all')
    assert 150.0 < saddle['von_mises_max_gauss_MPa'] < 155.0
    assert 75.0 < host['von_mises_max_gauss_MPa'] < 78.0
    assert saddle['von_mises_max_element_centroid_xyz_mm'][1] > 48.0
    assert host['von_mises_max_element_centroid_xyz_mm'][0] < 3.0


def test_mesh_convergence_report_rejects_local_stress_convergence_claim():
    report = _load(CONVERGENCE)
    assert report['status'] == 'GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED'
    summary = report['comparison_summary']
    assert summary['global_displacement_within_2_percent'] is True
    assert summary['local_stress_percentiles_within_5_percent'] is False
    assert summary['local_peak_stresses_within_5_percent'] is False
    assert 1.0 < summary['maximum_absolute_displacement_change_percent'] < 2.0
    assert summary['maximum_absolute_peak_stress_change_percent'] > 10.0
