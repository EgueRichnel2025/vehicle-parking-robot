import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json'
VALIDATION = ROOT / 'cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept_validation.json'
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_machined_saddle_c_weld_concept.blend'
SCREEN = ROOT / 'simulation/results/front_arm_v8_c_weld_group_screen_v1.json'


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def test_machined_saddle_c_weld_layout_has_six_explicit_beads_and_130mm_path():
    report = _load(CAD)
    validation = _load(VALIDATION)
    assert SCENE.exists()
    assert report['status'] == 'fabrication_concept_not_released'
    assert report['manufacturing_route']['billet_dimensions_mm'] == [100.0, 38.0, 22.0]
    assert report['manufacturing_route']['nominal_open_pocket_mm'] == [76.0, 26.0, 22.0]
    layout = report['RHS_attachment_candidate']
    assert len(layout['segments_per_side']) == 3
    assert layout['weld_length_per_side_mm'] == 65.0
    assert layout['weld_total_length_mm'] == 130.0
    assert layout['weld_leg_size_mm_assumed_not_selected'] == 3.0
    assert abs(layout['effective_throat_mm_geometric_equal_leg'] - 3.0 / (2.0 ** 0.5)) < 1e-8
    assert validation['status'] == 'validated_weld_bead_meshes_and_layout_metadata'
    assert validation['weld_object_count'] == 6
    assert abs(validation['total_mesh_volume_mm3'] - 585.0) < 1e-3
    assert all(validation['checks'].values())


def test_c_weld_group_sensitivity_has_no_code_allowable_or_pass_fail():
    report = _load(SCREEN)
    assert report['status'] == 'parametric_line_weld_group_sensitivity_no_code_pass_fail'
    assert report['layout']['weld_length_per_side_mm'] == 65.0
    assert report['layout']['weld_length_total_mm'] == 130.0
    assert len(report['rows']) == 24
    assert all(row['allowable_MPa'] is None for row in report['rows'])
    assert all(row['screen_pass'] is None for row in report['rows'])
    high = [row for row in report['rows'] if row['load_case'] == 'legacy_high_2p176kN'
            and row['distribution'] == 'one_side_full' and row['out_of_plane_eccentricity_mm'] == 12.0]
    values = {row['weld_leg_mm_assumed_not_selected']: row['max_VM_indicator_MPa'] for row in high}
    assert set(values) == {2.5, 3.0, 3.5}
    assert values[2.5] > values[3.0] > values[3.5]
