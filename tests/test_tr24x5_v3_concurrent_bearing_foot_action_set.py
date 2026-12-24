import importlib.util
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'simulation/experiments/mechanical-design/build_tr24x5_v3_concurrent_bearing_foot_action_set_v1.py'
spec = importlib.util.spec_from_file_location('concurrent_foot_actions', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_concurrent_set_covers_all_nine_bearing_feet_and_all_axial_variants():
    data, rows = mod.build()
    assert data['base_v4_scenario_count'] == 384
    assert data['scenario_count'] == 768
    assert data['bearing_foot_interface_count'] == 9
    assert len(rows) == data['expected_action_row_count'] == 6912
    for scenario in data['scenarios']:
        actions = scenario['bearing_foot_actions']
        assert len(actions) == 9
        assert set(actions) == set(data['radial_envelopes'])
        assert scenario['scenario_id'].endswith(f"|CA{scenario['central_gear_axial_sign']:+d}")


def test_concurrent_rows_keep_same_v4_scenario_lineage():
    data, rows = mod.build()
    cross_path = ROOT / 'simulation/results/tr24x5_v3_crossshaft_foot_equivalent_actions_v2/tr24x5_v3_crossshaft_foot_equivalent_actions_v2.json'
    screw_path = ROOT / 'simulation/results/tr24x5_v3_screw_motor_foot_equivalent_actions_v1/tr24x5_v3_screw_motor_foot_equivalent_actions_v1.json'
    import json
    cross = json.loads(cross_path.read_text())
    screw = json.loads(screw_path.read_text())
    cross_by_id = {(x['base_v4_scenario_id'], x['central_gear_axial_sign']): x for x in cross['cases']}
    screw_by_id = {x['source_scenario_id']: x for x in screw['cases']}
    for scenario in data['scenarios']:
        base_id = scenario['base_v4_scenario_id']
        cross_key = (base_id, scenario['central_gear_axial_sign'])
        assert cross_key in cross_by_id and base_id in screw_by_id
        assert scenario['case_id'] == screw_by_id[base_id]['case_id']
        assert scenario['load_share_case_id'] == screw_by_id[base_id]['load_share_case_id']
        assert scenario['central_gear_axial_sign'] == cross_by_id[cross_key]['central_gear_axial_sign']
        assert scenario['drive_sense'] == screw_by_id[base_id]['drive_sense']


def test_unknown_components_remain_null_and_standoffs_are_not_loaded():
    data, _ = mod.build()
    assert data['module_standoff_status']['standoff_count'] == 4
    assert data['module_standoff_status']['interface_actions_available'] is False
    assert data['authorization'] == {
        'populate_complete_joint_wrenches': False,
        'dimension_connections': False,
        'run_foundation_plate_fea': False,
    }
    sample = data['scenarios'][0]['bearing_foot_actions']
    for iid in ('cross_shaft_left_nu204', 'cross_shaft_right_nu204'):
        assert sample[iid]['force_on_foot_N']['Fx'] is None
        assert sample[iid]['moment_about_foot_Nm']['Mx'] is None
    for iid in ('screw_1_fixed_7204_db_o_pair', 'screw_2_fixed_7204_db_o_pair'):
        assert sample[iid]['force_on_foot_N']['Fy'] is None
        assert sample[iid]['moment_about_foot_Nm']['My'] is None
        extras = sample[iid]['additional_axial_actions']
        assert len(extras) == 2
        assert extras[0].get('value_N') is not None
        assert extras[1]['signed_value_N'] is None
    assert sample['motor_input_6204_locating_support']['force_on_foot_N']['Fy'] is not None
    assert sample['motor_input_nu204_floating_support']['force_on_foot_N']['Fy'] is None
    assert sample['cross_shaft_central_7204_db_o']['additional_axial_actions'] == []


def test_csv_has_one_row_per_foot_per_scenario():
    OUT = ROOT / 'simulation/results/tr24x5_v3_concurrent_bearing_foot_action_set_v1/tr24x5_v3_concurrent_bearing_foot_action_set_v1.csv'
    mod.OUT.mkdir(parents=True, exist_ok=True)
    data, rows = mod.build()
    with OUT.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with OUT.open(newline='') as handle:
        parsed = list(csv.DictReader(handle))
    assert len(parsed) == 6912
    assert len({r['scenario_id'] for r in parsed}) == 768
    assert all(sum(r['scenario_id'] == sid for r in parsed) == 9 for sid in {r['scenario_id'] for r in parsed})
