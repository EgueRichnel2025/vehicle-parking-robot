#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a traceable, case-concurrent envelope of TR24x5 interface actions."""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCE_DIR = ROOT / "simulation/results/tr24x5_joint_casewise_wrenches_v1"
SOURCE_CSV = SOURCE_DIR / "tr24x5_joint_casewise_wrenches_v1.csv"
SOURCE_JSON = SOURCE_DIR / "tr24x5_joint_casewise_wrenches_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_interface_action_envelope_v1"
OUT_JSON = OUT_DIR / "tr24x5_interface_action_envelope_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_interface_action_envelope_v1.csv"

CASE_FIELDS = ("crosshead", "column", "base", "base_condition", "eccentricity_x_mm",
               "eccentricity_y_sensitivity_mm", "load_multiplier")

def finite(row: dict[str, str], key: str) -> float:
    value = float(row[key])
    if not math.isfinite(value):
        raise ValueError(f"non-finite {key} at case {row.get('case_index')}")
    return value

def vector(row: dict[str, str], prefix: str, kind: str) -> list[float]:
    if kind == "force":
        return [finite(row, f"{prefix}_F{axis}_N") for axis in "xyz"]
    return [finite(row, f"{prefix}_M{axis}_Nmm") for axis in "xyz"]

def norm(values: list[float]) -> float:
    return math.sqrt(sum(v*v for v in values))

def case_metadata(row: dict[str, str]) -> dict[str, Any]:
    return {"case_index": int(row["case_index"]),
            **{key: row[key] for key in CASE_FIELDS}}

def critical_record(row: dict[str, str], criterion: str) -> dict[str, Any]:
    force = vector(row, "reference", "force")
    moment = vector(row, "reference", "moment")
    result = {
        "criterion": criterion,
        "case": case_metadata(row),
        "action_source": row["action_source"],
        "member_role": row["member_role"],
        "member_end": row["member_end"],
        "reference_point_xyz_mm": [finite(row, f"reference_{axis}_mm") for axis in "xyz"],
        "force_vector_N": force,
        "moment_vector_Nmm": moment,
        "force_resultant_N": norm(force),
        "moment_resultant_Nmm": norm(moment),
        "concurrency_note": "Force and moment are retained from this same source row, case, action channel and reference point."
    }
    if row["action_source"] == "ELEMENT_END_ACTION_GLOBAL":
        result["physical_end_point_xyz_mm"] = [finite(row, f"physical_end_{axis}_mm") for axis in "xyz"]
        result["physical_end_moment_vector_Nmm"] = vector(row, "physical_end", "moment")
    return result

