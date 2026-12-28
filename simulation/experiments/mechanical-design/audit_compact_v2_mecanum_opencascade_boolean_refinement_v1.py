#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Third-kernel Mecanum intersection audit using Open CASCADE B-Rep Boolean Common on STL-rebuilt solids."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from OCP.BRep import BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing, BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.GProp import GProp_GProps
from OCP.ShapeFix import ShapeFix_Solid
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.StlAPI import StlAPI_Reader
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SHELL, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Shape
from OCP.collections import List_TopoDS_Shape
from OCP.gp import gp_Pnt, gp_Trsf

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = Path(__file__).resolve()
EXPORT_STAGE = ROOT / "simulation/experiments/mechanical-design/export_compact_v2_mecanum_opencascade_inputs_v1.py"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
COMBINED_REPORT = ROOT / "simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json"
MANIFOLD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_opencascade_boolean_refinement_v1.json"
VOLUME_EPSILON_MM3 = 1e-8


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_solids(shape):
    explorer = TopExp_Explorer(shape, TopAbs_SOLID)
    solids = []
    while explorer.More():
        solids.append(TopoDS.Solid(explorer.Current()))
        explorer.Next()
    return solids


def volume_of_solid(solid):
    properties = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid, properties, True)
    return float(properties.Mass())


def rebuild_closed_solids(stl_path: Path, expected_shell_count: int, sewing_tolerance_mm: float):
    raw_shape = TopoDS_Shape()
    if not StlAPI_Reader().Read(raw_shape, str(stl_path)) or raw_shape.IsNull():
        raise RuntimeError(f"Open CASCADE could not read STL: {stl_path}")

    sewing = BRepBuilderAPI_Sewing(sewing_tolerance_mm, True, True, True, False)
    sewing.Add(raw_shape)
    sewing.Perform()
    sewed_shape = sewing.SewedShape()
    if sewed_shape.IsNull():
        raise RuntimeError(f"Open CASCADE sewing returned a null shape: {stl_path}")
    if sewing.NbFreeEdges() or sewing.NbMultipleEdges():
        raise RuntimeError(
            f"Open CASCADE sewing did not close {stl_path.name}: "
            f"free_edges={sewing.NbFreeEdges()} multiple_edges={sewing.NbMultipleEdges()}"
        )

    shells = []
    explorer = TopExp_Explorer(sewed_shape, TopAbs_SHELL)
    while explorer.More():
        shells.append(TopoDS.Shell(explorer.Current()))
        explorer.Next()
    if len(shells) != expected_shell_count:
        raise RuntimeError(f"{stl_path.name}: expected {expected_shell_count} shells, rebuilt {len(shells)}")

    solids = []
    for index, shell in enumerate(shells):
        maker = BRepBuilderAPI_MakeSolid(shell)
        solid = maker.Solid()
        raw_solid_valid = BRepCheck_Analyzer(solid).IsValid()
        shape_fix_attempted = False
        if not raw_solid_valid:
            shape_fix_attempted = True
            fixer = ShapeFix_Solid(solid)
            fixer.Perform()
            repaired = fixer.Solid()
            if BRepCheck_Analyzer(repaired).IsValid():
                solid = repaired
        valid = BRepCheck_Analyzer(solid).IsValid()
        volume = volume_of_solid(solid)
        if not valid or volume <= VOLUME_EPSILON_MM3:
            raise RuntimeError(
                f"{stl_path.name}: reconstructed solid {index} invalid / non-positive volume={volume}; "
                f"raw_solid_valid={raw_solid_valid}; shape_fix_attempted={shape_fix_attempted}"
            )
        solids.append({"shape": solid, "volume_mm3": volume, "valid": valid,
                       "raw_solid_valid": raw_solid_valid, "shape_fix_attempted": shape_fix_attempted})

    return solids, {
        "input_faces": sum(1 for _ in iter_shapes(raw_shape, TopAbs_FACE)),
        "sewn_shells": len(shells),
        "free_edges": sewing.NbFreeEdges(),
        "multiple_edges": sewing.NbMultipleEdges(),
        "contiguous_edges": sewing.NbContigousEdges(),
        "solids_valid": all(row["valid"] for row in solids),
        "solid_volumes_mm3": [row["volume_mm3"] for row in solids],
        "total_solid_volume_mm3": sum(row["volume_mm3"] for row in solids),
    }


def iter_shapes(shape, shape_type):
    explorer = TopExp_Explorer(shape, shape_type)
    while explorer.More():
        yield explorer.Current()
        explorer.Next()


def make_compound(shapes):
    compound = TopoDS_Compound()
    builder = BRep_Builder()
    builder.MakeCompound(compound)
    for shape in shapes:
        builder.Add(compound, shape)
    return compound


