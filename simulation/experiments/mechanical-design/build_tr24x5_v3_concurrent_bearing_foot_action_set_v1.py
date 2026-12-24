#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble concurrent partial actions for all nine V3 bearing feet.

Joins cross-shaft V2 and screw/motor V1 actions by the exact V4 scenario ID,
then expands the central bevel axial-sign alternative. The four module
standoffs are deliberately left unpopulated: the plate load path is unknown.
"""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CROSS_PATH = ROOT / "simulation/results/tr24x5_v3_crossshaft_foot_equivalent_actions_v2/tr24x5_v3_crossshaft_foot_equivalent_actions_v2.json"
SCREW_MOTOR_PATH = ROOT / "simulation/results/tr24x5_v3_screw_motor_foot_equivalent_actions_v1/tr24x5_v3_screw_motor_foot_equivalent_actions_v1.json"
JOINT_PATH = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
OUT = ROOT / "simulation/results/tr24x5_v3_concurrent_bearing_foot_action_set_v1"


def vector(force: dict, mapping: dict[str, str] | None = None) -> dict:
    mapping = mapping or {"Fx": "Fx", "Fy": "Fy", "Fz": "Fz"}
    return {axis: force.get(key) for axis, key in mapping.items()}


def moment_vector(moment: dict) -> dict:
    return {"Mx": moment.get("Mx"), "My": moment.get("My"), "Mz": moment.get("Mz")}


def radial_magnitude(force: dict, radial_axes: tuple[str, str]) -> float:
    vals = [force.get(a) for a in radial_axes]
    if any(v is None for v in vals):
        return float("nan")
    return math.hypot(float(vals[0]), float(vals[1]))


def build() -> tuple[dict, list[dict]]:
    cross = json.loads(CROSS_PATH.read_text())
    sm = json.loads(SCREW_MOTOR_PATH.read_text())
    joint = json.loads(JOINT_PATH.read_text())
    if cross["base_v4_scenario_count"] != 384 or cross["scenario_count"] != 768:
        raise ValueError("Unexpected cross-shaft V4 scenario expansion")
    if sm["scenario_count"] != 384 or sm["motor_input_central_axial_alternative_count"] != 768:
        raise ValueError("Unexpected screw/motor V4 scenario count")
    sm_map = {row["source_scenario_id"]: row for row in sm["cases"]}
    if len(sm_map) != 384:
        raise ValueError("Screw/motor source scenario IDs are not unique")
    expected_ids = {row["interface_id"] for row in joint["bearing_foot_joints"]}
    if len(expected_ids) != 9:
        raise ValueError(f"Expected nine bearing feet in joint register, got {len(expected_ids)}")

    scenarios, csv_rows = [], []
    for crow in cross["cases"]:
        base_id = crow["base_v4_scenario_id"]
        source = sm_map.get(base_id)
        if source is None:
            raise ValueError(f"No matching screw/motor scenario for V4 scenario {base_id}")
        axial_sign = int(crow["central_gear_axial_sign"])
        if str(axial_sign) not in source["motor_input"]["central_axial_sign_alternatives"]:
            raise ValueError(f"Motor axial alternative missing for {base_id}, sign {axial_sign}")
        motor = source["motor_input"]["central_axial_sign_alternatives"][str(axial_sign)]
        foot_actions: dict[str, dict] = {}
        cross_map = {
            "cross_shaft_left_nu204": crow["cross_shaft_feet"]["left_NU204"],
            "cross_shaft_central_7204_db_o": crow["cross_shaft_feet"]["central_7204_DB_O"],
            "cross_shaft_right_nu204": crow["cross_shaft_feet"]["right_NU204"],
        }
        for iid, entry in cross_map.items():
            force = entry.get("force_on_foot_N", entry.get("force_on_common_foot_N"))
            moment = entry.get("moment_about_foot_Nm", entry.get("moment_about_common_foot_Nm"))
            foot_actions[iid] = {
                "foot_reference_module_xyz_mm": entry["foot_reference_module_xyz_mm"],
                "force_on_foot_N": vector(force),
                "moment_about_foot_Nm": moment_vector(moment),
                "additional_axial_actions": [],
                "source_action_status": entry.get("axial_load_status", "PARTIAL_RADIAL_ACTION"),
                "moment_scope": entry.get("moment_scope", "NOT_REPORTED"),
            }
        for side in ("left", "right"):
            screw = source["screws"][side]
            for kind in ("fixed_7204_common_foot", "floating_nu204_foot"):
                entry = screw[kind]
                iid = entry["interface_id"]
                force = entry.get("force_on_common_foot_N", entry.get("force_on_foot_N"))
                moment = entry.get("moment_about_common_foot_Nm", entry.get("moment_about_foot_Nm"))
                extras = []
                if kind == "fixed_7204_common_foot":
                    extras = [
                        {"axis": "Y", "value_N": entry["gear_mesh_axial_force_on_screw_axis_Y_N"],
                         "status": "GEAR_MESH_AXIAL_ACTION_CANDIDATE_ON_LOCATING_PAIR; ROW_SPLIT_UNKNOWN"},
                        {"axis": "Y", "magnitude_N": entry["static_wedge_thread_axial_thrust_reference_N"], "signed_value_N": None,
                         "status": entry["thread_thrust_status"]},
                    ]
                foot_actions[iid] = {
                    "foot_reference_module_xyz_mm": entry["foot_reference_module_xyz_mm"],
                    "force_on_foot_N": vector(force),
                    "moment_about_foot_Nm": moment_vector(moment),
                    "additional_axial_actions": extras,
                    "source_action_status": entry.get("axial_load_combination", entry.get("moment_scope", "PARTIAL_RADIAL_ACTION")),
                    "moment_scope": entry.get("moment_scope", "NOT_REPORTED"),
                }
        motor_map = {
            "motor_input_6204_locating_support": motor["6204_locating_foot"],
            "motor_input_nu204_floating_support": motor["NU204_floating_foot"],
        }
        for iid, entry in motor_map.items():
            force = entry["force_on_foot_N"]
            fy = entry.get("conditional_axial_locator_action_Fy_N")
            foot_actions[iid] = {
                "foot_reference_module_xyz_mm": entry["foot_reference_module_xyz_mm"],
                "force_on_foot_N": {"Fx": force["Fx"], "Fy": fy, "Fz": force["Fz"]},
                "moment_about_foot_Nm": {"Mx": None, "My": None, "Mz": None},
                "additional_axial_actions": [],
                "source_action_status": entry["axial_path_status"],
                "moment_scope": "BEARING_AXIS_TO_FOOT_CONTACT_OFFSET_OMITTED",
            }
        if set(foot_actions) != expected_ids:
            missing = sorted(expected_ids - set(foot_actions))
            extra = sorted(set(foot_actions) - expected_ids)
            raise ValueError(f"Interface coverage mismatch; missing={missing}, extra={extra}")

        scenario_id = f"{base_id}|CA{axial_sign:+d}"
        scenarios.append({
            "scenario_id": scenario_id,
            "base_v4_scenario_id": base_id,
            "case_id": source["case_id"],
            "load_share_case_id": source["load_share_case_id"],
            "payload_reference_kg": source["payload_reference_kg"],
            "drive_sense": source["drive_sense"],
            "side_radial_force_sign_Y": source["side_radial_force_sign_Y"],
            "central_radial_force_sign_Y": source["central_radial_force_sign_Y"],
            "central_gear_axial_sign": axial_sign,
            "classification": "CONCURRENT_PRELIMINARY_V4_COMPONENT_LOAD_SCENARIO_NOT_APPROVED_DESIGN_CASE",
            "bearing_foot_actions": foot_actions,
        })
        for iid, action in foot_actions.items():
            f, m = action["force_on_foot_N"], action["moment_about_foot_Nm"]
            extras = action["additional_axial_actions"]
            csv_rows.append({
                "scenario_id": scenario_id, "case_id": source["case_id"],
                "load_share_case_id": source["load_share_case_id"],
                "payload_reference_kg": source["payload_reference_kg"],
                "central_gear_axial_sign": axial_sign,
                "interface_id": iid,
                "foot_x_module_mm": action["foot_reference_module_xyz_mm"][0],
                "foot_y_module_mm": action["foot_reference_module_xyz_mm"][1],
                "foot_z_module_mm": action["foot_reference_module_xyz_mm"][2],
                "Fx_on_foot_N": f["Fx"], "Fy_on_foot_N": f["Fy"], "Fz_on_foot_N": f["Fz"],
                "Mx_about_foot_Nm": m["Mx"], "My_about_foot_Nm": m["My"], "Mz_about_foot_Nm": m["Mz"],
                "additional_axial_actions_json": json.dumps(extras, separators=(",", ":")),
                "status": "PARTIAL_ACTION_SET_NOT_COMPLETE_SIX_COMPONENT_WRENCH",
            })

    envelopes = {}
    radial_axes_by_interface = {}
    for iid in expected_ids:
        if iid.startswith("cross_shaft_"):
            radial_axes = ("Fy", "Fz")
        else:
            radial_axes = ("Fx", "Fz")
        radial_axes_by_interface[iid] = radial_axes
        mags = [radial_magnitude(row["bearing_foot_actions"][iid]["force_on_foot_N"], radial_axes) for row in scenarios]
        envelopes[iid] = {
            "radial_axes": list(radial_axes),
            "minimum_radial_resultant_N": round(min(mags), 6),
            "maximum_radial_resultant_N": round(max(mags), 6),
            "scenario_count": len(mags),
        }
    return {
        "schema": "tr24x5_v3_concurrent_bearing_foot_action_set_v1",
        "status": "768_CONCURRENT_PRELIMINARY_SCENARIOS_FOR_ALL_9_BEARING_FEET_STANDOFF_LOADS_UNRESOLVED",
        "purpose": "Join the current V3 cross-shaft, screw and motor-input partial bearing-foot actions under the same V4 scenario IDs before defining plate/standoff load transfer.",
        "sources": {
            "cross_shaft_actions": str(CROSS_PATH.relative_to(ROOT)),
            "screw_motor_actions": str(SCREW_MOTOR_PATH.relative_to(ROOT)),
            "joint_geometry": str(JOINT_PATH.relative_to(ROOT)),
        },
        "scenario_count": len(scenarios), "base_v4_scenario_count": 384,
        "bearing_foot_interface_count": len(expected_ids), "action_row_count": len(csv_rows),
        "expected_action_row_count": 768 * 9,
        "concurrency_rule": "Every row in a scenario uses the same case_id, load_share_case_id, drive_sense, radial sign choices and central gear axial sign. Screw actions are duplicated only across the two central axial alternatives; their own action components do not depend on that central sign.",
        "coordinate_convention": "V3 module XYZ; force/moment components are expressed at each foot reference point. Missing force/moment components remain null and are not zero-filled.",
        "radial_envelopes": envelopes,
        "module_standoff_status": {
            "standoff_count": len(joint["module_standoff_joints"]),
            "interface_actions_available": False,
            "status": "NOT_ESTABLISHED; MODULE_PLATE_CONTACT_AND_LOAD_DISTRIBUTION_TO_4_STANDOFFS_NOT_MODELLED",
        },
        "scenarios": scenarios,
        "limitations": [
            "These are concurrent partial actions from preliminary V4 assumptions, not approved design loads.",
            "Gear tooth contact, hand, backlash and precise load lines remain unresolved.",
            "Thread-generated axial thrust at the screw locating pairs is reported only as a static unsigned reference and is not combined with gear-mesh axial actions.",
            "Axial load sharing within the screw and cross-shaft DB/O pairs is unknown.",
            "The motor 6204 axial locator action is conditional on the concept load path; shaft retention and fits are not qualified.",
            "Force-line offsets and housing compliance/contact are omitted; only bearing-pair spacing couples are included.",
            "No plate/standoff forces are inferred from bearing-foot actions; the tray contact and stiffness model is absent.",
            "No complete six-component wrench is available at every interface; no connection design or plate FEA is authorized.",
        ],
        "authorization": {"populate_complete_joint_wrenches": False, "dimension_connections": False, "run_foundation_plate_fea": False},
    }, csv_rows


if __name__ == "__main__":
    data, rows = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_v3_concurrent_bearing_foot_action_set_v1.json").write_text(json.dumps(data, indent=2) + "\n")
    with (OUT / "tr24x5_v3_concurrent_bearing_foot_action_set_v1.csv").open("w", newline="") as h:
        writer = csv.DictWriter(h, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print(f"status={data['status']} scenarios={data['scenario_count']} interfaces={data['bearing_foot_interface_count']} rows={len(rows)}")
