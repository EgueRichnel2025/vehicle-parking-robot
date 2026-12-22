import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "cad/reports/robot/front_arm_v7_structural_keeper_concept.json"
GEOMETRY = ROOT / "cad/reports/robot/front_arm_v7_structural_keeper_concept_validation.json"
STRENGTH = ROOT / "simulation/results/front_arm_v7_keeper_strength_screen_v1.json"


def test_v7_iso7379_concept_geometry_and_floating_stack():
    design = json.loads(DESIGN.read_text(encoding="utf-8"))
    geometry = json.loads(GEOMETRY.read_text(encoding="utf-8"))

    assert design["study"] == "front_arm_v7_structural_keeper_concept"
    keeper = design["keeper"]
    assert keeper["shoulder_fastener_standard"].startswith("ISO 7379, DS6.5 / M5")
    assert keeper["shoulder_fastener_property_class"] == "12.9"
    assert abs(keeper["cap_strap_thickness_mm"] - 9.8) < 1e-9
    assert abs(keeper["cap_axial_clearance_to_shoulder_head_mm"] - 0.2) < 1e-9

    assert geometry["status"] == "validated_sampled_geometry_and_service_envelopes"
    assert geometry["stage_collision_checks"] == 66
    assert geometry["stage_penetrating_triangle_pairs"] == 0
    assert geometry["cap_fixed_collision_checks"] == 288
    assert geometry["cap_fixed_BVH_candidates"] == 787
    assert geometry["cap_fixed_penetrating_triangle_pairs"] == 0
    assert geometry["tool_access"]["envelopes_checked"] == 2
    assert geometry["tool_access"]["penetrating_tool_obstacle_pairs"] == 0

    axial = geometry["axial_float"]
    assert abs(axial["cap_strap_thickness_mm"] - 9.8) < 1e-9
    assert abs(axial["cap_axial_clearance_under_head_mm"] - 0.2) < 1e-9
    assert abs(axial["thermal_growth_plus40C_mm"] - 0.156) < 1e-9
    assert abs(axial["thermal_margin_to_operating_float_mm"] - 0.094) < 1e-9

    targets = geometry["manufacturing_target_tolerance_screen"]
    assert targets["all_screened_clearances_positive"] is True
    assert abs(targets["minimum_axial_cap_clearance_under_head_mm"] - 0.15) < 1e-9
    assert targets["minimum_geometric_slot_travel_each_direction_mm"] >= 0.25


def test_v7_strength_screen_has_no_numeric_failures_but_keeps_contact_unqualified():
    strength = json.loads(STRENGTH.read_text(encoding="utf-8"))
    summary = strength["row_summary"]

    assert strength["status"] == "preliminary_screen_only"
    assert summary["total_checks"] == 37
    assert summary["passed_checks"] == 35
    assert summary["failed_checks"] == 0
    assert summary["checks_without_allowable"] == 2
    assert summary["overall_pass"] is True

    no_allowable = [row for row in strength["rows"] if row["allowable_MPa"] is None]
    assert len(no_allowable) == 2
    assert all(row["screen_pass"] is None for row in no_allowable)
    assert all(row["component"] == "V7_contact_toe_6p5x1p8" for row in no_allowable)

    rows = {
        (row["scenario"], row["component"], row["check"]): row
        for row in strength["rows"]
    }
    high = "prior_actuator_high_sensitivity_2p176kN"
    shoulder = rows[(high, "ISO7379_M5_DS6p5_class12p9", "shoulder_shear_bending_von_mises_single_fastener_takes_all")]
    assert shoulder["screen_pass"] is True
    assert shoulder["utilization"] < 1.0
    web = rows[(high, "V7_deep_web_12x16", "midspan_point_load_bending")]
    assert web["screen_pass"] is True
    assert web["utilization"] < 1.0
