# SPDX-License-Identifier: Apache-2.0
import csv
from pathlib import Path

import pytest

from simulation.experiments.scenes.cad_gltf_semantic_review_register_v1 import (
    SEMANTIC_REVIEW_DEFAULTS,
    audit_semantic_review_register,
    validate_evidence_reference,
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



@pytest.mark.parametrize(
    "reference",
    [
        "docs/oem/datasheet.pdf#page=4",
        "catalogue.pdf#page=2",
        "https://manufacturer.example.com/docs/drawing.pdf#page=8",
    ],
)
def test_evidence_reference_accepts_repository_locators_and_http_urls(reference):
    assert validate_evidence_reference(reference)


@pytest.mark.parametrize(
    "reference",
    [
        "",
        "/etc/passwd",
        "../outside/source.pdf",
        "docs/../../outside.pdf",
        r"C:\private\source.pdf",
        "javascript:alert(1)",
        "file:///tmp/source.pdf",
        "https://user:password@example.com/source.pdf",
        "https://example.com:invalid/source.pdf",
        "docs/source file.pdf",
        "https://",
    ],
)
def test_evidence_reference_rejects_unsafe_or_malformed_locators(reference):
    assert not validate_evidence_reference(reference)


def test_completed_review_rejects_malformed_source_and_dimension_locators():
    row = _proxy_study_eligible_row(
        source_evidence_reference="../outside/oem.pdf",
        dimension_evidence_reference="javascript:alert(1)",
    )
    blockers = validate_semantic_review_row(row)
    assert "INVALID_EVIDENCE_REFERENCE_FORMAT:source_evidence_reference" in blockers
    assert "INVALID_EVIDENCE_REFERENCE_FORMAT:dimension_evidence_reference" in blockers


def test_audit_counts_syntactically_valid_evidence_locators():
    rows = [
        _proxy_study_eligible_row(actor_id="41"),
        _complete_display_only_row(
            actor_id="42",
            source_evidence_reference="https://manufacturer.example.com/manual.pdf",
        ),
        _complete_display_only_row(
            actor_id="43",
            dimension_evidence_reference="../untrusted/drawing.pdf",
        ),
    ]
    result = audit_semantic_review_register(rows)
    assert result["valid_source_evidence_locator_count"] == 2
    assert result["valid_dimension_evidence_locator_count"] == 1
    assert result["invalid_evidence_reference_count"] == 1
    assert result["status"] == "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS"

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
    assert (
        validate_semantic_review_row(_row(collision_qualified="unknown"))[0]
        == "COLLISION_QUALIFICATION_MUST_REMAIN_FALSE"
    )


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
    assert (
        "PROXY_STUDY_ELIGIBILITY_REQUIRES:"
        "source_authority_status=PRIMARY_SOURCE_VERIFIED"
    ) in blockers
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
    assert result["blocker_row_count"] == 1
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
    assert result["source_queue_reconciliation"]["status"] == "SOURCE_QUEUE_RECONCILIATION_PASSED"
    assert result["source_queue_reconciliation"]["baseline_digest_matches"] is True
    assert result["source_queue_reconciliation"]["source_queue_canonical_sha256"] == (
        result["source_queue_reconciliation"]["baseline_source_queue_canonical_sha256"]
    )
    assert result["source_queue_reconciliation"]["baseline_metadata_status"] == "PRESENT"
    with register_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2270
    assert len({(row["source"], row["actor_id"]) for row in rows}) == 2270
    assert all(row["semantic_review_status"] == "NOT_REVIEWED" for row in rows)
    assert all(row["semantic_identity_status"] == "UNVERIFIED" for row in rows)
    assert all(row["semantic_role"] == "UNCLASSIFIED" for row in rows)
    assert all(row["collision_qualified"] == "False" for row in rows)
    assert all(row["mujoco_collision_enabled"] == "False" for row in rows)
    assert all(row["source_evidence_reference"] == "" for row in rows)
    assert all(row["dimension_evidence_reference"] == "" for row in rows)
    audit = validate_semantic_review_register_file(register_path)
    assert audit["status"] == "SEMANTIC_REVIEW_REGISTER_AUDITED"
    assert audit["row_count"] == 2270
    assert audit["blocker_row_count"] == 0
    assert audit["review_completion_percent"] == 0.0
    assert audit["physical_boundary_confirmed_count"] == 0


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
    assert result["blocker_counts"] == {"REGISTER_HAS_NO_ROWS": 1}
    assert result["all_collision_qualification_false"] is False
    assert result["all_mujoco_collision_disabled"] is False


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


def test_unreviewed_row_rejects_any_semantic_field_change():
    row = _row(
        semantic_role="OEM_COMPONENT",
        source_authority_status="PRIMARY_SOURCE_VERIFIED",
        source_evidence_reference="docs/oem.pdf",
        source_revision="rev-a",
    )
    blockers = validate_semantic_review_row(row)
    assert "UNREVIEWED_ROW_HAS_NONDEFAULT_FIELD:semantic_role" in blockers
    assert "UNREVIEWED_ROW_HAS_NONDEFAULT_FIELD:source_authority_status" in blockers


def test_oem_component_requires_primary_source_authority():
    row = _complete_display_only_row(
        semantic_role="OEM_COMPONENT",
        source_authority_status="SECONDARY_SOURCE_VERIFIED",
        source_evidence_reference="catalogue.pdf#page=2",
        source_revision="edition-4",
    )
    blockers = validate_semantic_review_row(row)
    assert "OEM_COMPONENT_REQUIRES_PRIMARY_SOURCE_AUTHORITY" in blockers


def test_design_geometry_requires_verified_authority():
    row = _complete_display_only_row(
        semantic_role="DERIVED_DESIGN_GEOMETRY",
        source_authority_status="NOT_APPLICABLE",
        source_evidence_reference="",
        source_revision="",
    )
    blockers = validate_semantic_review_row(row)
    assert "DESIGN_GEOMETRY_REQUIRES_VERIFIED_SOURCE_AUTHORITY" in blockers


def test_physical_boundary_requires_primary_identity_and_dimension_evidence():
    row = _proxy_study_eligible_row(
        semantic_identity_status="AMBIGUOUS",
        source_authority_status="SECONDARY_SOURCE_VERIFIED",
        dimension_evidence_status="VERIFIED_SECONDARY",
    )
    blockers = validate_semantic_review_row(row)
    assert "PHYSICAL_BOUNDARY_REQUIRES:semantic_identity_status=IDENTIFIED" in blockers
    assert "PHYSICAL_BOUNDARY_REQUIRES:source_authority_status=PRIMARY_SOURCE_VERIFIED" in blockers
    assert "PHYSICAL_BOUNDARY_REQUIRES:dimension_evidence_status=VERIFIED_PRIMARY" in blockers


def test_display_only_geometry_cannot_be_relevant_for_physical_interaction():
    row = _complete_display_only_row(interaction_relevance="RELEVANT")
    assert (
        "DISPLAY_ONLY_GEOMETRY_CANNOT_BE_PHYSICALLY_INTERACTION_RELEVANT"
        in validate_semantic_review_row(row)
    )


def test_review_audit_reports_semantic_and_evidence_coverage_counters():
    rows = [
        _row(actor_id="7"),
        _complete_display_only_row(actor_id="8"),
        _proxy_study_eligible_row(actor_id="9"),
    ]
    result = audit_semantic_review_register(rows)
    assert result["status"] == "SEMANTIC_REVIEW_REGISTER_AUDITED"
    assert result["review_completion_percent"] == 66.67
    assert result["source_asset_count"] == 1
    assert result["semantic_identity_status_counts"]["IDENTIFIED"] == 2
    assert result["semantic_identity_status_counts"]["UNVERIFIED"] == 1
    assert result["source_evidence_reference_count"] == 1
    assert result["dimension_evidence_reference_count"] == 1
    assert result["physical_boundary_confirmed_count"] == 1
    assert result["semantic_role_counts"]["UNCLASSIFIED"] == 1
    assert result["semantic_role_counts"]["DISPLAY_ONLY"] == 1
    assert result["semantic_role_counts"]["OEM_COMPONENT"] == 1
    assert result["source_authority_status_counts"]["PRIMARY_SOURCE_VERIFIED"] == 1
    assert result["geometry_scope_status_counts"]["PHYSICAL_BOUNDARY_CONFIRMED"] == 1
    assert result["dimension_evidence_status_counts"]["VERIFIED_PRIMARY"] == 1
    assert result["blocker_counts"] == {}



def test_reference_only_role_cannot_be_eligible_for_proxy_study():
    row = _proxy_study_eligible_row(semantic_role="REFERENCE_ONLY")
    assert (
        "PROXY_STUDY_REQUIRES_PHYSICAL_COMPONENT_OR_ENVELOPE_ROLE"
        in validate_semantic_review_row(row)
    )


def test_display_only_role_cannot_claim_physical_boundary():
    row = _proxy_study_eligible_row(semantic_role="DISPLAY_ONLY")
    assert (
        "PHYSICAL_BOUNDARY_CONFLICTS_WITH_NONPHYSICAL_SEMANTIC_ROLE"
        in validate_semantic_review_row(row)
    )


def test_audit_blocker_histogram_includes_duplicate_identities():
    row = _row(actor_id="11")
    result = audit_semantic_review_register([row, dict(row)])
    assert result["blocker_counts"]["DUPLICATE_ACTOR_IDENTITY"] == 1


def test_display_only_complete_review_does_not_need_physical_boundary_evidence():
    row = _complete_display_only_row(
        geometry_scope_status="DISPLAY_GEOMETRY_ONLY",
        dimension_evidence_status="NOT_REQUIRED",
    )
    assert validate_semantic_review_row(row) == []



def test_audit_completion_percentage_counts_only_valid_completed_reviews():
    valid = _complete_display_only_row(actor_id="20")
    invalid = _complete_display_only_row(
        actor_id="21",
        semantic_role="OEM_COMPONENT",
        source_authority_status="SECONDARY_SOURCE_VERIFIED",
        source_evidence_reference="secondary-catalogue.pdf#page=2",
        source_revision="edition-2",
    )
    result = audit_semantic_review_register([valid, invalid])
    assert result["review_status_counts"]["REVIEWED_COMPLETE"] == 2
    assert result["valid_reviewed_complete_count"] == 1
    assert result["review_completion_percent"] == 50.0
    assert result["status"] == "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS"



def test_repository_register_reconciles_to_exact_source_queue():
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        validate_semantic_review_register_file,
    )

    root = Path(__file__).resolve().parents[1]
    register = (
        root / "simulation/results/cad_gltf_semantic_review_register_v1/"
        "cad_gltf_semantic_review_register_v1.csv"
    )
    result = validate_semantic_review_register_file(register)
    reconciliation = result["source_queue_reconciliation"]
    assert reconciliation["status"] == "SOURCE_QUEUE_RECONCILIATION_PASSED"
    assert result["source_queue_reconciliation_status"] == "SOURCE_QUEUE_RECONCILIATION_PASSED"
    assert reconciliation["source_queue_actor_count"] == 2270
    assert reconciliation["register_actor_count"] == 2270
    assert reconciliation["matched_identity_count"] == 2270
    assert reconciliation["missing_register_identity_count"] == 0
    assert reconciliation["unexpected_register_identity_count"] == 0
    assert reconciliation["immutable_field_mismatch_row_count"] == 0


