import ast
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


def test_base_frame_proxy_geometry_is_explicit_in_the_cad_manifest():
    g=manifest()['geometry']
    assert len(g['base_frame_proxy_members'])==7
    by_id={m['member_id']:m for m in g['base_frame_proxy_members']}
    assert by_id['front_base_longitudinal_proxy']['centre_portal_xyz_mm']==[0.0,-300.0,35.0]
    assert by_id['front_base_longitudinal_proxy']['envelope_dimensions_xyz_mm']==[1000.0,80.0,50.0]
    assert by_id['left_base_transverse_proxy']['centre_portal_xyz_mm']==[-470.0,0.0,35.0]
    assert by_id['left_base_transverse_proxy']['envelope_dimensions_xyz_mm']==[80.0,680.0,50.0]
    assert by_id['left_portal_upright_proxy']['envelope_dimensions_xyz_mm']==[60.0,60.0,1080.0]
    assert manifest()['frame']['member_envelopes_are_structural_sections'] is False

def test_base_foot_anchor_marker_and_studio_floor_are_separate_visual_metadata():
    g=manifest()['geometry']
    assert len(g['base_foot_envelope_proxies'])==2
    assert all(x['envelope_dimensions_xyz_mm']==[160.0,680.0,20.0] for x in g['base_foot_envelope_proxies'])
    assert len(g['base_anchor_marker_references'])==4
    assert all(x['radius_mm']==10.0 and x['depth_mm']==5.0 for x in g['base_anchor_marker_references'])
    floor=g['studio_floor_reference']
    assert floor['builder_node']=='STUDIO FLOOR'
    assert floor['centre_portal_xyz_mm']==[0.0,0.0,-16.0]
    assert floor['envelope_dimensions_xyz_mm']==[5000.0,5000.0,20.0]


def test_blender_scene_and_manifest_share_canonical_base_proxy_definitions():
    builder=(ROOT/'cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v3.py').read_text()
    assert 'for member in BASE_FRAME_PROXY_MEMBERS:' in builder
    assert 'for foot in BASE_FOOT_ENVELOPE_PROXIES:' in builder
    assert 'for marker in BASE_ANCHOR_MARKER_REFERENCES:' in builder
    assert 'STUDIO_FLOOR_REFERENCE["builder_node"]' in builder
    assert '"base_frame_proxy_members": [' in builder
    assert '"base_foot_envelope_proxies": [' in builder


def test_cad_manifest_base_proxy_geometry_matches_builder_source_constants():
    builder_path=ROOT/'cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v3.py'
    tree=ast.parse(builder_path.read_text())
    names={'BASE_FRAME_PROXY_MEMBERS','BASE_FOOT_ENVELOPE_PROXIES','BASE_ANCHOR_MARKER_REFERENCES','STUDIO_FLOOR_REFERENCE'}
    constants={}
    for node in tree.body:
        if isinstance(node,ast.Assign):
            for target in node.targets:
                if isinstance(target,ast.Name) and target.id in names:
                    constants[target.id]=ast.literal_eval(node.value)
    assert set(constants)==names
    g=manifest()['geometry']
    fields=('member_id','builder_node','member_group','centre_portal_xyz_mm','envelope_dimensions_xyz_mm')
    assert g['base_frame_proxy_members']==[{k:m[k] for k in fields} for m in constants['BASE_FRAME_PROXY_MEMBERS']]
    foot_fields=('member_id','builder_node','centre_portal_xyz_mm','envelope_dimensions_xyz_mm')
    assert g['base_foot_envelope_proxies']==[{k:m[k] for k in foot_fields} for m in constants['BASE_FOOT_ENVELOPE_PROXIES']]
    marker_fields=('marker_id','builder_node','centre_portal_xyz_mm','radius_mm','depth_mm','meaning')
    assert g['base_anchor_marker_references']==[{k:m[k] for k in marker_fields} for m in constants['BASE_ANCHOR_MARKER_REFERENCES']]
    floor_fields=('builder_node','centre_portal_xyz_mm','envelope_dimensions_xyz_mm')
    assert g['studio_floor_reference']=={k:constants['STUDIO_FLOOR_REFERENCE'][k] for k in floor_fields}
