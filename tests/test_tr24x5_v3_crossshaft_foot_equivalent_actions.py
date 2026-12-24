import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'simulation/experiments/mechanical-design/build_tr24x5_v3_crossshaft_foot_equivalent_actions_v1.py'
spec = importlib.util.spec_from_file_location('crossshaft_foot_actions', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_pair_reduction_preserves_signed_force_and_couple():
    got = mod.reduce_pair({'-250.0': 100.0, '-236.0': -60.0}, [-250.0, -236.0], -243.0)
    assert got['signed_resultant_N'] == 40.0
    assert got['signed_moment_about_common_foot_Nm'] == -1.12
    assert got['equilibrium_check_force_residual_N'] == 0.0


def test_generated_register_keeps_axes_unresolved_and_refuses_wrench_promotion():
    data = mod.build()
    assert data['case_count'] == 4
    assert data['status'] == 'PARTIAL_SIGNED_SCALAR_FOOT_ACTIONS_WITH_UNRESOLVED_AXES_AND_MISSING_OFFSETS'
    assert data['authorization'] == {'populate_joint_wrenches': False, 'dimension_connections': False, 'run_plate_fea': False}
    for case in data['cases']:
        pair = case['central_common_foot']
        assert pair['bearing_spacing_mm'] == 14.0
        assert pair['reference_x_module_mm'] == -243.0
        assert set(pair['equivalent_actions_by_unresolved_plane']) == {'gear_plane_N', 'weight_plane_N'}
        assert case['wrench_status'] == 'NOT_A_6_COMPONENT_WRENCH'
        for plane in pair['equivalent_actions_by_unresolved_plane'].values():
            assert abs(plane['equilibrium_check_force_residual_N']) < 1e-10


def test_output_does_not_invent_xyz_or_connection_data():
    data = mod.build()
    encoded = json.dumps(data)
    assert 'UNRESOLVED' in encoded
    assert 'Fx' not in encoded and 'bolt_size' not in encoded and 'weld_size' not in encoded
