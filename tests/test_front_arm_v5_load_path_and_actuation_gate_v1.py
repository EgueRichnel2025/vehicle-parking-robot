import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json"


def load():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_is_a_screening_record_not_a_release():
    d = load()
    assert d["status"] == "screening_complete_current_v5_lift_carriage_architecture_rejected_for_service_load_path"
    assert d["decision"]["structural_design_approved"] is False
    assert d["decision"]["manufacturing_release_authorized"] is False
    assert d["decision"]["vehicle_lifting_authorized"] is False


def test_existing_v5_geometry_exposes_unfastened_narrow_guide_layout():
    g = load()["source_geometry"]
    assert g["guide_rod_diameter_mm"] == 8.0
    assert g["guide_center_spacing_mm"] == 30.0
    assert g["anchor_plate_dimensions_mm"] == [44.0, 22.0, 4.0]
    assert g["vehicle_anchor_fasteners_defined"] is False
    assert g["lead_screw_proxy_diameter_mm"] == 6.0
    assert g["lead_screw_threads_modelled"] is False
    assert g["pivot_boss_closed_solid"] is False


def test_moment_reaction_screen_reproduces_122_7_kn_per_guide():
    s = load()["guide_reaction_screen"]
    assert s["current_per_guide_reaction_N"] == 122666.7
    assert s["opposing_reaction_pair_total_magnitude_N"] == 245333.3
    assert s["decision"] == "reject_current_30mm_D8_rod_pair_as_a_service_moment_support_architecture"


def test_required_guide_spacing_is_monotonic_and_labeled_as_sensitivity():
    s = load()["guide_reaction_screen"]
    rows = s["required_spacing_sensitivities"]
    assert [x["required_center_spacing_mm"] for x in rows] == [736.0, 368.0, 245.3, 184.0]
    assert all("not a bearing allowable" in x["note"] for x in rows)
    reactions = [x["moment_couple_reaction_per_guide_N"] for x in s["sensitivity"]]
    assert reactions == sorted(reactions, reverse=True)


def test_pivot_bearing_candidate_is_not_treated_as_compatible_with_d34_boss():
    p = load()["pivot_interface_candidate"]
    assert p["candidate"].startswith("THK RB20035H")
    assert p["dimensions_mm"] == {"bore": 200.0, "outer_diameter": 295.0, "width": 35.0}
    assert p["compatibility_with_current_D34_boss"] is False
    assert p["selected_for_this_V5_assembly"] is False


def test_service_load_bypasses_screw_and_requires_independent_positive_lock():
    d = load()
    v = d["vertical_load_screen"]
    assert v["total_vertical_design_load_N"] == 4237.92
    assert v["ideal_equal_share_two_guides_N_each"] == 2118.96
    assert "positive_mechanical_locks" in v["required_architecture"]
    a = d["mechanical_architecture_gates"]["anti_backdrive"]
    assert a["status"] == "REQUIREMENT_DEFINED_NOT_DESIGNED"
    assert len(a["required_layers"]) == 3


def test_all_missing_real_world_inputs_remain_explicit():
    d = load()
    assert d["load_basis"]["vehicle_mass_verified"] is False
    assert d["mechanical_architecture_gates"]["chassis_mount"]["status"] == "BLOCKED"
    assert d["mechanical_architecture_gates"]["threaded_drive"]["status"] == "NOT_SELECTED"
    assert d["decision"]["chassis_mount_defined"] is False
    assert d["decision"]["pivot_axial_retention_defined"] is False
    assert d["decision"]["anti_backdrive_hardware_defined"] is False
