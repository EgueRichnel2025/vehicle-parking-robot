import json
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_fitup_sensitivity_v1.py"
BUILD = runpy.run_path(str(SCRIPT))["build"]


def result():
    return BUILD(json.loads(MANIFEST.read_text()))


def test_fitup_scenario_is_diagnostic_only_and_does_not_change_source_manifest():
    before = MANIFEST.read_bytes()
    data = result()
    after = MANIFEST.read_bytes()
    assert before == after
    assert data["status"] == "DIAGNOSTIC_ONLY_NO_CAD_CHANGE_NO_GEOMETRY_OR_JOINT_SELECTION"
    assert data["decision"] == "KEEP_CURRENT_CAD_UNCHANGED_PENDING_REAL_BASE_FOOT_AND_FRAME_INTERFACE_DEFINITION"
    summary = data["current_geometry_summary"]
    assert summary["positive_volume_proxy_interference_count"] == 6
    assert summary["base_member_pairwise_proxy_interference_count"] == 4
    assert all(x["proxy_overlap_dimensions_xyz_mm"] == [70.0, 80.0, 50.0] for x in summary["base_member_pairwise_proxy_interferences"])


def test_vertical_seating_sensitivity_is_applied_only_on_z_and_reaches_face_coincidence():
    data = result()
    assert data["candidate_seating_scenario"]["common_vertical_translation_z_mm"] == -15.0
    assert data["candidate_seating_scenario"]["candidate_top_face_z_mm"] == 10.0
    expected = {
        "left_base_foot_envelope_proxy": [[-550.0, -340.0, -10.0], [-390.0, 340.0, 10.0]],
        "right_base_foot_envelope_proxy": [[390.0, -340.0, -10.0], [550.0, 340.0, 10.0]],
    }
    for foot in data["candidate_seating_scenario"]["feet"]:
        assert foot["candidate_bounds_xyz_mm"] == expected[foot["foot_member_id"]]
        assert foot["candidate_top_face_z_mm"] == foot["support_member_underside_z_mm"] == 10.0
        assert foot["current_interference_count"] == 3


def test_candidate_contact_footprints_match_the_three_associated_base_member_envelopes():
    data = result()
    expected = {
        "front_base_longitudinal_proxy": ([110.0, 80.0], 8800.0),
        "rear_base_longitudinal_proxy": ([110.0, 80.0], 8800.0),
    }
    for foot in data["candidate_seating_scenario"]["feet"]:
        contacts = {x["member_id"]: x for x in foot["candidate_planar_contact_envelopes"]}
        assert set(contacts) == set(expected) | {
            "left_base_transverse_proxy" if foot["foot_member_id"].startswith("left") else "right_base_transverse_proxy"
        }
        for member_id, (dimensions, area) in expected.items():
            assert contacts[member_id]["dimensions_xy_mm"] == dimensions
            assert contacts[member_id]["area_mm2"] == area
        transverse_id = "left_base_transverse_proxy" if foot["foot_member_id"].startswith("left") else "right_base_transverse_proxy"
        assert contacts[transverse_id]["dimensions_xy_mm"] == [80.0, 680.0]
        assert contacts[transverse_id]["area_mm2"] == 54400.0
        assert all("NOT_A_DESIGNED_CONTACT" in x["interpretation"] for x in contacts.values())


def test_existing_anchor_markers_are_not_moved_to_candidate_foot_plate():
    data = result()
    for foot in data["candidate_seating_scenario"]["feet"]:
        markers = foot["visual_anchor_marker_checks"]
        assert len(markers) == 2
        assert all(x["clearance_above_candidate_foot_top_mm"] == 14.5 for x in markers)
        assert all("NOT_RELOCATED" in x["interpretation"] for x in markers)


def test_candidate_fitup_conflicts_with_decorative_floor_by_four_mm_only():
    data = result()
    for foot in data["candidate_seating_scenario"]["feet"]:
        floor = foot["decorative_floor_check"]
        assert floor["floor_top_z_mm"] == -6.0
        assert floor["candidate_foot_bottom_z_mm"] == -10.0
        assert floor["signed_clearance_mm"] == -4.0
        assert floor["vertical_overlap_mm"] == 4.0
        assert floor["proxy_overlap_volume_mm3"] == 435200.0
        assert "NOT_A_PHYSICAL_SLAB" in floor["interpretation"]
