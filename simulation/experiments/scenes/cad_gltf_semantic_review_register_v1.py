#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Contract and fail-closed validation for human glTF semantic review records."""
from __future__ import annotations

from datetime import datetime
from pathlib import PurePosixPath
from typing import Any, Iterable
from urllib.parse import urlsplit

REVIEW_STATUSES = {
    "NOT_REVIEWED",
    "IN_PROGRESS",
    "REVIEWED_BLOCKED",
    "REVIEWED_COMPLETE",
}
SEMANTIC_IDENTITIES = {"UNVERIFIED", "IDENTIFIED", "AMBIGUOUS"}
SEMANTIC_ROLES = {
    "UNCLASSIFIED",
    "OEM_COMPONENT",
    "DERIVED_DESIGN_GEOMETRY",
    "VEHICLE_ENVELOPE",
    "DISPLAY_ONLY",
    "REFERENCE_ONLY",
    "UNKNOWN",
}
SOURCE_AUTHORITY_STATUSES = {
    "UNVERIFIED",
    "PRIMARY_SOURCE_VERIFIED",
    "SECONDARY_SOURCE_VERIFIED",
    "CONFLICTED",
    "NOT_APPLICABLE",
}
GEOMETRY_SCOPE_STATUSES = {
    "UNASSESSED",
    "PHYSICAL_BOUNDARY_CONFIRMED",
    "DISPLAY_GEOMETRY_ONLY",
    "UNKNOWN",
}
INTERACTION_RELEVANCE = {"UNASSESSED", "RELEVANT", "NOT_RELEVANT", "UNKNOWN"}
DIMENSION_EVIDENCE_STATUSES = {
    "UNVERIFIED",
    "VERIFIED_PRIMARY",
    "VERIFIED_SECONDARY",
    "PARTIAL",
    "NOT_REQUIRED",
}
PROXY_STUDY_DISPOSITIONS = {
    "NOT_ASSESSED",
    "ELIGIBLE_FOR_SEPARATE_PROXY_STUDY",
    "NO_PROXY_STUDY",
    "HOLD",
}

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


def validate_evidence_reference(value: Any) -> bool:
    """Check locator syntax only; this does not establish source authenticity or authority."""
    reference = str(value).strip()
    if not reference or any(character.isspace() or ord(character) < 32 for character in reference):
        return False
    try:
        parsed = urlsplit(reference)
    except ValueError:
        return False
    if parsed.scheme:
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            return False
        if parsed.username is not None or parsed.password is not None:
            return False
        try:
            _ = parsed.port
        except ValueError:
            return False
        return True
    if reference.startswith(("/", "\\")) or "\\" in reference:
        return False
    path = parsed.path
    if not path or path.startswith("//"):
        return False
    if any(part in {"", ".", ".."} for part in path.split("/")):
        return False
    if parsed.query:
        return False
    if parsed.fragment and any(character.isspace() for character in parsed.fragment):
        return False
    return PurePosixPath(path).is_absolute() is False


