#!/usr/bin/env python3
"""Independently validate Mecanum duty provenance and non-transferable lift sizing."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_drive_duty_provenance_v1.json"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_mecanum_drive_duty_provenance_v1_validation.json"
SOURCE_PATHS = {
    "hardware_runtime": "simulation/results/hardware_runtime_closed_loop_v1.json",
    "mecanum_motor_duty": "simulation/results/mecanum_motor_duty_v1.csv",
    "lift_motor_sizing": "simulation/results/motor_gearbox_sizing_v1.json",
    "lift_motor_design_loads": "simulation/results/motor_gearbox_design_load_sizing_v1.json",
    "lift_motor_sizing_document": "docs/mechanical/motor-gearbox-sizing-v1.md",
}
EXPECTED_CASES = {
    "nominal_full_closed_loop_mission", "lock_feedback_loss_during_transport",
    "rear_link_loss_during_transport", "stale_height_during_transport",
    "rear_drive_rejection_during_transport", "emergency_stop_during_transport",
}
EXPECTED_RATIOS = {6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0}
EXPECTED_EFFICIENCIES = {0.75, 0.85, 0.92}
EXPECTED_WHEELS = {f"{p}_platform_W{i}" for p in ("front", "rear") for i in range(1, 5)}
NATIVE_CAD = {".step", ".stp", ".iges", ".igs", ".sldprt", ".sldasm", ".f3d", ".f3z", ".ipt", ".iam", ".x_t", ".x_b"}


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_paths() -> list[str]:
    raw = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout
    return [item.decode("utf-8", errors="surrogateescape") for item in raw.split(b"\0") if item]


def validate() -> dict[str, Any]:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    checks: list[dict[str, Any]] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    source_rows = {item["id"]: item for item in report["source_artifacts"]}
    add("source_artifact_set_complete", set(source_rows) == set(SOURCE_PATHS), str(sorted(source_rows)))
    blobs = {}
    for key, relative in SOURCE_PATHS.items():
        path = ROOT / relative
        exists = path.is_file()
        data = path.read_bytes() if exists else b""
        blobs[key] = data
        row = source_rows.get(key, {})
        add(f"source_present:{key}", exists, relative)
        add(f"source_sha256:{key}", exists and hashlib.sha256(data).hexdigest() == row.get("sha256"), relative)
        add(f"source_size:{key}", exists and len(data) == row.get("size_bytes"), relative)

    duty_rows = list(csv.DictReader(io.StringIO(blobs["mecanum_motor_duty"].decode("utf-8"))))
    cases = {row["case"] for row in duty_rows}
    ratios = {float(row["reduction_ratio"]) for row in duty_rows}
    efficiencies = {float(row["gearbox_efficiency"]) for row in duty_rows}
    wheels = {row["wheel_name"] for row in duty_rows}
    add("duty_row_count_1152", len(duty_rows) == 1152, f"rows={len(duty_rows)}")
    add("six_runtime_cases", cases == EXPECTED_CASES, f"cases={sorted(cases)}")
    add("eight_reduction_sensitivities", ratios == EXPECTED_RATIOS, f"ratios={sorted(ratios)}")
    add("three_efficiency_sensitivities", efficiencies == EXPECTED_EFFICIENCIES, f"efficiencies={sorted(efficiencies)}")
    add("eight_wheel_channels", wheels == EXPECTED_WHEELS, f"wheels={len(wheels)}")
    add("complete_6x8x3x8_grid", len(duty_rows) == len(cases) * len(ratios) * len(efficiencies) * len(wheels), "six cases × eight ratios × three efficiencies × eight wheels")

    hw = json.loads(blobs["hardware_runtime"].decode("utf-8"))
    load = hw["load_and_traction_model"]
    add("runtime_model_is_fake_hal", "fake_hal" in hw["model"], hw["model"])
    add("runtime_six_of_six_passed", hw["scenario_count"] == 6 and hw["passed_scenarios"] == 6 and hw["all_passed"] is True, f"{hw['passed_scenarios']}/{hw['scenario_count']}")
    add("no_motor_torque_limits_configured", load["drive_envelope_sensitivity"]["motor_limits_configured"] is False, "motor-side limits are disabled")
    add("no_wheel_torque_limit_configured", all(not s["wheel_output_torque_limit_configured"] for s in hw["summaries"]), "wheel output torque limit is not configured")
    add("no_physical_hardware_validation", all(not s["physical_hardware_validation"] for s in hw["summaries"]), "all runtime scenarios remain simulated")
    add("zero_yaw_moment_basis_disclosed", load["yaw_moment_demand_nm"] == 0.0 and "not available" in load["yaw_moment_status"], load["yaw_moment_status"])
    add("conditional_roller_contact_basis_disclosed", "protrudes 2.8 mm" in load["wheel_output_torque"], load["wheel_output_torque"])
    add("fixed_friction_inputs_disclosed", load["effective_mu_longitudinal"] == 0.55 and load["effective_mu_lateral"] == 0.35 and "not measured" in load["friction_coefficients_status"], load["friction_coefficients_status"])

    lift = json.loads(blobs["lift_motor_sizing"].decode("utf-8"))
    lift_loads = json.loads(blobs["lift_motor_design_loads"].decode("utf-8"))
    lift_doc = blobs["lift_motor_sizing_document"].decode("utf-8")
    title = lift_doc.splitlines()[1].lstrip("# ").strip()
    architecture = lift["provisional_architecture"]
    add("lift_source_is_TR24x5", "TR24" in title and "tr24x5" in lift["source_model"].lower(), f"{title} / {lift['source_model']}")
    add("500W_target_is_provisional_lift_only", "500 W" in architecture["candidate_motor_class"] and "not a selected" in architecture["status"], architecture["status"])
    add("lift_ratio_is_2_to_1_not_mecanum", architecture["candidate_reduction_ratio"] == "2:1" and "TR24" in title, architecture["candidate_reduction_ratio"])
    add("lift_design_report_is_preliminary", "NO_COMMERCIAL_MOTOR_SELECTED" in lift_loads["status"], lift_loads["status"])

    tracked = git_paths()
    suffixes = [PurePosixPath(p).suffix.lower() for p in tracked]
    pdfs = sorted(p for p in tracked if p.lower().endswith(".pdf"))
    add("complete_tracked_path_inventory_count_gt_3000", report["complete_tracked_path_inventory"]["tracked_blob_count"] > 3000, str(report["complete_tracked_path_inventory"]["tracked_blob_count"]))
    add("native_supplier_CAD_absent_in_committed_tree", sum(s in NATIVE_CAD for s in suffixes) == 0, "no neutral/native CAD file extensions")
    add("only_committed_pdf_is_NHTSA_report", pdfs == ["assets/references/underbody_photos/nhtsa_2021_elantra_sel_fuel_system_test_report.pdf"], str(pdfs))
    add("no_supplier_spreadsheets_in_committed_tree", not any(s in {".xlsx", ".xls"} for s in suffixes), "no XLS/XLSX files")
    add("blender_scene_count_matches", suffixes.count(".blend") == report["complete_tracked_path_inventory"]["blender_scene_count"], f"blend={suffixes.count('.blend')}")
    add("mesh_export_count_matches", suffixes.count(".stl") + suffixes.count(".obj") == report["complete_tracked_path_inventory"]["derived_mesh_export_count"], f"mesh={suffixes.count('.stl') + suffixes.count('.obj')}")

    gates = report["release_gates"]
    for key in ("DRV-001", "DRV-002", "DRV-003"):
        add(f"{key}_remains_missing", gates[key] == "MISSING", gates[key])
    add("ROB02_blocked", gates["ROB-02"] == "BLOCKED", gates["ROB-02"])
    add("MOB01_blocked", gates["MOB-01"] == "BLOCKED", gates["MOB-01"])
    for key, value in gates.items():
        if key not in {"ROB-02", "MOB-01", "DRV-001", "DRV-002", "DRV-003"}:
            add(f"gate_not_promoted:{key}", value is False, f"{key}={value}")

    failures = [row for row in checks if not row["passed"]]
    return {
        "schema_version": 1,
        "audit": "compact_v2_mecanum_drive_duty_provenance_v1_validation",
        "status": "MECANUM_DRIVE_DUTY_PROVENANCE_VALIDATION_PASSED" if not failures else "MECANUM_DRIVE_DUTY_PROVENANCE_VALIDATION_FAILED",
        "report_sha256": file_sha(REPORT),
        "summary": {"checks": len(checks), "passed": len(checks) - len(failures), "failed": len(failures)},
        "checks": checks,
        "decisions": {"DRV-001": "MISSING", "DRV-002": "MISSING", "DRV-003": "MISSING", "ROB-02": "BLOCKED", "MOB-01": "BLOCKED", "motor_selection": False, "physical_release": False, "manufacturing_release": False, "loaded_operation": False},
    }


def main() -> None:
    result = validate()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "summary": result["summary"], "output": OUTPUT.relative_to(ROOT).as_posix()}, ensure_ascii=False))
    if result["status"] != "MECANUM_DRIVE_DUTY_PROVENANCE_VALIDATION_PASSED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