def shape_type_count(shape, shape_type):
    return sum(1 for _ in iter_shapes(shape, shape_type))


def unify_female_coplanar_faces(shape, linear_tolerance_mm=1e-7, angular_tolerance_rad=1e-7):
    """Merge coplanar female STL facets only when the resulting B-Rep stays valid."""
    before_faces = shape_type_count(shape, TopAbs_FACE)
    before_volume = volume_of_solid(TopoDS.Solid(shape))
    unifier = ShapeUpgrade_UnifySameDomain(shape, True, True, False)
    unifier.SetLinearTolerance(linear_tolerance_mm)
    unifier.SetAngularTolerance(angular_tolerance_rad)
    unifier.Build()
    candidate = unifier.Shape()
    after_faces = shape_type_count(candidate, TopAbs_FACE) if not candidate.IsNull() else 0
    after_volume = volume_of_solid(TopoDS.Solid(candidate)) if not candidate.IsNull() else 0.0
    valid = not candidate.IsNull() and BRepCheck_Analyzer(candidate).IsValid()
    diagnostics = {
        "attempted": True,
        "accepted": bool(valid),
        "linear_tolerance_mm": linear_tolerance_mm,
        "angular_tolerance_rad": angular_tolerance_rad,
        "faces_before": before_faces,
        "faces_after": after_faces,
        "female_brep_volume_before_mm3": before_volume,
        "female_brep_volume_after_mm3": after_volume,
        "female_brep_volume_delta_mm3": after_volume - before_volume,
        "candidate_valid": bool(valid),
        "fallback_reason": None if valid else "COPLANAR_UNIFICATION_OUTPUT_FAILED_BREPCHECK",
    }
    return (candidate if valid else shape), diagnostics


def make_pose_transform(matrix_rows):
    transform = gp_Trsf()
    transform.SetValues(
        float(matrix_rows[0][0]), float(matrix_rows[0][1]), float(matrix_rows[0][2]), float(matrix_rows[0][3]),
        float(matrix_rows[1][0]), float(matrix_rows[1][1]), float(matrix_rows[1][2]), float(matrix_rows[1][3]),
        float(matrix_rows[2][0]), float(matrix_rows[2][1]), float(matrix_rows[2][2]), float(matrix_rows[2][3]),
    )
    return transform


def classify_result(result_shape, solids, total_volume):
    if solids and total_volume > VOLUME_EPSILON_MM3:
        if all(BRepCheck_Analyzer(solid).IsValid() for solid in solids):
            return "VOLUMETRIC_INTERFERENCE"
        return "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    face_count = sum(1 for _ in iter_shapes(result_shape, TopAbs_FACE)) if not result_shape.IsNull() else 0
    edge_count = sum(1 for _ in iter_shapes(result_shape, TopAbs_EDGE)) if not result_shape.IsNull() else 0
    if face_count or edge_count:
        return "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"
    return "EMPTY_NO_INTERSECTION"


def clip_female_to_male_key_bounds(female_shape, male_key_shape, padding_mm, boolean_fuzzy_mm):
    """Clip the female B-Rep to a padded AABB that fully contains one male key."""
    started = time.perf_counter()
    if padding_mm <= 0:
        raise ValueError("Local key-window padding must be strictly positive")

    bounds = Bnd_Box()
    BRepBndLib.AddOptimal_s(male_key_shape, bounds, False, False)
    limits = bounds.Get()
    read_limit = lambda value: value() if callable(value) else value
    xmin, ymin, zmin, xmax, ymax, zmax = [
        read_limit(value)
        for value in (limits.Xmin, limits.Ymin, limits.Zmin, limits.Xmax, limits.Ymax, limits.Zmax)
    ]
    padded_bounds = (xmin - padding_mm, ymin - padding_mm, zmin - padding_mm,
                     xmax + padding_mm, ymax + padding_mm, zmax + padding_mm)
    local_box = BRepPrimAPI_MakeBox(
        gp_Pnt(padded_bounds[0], padded_bounds[1], padded_bounds[2]),
        gp_Pnt(padded_bounds[3], padded_bounds[4], padded_bounds[5]),
    ).Shape()
    if local_box.IsNull() or not BRepCheck_Analyzer(local_box).IsValid():
        raise RuntimeError("Local key-window box is null or invalid")

    arguments = List_TopoDS_Shape()
    arguments.Append(female_shape)
    tools = List_TopoDS_Shape()
    tools.Append(local_box)
    clip = BRepAlgoAPI_Common()
    clip.SetArguments(arguments)
    clip.SetTools(tools)
    clip.SetNonDestructive(True)
    clip.SetFuzzyValue(boolean_fuzzy_mm)
    clip.SetRunParallel(False)
    clip.Build()
    if not clip.IsDone():
        raise RuntimeError("Open CASCADE did not complete the local female-window Common")
    candidate = clip.Shape()
    if candidate.IsNull() or not BRepCheck_Analyzer(candidate).IsValid():
        raise RuntimeError("Local female-window B-Rep is null or invalid")
    candidate_solids = extract_solids(candidate)
    if any(not BRepCheck_Analyzer(solid).IsValid() for solid in candidate_solids):
        raise RuntimeError("Local female-window contains an invalid solid")

    metadata = {
        "enabled": True,
        "applied": True,
        "method": "BRepAlgoAPI_Common(female, padded_AABB_of_complete_male_key)",
        "padding_mm": float(padding_mm),
        "male_key_bounds_mm": [float(value) for value in padded_bounds],
        "female_faces_before": sum(1 for _ in iter_shapes(female_shape, TopAbs_FACE)),
        "female_local_faces": sum(1 for _ in iter_shapes(candidate, TopAbs_FACE)),
        "female_local_solids": len(candidate_solids),
        "female_local_shape_valid": True,
        "elapsed_clip_seconds": time.perf_counter() - started,
        "geometric_invariant": "The padded AABB contains the entire male key; clipping the female to that box cannot remove any point of the male/female intersection.",
    }
    return candidate, metadata

