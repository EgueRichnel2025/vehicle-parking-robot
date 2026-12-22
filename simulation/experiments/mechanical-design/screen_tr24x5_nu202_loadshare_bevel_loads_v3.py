#!/usr/bin/env python3
"""Recovery adapter for the V3 signed bevel-load results.

IMPORTANT RECOVERY LIMITATION
-----------------------------
The original V3 computational source could not be read from the unstable
external NTFS volume. The file that arrived in the recovery copy was entirely
zero-filled, and the original source was not present in Git HEAD or the index.

This module is therefore NOT the original physics solver and does NOT
recalculate gear forces, shaft reactions, bearing loads, or stresses. It
validates the checksum and structure of the preserved V3 result snapshot and
re-exports its three tabular views. Use it only to inspect/reproduce the
preserved results. A true computational rebuild must be reviewed and validated
as a separate engineering task.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
OUTPUT_DIR = ROOT / "simulation" / "results" / "tr24x5_nu202_loadshare_bevel_loads_v3"
SNAPSHOT_PATH = OUTPUT_DIR / "tr24x5_nu202_loadshare_bevel_loads_v3.json"
EXPECTED_SNAPSHOT_SHA256 = "91a186b0d9b29adad4e6cce90f7ce9fa7947885c88562af6b145ed52b36dc877"
EXPECTED_STATUS = (
    "ECCENTRICITY_AND_THREAD_FRICTION_DERIVED_LOAD_SPLITS_WITH_SIGNED_"
    "BEVEL_FORCE_ENVELOPE_NOT_DESIGN_RELEASE"
)
EXPECTED_COUNTS = {
    "load_case_summary": 48,
    "axial_sign_sweep": 96,
    "scenarios": 384,
}


def _validate_snapshot(data: dict[str, Any]) -> None:
    if data.get("study") != "tr24x5_nu202_loadshare_bevel_loads_v3":
        raise ValueError("Unexpected study identifier in preserved V3 snapshot")
    if data.get("status") != EXPECTED_STATUS:
        raise ValueError("Unexpected status in preserved V3 snapshot")
    parameters = data.get("parameters")
    if not isinstance(parameters, dict):
        raise ValueError("Snapshot is missing its parameters object")
    if parameters.get("scenario_count") != EXPECTED_COUNTS["scenarios"]:
        raise ValueError("Snapshot scenario_count does not match the recovery baseline")
    for key, expected in EXPECTED_COUNTS.items():
        rows = data.get(key)
        if not isinstance(rows, list) or len(rows) != expected:
            actual = len(rows) if isinstance(rows, list) else type(rows).__name__
            raise ValueError(f"Snapshot {key}: expected {expected} rows, got {actual}")
        if rows and not all(isinstance(row, dict) for row in rows):
            raise ValueError(f"Snapshot {key} must contain object rows")
    balanced = next(
        row for row in data["load_case_summary"]
        if row.get("case_id") == "mujoco_420kg_sf2"
        and row.get("load_share_case_id") == "balanced_centered_mu12"
    )
    if abs(float(balanced["left_torque_share"]) - 0.5) > 1e-12:
        raise ValueError("Preserved centered baseline no longer has a 50/50 split")


def build() -> dict[str, Any]:
    """Load and validate the frozen V3 result snapshot; no physics is recomputed."""
    raw = SNAPSHOT_PATH.read_bytes()
    actual_sha256 = hashlib.sha256(raw).hexdigest()
    if actual_sha256 != EXPECTED_SNAPSHOT_SHA256:
        raise RuntimeError(
            "Preserved V3 JSON checksum mismatch: "
            f"expected {EXPECTED_SNAPSHOT_SHA256}, got {actual_sha256}"
        )
    data = json.loads(raw.decode("utf-8"))
    _validate_snapshot(data)
    return data


def _csv_cell(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write an empty CSV: {path.name}")
    fieldnames = list(rows[0].keys())
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as handle:
            temp_name = handle.name
            writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="raise")
            writer.writeheader()
            for row in rows:
                if list(row.keys()) != fieldnames:
                    raise ValueError(f"Inconsistent columns in {path.name}")
                writer.writerow({key: _csv_cell(value) for key, value in row.items()})
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except Exception:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)
        raise


def write_outputs(data: dict[str, Any]) -> None:
    """Re-export CSV tables from the checksum-verified snapshot; JSON stays untouched."""
    verified = build()
    if data != verified:
        raise ValueError("write_outputs accepts only the verified preserved V3 snapshot")
    _write_csv(
        OUTPUT_DIR / "loadshare_bevel_load_case_summary_v3.csv",
        verified["load_case_summary"],
    )
    _write_csv(
        OUTPUT_DIR / "loadshare_bevel_axial_sign_sweep_v3.csv",
        verified["axial_sign_sweep"],
    )
    _write_csv(
        OUTPUT_DIR / "loadshare_bevel_orientation_scenarios_v3.csv",
        verified["scenarios"],
    )


if __name__ == "__main__":
    recovered = build()
    write_outputs(recovered)
    print(
        "Recovered V3 snapshot exported (no physics recomputation): "
        f"{len(recovered['scenarios'])} scenarios, "
        f"{len(recovered['load_case_summary'])} load groups, "
        f"{len(recovered['axial_sign_sweep'])} axial-sign rows"
    )
