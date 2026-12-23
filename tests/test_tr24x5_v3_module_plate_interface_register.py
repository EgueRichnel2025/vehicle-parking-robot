import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"simulation/results/tr24x5_v3_module_plate_interface_register_v1/tr24x5_v3_module_plate_interface_register_v1.json"
def data(): return json.loads(RESULT.read_text())
def test_nine_bearing_feet_are_registered_without_invented_connections():
    d=data()
    assert d["bearing_mounting_foot_count_from_cad"]==9
    assert d["registered_bearing_mounting_foot_count"]==9
    for x in d["interfaces"]:
        if x.get("cad_foot_count"):
            assert x.get("attachment_topology") is None
def test_standoff_transform_matches_portal_datums():
    d=data(); x=next(i for i in d["interfaces"] if i["id"]=="four_module_foundation_standoffs")
    expected={(355,-300,68),(-355,-300,68),(355,300,68),(-355,300,68)}
    assert {tuple(p["portal_xyz_mm"]) for p in x["station_points"]}==expected
def test_v3_crossshaft_screen_matches_geometry_but_is_not_a_plate_wrench():
    e=data()["cross_shaft_load_evidence"]
    assert e["geometry_matches_module_v3"] is True
    assert e["geometry_crossshaft_length_mm"]==516.5
    assert e["geometry_support_stations_module_x_mm"]==[-420.0,-250.0,-236.0,-20.0]
    assert all(c["source_status"]=="PRELIMINARY_BEAM_SCREEN_ONLY_NOT_INTERFACE_WRENCH" for c in e["load_cases"])
def test_legacy_496mm_screen_is_not_reused():
    x=data()["legacy_bearing_screen"]
    assert x["source_crossshaft_physical_length_mm"]==496.0
    assert x["current_crossshaft_physical_length_mm"]==516.5
    assert x["transfer_to_v3_plate_fea"] is False
def test_motor_bearing_station_assignment_remains_open():
    x=next(i for i in data()["interfaces"] if i["id"]=="motor_input_shaft_two_bearing_supports")
    assert "mapping is not explicit" in x["bearing_reference"]
    assert x["attachment_topology"] is None
