#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the 62/22 outer-race face-retainer screen."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from typing import Any
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
INPUT_SCENE = BASE / "compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"
SCENE = BASE / "compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_candidate_v1.blend"
PARENT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.json"
OUT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1_validation.json"
PREFIX = "OUTPUT_62_22_OUTER_RACE_RETAINER_ENVELOPE_V1 |"
EPS_MM = 0.001
RESIDUAL_MM3 = 0.05


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = [min(p[i] for p in pts) * 1000 for i in range(3)]
    hi = [max(p[i] for p in pts) * 1000 for i in range(3)]
    return {"min": lo, "max": hi, "dimensions": [hi[i] - lo[i] for i in range(3)]}


def mesh_topology(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    unseen = set(bm.verts); components = 0
    while unseen:
        components += 1; stack = [unseen.pop()]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other); stack.append(other)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    boundary = sum(edge.is_boundary for edge in bm.edges)
    volume = (bm.calc_volume(signed=True) if bm.faces else 0.0) * obj.matrix_world.to_3x3().determinant() * 1e9
    result = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
              "connected_components": components, "nonmanifold_edges": nonmanifold,
              "boundary_edges": boundary, "signed_world_volume_mm3": volume,
              "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0}
    bm.free(); return result


def overlap_dimensions(a: dict[str, list[float]], b: dict[str, list[float]]) -> list[float]:
    return [min(a["max"][i], b["max"][i]) - max(a["min"][i], b["min"][i]) for i in range(3)]


