#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate the saved V3 loadshare/beam result artifact without rerunning its generator.

This is intentionally a data-integrity check, not a mechanical recalculation.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULT = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3/tr24x5_nu202_loadshare_bevel_loads_v3.json"


def load_result() -> dict:
    return json.loads(RESULT.read_text(encoding="utf-8"))


def validate(data: dict) -> dict:
    scenarios = data["scenarios"]
    summaries = data["load_case_summary"]
    axial_rows = data["axial_sign_sweep"]

    scenario_ids = [row["scenario_id"] for row in scenarios]
    if len(scenarios) != 384 or len(set(scenario_ids)) != 384:
        raise ValueError("expected 384 unique signed scenarios")
    if len(summaries) != 48:
        raise ValueError("expected 48 load-share summary groups")
    if len(axial_rows) != 96:
        raise ValueError("expected 96 axial-sign rows")

    scenario_groups = Counter((r["case_id"], r["load_share_case_id"]) for r in scenarios)
    summary_groups = {(r["case_id"], r["load_share_case_id"]) for r in summaries}
    axial_groups = Counter((r["case_id"], r["load_share_case_id"]) for r in axial_rows)
    if set(scenario_groups) != summary_groups:
        raise ValueError("scenario and summary group keys differ")
    if set(axial_groups) != summary_groups:
        raise ValueError("axial-sign and summary group keys differ")
    if any(count != 8 for count in scenario_groups.values()):
        raise ValueError("each load-share group must contain 8 signed scenarios")
    if any(count != 2 for count in axial_groups.values()):
        raise ValueError("each load-share group must contain 2 axial-sign scenarios")

    for row in scenarios:
        if abs(row["left_torque_share"] + row["right_torque_share"] - 1.0) > 1e-9:
            raise ValueError(f"torque shares do not sum to one: {row['scenario_id']}")
        if not (0.0 <= row["left_torque_share"] <= 1.0 and 0.0 <= row["right_torque_share"] <= 1.0):
            raise ValueError(f"invalid torque share: {row['scenario_id']}")
        if row["nu202_minimum_load_N"] <= 0 or row["maximum_root_von_mises_MPa_at_Kts3"] <= 0:
            raise ValueError(f"non-positive bearing/stress result: {row['scenario_id']}")
        for support_x in ("-420.0", "-20.0"):
            if row["support_reactions_N"][support_x]["resultant_radial_N"] <= 0:
                raise ValueError(f"non-positive outer reaction: {row['scenario_id']}")

    for row in summaries:
        if abs(row["left_torque_share"] + row["right_torque_share"] - 1.0) > 1e-9:
            raise ValueError(f"summary torque shares do not sum to one: {row['case_id']}/{row['load_share_case_id']}")
        if row["minimum_outer_nu202_reaction_N"] <= 0:
            raise ValueError("non-positive minimum NU202 reaction")

    for row in axial_rows:
        if row["absolute_axial_load_on_7204_pair_N"] < abs(row["total_axial_force_on_crossshaft_signed_N"]) - 1e-9:
            raise ValueError("absolute axial result is inconsistent with signed axial resultant")

    return {
        "status": "STRUCTURAL_DATA_VALIDATION_ONLY",
        "source_status": data.get("status"),
        "scenario_count": len(scenarios),
        "unique_scenario_count": len(set(scenario_ids)),
        "load_share_group_count": len(summaries),
        "axial_sign_row_count": len(axial_rows),
        "scenarios_per_group": sorted(set(scenario_groups.values())),
        "axial_rows_per_group": sorted(set(axial_groups.values())),
        "distinct_load_share_cases": sorted({r["load_share_case_id"] for r in summaries}),
        "limitations": [
            "This validator checks saved JSON structure and arithmetic invariants only.",
            "It does not rerun the V3 force/beam calculations because the original generator copy is damaged.",
            "It does not validate the physical assumptions, gear tooth contact, bearing selection or design safety.",
        ],
    }


if __name__ == "__main__":
    report = validate(load_result())
    print(json.dumps(report, indent=2, ensure_ascii=False))
