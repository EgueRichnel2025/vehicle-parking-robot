#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build or validate the human semantic-review register for glTF scene actors."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from simulation.experiments.scenes.cad_gltf_semantic_review_register_v1 import (
    BASE_REQUIRED_FIELDS,
    SEMANTIC_REVIEW_DEFAULTS,
    SEMANTIC_REVIEW_FIELDS,
    audit_semantic_review_register,
)

DEFAULT_INPUT = ROOT / (
    "simulation/results/cad_gltf_topology_review_gate_v1/"
    "cad_gltf_semantic_review_queue_v1.csv"
)
DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_semantic_review_register_v1"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_queue_sha256(
    headers: list[str],
    rows: list[dict[str, str]],
) -> str:
    """Hash queue content independent of CSV row and column ordering."""
    fields = sorted(headers)
    canonical_rows = [
        {field: row.get(field, "") for field in fields}
        for row in rows
    ]
    canonical_rows.sort(
        key=lambda row: (
            row.get("source", ""),
            row.get("actor_id", ""),
            json.dumps(row, sort_keys=True, ensure_ascii=False),
        )
    )
    payload = json.dumps(
        {"fields": fields, "rows": canonical_rows},
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"CSV has no header: {path}")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError(f"CSV contains duplicate column names: {path}")
        rows = list(reader)
        malformed_rows = [
            index
            for index, row in enumerate(rows, start=2)
            if None in row or any(value is None for value in row.values())
        ]
        if malformed_rows:
            raise ValueError(
                f"CSV contains rows with a column-count mismatch: {malformed_rows[:10]}"
            )
        return list(reader.fieldnames), rows


def _check_source_queue(headers: list[str], rows: list[dict[str, str]]) -> None:
    missing = sorted(set(BASE_REQUIRED_FIELDS) - set(headers))
    if missing:
        raise ValueError(f"Semantic review source queue misses required columns: {missing}")
    missing_rows = [
        index
        for index, row in enumerate(rows, start=2)
        if any(row.get(field) in (None, "") for field in BASE_REQUIRED_FIELDS)
    ]
    if missing_rows:
        raise ValueError(
            "Semantic review source queue has incomplete base rows: "
            f"{missing_rows[:10]}"
        )
    for index, row in enumerate(rows, start=2):
        if row["review_disposition"] != "ADVANCE_TO_SEMANTIC_REVIEW_ONLY":
            raise ValueError(f"Unexpected review disposition at CSV row {index}")
        if row["topology_gate_pass"].strip().lower() not in {"true", "1", "yes"}:
            raise ValueError(f"Topology gate is not passed at CSV row {index}")
        if row["collision_qualified"].strip().lower() not in {"false", "0", "no"}:
            raise ValueError(f"Collision flag is not safely false at CSV row {index}")
        if row["mujoco_collision_enabled"].strip().lower() not in {"false", "0", "no"}:
            raise ValueError(f"MuJoCo collision flag is not safely false at CSV row {index}")


