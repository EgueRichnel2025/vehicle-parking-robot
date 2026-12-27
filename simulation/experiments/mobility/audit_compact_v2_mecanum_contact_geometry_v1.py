#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the radial contact envelope of the Compact V2 Mecanum wheel candidate."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.mobility import compact_v2_mecanum_contact_geometry_audit

OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_contact_geometry_v1.json"


def run_audit() -> dict[str, object]:
    audit = compact_v2_mecanum_contact_geometry_audit()
    audit.update({
        "audit": "compact_v2_mecanum_contact_geometry_v1",
        "source_of_dimensions": "shared src.mobility.compact_v2_mecanum_geometry constants imported by the wheel packaging builder and traction model",
        "interpretation": (
            "The 44.2 mm value is the ideal roller-tread envelope radius used by the kinematic scenario. "
            "The 47 mm full annular side-plate rim is radially larger and can obstruct roller contact. "
            "The 44.2 mm parameter is therefore not a confirmed effective rolling radius for the current assembly. "
            "Shrinking the flange alone to create 0.5-2.0 mm radial clearance produces a negative hole-edge ligament with the current roller-axis positions; the axes must also be relocated or the wheel architecture redesigned."
        ),
    })
    return audit


def main() -> None:
    result = run_audit()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if result["status"].startswith("BLOCKED"):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
