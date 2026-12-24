import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"simulation/results/tr24x5_v3_mounting_foot_geometry_audit_v1/tr24x5_v3_mounting_foot_geometry_audit_v1.json"
def data(): return json.loads(RESULT.read_text())
def test_nine_feet_and_eighteen_separate_fastener_visuals_are_present():
    d=data()
    assert d["foot_count"]==9
    assert d["separate_fastener_visual_object_count"]==18
    assert all(x["fastener_visual_count"]==2 for x in d["feet"].values())
def test_visual_fastener_envelope_is_not_a_bolt_specification():
    d=data()
    assert d["fastener_visual_local_mesh_envelope_mm"]==[6.0,6.0,6.0]
    assert any("not labelled M6" in x for x in d["not_inferred"])
def test_no_engineered_connection_or_capacity_is_claimed():
    d=data()
    assert d["status"]=="SUPERSEDED_COORDINATE_FRAME_MISINTERPRETED"
    assert d["superseded_by"].endswith("tr24x5_v3_mounting_foot_geometry_audit_v2.json")
    assert "Specify bolt size, grade, engagement, washers and preload, or selected weld design." in d["next_required_inputs"]
