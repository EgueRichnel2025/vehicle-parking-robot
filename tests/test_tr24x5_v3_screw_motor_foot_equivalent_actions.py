import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'simulation/experiments/mechanical-design/build_tr24x5_v3_screw_motor_foot_equivalent_actions_v1.py'
spec = importlib.util.spec_from_file_location('screw_motor_foot_actions', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_beam_solver_equilibrium_for_centre_point_load():
    reactions = mod.solve_beam(0.0, 1000.0, [0.0, 1000.0], {500.0: -100.0}, [], 20.0)
    assert math.isclose(reactions['0.0'], 50.0, abs_tol=1e-8)
    assert math.isclose(reactions['1000.0'], 50.0, abs_tol=1e-8)


def test_common_screw_foot_reduction_includes_spacing_couple():
    rx = {'-326.0': 10.0, '-312.0': -5.0}
    rz = {'-326.0': 20.0, '-312.0': 10.0}
    got = mod.reduce_two_bearing_foot(rx, rz, [-326.0, -312.0], -319.0)
    assert got['force_on_common_foot_N'] == {'Fx': -5.0, 'Fy': None, 'Fz': -30.0}
    assert math.isclose(got['moment_about_common_foot_Nm']['Mx'], 0.07, abs_tol=1e-12)
    assert math.isclose(got['moment_about_common_foot_Nm']['Mz'], -0.105, abs_tol=1e-12)


def test_v4_scenarios_propagate_without_promoting_to_complete_wrenches():
    data = mod.build()
    assert data['scenario_count'] == 384
    assert data['motor_input_central_axial_alternative_count'] == 768
    assert data['csv_row_count'] == 3072
    assert data['authorization'] == {
        'populate_complete_joint_wrenches': False,
        'dimension_connections': False,
        'run_foundation_plate_fea': False,
    }
    for row in data['cases']:
        assert set(row['screws']) == {'left', 'right'}
        for side in ('left', 'right'):
            fixed = row['screws'][side]['fixed_7204_common_foot']
            floating = row['screws'][side]['floating_nu204_foot']
            assert fixed['force_on_common_foot_N']['Fy'] is None
            assert fixed['moment_about_common_foot_Nm']['My'] is None
            assert floating['force_on_foot_N']['Fy'] is None
            assert fixed['axial_load_combination'].startswith('NOT_COMBINED')
            assert fixed['static_wedge_thread_axial_thrust_reference_N'] > 0
        motor = row['motor_input']['central_axial_sign_alternatives']
        assert set(motor) == {'-1', '1'}
        for alternative in motor.values():
            assert alternative['6204_locating_foot']['conditional_axial_locator_action_Fy_N'] is not None
            assert alternative['NU204_floating_foot']['axial_path_status'].startswith('FLOATING_ROLE')


def test_mesh_reaction_axes_are_not_mislabelled_as_screw_axial_or_radial_components():
    data = mod.build()
    case = data['cases'][0]
    left = case['screws']['left']
    gear = left['gear_load_on_screw_xyz_N']
    # Screw axis is module Y: screw axial load remains separate from its X/Z beam planes.
    assert gear['Fy'] is not None
    assert gear['Fx'] != 0
    assert gear['Fz'] != 0
    assert left['fixed_7204_common_foot']['gear_mesh_axial_force_on_screw_axis_Y_N'] == gear['Fy']
