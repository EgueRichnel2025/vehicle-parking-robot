import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / (
    "simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1.json"
)
VALIDATION = ROOT / (
    "simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1_validation.json"
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_all_40_legacy_references_are_mapped_to_eight_corners():
    data = load(REPORT)
    assert data["status"] == (
        "ALL_40_LEGACY_DRIVE_REFERENCES_MAPPED_TO_8_STUDY_CORNERS"
    )
    assert data["summary"]["legacy_objects"] == 40
    assert data["summary"]["study_corners"] == 8
    assert data["summary"]["legacy_parts_per_corner"] == 5
    assert data["summary"]["mapped_by_part"] == {
        "wheel": 8, "hub": 8, "gearbox": 8, "controller": 8, "axle": 8
    }
    assert data["summary"]["passed_pair_checks"] == 40
    assert data["summary"]["failed_pair_checks"] == 0
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_saved"] is False


def test_all_40_legacy_meshes_are_hidden_superseded_references():
    summary = load(REPORT)["summary"]
    assert summary["legacy_objects_marked_superseded"] == 40
    assert summary["legacy_objects_hidden_in_viewport_and_render"] == 40
    assert summary["legacy_open_nonmanifold_objects"] == 40


def test_wheels_and_hubs_are_replaced_by_closed_annular_study_meshes():
    data = load(REPORT)
    rows = [row for row in data["records"] if row["part"] in ("wheel", "hub")]
    assert len(rows) == 16
    for row in rows:
        assert row["candidate_topology"]["closed_manifold"] is True
        assert row["candidate_state"]["study_status"] == (
            "PACKAGING_STUDY_ONLY_NOT_RELEASED"
        )
        assert row["candidate_state"]["physical_component"] is False
        assert row["maximum_aabb_difference_mm"] <= 0.001
        assert row["checks"]["candidate_has_declared_through_bore"] is True


def test_gearbox_and_controller_candidates_remain_open_generic_envelopes():
    data = load(REPORT)
    rows = [row for row in data["records"] if row["part"] in ("gearbox", "controller")]
    assert len(rows) == 16
    assert all(not row["candidate_topology"]["closed_manifold"] for row in rows)
    assert all(row["candidate_state"]["physical_component"] is False for row in rows)
    assert data["summary"]["candidate_open_envelope_count_by_role"] == {
        "generic_gearbox": 8, "generic_controller": 8
    }


def test_controller_shift_is_24mm_inboard_and_aabb_gap_remains_15mm():
    data = load(REPORT)
    controllers = [row for row in data["records"] if row["part"] == "controller"]
    assert len(controllers) == 8
    for row in controllers:
        sign = 1 if row["legacy_center_mm"][1] > 0 else -1
        assert abs(row["candidate_center_shift_mm"][1] - (-sign * 24.0)) <= 0.001
    gaps = [row["controller_shaft_aabb_gap_mm"] for row in data["corners"]]
    assert len(gaps) == 8
    assert min(gaps) >= 14.9
    assert max(gaps) < 15.001


def test_axles_are_replaced_by_closed_22x98mm_continuous_shaft_proxies():
    data = load(REPORT)
    shafts = [row for row in data["records"] if row["part"] == "axle"]
    assert len(shafts) == 8
    for row in shafts:
        assert row["candidate_topology"]["closed_manifold"] is True
        assert abs(row["candidate_dimensions_mm"][1] - 98.0) <= 0.001
        assert abs(row["candidate_dimensions_mm"][0] - 22.0) <= 0.001
        assert row["checks"]["candidate_axially_contains_legacy_proxy"] is True
        assert row["candidate_state"]["physical_component"] is False


def test_physical_authority_and_release_are_not_inferred_from_proxy_mapping():
    decision = load(REPORT)["decisions"]
    assert decision["physical_source_authority"] == "NOT_ESTABLISHED_BY_THIS_REFERENCE_STUDY"
    assert decision["manufacturing_or_structural_release"] is False
    assert decision["ROB-02"] == "BLOCKED"
    assert decision["MOB-01"] == "BLOCKED"


def test_independent_reopen_validation_passed_without_source_changes():
    data = load(VALIDATION)
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED"
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_saved"] is False
    assert data["summary"]["legacy_candidate_pairs_checked"] == 40
    assert data["summary"]["corners_checked"] == 8
    assert data["summary"]["reference_objects_hidden_and_superseded"] == 40
    assert data["summary"]["closed_annular_wheels_hubs_and_shafts"] == 24
    assert data["summary"]["open_generic_gearbox_controller_envelopes"] == 16
    assert data["summary"]["controller_shaft_gap_checks"] == 8
    assert data["summary"]["minimum_controller_shaft_gap_mm"] >= 14.9
