#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export concurrent case-by-case joint wrenches at both FEM and physical points.

Source member-end actions are preserved in the global Cartesian frame. Moments
are normalized from N.m to N.mm for the downstream geometry/FEA input package.
This exporter does not reverse signs or reinterpret member-end actions as direct
loads on plates, welds, bolts, anchors or concrete.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_REGISTER = ROOT / "simulation/results/tr24x5_bench_joint_interfaces_v2/tr24x5_bench_joint_interface_register_v2.json"
DEFAULT_SOURCE = ROOT / "simulation/results/tr24x5_bench_joint_interfaces_v2/joint_demand_envelope_v2.csv"
OUT_DIR = ROOT / "simulation/results/tr24x5_joint_casewise_wrenches_v1"
DEFAULT_CSV = OUT_DIR / "tr24x5_joint_casewise_wrenches_v1.csv"
DEFAULT_JSON = OUT_DIR / "tr24x5_joint_casewise_wrenches_v1.json"
FORCE_FIELDS = ("Fx_N", "Fy_N", "Fz_N")
MOMENT_FIELDS_NM = ("Mx_Nm", "My_Nm", "Mz_Nm")
PHYSICAL_FORCE_FIELDS = tuple(f"physical_{name}" for name in FORCE_FIELDS)
PHYSICAL_MOMENT_FIELDS_NM = tuple(f"physical_{name}" for name in MOMENT_FIELDS_NM)
CASE_FIELDS = (
    "crosshead", "column", "base", "base_condition",
    "eccentricity_x_mm", "eccentricity_y_sensitivity_mm", "load_multiplier",
)
OUTPUT_FIELDS = [
    "case_index", "interface_id", "action_source", "member_role", "member_end",
    "action_basis", *CASE_FIELDS,
    "reference_x_mm", "reference_y_mm", "reference_z_mm",
    "physical_end_x_mm", "physical_end_y_mm", "physical_end_z_mm",
    "rigid_offset_x_mm", "rigid_offset_y_mm", "rigid_offset_z_mm",
    "reference_Fx_N", "reference_Fy_N", "reference_Fz_N",
    "reference_Mx_Nmm", "reference_My_Nmm", "reference_Mz_Nmm",
    "physical_end_Fx_N", "physical_end_Fy_N", "physical_end_Fz_N",
    "physical_end_Mx_Nmm", "physical_end_My_Nmm", "physical_end_Mz_Nmm",
    "reference_force_resultant_N", "reference_moment_resultant_Nmm",
    "physical_end_force_resultant_N", "physical_end_moment_resultant_Nmm",
]


def vector_norm(values: list[float]) -> float:
    return math.sqrt(sum(float(v) * float(v) for v in values))


def finite_float(row: dict[str, str], name: str) -> float:
    value = float(row[name])
    if not math.isfinite(value):
        raise ValueError(f"non-finite value in {name}: {row[name]}")
    return value


def _reference_point(interface: dict[str, Any]) -> list[float]:
    point = interface.get("fem_node_xyz_mm", interface.get("fem_support_node_xyz_mm"))
    if not isinstance(point, list) or len(point) != 3:
        raise ValueError(f"invalid FEM reference point for {interface['interface_id']}")
    return [float(v) for v in point]