def test_reconciliation_detects_modified_source_hash_and_topology_metrics(tmp_path):
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        build_semantic_review_register,
        read_csv,
        reconcile_semantic_review_register,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    build_semantic_review_register(queue, tmp_path)
    register = tmp_path / "cad_gltf_semantic_review_register_v1.csv"
    headers, rows = read_csv(register)
    rows[0]["source_sha256"] = "0" * 64
    rows[0]["triangle_count"] = str(int(rows[0]["triangle_count"]) + 1)
    result = reconcile_semantic_review_register(headers, rows, queue)
    assert result["status"] == "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT"
    assert result["immutable_field_mismatch_row_count"] == 1
    assert result["immutable_field_mismatch_field_count"] == 2
    assert set(result["immutable_field_mismatches"][0]["changed_fields"]) == {
        "source_sha256",
        "triangle_count",
    }


def test_reconciliation_detects_missing_and_unexpected_actor_identities(tmp_path):
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        build_semantic_review_register,
        read_csv,
        reconcile_semantic_review_register,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    build_semantic_review_register(queue, tmp_path)
    register = tmp_path / "cad_gltf_semantic_review_register_v1.csv"
    headers, rows = read_csv(register)
    removed_identity = (rows[0]["source"], rows[0]["actor_id"])
    rows.pop(0)
    extra_row = dict(rows[0])
    extra_row["actor_id"] = "999999999"
    rows.append(extra_row)
    result = reconcile_semantic_review_register(headers, rows, queue)
    assert result["missing_register_identity_count"] == 1
    assert result["unexpected_register_identity_count"] == 1
    assert result["missing_register_identities"][0] == {
        "source": removed_identity[0],
        "actor_id": removed_identity[1],
    }
    assert result["unexpected_register_identities"][0]["actor_id"] == "999999999"


