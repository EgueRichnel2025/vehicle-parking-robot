#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Contract and fail-closed validation for human glTF semantic review records."""
from __future__ import annotations
from datetime import datetime
from typing import Any, Iterable

REVIEW_STATUSES = {"NOT_REVIEWED", "IN_PROGRESS", "REVIEWED_BLOCKED", "REVIEWED_COMPLETE"}
SEMANTIC_IDENTITIES = {"UNVERIFIED", "IDENTIFIED", "AMBIGUOUS"}
SEMANTIC_ROLES = {"UNCLASSIFIED", "OEM_COMPONENT", "DERIVED_DESIGN_GEOMETRY", "VEHICLE_ENVELOPE", "DISPLAY_ONLY", "REFERENCE_ONLY", "UNKNOWN"}
SOURCE_AUTHORITY_STATUSES = {"UNVERIFIED", "PRIMARY_SOURCE_VERIFIED", "SECONDARY_SOURCE_VERIFIED", "CONFLICTED", "NOT_APPLICABLE"}
GEOMETRY_SCOPE_STATUSES = {"UNASSESSED", "PHYSICAL_BOUNDARY_CONFIRMED", "DISPLAY_GEOMETRY_ONLY", "UNKNOWN"}
INTERACTION_RELEVANCE = {"UNASSESSED", "RELEVANT", "NOT_RELEVANT", "UNKNOWN"}
DIMENSION_EVIDENCE_STATUSES = {"UNVERIFIED", "VERIFIED_PRIMARY", "VERIFIED_SECONDARY", "PARTIAL", "NOT_REQUIRED"}
PROXY_STUDY_DISPOSITIONS = {"NOT_ASSESSED", "ELIGIBLE_FOR_SEPARATE_PROXY_STUDY", "NO_PROXY_STUDY", "HOLD"}

SEMANTIC_REVIEW_FIELDS = [
    "semantic_review_status", "reviewer_id", "reviewed_at_utc",
    "semantic_identity_status", "semantic_role", "source_authority_status",
    "source_evidence_reference", "source_revision", "geometry_scope_status",
    "interaction_relevance", "dimension_evidence_status",
    "dimension_evidence_reference", "proxy_study_disposition", "review_notes",
]
BASE_REQUIRED_FIELDS = (
    "source", "source_sha256", "actor_id", "review_disposition",
    "topology_gate_pass", "collision_qualified", "mujoco_collision_enabled",
)
SEMANTIC_REVIEW_DEFAULTS = {
    "semantic_review_status": "NOT_REVIEWED", "reviewer_id": "", "reviewed_at_utc": "",
    "semantic_identity_status": "UNVERIFIED", "semantic_role": "UNCLASSIFIED",
    "source_authority_status": "UNVERIFIED", "source_evidence_reference": "",
    "source_revision": "", "geometry_scope_status": "UNASSESSED",
    "interaction_relevance": "UNASSESSED", "dimension_evidence_status": "UNVERIFIED",
    "dimension_evidence_reference": "", "proxy_study_disposition": "NOT_ASSESSED",
    "review_notes": "",
}

def _truthy_csv(value: Any) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes"}


def _explicitly_false_csv(value: Any) -> bool:
    return str(value).strip().lower() in {"false", "0", "no"}

def _parse_utc_timestamp(value: str) -> bool:
    if not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0

