#!/usr/bin/env python3
"""Reconcile separate TR24x5 load/torque bases against the current V3 drive.

The audit translates each existing candidate torque case through the V3 2.35:1
lateral bevel architecture while preserving source provenance and exclusions.
It does not select a governing load case or authorize interface loads/FEA.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCES = {
    "assembly_v3": ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json",
    "mechanism_sizing": ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json",
    "mujoco_720_summary": ROOT / "simulation/results/tr24x5_front_design_load_720kg_v1/tr24x5_wedge_lift_physics_summary_v3.json",
    "motor_sizing_legacy_ratio": ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.json",
    "bevel_architecture_v2": ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v2/tr24x5_bevel_ratio_architectures_v2.json",
    "cross_shaft_screen_v1": ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json",
    "signed_loadshare_v4": ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v4/tr24x5_nu202_loadshare_bevel_loads_v4.json",
    "twin_screw_loadshare": ROOT / "simulation/results/tr24x5_twin_screw_loadshare_v1/tr24x5_twin_screw_loadshare_v1.json",
    "sync_drive_simulation": ROOT / "simulation/results/tr24x5_synchronized_drive_service_lock_v1/tr24x5_synchronized_drive_service_lock_v1.json",
}
DEFAULT_OUTPUT = ROOT / "simulation/results/tr24x5_v3_drive_load_basis_reconciliation_v1/tr24x5_v3_drive_load_basis_reconciliation_v1.json"


def read(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing required source: {path.relative_to(ROOT)}")
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def near(a: float, b: float, abs_tol: float = 1e-8) -> bool:
    return math.isclose(float(a), float(b), rel_tol=1e-8, abs_tol=abs_tol)


def build() -> dict[str, Any]:
    src = {name: read(path) for name, path in SOURCES.items()}
    assembly = src["assembly_v3"]
    mechanism = src["mechanism_sizing"]
    mujoco = src["mujoco_720_summary"]
    motor = src["motor_sizing_legacy_ratio"]
    bevel = src["bevel_architecture_v2"]
    cross = src["cross_shaft_screen_v1"]
    v4 = src["signed_loadshare_v4"]
    loadshare = src["twin_screw_loadshare"]
    sync = src["sync_drive_simulation"]

    drive = assembly["updated_drive_geometry"]
    ratio_v3 = float(drive["overall_motor_to_screw_ratio"])
    lateral_ratio = float(drive["lateral_reduction_teeth"][1]) / float(drive["lateral_reduction_teeth"][0])
    central_ratio = 1.0
    assumptions = bevel["assumptions"]
    eta_mesh = float(assumptions["per_bevel_mesh_efficiency_assumption"])
    eta_total = float(assumptions["combined_path_efficiency_assumption"])
    motor_speed = float(assumptions["motor_peak_speed_rpm_at_47_20"])
    screw_speed = float(assumptions["screw_peak_speed_rpm_at_8s"])
    nominal_motor_torque = float(motor["load_only_design_case"]["reference_500W_1500rpm_motor_nominal_torque_Nm"])

    arch = next(
        row for row in bevel["architectures"]
        if row["architecture_id"] == "reduction_at_two_lateral_outputs" and near(row["module_mm"], 1.5)
    )
    source_cases = {row["case_id"]: row for row in arch["load_cases"]}
    source_case_names = {row["case_id"]: row["name"] for row in bevel["load_cases"]}
    expected_ids = ["mujoco_420kg_sf2", "mujoco_720kg_sf2", "analytical_worst_arm", "mujoco_720kg_damping002_sf2"]
    if set(source_cases) != set(expected_ids):
        raise ValueError(f"Unexpected V3 gear architecture cases: {sorted(source_cases)}")

    # Cross-check source torque lineage against its originating sizing sources.
    legacy_pair_torque = float(mechanism["wedge_actuator"]["two_wedge_screw_torque_Nm"])
    analytic_pair_in_arch = float(source_cases["analytical_worst_arm"]["total_pair_output_torque_Nm"])
    if not near(legacy_pair_torque, analytic_pair_in_arch):
        raise ValueError("Analytical worst-arm pair torque no longer matches the mechanism sizing source")

    sim_results = mujoco["results"]
    sim_case = source_cases["mujoco_720kg_sf2"]
    expected_corner_mass = 1600.0 * 0.60 / 2.0 * 1.50
    combined_each = float(motor["load_only_design_case"]["combined_peak_torque_each_Nm"])
    sf = float(motor["load_only_design_case"]["service_factor"])
    sim_pair_from_components = 2.0 * combined_each * sf
    if not near(expected_corner_mass, float(mujoco["simulation"]["rigid_supported_corner_mass_kg"])):
        raise ValueError("MuJoCo corner mass no longer matches the stated 1600 kg / 60% / 1.5 basis")
    if not near(sim_pair_from_components, float(sim_case["total_pair_output_torque_Nm"]), abs_tol=0.0002):
        raise ValueError("720 kg MuJoCo torque no longer matches the inertia + thread + SF calculation")
    if not near(float(sim_results["peak_thread_friction_corrected_load_torque_each_Nm"]) + float(motor["kinematics"]["screw_inertia_torque_each_Nm"]), combined_each):
        raise ValueError("720 kg combined screw torque components no longer reconcile")

    v3_cases = []
    for case_id in expected_ids:
        case = source_cases[case_id]
        per_screw = float(case["per_screw_output_torque_Nm"])
        pair = float(case["total_pair_output_torque_Nm"])
        branch = float(case["crossshaft_torque_total_Nm"]) / 2.0
        centre_torque = float(case["crossshaft_torque_total_Nm"])
        motor_input = float(case["motor_input_torque_Nm_at_peak"])
        speed = float(case["motor_peak_speed_rpm_for_8s_trajectory"])
        power = float(case["motor_peak_power_W"])
        recomputed_branch = per_screw / (lateral_ratio * eta_mesh)
        recomputed_centre = 2.0 * recomputed_branch
        recomputed_motor = recomputed_centre / eta_mesh
        recomputed_speed = screw_speed * ratio_v3
        recomputed_power = recomputed_motor * speed * 2.0 * math.pi / 60.0
        if not near(branch, recomputed_branch, 1e-7):
            raise ValueError(f"V3 branch torque formula mismatch for {case_id}")
        if not near(centre_torque, recomputed_centre, 1e-7):
            raise ValueError(f"V3 central cross-shaft torque mismatch for {case_id}")
        if not near(motor_input, recomputed_motor, 1e-7):
            raise ValueError(f"V3 motor-input torque mismatch for {case_id}")
        if not near(speed, recomputed_speed, 1e-6):
            raise ValueError(f"V3 motor speed mismatch for {case_id}")
        if not near(power, recomputed_power, 0.02):
            raise ValueError(f"V3 motor power mismatch for {case_id}")

        if case_id == "mujoco_420kg_sf2":
            classification = "LOWER_NOMINAL_MUJOCO_ENVELOPE_SERVICE_FACTOR_2_ALREADY_INCLUDED"
            limitations = ["Not the 720 kg design-front sensitivity.", "Single rigid-corner simulation-derived load case."]
        elif case_id == "mujoco_720kg_sf2":
            classification = "720KG_RIGID_CORNER_MUJOCO_SENSITIVITY_SERVICE_FACTOR_2_ALREADY_INCLUDED"
            limitations = ["Based on 1600 kg vehicle, 60% front share and 1.5 dynamic factor to create one 720 kg rigid corner.", "Both screws were independently position-controlled at equal references in the source MuJoCo model; the common V3 shaft is not dynamically represented there."]
        elif case_id == "analytical_worst_arm":
            classification = "ANALYTICAL_WORST_ARM_ACTUATOR_ALLOWANCE_INCLUDED_NO_EXTRA_MOTOR_SERVICE_FACTOR"
            limitations = ["Uses the assumed 60% load imbalance on each arm and assumed wedge/thread friction.", "The 1.25 actuator allowance is already included in the source pair torque; no additional motor service factor is included."]
        else:
            classification = "UNCALIBRATED_DAMPING_SENSITIVITY_NOT_A_DESIGN_CASE"
            limitations = ["Uses the 0.02 N.m.s/rad MJCF screw damping value as an uncalibrated sensitivity.", "Service factor 2 is already included; do not use as a governing hardware load without damping measurement/calibration."]

        v3_cases.append({
            "case_id": case_id,
            "case_name": source_case_names[case_id],
            "classification": classification,
            "pair_screw_output_torque_Nm": pair,
            "per_screw_output_torque_Nm": per_screw,
            "cross_shaft_branch_torque_each_side_Nm": branch,
            "cross_shaft_central_input_torque_Nm": centre_torque,
            "motor_input_torque_at_peak_Nm": motor_input,
            "motor_peak_speed_rpm": speed,
            "motor_peak_power_W": power,
            "arithmetic_margin_vs_unverified_500W_1500rpm_nominal_torque_percent": round((nominal_motor_torque / motor_input - 1.0) * 100.0, 3),
            "limitations": limitations,
            "selection_status": "NOT_SELECTED_AS_GOVERNING_CASE",
        })

    motor_legacy_ratio = float(motor["load_only_design_case"]["reduction_ratio"])
    source_motor_speed = float(motor["kinematics"]["motor_peak_speed_rpm_at_2_to_1"])
    source_motor_torque = float(motor["load_only_design_case"]["motor_required_peak_torque_Nm_at_2_to_1"])
    current_case = next(row for row in v3_cases if row["case_id"] == "mujoco_720kg_sf2")

    # The earlier simple cross-shaft screen uses bevel architecture v1. The
    # load-share V4 solver uses v2's corrected mid-face pitch diameter method.
    cross_inputs = cross["source_inputs"]
    v4_inputs = v4["inputs"]
    v4_scenarios = v4.get("scenarios", [])
    v4_force_method = v4.get("method", {})
    sync_geom = sync["synchronization"]

    source_manifest = {
        name: {
            "path": str(path.relative_to(ROOT)),
            "sha256": sha256(path),
        }
        for name, path in SOURCES.items()
    }

    return {
        "schema": "tr24x5_v3_drive_load_basis_reconciliation_v1",
        "status": "TORQUE_CASES_RECONCILED_AS_SEPARATE_CANDIDATE_ENVELOPES_GOVERNING_CASE_NOT_SELECTED",
        "purpose": "Trace each inherited screw torque case through the current V3 2.35:1 drive and identify model/basis conflicts before constructing concurrent interface wrenches.",
        "units": {"torque": "N.m", "speed": "rpm", "power": "W", "force": "N", "mass": "kg"},
        "current_v3_drive": {
            "overall_motor_to_screw_ratio": ratio_v3,
            "lateral_bevel_pair_teeth": drive["lateral_reduction_teeth"],
            "lateral_reduction_ratio": lateral_ratio,
            "central_input_bevel_ratio": central_ratio,
            "per_mesh_efficiency_assumption": eta_mesh,
            "two_mesh_path_efficiency_assumption": eta_total,
            "cross_shaft_length_mm": drive["cross_shaft_length_mm"],
            "cross_shaft_support_stations_x_mm": drive["cross_shaft_support_stations_x_mm"],
            "screw_peak_speed_rpm": screw_speed,
            "motor_peak_speed_rpm": motor_speed,
            "motor_speed_excess_over_1500rpm_percent": round((motor_speed / 1500.0 - 1.0) * 100.0, 4),
            "torque_translation": {
                "one_lateral_branch_from_screw_output": "T_branch = T_screw / (2.35 * eta_mesh)",
                "cross_shaft_central_input": "T_cross_shaft = T_left_branch + T_right_branch; equal branches only for balanced torque share",
                "motor_input_through_central_1to1_mesh": "T_motor = T_cross_shaft / eta_mesh",
                "efficiency_identity": "eta_mesh^2 = eta_total = 0.85 (assumed)",
            },
        },
        "separate_candidate_torque_cases": v3_cases,
        "legacy_motor_sizing_comparison": {
            "source": str(SOURCES["motor_sizing_legacy_ratio"].relative_to(ROOT)),
            "source_reduction_ratio": motor_legacy_ratio,
            "source_motor_peak_speed_rpm": source_motor_speed,
            "source_motor_required_peak_torque_Nm_for_720kg_case": source_motor_torque,
            "current_v3_reduction_ratio": ratio_v3,
            "current_v3_720kg_motor_peak_speed_rpm": current_case["motor_peak_speed_rpm"],
            "current_v3_720kg_motor_input_torque_Nm": current_case["motor_input_torque_at_peak_Nm"],
            "same_mechanical_power_with_different_speed_torque_pair": near(
                float(current_case["motor_peak_power_W"]),
                float(motor["load_only_design_case"]["conservative_peak_motor_power_W"]),
                0.05,
            ),
            "nominal_motor_reference": {
                "power_W": 500.0,
                "speed_rpm": 1500.0,
                "nominal_torque_Nm": nominal_motor_torque,
                "supplier_and_torque_speed_curve_verified": False,
            },
            "decision": "The old 2:1 motor torque result must not be copied into the V3 2.35:1 architecture. The V3 translation reduces required motor torque but raises peak speed to 1504.893 rpm. No motor adequacy or selection is established without a supplier torque-speed curve, thermal/duty and braking checks.",
        },
        "force_model_provenance": {
            "legacy_v3_cross_shaft_screen": {
                "source": str(SOURCES["cross_shaft_screen_v1"].relative_to(ROOT)),
                "gear_architecture_input": cross_inputs["bevel_ratio_architecture_screen"],
                "geometry_status": "matches current V3 516.5 mm cross-shaft length and support stations",
                "method": cross["method"],
                "limitation": "This simplified screen takes gear-force magnitudes from bevel architecture V1 and aligns all transverse mesh resultants in one bending plane. Keep as historic first-pass screen, not the preferred signed-force source.",
            },
            "signed_loadshare_v4": {
                "source": str(SOURCES["signed_loadshare_v4"].relative_to(ROOT)),
                "source_status": v4["status"],
                "input_bevel_architecture": v4_inputs["mean_diameter_bevel_architecture_screen"]["path"],
                "scenario_count": len(v4_scenarios),
                "force_method": v4_force_method,
                "loadshare_source_status": loadshare["status"],
                "loadshare_case_count": len(loadshare["selected_gear_load_split_cases"]),
                "preferred_scope": "Current preliminary source for cross-shaft signed Y/Z support reaction scenarios, retaining separate sign and load-share alternatives.",
                "remaining_gaps": [
                    "The 12 per-case torque splits come from a reduced static eccentricity/thread-friction model; they are not measured load sharing.",
                    "Radial Y signs, central radial Y sign and motor drive sense remain enumerated; the toothless CAD does not select the real contact directions.",
                    "Central 7204 pair axial load is only bracketed as a pair total; axial distribution between the two rows is not established.",
                    "The beam support reactions are not housing-to-foot contact loads or six-component foot wrenches; the foot/housing force-transfer geometry and compliance remain unresolved.",
                ],
            },
        },
        "dynamic_architecture_consistency": {
            "720kg_mujoco_source": {
                "two_screws_position_controlled_with_equal_reference": mujoco["mechanism"]["two_screws_position_controlled_with_equal_reference"],
                "mechanically_coupled_by_common_shaft": mujoco["mechanism"]["mechanically_coupled_by_common_shaft"],
                "interpretation": "The torque source is a two-actuator equal-reference simulation, not a dynamically coupled 516.5 mm V3 shaft model.",
            },
            "separate_common_shaft_service_lock_simulation": {
                "architecture": sync_geom["architecture"],
                "shaft_length_mm": sync_geom["shaft_length_mm"],
                "v3_cross_shaft_length_mm": drive["cross_shaft_length_mm"],
                "limitations": sync_geom["limitations"],
                "interpretation": "This validates only a simplified ideal kinematic coupling/service-lock concept. Its 290 mm rigid shaft and ideal 1:1 constraints do not reproduce the present V3 516.5 mm shaft, flexible shaft, 20/47 side bevels, or real tooth contact.",
            },
        },
        "decision_gate": {
            "governing_torque_case_selected": False,
            "service_factor_policy_approved": False,
            "vehicle_mass_and_axle_share_verified": False,
            "dynamic_and_arm_imbalance_basis_verified": False,
            "thread_and_wedge_friction_measured_or_qualified": False,
            "common_shaft_drive_model_reconciled_to_v3": False,
            "supplier_motor_torque_speed_and_braking_verified": False,
            "cross_shaft_force_signs_selected_from_actual_gear_contact": False,
            "central_7204_axial_row_load_distribution_defined": False,
            "six_component_bearing_foot_wrenches_available": False,
            "connection_dimensioning_authorized": False,
            "local_plate_fea_authorized": False,
            "decision": "DO_NOT_MIX_THE_CANDIDATE_CASES_OR_PROMOTE_THEM_TO_APPROVED_DESIGN_LOADS",
        },
        "next_required_engineering_inputs": [
            "Approve one vehicle/corner design basis: mass, axle share, dynamic factor, support-arm load distribution and lift operating state.",
            "Resolve whether the analytical 1.25 actuator allowance or the MuJoCo service factor 2.0 is the intended design policy; avoid double-counting either.",
            "Measure or substantiate thread friction, wedge/guide resistance, screw inertia, common-shaft torsional compliance and transmission losses.",
            "Model or test the current V3 516.5 mm common-shaft architecture with its 1:1 centre input and two 20/47 output stages.",
            "Obtain the actual motor/reducer supplier torque-speed curve, rated/peak duty, thermal limits, braking and control limits at 1504.893 rpm peak requirement.",
            "Select a physical V4 force-sign/load-share scenario from final bevel tooth hand, contact side, rotation direction and measured/approved screw torque sharing.",
            "Resolve load transfer through all bearing housings and the two-row central bearing foot, including axial row split and force-line offsets to each mounting-foot reference point.",
        ],
        "source_manifest": source_manifest,
        "limitations": [
            "This audit reconciles and translates existing candidate torques only; it is not a new physical simulation or load measurement.",
            "The 500 W / 1500 rpm motor is only a reference point without a verified supplier datasheet or torque-speed curve.",
            "All load cases retain the assumptions and limitations of their source files.",
            "No concurrent force/moment set at a foundation-plate interface is produced.",
            "No bearing, connection, plate strength, fabrication, or vehicle-lifting release is authorized.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "v3_ratio": result["current_v3_drive"]["overall_motor_to_screw_ratio"],
        "v3_peak_speed_rpm": result["current_v3_drive"]["motor_peak_speed_rpm"],
        "candidate_cases": len(result["separate_candidate_torque_cases"]),
        "v4_signed_scenarios": result["force_model_provenance"]["signed_loadshare_v4"]["scenario_count"],
        "governing_case_selected": result["decision_gate"]["governing_torque_case_selected"],
        "fea_authorized": result["decision_gate"]["local_plate_fea_authorized"],
        "output": str(args.output),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