def load_case_references():
    combined = json.loads(COMBINED_REPORT.read_text(encoding="utf-8"))
    manifold = json.loads(MANIFOLD_REPORT.read_text(encoding="utf-8"))
    combined_lookup = {}
    manifold_lookup = {}
    for template in combined["templates"]:
        key = tuple(template["representative_interface"])
        for case in template["cases"]:
            combined_lookup[(key, case["case_id"])] = case
    for template in manifold["templates"]:
        key = tuple(template["representative_interface"])
        for case in template["cases"]:
            manifold_lookup[(key, case["case_id"])] = case
    return combined, manifold, combined_lookup, manifold_lookup


def summarize_cases(rows, field):
    output = {}
    for key in sorted({row[field] for row in rows}):
        group = [row for row in rows if row[field] == key]
        output[key] = {
            "cases": len(group),
            "occt_robust_interferences": sum(row["open_cascade"]["classification"] == "VOLUMETRIC_INTERFERENCE" for row in group),
            "occt_empty_cases": sum(row["open_cascade"]["classification"] == "EMPTY_NO_INTERSECTION" for row in group),
            "occt_contact_or_topology_cases": sum(row["open_cascade"]["classification"] == "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY" for row in group),
            "occt_uncertain_positive_cases": sum(row["open_cascade"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN" for row in group),
            "occt_boolean_failures": sum(row["open_cascade"]["classification"] == "BOOLEAN_FAILED" for row in group),
            "manifold_robust_interferences": sum(row.get("manifold_solver", {}).get("classification") == "VOLUMETRIC_INTERFERENCE" for row in group),
        }
    return output


def run(args):
    workspace = Path(args.workspace).resolve() if args.workspace else Path(tempfile.mkdtemp(prefix="mecanum-occt-"))
    workspace.mkdir(parents=True, exist_ok=True)
    manifest_path = Path(args.manifest).resolve() if args.manifest else workspace / "manifest.json"

    if not args.skip_export:
        command = [args.blender, "-b", "-t", str(args.blender_threads), "--python", str(EXPORT_STAGE), "--", str(workspace)]
        print("EXPORT_COMMAND", " ".join(command), flush=True)
        subprocess.run(command, cwd=ROOT, check=True)
        manifest_path = workspace / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Input manifest not found: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    combined_report, manifold_report, combined_lookup, manifold_lookup = load_case_references()
    if not manifest.get("source_scene_unchanged"):
        raise RuntimeError("Blender source scene hash check failed during export")
    if manifest["counts"]["pose_transform_cases"] != 140:
        raise RuntimeError("Expected 140 exported pose transforms")

    selected_templates = [
        template for template in manifest["templates"]
        if args.template_index is None or template["template_index"] == args.template_index
    ]
    if not selected_templates:
        raise ValueError(f"No manifest template matches --template-index {args.template_index}")

    selected_case_ids = set(args.case_id or [])
    if args.case_limit:
        all_ids = [case["case_id"] for template in selected_templates for dstate in template["dimension_states"] for case in dstate["pose_cases"]]
        selected_case_ids.update(all_ids[: args.case_limit])

    rows = []
    input_rows = []
    checkpoint_path = Path(args.checkpoint_jsonl).resolve() if args.checkpoint_jsonl else None
    if checkpoint_path:
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        checkpoint_path.write_text("", encoding="utf-8")
    total_started = time.perf_counter()
    total_processed = 0
    target_cases = sum(
        1
        for template in selected_templates
        for dimension in template["dimension_states"]
        for pose_case in dimension["pose_cases"]
        if not selected_case_ids or pose_case["case_id"] in selected_case_ids
    )

    for template in selected_templates:
        representative = tuple(template["representative_interface"])
        print(f"OCCT_TEMPLATE_START {template['template_index']}/4 {representative}", flush=True)
        for dimension in template["dimension_states"]:
            selected_pose_cases = [
                pose_case for pose_case in dimension["pose_cases"]
                if not selected_case_ids or pose_case["case_id"] in selected_case_ids
            ]
            if not selected_pose_cases:
                continue
            male_path = Path(dimension["male_stl"])
            female_path = Path(dimension["female_base_stl"])
            if sha256(male_path) != dimension["male_sha256"] or sha256(female_path) != dimension["female_base_sha256"]:
                raise RuntimeError(f"STL input SHA-256 mismatch for {representative} / {dimension['dimension_state_id']}")

            rebuild_started = time.perf_counter()
            male_solids, male_rebuild = rebuild_closed_solids(male_path, 9, args.sewing_tolerance_mm)
            female_solids, female_rebuild = rebuild_closed_solids(female_path, 1, args.sewing_tolerance_mm)
            if len(female_solids) != 1:
                raise RuntimeError(f"Expected one female plate B-Rep solid for {representative}")
            if not male_rebuild["solids_valid"] or not female_rebuild["solids_valid"]:
                raise RuntimeError(f"B-Rep input validation failed for {representative}")
            female_base = female_solids[0]["shape"]
            female_unification = {"attempted": False, "accepted": False, "fallback_reason": "OPTION_DISABLED"}
            if getattr(args, "unify_female_coplanar_faces", False):
                female_base, female_unification = unify_female_coplanar_faces(female_base)
                print(
                    f"OCCT_FEMALE_UNIFY {representative} {dimension['dimension_state_id']} "
                    f"accepted={female_unification['accepted']} "
                    f"faces={female_unification['faces_before']}->{female_unification['faces_after']}",
                    flush=True,
                )
            male_rel_volume = abs(male_rebuild["total_solid_volume_mm3"] - dimension["male_mesh_volume_mm3"]) / max(dimension["male_mesh_volume_mm3"], 1e-12)
            female_rel_volume = abs(female_rebuild["total_solid_volume_mm3"] - dimension["female_mesh_volume_mm3"]) / max(dimension["female_mesh_volume_mm3"], 1e-12)
            rebuild_seconds = time.perf_counter() - rebuild_started
            input_row = {
                "representative_interface": list(representative),
                "dimension_state_id": dimension["dimension_state_id"],
                "male_stl": str(male_path),
                "female_stl": str(female_path),
                "male_stl_sha256": dimension["male_sha256"],
                "female_stl_sha256": dimension["female_base_sha256"],
                "male_rebuild": male_rebuild,
                "female_rebuild": female_rebuild,
                "female_coplanar_unification": female_unification,
                "male_brep_to_blender_mesh_relative_volume_delta": male_rel_volume,
                "female_brep_to_blender_mesh_relative_volume_delta": female_rel_volume,
                "reconstruction_seconds": rebuild_seconds,
            }
            input_rows.append(input_row)
            if male_rel_volume > args.max_input_relative_volume_delta or female_rel_volume > args.max_input_relative_volume_delta:
                raise RuntimeError(
                    f"STL→B-Rep volume reconstruction drift exceeds threshold for {representative}/{dimension['dimension_state_id']}: "
                    f"male={male_rel_volume:.6%}, female={female_rel_volume:.6%}"
                )

            for pose_case in selected_pose_cases:
                boolean_started = time.perf_counter()
                exact_ref = combined_lookup[(representative, pose_case["case_id"])]
                manifold_ref = manifold_lookup[(representative, pose_case["case_id"])]
                manifold_volume = float(manifold_ref["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"])
                exact_volume = float(exact_ref["intersection"]["absolute_component_volume_sum_mm3"])
                try:
                    transform = make_pose_transform(pose_case["pose_matrix_world_delta_mm"])
                    posed_female = BRepBuilderAPI_Transform(female_base, transform, True).Shape()
                    if posed_female.IsNull() or not BRepCheck_Analyzer(posed_female).IsValid():
                        raise RuntimeError("Rigidly transformed female B-Rep is invalid")

                    # Intersect each of the nine physically separate male key solids with
                    # the female plate independently. A single Common over their Compound
                    # can trigger pathological OCCT topology work near tangencies and may
                    # return invalid / signed-volume components. Keep every key result visible.
                    result_shapes = []
                    solid_rows = []
                    male_key_results = []
                    for male_index, male_item in enumerate(male_solids, start=1):
                        key_boolean_started = time.perf_counter()
                        print(f"OCCT_KEY_START {pose_case['case_id']} {male_index}/9", flush=True)
                        key_female_shape = posed_female
                        female_window_metadata = {
                            "enabled": bool(args.clip_female_to_male_key_bounds),
                            "applied": False,
                            "fallback_reason": "OPTION_DISABLED" if not args.clip_female_to_male_key_bounds else None,
                        }
                        if args.clip_female_to_male_key_bounds:
                            try:
                                key_female_shape, female_window_metadata = clip_female_to_male_key_bounds(
                                    posed_female,
                                    male_item["shape"],
                                    args.local_bounds_padding_mm,
                                    args.boolean_fuzzy_mm,
                                )
                            except Exception as window_error:
                                female_window_metadata = {
                                    "enabled": True,
                                    "applied": False,
                                    "fallback_reason": repr(window_error),
                                    "padding_mm": args.local_bounds_padding_mm,
                                }
                        common_arguments = List_TopoDS_Shape()
                        common_arguments.Append(male_item["shape"])
                        common_tools = List_TopoDS_Shape()
                        common_tools.Append(key_female_shape)
                        common = BRepAlgoAPI_Common()
                        common.SetArguments(common_arguments)
                        common.SetTools(common_tools)
                        # Preserve the shared male/female source B-Reps across all nine
                        # key operations and all pose cases in this dimension state.
                        common.SetNonDestructive(True)
                        common.SetFuzzyValue(args.boolean_fuzzy_mm)
                        common.SetRunParallel(False)
                        common.Build()
                        if not common.IsDone():
                            raise RuntimeError(f"Open CASCADE Common did not complete for male key solid {male_index}")
                        key_result_shape = common.Shape()
                        if key_result_shape.IsNull():
                            raise RuntimeError(f"Open CASCADE Common returned a null shape for male key solid {male_index}")
                        key_result_solids = extract_solids(key_result_shape)
                        key_solid_rows = []
                        for solid in key_result_solids:
                            raw_signed_volume = volume_of_solid(solid)
                            orientation_normalized = raw_signed_volume < -VOLUME_EPSILON_MM3
                            if orientation_normalized:
                                # Reverse only the Boolean result solid: geometry and inputs stay unchanged.
                                solid.Reverse()
                            volume = volume_of_solid(solid)
                            valid = BRepCheck_Analyzer(solid).IsValid()
                            key_solid_rows.append({
                                "valid": valid,
                                "volume_mm3": volume,
                                "raw_signed_volume_mm3": raw_signed_volume,
                                "orientation_normalized": orientation_normalized,
                            })
                            solid_rows.append({
                                "male_key_solid_index": male_index,
                                "valid": valid,
                                "volume_mm3": volume,
                                "raw_signed_volume_mm3": raw_signed_volume,
                                "orientation_normalized": orientation_normalized,
                            })
                        key_total_volume = sum(row["volume_mm3"] for row in key_solid_rows)
                        key_classification = classify_result(key_result_shape, key_result_solids, key_total_volume)
                        if key_classification == "VOLUMETRIC_INTERFERENCE" and not all(row["valid"] for row in key_solid_rows):
                            key_classification = "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
                        result_shapes.append(make_compound(key_result_solids) if key_result_solids else key_result_shape)
                        key_elapsed = time.perf_counter() - key_boolean_started
                        male_key_results.append({
                            "male_key_solid_index": male_index,
                            "female_local_window": female_window_metadata,
                            "classification": key_classification,
                            "intersection_volume_mm3": key_total_volume,
                            "result_solid_components": len(key_solid_rows),
                            "solid_components": key_solid_rows,
                            "all_result_solids_valid": all(row["valid"] for row in key_solid_rows),
                            "elapsed_boolean_seconds": key_elapsed,
                        })
                        print(
                            f"OCCT_KEY_PROGRESS {pose_case['case_id']} {male_index}/9 "
                            f"{key_classification} V={key_total_volume:.8g} mm3 BRep={key_elapsed:.2f}s",
                            flush=True,
                        )

                    result_shape = make_compound(result_shapes)
                    result_valid = BRepCheck_Analyzer(result_shape).IsValid()
                    result_solids = extract_solids(result_shape)
                    total_volume = sum(row["volume_mm3"] for row in solid_rows)
                    classification = classify_result(result_shape, result_solids, total_volume)
                    if classification == "VOLUMETRIC_INTERFERENCE" and not all(row["valid"] for row in solid_rows):
                        classification = "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
                    result = {
                        "case_id": pose_case["case_id"],
                        "representative_interface": list(representative),
                        "dimension_state_id": pose_case["dimension_state_id"],
                        "pose_state_id": pose_case["pose_state_id"],
                        "analytical_clearances_mm": pose_case["analytical_clearances_mm"],
                        "open_cascade": {
                            "kernel": "Open CASCADE Technology",
                            "operation": "BRepAlgoAPI_Common",
                            "fuzzy_tolerance_mm": args.boolean_fuzzy_mm,
                            "female_coplanar_unification": female_unification,
                            "orientation_normalized_components": sum(row["orientation_normalized"] for row in solid_rows),
                            "result_valid": result_valid,
                            "kernel_is_done": True,
                            "classification": classification,
                            "intersection_volume_mm3": total_volume,
                            "result_solid_components": len(solid_rows),
                            "solid_components": solid_rows,
                            "male_key_boolean_operations": len(male_key_results),
                            "male_key_results": male_key_results,
                            "male_key_boolean_elapsed_seconds": sum(row["elapsed_boolean_seconds"] for row in male_key_results),
                            "all_result_solids_valid": all(row["valid"] for row in solid_rows),
                        },
                        "exact_solver": {"classification": exact_ref["classification"], "volume_mm3": exact_volume},
                        "manifold_solver": {"classification": manifold_ref["manifold_solver"]["classification"], "volume_mm3": manifold_volume},
                        "occt_vs_manifold_classification_agreement": classification == manifold_ref["manifold_solver"]["classification"],
                        "occt_vs_exact_classification_agreement": classification == exact_ref["classification"],
                        "occt_vs_manifold_volume_delta_mm3": abs(total_volume - manifold_volume),
                        "occt_vs_manifold_relative_volume_delta": abs(total_volume - manifold_volume) / max(manifold_volume, args.volume_comparison_floor_mm3),
                        "occt_vs_exact_volume_delta_mm3": abs(total_volume - exact_volume),
                        "elapsed_boolean_seconds": time.perf_counter() - boolean_started,
                    }
                except Exception as error:
                    result = {
                        "case_id": pose_case["case_id"],
                        "representative_interface": list(representative),
                        "dimension_state_id": pose_case["dimension_state_id"],
                        "pose_state_id": pose_case["pose_state_id"],
                        "analytical_clearances_mm": pose_case["analytical_clearances_mm"],
                        "open_cascade": {"kernel": "Open CASCADE Technology", "operation": "BRepAlgoAPI_Common", "classification": "BOOLEAN_FAILED", "error": repr(error)},
                        "exact_solver": {"classification": exact_ref["classification"], "volume_mm3": exact_volume},
                        "manifold_solver": {"classification": manifold_ref["manifold_solver"]["classification"], "volume_mm3": manifold_volume},
                        "occt_vs_manifold_classification_agreement": False,
                        "occt_vs_exact_classification_agreement": False,
                        "elapsed_boolean_seconds": time.perf_counter() - boolean_started,
                    }
                rows.append(result)
                if checkpoint_path:
                    with checkpoint_path.open("a", encoding="utf-8") as checkpoint_stream:
                        checkpoint_stream.write(json.dumps(result, separators=(",", ":")) + "\n")
                total_processed += 1
                if total_processed % args.progress_every == 0 or total_processed == target_cases:
                    print(
                        f"OCCT_PROGRESS {total_processed}/{target_cases} "
                        f"{result['case_id']} {result['open_cascade']['classification']} "
                        f"V={result['open_cascade'].get('intersection_volume_mm3', 0.0):.8g} mm3 "
                        f"BRep={result['elapsed_boolean_seconds']:.2f}s",
                        flush=True,
                    )

    robust = [row for row in rows if row["open_cascade"]["classification"] == "VOLUMETRIC_INTERFERENCE"]
    empty = [row for row in rows if row["open_cascade"]["classification"] == "EMPTY_NO_INTERSECTION"]
    contact = [row for row in rows if row["open_cascade"]["classification"] == "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"]
    uncertain = [row for row in rows if row["open_cascade"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"]
    failed = [row for row in rows if row["open_cascade"]["classification"] == "BOOLEAN_FAILED"]
    manifold_agree = sum(row.get("occt_vs_manifold_classification_agreement", False) for row in rows)
    exact_agree = sum(row.get("occt_vs_exact_classification_agreement", False) for row in rows)
    positive_with_manifold = [row for row in rows if row["open_cascade"]["classification"] == "VOLUMETRIC_INTERFERENCE" and row.get("manifold_solver", {}).get("classification") == "VOLUMETRIC_INTERFERENCE"]
    positive_deltas = [row["occt_vs_manifold_volume_delta_mm3"] for row in positive_with_manifold]
    report = {
        "audit": "compact_v2_mecanum_opencascade_boolean_refinement_v1",
        "status": "OPEN_CASCADE_THIRD_KERNEL_REFINEMENT_COMPLETED_GEOMETRY_ONLY" if len(rows) == manifest["counts"]["pose_transform_cases"] and not failed else "OPEN_CASCADE_THIRD_KERNEL_REFINEMENT_PARTIAL_OR_WITH_FAILURES",
        "kernel": {
            "name": "Open CASCADE Technology",
            "python_binding": "cadquery-ocp",
            "python_binding_version": importlib.metadata.version("cadquery-ocp"),
            "vtk_dependency_version": importlib.metadata.version("vtk"),
            "algorithm": "BRepAlgoAPI_Common",
            "boolean_strategy": "one Common per male key solid; empty constructor; SetArguments/SetTools; SetNonDestructive(True); numerical options before one Build()",
            "mesh_reconstruction": "StlAPI_Reader → BRepBuilderAPI_Sewing → BRepBuilderAPI_MakeSolid → ShapeFix_Solid",
            "input_mesh_format": "ASCII STL, 9 decimal places, units mm",
            "sewing_tolerance_mm": args.sewing_tolerance_mm,
            "boolean_fuzzy_tolerance_mm": args.boolean_fuzzy_mm,
        },
        "local_key_windowing": {
            "enabled": bool(args.clip_female_to_male_key_bounds),
            "padding_mm": args.local_bounds_padding_mm if args.clip_female_to_male_key_bounds else None,
            "method": "For each key, Common(female, padded AABB(key)) precedes Common(key, local_female_patch).",
            "geometric_invariant": "The AABB is computed from the complete male key and expanded by a positive margin; it contains the whole key, so the exact common region is not truncated.",
            "fallback": "If the local female patch is invalid or its clipping Common fails, the runner falls back to the complete posed female B-Rep and records the reason.",
        },
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256": manifest["source_scene_sha256_after"],
        "source_scene_unchanged": manifest["source_scene_unchanged"] and sha256(SCENE) == manifest["source_scene_sha256_after"],
        "source_input_manifest": str(manifest_path),
        "source_input_manifest_sha256": sha256(manifest_path),
        "source_combined_report": str(COMBINED_REPORT.relative_to(ROOT)),
        "source_manifold_report": str(MANIFOLD_REPORT.relative_to(ROOT)),
        "scope": {
            "interfaces": manifest["counts"]["interfaces"],
            "unique_mesh_pair_templates": manifest["counts"]["unique_mesh_pair_templates"],
            "interfaces_covered_by_templates": manifest["counts"]["interfaces_covered_by_templates"],
            "key_sites": manifest["counts"]["key_sites"],
            "dimension_states": manifest["counts"]["dimension_states"],
            "pose_states": manifest["counts"]["pose_states"],
            "cases_checked_by_open_cascade": len(rows),
            "cases_targeted": target_cases,
            "unique_male_stl_meshes_reconstructed": len(input_rows),
            "unique_female_stl_meshes_reconstructed": len(input_rows),
            "all_input_solids_valid": all(row["male_rebuild"]["solids_valid"] and row["female_rebuild"]["solids_valid"] for row in input_rows),
            "maximum_male_stl_to_brep_relative_volume_delta": max((row["male_brep_to_blender_mesh_relative_volume_delta"] for row in input_rows), default=0.0),
            "maximum_female_stl_to_brep_relative_volume_delta": max((row["female_brep_to_blender_mesh_relative_volume_delta"] for row in input_rows), default=0.0),
        },
        "counts": {
            "occt_robust_interference_cases": len(robust),
            "occt_empty_cases": len(empty),
            "occt_contact_or_topology_only_cases": len(contact),
            "occt_positive_topology_uncertain_cases": len(uncertain),
            "occt_boolean_failures": len(failed),
            "manifold_classification_agreements": manifold_agree,
            "exact_classification_agreements": exact_agree,
            "occt_vs_manifold_positive_shared_cases": len(positive_with_manifold),
            "occt_vs_manifold_positive_shared_median_volume_delta_mm3": sorted(positive_deltas)[len(positive_deltas)//2] if positive_deltas else None,
            "occt_vs_manifold_positive_shared_maximum_volume_delta_mm3": max(positive_deltas) if positive_deltas else None,
        },
        "occt_summary_by_dimension_state": summarize_cases(rows, "dimension_state_id"),
        "occt_summary_by_pose_state": summarize_cases(rows, "pose_state_id"),
        "cases_with_classification_disagreement_vs_manifold": [
            {"case_id": row["case_id"], "representative_interface": row["representative_interface"],
             "occt_classification": row["open_cascade"]["classification"],
             "occt_volume_mm3": row["open_cascade"].get("intersection_volume_mm3"),
             "manifold_classification": row.get("manifold_solver", {}).get("classification"),
             "manifold_volume_mm3": row.get("manifold_solver", {}).get("volume_mm3")}
            for row in rows if not row.get("occt_vs_manifold_classification_agreement", False)
        ],
        "input_reconstruction": input_rows,
        "cases": rows,
        "authorizations": {
            "third_party_cad_kernel_used": True,
            "all_140_cases_checked": len(rows) == 140,
            "all_input_solids_closed_and_valid": all(row["male_rebuild"]["solids_valid"] and row["female_rebuild"]["solids_valid"] for row in input_rows),
            "candidate_scene_unchanged": manifest["source_scene_unchanged"] and sha256(SCENE) == manifest["source_scene_sha256_after"],
            "continuous_tolerance_proof": False,
            "drawing_tolerances_selected": False,
            "manufacturing_fit_approved": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "Open CASCADE is a third-party CAD kernel, independent of Blender Boolean Exact and Manifold, but geometry is reconstructed from faceted ASCII STL; this validates the triangulated mesh geometry, not the original analytic CAD surfaces.",
            "Blender source mesh vertices are single-precision values; ASCII STL exports them in mm to nine decimal places without an additional binary-STL float32 quantization.",
            "Sewing tolerance and Boolean fuzzy tolerance are numerical kernel parameters, not drawing tolerances, fit allowances or manufacturing limits.",
            "Very small intersections near the kernel sewing/fuzzy tolerance may be classified differently; disagreements are retained explicitly and not silently resolved.",
            "Open CASCADE B-Rep Boolean results do not evaluate material, load, contact pressure, assembly force, elastic deformation, strength, fatigue, wear, surface finish, burrs, temperature or physical fit.",
            "The four mesh-pair templates are repeated across the 16 interfaces; no interface-specific local manufacturing variation is introduced.",
            "ROB-02 remains blocked; no tolerance, manufacturing, structural or loaded-operation release is granted.",
        ],
        "elapsed_total_seconds": time.perf_counter() - total_started,
    }
    output_path = Path(args.output_json).resolve() if args.output_json else OUTPUT
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("OCCT_FINAL_SUMMARY", json.dumps({"status": report["status"], "scope": report["scope"], "counts": report["counts"], "scene_unchanged": report["authorizations"]["candidate_scene_unchanged"], "report": str(output_path)}, indent=2), flush=True)

    if not args.keep_stl and not args.workspace:
        import shutil
        shutil.rmtree(workspace, ignore_errors=True)


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", help="Reusable temp directory for exported STL inputs; defaults to a new /tmp directory")
    parser.add_argument("--manifest", help="Use an existing Blender export manifest instead of exporting")
    parser.add_argument("--skip-export", action="store_true", help="Do not run the Blender export stage")
    parser.add_argument("--keep-stl", action="store_true", help="Keep exported STL files when using a temporary workspace")
    parser.add_argument("--blender", default="/snap/bin/blender")
    parser.add_argument("--blender-threads", type=int, default=2)
    parser.add_argument("--sewing-tolerance-mm", type=float, default=1e-6)
    parser.add_argument("--boolean-fuzzy-mm", type=float, default=1e-6)
    parser.add_argument("--max-input-relative-volume-delta", type=float, default=0.001)
    parser.add_argument("--volume-comparison-floor-mm3", type=float, default=1e-8)
    parser.add_argument("--progress-every", type=int, default=10)
    parser.add_argument("--checkpoint-jsonl", help="Append each completed case as one JSON line to this path; overwritten at run start")
    parser.add_argument("--output-json", help="Write the report to a caller-selected path instead of the default report")
    parser.add_argument("--unify-female-coplanar-faces", action="store_true", help="Merge coplanar female STL facets only when the result passes BRepCheck")
    parser.add_argument("--clip-female-to-male-key-bounds", action="store_true", help="Clip the posed female B-Rep to a padded AABB containing each complete male key before its per-key Common")
    parser.add_argument("--local-bounds-padding-mm", type=float, default=1.0, help="Positive margin around each male key for the local female Boolean window; default 1.0 mm")
    parser.add_argument("--template-index", type=int, choices=(1, 2, 3, 4), help="Restrict execution to one 1-based unique mesh-pair template")
    parser.add_argument("--case-id", action="append", help="Check only a named case_id (repeatable; all selected templates sharing that id are included)")
    parser.add_argument("--case-limit", type=int, default=0, help="Check only the first N manifest cases; 0 means all")
    return parser


if __name__ == "__main__":
    run(build_parser().parse_args())
