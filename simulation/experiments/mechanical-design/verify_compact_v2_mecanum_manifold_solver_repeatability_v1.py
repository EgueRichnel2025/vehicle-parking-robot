#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Repeat selected Manifold Boolean boundary cases to verify deterministic classification."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1 as dim
import audit_compact_v2_mecanum_dimensional_pose_interaction_v1 as combined

SCENE = dim.SCENE
BUILD = dim.BUILD
VALIDATION = dim.VALIDATION
SOURCE = dim.SOURCE
REFINEMENT = ROOT / "simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_manifold_solver_repeatability_v1.json"
REPEATS = 3
VOLUME_EPSILON_MM3 = dim.VOLUME_EPSILON_MM3
REPEATABILITY_TOLERANCE_MM3 = 1e-10

PROBES = [
    {"template_index": 0, "case_id": "D1_SIDE_CLEARANCE_005_AXIAL_ZERO__P0_NOMINAL", "probe_id": "D1_NEAR_CONTACT_POSITIVE"},
    {"template_index": 2, "case_id": "D1_SIDE_CLEARANCE_005_AXIAL_ZERO__P0_NOMINAL", "probe_id": "D1_NEAR_CONTACT_EMPTY"},
    {"template_index": 0, "case_id": "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P0_NOMINAL", "probe_id": "D2_ZERO_CLEARANCE_NEAR_CONTACT"},
    {"template_index": 0, "case_id": "D3_NEGATIVE_SIDE_001_AXIAL_002__P3_YAW_TILTX_POS_010", "probe_id": "D3_LARGER_INTERFERENCE_ROTATED"},
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify(stats):
    volume = stats["absolute_component_volume_sum_mm3"]
    if volume > VOLUME_EPSILON_MM3:
        if stats["boundary_edges"] == 0 and stats["nonmanifold_edges"] == 0:
            return "VOLUMETRIC_INTERFERENCE"
        return "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    if stats["vertices"] == 0:
        return "EMPTY_NO_INTERSECTION"
    return "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"


def run_manifold(male_template, plate_source, case, site_rows, interface_y_mm, side):
    male = dim.duplicate_mesh(male_template, "_TEMP_REPEAT_MANIFOLD_MALE")
    plate = dim.duplicate_mesh(plate_source, "_TEMP_REPEAT_MANIFOLD_FEMALE")
    dim.transform_male_coupon(male, site_rows, interface_y_mm, side, case)
    dim.modify_female_plate(plate, site_rows, interface_y_mm, side, case)
    female_check = dim.verify_female_geometry(plate, site_rows, interface_y_mm, side, case)
    male_check = dim.mesh_stats_and_components(male, site_rows)
    if male_check["connected_components"] != dim.KEY_COUNT or male_check["boundary_edges"] or male_check["nonmanifold_edges"]:
        raise RuntimeError(f"Repeatability male input is not closed manifold: {case['case_id']}")
    plate.matrix_local = combined.pose_matrix(case, interface_y_mm) @ plate.matrix_local
    bpy.context.view_layer.update()
    modifier = male.modifiers.new("REPEATABILITY_MANIFOLD_INTERSECT", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "MANIFOLD"
    modifier.object = plate
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    male.select_set(True)
    bpy.context.view_layer.objects.active = male
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    stats = dim.mesh_stats_and_components(male, site_rows)
    classification = classify(stats)
    bpy.data.objects.remove(male, do_unlink=True)
    bpy.data.objects.remove(plate, do_unlink=True)
    return {
        "classification": classification,
        "volume_mm3": stats["absolute_component_volume_sum_mm3"],
        "boundary_edges": stats["boundary_edges"],
        "nonmanifold_edges": stats["nonmanifold_edges"],
        "connected_components": stats["connected_components"],
        "female_dimension_ray_count": female_check["ray_count"],
        "female_maximum_dimension_error_mm": female_check["maximum_absolute_dimension_error_mm"],
    }


def main():
    scene_hash_before = sha256(SCENE)
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    refinement = json.loads(REFINEMENT.read_text(encoding="utf-8"))
    if refinement.get("status") != "DUAL_BOOLEAN_SOLVER_CROSS_CHECK_COMPLETED_GEOMETRY_ONLY":
        raise RuntimeError("Dual-solver refinement report is invalid")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    monoblocks, plates = dim.key_objects_by_identity()
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError("Expected 16 matched interfaces")

    results = []
    for probe in PROBES:
        index = probe["template_index"]
        template = validation["mesh_pair_templates"][index]
        key = tuple(template["interfaces"][0])
        mono, plate = monoblocks[key], plates[key]
        build_row = next(row for row in build["interfaces"] if (row["robot_end"], row["wheel_position"], row["face_side"]) == key)
        source_row = next(row for row in source["interfaces"] if (row["robot_end"], row["wheel_position"], row["face_side"]) == key)
        interface_y = float(build_row["interface_plane_local_y_mm"])
        site_rows = source_row["sites"]
        male_template = dim.extract_male_projection(mono, interface_y, key[2])
        case = next(row for row in combined.compose_cases() if row["case_id"] == probe["case_id"])
        expected_template = next(row for row in refinement["templates"] if row["representative_interface"] == list(key))
        expected = next(row for row in expected_template["cases"] if row["case_id"] == probe["case_id"])

        repeats = [run_manifold(male_template, plate, case, site_rows, interface_y, key[2]) for _ in range(REPEATS)]
        classifications = sorted({row["classification"] for row in repeats})
        volumes = [row["volume_mm3"] for row in repeats]
        spread = max(volumes) - min(volumes)
        expected_manifold = expected["manifold_solver"]
        expected_delta = max(abs(volume - expected_manifold["intersection"]["absolute_component_volume_sum_mm3"]) for volume in volumes)
        passed = (
            len(classifications) == 1
            and spread <= REPEATABILITY_TOLERANCE_MM3
            and classifications[0] == expected_manifold["classification"]
            and expected_delta <= REPEATABILITY_TOLERANCE_MM3
            and all(row["boundary_edges"] == 0 and row["nonmanifold_edges"] == 0 for row in repeats if row["classification"] == "VOLUMETRIC_INTERFERENCE")
        )
        results.append({
            "probe_id": probe["probe_id"],
            "representative_interface": list(key),
            "template_index": index,
            "case_id": probe["case_id"],
            "repeat_count": REPEATS,
            "repeats": repeats,
            "classification_stable": len(classifications) == 1,
            "volume_spread_mm3": spread,
            "maximum_delta_from_full_matrix_report_mm3": expected_delta,
            "full_matrix_reference_classification": expected_manifold["classification"],
            "passed": passed,
        })
        print(f"{probe['probe_id']} {classifications[0]} volumes={volumes} spread={spread:.12g} PASS={passed}", flush=True)
        bpy.data.objects.remove(male_template, do_unlink=True)

    scene_hash_after = sha256(SCENE)
    report = {
        "audit": "compact_v2_mecanum_manifold_solver_repeatability_v1",
        "status": "MANIFOLD_BOOLEAN_REPEATABILITY_CHECK_COMPLETED_GEOMETRY_ONLY",
        "candidate_scene_sha256_before": scene_hash_before,
        "candidate_scene_sha256_after": scene_hash_after,
        "candidate_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_refinement_report": str(REFINEMENT.relative_to(ROOT)),
        "repeat_count_per_probe": REPEATS,
        "repeatability_tolerance_mm3": REPEATABILITY_TOLERANCE_MM3,
        "probe_count": len(results),
        "boolean_replays_total": sum(row["repeat_count"] for row in results),
        "passed_probes": sum(row["passed"] for row in results),
        "all_probes_passed": all(row["passed"] for row in results),
        "probes": results,
        "authorizations": {
            "solver_repeatability_check_completed": all(row["passed"] for row in results),
            "continuous_tolerance_proof": False,
            "drawing_tolerances_selected": False,
            "manufacturing_fit_approved": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "This checks deterministic replay for four representative boundary/interference cases; it is not a full independent CAD-kernel certification.",
            "Repeatability of a Boolean result does not establish physical fit, contact force, strength or manufacturing tolerance capability.",
            "All geometry is evaluated on temporary duplicates; the source scene remains read-only.",
        ],
    }
    if not report["all_probes_passed"] or not report["candidate_scene_unchanged"]:
        raise RuntimeError("Manifold solver repeatability or scene immutability check failed")
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("SUMMARY", json.dumps({"status": report["status"], "passed_probes": report["passed_probes"], "boolean_replays_total": report["boolean_replays_total"], "scene_unchanged": report["candidate_scene_unchanged"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