def validate_semantic_review_row(row: dict[str, Any]) -> list[str]:
    """Return blockers; never infers semantic facts from glTF names or paths."""
    blockers: list[str] = []
    for field in BASE_REQUIRED_FIELDS:
        if field not in row:
            blockers.append(f"MISSING_BASE_FIELD:{field}")
    for field in SEMANTIC_REVIEW_FIELDS:
        if field not in row:
            blockers.append(f"MISSING_REVIEW_FIELD:{field}")
    if blockers:
        return blockers
    if row["review_disposition"] != "ADVANCE_TO_SEMANTIC_REVIEW_ONLY":
        blockers.append("ROW_NOT_IN_SEMANTIC_REVIEW_SCOPE")
    if not _truthy_csv(row["topology_gate_pass"]):
        blockers.append("TOPOLOGY_GATE_NOT_PASSED")
    if not _explicitly_false_csv(row["collision_qualified"]):
        blockers.append("COLLISION_QUALIFICATION_MUST_REMAIN_FALSE")
    if not _explicitly_false_csv(row["mujoco_collision_enabled"]):
        blockers.append("MUJOCO_COLLISION_MUST_REMAIN_DISABLED")
    source_hash = str(row["source_sha256"]).strip()
    if (
        not str(row["source"]).strip()
        or len(source_hash) != 64
        or any(character not in "0123456789abcdefABCDEF" for character in source_hash)
    ):
        blockers.append("SOURCE_IDENTITY_INCOMPLETE")
    try:
        int(row["actor_id"])
    except (TypeError, ValueError):
        blockers.append("ACTOR_ID_INVALID")
    enum_fields = {
        "semantic_review_status": REVIEW_STATUSES, "semantic_identity_status": SEMANTIC_IDENTITIES,
        "semantic_role": SEMANTIC_ROLES, "source_authority_status": SOURCE_AUTHORITY_STATUSES,
        "geometry_scope_status": GEOMETRY_SCOPE_STATUSES, "interaction_relevance": INTERACTION_RELEVANCE,
        "dimension_evidence_status": DIMENSION_EVIDENCE_STATUSES, "proxy_study_disposition": PROXY_STUDY_DISPOSITIONS,
    }
    for field, allowed in enum_fields.items():
        if row[field] not in allowed:
            blockers.append(f"INVALID_ENUM:{field}:{row[field]}")
    status = row["semantic_review_status"]
    reviewer, reviewed_at = str(row["reviewer_id"]).strip(), str(row["reviewed_at_utc"]).strip()
    if status == "NOT_REVIEWED" and (reviewer or reviewed_at):
        blockers.append("UNREVIEWED_ROW_HAS_REVIEWER_METADATA")
    if status == "IN_PROGRESS" and not reviewer:
        blockers.append("IN_PROGRESS_REVIEW_MISSING_REVIEWER")
    if status == "IN_PROGRESS" and reviewed_at:
        blockers.append("IN_PROGRESS_ROW_MUST_NOT_HAVE_COMPLETION_TIMESTAMP")
    if status in {"REVIEWED_BLOCKED", "REVIEWED_COMPLETE"}:
        if not reviewer:
            blockers.append("COMPLETED_REVIEW_MISSING_REVIEWER")
        if not _parse_utc_timestamp(reviewed_at):
            blockers.append("COMPLETED_REVIEW_MISSING_VALID_TIMEZONE_AWARE_TIMESTAMP")
    if status == "REVIEWED_BLOCKED" and not str(row["review_notes"]).strip():
        blockers.append("BLOCKED_REVIEW_REQUIRES_EXPLANATION")
    if status == "REVIEWED_COMPLETE":
        unresolved = {
            "semantic_identity_status": "UNVERIFIED", "semantic_role": "UNCLASSIFIED",
            "source_authority_status": "UNVERIFIED", "geometry_scope_status": "UNASSESSED",
            "interaction_relevance": "UNASSESSED", "dimension_evidence_status": "UNVERIFIED",
            "proxy_study_disposition": "NOT_ASSESSED",
        }
        for field, value in unresolved.items():
            if row[field] == value:
                blockers.append(f"COMPLETED_REVIEW_HAS_UNRESOLVED_FIELD:{field}")
        if row["semantic_identity_status"] != "IDENTIFIED":
            blockers.append("COMPLETED_REVIEW_REQUIRES_IDENTIFIED_SEMANTIC_IDENTITY")
        if row["semantic_role"] in {"UNCLASSIFIED", "UNKNOWN"}:
            blockers.append("COMPLETED_REVIEW_REQUIRES_CLASSIFIED_SEMANTIC_ROLE")
        if row["source_authority_status"] in {"UNVERIFIED", "CONFLICTED"}:
            blockers.append("COMPLETED_REVIEW_REQUIRES_RESOLVED_SOURCE_AUTHORITY")
        if row["source_authority_status"] in {"PRIMARY_SOURCE_VERIFIED", "SECONDARY_SOURCE_VERIFIED"}:
            if not str(row["source_evidence_reference"]).strip():
                blockers.append("VERIFIED_SOURCE_AUTHORITY_REQUIRES_EVIDENCE_REFERENCE")
            if not str(row["source_revision"]).strip():
                blockers.append("VERIFIED_SOURCE_AUTHORITY_REQUIRES_REVISION")
        if row["source_authority_status"] == "NOT_APPLICABLE" and not str(row["review_notes"]).strip():
            blockers.append("NOT_APPLICABLE_SOURCE_AUTHORITY_REQUIRES_EXPLANATION")
        if row["dimension_evidence_status"] in {
            "VERIFIED_PRIMARY", "VERIFIED_SECONDARY", "PARTIAL"
        } and not str(row["dimension_evidence_reference"]).strip():
            blockers.append("DIMENSION_STATUS_REQUIRES_EVIDENCE_REFERENCE")
        if row["dimension_evidence_status"] == "NOT_REQUIRED" and not str(row["review_notes"]).strip():
            blockers.append("NOT_REQUIRED_DIMENSIONS_REQUIRES_EXPLANATION")
    if row["proxy_study_disposition"] == "ELIGIBLE_FOR_SEPARATE_PROXY_STUDY":
        required = {
            "semantic_review_status": "REVIEWED_COMPLETE",
            "semantic_identity_status": "IDENTIFIED",
            "source_authority_status": "PRIMARY_SOURCE_VERIFIED",
            "geometry_scope_status": "PHYSICAL_BOUNDARY_CONFIRMED",
            "interaction_relevance": "RELEVANT",
            "dimension_evidence_status": "VERIFIED_PRIMARY",
        }
        for field, expected in required.items():
            if row[field] != expected:
                blockers.append(f"PROXY_STUDY_ELIGIBILITY_REQUIRES:{field}={expected}")
        if not str(row["source_evidence_reference"]).strip():
            blockers.append("PROXY_STUDY_ELIGIBILITY_REQUIRES_SOURCE_EVIDENCE")
        if not str(row["dimension_evidence_reference"]).strip():
            blockers.append("PROXY_STUDY_ELIGIBILITY_REQUIRES_DIMENSION_EVIDENCE")
        if not str(row["source_revision"]).strip():
            blockers.append("PROXY_STUDY_ELIGIBILITY_REQUIRES_SOURCE_REVISION")
    return blockers

