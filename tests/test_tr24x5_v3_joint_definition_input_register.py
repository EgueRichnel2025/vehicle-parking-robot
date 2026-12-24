import copy, json, runpy
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
def data(): return json.loads(RESULT.read_text())
def test_nine_bearing_foot_interfaces_have_real_geometry_and_unfilled_joint_fields():
    d=data()
    assert len(d["bearing_foot_joints"])==9
    for foot in d["bearing_foot_joints"]:
        assert foot["foot_envelope_dimensions_xyz_mm"][2]==14.0
        assert foot["foot_bottom_and_top_z_module_mm"]==[-32.0,-18.0]
        contact=foot["plate_contact_geometry_reference"]
        assert foot["foot_portal_envelope_dimensions_xyz_mm"]==[foot["foot_envelope_dimensions_xyz_mm"][1],foot["foot_envelope_dimensions_xyz_mm"][0],14.0]
        assert contact["plate_top_z_portal_mm"]==96.0
        assert contact["foot_lower_face_z_portal_mm"]==96.0
        assert contact["nominal_vertical_gap_mm"]==0.0
        assert contact["nominal_geometric_contact_area_mm2"]==contact["contact_face_dimensions_xy_portal_mm"][0]*contact["contact_face_dimensions_xy_portal_mm"][1]
        assert contact["interpretation"]=="GEOMETRIC_FOOTPRINT_ONLY_NO_FASTENER_TOPOLOGY_CONTACT_PRESSURE_OR_LOAD_SHARE"
        planform=contact["plate_planform_inclusion_check"]
        assert planform["footprint_within_plate_outer_bounds"]
        assert all(value >= 0 for value in planform["outer_edge_clearance_xy_mm"].values())
        assert not planform["reducer_relief_planar_overlap"]
        assert planform["reducer_relief_planar_clearance_mm"] > 0
        assert planform["calculation"]=="AABB_PLAN_VIEW_ONLY_NO_TOLERANCE_OR_STRESS_CHECK"
        assert len(foot["visual_fastener_references"])==2
        assert foot["joint_definition"]["connection_method"] is None
        assert foot["joint_definition"]["hole_geometry_and_centres_module_xy_mm"] is None
        assert foot["joint_definition"]["fastener_specification"] is None
        assert foot["joint_definition"]["six_component_wrench_file_and_case_ids"] is None
def test_footprints_clear_the_reducer_relief_with_minimum_15_mm_planar_gap():
    d=data()
    clearances=[f["plate_contact_geometry_reference"]["plate_planform_inclusion_check"]["reducer_relief_planar_clearance_mm"] for f in d["bearing_foot_joints"]]
    assert min(clearances)==15.0
    assert all(not f["plate_contact_geometry_reference"]["plate_planform_inclusion_check"]["reducer_relief_planar_overlap"] for f in d["bearing_foot_joints"])

def test_all_bearing_foot_contact_footprints_remain_inside_plate_outer_planform():
    for foot in data()["bearing_foot_joints"]:
        check=foot["plate_contact_geometry_reference"]["plate_planform_inclusion_check"]
        assert check["footprint_within_plate_outer_bounds"]
        assert min(check["outer_edge_clearance_xy_mm"].values()) >= 0.0

def test_four_standoffs_have_eight_separate_joint_definitions():
    d=data()
    assert len(d["module_standoff_joints"])==4
    for s in d["module_standoff_joints"]:
        assert s["plate_to_standoff_joint"]["connection_method"] is None
        assert s["standoff_to_portal_frame_joint"]["connection_method"] is None
        assert s["envelope_dimensions_xyz_mm"]==[42.0,42.0,16.0]
def test_visual_cylinder_references_are_explicitly_not_hole_or_bolt_specifications():
    d=data()
    assert any("not hole geometry" in s for s in d["visual_geometry_warning"])
    assert any("not M6" in s for s in d["visual_geometry_warning"])
    assert all(v["role"]=="REFERENCE_ONLY_NOT_A_HOLE_OR_FASTENER_REQUIREMENT" for f in d["bearing_foot_joints"] for v in f["visual_fastener_references"])