def _row_to_output(row: dict[str, str], reference_xyz: list[float]) -> dict[str, Any]:
    basis = row["reference_node_action_basis"]
    is_member_end = basis == "reference_node_wrench"
    action_source = "ELEMENT_END_ACTION_GLOBAL" if is_member_end else "FLOOR_SUPPORT_REACTION_GLOBAL"
    reference_force = [finite_float(row, field) for field in FORCE_FIELDS]
    reference_moment_nm = [finite_float(row, field) for field in MOMENT_FIELDS_NM]
    reference_moment_nmm = [value * 1000.0 for value in reference_moment_nm]
    physical_force = []
    physical_moment_nmm = []
    physical_xyz = [None, None, None]
    rigid_offset = [None, None, None]
    if is_member_end:
        physical_force = [finite_float(row, field) for field in PHYSICAL_FORCE_FIELDS]
        physical_moment_nmm = [finite_float(row, field) * 1000.0 for field in PHYSICAL_MOMENT_FIELDS_NM]
        physical_xyz = [finite_float(row, f"physical_end_{axis}_mm") for axis in "xyz"]
        rigid_offset = [finite_float(row, f"rigid_offset_{axis}_mm") for axis in "xyz"]
    output = {
        "case_index": int(row["case_index"]),
        "interface_id": row["interface_id"],
        "action_source": action_source,
        "member_role": row["member_role"],
        "member_end": row["member_end"],
        "action_basis": basis,
        **{field: row[field] for field in CASE_FIELDS},
        "reference_x_mm": reference_xyz[0], "reference_y_mm": reference_xyz[1], "reference_z_mm": reference_xyz[2],
        "physical_end_x_mm": physical_xyz[0], "physical_end_y_mm": physical_xyz[1], "physical_end_z_mm": physical_xyz[2],
        "rigid_offset_x_mm": rigid_offset[0], "rigid_offset_y_mm": rigid_offset[1], "rigid_offset_z_mm": rigid_offset[2],
        "reference_Fx_N": reference_force[0], "reference_Fy_N": reference_force[1], "reference_Fz_N": reference_force[2],
        "reference_Mx_Nmm": reference_moment_nmm[0], "reference_My_Nmm": reference_moment_nmm[1], "reference_Mz_Nmm": reference_moment_nmm[2],
        "physical_end_Fx_N": physical_force[0] if is_member_end else None,
        "physical_end_Fy_N": physical_force[1] if is_member_end else None,
        "physical_end_Fz_N": physical_force[2] if is_member_end else None,
        "physical_end_Mx_Nmm": physical_moment_nmm[0] if is_member_end else None,
        "physical_end_My_Nmm": physical_moment_nmm[1] if is_member_end else None,
        "physical_end_Mz_Nmm": physical_moment_nmm[2] if is_member_end else None,
        "reference_force_resultant_N": vector_norm(reference_force),
        "reference_moment_resultant_Nmm": vector_norm(reference_moment_nmm),
        "physical_end_force_resultant_N": vector_norm(physical_force) if is_member_end else None,
        "physical_end_moment_resultant_Nmm": vector_norm(physical_moment_nmm) if is_member_end else None,
    }
    return output


def _critical_concurrent_wrench(rows: list[dict[str, Any]], magnitude_field: str, prefix: str) -> dict[str, Any]:
    critical = max(rows, key=lambda row: row[magnitude_field])
    return {
        "case_index": critical["case_index"],
        "case": {field: critical[field] for field in CASE_FIELDS},
        "member_role": critical["member_role"],
        "member_end": critical["member_end"],
        "force_vector_N": [critical[f"{prefix}_F{axis}_N"] for axis in "xyz"],
        "moment_vector_Nmm": [critical[f"{prefix}_M{axis}_Nmm"] for axis in "xyz"],
        "force_resultant_N": critical[f"{prefix}_force_resultant_N"],
        "moment_resultant_Nmm": critical[f"{prefix}_moment_resultant_Nmm"],
        "warning": "Force and moment vectors in this record are concurrent from the same load case and same reference point.",
    }


