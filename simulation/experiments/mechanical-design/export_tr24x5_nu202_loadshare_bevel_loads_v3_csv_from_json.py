#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Re-export V3 CSV tables from the preserved JSON result checkpoint.

This does not regenerate or validate the underlying mechanical calculations.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULT_DIR = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3"
SOURCE = RESULT_DIR / "tr24x5_nu202_loadshare_bevel_loads_v3.json"


def export_rows(rows: list[dict], path: Path) -> None:
    if not rows:
        raise ValueError(f"cannot export empty result set: {path.name}")
    fieldnames = list(dict.fromkeys(key for row in rows for key in row))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def export_all(source: Path = SOURCE, output_dir: Path = RESULT_DIR) -> dict:
    data = json.loads(source.read_text(encoding="utf-8"))
    mapping = (
        ("load_case_summary", "loadshare_bevel_load_case_summary_v3.csv"),
        ("scenarios", "loadshare_bevel_orientation_scenarios_v3.csv"),
        ("axial_sign_sweep", "loadshare_bevel_axial_sign_sweep_v3.csv"),
    )
    output = {}
    for key, filename in mapping:
        rows = data[key]
        path = output_dir / filename
        export_rows(rows, path)
        output[filename] = {"rows": len(rows), "bytes": path.stat().st_size}
    return {
        "status": "CSV_EXPORTED_FROM_PRESERVED_JSON_CHECKPOINT_NOT_RECALCULATED",
        "source_json": str(source),
        "outputs": output,
        "limitations": [
            "CSV values are re-serialized from the saved V3 JSON; the signed force/beam calculations are not rerun.",
            "This exporter cannot restore or validate the damaged original V3 generator.",
            "The toothless bevel envelopes and beam-model limitations documented in the V3 JSON remain applicable.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(export_all(), indent=2, ensure_ascii=False))
