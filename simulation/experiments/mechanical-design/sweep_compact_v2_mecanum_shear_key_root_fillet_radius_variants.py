#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and compare isolated Mecanum shear-key root-fillet radius variants from V1."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
EXPERIMENT_DIR = ROOT / "simulation/experiments/mechanical-design"
SCENE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
RESULT_DIR = ROOT / "simulation/results"
BUILDER_PATH = EXPERIMENT_DIR / "build_compact_v2_mecanum_shear_key_root_fillet_candidate_v2.py"
SOURCE_REPORT = RESULT_DIR / "compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
SOURCE_VALIDATION = RESULT_DIR / "compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
OUTPUT_REPORT = RESULT_DIR / "compact_v2_mecanum_shear_key_root_fillet_radius_sweep_v1.json"
RADII_MM = (0.15, 0.35, 0.50)


def import_builder():
    spec = importlib.util.spec_from_file_location("mecanum_root_fillet_builder", BUILDER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not import the V2 geometry builder")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def slug(radius_mm: float) -> str:
    return f"r{int(round(radius_mm * 100)):03d}"


def summarize_built_variant(report: dict, variant: str) -> dict:
    return {
        "variant_id": variant,
        "root_fillet_radius_mm": report["geometry"]["root_fillet_radius_mm"],
        "scene": report["output_scene"],
        "build_report": f"simulation/results/compact_v2_mecanum_shear_key_root_fillet_{variant}.json",
        "status": report["status"],
        "all_modified_meshes_closed_manifold_single_component": report["authorizations"]["all_modified_meshes_closed_manifold_single_component"],
        "minimum_counterbore_edge_gap_mm": min(row["minimum_counterbore_edge_gap_mm"] for row in report["interfaces"]),
        "minimum_outer_radial_ligament_mm": min(row["minimum_outer_radial_ligament_mm"] for row in report["interfaces"]),
        "minimum_inner_radial_ligament_mm": min(row["minimum_inner_radial_ligament_mm"] for row in report["interfaces"]),
        "minimum_entry_relief_ring_samples_per_interface": min(row["mortise_entry_relief_ring_face_samples_passed"] for row in report["interfaces"]),
        "maximum_entry_relief_ring_samples_per_interface": max(row["mortise_entry_relief_ring_face_samples_passed"] for row in report["interfaces"]),
        "mean_monoblock_volume_delta_mm3_per_interface": sum(row["monoblock_volume_delta_mm3"] for row in report["interfaces"]) / len(report["interfaces"]),
        "total_root_fillets": report["counts"]["total_root_fillets"],
        "total_entry_reliefs": report["counts"]["total_mortise_entry_reliefs"],
    }


def main():
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_validation = json.loads(SOURCE_VALIDATION.read_text(encoding="utf-8"))
    if source.get("status") != "INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("V1 source build report is not in its expected state")
    if source_validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY":
        raise RuntimeError("V1 source has not passed independent reopen validation")

    builder = import_builder()
    rows = []
    rejected = []
    for radius in RADII_MM:
        variant = slug(radius)
        builder.ROOT_FILLET_RADIUS_MM = radius
        builder.MORTISE_MOUTH_RADIAL_LENGTH_MM = builder.KEY_RADIAL_LENGTH_MM + 2 * (builder.MORTISE_SIDE_CLEARANCE_MM + radius)
        builder.MORTISE_MOUTH_TANGENTIAL_WIDTH_MM = builder.KEY_TANGENTIAL_WIDTH_MM + 2 * (builder.MORTISE_SIDE_CLEARANCE_MM + radius)
        builder.MORTISE_MOUTH_RELIEF_DEPTH_MM = radius
        builder.OUTPUT_SCENE = SCENE_DIR / f"compact_v2_platforms_mecanum_shear_key_root_fillet_{variant}.blend"
        builder.OUTPUT_REPORT = RESULT_DIR / f"compact_v2_mecanum_shear_key_root_fillet_{variant}.json"

        if builder.OUTPUT_SCENE.exists() and builder.OUTPUT_REPORT.exists():
            report = json.loads(builder.OUTPUT_REPORT.read_text(encoding="utf-8"))
            if abs(float(report["geometry"]["root_fillet_radius_mm"]) - radius) > 1e-9:
                raise RuntimeError(f"Cached {variant} report contains a different root radius")
            print(f"=== REUSING EXISTING {variant} BUILD ===", flush=True)
        else:
            print(f"\n=== BUILDING ROOT FILLET RADIUS {radius:.2f} mm ({variant}) ===", flush=True)
            try:
                builder.main()
            except RuntimeError as exc:
                rejected.append({
                    "variant_id": variant,
                    "root_fillet_radius_mm": radius,
                    "status": "REJECTED_GEOMETRY_SCREEN",
                    "rejection_reason": str(exc),
                    "screen": "enlarged mortise entry-relief ring face-support ray-cast",
                    "scene_created": builder.OUTPUT_SCENE.exists(),
                    "build_report_created": builder.OUTPUT_REPORT.exists(),
                    "entry_relief_radial_length_mm": builder.MORTISE_MOUTH_RADIAL_LENGTH_MM,
                    "entry_relief_tangential_width_mm": builder.MORTISE_MOUTH_TANGENTIAL_WIDTH_MM,
                    "entry_relief_depth_mm": builder.MORTISE_MOUTH_RELIEF_DEPTH_MM,
                })
                print(f"=== REJECTED {variant}: {exc} ===", flush=True)
                continue
            report = json.loads(builder.OUTPUT_REPORT.read_text(encoding="utf-8"))
            report["audit"] = "compact_v2_mecanum_shear_key_root_fillet_radius_variant_v1"
            report["variant_id"] = variant
            report["status"] = "MECANUM_SHEAR_KEY_ROOT_FILLET_RADIUS_VARIANT_BUILT_NOT_STRUCTURAL"
            report["method"]["root_fillet_operation"] = (
                f"Blender BMesh edge bevel, {radius:.2f} mm offset, {builder.ROOT_FILLET_SEGMENTS} segments, unclamped; "
                "topology checked after each monoblock."
            )
            report["method"]["mortise_relief_operation"] = (
                f"Boolean difference of a shallow {builder.MORTISE_MOUTH_RADIAL_LENGTH_MM:.2f} x "
                f"{builder.MORTISE_MOUTH_TANGENTIAL_WIDTH_MM:.2f} mm mouth relief, {radius:.2f} mm deep, "
                "around each existing 5.3 x 3.3 mm, 1.2 mm-deep mortise."
            )
            report["limitations"] = [item.replace("0.25 mm", f"{radius:.2f} mm") for item in report["limitations"]]
            report["geometry"]["root_fillet_radius_mm"] = radius
            report["geometry"]["mortise_entry_relief_radial_length_mm"] = builder.MORTISE_MOUTH_RADIAL_LENGTH_MM
            report["geometry"]["mortise_entry_relief_tangential_width_mm"] = builder.MORTISE_MOUTH_TANGENTIAL_WIDTH_MM
            report["geometry"]["mortise_entry_relief_extra_clearance_per_side_mm"] = radius
            report["geometry"]["mortise_entry_relief_depth_mm"] = radius
            report["geometry"]["side_plate_residual_floor_below_entry_relief_mm"] = 3.0 - radius
            builder.OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

        rows.append(summarize_built_variant(report, variant))
        print(f"=== COMPLETED {variant}: gap={rows[-1]['minimum_counterbore_edge_gap_mm']:.3f} mm, "
              f"outer ligament={rows[-1]['minimum_outer_radial_ligament_mm']:.3f} mm, "
              f"mean ΔV={rows[-1]['mean_monoblock_volume_delta_mm3_per_interface']:.4f} mm³ ===", flush=True)

    baseline_report_path = RESULT_DIR / "compact_v2_mecanum_shear_key_root_fillet_candidate_v2.json"
    baseline_report = json.loads(baseline_report_path.read_text(encoding="utf-8"))
    baseline = summarize_built_variant(baseline_report, "r025_baseline")
    baseline["build_report"] = "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v2.json"
    baseline["independent_validation"] = "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v2_validation.json"
    for row in rows:
        row["independent_validation"] = f"simulation/results/compact_v2_mecanum_shear_key_root_fillet_{row['variant_id']}_validation.json"

    result = {
        "audit": "compact_v2_mecanum_shear_key_root_fillet_radius_sweep_v1",
        "status": "ROOT_FILLET_RADIUS_GEOMETRY_SWEEP_COMPLETE_WITH_REJECTED_VARIANTS" if rejected else "ROOT_FILLET_RADIUS_GEOMETRY_SWEEP_COMPLETE",
        "source_scene": "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend",
        "source_validation": str(SOURCE_VALIDATION.relative_to(ROOT)),
        "method": {
            "baseline": "Previously built and independently reopened V2 R0.25 mm candidate.",
            "variants": "Independent builds from the validated V1 scene; only root-fillet radius and matching shallow mortise entry-relief dimensions vary.",
            "radii_mm": [0.25, *RADII_MM],
            "relief_dimensions": "5.0 x 3.0 mm key with 0.15 mm nominal side clearance; entry mouth expands by the selected radius on each side, and its shallow depth equals the radius.",
            "screens": "CAD mesh topology, 0.5 mm face-grid ring support, conservative counterbore gap and radial ligament screens, monoblock volume delta.",
        },
        "accepted_variants": [baseline, *rows],
        "rejected_variants": rejected,
        "authorizations": {
            "all_built_variants_from_independently_validated_v1_source": True,
            "all_built_variants_closed_manifold_single_component": all(row["all_modified_meshes_closed_manifold_single_component"] for row in [baseline, *rows]),
            "all_requested_radii_evaluated": len(rows) + len(rejected) == len(RADII_MM),
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "comparative_limitations": [
            "The volume delta measures the local BMesh bevel operation only; it is not a strength or stress-concentration metric.",
            "A rejected candidate has no saved candidate scene; it failed before Boolean relief cutting and saving.",
            "No material, certified allowables, torque ceiling, measured load path or key load-sharing distribution is available.",
            "The geometry screens do not replace tolerance analysis, contact analysis, mesh-converged FEA or physical testing.",
            "No variant receives structural, manufacturing or loaded-operation release from this study.",
        ],
    }
    OUTPUT_REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("\n=== RADIUS SWEEP SUMMARY ===", flush=True)
    print(json.dumps({"status": result["status"], "accepted_variants": result["accepted_variants"],
                      "rejected_variants": result["rejected_variants"], "authorizations": result["authorizations"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
