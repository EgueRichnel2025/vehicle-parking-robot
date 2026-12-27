#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen relative key-mouth/plate registration and shifted relief geometry.

This is a geometry-only sensitivity audit. Offsets are analyst-selected probes,
not manufacturing tolerances. It reuses the validated V1 side-plate meshes and
never modifies or saves the source Blender scene.
"""
from __future__ import annotations
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AUDITOR = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1.py"
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_relief_position_tolerance_v1.json"
TEMP = ROOT / "simulation/results/.mecanum_relief_position_tolerance_work.json"

# Local key-frame offsets (radial, tangential), intentionally hypothetical.
CASES = (("NOMINAL", 0.0, 0.0), ("RADIAL_PLUS_005", 0.05, 0.0),
         ("RADIAL_MINUS_005", -0.05, 0.0), ("TANGENTIAL_PLUS_005", 0.0, 0.05),
         ("TANGENTIAL_MINUS_005", 0.0, -0.05))
RADII = (0.35, 0.40, 0.401)


def load_auditor():
    spec = importlib.util.spec_from_file_location("mecanum_relief_base_auditor", AUDITOR)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load base face-support auditor")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    auditor = load_auditor()
    original_ring_points = auditor.ring_points
    results = []
    for case, radial, tangential in CASES:
        def shifted_ring_points(site, radius, dr=radial, dt=tangential):
            points = original_ring_points(site, radius)
            angle = math.radians(float(site["key_angle_deg"]))
            ux, uz = math.cos(angle), math.sin(angle)
            tx, tz = -uz, ux
            dx, dz = dr * ux + dt * tx, dr * uz + dt * tz
            return [(x + dx, z + dz) for x, z in points]
        auditor.ring_points = shifted_ring_points
        auditor.RADII_MM = RADII
        auditor.FACE_SAMPLE_STEP_MM = 0.10
        auditor.OUTPUT = TEMP
        auditor.main()
        report = json.loads(TEMP.read_text(encoding="utf-8"))
        for row in report["results"]:
            results.append({
                "case": case, "radial_offset_mm": radial,
                "tangential_offset_mm": tangential,
                "radius_mm": row["root_fillet_radius_mm"],
                "sites_passed": row["sites_passed"],
                "sites_total": row["site_count"],
                "ring_samples_missing": row["ring_samples_missing"],
                "first_failure": row["first_failure"],
                "minimum_counterbore_edge_gap_mm": row["minimum_counterbore_edge_gap_mm"],
                "minimum_outer_radial_ligament_mm": row["minimum_outer_radial_ligament_mm"],
                "minimum_inner_radial_ligament_mm": row["minimum_inner_radial_ligament_mm"],
            })
        print(f"{case}: " + ", ".join(f"R{row['root_fillet_radius_mm']:.3f}={row['sites_passed']}/144" for row in report["results"]), flush=True)
    auditor.ring_points = original_ring_points
    output = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_relief_position_tolerance_v1",
        "status": "RELATIVE_POSITION_SENSITIVITY_SCREEN_GEOMETRY_ONLY",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": auditor.sha256(SOURCE_SCENE),
        "method": {
            "base_auditor": str(AUDITOR.relative_to(ROOT)),
            "sample_pitch_mm": 0.10,
            "radii_mm": list(RADII),
            "offset_frame": "local key frame: radial and tangential translation of the relief sampling envelope relative to the nominal side-plate mesh",
            "offset_cases": [{"case": n, "radial_mm": r, "tangential_mm": t} for n, r, t in CASES],
            "offsets_are_manufacturing_tolerances": False,
            "plate_or_key_geometry_physically_translated": False,
            "first_order_clearance_metrics_recomputed_for_offset": False,
            "first_order_clearance_metrics_scope": "counterbore and radial-ligament values use nominal key/site centres; they are not recomputed for the shifted sampling envelope",
            "source_scene_modified": False,
            "cad_variant_created": False,
        },
        "results": results,
        "interpretation": [
            "Offsets are analyst-selected geometric probes only; they are not a proposed tolerance class, process capability or probability distribution.",
            "A pass means only that the sampled relief perimeter rays hit the nominal side-plate mesh and the inherited first-order envelope screens pass.",
            "The offsets translate only the sampled relief envelope; they do not translate the CAD key, side plate or a physical assembly.",
            "Counterbore and radial-ligament metrics remain based on nominal key/site centres and are not recomputed for the shifted envelope.",
            "No continuous perimeter proof, material condition, deformation, burr, flatness, stress, contact pressure, fatigue or joint capacity is evaluated.",
        ],
        "authorizations": {
            "source_scene_modified": False, "cad_variant_created": False,
            "manufacturing_tolerance_stack_validated": False,
            "root_fillet_radius_selected_for_release": False,
            "structural_release": False, "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    TEMP.unlink(missing_ok=True)
    print(json.dumps({"status": output["status"], "result_count": len(results), "output": str(OUTPUT.relative_to(ROOT))}, indent=2), flush=True)


if __name__ == "__main__":
    main()
