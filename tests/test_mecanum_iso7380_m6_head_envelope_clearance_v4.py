import json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/"simulation/results/compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4.json"
CSV=ROOT/"simulation/results/compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4.csv"
V4=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend"
V3=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v3.blend"
def data(): return json.loads(REPORT.read_text(encoding="utf-8"))
def test_clearance_audit_is_for_v4_and_preserves_v3_and_base_sources():
    d=data()
    assert V4.is_file() and V3.is_file()
    assert d["source_scene"].endswith("compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend")
    assert d["source_scene_unchanged"] is True and d["original_base_scene_unchanged"] is True
    assert d["corner_count"]==8
def test_all_expected_vehicle_obstacle_sets_were_included():
    o=data()["obstruction_inventory"]
    assert o["base_cad_meshes"]==16
    assert o["underbody_keepout_meshes_including_hidden"]==13
    assert o["gearbox_controller_envelopes"]==16
def test_exact_intersections_and_clearance_minima_are_screened():
    d=data()
    assert d["candidate_pair_checks"]["exact_boolean_pairs"]==64
    assert d["candidate_pair_checks"]["positive_intersections_above_1e_6_mm3"]==0
    assert d["candidate_pair_checks"]["max_intersection_mm3"]==0
    assert min(x["candidate_clearance"][1]["minimum_vertex_to_surface_distance_mm"] for x in d["per_corner"])>8.69
    assert min(x["candidate_clearance"][0]["minimum_vertex_to_surface_distance_mm"] for x in d["per_corner"])>3.50
def test_head_bearing_pressure_uses_iso7380_bearing_face_not_outer_diameter():
    d=data()["axial_load_sensitivity"]
    assert abs(d["screw_head_bearing_area_basis"]["projected_annulus_area_mm2"]-34.16293515)<1e-6
    assert abs(d["screw_head_to_cap_bearing_area_mm2"]-34.16293515)<1e-6
    row=next(x for x in d["cases"] if x["assumed_axial_load_n"]==5000)
    assert abs(row["screw_head_to_cap_average_bearing_pressure_mpa"]-146.35745)<1e-4
    assert CSV.is_file()
def test_proxy_clearance_is_not_approved_for_load_or_fabrication():
    a=data()["authorizations"]
    assert a["ISO7380_V4_head_clearance_screened"] is True
    assert a["axial_load_capacity_approved"] is False
    assert a["vehicle_clearance_accepted"] is False
    assert a["structural_release"] is False
    assert a["manufacturing_release"] is False
    assert a["loaded_operation"] is False