def _parse_utc_timestamp(value: str) -> bool:
    if not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return (
        parsed.tzinfo is not None
        and parsed.utcoffset() is not None
        and parsed.utcoffset().total_seconds() == 0
    )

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
        "semantic_review_status": REVIEW_STATUSES,
        "semantic_identity_status": SEMANTIC_IDENTITIES,
        "semantic_role": SEMANTIC_ROLES,
        "source_authority_status": SOURCE_AUTHORITY_STATUSES,
        "geometry_scope_status": GEOMETRY_SCOPE_STATUSES,
        "interaction_relevance": INTERACTION_RELEVANCE,
        "dimension_evidence_status": DIMENSION_EVIDENCE_STATUSES,
        "proxy_study_disposition": PROXY_STUDY_DISPOSITIONS,
    }
    for field, allowed in enum_fields.items():
        if row[field] not in allowed:
            blockers.append(f"INVALID_ENUM:{field}:{row[field]}")
    for field in ("source_evidence_reference", "dimension_evidence_reference"):
        reference = str(row[field]).strip()
        if reference and not validate_evidence_reference(reference):
            blockers.append(f"INVALID_EVIDENCE_REFERENCE_FORMAT:{field}")
    status = row["semantic_review_status"]
    reviewer = str(row["reviewer_id"]).strip()
    reviewed_at = str(row["reviewed_at_utc"]).strip()
    if status == "NOT_REVIEWED":
        if reviewer or reviewed_at:
            blockers.append("UNREVIEWED_ROW_HAS_REVIEWER_METADATA")
        for field, default in SEMANTIC_REVIEW_DEFAULTS.items():
            if str(row[field]) != default:
                blockers.append(f"UNREVIEWED_ROW_HAS_NONDEFAULT_FIELD:{field}")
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
        if row["source_authority_status"] in {
            "PRIMARY_SOURCE_VERIFIED",
            "SECONDARY_SOURCE_VERIFIED",
        }:
            if not str(row["source_evidence_reference"]).strip():
                blockers.append("VERIFIED_SOURCE_AUTHORITY_REQUIRES_EVIDENCE_REFERENCE")
            if not str(row["source_revision"]).strip():
                blockers.append("VERIFIED_SOURCE_AUTHORITY_REQUIRES_REVISION")
        if (
            row["source_authority_status"] == "NOT_APPLICABLE"
            and not str(row["review_notes"]).strip()
        ):
            blockers.append("NOT_APPLICABLE_SOURCE_AUTHORITY_REQUIRES_EXPLANATION")
        if row["source_authority_status"] == "NOT_APPLICABLE" and row["semantic_role"] not in {
            "DISPLAY_ONLY", "REFERENCE_ONLY"
        }:
            blockers.append("SOURCE_AUTHORITY_NOT_APPLICABLE_CONFLICTS_WITH_SEMANTIC_ROLE")
        if (
            row["semantic_role"] == "OEM_COMPONENT"
            and row["source_authority_status"] != "PRIMARY_SOURCE_VERIFIED"
        ):
            blockers.append("OEM_COMPONENT_REQUIRES_PRIMARY_SOURCE_AUTHORITY")
        if (
            row["semantic_role"] in {"DERIVED_DESIGN_GEOMETRY", "VEHICLE_ENVELOPE"}
            and row["source_authority_status"]
            not in {"PRIMARY_SOURCE_VERIFIED", "SECONDARY_SOURCE_VERIFIED"}
        ):
            blockers.append("DESIGN_GEOMETRY_REQUIRES_VERIFIED_SOURCE_AUTHORITY")
        if (
            row["dimension_evidence_status"]
            in {"VERIFIED_PRIMARY", "VERIFIED_SECONDARY", "PARTIAL"}
            and not str(row["dimension_evidence_reference"]).strip()
        ):
            blockers.append("DIMENSION_STATUS_REQUIRES_EVIDENCE_REFERENCE")
        if (
            row["dimension_evidence_status"] == "NOT_REQUIRED"
            and not str(row["review_notes"]).strip()
        ):
            blockers.append("NOT_REQUIRED_DIMENSIONS_REQUIRES_EXPLANATION")
        if row["geometry_scope_status"] == "PHYSICAL_BOUNDARY_CONFIRMED":
            if row["semantic_role"] in {
                "DISPLAY_ONLY",
                "REFERENCE_ONLY",
                "UNKNOWN",
            }:
                blockers.append("PHYSICAL_BOUNDARY_CONFLICTS_WITH_NONPHYSICAL_SEMANTIC_ROLE")
            physical_requirements = {
                "semantic_identity_status": "IDENTIFIED",
                "source_authority_status": "PRIMARY_SOURCE_VERIFIED",
                "dimension_evidence_status": "VERIFIED_PRIMARY",
            }
            for field, expected in physical_requirements.items():
                if row[field] != expected:
                    blockers.append(f"PHYSICAL_BOUNDARY_REQUIRES:{field}={expected}")
            if not str(row["source_evidence_reference"]).strip():
                blockers.append("PHYSICAL_BOUNDARY_REQUIRES_SOURCE_EVIDENCE")
            if not str(row["source_revision"]).strip():
                blockers.append("PHYSICAL_BOUNDARY_REQUIRES_SOURCE_REVISION")
            if not str(row["dimension_evidence_reference"]).strip():
                blockers.append("PHYSICAL_BOUNDARY_REQUIRES_DIMENSION_EVIDENCE")
        if (
            row["geometry_scope_status"] == "DISPLAY_GEOMETRY_ONLY"
            and row["interaction_relevance"] == "RELEVANT"
        ):
            blockers.append(
                "DISPLAY_ONLY_GEOMETRY_CANNOT_BE_PHYSICALLY_INTERACTION_RELEVANT"
            )
    if row["proxy_study_disposition"] == "ELIGIBLE_FOR_SEPARATE_PROXY_STUDY":
        if row["semantic_role"] not in {
            "OEM_COMPONENT", "DERIVED_DESIGN_GEOMETRY", "VEHICLE_ENVELOPE"
        }:
            blockers.append("PROXY_STUDY_REQUIRES_PHYSICAL_COMPONENT_OR_ENVELOPE_ROLE")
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
    blocker_counts: dict[str, int] = {}
    valid_completed_count = 0
    if not materialized:
        blockers_by_row.append({"row": None, "blockers": ["REGISTER_HAS_NO_ROWS"]})
        blocker_counts["REGISTER_HAS_NO_ROWS"] = 1
    seen: set[tuple[str, str]] = set()
    duplicate_count = 0
    status_counts = {status: 0 for status in sorted(REVIEW_STATUSES)}
    identity_counts = {value: 0 for value in sorted(SEMANTIC_IDENTITIES)}
    proxy_counts = {value: 0 for value in sorted(PROXY_STUDY_DISPOSITIONS)}
    role_counts = {value: 0 for value in sorted(SEMANTIC_ROLES)}
    authority_counts = {value: 0 for value in sorted(SOURCE_AUTHORITY_STATUSES)}
    geometry_scope_counts = {value: 0 for value in sorted(GEOMETRY_SCOPE_STATUSES)}
    dimension_status_counts = {
        value: 0 for value in sorted(DIMENSION_EVIDENCE_STATUSES)
    }
    for row_number, row in enumerate(materialized, start=2):
        row_blockers: list[str] = []
        key = (str(row.get("source", "")), str(row.get("actor_id", "")))
        if key in seen:
            duplicate_count += 1
            row_blockers.append("DUPLICATE_ACTOR_IDENTITY")
        seen.add(key)
        if row.get("semantic_review_status") in status_counts:
            status_counts[row["semantic_review_status"]] += 1
        if row.get("semantic_identity_status") in identity_counts:
            identity_counts[row["semantic_identity_status"]] += 1
        if row.get("proxy_study_disposition") in proxy_counts:
            proxy_counts[row["proxy_study_disposition"]] += 1
        if row.get("semantic_role") in role_counts:
            role_counts[row["semantic_role"]] += 1
        if row.get("source_authority_status") in authority_counts:
            authority_counts[row["source_authority_status"]] += 1
        if row.get("geometry_scope_status") in geometry_scope_counts:
            geometry_scope_counts[row["geometry_scope_status"]] += 1
        if row.get("dimension_evidence_status") in dimension_status_counts:
            dimension_status_counts[row["dimension_evidence_status"]] += 1

        row_blockers.extend(validate_semantic_review_row(row))
        if row_blockers:
            blockers_by_row.append({"row": row_number, "blockers": row_blockers})
            for blocker in row_blockers:
                blocker_counts[blocker] = blocker_counts.get(blocker, 0) + 1
        elif row.get("semantic_review_status") == "REVIEWED_COMPLETE":
            valid_completed_count += 1
    return {
        "schema_version": 1,
        "status": (
            "SEMANTIC_REVIEW_REGISTER_AUDITED"
            if not blockers_by_row
            else "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS"
        ),
        "row_count": len(materialized),
        "unique_actor_identity_count": len(seen),
        "duplicate_actor_identity_count": duplicate_count,
        "source_asset_count": len({
            str(row.get("source", ""))
            for row in materialized
            if row.get("source")
        }),
        "review_status_counts": status_counts,
        "valid_reviewed_complete_count": valid_completed_count,
        "review_completion_percent": (
            round(100.0 * valid_completed_count / len(materialized), 2)
            if materialized
            else 0.0
        ),
        "semantic_identity_status_counts": identity_counts,
        "semantic_role_counts": role_counts,
        "source_authority_status_counts": authority_counts,
        "geometry_scope_status_counts": geometry_scope_counts,
        "dimension_evidence_status_counts": dimension_status_counts,
        "proxy_study_disposition_counts": proxy_counts,
        "source_evidence_reference_count": sum(
            bool(str(row.get("source_evidence_reference", "")).strip())
            for row in materialized
        ),
        "dimension_evidence_reference_count": sum(
            bool(str(row.get("dimension_evidence_reference", "")).strip())
            for row in materialized
        ),
        "valid_source_evidence_locator_count": sum(
            validate_evidence_reference(row.get("source_evidence_reference", ""))
            for row in materialized
            if str(row.get("source_evidence_reference", "")).strip()
        ),
        "valid_dimension_evidence_locator_count": sum(
            validate_evidence_reference(row.get("dimension_evidence_reference", ""))
            for row in materialized
            if str(row.get("dimension_evidence_reference", "")).strip()
        ),
        "invalid_evidence_reference_count": sum(
            bool(str(row.get(field, "")).strip())
            and not validate_evidence_reference(row.get(field, ""))
            for row in materialized
            for field in ("source_evidence_reference", "dimension_evidence_reference")
        ),
        "physical_boundary_confirmed_count": sum(
            row.get("geometry_scope_status") == "PHYSICAL_BOUNDARY_CONFIRMED"
            for row in materialized
        ),
        "blocker_counts": dict(sorted(blocker_counts.items())),
        "all_collision_qualification_false": bool(materialized) and all(
            _explicitly_false_csv(row.get("collision_qualified", ""))
            for row in materialized
        ),
        "all_mujoco_collision_disabled": bool(materialized) and all(
            _explicitly_false_csv(row.get("mujoco_collision_enabled", ""))
            for row in materialized
        ),
        "blocker_row_count": len(blockers_by_row),
        "blockers": blockers_by_row,
    }
