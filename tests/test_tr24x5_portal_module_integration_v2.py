import json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / 'simulation/results/tr24x5_portal_module_integration_v2/tr24x5_portal_module_integration_v2.json'
ASSEMBLY = ROOT / 'cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3'
MANIFEST = ASSEMBLY / 'tr24x5_dual_screw_bench_portal_concept_v3.json'

def audit(): return json.loads(RESULT.read_text(encoding='utf-8'))
def manifest(): return json.loads(MANIFEST.read_text(encoding='utf-8'))

def test_v3_cad_assets_and_candidate_status_exist():
    d = manifest()
    assert d['status'] == 'CONCEPT_GEOMETRY_WITH_LOCAL_REDUCER_RELIEF_AND_WIDENED_BASE_STRUCTURAL_RECALCULATION_REQUIRED'
    assert d['safe_working_load'] is None
    assert d['test_permission'] is False
    for path in (ASSEMBLY / 'tr24x5_dual_screw_bench_portal_concept_v3.blend',
                 ASSEMBLY / 'tr24x5_dual_screw_bench_portal_concept_v3.glb',
                 ASSEMBLY / 'renders/tr24x5_dual_screw_bench_portal_concept_v3_isometric.png'):
        assert path.is_file() and path.stat().st_size > 1000

def test_support_span_and_screw_spacing_remain_orthogonal_and_unchanged():
    d = audit()
    assert d['measurement_supports']['span_mm'] == 280.0
    assert d['screw_axes']['spacing_mm'] == 440.0
    assert d['checks']['support_and_screw_spacing_axes_are_perpendicular'] is True
    assert d['screw_axes']['reference_points_xyz_mm'] == [[190.0, -220.0, 140.0], [190.0, 220.0, 140.0]]
    assert d['cross_shaft']['axis_point_xyz_mm'] == [163.0, 0.0, 140.0]

def test_widened_base_removes_plate_overhang_and_keeps_feet_inside_rails():
    d = audit()
    assert d['module_plate']['base_depth_mm'] == 680.0
    assert d['module_plate']['overhang_y_each_side_mm'] == 0.0
    assert d['mounting_feet']['rail_width_y_mm'] == 80.0
    assert d['mounting_feet']['minimum_transverse_overlap_mm'] == 42.0
    assert d['checks']['module_plate_fits_680mm_base_depth'] is True
    assert d['checks']['mounting_feet_fit_80mm_base_rails'] is True

def test_reducer_relief_clears_envelope_with_residual_plate_thickness():
    d = audit()
    relief = d['module_plate_relief']
    assert d['central_reducer_envelope']['original_interference_mm'] == 4.0
    assert relief['covers_reducer_xy'] is True
    assert relief['depth_mm'] == 6.1
    assert relief['nominal_clearance_z_mm'] == pytest.approx(2.1)
    assert relief['local_plate_thickness_after_relief_mm'] == pytest.approx(13.9)
    assert d['checks']['reducer_clear_of_relief_floor'] is True

def test_structural_recalculation_is_explicit_and_v2_is_not_reused_as_validation():
    d = audit()
    assert d['frame_geometry_change']['base_member_section_candidate'] == 'RHS_80x50x4'
    assert d['frame_geometry_change']['structural_recalculation_required'] is True
    assert any('prior space-frame V2 results' in item for item in d['limitations'])
