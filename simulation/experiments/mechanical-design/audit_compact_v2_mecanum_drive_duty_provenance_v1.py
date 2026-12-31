#!/usr/bin/env python3
"""Reconcile Mecanum motor-duty simulation inputs with unrelated lift motor sizing."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import subprocess
from pathlib import Path
from collections import Counter
from pathlib import PurePosixPath
from typing import Any

SOURCES = {
    "hardware_runtime": "simulation/results/hardware_runtime_closed_loop_v1.json",
    "mecanum_motor_duty": "simulation/results/mecanum_motor_duty_v1.csv",
    "lift_motor_sizing": "simulation/results/motor_gearbox_sizing_v1.json",
    "lift_motor_design_loads": "simulation/results/motor_gearbox_design_load_sizing_v1.json",
    "lift_motor_sizing_document": "docs/mechanical/motor-gearbox-sizing-v1.md",
}
EXPECTED_CASES = {
    "nominal_full_closed_loop_mission",
    "lock_feedback_loss_during_transport",
    "rear_link_loss_during_transport",
    "stale_height_during_transport",
    "rear_drive_rejection_during_transport",
    "emergency_stop_during_transport",
}
EXPECTED_RATIOS = [6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0]
EXPECTED_EFFICIENCIES = [0.75, 0.85, 0.92]
EXPECTED_WHEELS = {
    f"{platform}_platform_W{index}"
    for platform in ("front", "rear")
    for index in range(1, 5)
}
OUTPUT = Path("cad/reports/robot/compact_v2_mecanum_drive_duty_provenance_v1.json")

SOURCE_NATIVE_CAD_EXTENSIONS = {
    ".step", ".stp", ".iges", ".igs", ".sldprt", ".sldasm", ".f3d", ".f3z",
    ".ipt", ".iam", ".x_t", ".x_b",
}


def git_bytes(*args: str) -> bytes:
    return subprocess.run(
        ["git", *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    ).stdout


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_blob(revision: str, path: str) -> bytes:
    # Read the checked-out file; CI uses a full checkout, while local audit paths
    # are explicitly materialized from the same committed Git blobs.
    from pathlib import Path
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Required source is not materialized in the working tree: {path}")
    return file_path.read_bytes()


def tree_inventory(revision: str) -> dict[str, Any]:
    # git ls-files enumerates the complete tracked path index, including
    # skip-worktree paths in sparse checkouts, without lazy-fetching blob/tree data.
    raw = git_bytes("ls-files", "-z")
    paths = [item.decode("utf-8", errors="surrogateescape") for item in raw.split(b"\0") if item]
    extension_counts = Counter(PurePosixPath(path).suffix.lower() for path in paths)
    pdf_paths = sorted(path for path in paths if path.lower().endswith(".pdf"))
    native_cad_paths = sorted(
        path for path in paths if PurePosixPath(path).suffix.lower() in SOURCE_NATIVE_CAD_EXTENSIONS
    )
    supplier_sheet_paths = sorted(
        path for path in paths if PurePosixPath(path).suffix.lower() in {".xlsx", ".xls"}
    )
    return {
        "revision": revision,
        "tracked_blob_count": len(paths),
        "extension_counts": {
            ext: extension_counts[ext]
            for ext in sorted(extension_counts)
            if ext in SOURCE_NATIVE_CAD_EXTENSIONS | {".blend", ".stl", ".obj", ".pdf", ".xlsx", ".xls"}
        },
        "neutral_or_native_supplier_cad_count": len(native_cad_paths),
        "neutral_or_native_supplier_cad_paths": native_cad_paths,
        "technical_pdf_count": len(pdf_paths),
        "technical_pdf_paths": pdf_paths,
        "supplier_spreadsheet_count": len(supplier_sheet_paths),
        "supplier_spreadsheet_paths": supplier_sheet_paths,
        "blender_scene_count": extension_counts[".blend"],
        "derived_mesh_export_count": extension_counts[".stl"] + extension_counts[".obj"],
    }


def load_sources(revision: str) -> dict[str, bytes]:
    return {key: read_blob(revision, path) for key, path in SOURCES.items()}


def summarize_duty(csv_bytes: bytes) -> dict[str, Any]:
    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8"))))
    if not rows:
        raise ValueError("Mecanum motor duty CSV is empty")

    cases = sorted({row["case"] for row in rows})
    ratios = sorted({float(row["reduction_ratio"]) for row in rows})
    efficiencies = sorted({float(row["gearbox_efficiency"]) for row in rows})
    wheels = sorted({row["wheel_name"] for row in rows})
    if set(cases) != EXPECTED_CASES:
        raise ValueError(f"Unexpected Mecanum duty cases: {cases}")
    if ratios != EXPECTED_RATIOS or efficiencies != EXPECTED_EFFICIENCIES or set(wheels) != EXPECTED_WHEELS:
        raise ValueError("Mecanum motor-duty parameter grid differs from the documented 6x8x3x8 study")
    expected_rows = len(cases) * len(ratios) * len(efficiencies) * len(wheels)
    if len(rows) != expected_rows:
        raise ValueError(f"Expected {expected_rows} duty records, received {len(rows)}")

    scenario_summaries = []
    for case in cases:
        group = [row for row in rows if row["case"] == case]
        sample_counts = sorted({int(row["sample_count"]) for row in group})
        durations = sorted({round(float(row["duration_s"]), 9) for row in group})
        maxima = {
            "peak_motor_torque": max(group, key=lambda row: float(row["peak_motor_torque_nm"])),
            "peak_motor_speed": max(group, key=lambda row: float(row["peak_motor_speed_rpm"])),
            "peak_motor_power": max(group, key=lambda row: float(row["peak_motor_mechanical_power_w"])),
        }
        scenario_summaries.append({
            "case": case,
            "records": len(group),
            "sample_counts_across_all_parameter_variants": sample_counts,
            "duration_s_across_all_parameter_variants": durations,
            "maximum_peak_motor_torque_nm": float(maxima["peak_motor_torque"]["peak_motor_torque_nm"]),
            "torque_limiting_ratio": float(maxima["peak_motor_torque"]["reduction_ratio"]),
            "torque_limiting_efficiency": float(maxima["peak_motor_torque"]["gearbox_efficiency"]),
            "torque_limiting_wheel": maxima["peak_motor_torque"]["wheel_name"],
            "maximum_peak_motor_speed_rpm": float(maxima["peak_motor_speed"]["peak_motor_speed_rpm"]),
            "speed_limiting_ratio": float(maxima["peak_motor_speed"]["reduction_ratio"]),
            "speed_limiting_efficiency": float(maxima["peak_motor_speed"]["gearbox_efficiency"]),
            "speed_limiting_wheel": maxima["peak_motor_speed"]["wheel_name"],
            "maximum_peak_motor_mechanical_power_w": float(maxima["peak_motor_power"]["peak_motor_mechanical_power_w"]),
            "power_limiting_efficiency": float(maxima["peak_motor_power"]["gearbox_efficiency"]),
            "power_limiting_wheel": maxima["peak_motor_power"]["wheel_name"],
        })

    nominal_ratio_sweep = []
    for ratio in ratios:
        for efficiency in efficiencies:
            group = [
                row for row in rows
                if row["case"] == "nominal_full_closed_loop_mission"
                and float(row["reduction_ratio"]) == ratio
                and float(row["gearbox_efficiency"]) == efficiency
            ]
            nominal_ratio_sweep.append({
                "ratio": ratio,
                "efficiency": efficiency,
                "max_peak_motor_torque_nm": max(float(row["peak_motor_torque_nm"]) for row in group),
                "max_peak_motor_speed_rpm": max(float(row["peak_motor_speed_rpm"]) for row in group),
                "max_peak_motor_mechanical_power_w": max(float(row["peak_motor_mechanical_power_w"]) for row in group),
                "rms_motor_torque_max_nm": max(float(row["rms_motor_torque_nm"]) for row in group),
            })

    return {
        "record_count": len(rows),
        "case_count": len(cases),
        "cases": cases,
        "reduction_ratios": ratios,
        "gearbox_efficiencies": efficiencies,
        "wheel_count": len(wheels),
        "wheels": wheels,
        "records_per_case": len(rows) // len(cases),
        "grid_complete": True,
        "case_summaries": scenario_summaries,
        "nominal_mission_ratio_efficiency_sweep": nominal_ratio_sweep,
        "interpretation": "Per-wheel motor-side values are ideal ratio/efficiency conversions of simulated wheel demand; they are not component ratings or a qualified duty cycle.",
    }


def build_report() -> dict[str, Any]:
    revision = git_bytes("rev-parse", "HEAD").decode().strip()
    blobs = load_sources("HEAD")
    parsed = {
        key: json.loads(data.decode("utf-8"))
        for key, data in blobs.items()
        if key not in {"mecanum_motor_duty", "lift_motor_sizing_document"}
    }
    hardware = parsed["hardware_runtime"]
    lift_sizing = parsed["lift_motor_sizing"]
    lift_loads = parsed["lift_motor_design_loads"]
    lift_doc = blobs["lift_motor_sizing_document"].decode("utf-8")
    duty = summarize_duty(blobs["mecanum_motor_duty"])
    tree = tree_inventory("HEAD")

    load_model = hardware["load_and_traction_model"]
    runtime_scenarios = []
    for summary in hardware["summaries"]:
        runtime_scenarios.append({
            "case": summary["case"],
            "passed": summary["passed"],
            "runtime_status": summary["runtime_status"],
            "mission_phase": summary["mission_phase"],
            "max_wheel_output_torque_nm": summary["max_wheel_output_torque_nm"],
            "wheel_output_torque_limit_configured": summary["wheel_output_torque_limit_configured"],
            "drive_motor_limits_configured": summary["drive_motor_limits_configured"],
            "physical_hardware_validation": summary["physical_hardware_validation"],
        })

    lift_architecture = lift_sizing["provisional_architecture"]
    lift_source_identity = {
        "document_title": lift_doc.splitlines()[1].lstrip("# ").strip(),
        "source_model": lift_sizing["source_model"],
        "provisional_status": lift_architecture["status"],
        "candidate_motor_class": lift_architecture["candidate_motor_class"],
        "candidate_reduction_ratio": lift_architecture["candidate_reduction_ratio"],
        "candidate_reducer_output": lift_architecture["candidate_reducer_output"],
        "design_load_status": lift_loads["status"],
        "design_load_basis_source_model": lift_loads.get("source_model", "not exposed"),
    }
    lift_is_tr24x5 = "TR24" in lift_source_identity["document_title"] and "tr24x5" in lift_source_identity["source_model"].lower()
    if not lift_is_tr24x5:
        raise ValueError("Lift motor sizing provenance no longer identifies the TR24x5 screw-lift model")

    sources = []
    for key, path in SOURCES.items():
        sources.append({
            "id": key,
            "path": path,
            "sha256": sha256(blobs[key]),
            "size_bytes": len(blobs[key]),
            "scope": "tracked Git index path; independent of sparse-checkout working-tree visibility",
        })

    return {
        "schema_version": 1,
        "audit": "compact_v2_mecanum_drive_duty_provenance_v1",
        "status": "MECANUM_DRIVE_DUTY_SIMULATION_ONLY_LIFT_MOTOR_TARGET_NOT_TRANSFERABLE",
        "git_revision": revision,
        "purpose": "Separate Mecanum traction duty estimates from the unrelated TR24x5 screw-lift motor-sizing target and reconcile all source limitations.",
        "source_artifacts": sources,
        "complete_tracked_path_inventory": tree,
        "mecanum_duty_dataset": duty,
        "closed_loop_runtime": {
            "model": hardware["model"],
            "scenario_count": hardware["scenario_count"],
            "passed_scenarios": hardware["passed_scenarios"],
            "all_passed": hardware["all_passed"],
            "mass_kg_assumption": load_model["mass_kg"],
            "mass_status": load_model["mass_status"],
            "front_static_share_assumption": load_model["front_static_share_assumption"],
            "cg_height_m_assumption": load_model["cg_height_m_assumption"],
            "wheel_radius_m_assumption": load_model["wheel_radius_m_assumption"],
            "effective_mu_longitudinal": load_model["effective_mu_longitudinal"],
            "effective_mu_lateral": load_model["effective_mu_lateral"],
            "friction_coefficients_status": load_model["friction_coefficients_status"],
            "yaw_moment_demand_nm": load_model["yaw_moment_demand_nm"],
            "yaw_moment_status": load_model["yaw_moment_status"],
            "wheel_output_torque_description": load_model["wheel_output_torque"],
            "drive_envelope_sensitivity": load_model["drive_envelope_sensitivity"],
            "scenario_results": runtime_scenarios,
            "limitations": hardware["limitations"],
        },
        "non_transferable_lift_motor_sizing": lift_source_identity,
        "key_findings": [
            "The 500 W / 1500 rpm / 2:1 servo-class statement belongs to a two-screw TR24x5 lift module, not to Mecanum traction wheels.",
            "Mecanum duty CSV contains six software scenarios, eight assumed reduction ratios, three assumed gearbox efficiencies and eight wheel motors per combination.",
            "All six runtime scenarios passed in a deterministic fake-HAL planar Mecanum plant; this is not physical motor, gearbox, contact or braking validation.",
            "Mecanum drive motor limits and a wheel-output torque limit are both unconfigured; no rated motor torque-speed curve is present.",
            "The duty results omit motor current, bus voltage, thermal duty, gearbox ratings, rotor/gearbox inertia, regenerative braking and physical contact loads.",
            "The Mecanum rolling-radius input is conditional: current side-plate rims protrude 2.8 mm beyond the roller tread envelope, so effective ground contact is not established.",
        ],
        "release_gates": {
            "DRV-001": "MISSING",
            "DRV-002": "MISSING",
            "DRV-003": "MISSING",
            "motor_or_gearbox_selected_for_mecanum": False,
            "Mecanum_reduction_ratio_selected": False,
            "Mecanum_motor_voltage_current_thermal_limits_defined": False,
            "physical_roller_ground_contact_validated": False,
            "wheel_output_torque_limit_configured": False,
            "motor_torque_speed_curve_validated": False,
            "braking_and_regenerative_behavior_validated": False,
            "physical_hardware_validation": False,
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
        },
        "recommended_next_steps": [
            "Keep the Mecanum motor-duty table as simulation-demand evidence only; do not transfer the TR24x5 500 W / 2:1 target.",
            "Resolve roller-tread versus side-plate ground contact and validate the effective rolling radius.",
            "Obtain measured/approved wheel and vehicle loads, yaw inertia, acceleration/braking/fault load cases, and a validated contact/traction model.",
            "Only then convert wheel output demand to a motor-side duty cycle using a selected architecture and verified motor/gearbox loss models.",
            "Collect actual motor/controller/gearbox datasheets and verify continuous, peak, stall, voltage, current, thermal, speed and brake constraints.",
        ],
        "limitations": [
            "This report is a reconciliation of existing source artifacts, not a new physical drive test or component selection.",
            "The Mecanum duty CSV values inherit the deterministic fake-HAL runtime, idealized allocation, fixed slip and provisional load/contact assumptions documented in the runtime report.",
            "Short fault-injection duty windows are not a substitute for continuous/intermittent thermal duty-cycle qualification.",
            "The complete Git tree is enumerated via git objects, so this file inventory is not limited by sparse checkout; it still only inventories files committed to the audited revision.",
            "No motor, gearbox, reduction ratio, efficiency, brake, rolling radius, torque limit, component rating or physical load is approved by this audit.",
        ],
    }


def main() -> None:
    report = build_report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "git_revision": report["git_revision"],
        "tracked_blobs": report["complete_tracked_path_inventory"]["tracked_blob_count"],
        "mecanum_duty_rows": report["mecanum_duty_dataset"]["record_count"],
        "runtime_scenarios": report["closed_loop_runtime"]["scenario_count"],
        "lift_motor_target_is_tr24x5": True,
        "output": OUTPUT.as_posix(),
    }))


if __name__ == "__main__":
    main()