def test_reconciliation_detects_missing_immutable_source_columns():
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        read_csv,
        reconcile_semantic_review_register,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    register = (
        root / "simulation/results/cad_gltf_semantic_review_register_v1/"
        "cad_gltf_semantic_review_register_v1.csv"
    )
    headers, rows = read_csv(register)
    headers.remove("source_frame_policy_id")
    result = reconcile_semantic_review_register(headers, rows, queue)
    assert result["status"] == "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT"
    assert result["missing_source_column_count"] == 1
    assert result["missing_source_columns"] == ["source_frame_policy_id"]



def test_source_queue_duplicates_are_reported_as_drift(tmp_path):
    import csv

    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        read_csv,
        reconcile_semantic_review_register,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    headers, source_rows = read_csv(queue)
    duplicate_queue = tmp_path / "duplicate_queue.csv"
    with duplicate_queue.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(source_rows + [dict(source_rows[0])])

    register = (
        root / "simulation/results/cad_gltf_semantic_review_register_v1/"
        "cad_gltf_semantic_review_register_v1.csv"
    )
    register_headers, register_rows = read_csv(register)
    result = reconcile_semantic_review_register(
        register_headers, register_rows, duplicate_queue
    )
    assert result["status"] == "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT"
    assert result["duplicate_source_identity_count"] == 1


