import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2.json"
VALIDATION=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2_validation.json"
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v2.blend"
RENDER=ROOT/"assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2/beam_root_fastener_interface.png"
def test_v2_artifacts_and_geometry_are_recorded():
    b=json.loads(BUILD.read_text()); d=json.loads(VALIDATION.read_text())
    assert SCENE.is_file() and RENDER.is_file()
    assert b["system"]["arms"]==8 and b["system"]["root_adapter_pads"]==8
    assert b["design_scenario"]["beam_length_width_height_mm"]==[146.0,54.0,16.0]
    assert b["design_scenario"]["root_pad_length_width_thickness_mm"]==[80.0,56.0,5.0]
    assert b["design_scenario"]["guide_rod_relief_diameter_mm"]==16.0
    assert d["inventory"]["total_topology_meshes"]==112
    assert d["dynamic_summary"]["sampled_frames"]==181
def test_unresolved_underbody_and_hub_interfaces_keep_v2_blocked():
    d=json.loads(VALIDATION.read_text())
    assert d["status"]=="BEAM_ROOT_INTERFACE_SCREEN_BLOCKED"
    assert d["dynamic_summary"]["underbody_aabb_collision_pairs_all_frames"]>0
    assert d["dynamic_summary"]["drive_aabb_collision_pairs_all_frames"]==0
    assert any(not x["clear"] and "spindle" in x["interface"] for x in d["interface_pair_checks"])
def test_no_release_authorization_is_granted():
    b=json.loads(BUILD.read_text());d=json.loads(VALIDATION.read_text())
    assert all(v is False for v in b["authorizations"].values())
    assert all(v is False for v in d["authorizations"].values())
