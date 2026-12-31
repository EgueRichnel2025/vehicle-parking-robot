#!/usr/bin/env python3
"""Recheck physical-source readiness evidence and sparse-checkout coverage."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_physical_source_readiness_v1.json"
REGISTER = ROOT / "docs/mechanical/registers/mechanical-input-evidence-register-v1.csv"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_mecanum_physical_source_readiness_v1_validation.json"
EXPECTED_IDS = {"CFG-003", "MET-001", "MET-002", "MET-003", "MET-004", "LOAD-002", "LOAD-004", "DRV-001", "DRV-002", "DRV-003", "JNT-001"}
EXTENSIONS = {
    "neutral_or_native_supplier_cad": {".step", ".stp", ".iges", ".igs", ".sldprt", ".sldasm", ".f3d", ".f3z", ".ipt", ".iam", ".x_t", ".x_b"},
    "technical_drawings_and_datasheets": {".pdf"},
    "supplier_spreadsheets": {".xlsx", ".xls"},
    "derived_mesh_exports": {".stl", ".obj"},
    "blender_scenes": {".blend"},
}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def git_scope() -> dict[str, Any]:
    sparse = subprocess.run(["git", "config", "--bool", "core.sparseCheckout"], cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip() == "true"
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    flags = subprocess.run(["git", "ls-files", "-t", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    total = sum(bool(x) for x in tracked.split(b"\0"))
    skipped = sum(x.startswith(b"S ") for x in flags.split(b"\0") if x)
    visible = total - skipped
    return {"sparse_checkout_enabled": sparse, "tracked_file_count": total, "skip_worktree_file_count": skipped, "visible_tracked_file_count": visible, "visible_tracked_fraction": round(visible / total, 6) if total else 0.0}


def visible_asset_counts() -> dict[str, int]:
    excluded = {".git", ".venv", "venv", "__pycache__", ".pytest_cache"}
    paths = [p for p in ROOT.rglob("*") if p.is_file() and not any(part in excluded for part in p.parts)]
    return {name: sum(p.suffix.lower() in suffixes for p in paths) for name, suffixes in EXTENSIONS.items()}


def validate() -> dict[str, Any]:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    checks: list[dict[str, Any]] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    rows = {row["id"]: row for row in report["source_evidence"]}
    add("required_evidence_ids_complete", set(rows) == EXPECTED_IDS, f"{len(rows)} required records")
    add("all_required_sources_unaccepted", all(row["readiness"] == "MISSING" and row["register_status"] == "MISSING" for row in rows.values()), "source evidence remains unaccepted")
    add("no_source_values_invented", all(row["observed_value"] is None and row["source_reference"] is None and row["source_sha256"] is None for row in rows.values()), "no observations or source files are fabricated")
    add("input_register_hash_matches", digest(REGISTER) == report["input_register"]["sha256"], "mechanical input evidence register SHA-256")

    scope = git_scope()
    add("sparse_checkout_state_matches", scope["sparse_checkout_enabled"] == report["working_tree_scope"]["sparse_checkout_enabled"], str(scope))
    add("sparse_checkout_is_partial", not scope["sparse_checkout_enabled"] or (scope["skip_worktree_file_count"] > 0 and report["working_tree_scope"]["visible_tracked_fraction"] < 1.0), "sparse checkout leaves some tracked paths outside the visible workspace")
    add("sparse_limit_is_disclosed", not scope["sparse_checkout_enabled"] or ("skip-worktree" in report["working_tree_scope"]["scope"] and any("sparse checkout" in text.lower() and "not scanned" in text.lower() for text in report["limitations"])), "inventory is scoped to visible paths only")

    counts = visible_asset_counts()
    add("asset_counts_recomputed", counts == report["asset_counts"], str(counts))
    add("no_authoritative_supplier_cad_visible", counts["neutral_or_native_supplier_cad"] == 0, "no neutral/native supplier CAD in visible workspace")
    add("no_datasheet_pdfs_visible", counts["technical_drawings_and_datasheets"] == 0, "no technical drawing/datasheet PDF in visible workspace")
    add("no_supplier_spreadsheets_visible", counts["supplier_spreadsheets"] == 0, "no supplier spreadsheet in visible workspace")

    gates = report["release_gates"]
    add("physical_authority_still_false", gates["physical_source_authority"] is False, "no physical geometry authority asserted")
    add("ROB02_remains_blocked", gates["ROB-02"] == "BLOCKED", gates["ROB-02"])
    add("MOB01_remains_blocked", gates["MOB-01"] == "BLOCKED", gates["MOB-01"])
    for key, value in gates.items():
        if key not in {"ROB-02", "MOB-01"}:
            add(f"gate_not_promoted:{key}", value is False, f"{key}={value}")

    failures = [item for item in checks if not item["passed"]]
    return {
        "schema_version": 1,
        "audit": "compact_v2_mecanum_physical_source_readiness_v1_validation",
        "status": "PHYSICAL_SOURCE_READINESS_VALIDATION_PASSED" if not failures else "PHYSICAL_SOURCE_READINESS_VALIDATION_FAILED",
        "report_path": REPORT.relative_to(ROOT).as_posix(),
        "report_sha256": digest(REPORT),
        "summary": {"checks": len(checks), "passed": len(checks) - len(failures), "failed": len(failures)},
        "checks": checks,
        "decisions": {"physical_source_authority": False, "ROB-02": "BLOCKED", "MOB-01": "BLOCKED", "structural_release": False, "manufacturing_release": False, "loaded_operation": False},
    }


def main() -> None:
    result = validate()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "summary": result["summary"], "output": OUTPUT.relative_to(ROOT).as_posix()}, ensure_ascii=False))
    if result["status"] != "PHYSICAL_SOURCE_READINESS_VALIDATION_PASSED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
