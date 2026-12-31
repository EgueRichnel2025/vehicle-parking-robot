#!/usr/bin/env python3
"""Independently reopen and verify the consolidated Mecanum interface register."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_traction_drive_interface_authority_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_traction_drive_interface_authority_v1_validation.json"
EXPECTED_INTERFACES = {
    "gearbox_to_output_shaft",
    "output_shaft_to_hub_torque",
    "hub_to_wheel_monoblock_torque",
    "output_shaft_radial_support_to_chassis",
    "bearing_selection_and_fits",
    "outer_race_axial_retention",
    "inner_race_axial_retention",
    "shaft_end_access",
    "outboard_shaft_extension",
    "physical_geometry_and_load_authority",
}
EXPECTED_SOURCES = {
    "physical_load_path", "output_hub_coupling", "legacy_proxy_mapping", "paired_support",
    "annular_saddle", "bearing_housing", "outer_race_retention", "inner_race_retention",
    "shaft_end_access", "outboard_extension",
}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def validate() -> dict[str, Any]:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    checks: list[dict[str, Any]] = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    source_rows = {row["id"]: row for row in report["evidence_sources"]}
    check("source_set_complete", set(source_rows) == EXPECTED_SOURCES, f"{len(source_rows)} evidence sources")
    for source_id, row in source_rows.items():
        path = ROOT / row["report_path"]
        exists = path.is_file()
        actual_hash = digest(path) if exists else None
        check(f"source_hash:{source_id}", exists and actual_hash == row["report_sha256"], f"exists={exists}; hash_match={actual_hash == row['report_sha256'] if exists else False}")
        source = json.loads(path.read_text(encoding="utf-8")) if exists else {}
        before = row.get("audited_scene_sha256_before")
        after = row.get("audited_scene_sha256_after")
        scene_unchanged = row.get("audited_scene_unchanged")
        check(f"read_only_scene:{source_id}", scene_unchanged is not False and (before is None or after is None or before == after), f"reported_unchanged={scene_unchanged}; before_after_equal={before == after if before and after else 'not-exposed'}")
        check(f"upstream_status:{source_id}", source.get("status", "STATUS_NOT_EXPOSED") == row["upstream_status"], row["upstream_status"])

    interface_rows = {row["id"]: row for row in report["interfaces"]}
    check("interface_set_complete", set(interface_rows) == EXPECTED_INTERFACES, f"{len(interface_rows)} interfaces")
    check("no_interface_claimed_physically_closed", report["summary"]["interfaces_fully_closed_and_physically_authoritative"] == 0, "all interfaces remain study-only or open")
    check("legacy_40_of_40_mapped", report["summary"]["legacy_references_mapped"] == 40 and report["summary"]["legacy_mapping_passed_pairs"] == 40 and report["summary"]["legacy_mapping_failed_pairs"] == 0, "40 references; 40 passed pairs; 0 failed pairs")
    check("sixteen_generic_open_envelopes_preserved", report["summary"]["generic_open_envelopes"] == 16, "8 gearbox and 8 controller generic envelopes")

    branches = {row["id"]: row for row in report["candidate_branch_lineage"]}
    saddle = branches["annular_saddle_branch"]
    housing = branches["bearing_housing_branch"]
    check("candidate_branches_share_paired_support_parent", saddle["parent"] == "paired_support_seed" and housing["parent"] == "paired_support_seed", "both candidate branches derive from the paired-support study scene")
    check("candidate_branches_not_identically_composed", saddle["scene_sha256"] != housing["scene_sha256"] and report["summary"]["candidate_branches_proven_integrated_into_one_released_assembly"] == 0, "annular saddle and 62/22 bearing housing remain sibling candidates")

    gates = report["release_gates"]
    check("ROB02_blocked", gates["ROB-02"] == "BLOCKED", gates["ROB-02"])
    check("MOB01_blocked", gates["MOB-01"] == "BLOCKED", gates["MOB-01"])
    check("physical_authority_not_asserted", gates["physical_source_authority"] is False, "physical source authority remains unestablished")
    for key, value in gates.items():
        if key not in {"ROB-02", "MOB-01"}:
            check(f"release_gate_closed:{key}", value is False, f"{key}={value}")

    check("shaft_hub_gap_preserved", interface_rows["output_shaft_to_hub_torque"]["measured"]["nominal_radial_clearance_mm"] > 0.09, "nominal radial clearance is not a torque coupling")
    check("hub_monoblock_gap_preserved", interface_rows["hub_to_wheel_monoblock_torque"]["measured"]["radial_gap_mm"] > 0.5 and interface_rows["hub_to_wheel_monoblock_torque"]["measured"]["axial_gap_mm"] > 0.3, "radial and axial gaps remain")
    check("outer_race_access_gap_remains_small", interface_rows["outer_race_axial_retention"]["measured"]["remaining_outboard_gap_after_plate_mm"] < 0.5, "remaining outboard gap is below 0.5 mm")
    check("inner_race_corridor_is_not_promoted_to_fit", interface_rows["inner_race_axial_retention"]["measured"]["margin_after_probe_at_min_corridor_mm"] < 0.04, "1.6 mm diagnostic probe leaves less than 0.04 mm nominal AABB margin")
    check("extension_open_proxy_ambiguity_retained", interface_rows["outboard_shaft_extension"]["measured"]["closed_mesh_positive_intersections"] == 0 and interface_rows["outboard_shaft_extension"]["measured"]["legacy_open_proxy_positive_intersections"] == 4, "closed-neighbour clearance and four open-proxy diagnostics remain distinct")

    failures = [row for row in checks if not row["passed"]]
    return {
        "schema_version": 1,
        "audit": "compact_v2_mecanum_traction_drive_interface_authority_v1_validation",
        "status": "INDEPENDENT_INTERFACE_REGISTER_VALIDATION_PASSED" if not failures else "INDEPENDENT_INTERFACE_REGISTER_VALIDATION_FAILED",
        "report_path": str(REPORT.relative_to(ROOT)),
        "report_sha256": digest(REPORT),
        "summary": {"checks": len(checks), "passed": len(checks) - len(failures), "failed": len(failures)},
        "checks": checks,
        "decisions": {"ROB-02": "BLOCKED", "MOB-01": "BLOCKED", "physical_release": False, "manufacturing_release": False, "loaded_operation": False},
    }


def main() -> None:
    result = validate()
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "summary": result["summary"], "output": str(OUTPUT.relative_to(ROOT))}, ensure_ascii=False))
    if result["status"] != "INDEPENDENT_INTERFACE_REGISTER_VALIDATION_PASSED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
