import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/front_arm_v7_rhs_cheek_attachment_screen_v1.json'


def test_v7_cheek_flat_wall_overlap_is_only_seven_mm():
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    geo = report['geometry']
    assert geo['flat_side_wall_overlap_X_by_Z_mm'] == [22.0, 7.0]
    assert geo['flat_side_wall_overlap_area_mm2'] == 154.0
    assert geo['cheek_height_above_flat_side_wall_mm'] == 17.0
    assert geo['actual_flat_overlap_rectangular_perimeter_mm'] == 58.0
    assert geo['legacy_full_cheek_perimeter_mm'] == 92.0
    assert report['status'] == 'geometry_and_first_order_load_path_screen_only'


def test_v7_rhs_joint_screen_keeps_weld_and_local_wall_unqualified():
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    assert 'NOT_SUPPORTED' in report['decision']
    assert len(report['load_scenarios']) == 2
    assert all(row['screen_pass'] is None for row in report['rows'])
    assert all(row['allowable_MPa'] is None for row in report['rows'])
    assert any('local wall bending' in item for item in report['limitations'])


def test_actual_overlap_weld_indicator_is_more_demanding_than_legacy_full_face():
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    rows = {
        (row['scenario'], row['component']): row
        for row in report['rows']
    }
    high = 'prior_actuator_high_sensitivity_2p176kN'
    actual = rows[(high, 'V7_cheek_to_RHS_actual_flat_overlap_surrogate')]
    legacy = rows[(high, 'V7_cheek_to_RHS_legacy_full_face_assumption')]
    assert actual['weld_von_mises_indicator_MPa'] > 90.0
    assert actual['weld_von_mises_indicator_MPa'] > 2.8 * legacy['weld_von_mises_indicator_MPa']
    assert actual['screen_pass'] is None
