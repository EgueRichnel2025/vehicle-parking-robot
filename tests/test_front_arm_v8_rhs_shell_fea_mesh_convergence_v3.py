import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WALL_REFINED = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p4_wall0p9.json'
CONVERGENCE = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v3.json'


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def test_v8_targeted_rhs_wall_mesh_has_five_elements_through_thickness():
    report = _load(WALL_REFINED)
    assert report['status'] == 'linear_elastic_solution_converged_mesh_convergence_pending'
    assert report['mesh']['max_element_edge_mm'] == 1.4
    assert report['mesh']['RHS_wall_max_element_edge_mm'] == 0.9
    assert report['mesh']['minimum_RHS_wall_through_thickness_elements'] == 5
    assert report['mesh']['active_elements'] == 104956
    assert report['mesh']['nodes'] == 125091
    assert report['mesh']['degrees_of_freedom'] == 375273
    assert report['solver_controls']['RHS_wall_max_element_edge_mm'] == 0.9
    assert report['solver_controls']['cg_max_iterations'] == 16000
    assert len(report['load_case_results']) == 2
    for case in report['load_case_results']:
        assert case['relative_residual'] < 2e-7
        assert case['force_balance_error_percent'] < 1e-5


def test_v8_five_level_comparison_separates_global_and_wall_refinement():
    report = _load(CONVERGENCE)
    assert len(report['mesh_levels']) == 5
    assert [x['max_edge_mm'] for x in report['mesh_levels']] == [2.25, 1.75, 1.5, 1.4, 1.4]
    assert [x['rhs_wall_max_edge_mm'] for x in report['mesh_levels']] == [2.25, 1.75, 1.5, 1.4, 0.9]
    assert report['mesh_levels'][-1]['wall_elements_through_thickness'] == 5
    assert len(report['rows']) == 104
    final_pair = [x for x in report['rows'] if x['pair_index'] == 4]
    assert final_pair
    assert all(x['from_max_edge_mm'] == 1.4 and x['to_max_edge_mm'] == 1.4 for x in final_pair)
    assert all(x['from_rhs_wall_max_edge_mm'] == 1.4 and x['to_rhs_wall_max_edge_mm'] == 0.9 for x in final_pair)
    summary = report['comparison_summary']
    assert summary['targeted_wall_refinement_local_stress_within_5_percent'] is True
    assert summary['maximum_absolute_local_stress_change_percent_final_targeted_wall_refinement'] < 5.0
    assert summary['local_stress_converged_on_last_two_refinements'] is False
    assert report['status'] == 'GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED'
    assert 'No structural pass' in report['decision']
