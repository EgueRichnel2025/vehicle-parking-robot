import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"simulation/results/tr24x5_local_cg_coordinate_audit_v1/tr24x5_local_cg_coordinate_audit_v1.json"
def data(): return json.loads(RESULT.read_text(encoding="utf-8"))
def test_17_1kg_mobile_lift_group_cg_is_derived_from_mjcf_inertials():
 d=data();g=d["tested_lift_mechanism_mobile_group"]
 assert abs(g["mass_kg"]-17.1)<1e-9
 assert abs(g["cg_xyz_mm_at_lift_q0"][0]+0.204558947)<1e-6
 assert abs(g["cg_xyz_mm_at_lift_q0"][1])<1e-9
 assert abs(g["cg_xyz_mm_at_lift_q0"][2]-119.507783684)<1e-6
 assert abs(g["cg_xyz_mm_at_lift_q40"][2]-159.507783684)<1e-6
 assert g["coordinate_frame"]=="MUJOCO_MODEL_WORLD_XYZ_MM"
def test_screw_pair_cg_uses_piecewise_mass_envelope_in_source_frame():
 d=data();s=d["screw_pair"]
 assert abs(s["pair_mass_kg"]-3.94238776258)<1e-8
 assert abs(s["cg_xyz_mm"][0]+220)<1e-9
 assert abs(s["cg_xyz_mm"][1]+27.56546353)<1e-6
 assert s["cg_xyz_mm"][2]==12.0
 assert s["coordinate_frame"]=="SHAFT_BEARING_DETAIL_SCENE_GLOBAL_XYZ_MM"
def test_portal_and_detailed_screw_spacing_cannot_be_reconciled_by_rigid_transform():
 d=data();r=d["portal_to_drive_geometry_reconciliation"]
 assert r["screw_axis_spacing_mm"]["portal"]==280.0
 assert r["screw_axis_spacing_mm"]["shaft_detail"]==440.0
 assert r["screw_axis_spacing_mm"]["rigid_transform_compatible"] is False
 assert d["global_portal_cg"]["xyz_mm"] is None
def test_portal_eccentric_adjustment_carriage_mass_and_cg_remain_unknown():
 d=data();c=d["portal_to_drive_geometry_reconciliation"]["portal_test_carriage"]
 assert c["mass_kg"] is None and c["physical_cg_xyz_mm"] is None