def exact_intersection_volume(a: bpy.types.Object, b: bpy.types.Object) -> float:
    probe = a.copy(); probe.data = a.data.copy(); bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new("INDEPENDENT_REOPEN_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"; modifier.solver = "EXACT"; modifier.object = b
    bpy.ops.object.select_all(action="DESELECT"); probe.select_set(True); bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        return abs(mesh_topology(probe)["signed_world_volume_mm3"])
    finally:
        bpy.data.objects.remove(probe, do_unlink=True); bpy.context.view_layer.update()


def main() -> None:
    parent = json.loads(PARENT_REPORT.read_text(encoding="utf-8"))
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    input_hash = sha256(INPUT_SCENE); scene_hash = sha256(SCENE)
    if input_hash != parent["candidate_scene"]["sha256"]:
        raise RuntimeError("Upstream housing scene hash changed")
    if scene_hash != report["candidate_scene"]["sha256"]:
        raise RuntimeError("Retainer scene hash does not match builder report")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))

    cap_records = []; exact_checks = 0; skipped_checks = 0; near_contacts = 0; max_volume = 0.0
    positive = []; boolean_errors = []; face_alignment_errors = []
    bearing_lookup = {(x["platform"], x["shaft_code"], x["side"]): x for x in parent["bearing_envelopes"]}
    for row in report["geometry"]:
        name = row["retainer_object"]
        cap = bpy.data.objects.get(name)
        if cap is None:
            raise RuntimeError(f"Missing retainer mesh: {name}")
        topo = mesh_topology(cap); bb = bbox_mm(cap)
        if not topo["closed_manifold"] or topo["connected_components"] != 1 or topo["signed_world_volume_mm3"] <= 0:
            raise RuntimeError(f"Retainer topology invalid: {name}: {topo}")
        if cap.get("fastener_selected") is not False or cap.get("retention_capacity_validated") is not False:
            raise RuntimeError(f"Decision metadata unsafe on {name}")
        if cap.get("clearance_hole_count") != 4 or cap.get("clearance_hole_diameter_mm") != 3.4:
            raise RuntimeError(f"Hole pattern metadata mismatch: {name}")
        if abs(bb["dimensions"][1] - 1.2) > 0.002:
            raise RuntimeError(f"Retainer thickness mismatch: {name}: {bb['dimensions']}")

        bearing = bearing_lookup[(row["platform"], row["shaft_code"], row["side"])]
        face_y = float(row["placement"]["bearing_outer_face_y_mm"])
        outward = int(row["placement"]["outward_direction_y"])
        cap_face = bb["min"][1] if outward > 0 else bb["max"][1]
        face_error = abs(cap_face - face_y)
        if face_error > EPS_MM:
            face_alignment_errors.append({"retainer": name, "face_error_mm": face_error})

        checks = []
        for source_check in row["clearance_checks"]:
            neighbor = bpy.data.objects.get(source_check["neighbor"])
            if neighbor is None:
                raise RuntimeError(f"Missing neighbor in reopened scene: {source_check['neighbor']}")
            dims = overlap_dimensions(bb, bbox_mm(neighbor))
            if all(value > EPS_MM for value in dims):
                exact_checks += 1
                try:
                    volume = exact_intersection_volume(cap, neighbor)
                    max_volume = max(max_volume, volume)
                    state = "NO_POSITIVE_VOLUME_INTERSECTION" if volume <= 1e-4 else (
                        "NUMERIC_RESIDUAL_WITHIN_CEILING" if volume <= RESIDUAL_MM3 else "POSITIVE_INTERSECTION")
                    if volume > RESIDUAL_MM3:
                        positive.append({"retainer": name, "neighbor": neighbor.name, "volume_mm3": volume})
                    checks.append({"neighbor": neighbor.name, "classification": state,
                                   "volume_mm3": volume, "aabb_overlap_dimensions_mm": dims})
                except Exception as exc:
                    boolean_errors.append({"retainer": name, "neighbor": neighbor.name,
                                           "error": f"{type(exc).__name__}: {exc}"})
            else:
                skipped_checks += 1
                near_contact = all(value >= -EPS_MM for value in dims) and any(value <= EPS_MM for value in dims)
                state = "AABB_SUBTOLERANCE_CONTACT" if near_contact else "AABB_DISJOINT"
                if near_contact:
                    near_contacts += 1
                checks.append({"neighbor": neighbor.name, "classification": state,
                               "aabb_overlap_dimensions_mm": dims})
        cap_records.append({"retainer": name, "topology": topo, "world_bbox_mm": bb,
                            "bearing_face_alignment_error_mm": face_error,
                            "neighbor_checks": checks})

    expected = len(report["geometry"])
    if expected != 16 or len(cap_records) != expected:
        raise RuntimeError(f"Expected 16 retainer meshes, got {len(cap_records)}")
    if face_alignment_errors or positive or boolean_errors:
        raise RuntimeError(f"Independent geometry validation failed: face={face_alignment_errors}, positive={positive}, errors={boolean_errors}")

    result = {
        "audit": "compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1_independent_reopen_validation",
        "date": "2026-12-31",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_FASTENER_AND_RETENTION_OPEN",
        "source_hashes": {"input_housing_scene_sha256": input_hash, "input_housing_scene_unchanged": sha256(INPUT_SCENE) == input_hash,
                          "retainer_scene_sha256": scene_hash, "retainer_scene_matches_builder_report": True},
        "retainer_meshes": {"count": expected, "all_closed_single_component_manifold": all(x["topology"]["closed_manifold"] and x["topology"]["connected_components"] == 1 for x in cap_records),
                            "all_face_alignment_errors_within_0_001mm": not face_alignment_errors,
                            "records": cap_records},
        "clearance_recheck": {"exact_boolean_checks": exact_checks, "aabb_disjoint_checks": skipped_checks-near_contacts,
                              "aabb_subtolerance_contact_checks": near_contacts,
                              "aabb_positive_overlap_epsilon_mm": EPS_MM, "maximum_exact_intersection_volume_mm3": max_volume,
                              "positive_intersections_over_0_05mm3": len(positive), "boolean_errors": len(boolean_errors),
                              "all_clear_within_residual_ceiling": not positive and not boolean_errors},
        "limitations": ["AABB sub-tolerance contacts are not treated as volumetric intersections; no manufacturing tolerance is inferred.",
                        "The 3 mm radial face overlap is an envelope calculation, not a verified SKF outer-ring contact band.",
                        "Screw head, thread engagement, tool access, plate strength and retention capacity are not validated.",
                        "No bearing fit, housing fit, shaft retention, load, FEA, physical test or manufacturing release is established."]}
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "retainer_meshes": expected,
                      "exact_boolean_checks": exact_checks, "aabb_disjoint_checks": skipped_checks-near_contacts,
                      "aabb_subtolerance_contacts": near_contacts,
                      "maximum_exact_intersection_volume_mm3": max_volume,
                      "all_clear": result["clearance_recheck"]["all_clear_within_residual_ceiling"]}, indent=2))


if __name__ == "__main__":
    main()