def test_fea_gate_remains_closed_without_joint_material_and_wrench_inputs():
    d=data()
    g=d["completion_gate"]
    assert not g["all_nine_bearing_foot_joint_definitions_complete"]
    assert not g["all_eight_standoff_connection_definitions_complete"]
    assert not g["material_certificates_available"]
    assert not g["concurrent_six_component_wrenches_available"]
    assert not g["local_plate_fea_authorized"]


def test_standoffs_are_explicitly_mapped_to_the_correct_base_member_proxy():
    d=data()
    for standoff in d["module_standoff_joints"]:
        ref=standoff["supporting_base_member_reference"]
        contact=standoff["support_contact_geometry_reference"]
        assert ref["member_geometry_status"]=="VISUAL_PROXY_ENVELOPE_ONLY_NOT_A_SELECTED_STRUCTURAL_SECTION"
        assert contact["standoff_underside_z_portal_mm"]==60.0
        assert contact["base_member_top_z_portal_mm"]==60.0
        assert contact["nominal_vertical_gap_mm"]==0.0
        assert contact["nominal_footprint_area_mm2"]==1764.0
        assert contact["footprint_within_base_member_planform"]
        assert contact["minimum_base_member_edge_clearance_mm"]==19.0
        assert min(contact["base_member_edge_clearance_xy_mm"].values())==19.0
        assert contact["calculation"]=="AABB_PLAN_VIEW_ONLY_NO_TOLERANCE_OR_STRESS_CHECK"
        assert contact["interpretation"]=="GEOMETRIC_ENVELOPE_CONTACT_ONLY_NOT_A_BOLTED_OR_WELDED_JOINT"
        expected="front_base_longitudinal_proxy" if standoff["portal_centre_xyz_mm"][1] < 0 else "rear_base_longitudinal_proxy"
        assert ref["member_id"]==expected

def test_base_frame_register_captures_four_proxy_overlaps_without_assuming_joints():
    frame=data()["portal_base_frame_interfaces"]
    assert len(frame["members"])==9
    assert "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v3.py" in data()["source_files"]
    assert len(frame["rail_to_transverse_member_interfaces"])==4
    for joint in frame["rail_to_transverse_member_interfaces"]:
        assert joint["proxy_envelope_intersection_dimensions_xyz_mm"]==[70.0,80.0,50.0]
        assert joint["joint_definition"]["connection_method"] is None
        assert joint["joint_definition"]["weld_geometry_process_and_inspection"] is None
        assert joint["joint_definition"]["fastener_specification_and_coordinates_portal_xyz_mm"] is None
        assert joint["status"]=="GEOMETRIC_PROXY_OVERLAP_ONLY_STRUCTURAL_JOINT_UNDEFINED"

def test_two_base_transverse_members_contact_the_upright_proxy_faces_without_joint_design():
    frame=data()["portal_base_frame_interfaces"]
    joints=frame["transverse_member_to_upright_interfaces"]
    assert len(joints)==2
    for joint in joints:
        assert joint["contact_plane_z_portal_mm"]==60.0
        assert joint["face_contact_dimensions_xy_mm"]==[60.0,60.0]
        assert joint["nominal_geometric_contact_area_mm2"]==3600.0
        assert joint["nominal_vertical_gap_mm"]==0.0
        assert joint["joint_definition"]["connection_method"] is None
        assert joint["status"]=="GEOMETRIC_FACE_CONTACT_ONLY_STRUCTURAL_JOINT_UNDEFINED"

def test_upper_crosshead_overlap_with_both_uprights_is_registered_without_joint_assumptions():
    frame=data()["portal_base_frame_interfaces"]
    joints=frame["upper_crosshead_to_upright_interfaces"]
    assert len(joints)==2
    for joint in joints:
        assert joint["proxy_overlap_dimensions_xyz_mm"]==[60.0,60.0,80.0]
        assert joint["proxy_overlap_volume_mm3"]==288000.0
        assert joint["joint_definition"]["connection_method"] is None
        assert joint["joint_definition"]["weld_geometry_process_and_inspection"] is None
        assert joint["joint_definition"]["fastener_specification_and_coordinates_portal_xyz_mm"] is None
        assert joint["interpretation"]=="VISUAL_PROXY_SOLID_INTERPENETRATION_NOT_A_REAL_END_PLATE_GUSSET_DIAPHRAGM_OR_WELDED_JOINT"
        assert joint["status"]=="UPPER_FRAME_PROXY_OVERLAP_STRUCTURAL_JOINT_UNDEFINED"

