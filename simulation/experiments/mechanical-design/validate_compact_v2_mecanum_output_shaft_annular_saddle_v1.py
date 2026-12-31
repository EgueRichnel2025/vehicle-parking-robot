#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the integrated annular saddle candidate."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from typing import Any
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_annular_saddle_candidate_v1.blend"
INPUT_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.json"
OUT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1_validation.json"
SHAFT_PREFIX = "CONTINUOUS_OUTPUT_SHAFT |"
RING_PREFIX = "MECANUM_OUTPUT_SHAFT_SUPPORT_RING_ENVELOPE_V1 |"
BASE_PREFIX = "MECANUM_OUTPUT_SHAFT_ANNULAR_SADDLE_BASE_CANDIDATE_V1 |"
CONTACT_EPS_MM3 = 0.05
STRICT_EPS_MM3 = 1e-4


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def topology(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    unseen = set(bm.verts); components = 0
    while unseen:
        components += 1; stack = [unseen.pop()]
        while stack:
            v = stack.pop()
            for e in v.link_edges:
                other = e.other_vert(v)
                if other in unseen:
                    unseen.remove(other); stack.append(other)
    nonmanifold = sum(not e.is_manifold for e in bm.edges)
    boundary = sum(e.is_boundary for e in bm.edges)
    vol = (bm.calc_volume(signed=True) if bm.faces else 0.0) * obj.matrix_world.to_3x3().determinant() * 1e9
    out = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
           "connected_components": components, "nonmanifold_edges": nonmanifold,
           "boundary_edges": boundary, "signed_world_volume_mm3": vol,
           "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0}
    bm.free(); return out


def exact_intersection(a: bpy.types.Object, b: bpy.types.Object, threshold: float) -> dict[str, Any]:
    probe = a.copy(); probe.data = a.data.copy(); bpy.context.scene.collection.objects.link(probe)
    mod = probe.modifiers.new(name="INDEPENDENT_SADDLE_REOPEN_INTERSECTION", type="BOOLEAN")
    mod.operation = "INTERSECT"; mod.solver = "EXACT"; mod.object = b
    bpy.ops.object.select_all(action="DESELECT"); probe.select_set(True); bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
        stats = topology(probe); volume = abs(float(stats["signed_world_volume_mm3"]))
        return {"volume_mm3": volume, "threshold_mm3": threshold,
                "classification": "WITHIN_NUMERICAL_CONTACT_THRESHOLD" if volume <= threshold else "POSITIVE_INTERSECTION_ABOVE_THRESHOLD",
                "closed_manifold": stats["closed_manifold"], "faces": stats["faces"]}
    except Exception as exc:
        return {"volume_mm3": None, "classification": "BOOLEAN_ERROR", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True); bpy.context.view_layer.update()


def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    actual_hash = sha256(SCENE)
    if actual_hash != report["candidate_scene"]["sha256"]:
        raise RuntimeError("Candidate scene SHA-256 does not match builder report")
    input_hash = sha256(INPUT_SCENE)
    if input_hash != report["source_files"]["input_paired_support_scene_sha256_before"]:
        raise RuntimeError("Upstream paired-support input scene changed")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    rail_results = []
    for rail in report["rail_geometry"]:
        obj = bpy.data.objects.get(rail["candidate_base"])
        if obj is None or obj.type != "MESH":
            raise RuntimeError(f"Missing integrated rail: {rail['candidate_base']}")
        stats = topology(obj)
        if not stats["closed_manifold"] or stats["connected_components"] != 1 or stats["signed_world_volume_mm3"] <= 0:
            raise RuntimeError(f"Reopened rail failed topology: {obj.name}: {stats}")
        if int(obj.get("annular_saddle_lands_integrated", 0)) != 4:
            raise RuntimeError(f"Unexpected integrated land count on {obj.name}")
        rail_results.append({"object": obj.name, "topology": stats, "integrated_lands": int(obj["annular_saddle_lands_integrated"])})

    ring_results = []
    for item in report["ring_interface_screen"]["records"]:
        ring = bpy.data.objects.get(item["ring_name"]); base = bpy.data.objects.get(item["candidate_base"])
        if ring is None or base is None:
            raise RuntimeError(f"Missing ring/base interface: {item['ring_name']}")
        check = exact_intersection(ring, base, CONTACT_EPS_MM3)
        if check["classification"] != "WITHIN_NUMERICAL_CONTACT_THRESHOLD":
            raise RuntimeError(f"Ring/rail interface failed on reopen: {ring.name}: {check}")
        ring_results.append({"ring": ring.name, "base": base.name, **check})

    shaft_results = []
    for item in report["shaft_clearance_screen"]["records"]:
        shaft = bpy.data.objects.get(item["shaft"]); base = bpy.data.objects.get(item["candidate_base"])
        if shaft is None or base is None:
            raise RuntimeError(f"Missing shaft/base clearance pair: {item['shaft']}")
        check = exact_intersection(shaft, base, STRICT_EPS_MM3)
        if check["classification"] != "WITHIN_NUMERICAL_CONTACT_THRESHOLD":
            raise RuntimeError(f"Shaft/rail clearance failed on reopen: {shaft.name}: {check}")
        shaft_results.append({"shaft": shaft.name, "base": base.name, **check})

    all_coverage = all(x["projected_ring_face_support_fraction"] >= 1.0 - 1e-9 for x in report["ring_interface_screen"]["records"])
    if not all_coverage:
        raise RuntimeError("At least one ring interface is not fully backed in projection")
    out = {
        "audit": "compact_v2_mecanum_output_shaft_annular_saddle_v1_independent_reopen_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_CONTACT_RESIDUALS_TOLERANCED_ATTACHMENT_FIT_OPEN",
        "candidate_scene": str(SCENE.relative_to(ROOT)), "candidate_scene_sha256": actual_hash,
        "upstream_input_scene_sha256": input_hash, "upstream_input_unchanged": True,
        "reopened_integrated_rails": rail_results,
        "ring_interfaces": {"count": len(ring_results), "threshold_mm3": CONTACT_EPS_MM3,
                             "maximum_residual_mm3": max(x["volume_mm3"] for x in ring_results),
                             "fully_backed_in_projection": all_coverage, "records": ring_results},
        "shaft_clearances": {"count": len(shaft_results), "strict_threshold_mm3": STRICT_EPS_MM3,
                              "all_clear": True, "records": shaft_results},
        "decision": {"bearing_selected": False, "bearing_fit_validated": False,
                     "attachment_defined": False, "structural_release": False,
                     "manufacturing_release": False, "loaded_operation": False},
    }
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": out["status"], "rails": len(rail_results),
                      "ring_interfaces": len(ring_results), "max_contact_residual_mm3": out["ring_interfaces"]["maximum_residual_mm3"],
                      "shaft_clearances": len(shaft_results), "scene_sha256": actual_hash, "report": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
