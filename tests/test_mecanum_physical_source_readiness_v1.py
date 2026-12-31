"""Regression tests for the Mecanum physical-source readiness gate."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_physical_source_readiness_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_physical_source_readiness_v1_validation.json"
EXPECTED_IDS = {
    "CFG-003", "MET-001", "MET-002", "MET-003", "MET-004", "LOAD-002",
    "LOAD-004", "DRV-001", "DRV-002", "DRV-003", "JNT-001",
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_source_readiness_does_not_claim_physical_authority() -> None:
    report = _load(REPORT)
    assert report["status"] == "PHYSICAL_SOURCE_READINESS_NOT_MET"
    assert report["summary"]["physical_source_authority_established"] is False
    assert report["release_gates"]["physical_source_authority"] is False


def test_all_required_mechanical_evidence_records_are_present_and_missing() -> None:
    report = _load(REPORT)
    rows = {row["id"]: row for row in report["source_evidence"]}
    assert set(rows) == EXPECTED_IDS
    assert report["summary"]["required_evidence_records"] == 11
    assert report["summary"]["accepted_evidence_records"] == 0
    assert set(report["summary"]["missing_evidence_ids"]) == EXPECTED_IDS
    assert all(row["readiness"] == "MISSING" for row in rows.values())


def test_no_physical_values_or_provenance_are_fabricated() -> None:
    report = _load(REPORT)
    for row in report["source_evidence"]:
        assert row["observed_value"] is None
        assert row["source_reference"] is None
        assert row["source_sha256"] is None
        assert row["reviewed_by"] is None
        assert row["reviewed_at"] is None


def test_asset_scan_is_explicitly_limited_to_partial_sparse_checkout() -> None:
    report = _load(REPORT)
    scope = report["working_tree_scope"]
    assert scope["sparse_checkout_enabled"] is True
    assert scope["skip_worktree_file_count"] > 0
    assert 0 < scope["visible_tracked_fraction"] < 1
    assert "skip-worktree" in scope["scope"]
    assert report["asset_counts"]["neutral_or_native_supplier_cad"] == 0
    assert report["asset_counts"]["technical_drawings_and_datasheets"] == 0
    assert report["asset_counts"]["supplier_spreadsheets"] == 0
    assert report["asset_counts"]["derived_mesh_exports"] == 11
    assert report["asset_counts"]["blender_scenes"] == 137


def test_mesh_and_blender_assets_are_not_mistaken_for_authoritative_sources() -> None:
    report = _load(REPORT)
    assert "do not establish supplier provenance" in report["repository_asset_inventory"]["derived_mesh_exports"]["interpretation"].lower()
    assert "study/presentation" in report["repository_asset_inventory"]["blender_scenes"]["interpretation"].lower()


def test_all_required_design_release_gates_remain_closed() -> None:
    gates = _load(REPORT)["release_gates"]
    assert gates["ROB-02"] == "BLOCKED"
    assert gates["MOB-01"] == "BLOCKED"
    assert all(value is False for key, value in gates.items() if key not in {"ROB-02", "MOB-01"})


def test_independent_validation_passes() -> None:
    validation = _load(VALIDATION)
    assert validation["status"] == "PHYSICAL_SOURCE_READINESS_VALIDATION_PASSED"
    assert validation["summary"]["checks"] == validation["summary"]["passed"] == 22
    assert validation["summary"]["failed"] == 0