def build() -> dict[str, Any]:
    source = json.loads(SOURCE_JSON.read_text(encoding="utf-8"))
    if source.get("row_count") != 20412 or source.get("interface_count") != 8:
        raise ValueError("unexpected source summary dimensions")
    if not source.get("equilibrium_verification", {}).get("passed"):
        raise ValueError("source equilibrium screen is not passed")
    if not source.get("rigid_offset_transport_verification", {}).get("passed"):
        raise ValueError("source rigid-offset transport screen is not passed")

    groups: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    seen_cases: dict[str, set[int]] = defaultdict(set)
    with SOURCE_CSV.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        required = {"case_index", "interface_id", "action_source", "member_role", "member_end",
                    "reference_force_resultant_N", "reference_moment_resultant_Nmm",
                    *[f"reference_{kind}{axis}_{unit}" for kind, unit in (("F", "N"), ("M", "Nmm")) for axis in "xyz"],
                    *[f"reference_{axis}_mm" for axis in "xyz"], *CASE_FIELDS}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"source CSV missing columns: {sorted(missing)}")
        count = 0
        for row in reader:
            count += 1
            interface = row["interface_id"]
            expected_source = "FLOOR_SUPPORT_REACTION_GLOBAL" if interface.startswith("FOOT_") else "ELEMENT_END_ACTION_GLOBAL"
            if row["action_source"] != expected_source:
                raise ValueError(f"action source mismatch at {interface}")
            case_id = int(row["case_index"])
            seen_cases[interface].add(case_id)
            groups[(interface, row["member_role"], row["member_end"])].append(row)
            for key in ("reference_force_resultant_N", "reference_moment_resultant_Nmm"):
                finite(row, key)
            vector(row, "reference", "force")
            vector(row, "reference", "moment")
    if count != 20412:
        raise ValueError(f"expected 20412 source rows, found {count}")
    if set(seen_cases) != set(source["interfaces"]):
        raise ValueError("source interface set does not match casewise summary")
    if any(len(cases) != 1458 for cases in seen_cases.values()):
        raise ValueError("each interface must contain all 1458 source cases")

    envelopes = {}
    csv_rows = []
    for (interface, role, end), rows in sorted(groups.items()):
        if len(rows) != 1458:
            raise ValueError(f"channel {interface}/{role}/{end} has {len(rows)} rows, expected 1458")
        max_force_row = max(rows, key=lambda r: finite(r, "reference_force_resultant_N"))
        max_moment_row = max(rows, key=lambda r: finite(r, "reference_moment_resultant_Nmm"))
        channel = {
            "case_count": len(rows),
            "action_type": "FLOOR_SUPPORT_REACTION" if interface.startswith("FOOT_") else "INTERNAL_MEMBER_END_ACTION",
            "maximum_force_case_with_concurrent_moment": critical_record(max_force_row, "maximum reference force resultant"),
            "maximum_moment_case_with_concurrent_force": critical_record(max_moment_row, "maximum reference moment resultant"),
        }
        envelopes.setdefault(interface, {})[f"{role}:{end}"] = channel
        for record_name, record in (("MAX_FORCE", channel["maximum_force_case_with_concurrent_moment"]),
                                    ("MAX_MOMENT", channel["maximum_moment_case_with_concurrent_force"])):
            csv_rows.append({
                "interface_id": interface, "channel": f"{role}:{end}", "criticality": record_name,
                "case_index": record["case"]["case_index"], "crosshead": record["case"]["crosshead"],
                "column": record["case"]["column"], "base": record["case"]["base"],
                "base_condition": record["case"]["base_condition"],
                "eccentricity_x_mm": record["case"]["eccentricity_x_mm"],
                "eccentricity_y_sensitivity_mm": record["case"]["eccentricity_y_sensitivity_mm"],
                "load_multiplier_sensitivity": record["case"]["load_multiplier"],
                "Fx_N": record["force_vector_N"][0], "Fy_N": record["force_vector_N"][1], "Fz_N": record["force_vector_N"][2],
                "Mx_Nmm": record["moment_vector_Nmm"][0], "My_Nmm": record["moment_vector_Nmm"][1], "Mz_Nmm": record["moment_vector_Nmm"][2],
                "force_resultant_N": record["force_resultant_N"], "moment_resultant_Nmm": record["moment_resultant_Nmm"],
                "reference_x_mm": record["reference_point_xyz_mm"][0],
                "reference_y_mm": record["reference_point_xyz_mm"][1],
                "reference_z_mm": record["reference_point_xyz_mm"][2],
                "action_source": record["action_source"]
            })

    result = {
        "schema": "tr24x5_interface_action_envelope_v1",
        "status": "CASEWISE_INTERFACE_ENVELOPES_EXTRACTED_NO_CONNECTION_RESISTANCE_CHECK",
        "source_csv": str(SOURCE_CSV.relative_to(ROOT)),
        "source_summary": str(SOURCE_JSON.relative_to(ROOT)),
        "outputs": {"json": str(OUT_JSON.relative_to(ROOT)), "csv": str(OUT_CSV.relative_to(ROOT))},
        "source_dimensions": {"cases_per_interface": 1458, "source_rows": count,
                              "interfaces": len(envelopes), "action_channels": len(groups),
                              "envelope_records": len(csv_rows)},
        "units": {"force": "N", "moment": "N.mm", "position": "mm"},
        "interfaces": envelopes,
        "interpretation_rules": [
            "Each envelope is local to one interface and one member/action channel; do not sum maxima from different channels.",
            "Maximum force and maximum moment may occur in different cases; each record preserves the concurrent other vector from its own case.",
            "TOP and BASE_COLUMN rows are solver member-end actions, not automatically the connector-side applied load; select the free body and apply action-reaction consistently.",
            "FOOT rows are floor support reactions at reference nodes, not anchor bolt forces or concrete bearing capacities.",
            "The 1.0, 1.5 and 2.0 values are sensitivity multipliers from the source model, not code load or safety factors."
        ],
        "not_checked": ["design load combinations", "load factors and partial factors", "connection stiffness",
                        "plate/gusset/diaphragm resistance", "weld resistance", "bolt resistance",
                        "anchor resistance", "concrete breakout/pullout/bearing", "local shell/solid stresses",
                        "fatigue and serviceability acceptance"],
        "decision": "ENGINEERING_REVIEW_INPUT_ONLY_NO_TOPOLOGY_SELECTION_NO_DIMENSIONING_NO_FEA_RELEASE_NO_FABRICATION_OR_LOADING_RELEASE"
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    print(f"{result['status']}: {count} source rows -> {len(csv_rows)} concurrent envelope records across {len(envelopes)} interfaces")
    return result

if __name__ == "__main__":
    build()
