import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1.json"
VALIDATION = ROOT / "cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1_validation.json"
FULL = ROOT / "cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1_full_validation.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_v5_carriage_uses_36mm_lift_separate_from_yaw():
    d = load(BUILD)
    assert d["kinematics"]["stroke_mm"] == 36.0
    assert d["kinematics"]["lift_and_yaw_separate"] is True
    assert d["fixed_frame"]["guide_rod_diameter_mm"] == 8.0
    assert d["fixed_frame"]["guide_rod_spacing_mm"] == 30.0


def test_pivot_boss_open_surface_is_not_treated_as_boolean_solid_clearance():
    b = load(BUILD)
    v = load(VALIDATION)
    assert b["pivot"]["boss_is_closed_solid"] is False
    assert b["root_boss_boolean_diagnostic_is_clearance_evidence"] is False
    assert v["pivot_boss"]["closed_solid"] is False
    assert v["pivot_boss"]["root_relief_diameter_mm"] == 36.0
    assert all(x["exact_triangle_intersections"] == 0 for x in v["pivot_boss"]["root_boss_surface_sat_checks"])


def test_carrier_reliefs_clear_four_vehicle_meshes_and_leave_one_closed_component():
    v = load(VALIDATION)["carrier_plate"]
    assert v["relief_clearance_scenario_mm"] == 0.5
    assert v["topology"]["closed_manifold"] is True
    assert v["topology"]["components"] == 1
    assert len(v["obstacle_surface_rechecks"]) == 4
    assert all(x["exact_triangle_intersection"]["exact_triangle_intersections"] == 0 for x in v["obstacle_surface_rechecks"])


def test_guide_and_screw_bores_are_clear_and_twelve_solid_meshes_are_valid():
    v = load(VALIDATION)
    assert len(v["slider_rod_checks"]) == 2
    assert all(x["exact_intersection_volume_mm3"] <= 1e-5 for x in v["slider_rod_checks"])
    assert v["nut_screw_check"]["exact_intersection_volume_mm3"] <= 1e-5
    assert len(v["component_topology"]) == 12
    assert all(x["closed_manifold"] and x["positive_volume"] and x["components"] == 1 for x in v["component_topology"].values())
    assert v["fixed_hardware_recheck"]["positive_volume_collisions_or_errors"] == []


def test_full_cycle_includes_moving_carriage_and_all_seven_phases_pass():
    f = load(FULL)
    assert f["vertical_lift_carriage_included"]["stroke_mm"] == 36.0
    assert f["vertical_lift_carriage_included"]["pivot_interface_exclusion_count"] == 0
    phases = {k: v for k, v in f.items() if isinstance(v, dict) and "collision_free_all_samples" in v}
    expected = {"lift": 37, "yaw": 91, "stow_slide": 15, "telescope_extension": 127, "tip_vertical_alignment": 14, "tip_unfold": 91, "tip_drop": 37}
    assert set(expected).issubset(phases)
    assert all(phases[k]["states"] == n and phases[k]["collision_free_all_samples"] is True and phases[k]["total_exact_intersections"] == 0 for k, n in expected.items())
    v = load(VALIDATION)["full_cycle_validation"]
    assert v["motion_phase_state_count"] == 412
    assert v["interstage_state_count"] == 127
    assert v["total_screened_state_count"] == 539
    assert v["interstage"]["interface_checks"] == 381
    assert v["interstage"]["exact_triangle_intersections"] == 0
    assert v["lock_pins"]["shafts_checked"] == 12 and v["lock_pins"]["all_paths_clear"] is True
    assert v["within_nominal_stored_envelope"] is True


def test_no_bearing_fastener_actuator_or_structural_approval_is_claimed():
    d = load(BUILD)
    assert all(value is False for value in d["authorization"].values())
    assert d["fixed_frame"]["vehicle_anchor_fasteners_defined"] is False
    assert d["moving_carriage"]["bearing_type_or_supplier_selected"] is False
    assert d["moving_carriage"]["thread_engagement_defined"] is False
    assert d["moving_carriage"]["anti_backdrive_defined"] is False
