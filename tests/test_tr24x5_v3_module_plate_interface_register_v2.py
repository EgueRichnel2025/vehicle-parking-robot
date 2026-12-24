import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"simulation/results/tr24x5_v3_module_plate_interface_register_v2/tr24x5_v3_module_plate_interface_register_v2.json"
def data(): return json.loads(RESULT.read_text())
def test_all_nine_bearing_support_interfaces_include_corrected_foot_geometry():
    d=data()
    assert d["registered_bearing_mounting_foot_count"]==9
    feet=[x for x in d["interfaces"] if x.get("cad_mounting_foot_geometry")]
    assert len(feet)==9
    for x in feet:
        g=x["cad_mounting_foot_geometry"]
        assert g["module_envelope_dimensions_xyz_mm"][2]==14.0
        assert g["bottom_z_module_mm"]==-32.0
        assert g["top_z_module_mm"]==-18.0
        assert len(g["visual_fastener_objects"])==2
        assert x["attachment_topology"] is None
        assert x["six_component_interface_wrench"] is None
def test_motor_input_supports_are_split_and_associated_by_glb_labels():
    d=data()
    i={x["id"]:x for x in d["interfaces"]}
    assert "motor_input_shaft_two_bearing_supports" not in i
    assert i["motor_input_6204_locating_support"]["bearing_station_points"][0]["module_xyz_mm"]==[-220.0,-366.0,12.0]
    assert i["motor_input_6204_locating_support"]["cad_mounting_foot_geometry"]["module_centre_xyz_mm"]==[-220.0,-366.0,-25.0]
    assert i["motor_input_nu204_floating_support"]["bearing_station_points"][0]["module_xyz_mm"]==[-220.0,-312.0,12.0]
    assert i["motor_input_nu204_floating_support"]["cad_mounting_foot_geometry"]["module_centre_xyz_mm"]==[-220.0,-312.0,-25.0]
def test_visual_fastener_dimensions_do_not_complete_actual_hole_or_attachment_fields():
    d=data()
    assert d["geometry_completion"]["visual_fastener_objects"]==18
    assert d["geometry_completion"]["holes_verified"] is False
    assert d["geometry_completion"]["attachment_topology_defined"] is False
    assert d["geometry_completion"]["six_component_interface_wrenches_available"] is False
def test_foundation_standoffs_remain_separate_and_match_existing_portal_datums():
    d=data()
    x=next(x for x in d["interfaces"] if x["id"]=="four_module_foundation_standoffs")
    assert {tuple(p["portal_xyz_mm"]) for p in x["station_points"]}=={(355.0,-300.0,68.0),(-355.0,-300.0,68.0),(355.0,300.0,68.0),(-355.0,300.0,68.0)}