def test_register_validation_status_fails_when_immutable_source_field_changes(tmp_path):
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        build_semantic_review_register,
        read_csv,
        validate_semantic_review_register_file,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    build_semantic_review_register(queue, tmp_path)
    register = tmp_path / "cad_gltf_semantic_review_register_v1.csv"
    headers, rows = read_csv(register)
    rows[0]["source_mesh_name"] = "edited-without-source-change"
    with register.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    result = validate_semantic_review_register_file(register, source_queue=queue)
    assert result["status"] == "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS"
    assert result["source_queue_reconciliation_status"] == "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT"
    assert result["source_queue_reconciliation"]["immutable_field_mismatch_row_count"] == 1
    assert result["source_queue_reconciliation_blocker_count"] >= 1
    assert result["blocker_counts"]["SOURCE_QUEUE_IMMUTABLE_FIELD_MISMATCH_ROWS"] == 1



def test_csv_reader_rejects_rows_with_column_count_mismatch(tmp_path):
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        read_csv,
    )

    malformed = tmp_path / "malformed.csv"
    malformed.write_text("source,actor_id\ncar.gltf,1,unexpected\n", encoding="utf-8")
    with pytest.raises(ValueError, match="column-count mismatch"):
        read_csv(malformed)


def test_reconciliation_is_independent_of_source_queue_row_order(tmp_path):
    import csv

    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        read_csv,
        reconcile_semantic_review_register,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    source_headers, source_rows = read_csv(queue)
    reordered_queue = tmp_path / "reordered_queue.csv"
    with reordered_queue.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=source_headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(reversed(source_rows))
    register = (
        root / "simulation/results/cad_gltf_semantic_review_register_v1/"
        "cad_gltf_semantic_review_register_v1.csv"
    )
    register_headers, register_rows = read_csv(register)
    result = reconcile_semantic_review_register(
        register_headers, register_rows, reordered_queue
    )
    assert result["status"] == "SOURCE_QUEUE_RECONCILIATION_PASSED"
    assert result["matched_identity_count"] == 2270



