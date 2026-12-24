import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
def data(): return json.loads(RESULT.read_text())
def test_nine_bearing_foot_interfaces_have_real_geometry_and_unfilled_joint_fields():
    d=data()
    assert len(d["bearing_foot_joints"])==9
    for foot in d["bearing_foot_joints"]:
        assert foot["foot_envelope_dimensions_xyz_mm"][2]==14.0
        assert foot["foot_bottom_and_top_z_module_mm"]==[-32.0,-18.0]
        assert len(foot["visual_fastener_references"])==2
        assert foot["joint_definition"]["connection_method"] is None
        assert foot["joint_definition"]["hole_geometry_and_centres_module_xy_mm"] is None
        assert foot["joint_definition"]["fastener_specification"] is None
        assert foot["joint_definition"]["six_component_wrench_file_and_case_ids"] is None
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
