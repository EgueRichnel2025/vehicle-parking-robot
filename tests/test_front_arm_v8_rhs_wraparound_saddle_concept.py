import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json'
VALIDATION = ROOT / 'cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept_validation.json'
SCREEN = ROOT / 'simulation/results/front_arm_v8_rhs_saddle_load_screen_v1.json'


def test_v8_u_saddle_engages_side_walls_and_roof():
    cad = json.loads(CAD.read_text(encoding='utf-8'))
    val = json.loads(VALIDATION.read_text(encoding='utf-8'))
    geo = cad['geometry']
    assert geo['side_wall_overlap_height_mm'] == 26.0
    assert geo['side_wall_overlap_height_gain_vs_V7'] > 3.7
    assert geo['top_roof_nominal_coverage_area_mm2'] == 1672.0
    assert geo['two_side_plus_roof_nominal_contact_area_mm2'] == 2816.0
    assert val['status'] == 'validated_sampled_geometry_and_service_envelopes'
    assert val['pair_check_summary']['penetrating_triangle_pairs'] == 0
    assert val['tool_access']['blocker_count'] == 0


def test_v8_load_screen_is_comparative_not_a_pass_fail():
    report = json.loads(SCREEN.read_text(encoding='utf-8'))
    assert report['status'] == 'preliminary_comparative_screen_only_no_code_pass_fail'
    assert report['matched_high_load_comparison']['V8_22x26_indicator_MPa'] < report['matched_high_load_comparison']['V7_actual_22x7_indicator_MPa']
    assert report['matched_high_load_comparison']['indicator_reduction_percent'] > 45.0
    assert all(row['allowable_MPa'] is None for row in report['rows'])
    assert all(row['screen_pass'] is None for row in report['rows'])
