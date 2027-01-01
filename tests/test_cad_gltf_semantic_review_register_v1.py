# SPDX-License-Identifier: Apache-2.0
import csv
from pathlib import Path

import pytest

from simulation.experiments.scenes.cad_gltf_semantic_review_register_v1 import (
    SEMANTIC_REVIEW_DEFAULTS,
    audit_semantic_review_register,
    validate_semantic_review_row,
)


def _row(**overrides):
    row = {
        "source": "cad/exports/sample.gltf",
        "source_sha256": "a" * 64,
        "actor_id": "7",
        "review_disposition": "ADVANCE_TO_SEMANTIC_REVIEW_ONLY",
        "topology_gate_pass": "True",
        "collision_qualified": "False",
        "mujoco_collision_enabled": "False",
        **SEMANTIC_REVIEW_DEFAULTS,
    }
    row.update(overrides)
    return row


def _complete_display_only_row(**overrides):
    values = {
        "semantic_review_status": "REVIEWED_COMPLETE",
        "reviewer_id": "reviewer-01",
        "reviewed_at_utc": "2027-01-01T12:00:00Z",
        "semantic_identity_status": "IDENTIFIED",
        "semantic_role": "DISPLAY_ONLY",
        "source_authority_status": "NOT_APPLICABLE",
        "geometry_scope_status": "DISPLAY_GEOMETRY_ONLY",
        "interaction_relevance": "NOT_RELEVANT",
        "dimension_evidence_status": "NOT_REQUIRED",
        "proxy_study_disposition": "NO_PROXY_STUDY",
        "review_notes": "Display-only asset; no physical boundary asserted.",
    }
    values.update(overrides)
    return _row(**values)


def _proxy_study_eligible_row(**overrides):
    values = {
        "semantic_review_status": "REVIEWED_COMPLETE",
        "reviewer_id": "reviewer-01",
        "reviewed_at_utc": "2027-01-01T12:00:00Z",
        "semantic_identity_status": "IDENTIFIED",
        "semantic_role": "OEM_COMPONENT",
        "source_authority_status": "PRIMARY_SOURCE_VERIFIED",
        "source_evidence_reference": "docs/source/primary-document.pdf#page=4",
        "source_revision": "revision-2025-02",
        "geometry_scope_status": "PHYSICAL_BOUNDARY_CONFIRMED",
        "interaction_relevance": "RELEVANT",
        "dimension_evidence_status": "VERIFIED_PRIMARY",
        "dimension_evidence_reference": "docs/source/dimensional-drawing.pdf#page=2",
        "proxy_study_disposition": "ELIGIBLE_FOR_SEPARATE_PROXY_STUDY",
    }
    values.update(overrides)
    return _row(**values)


def test_new_register_row_is_conservatively_unreviewed():
    assert validate_semantic_review_row(_row()) == []


def test_names_and_paths_do_not_auto_populate_semantic_fields():
    row = _row(scene_node_name="brake_disc", source_mesh_name="OEM_brake_rotor")
    assert row["semantic_identity_status"] == "UNVERIFIED"
    assert row["semantic_role"] == "UNCLASSIFIED"
    assert validate_semantic_review_row(row) == []


def test_collision_flags_must_remain_explicit_false():
    row = _row(collision_qualified="True", mujoco_collision_enabled="unknown")
    blockers = validate_semantic_review_row(row)
    assert "COLLISION_QUALIFICATION_MUST_REMAIN_FALSE" in blockers
    assert "MUJOCO_COLLISION_MUST_REMAIN_DISABLED" in blockers
    assert validate_semantic_review_row(_row(collision_qualified="unknown"))[0] == "COLLISION_QUALIFICATION_MUST_REMAIN_FALSE"


def test_completed_display_only_review_can_close_without_physical_dimensions():
    assert validate_semantic_review_row(_complete_display_only_row()) == []


def test_completed_review_requires_reviewer_and_utc_timestamp():
    row = _complete_display_only_row(reviewer_id="", reviewed_at_utc="2027-01-01T12:00:00+02:00")
    blockers = validate_semantic_review_row(row)
    assert "COMPLETED_REVIEW_MISSING_REVIEWER" in blockers
    assert "COMPLETED_REVIEW_MISSING_VALID_TIMEZONE_AWARE_TIMESTAMP" in blockers