def test_two_base_foot_interfaces_are_separate_from_six_proxy_interactions():
    frame=data()["portal_base_frame_interfaces"]
    interfaces=frame["base_foot_to_frame_interfaces"]
    interactions=frame["base_member_to_foot_envelope_interactions"]
    assert len(interfaces)==2
    assert len(interactions)==6
    for interface in interfaces:
        assert interface["proxy_interaction_count"]==3
        assert len(interface["proxy_interaction_interface_ids"])==3
        linked=[x for x in interactions if x["interface_id"] in interface["proxy_interaction_interface_ids"]]
        assert len(linked)==3
        assert {x["foot_envelope_member_id"] for x in linked}=={interface["base_foot_member_id"]}
        assert len(interface["associated_base_frame_member_ids"])==3
        assert interface["joint_definition"]["connection_method"] is None
        assert interface["joint_definition"]["weld_geometry_process_and_inspection"] is None
        assert interface["joint_definition"]["fastener_specification_and_coordinates_portal_xyz_mm"] is None
        assert interface["status"]=="BASE_FOOT_ENVELOPE_REGISTERED_STRUCTURAL_INTERFACE_UNDEFINED"
        assert interface["interpretation"].startswith("ONE_BASE_FOOT_TO_FRAME_DEFINITION_SLOT_LINKED_TO_THREE_VISUAL_AABB_INTERACTIONS")
    assert {x["base_foot_member_id"] for x in interfaces}=={"left_base_foot_envelope_proxy","right_base_foot_envelope_proxy"}


def test_base_foot_envelopes_are_registered_as_visual_interference_not_real_joints():
    frame=data()["portal_base_frame_interfaces"]
    interactions=frame["base_member_to_foot_envelope_interactions"]
    assert len(interactions)==6
    by_group={}
    for item in interactions:
        by_group.setdefault(item["base_member_group"],[]).append(item)
        assert item["minimum_clearance_or_interference_mm"]==-15.0
        assert item["joint_definition"]["connection_method"] is None
        assert item["status"]=="GEOMETRIC_PROXY_INTERFERENCE_STRUCTURAL_FOOT_INTERFACE_UNDEFINED"
    assert len(by_group["transverse_base"])==2
    assert all(x["proxy_overlap_dimensions_xyz_mm"]==[80.0,680.0,15.0] for x in by_group["transverse_base"])
    assert all(x["proxy_overlap_volume_mm3"]==816000.0 for x in by_group["transverse_base"])
    assert len(by_group["longitudinal_base"])==4
    assert all(x["proxy_overlap_dimensions_xyz_mm"]==[110.0,80.0,15.0] for x in by_group["longitudinal_base"])
    assert all(x["proxy_overlap_volume_mm3"]==132000.0 for x in by_group["longitudinal_base"])

def test_studio_floor_is_not_mistaken_for_a_physical_slab_or_support():
    floor=data()["portal_base_frame_interfaces"]["studio_floor_reference"]
    assert floor["top_z_portal_mm"]==-6.0
    assert floor["minimum_base_foot_underside_z_portal_mm"]==5.0
    assert floor["minimum_gap_to_base_foot_envelopes_mm"]==11.0
    assert floor["geometry_status"]=="DECORATIVE_SCENE_FLOOR_NOT_A_SURVEYED_WORKSHOP_SLAB"
    assert "NO_PHYSICAL_FLOOR_CONTACT" in floor["interpretation"]

def test_base_foot_and_physical_slab_dependencies_keep_foundation_gate_closed():
    gate=data()["completion_gate"]
    assert not gate["both_base_foot_interfaces_defined"]
    assert not gate["physical_floor_slab_contact_and_anchor_design_defined"]
    assert not gate["foundation_slab_and_anchor_design_defined"]

