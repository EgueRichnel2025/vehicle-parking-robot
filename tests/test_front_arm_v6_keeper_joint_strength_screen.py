import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'simulation/results/front_arm_v6_keeper_joint_strength_screen_v1.json'


def test_v6_keeper_strength_screen_records_structural_failures():
    report = json.loads(REPORT.read_text(encoding='utf-8'))

    assert report['status'] == 'preliminary_screen_only_not_passed'
    assert report['overall_result'] == 'V6_existing_keeper_load_path_not_structurally_acceptable_under_screened_loads'
    assert report['row_summary']['overall_pass'] is False
    assert report['row_summary']['total_checks'] == 24
    assert report['row_summary']['failed_checks'] > 0

    rows = {
        (row['scenario'], row['component'], row['check']): row
        for row in report['rows']
    }
    base = 'V6_reported_load_1p229kN'
    crossbar = rows[(base, 'cap_crossbar_1p5x1p8', 'bending_uniform_load_over_clear_span')]
    assert crossbar['screen_pass'] is False
    assert crossbar['utilization'] > 60.0

    spacer = rows[(base, 'M3_spacer_OD4_ID3p2', 'spacer_bending_single_spacer_takes_all')]
    assert spacer['screen_pass'] is False
    assert spacer['utilization'] > 1.0

    cheek = rows[(base, '4mm_host_side_cheek', 'combined_direct_plus_eccentric_bending_single_cheek')]
    assert cheek['screen_pass'] is False
    assert cheek['utilization'] > 1.0


def test_high_actuator_sensitivity_case_exceeds_v6_bolt_shear_comparator():
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    high = 'prior_actuator_high_sensitivity_2p176kN'
    rows = {
        (row['scenario'], row['component'], row['check']): row
        for row in report['rows']
    }
    bolt = rows[(high, 'M3x8_class8p8', 'bolt_shear_equal_two_fastener_share')]
    assert bolt['screen_pass'] is False
    assert bolt['stress_MPa'] > bolt['allowable_MPa']
