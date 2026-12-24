import copy
import json
import runpy
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json").read_text())
REGISTER = json.loads((ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json").read_text())
BUILD = runpy.run_path(str(ROOT / "simulation/experiments/mechanical-design/build_tr24x5_v3_base_foot_connection_architecture_study_v1.py"))["build"]


def test_study_contains_three_unranked_steel_to_steel_architectures():
    data = BUILD(MANIFEST, REGISTER)
    alternatives = data["alternatives"]
    assert [x["code"] for x in alternatives] == ["A", "B", "C"]
    assert len({x["id"] for x in alternatives}) == 3
    assert all(x["selection"] == "NOT_SELECTED" for x in alternatives)
    assert all(x["dimensioning_status"] == "NOT_DIMENSIONED" for x in alternatives)
    assert data["status"] == "QUALITATIVE_ARCHITECTURE_SCREEN_NO_SELECTION_NO_DIMENSIONING"


def test_two_foot_interface_slots_each_map_to_three_proxy_interactions():
    data = BUILD(MANIFEST, REGISTER)
    mapping = data["known_geometry_context"]["associated_member_mapping"]
    assert len(mapping) == 2
    for foot in mapping:
        assert len(foot["associated_proxy_member_ids"]) == 3
        assert len(foot["visual_proxy_interaction_ids"]) == 3
        assert foot["structural_joint_status"] == "UNDEFINED"
    assert data["known_geometry_context"]["visual_proxy_interaction_count"] == 6
    assert data["known_geometry_context"]["interpretation"] == "SIX_AABB_INTERSECTIONS_ARE_NOT_SIX_STRUCTURAL_JOINTS"


def test_each_architecture_compares_welded_bolted_and_hybrid_routes():
    data = BUILD(MANIFEST, REGISTER)
    for alternative in data["alternatives"]:
        assert set(alternative["process_routes"]) == {"welded", "bolted", "hybrid"}
        assert alternative["conceptual_load_path"]
        assert alternative["risks_and_checks"]
        assert alternative["fabrication_and_inspection"]
        assert all(route["checks"] for route in alternative["process_routes"].values())


def test_concrete_anchorage_is_explicitly_outside_this_architecture_screen():
    data = BUILD(MANIFEST, REGISTER)
    excluded = " ".join(data["excluded_scope"]).lower()
    assert "concrete" in excluded
    assert "anchorage" in excluded
    assert any("dalle" in x.lower() for x in data["required_inputs_before_selection"])
    assert data["decision"].startswith("KEEP_ALL_THREE_ARCHITECTURE_FAMILIES_OPEN")


def test_builder_rejects_incomplete_foot_interface_mapping():
    broken = copy.deepcopy(REGISTER)
    broken["portal_base_frame_interfaces"]["base_foot_to_frame_interfaces"].pop()
    with pytest.raises(ValueError, match="two base-foot interface slots"):
        BUILD(MANIFEST, broken)


def test_builder_rejects_non_proxy_members_not_present_in_cad_manifest():
    broken = copy.deepcopy(REGISTER)
    broken["portal_base_frame_interfaces"]["base_foot_to_frame_interfaces"][0]["associated_base_frame_member_ids"][0] = "invented_member"
    with pytest.raises(ValueError, match="Invalid frame-member association"):
        BUILD(MANIFEST, broken)
