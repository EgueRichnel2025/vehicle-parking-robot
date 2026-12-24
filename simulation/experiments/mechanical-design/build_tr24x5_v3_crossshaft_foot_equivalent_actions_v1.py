#!/usr/bin/env python3
"""Reduce V3 cross-shaft signed beam reactions to partial actions at bearing feet.

The central DB/O pair shares one physical foot and is separated by 14 mm.
This script preserves the two unresolved source planes independently and
computes their signed force sum and first moment about the common-foot centre.
It deliberately does not assign module XYZ directions or claim a 6-component
housing/fastener wrench.
"""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json"
JOINTS = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
OUT = ROOT / "simulation/results/tr24x5_v3_crossshaft_foot_equivalent_actions_v1"


def reduce_pair(reactions: dict[str, float], stations: list[float], reference_x: float) -> dict:
    force = sum(float(reactions[str(float(x))]) for x in stations)
    moment_nmm = sum((float(x) - reference_x) * float(reactions[str(float(x))]) for x in stations)
    return {
        "signed_resultant_N": force,
        "signed_moment_about_common_foot_Nm": moment_nmm / 1000.0,
        "station_reactions_N": {str(float(x)): float(reactions[str(float(x))]) for x in stations},
        "reference_x_module_mm": reference_x,
        "equilibrium_check_force_residual_N": force - sum(float(reactions[str(float(x))]) for x in stations),
    }


def build() -> dict:
    src = json.loads(SOURCE.read_text())
    joints = json.loads(JOINTS.read_text())
    foot = next(x for x in joints["bearing_foot_joints"] if x["interface_id"] == "cross_shaft_central_7204_db_o")
    centre_x = float(foot["foot_centre_module_xyz_mm"][0])
    stations = [-250.0, -236.0]
    assert abs(centre_x - sum(stations) / 2) < 1e-8
    cases = []
    csv_rows = []
    for case in src["load_cases"]:
        planes = {}
        for plane in ("gear_plane_N", "weight_plane_N"):
            reactions = case["reactions"][plane]
            planes[plane] = reduce_pair(reactions, stations, centre_x)
            for support_x in (-420.0, -20.0):
                csv_rows.append({"case_id": case["case_id"], "interface_id": "cross_shaft_left_nu204" if support_x == -420 else "cross_shaft_right_nu204", "plane": plane, "support_station_x_mm": support_x, "signed_beam_reaction_N": reactions[str(support_x)], "reference_point_x_mm": support_x, "equivalent_signed_force_N": reactions[str(support_x)], "equivalent_signed_moment_Nm": 0.0, "status": "PARTIAL_SCALAR_ACTION_AXIS_UNRESOLVED"})
            csv_rows.append({"case_id": case["case_id"], "interface_id": "cross_shaft_central_7204_db_o", "plane": plane, "support_station_x_mm": "-250,-236", "signed_beam_reaction_N": "", "reference_point_x_mm": centre_x, "equivalent_signed_force_N": planes[plane]["signed_resultant_N"], "equivalent_signed_moment_Nm": planes[plane]["signed_moment_about_common_foot_Nm"], "status": "PARTIAL_SCALAR_ACTION_AXIS_UNRESOLVED"})
        cases.append({
            "case_id": case["case_id"], "case_name": case["case_name"],
            "classification": "INHERITS_PRELIMINARY_SOURCE_CASE_CLASSIFICATION_NOT_APPROVED_DESIGN_LOAD",
            "central_common_foot": {"reference_x_module_mm": centre_x, "bearing_stations_x_module_mm": stations, "bearing_spacing_mm": 14.0, "equivalent_actions_by_unresolved_plane": planes},
            "end_NU204_feet": {
                "left_x_minus420": {p: {"signed_force_N": case["reactions"][p]["-420.0"], "signed_moment_about_foot_Nm": 0.0, "axis": "UNRESOLVED"} for p in ("gear_plane_N", "weight_plane_N")},
                "right_x_minus20": {p: {"signed_force_N": case["reactions"][p]["-20.0"], "signed_moment_about_foot_Nm": 0.0, "axis": "UNRESOLVED"} for p in ("gear_plane_N", "weight_plane_N")},
            },
            "housing_action_sign": "OPPOSITE_OF_REPORTED_BEAM_SUPPORT_REACTION; source reaction sign is retained and not silently reversed",
            "wrench_status": "NOT_A_6_COMPONENT_WRENCH",
        })
    result = {
        "schema": "tr24x5_v3_crossshaft_foot_equivalent_actions_v1",
        "status": "PARTIAL_SIGNED_SCALAR_FOOT_ACTIONS_WITH_UNRESOLVED_AXES_AND_MISSING_OFFSETS",
        "source": str(SOURCE.relative_to(ROOT)),
        "geometry_source": str(JOINTS.relative_to(ROOT)),
        "method": {
            "central_pair_reduction": "R = R_left + R_right; M_ref = sum((x_i - x_ref) * R_i), with x_ref at the shared foot centre.",
            "central_pair_reference_x_module_mm": centre_x,
            "central_pair_bearing_stations_x_module_mm": stations,
            "central_pair_spacing_mm": 14.0,
            "planes": "gear and self-weight beam planes retained separately; neither is assigned to module XYZ",
            "sign": "beam support reactions are preserved as reported; physical housing action is equal-and-opposite",
            "limitations": [
                "No resolved XYZ direction for either source plane.",
                "No full 3D bearing/housing contact or load-distribution model.",
                "No moments from force-line offsets between shaft axis, bearing centre, foot centre and plate contact plane.",
                "No axial thrust distribution to individual 7204 bearings.",
                "No bolt, weld, friction, preload or material model.",
                "Source load cases are preliminary alternatives/sensitivities, not approved design combinations."
            ],
        },
        "case_count": len(cases), "cases": cases,
        "authorization": {"populate_joint_wrenches": False, "dimension_connections": False, "run_plate_fea": False},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_v3_crossshaft_foot_equivalent_actions_v1.json").write_text(json.dumps(result, indent=2) + "\n")
    with (OUT / "tr24x5_v3_crossshaft_foot_equivalent_actions_v1.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0])); writer.writeheader(); writer.writerows(csv_rows)
    return result

if __name__ == "__main__":
    d = build()
    print(f"status={d['status']} cases={d['case_count']} csv_rows={d['case_count'] * 6}")
    for c in d["cases"]:
        pair = c["central_common_foot"]["equivalent_actions_by_unresolved_plane"]
        print(c["case_id"], "gear=(F", round(pair['gear_plane_N']['signed_resultant_N'],3), "N, M", round(pair['gear_plane_N']['signed_moment_about_common_foot_Nm'],4), "Nm)", "weight=(F", round(pair['weight_plane_N']['signed_resultant_N'],3), "N, M", round(pair['weight_plane_N']['signed_moment_about_common_foot_Nm'],4), "Nm)")