def test_foundation_anchor_markers_are_not_treated_as_anchor_designs():
    frame=data()["portal_base_frame_interfaces"]
    assert len(frame["base_frame_anchor_marker_references"])==4
    for marker in frame["base_frame_anchor_marker_references"]:
        assert marker["visual_marker_diameter_height_mm"]==[20.0,5.0]
        relation=marker["marker_to_member_geometry"]
        assert relation["marker_aabb_contained_by_transverse_proxy"]
        assert relation["clearance_from_proxy_bottom_face_mm"]==14.5
        assert relation["clearance_from_proxy_top_face_mm"]==30.5
        assert relation["interpretation"]=="VISUAL_DOT_EMBEDDED_INSIDE_TRANSVERSE_PROXY_NOT_A_PLATE_OR_FLOOR_ANCHOR_SURFACE"
        assert marker["anchor_definition"]["anchor_type_and_specification"] is None
        assert marker["anchor_definition"]["embedment_and_substrate_definition"] is None
        assert marker["anchor_definition"]["six_component_reaction_wrench_file_and_case_ids"] is None
        assert marker["status"]=="VISUAL_MARKER_EMBEDDED_IN_PROXY_FOUNDATION_INTERFACE_UNDEFINED"

def test_expanded_frame_dependencies_do_not_authorize_foundation_plate_fea():
    d=data()
    gate=d["completion_gate"]
    assert not gate["all_four_base_rail_to_transverse_joints_defined"]
    assert not gate["all_two_base_transverse_to_upright_joints_defined"]
    assert not gate["all_two_upper_crosshead_to_upright_joints_defined"]
    assert not gate["foundation_slab_and_anchor_design_defined"]
    assert not gate["base_frame_structural_sections_and_materials_defined"]
    assert not gate["continuous_plate_to_foundation_support_path_defined"]
    assert not gate["local_plate_fea_authorized"]
    assert len(d["portal_base_frame_interfaces"]["required_structural_inputs"])==8


def test_frame_register_geometry_is_sourced_from_the_cad_manifest():
    manifest_path=ROOT/'cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json'
    manifest=json.loads(manifest_path.read_text())
    d=data()
    assert str(manifest_path.relative_to(ROOT)) in d['source_files']
    source={x['member_id']:x for x in manifest['geometry']['base_frame_proxy_members']}
    for member in d['portal_base_frame_interfaces']['members']:
        if member['member_id'] in source:
            assert member['centre_portal_xyz_mm']==source[member['member_id']]['centre_portal_xyz_mm']
            assert member['envelope_dimensions_xyz_mm']==source[member['member_id']]['envelope_dimensions_xyz_mm']
    source_feet={x['member_id']:x for x in manifest['geometry']['base_foot_envelope_proxies']}
    for member in d['portal_base_frame_interfaces']['members']:
        if member['member_id'] in source_feet:
            assert member['centre_portal_xyz_mm']==source_feet[member['member_id']]['centre_portal_xyz_mm']
            assert member['envelope_dimensions_xyz_mm']==source_feet[member['member_id']]['envelope_dimensions_xyz_mm']


def test_frame_register_fails_closed_when_manifest_loses_a_required_proxy():
    manifest_path=ROOT/'cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json'
    manifest=json.loads(manifest_path.read_text())
    build_frame=runpy.run_path(str(ROOT/'simulation/experiments/mechanical-design/build_tr24x5_v3_joint_definition_input_register_v1.py'))['build_portal_base_frame_register']
    broken=copy.deepcopy(manifest)
    broken['geometry']['base_foot_envelope_proxies'].pop()
    with pytest.raises(ValueError,match='2 longitudinal rails'):
        build_frame(broken)

def test_frame_register_fails_closed_on_invalid_proxy_dimensions_and_markers():
    manifest_path=ROOT/'cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json'
    manifest=json.loads(manifest_path.read_text())
    build_frame=runpy.run_path(str(ROOT/'simulation/experiments/mechanical-design/build_tr24x5_v3_joint_definition_input_register_v1.py'))['build_portal_base_frame_register']
    broken=copy.deepcopy(manifest)
    broken['geometry']['base_frame_proxy_members'][0]['envelope_dimensions_xyz_mm'][0]=0
    with pytest.raises(ValueError,match='Invalid proxy geometry'):
        build_frame(broken)
    broken=copy.deepcopy(manifest)
    broken['geometry']['base_anchor_marker_references'].pop()
    with pytest.raises(ValueError,match='exactly four'):
        build_frame(broken)
