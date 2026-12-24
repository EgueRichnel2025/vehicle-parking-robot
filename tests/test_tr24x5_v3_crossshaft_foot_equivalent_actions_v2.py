import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'simulation/experiments/mechanical-design/build_tr24x5_v3_crossshaft_foot_equivalent_actions_v2.py'
spec = importlib.util.spec_from_file_location('crossshaft_v3_foot_actions_v2', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_common_foot_reduction_sign_and_spacing_couple():
    ry = {'-250.0': 10.0, '-236.0': -5.0, '-420.0': 0.0, '-20.0': 0.0}
    rz = {'-250.0': 20.0, '-236.0': 10.0, '-420.0': 0.0, '-20.0': 0.0}
    got = mod.reduce_central_pair(ry, rz, -12.0)
    assert got['force_on_common_foot_N'] == {'Fx': -12.0, 'Fy': -5.0, 'Fz': -30.0}
    assert math.isclose(got['moment_about_common_foot_Nm']['My'], -0.07, abs_tol=1e-12)
    assert math.isclose(got['moment_about_common_foot_Nm']['Mz'], 0.105, abs_tol=1e-12)


def test_v3_beam_geometry_and_scenario_expansion_are_current():
    data, rows = mod.build()
    assert data['geometry']['cross_shaft_length_mm'] == 516.5
    assert data['geometry']['main_bar_diameter_mm'] == 18.0
    assert data['geometry']['bearing_journal_diameter_mm'] == 20.0
    assert data['geometry']['bearing_journal_width_mm'] == 14.0
    assert data['base_v4_scenario_count'] == 384
    assert data['scenario_count'] == 768
    assert data['central_axial_alternatives_per_base_scenario'] == 2
    assert len(rows) == 2304
    assert data['authorization']['run_foundation_plate_fea'] is False
    for case in data['cases']:
        assert set(case['cross_shaft_feet']) == {'left_NU204', 'central_7204_DB_O', 'right_NU204'}
        assert case['cross_shaft_feet']['central_7204_DB_O']['force_on_common_foot_N']['Fx'] is not None
        assert case['cross_shaft_feet']['left_NU204']['force_on_foot_N']['Fx'] is None
        assert case['cross_shaft_feet']['right_NU204']['force_on_foot_N']['Fx'] is None


def test_central_axial_alternatives_reverse_pair_action():
    data, _ = mod.build()
    grouped = {}
    for row in data['cases']:
        base = row['base_v4_scenario_id']
        grouped.setdefault(base, {})[row['central_gear_axial_sign']] = row['cross_shaft_feet']['central_7204_DB_O']['force_on_common_foot_N']['Fx']
    rows_by_base = {}
    for row in data['cases']:
        rows_by_base.setdefault(row['base_v4_scenario_id'], {})[row['central_gear_axial_sign']] = row
    for alternatives in rows_by_base.values():
        assert set(alternatives) == {-1, 1}
        plus = alternatives[1]
        minus = alternatives[-1]
        expected_delta = 2.0 * abs(plus['axial_source']['central_gear_axial_force_signed_X_N'])
        actual_delta = plus['cross_shaft_feet']['central_7204_DB_O']['force_on_common_foot_N']['Fx'] - minus['cross_shaft_feet']['central_7204_DB_O']['force_on_common_foot_N']['Fx']
        assert math.isclose(actual_delta, expected_delta, abs_tol=1e-9)
