"""Regression tests for the consolidated Mecanum traction-drive authority register."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_traction_drive_interface_authority_v1.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_traction_drive_interface_authority_v1_validation.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _interfaces(report: dict) -> dict:
    return {row["id"]: row for row in report["interfaces"]}


def test_register_preserves_all_ten_traction_interfaces() -> None:
    report = _load(REPORT)
    interfaces = _interfaces(report)
    assert report["status"] == "TRACTION_DRIVE_INTERFACES_INCOMPLETE_NO_PHYSICAL_AUTHORITY"
    assert len(interfaces) == 10
    assert report["summary"]["interfaces_fully_closed_and_physically_authoritative"] == 0


def test_all_legacy_drive_references_are_accounted_for() -> None:
    report = _load(REPORT)
    summary = report["summary"]
    assert summary["legacy_references_mapped"] == 40
    assert summary["legacy_mapping_passed_pairs"] == 40
    assert summary["legacy_mapping_failed_pairs"] == 0
    assert summary["generic_open_envelopes"] == 16


def test_annular_saddle_and_62_22_housing_are_sibling_candidates() -> None:
    report = _load(REPORT)
    branches = {row["id"]: row for row in report["candidate_branch_lineage"]}
    saddle = branches["annular_saddle_branch"]
    housing = branches["bearing_housing_branch"]
    assert saddle["parent"] == housing["parent"] == "paired_support_seed"
    assert saddle["scene_sha256"] != housing["scene_sha256"]
    assert "sibling" in saddle["relationship"]
    assert report["summary"]["candidate_branches_proven_integrated_into_one_released_assembly"] == 0


def test_shaft_hub_and_hub_monoblock_torque_paths_remain_open() -> None:
    interfaces = _interfaces(_load(REPORT))
    shaft_hub = interfaces["output_shaft_to_hub_torque"]
    hub_monoblock = interfaces["hub_to_wheel_monoblock_torque"]
    assert shaft_hub["status"] == "OPEN_NO_TORQUE_COUPLING"
    assert shaft_hub["measured"]["nominal_axial_overlap_mm"] >= 8.0
    assert shaft_hub["measured"]["nominal_radial_clearance_mm"] > 0.09
    assert hub_monoblock["measured"]["radial_gap_mm"] > 0.5
    assert hub_monoblock["measured"]["axial_gap_mm"] > 0.3


def test_bearing_and_both_race_retention_remain_unselected() -> None:
    interfaces = _interfaces(_load(REPORT))
    bearing = interfaces["bearing_selection_and_fits"]
    outer = interfaces["outer_race_axial_retention"]
    inner = interfaces["inner_race_axial_retention"]
    assert bearing["measured"]["bearing_selected"] is False
    assert outer["measured"]["fastener_selected"] is False
    assert outer["measured"]["remaining_outboard_gap_after_plate_mm"] < 0.5
    assert inner["measured"]["margin_after_probe_at_min_corridor_mm"] < 0.04


def test_extension_screen_does_not_hide_open_proxy_ambiguity() -> None:
    interface = _interfaces(_load(REPORT))["outboard_shaft_extension"]
    measured = interface["measured"]
    assert measured["closed_mesh_checks"] == 72
    assert measured["closed_mesh_positive_intersections"] == 0
    assert measured["legacy_open_proxy_positive_intersections"] == 4
    assert measured["extension_selected"] is False


def test_project_release_gates_remain_blocked() -> None:
    gates = _load(REPORT)["release_gates"]
    assert gates["ROB-02"] == "BLOCKED"
    assert gates["MOB-01"] == "BLOCKED"
    assert all(value is False for key, value in gates.items() if key not in {"ROB-02", "MOB-01"})


def test_independent_reopen_validation_passes_every_check() -> None:
    validation = _load(VALIDATION)
    assert validation["status"] == "INDEPENDENT_INTERFACE_REGISTER_VALIDATION_PASSED"
    assert validation["summary"]["checks"] == validation["summary"]["passed"]
    assert validation["summary"]["failed"] == 0
