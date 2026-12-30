#!/usr/bin/env python3
"""Reopen and independently verify the saved output-shaft passage candidate."""
from __future__ import annotations
import hashlib
import importlib.util
import json
from pathlib import Path
import bpy

ROOT = Path.cwd()
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_split_wheel_module_outboard_extension_candidate_v1.blend"
CANDIDATE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_base_passage_bottom_doubler_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1_validation.json"
HELPER = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_closed_base_solids_candidate_v1.py"
THRESHOLD_MM3 = 1e-4


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location("closed_base_helper_validation", HELPER)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load base-solid Boolean helper")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    source_hash = sha256(SOURCE)
    candidate_hash = sha256(CANDIDATE)
    if source_hash != report["source_scene_sha256_before"] or source_hash != report["source_scene_sha256_after"]:
        raise RuntimeError("Source scene hash does not match the builder report")
    if candidate_hash != report["candidate_scene_sha256"]:
        raise RuntimeError("Candidate scene hash does not match the builder report")
    helper = load_helper()
    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE))
    bpy.context.view_layer.update()

    rails = []
    for row in report["candidate_rails"]:
        obj = bpy.data.objects.get(row["base"])
        if obj is None or obj.type != "MESH":
            raise RuntimeError(f"Candidate rail missing: {row['base']}")
        topology = helper.topology(obj)
        if not (topology["closed_manifold"] and topology["connected_components"] == 1 and topology["nonmanifold_edges"] == 0 and topology["boundary_edges"] == 0):
            raise RuntimeError(f"Reopened candidate rail topology failed: {row['base']} {topology}")
        if obj.get("geometry_candidate") != "OUTPUT_SHAFT_OPEN_NOTCH_D24_BOTTOM_DOUBLER_V1":
            raise RuntimeError(f"Candidate geometry metadata missing: {row['base']}")
        rails.append({"base": row["base"], "topology": topology, "candidate_metadata_present": True})

    shafts = []
    for row in report["shaft_base_pairs"]:
        shaft = bpy.data.objects.get(row["shaft"])
        base = bpy.data.objects.get(row["base"])
        if shaft is None or base is None:
            raise RuntimeError(f"Shaft/base object missing after reopen: {row['shaft']} / {row['base']}")
        result = helper.boolean_intersection_volume_mm3(shaft, base)
        volume = float(result.get("intersection_volume_mm3", 0.0))
        if volume > THRESHOLD_MM3:
            raise RuntimeError(f"Positive shaft/base intersection after reopen: {row['shaft']} {volume}")
        shafts.append({"shaft": row["shaft"], "base": row["base"], "intersection_volume_mm3": volume, "classification": result.get("classification")})

    result = {
        "audit": "compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1_validation",
        "source_scene_sha256": source_hash,
        "candidate_scene": str(CANDIDATE.relative_to(ROOT)),
        "candidate_scene_sha256": candidate_hash,
        "candidate_scene_reopened_in_blender": True,
        "candidate_scene_object_count": len(bpy.data.objects),
        "candidate_rails": rails,
        "shaft_intersection_checks": shafts,
        "all_four_rails_single_component_closed_manifold": len(rails) == 4 and all(row["topology"]["closed_manifold"] and row["topology"]["connected_components"] == 1 for row in rails),
        "all_eight_shaft_intersections_removed": len(shafts) == 8 and all(row["intersection_volume_mm3"] <= THRESHOLD_MM3 for row in shafts),
        "source_scene_unchanged": source_hash == report["source_scene_sha256_before"],
        "ROB-02": "BLOCKED",
        "MOB-01": "BLOCKED",
        "structural_release": False,
        "manufacturing_release": False,
        "loaded_operation": False,
    }
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "candidate_scene_reopened": result["candidate_scene_reopened_in_blender"],
        "rails_closed_manifold": result["all_four_rails_single_component_closed_manifold"],
        "shafts_clear": result["all_eight_shaft_intersections_removed"],
        "source_unchanged": result["source_scene_unchanged"],
        "object_count": result["candidate_scene_object_count"],
    }, indent=2))


if __name__ == "__main__":
    main()
