import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / (
    "simulation/results/compact_v2_mecanum_legacy_base_proxy_reconciliation_v1.json"
)
VALIDATION = ROOT / (
    "simulation/results/compact_v2_mecanum_legacy_base_proxy_reconciliation_v1_validation.json"
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_four_legacy_objects_are_hidden_superseded_references():
    data = load(REPORT)
    assert data["status"] == (
        "LEGACY_BASE_PROXY_RECONCILED_AS_SUPERSEDED_REFERENCE_ONLY"
    )
    assert data["summary"]["legacy_objects_audited"] == 4
    assert data["summary"]["reference_collection_objects"] == 4
    assert data["summary"]["marked_superseded"] == 4
    assert data["summary"]["open_nonmanifold_legacy_objects"] == 4
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_saved"] is False

    for row in data["records"]:
        assert row["legacy_reference_collection"] is True
        assert row["superseded_by_study_variant"] is True
        assert row["hidden_for_render"] is True
        assert row["hidden_in_view_layer"] is True
        assert row["visible_in_view_layer"] is False
        assert row["classification"] == (
            "SUPERSEDED_OPEN_REFERENCE_PROXY_NOT_CURRENT_CLOSED_RING"
        )


def test_legacy_surfaces_are_three_open_components_with_two_disk_caps():
    data = load(REPORT)
    for row in data["records"]:
        topology = row["legacy_topology"]
        assert topology["vertices"] == 160
        assert topology["edges"] == 314
        assert topology["faces"] == 156
        assert topology["triangular_faces_only"] is True
        assert topology["connected_components"] == 3
        assert topology["nonmanifold_edges"] == 160
        assert topology["boundary_edges"] == 160
        assert [component["vertices"] for component in topology["components"]] == [
            80, 40, 40
        ]
        caps = [
            component for component in topology["components"]
            if component["one_boundary_loop_disk"]
        ]
        assert len(caps) == 2
        assert all(cap["euler_characteristic"] == 1 for cap in caps)
        assert all(cap["boundary_edges"] == 40 for cap in caps)


def test_each_legacy_envelope_matches_a_closed_annular_study_replacement():
    data = load(REPORT)
    assert data["summary"]["matching_current_study_replacements"] == 4
    assert data["summary"]["closed_manifold_replacements"] == 4

    expected = {
        "08": ("DRIVE_WHEEL_RING", 90.0, 38.2, 44.0),
        "09": ("WHEEL_HUB_RING", 38.0, 22.2, 8.0),
    }
    for row in data["records"]:
        suffix = row["legacy_object"][-2:]
        prefix, outer, bore, width = expected[suffix]
        assert row["replacement_object"].startswith(prefix)
        assert row["replacement_aabb_matches"] is True
        assert row["replacement_aabb_max_delta_m"] <= 1e-7
        assert row["replacement_topology"]["connected_components"] == 1
        assert row["replacement_topology"]["nonmanifold_edges"] == 0
        assert row["replacement_topology"]["boundary_edges"] == 0
        assert abs(row["replacement_outer_diameter_mm"] - outer) < 0.01
        assert row["replacement_bore_diameter_mm"] == bore
        assert abs(row["replacement_axial_width_mm"] - width) < 0.001


def test_prior_positive_booleans_are_not_current_ring_collision_evidence():
    data = load(REPORT)
    assert data["summary"]["prior_positive_boolean_baselines"] == 4
    assert all(
        row["prior_boolean_classification"] == "POSITIVE_VOLUME_INTERSECTION"
        for row in data["records"]
    )
    assert all(
        row["prior_interpretation"]
        == "PREEXISTING_INTERSECTION_WITH_OPEN_NONMANIFOLD_PROXY_AMBIGUOUS"
        for row in data["records"]
    )
    assert data["decision"]["positive_boolean_interpretation"] == (
        "LEGACY_FILLED_CENTRAL_BORE_REFERENCE_PROXY_INTERSECTION_NOT_A_CURRENT "
        "STUDY_RING_COLLISION"
    )


def test_physical_authority_and_release_remain_blocked():
    decision = load(REPORT)["decision"]
    assert decision["legacy_base_08_09_are_current_authoritative_collision_solids"] is False
    assert decision["current_study_replacement_is_manufacturing_authority"] is False
    assert decision["physical_source_authority"] == "NOT_RESOLVED"
    assert decision["fit_tolerance_or_manufacturing_release"] is False
    assert decision["loaded_or_physical_validation"] is False
    assert decision["ROB-02"] == "BLOCKED"
    assert decision["MOB-01"] == "BLOCKED"


def test_independent_reopen_validation_passed_without_source_scene_changes():
    data = load(VALIDATION)
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED"
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_saved"] is False
    assert data["legacy_objects_reopened"] == 4
    assert data["reference_and_superseded_flags_confirmed"] == 4
    assert data["two_open_disk_caps_confirmed"] == 4
    assert data["closed_study_replacements_confirmed"] == 4
    assert data["matching_aabb_pairs_confirmed"] == 4
    assert data["prior_positive_boolean_baselines_confirmed"] == 4