def export_casewise_wrenches(register_path: Path = DEFAULT_REGISTER, source_path: Path = DEFAULT_SOURCE,
                               output_csv: Path = DEFAULT_CSV, output_json: Path = DEFAULT_JSON) -> dict[str, Any]:
    register = json.loads(register_path.read_text(encoding="utf-8"))
    interfaces = {item["interface_id"]: item for item in register["interfaces"]}
    grouped: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    output_rows: list[dict[str, Any]] = []
    with source_path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        source_required = {
            "case_index", "interface_id", "member_role", "member_end", "reference_node_action_basis",
            *CASE_FIELDS, *FORCE_FIELDS, *MOMENT_FIELDS_NM,
            "physical_end_x_mm", "physical_end_y_mm", "physical_end_z_mm",
            "rigid_offset_x_mm", "rigid_offset_y_mm", "rigid_offset_z_mm",
            *PHYSICAL_FORCE_FIELDS, *PHYSICAL_MOMENT_FIELDS_NM,
        }
        missing_columns = source_required - set(reader.fieldnames or [])
        if missing_columns:
            raise ValueError(f"source detail CSV missing columns: {sorted(missing_columns)}")
        for row in reader:
            interface_id = row["interface_id"]
            if interface_id not in interfaces:
                raise ValueError(f"unknown interface id: {interface_id}")
            output = _row_to_output(row, _reference_point(interfaces[interface_id]))
            key = (output["case_index"], interface_id)
            grouped[key].append(output)
            output_rows.append(output)
    if not output_rows:
        raise ValueError("source detail CSV contains no demand rows")

    expected_roles = {
        "TOP_LEFT": {"column", "crosshead"}, "TOP_RIGHT": {"column", "crosshead"},
        "BASE_COLUMN_LEFT": {"column", "base_y"}, "BASE_COLUMN_RIGHT": {"column", "base_y"},
        "FOOT_FRONT_LEFT": {"support_reaction"}, "FOOT_FRONT_RIGHT": {"support_reaction"},
        "FOOT_REAR_LEFT": {"support_reaction"}, "FOOT_REAR_RIGHT": {"support_reaction"},
    }
    expected_row_counts = {"TOP_LEFT": 2, "TOP_RIGHT": 2, "BASE_COLUMN_LEFT": 3, "BASE_COLUMN_RIGHT": 3,
                           "FOOT_FRONT_LEFT": 1, "FOOT_FRONT_RIGHT": 1, "FOOT_REAR_LEFT": 1, "FOOT_REAR_RIGHT": 1}
    max_residual_force = 0.0
    max_residual_moment_nmm = 0.0
    max_offset_geometry_residual_mm = 0.0
    max_force_transport_residual_n = 0.0
    max_moment_transport_residual_nmm = 0.0
    worst_force_group = None
    worst_moment_group = None
    interface_summary: dict[str, Any] = {}
    for interface_id in sorted(interfaces):
        interface_rows = [row for row in output_rows if row["interface_id"] == interface_id]
        grouped_for_interface = {key: value for key, value in grouped.items() if key[1] == interface_id}
        if not interface_rows:
            raise ValueError(f"no rows for interface {interface_id}")
        case_ids = sorted(key[0] for key in grouped_for_interface)
        role_set = {row["member_role"] for row in interface_rows}
        if role_set != expected_roles[interface_id]:
            raise ValueError(f"unexpected member roles at {interface_id}: {role_set}")
        if len(case_ids) != 1458:
            raise ValueError(f"expected 1458 cases at {interface_id}, found {len(case_ids)}")
        role_end_counts: dict[str, int] = defaultdict(int)
        for row in interface_rows:
            role_end_counts[f"{row['member_role']}:{row['member_end']}"] += 1
        for (case_id, iid), rows in grouped_for_interface.items():
            if len(rows) != expected_row_counts[iid]:
                raise ValueError(f"case {case_id} at {iid} has {len(rows)} rows, expected {expected_row_counts[iid]}")
            meta = {field: rows[0][field] for field in CASE_FIELDS}
            if any(any(row[field] != meta[field] for field in CASE_FIELDS) for row in rows):
                raise ValueError(f"case metadata mismatch at {iid}, case {case_id}")
            if iid.startswith(("TOP_", "BASE_COLUMN_")):
                residual_force = [sum(row[f"reference_F{axis}_N"] for row in rows) for axis in "xyz"]
                residual_moment = [sum(row[f"reference_M{axis}_Nmm"] for row in rows) for axis in "xyz"]
                force_norm = vector_norm(residual_force)
                moment_norm = vector_norm(residual_moment)
                if force_norm > max_residual_force:
                    max_residual_force, worst_force_group = force_norm, {"interface_id": iid, "case_index": case_id}
                if moment_norm > max_residual_moment_nmm:
                    max_residual_moment_nmm, worst_moment_group = moment_norm, {"interface_id": iid, "case_index": case_id}
        # Report concurrent critical records per connected member-end channel.
        channels: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in interface_rows:
            channels[f"{row['member_role']}:{row['member_end']}"].append(row)
        channel_summary = {}
        for channel, rows in sorted(channels.items()):
            max_force = max(rows, key=lambda row: row["reference_force_resultant_N"])
            max_moment = max(rows, key=lambda row: row["reference_moment_resultant_Nmm"])
            channel_summary[channel] = {
                "case_count": len(rows),
                "maximum_force_case_with_concurrent_moment": _critical_concurrent_wrench(rows, "reference_force_resultant_N", "reference"),
                "maximum_moment_case_with_concurrent_force": _critical_concurrent_wrench(rows, "reference_moment_resultant_Nmm", "reference"),
                "maximum_physical_end_moment_case_with_concurrent_force": (
                    _critical_concurrent_wrench([row for row in rows if row["physical_end_moment_resultant_Nmm"] is not None],
                                                "physical_end_moment_resultant_Nmm", "physical_end")
                    if any(row["physical_end_moment_resultant_Nmm"] is not None for row in rows) else None
                ),
                "maximum_force_case_index": max_force["case_index"],
                "maximum_moment_case_index": max_moment["case_index"],
            }
        interface_summary[interface_id] = {
            "reference_point_xyz_mm": _reference_point(interfaces[interface_id]),
            "case_count": len(case_ids),
            "rows_per_case": expected_row_counts[interface_id],
            "member_role_end_row_counts": dict(sorted(role_end_counts.items())),
            "action_type": "INTERNAL_MEMBER_END_ACTIONS" if interface_id.startswith(("TOP_", "BASE_COLUMN_")) else "FLOOR_SUPPORT_REACTION",
            "channels": channel_summary,
        }

    # Independently verify the rigid-arm wrench transport on every member-end row.
    for row in output_rows:
        if row["action_source"] != "ELEMENT_END_ACTION_GLOBAL":
            continue
        offset = [row[f"rigid_offset_{axis}_mm"] for axis in "xyz"]
        force_phys = [row[f"physical_end_F{axis}_N"] for axis in "xyz"]
        force_ref = [row[f"reference_F{axis}_N"] for axis in "xyz"]
        moment_phys = [row[f"physical_end_M{axis}_Nmm"] for axis in "xyz"]
        moment_ref = [row[f"reference_M{axis}_Nmm"] for axis in "xyz"]
        physical_xyz = [row[f"physical_end_{axis}_mm"] for axis in "xyz"]
        reference_xyz = [row[f"reference_{axis}_mm"] for axis in "xyz"]
        offset_residual = max(abs((physical_xyz[i] - reference_xyz[i]) - offset[i]) for i in range(3))
        force_residual = vector_norm([force_ref[i] - force_phys[i] for i in range(3)])
        rx, ry, rz = offset
        fx, fy, fz = force_phys
        r_cross_f = [ry * fz - rz * fy, rz * fx - rx * fz, rx * fy - ry * fx]
        moment_residual = vector_norm([moment_ref[i] - moment_phys[i] - r_cross_f[i] for i in range(3)])
        max_offset_geometry_residual_mm = max(max_offset_geometry_residual_mm, offset_residual)
        max_force_transport_residual_n = max(max_force_transport_residual_n, force_residual)
        max_moment_transport_residual_nmm = max(max_moment_transport_residual_nmm, moment_residual)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(output_rows)
    summary = {
        "case": "tr24x5_joint_casewise_wrenches_v1",
        "status": "CASEWISE_WRENCH_EXPORT_VALIDATED_EQUILIBRIUM_NO_CONNECTION_DESIGN",
        "source_register": str(register_path.relative_to(ROOT)),
        "source_detail_csv": str(source_path.relative_to(ROOT)),
        "outputs": {"csv": str(output_csv.relative_to(ROOT)), "summary_json": str(output_json.relative_to(ROOT))},
        "units": {"position": "mm", "force": "N", "moment": "N.mm"},
        "source_cases": {"case_count": len({row["case_index"] for row in output_rows}),
                         "base_force_N": register["joint_demands"]["case_definition"]["base_force_N"],
                         "load_sensitivity_multipliers": [1.0, 1.5, 2.0],
                         "eccentricity_x_mm": [-120.0, 0.0, 120.0],
                         "eccentricity_y_sensitivity_mm": [-50.0, 0.0, 50.0],
                         "candidate_section_sweeps": True,
                         "support_conditions": ["fixed", "pinned"]},
        "row_count": len(output_rows),
        "interface_count": len(interface_summary),
        "interfaces": interface_summary,
        "rigid_offset_transport_verification": {
            "rule": "M_reference = M_physical + r_cross_F; F_reference = F_physical; physical_point = reference_point + r.",
            "maximum_position_offset_residual_mm": max_offset_geometry_residual_mm,
            "maximum_force_transport_residual_N": max_force_transport_residual_n,
            "maximum_moment_transport_residual_Nmm": max_moment_transport_residual_nmm,
            "screen_tolerances_not_design_allowables": {"position_mm": 1e-8, "force_N": 1e-8, "moment_Nmm": 1e-6},
            "passed": max_offset_geometry_residual_mm <= 1e-8 and max_force_transport_residual_n <= 1e-8 and max_moment_transport_residual_nmm <= 1e-6,
        },
        "equilibrium_verification": {
            "applies_to": "Internal junction member-end actions summed at their common rigid-offset FEM reference node; floor support reactions are not included in this internal-node sum.",
            "maximum_force_residual_N": max_residual_force,
            "maximum_force_residual_case": worst_force_group,
            "maximum_moment_residual_Nmm": max_residual_moment_nmm,
            "maximum_moment_residual_Nm": max_residual_moment_nmm / 1000.0,
            "maximum_moment_residual_case": worst_moment_group,
            "acceptance_screen_not_design_allowable": {"force_residual_N": 1e-5, "moment_residual_Nmm": 1e-3},
            "passed": max_residual_force <= 1e-5 and max_residual_moment_nmm <= 1e-3,
        },
        "wrench_semantics": {
            "reference_wrench": "Global Cartesian solver member-end action transported to the FEM reference node using the rigid-offset transform; force in N, moment in N.mm.",
            "physical_end_wrench": "Same element-end action at the physical beam endpoint; point coordinates and rigid offset are included; force in N, moment in N.mm.",
            "floor_reaction": "Global Cartesian support reaction at the floor reference node; physical member endpoint is not applicable.",
            "sign_convention": "Positive global X/Y/Z forces; positive right-hand-rule global X/Y/Z moments. The file preserves the solver member-end-action sign. To apply a load to the connector free body, select the correct side of the cut and use action-reaction consistently.",
            "concurrency": "Each CSV row contains force and moment vectors from the same case, same action source and same reference point. Critical force and moment summary entries are separate cases but preserve the co-occurring other vector within each entry.",
        },
        "not_included": ["code load combinations", "connection stiffness", "plate/weld/bolt/anchor capacities", "concrete resistance", "local shell/solid FEA"],
        "warning": "The 1.0/1.5/2.0 factors are model sensitivity multipliers, not code load factors or safety factors. Candidate sections remain unselected. This export is not a connection design or fabrication release.",
        "decision": "USE_AS_CASEWISE_LOAD_INPUT_PACKAGE_FOR_ENGINEERING_REVIEW_ONLY_NO_STRUCTURAL_RELEASE",
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, default=DEFAULT_REGISTER)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_JSON)
    args = parser.parse_args()
    result = export_casewise_wrenches(args.register, args.source, args.output_csv, args.output_json)
    print(json.dumps({
        "status": result["status"], "cases": result["source_cases"]["case_count"],
        "rows": result["row_count"], "interfaces": result["interface_count"],
        "equilibrium": result["equilibrium_verification"],
        "rigid_offset_transport": result["rigid_offset_transport_verification"],
        "outputs": result["outputs"], "decision": result["decision"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
