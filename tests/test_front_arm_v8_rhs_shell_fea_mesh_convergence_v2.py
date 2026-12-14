import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MESH_1P5 = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p5.json'
MESH_1P4 = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p4.json'
CONVERGENCE = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v2.json'


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _assert_numerical_solution(report):
    assert report['status'] == 'linear_elastic_solution_converged_mesh_convergence_pending'
    assert len(report['load_case_results']) == 2
    for case in report['load_case_results']:
        assert case['relative_residual'] < 2e-7
        assert case['force_balance_error_percent'] < 1e-5
        assert case['applied_force_sum_N'] > 2000


def test_v8_1p5_mm_mesh_is_a_converged_linear_solve():
    report = _load(MESH_1P5)
    _assert_numerical_solution(report)
    assert report['mesh']['max_element_edge_mm'] == 1.5
    assert report['mesh']['active_elements'] == 59820
    assert report['mesh']['nodes'] == 76858
    assert report['mesh']['degrees_of_freedom'] == 230574
    assert report['mesh']['minimum_RHS_wall_through_thickness_elements'] == 3
    case = next(x for x in report['load_case_results'] if x['distribution'] == 'one_side_full')
    saddle = next(x for x in case['stress_summary'] if x['part'] == 'V8_saddle' and x['region'] == 'all')
    assert 162.0 < saddle['von_mises_max_gauss_MPa'] < 164.0


def test_v8_1p4_mm_mesh_is_four_elements_through_rhs_wall():
    report = _load(MESH_1P4)
    _assert_numerical_solution(report)
    assert report['mesh']['max_element_edge_mm'] == 1.4
    assert report['mesh']['active_elements'] == 90424
    assert report['mesh']['nodes'] == 110124
    assert report['mesh']['degrees_of_freedom'] == 330372
    assert report['mesh']['minimum_RHS_wall_through_thickness_elements'] == 4
    assert report['solver_controls']['cg_max_iterations'] == 12000
    assert report['solver_controls']['cg_relative_tolerance'] == 1e-8


def test_four_level_convergence_report_does_not_overclaim_local_convergence():
    report = _load(CONVERGENCE)
    assert len(report['mesh_levels']) == 4
    assert [x['max_edge_mm'] for x in report['mesh_levels']] == [2.25, 1.75, 1.5, 1.4]
    assert len(report['rows']) == 78
    summary = report['comparison_summary']
    assert summary['global_displacement_stable_on_last_two_refinements'] is True
    assert summary['local_stress_converged_on_last_two_refinements'] is False
    assert summary['maximum_absolute_local_stress_change_percent_last_two_refinements'] > 5.0
    assert report['status'] == 'GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED'
    assert 'No structural pass' in report['decision']