def test_reconciliation_detects_duplicate_register_identity():
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        read_csv,
        reconcile_semantic_review_register,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    register = (
        root / "simulation/results/cad_gltf_semantic_review_register_v1/"
        "cad_gltf_semantic_review_register_v1.csv"
    )
    headers, rows = read_csv(register)
    rows.append(dict(rows[0]))
    result = reconcile_semantic_review_register(headers, rows, queue)
    assert result["status"] == "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT"
    assert result["duplicate_register_identity_count"] == 1
    assert result["register_actor_count"] == 2271
    assert result["matched_identity_count"] == 2270



def test_reconciliation_canonical_hash_ignores_row_and_column_order(tmp_path):
    import csv

    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        canonical_queue_sha256,
        read_csv,
        reconcile_semantic_review_register,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    source_headers, source_rows = read_csv(queue)
    expected_hash = canonical_queue_sha256(source_headers, source_rows)
    reordered_headers = list(reversed(source_headers))
    reordered_rows = [
        {field: row[field] for field in reordered_headers}
        for row in reversed(source_rows)
    ]
    reordered_queue = tmp_path / "reordered_columns_and_rows.csv"
    with reordered_queue.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=reordered_headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(reordered_rows)

    register = (
        root / "simulation/results/cad_gltf_semantic_review_register_v1/"
        "cad_gltf_semantic_review_register_v1.csv"
    )
    register_headers, register_rows = read_csv(register)
    result = reconcile_semantic_review_register(
        register_headers,
        register_rows,
        reordered_queue,
        expected_source_queue_canonical_sha256=expected_hash,
    )
    assert result["status"] == "SOURCE_QUEUE_RECONCILIATION_PASSED"
    assert result["baseline_digest_matches"] is True


def test_reconciliation_detects_coordinated_source_and_register_mutation(tmp_path):
    import csv
    import json

    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        build_semantic_review_register,
        read_csv,
        validate_semantic_review_register_file,
    )

    root = Path(__file__).resolve().parents[1]
    original_queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    queue_copy = tmp_path / "source_queue.csv"
    queue_headers, queue_rows = read_csv(original_queue)
    with queue_copy.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=queue_headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(queue_rows)

    output_dir = tmp_path / "register"
    build_semantic_review_register(queue_copy, output_dir)
    register = output_dir / "cad_gltf_semantic_review_register_v1.csv"
    register_headers, register_rows = read_csv(register)

    changed_value = "changed-source-mesh-name"
    queue_rows[0]["source_mesh_name"] = changed_value
    register_rows[0]["source_mesh_name"] = changed_value
    with queue_copy.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=queue_headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(queue_rows)
    with register.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=register_headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(register_rows)

    result = validate_semantic_review_register_file(register, source_queue=queue_copy)
    assert result["source_queue_reconciliation"]["immutable_field_mismatch_row_count"] == 0
    assert result["source_queue_reconciliation"]["baseline_digest_matches"] is False
    assert result["source_queue_reconciliation_status"] == "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT"
    assert result["blocker_counts"]["SOURCE_QUEUE_BASELINE_DIGEST_MISMATCH"] == 1


def test_validation_requires_baseline_summary_metadata(tmp_path):
    from simulation.experiments.scenes.audit_cad_gltf_semantic_review_register_v1 import (
        build_semantic_review_register,
        validate_semantic_review_register_file,
    )

    root = Path(__file__).resolve().parents[1]
    queue = (
        root / "simulation/results/cad_gltf_topology_review_gate_v1/"
        "cad_gltf_semantic_review_queue_v1.csv"
    )
    build_semantic_review_register(queue, tmp_path)
    register = tmp_path / "cad_gltf_semantic_review_register_v1.csv"
    (tmp_path / "cad_gltf_semantic_review_register_v1.json").unlink()
    result = validate_semantic_review_register_file(register, source_queue=queue)
    assert result["status"] == "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS"
    assert result["source_queue_reconciliation"]["baseline_metadata_status"] == "MISSING"
    assert result["blocker_counts"]["SOURCE_QUEUE_BASELINE_DIGEST_MISMATCH"] == 1
