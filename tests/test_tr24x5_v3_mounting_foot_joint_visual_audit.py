import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"simulation/results/tr24x5_v3_mounting_foot_joint_visual_audit_v1/tr24x5_v3_mounting_foot_joint_visual_audit_v1.json"
def data(): return json.loads(RESULT.read_text())
def test_source_audit_confirms_solid_foot_blocks_without_boolean_holes():
    d=data()
    assert d["source_checks"]["box_builder_uses_primitive_cube"] is True
    assert d["source_checks"]["box_builder_assigns_full_solid_dimensions"] is True
    assert d["source_checks"]["box_builder_adds_bevel_modifier"] is True
    assert d["source_checks"]["no_boolean_difference_operation_in_foot_functions"] is True
def test_separate_cylinders_are_visual_objects_not_a_bolt_specification():
    f=data()["fastener_visual_generation"]
    assert f["primitive"]=="separate solid cylinder mesh"
    assert f["radius_mm"]==3.0 and f["depth_mm"]==6.0
    assert f["vertex_count"]==24
    assert "not a modeled bolt inserted into a bore" in f["vertical_centre"]
def test_actual_joint_details_remain_unmodelled():
    d=data()
    assert "Through-holes, counterbores, countersinks, tapped holes or threaded inserts." in d["not_modelled"]
    assert d["status"]=="VISUAL_SOLID_FOOT_BLOCKS_AND_SEPARATE_CYLINDERS_ONLY_NO_HOLE_OR_FASTENER_JOINT_DEFINED"
