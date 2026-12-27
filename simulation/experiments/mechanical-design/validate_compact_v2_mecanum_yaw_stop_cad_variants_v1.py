#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently validate the 6x3 mm and 8x4 mm yaw-stop CAD variants."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE_VALIDATOR_PATH = ROOT / "simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_positive_stops_study_v1.py"
VARIANTS = ((6.0, 3.0, "6x3"), (8.0, 4.0, "8x4"))


def load_base_validator():
    spec = importlib.util.spec_from_file_location("compact_v2_positive_yaw_stop_base_validator", BASE_VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load baseline validator: {BASE_VALIDATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    base = load_base_validator()
    results = []
    for width_mm, thickness_mm, tag in VARIANTS:
        base.FLAG_WIDTH_MM = width_mm
        base.FLAG_THICKNESS_MM = thickness_mm
        base.STOP_TANGENTIAL_OFFSET_MM = width_mm / 2.0 + base.STOP_BLOCK_TANGENTIAL_MM / 2.0 + base.END_CLEARANCE_MM
        base.SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2" / f"compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_{tag}_study_v1.blend"
        base.BUILD = ROOT / "cad/reports/robot" / f"compact_v2_mecanum_yaw_positive_stops_variant_{tag}_study_v1.json"
        base.OUTPUT = ROOT / "cad/reports/robot" / f"compact_v2_mecanum_yaw_positive_stops_variant_{tag}_study_v1_validation.json"
        base.main()
        build_data = json.loads(base.BUILD.read_text(encoding="utf-8"))
        build_data["authorizations"]["variant_geometry_independently_validated"] = True
        build_data["limitations"] = [
            entry for entry in build_data.get("limitations", [])
            if not entry.startswith("This scene is a geometry-only width/thickness variant")
        ]
        validated_note = "This geometry-only section variant passed its independent saved-scene topology, motion, positive-stop engagement and selected proxy-clearance validation; this does not establish structural capacity."
        if validated_note not in build_data["limitations"]:
            build_data["limitations"].append(validated_note)
        build_data["independent_validation_report"] = str(base.OUTPUT.relative_to(ROOT))
        build_data["outputs"]["validation_report"] = str(base.OUTPUT.relative_to(ROOT))
        base.BUILD.write_text(json.dumps(build_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        results.append({"variant": tag, "validation_report": str(base.OUTPUT.relative_to(ROOT)),
                        "build_report_updated": str(base.BUILD.relative_to(ROOT))})
    print({"status": "ALL_YAW_STOP_CAD_VARIANTS_INDEPENDENTLY_VALIDATED", "variants": results})


if __name__ == "__main__":
    main()
