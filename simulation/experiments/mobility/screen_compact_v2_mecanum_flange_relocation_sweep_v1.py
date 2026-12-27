#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate a first-order Mecanum flange/hole relocation sensitivity report."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.mobility import compact_v2_mecanum_flange_relocation_sweep

OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_flange_relocation_sweep_v1.json"


def main() -> None:
    report = compact_v2_mecanum_flange_relocation_sweep()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