def audit_semantic_review_register(rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Audit coverage, identity uniqueness and all row-level fail-closed rules."""
    materialized = list(rows)
    blockers_by_row: list[dict[str, Any]] = []
    if not materialized:
        blockers_by_row.append({"row": None, "blockers": ["REGISTER_HAS_NO_ROWS"]})
    seen: set[tuple[str, str]] = set()
    duplicate_count = 0
    status_counts = {status: 0 for status in sorted(REVIEW_STATUSES)}
    proxy_counts = {value: 0 for value in sorted(PROXY_STUDY_DISPOSITIONS)}
    for row_number, row in enumerate(materialized, start=2):
        key = (str(row.get("source", "")), str(row.get("actor_id", "")))
        if key in seen:
            duplicate_count += 1
            blockers_by_row.append({"row": row_number, "blockers": ["DUPLICATE_ACTOR_IDENTITY"]})
        seen.add(key)
        if row.get("semantic_review_status") in status_counts:
            status_counts[row["semantic_review_status"]] += 1
        if row.get("proxy_study_disposition") in proxy_counts:
            proxy_counts[row["proxy_study_disposition"]] += 1
        errors = validate_semantic_review_row(row)
        if errors:
            blockers_by_row.append({"row": row_number, "blockers": errors})
    return {
        "schema_version": 1,
        "status": "SEMANTIC_REVIEW_REGISTER_AUDITED" if not blockers_by_row else "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS",
        "row_count": len(materialized),
        "unique_actor_identity_count": len(seen),
        "duplicate_actor_identity_count": duplicate_count,
        "review_status_counts": status_counts,
        "proxy_study_disposition_counts": proxy_counts,
        "all_collision_qualification_false": all(_explicitly_false_csv(r.get("collision_qualified", "")) for r in materialized),
        "all_mujoco_collision_disabled": all(_explicitly_false_csv(r.get("mujoco_collision_enabled", "")) for r in materialized),
        "blocker_row_count": len(blockers_by_row),
        "blockers": blockers_by_row,
    }