def build_semantic_review_register(
    input_queue: Path = DEFAULT_INPUT,
    output_dir: Path | None = DEFAULT_OUTPUT,
    *,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Create an unreviewed CSV register; never assigns semantic classifications."""
    input_queue = Path(input_queue).resolve()
    if not input_queue.is_file():
        raise FileNotFoundError(input_queue)
    input_hash = sha256(input_queue)
    headers, source_rows = read_csv(input_queue)
    _check_source_queue(headers, source_rows)
    input_canonical_hash = canonical_queue_sha256(headers, source_rows)
    seen: set[tuple[str, str]] = set()
    rows: list[dict[str, str]] = []
    for index, source_row in enumerate(source_rows, start=2):
        key = (source_row["source"], source_row["actor_id"])
        if key in seen:
            raise ValueError(
                "Duplicate actor identity in semantic-review queue "
                f"at row {index}: {key}"
            )
        seen.add(key)
        row = dict(source_row)
        for field, default in SEMANTIC_REVIEW_DEFAULTS.items():
            row[field] = default
        rows.append(row)

    audit = audit_semantic_review_register(rows)
    reconciliation = reconcile_semantic_review_register(
        list(headers) + SEMANTIC_REVIEW_FIELDS,
        rows,
        source_queue=input_queue,
        expected_source_queue_canonical_sha256=input_canonical_hash,
    )
    if reconciliation["status"] != "SOURCE_QUEUE_RECONCILIATION_PASSED":
        raise RuntimeError(
            "Generated semantic review register does not match its source queue: "
            f"{reconciliation}"
        )
    if audit["status"] != "SEMANTIC_REVIEW_REGISTER_AUDITED":
        raise RuntimeError(
            "Generated semantic review register failed audit: "
            f"{audit['blockers'][:5]}"
        )
    if audit["row_count"] != len(source_rows):
        raise RuntimeError("Semantic review register row count changed during generation")
    if audit["review_status_counts"]["NOT_REVIEWED"] != len(rows):
        raise RuntimeError("New register must start with every actor NOT_REVIEWED")
    if sha256(input_queue) != input_hash:
        raise RuntimeError("Source queue changed while generating semantic-review register")

    summary: dict[str, Any] = {
        "schema_version": 1,
        "status": "UNREVIEWED_SEMANTIC_REVIEW_REGISTER_CREATED",
        "input_queue": (
            input_queue.relative_to(ROOT).as_posix()
            if input_queue.is_relative_to(ROOT)
            else str(input_queue)
        ),
        "input_queue_sha256": input_hash,
        "input_queue_canonical_sha256": input_canonical_hash,
        "actor_count": len(rows),
        "unique_actor_identity_count": audit["unique_actor_identity_count"],
        "source_queue_reconciliation": reconciliation,
        "source_queue_reconciliation_status": reconciliation["status"],
        "source_queue_reconciliation_blocker_count": 0,
        "review_status_counts": audit["review_status_counts"],
        "valid_reviewed_complete_count": audit["valid_reviewed_complete_count"],
        "review_completion_percent": audit["review_completion_percent"],
        "semantic_identity_status_counts": audit["semantic_identity_status_counts"],
        "semantic_role_counts": audit["semantic_role_counts"],
        "source_authority_status_counts": audit["source_authority_status_counts"],
        "geometry_scope_status_counts": audit["geometry_scope_status_counts"],
        "dimension_evidence_status_counts": audit["dimension_evidence_status_counts"],
        "proxy_study_disposition_counts": audit["proxy_study_disposition_counts"],
        "source_evidence_reference_count": audit["source_evidence_reference_count"],
        "dimension_evidence_reference_count": audit["dimension_evidence_reference_count"],
        "valid_source_evidence_locator_count": audit["valid_source_evidence_locator_count"],
        "valid_dimension_evidence_locator_count": audit["valid_dimension_evidence_locator_count"],
        "invalid_evidence_reference_count": audit["invalid_evidence_reference_count"],
        "physical_boundary_confirmed_count": audit["physical_boundary_confirmed_count"],
        "all_rows_initially_unreviewed": True,
        "all_semantic_fields_initialized_conservatively": True,
        "no_semantic_identity_or_role_inferred": True,
        "collision_qualified_actor_count": 0,
        "mujoco_collision_enabled_actor_count": 0,
        "safety_invariants": [
            (
                "Names, node paths and mesh labels are identifiers only; "
                "they do not establish semantic identity or physical authority."
            ),
            "The register is a human-review worksheet. Empty evidence references are not evidence.",
            (
                "ELIGIBLE_FOR_SEPARATE_PROXY_STUDY is not collision qualification, "
                "a collision proxy, or permission to enable MuJoCo contacts."
            ),
            (
                "Proxy-study eligibility requires reviewed semantic identity, a primary "
                "source and revision, a confirmed physical boundary, relevant interaction, "
                "and primary dimension evidence."
            ),
            (
                "No mass, material, tolerance, vehicle dimension, contact parameter "
                "or installed physical part is inferred."
            ),
        ],
    }
    if output_dir is not None:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        register_path = output_dir / "cad_gltf_semantic_review_register_v1.csv"
        summary_path = output_dir / "cad_gltf_semantic_review_register_v1.json"
        if register_path.exists() and not overwrite:
            raise FileExistsError(
                f"Refusing to overwrite an existing semantic-review register: {register_path}. "
                "Validate and edit the existing register, or pass --force-recreate "
                "only to discard it intentionally."
            )
        output_headers = list(headers) + SEMANTIC_REVIEW_FIELDS
        with register_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=output_headers, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        summary["register_csv_path"] = (
            register_path.relative_to(ROOT).as_posix()
            if register_path.is_relative_to(ROOT)
            else str(register_path)
        )
        summary["register_csv_sha256"] = sha256(register_path)
        summary["summary_json_path"] = (
            summary_path.relative_to(ROOT).as_posix()
            if summary_path.is_relative_to(ROOT)
            else str(summary_path)
        )
        summary_path.write_text(
            json.dumps(summary, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return summary


def reconcile_semantic_review_register(
    register_headers: list[str],
    register_rows: list[dict[str, str]],
    source_queue: Path = DEFAULT_INPUT,
    expected_source_queue_canonical_sha256: str | None = None,
) -> dict[str, Any]:
    """Compare register data with the topology queue and its recorded baseline digest."""
    source_queue = Path(source_queue).resolve()
    if not source_queue.is_file():
        raise FileNotFoundError(source_queue)

    source_headers, source_rows = read_csv(source_queue)
    _check_source_queue(source_headers, source_rows)
    current_canonical_hash = canonical_queue_sha256(source_headers, source_rows)
    baseline_digest_matches = (
        None
        if expected_source_queue_canonical_sha256 is None
        else current_canonical_hash == expected_source_queue_canonical_sha256
    )

    missing_columns = sorted(set(source_headers) - set(register_headers))
    source_by_identity: dict[tuple[str, str], dict[str, str]] = {}
    source_duplicates: list[tuple[str, str]] = []
    for row in source_rows:
        identity = (row["source"], row["actor_id"])
        if identity in source_by_identity:
            source_duplicates.append(identity)
        else:
            source_by_identity[identity] = row

    register_by_identity: dict[tuple[str, str], dict[str, str]] = {}
    register_duplicates: list[tuple[str, str]] = []
    for row in register_rows:
        identity = (str(row.get("source", "")), str(row.get("actor_id", "")))
        if identity in register_by_identity:
            register_duplicates.append(identity)
        else:
            register_by_identity[identity] = row

    source_identities = set(source_by_identity)
    register_identities = set(register_by_identity)
    missing_identities = sorted(source_identities - register_identities)
    unexpected_identities = sorted(register_identities - source_identities)

    field_mismatches: list[dict[str, Any]] = []
    for identity in sorted(source_identities & register_identities):
        source_row = source_by_identity[identity]
        register_row = register_by_identity[identity]
        changed_fields = [
            field
            for field in source_headers
            if field in register_row and register_row[field] != source_row[field]
        ]
        if changed_fields:
            field_mismatches.append(
                {
                    "source": identity[0],
                    "actor_id": identity[1],
                    "changed_fields": changed_fields,
                }
            )

    source_path = (
        source_queue.relative_to(ROOT).as_posix()
        if source_queue.is_relative_to(ROOT)
        else str(source_queue)
    )
    matched_count = len(source_identities & register_identities)
    status = (
        "SOURCE_QUEUE_RECONCILIATION_PASSED"
        if not (
            missing_columns
            or source_duplicates
            or register_duplicates
            or missing_identities
            or unexpected_identities
            or field_mismatches
            or baseline_digest_matches is False
        )
        else "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT"
    )
    return {
        "schema_version": 1,
        "status": status,
        "source_queue_path": source_path,
        "source_queue_sha256": sha256(source_queue),
        "source_queue_canonical_sha256": current_canonical_hash,
        "baseline_source_queue_canonical_sha256": (
            expected_source_queue_canonical_sha256
        ),
        "baseline_metadata_status": (
            "NOT_PROVIDED"
            if expected_source_queue_canonical_sha256 is None
            else "PRESENT"
        ),
        "baseline_digest_matches": baseline_digest_matches,
        "source_queue_actor_count": len(source_rows),
        "register_actor_count": len(register_rows),
        "matched_identity_count": matched_count,
        "missing_register_identity_count": len(missing_identities),
        "unexpected_register_identity_count": len(unexpected_identities),
        "duplicate_source_identity_count": len(source_duplicates),
        "duplicate_register_identity_count": len(register_duplicates),
        "missing_source_column_count": len(missing_columns),
        "immutable_field_mismatch_row_count": len(field_mismatches),
        "immutable_field_mismatch_field_count": sum(
            len(item["changed_fields"]) for item in field_mismatches
        ),
        "missing_register_identities": [
            {"source": source, "actor_id": actor_id}
            for source, actor_id in missing_identities[:100]
        ],
        "unexpected_register_identities": [
            {"source": source, "actor_id": actor_id}
            for source, actor_id in unexpected_identities[:100]
        ],
        "duplicate_source_identities": [
            {"source": source, "actor_id": actor_id}
            for source, actor_id in source_duplicates[:100]
        ],
        "duplicate_register_identities": [
            {"source": source, "actor_id": actor_id}
            for source, actor_id in register_duplicates[:100]
        ],
        "missing_source_columns": missing_columns,
        "immutable_field_mismatches": field_mismatches[:100],
        "all_register_rows_match_source_queue": status
        == "SOURCE_QUEUE_RECONCILIATION_PASSED",
    }


def validate_semantic_review_register_file(
    path: Path,
    source_queue: Path = DEFAULT_INPUT,
) -> dict[str, Any]:
    """Audit a reviewer-edited register and bind it to its original topology queue."""
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    headers, rows = read_csv(path)
    required = set(BASE_REQUIRED_FIELDS) | set(SEMANTIC_REVIEW_FIELDS)
    missing = sorted(required - set(headers))
    if missing:
        raise ValueError(f"Register misses required columns: {missing}")
    result = audit_semantic_review_register(rows)
    summary_path = path.with_name("cad_gltf_semantic_review_register_v1.json")
    baseline_hash: str | None = None
    baseline_metadata_status = "MISSING"
    if summary_path.is_file():
        try:
            baseline_summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            baseline_metadata_status = "INVALID"
        else:
            candidate = baseline_summary.get("input_queue_canonical_sha256")
            if (
                isinstance(candidate, str)
                and len(candidate) == 64
                and all(character in "0123456789abcdef" for character in candidate)
            ):
                baseline_hash = candidate
                baseline_metadata_status = "PRESENT"
            else:
                baseline_metadata_status = "MISSING_OR_INVALID_DIGEST"

    reconciliation = reconcile_semantic_review_register(
        headers,
        rows,
        source_queue=source_queue,
        expected_source_queue_canonical_sha256=baseline_hash,
    )
    reconciliation["baseline_metadata_status"] = baseline_metadata_status
    if baseline_hash is None:
        reconciliation["status"] = "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT"
        reconciliation["baseline_digest_matches"] = False
        reconciliation["baseline_metadata_status"] = baseline_metadata_status
        reconciliation["all_register_rows_match_source_queue"] = False

    result["source_queue_reconciliation"] = reconciliation
    result["source_queue_reconciliation_status"] = reconciliation["status"]
    reconciliation_blockers = {
        "SOURCE_QUEUE_MISSING_REGISTER_IDENTITIES": (
            reconciliation["missing_register_identity_count"]
        ),
        "SOURCE_QUEUE_UNEXPECTED_REGISTER_IDENTITIES": (
            reconciliation["unexpected_register_identity_count"]
        ),
        "SOURCE_QUEUE_DUPLICATE_SOURCE_IDENTITIES": (
            reconciliation["duplicate_source_identity_count"]
        ),
        "SOURCE_QUEUE_DUPLICATE_REGISTER_IDENTITIES": (
            reconciliation["duplicate_register_identity_count"]
        ),
        "SOURCE_QUEUE_MISSING_IMMUTABLE_COLUMNS": (
            reconciliation["missing_source_column_count"]
        ),
        "SOURCE_QUEUE_IMMUTABLE_FIELD_MISMATCH_ROWS": (
            reconciliation["immutable_field_mismatch_row_count"]
        ),
        "SOURCE_QUEUE_BASELINE_DIGEST_MISMATCH": int(
            reconciliation.get("baseline_digest_matches") is False
        ),
    }
    result["source_queue_reconciliation_blocker_count"] = sum(
        reconciliation_blockers.values()
    )
    result["blocker_counts"].update({
        key: count
        for key, count in reconciliation_blockers.items()
        if count
    })
    if reconciliation["status"] != "SOURCE_QUEUE_RECONCILIATION_PASSED":
        result["status"] = "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS"
    result["register_csv_path"] = (
        path.relative_to(ROOT).as_posix()
        if path.is_relative_to(ROOT)
        else str(path)
    )
    result["register_csv_sha256"] = sha256(path)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-queue", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--validate-register", type=Path)
    parser.add_argument(
        "--source-queue",
        type=Path,
        default=DEFAULT_INPUT,
        help="Authoritative topology review queue used to reconcile immutable actor fields.",
    )
    parser.add_argument("--audit-output", type=Path)
    parser.add_argument(
        "--force-recreate", action="store_true",
        help="Explicitly replace an existing register and discard its human annotations.",
    )
    args = parser.parse_args()
    if args.validate_register:
        result = validate_semantic_review_register_file(
            args.validate_register, source_queue=args.source_queue
        )
        if args.audit_output:
            args.audit_output.parent.mkdir(parents=True, exist_ok=True)
            args.audit_output.write_text(
                json.dumps(result, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
    else:
        result = build_semantic_review_register(
            args.input_queue, args.output_dir, overwrite=args.force_recreate
        )
    print(json.dumps(result, indent=2))
    if result.get("status") == "SEMANTIC_REVIEW_REGISTER_HAS_BLOCKERS":
        raise SystemExit(2)
    if result.get("source_queue_reconciliation_status") == "SOURCE_QUEUE_RECONCILIATION_HAS_DRIFT":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