def test_blocked_review_requires_an_explanation():
    row = _row(
        semantic_review_status="REVIEWED_BLOCKED",
        reviewer_id="reviewer-01",
        reviewed_at_utc="2027-01-01T12:00:00Z",
    )
    assert "BLOCKED_REVIEW_REQUIRES_EXPLANATION" in validate_semantic_review_row(row)


def test_proxy_study_eligibility_requires_primary_source_and_primary_dimensions():
    row = _proxy_study_eligible_row(
        source_authority_status="SECONDARY_SOURCE_VERIFIED",
        dimension_evidence_status="VERIFIED_SECONDARY",
    )
    blockers = validate_semantic_review_row(row)
    assert "PROXY_STUDY_ELIGIBILITY_REQUIRES:source_authority_status=PRIMARY_SOURCE_VERIFIED" in blockers
    assert "PROXY_STUDY_ELIGIBILITY_REQUIRES:dimension_evidence_status=VERIFIED_PRIMARY" in blockers


def test_primary_evidence_can_only_advance_to_separate_proxy_study():
    assert validate_semantic_review_row(_proxy_study_eligible_row()) == []
    row = _proxy_study_eligible_row(collision_qualified="True")
    assert "COLLISION_QUALIFICATION_MUST_REMAIN_FALSE" in validate_semantic_review_row(row)


def test_invalid_enum_and_unresolved_completed_review_fail_closed():
    row = _complete_display_only_row(
        semantic_role="brake_disc",
        semantic_identity_status="UNVERIFIED",
    )
    blockers = validate_semantic_review_row(row)
    assert any(value.startswith("INVALID_ENUM:semantic_role:") for value in blockers)
    assert "COMPLETED_REVIEW_REQUIRES_IDENTIFIED_SEMANTIC_IDENTITY" in blockers


def test_audit_detects_duplicate_actor_identity():
    row = _row()
    result = audit_semantic_review_register([row, dict(row)])
    assert result["status"] == "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS"
    assert result["duplicate_actor_identity_count"] == 1
    assert any("DUPLICATE_ACTOR_IDENTITY" in item["blockers"] for item in result["blockers"])


def test_repository_queue_builds_complete_unreviewed_register(tmp_path):
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        build_semantic_review_register,
        validate_semantic_review_register_file,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    result = build_semantic_review_register(queue, tmp_path)
    register_path = Path(result["register_csv_path"])
    # The output is outside the repository in this test; use the direct temp path.
    register_path = tmp_path / "cad_gltf_semantic_review_register_v1.csv"
    assert result["actor_count"] == 2270
    assert result["all_rows_initially_unreviewed"]
    assert result["no_semantic_identity_or_role_inferred"]
    with register_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2270
    assert len({(row["source"], row["actor_id"]) for row in rows}) == 2270
    assert all(row["semantic_review_status"] == "NOT_REVIEWED" for row in rows)
    assert all(row["semantic_identity_status"] == "UNVERIFIED" for row in rows)
    assert all(row["semantic_role"] == "UNCLASSIFIED" for row in rows)
    assert all(row["collision_qualified"] == "False" for row in rows)
    assert all(row["mujoco_collision_enabled"] == "False" for row in rows)
    audit = validate_semantic_review_register_file(register_path)
    assert audit["status"] == "SEMANTIC_REVIEW_REGISTER_AUDITED"
    assert audit["row_count"] == 2270
    assert audit["blocker_row_count"] == 0


def test_generator_refuses_to_overwrite_existing_human_register(tmp_path):
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        build_semantic_review_register,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    build_semantic_review_register(queue, tmp_path)
    register = tmp_path / "cad_gltf_semantic_review_register_v1.csv"
    before = register.read_bytes()
    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        build_semantic_review_register(queue, tmp_path)
    assert register.read_bytes() == before


def test_empty_register_is_not_a_successful_audit():
    result = audit_semantic_review_register([])
    assert result["status"] == "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS"
    assert result["blockers"][0]["blockers"] == ["REGISTER_HAS_NO_ROWS"]


def test_completed_dimension_claim_requires_evidence_reference():
    row = _complete_display_only_row(
        dimension_evidence_status="PARTIAL",
        dimension_evidence_reference="",
    )
    blockers = validate_semantic_review_row(row)
    assert "DIMENSION_STATUS_REQUIRES_EVIDENCE_REFERENCE" in blockers


def test_malformed_source_hash_fails_closed():
    blockers = validate_semantic_review_row(_row(source_sha256="z" * 64))
    assert "SOURCE_IDENTITY_INCOMPLETE" in blockers
