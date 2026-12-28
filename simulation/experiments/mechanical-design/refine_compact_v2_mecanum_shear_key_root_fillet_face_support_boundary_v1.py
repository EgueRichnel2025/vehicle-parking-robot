#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Refine the R0.40–R0.41 mm face-support boundary at a 0.10 mm spatial pitch.

This wrapper reuses the read-only face-support auditor, changes only its
sampling pitch/radius list/output path, and writes a separate refinement report.
No scene is modified and no CAD variant is built.

Run from the repository root:
    /snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/refine_compact_v2_mecanum_shear_key_root_fillet_face_support_boundary_v1.py
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AUDITOR_PATH = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1.py"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_face_support_boundary_refinement_v1.json"
RADIUS_VALUES = tuple(round(value / 1000.0, 3) for value in range(400, 411))
SAMPLE_STEP_MM = 0.10


def main() -> None:
    spec = importlib.util.spec_from_file_location("mecanum_fillet_face_support_auditor", AUDITOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the read-only face-support auditor")
    auditor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(auditor)
    auditor.RADII_MM = RADIUS_VALUES
    auditor.FACE_SAMPLE_STEP_MM = SAMPLE_STEP_MM
    auditor.OUTPUT = OUTPUT
    auditor.main()

    report = json.loads(OUTPUT.read_text(encoding="utf-8"))
    report["study"] = "compact_v2_mecanum_shear_key_root_fillet_face_support_boundary_refinement_v1"
    report["status"] = "R0401_R0402_FACE_SUPPORT_BOUNDARY_REFINED_AT_0P10_MM_GRID_GEOMETRY_ONLY"
    report["method"]["radius_refinement"] = "0.400 through 0.410 mm in 0.001 mm increments"
    report["method"]["spatial_sampling"] = "maximum 0.10 mm pitch around the enlarged entry-relief ring"
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "study": report["study"],
        "status": report["status"],
        "boundary": report["boundary"],
        "summary": [{
            "radius_mm": row["root_fillet_radius_mm"],
            "sites_passed": row["sites_passed"],
            "sites_total": row["site_count"],
            "missing_ring_samples": row["ring_samples_missing"],
            "ring_samples_total": row["ring_samples_total"],
            "all_144_rings_supported": row["all_144_relief_rings_supported"],
        } for row in report["results"]],
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
