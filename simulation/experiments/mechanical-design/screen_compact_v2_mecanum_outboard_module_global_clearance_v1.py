"""Compare whole-module BVH overlaps before/after the 6.5 mm outboard shift.

The eight wheel-module roots are translated in memory only. Every visible mesh
under those roots is screened against every other visible static mesh, with a
world-AABB broad phase followed by BVHTree surface overlap. New cross-module
pairs are checked separately. No scene is saved.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path.cwd()
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
SHIFT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_module_shift_screen_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_outboard_module_global_clearance_v1.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-outboard-module-global-clearance-v1.md"
SHIFT_MM = 6.5


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def visible(obj: bpy.types.Object) -> bool:
    if obj.type != "MESH":
        return False
    try:
        return obj.visible_get(view_layer=bpy.context.view_layer)
    except TypeError:
        return not obj.hide_get() and not obj.hide_viewport


def mesh_world_data(obj: bpy.types.Object, depsgraph) -> tuple[list[Vector], list[tuple[int, ...]], tuple[list[float], list[float]], BVHTree | None]:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        matrix = evaluated.matrix_world
        vertices = [matrix @ v.co for v in mesh.vertices]
        faces = [tuple(poly.vertices) for poly in mesh.polygons]
    finally:
        evaluated.to_mesh_clear()
    if not vertices or not faces:
        return [], [], ([0.0] * 3, [0.0] * 3), None
    bounds = ([min(v[i] for v in vertices) for i in range(3)], [max(v[i] for v in vertices) for i in range(3)])
    return vertices, faces, bounds, BVHTree.FromPolygons(vertices, faces, all_triangles=False)


def bounds_overlap(a, b) -> bool:
    return all(a[0][i] <= b[1][i] + 1e-7 and b[0][i] <= a[1][i] + 1e-7 for i in range(3))


def screen_pairs(moving_data: dict[str, tuple], fixed_data: dict[str, tuple], label: str) -> dict[str, Any]:
    pairs = {}
    checked = 0
    for moving_name, (_, _, moving_bounds, moving_tree) in moving_data.items():
        if moving_tree is None:
            continue
        for fixed_name, (_, _, fixed_bounds, fixed_tree) in fixed_data.items():
            if fixed_tree is None or moving_name == fixed_name or not bounds_overlap(moving_bounds, fixed_bounds):
                continue
            checked += 1
            hits = moving_tree.overlap(fixed_tree)
            if hits:
                pairs[(moving_name, fixed_name)] = len(hits)
    return {"label": label, "aabb_candidate_pairs": checked, "surface_overlap_pairs": len(pairs),
            "triangle_pair_hits": sum(pairs.values()),
            "pairs": [{"moving_object": a, "fixed_object": b, "triangle_pair_hits": n}
                      for (a, b), n in sorted(pairs.items())]}


def screen_cross_module(dynamic_data: dict[str, tuple], module_by_object: dict[str, str]) -> dict[str, Any]:
    names = sorted(dynamic_data)
    pairs = {}
    checked = 0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if module_by_object[a] == module_by_object[b]:
                continue
            da, db = dynamic_data[a], dynamic_data[b]
            if da[3] is None or db[3] is None or not bounds_overlap(da[2], db[2]):
                continue
            checked += 1
            hits = da[3].overlap(db[3])
            if hits:
                pairs[(a, b)] = len(hits)
    return {"aabb_candidate_pairs": checked, "surface_overlap_pairs": len(pairs),
            "triangle_pair_hits": sum(pairs.values()),
            "pairs": [{"object_a": a, "object_b": b, "triangle_pair_hits": n}
                      for (a, b), n in sorted(pairs.items())]}


def main() -> None:
    for p in (SCENE, PIN_REPORT, SHIFT_REPORT):
        if not p.is_file():
            raise FileNotFoundError(p)
    scene_hash = sha256(SCENE)
    pin_data = json.loads(PIN_REPORT.read_text())
    shift_data = json.loads(SHIFT_REPORT.read_text())
    if shift_data["counts"]["shaft_base_positive_intersections_after_shift"] != 0 or shift_data["counts"]["seat_base_positive_intersections_after_shift"] != 0:
        raise RuntimeError("Whole-module audit requires the successful 6.5 mm base-clearance screen")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    bpy.context.view_layer.update()
    roots = {row["root"]: bpy.data.objects[row["root"]] for row in shift_data["root_records"]}
    module_objects: dict[str, str] = {}
    for root_name, root in roots.items():
        for obj in root.children_recursive:
            if visible(obj):
                module_objects[obj.name] = root_name
    moving_names = set(module_objects)
    static_objects = {obj.name: obj for obj in bpy.data.objects if visible(obj) and obj.name not in moving_names}
    depsgraph = bpy.context.evaluated_depsgraph_get()

    print(f"GLOBAL MODULE SCREEN: moving visible meshes={len(moving_names)}; static visible meshes={len(static_objects)}", flush=True)
    baseline_dynamic = {name: mesh_world_data(bpy.data.objects[name], depsgraph) for name in sorted(moving_names)}
    static_cache = {name: mesh_world_data(obj, depsgraph) for name, obj in static_objects.items()}
    baseline = screen_pairs(baseline_dynamic, static_cache, "baseline")
    baseline_cross = screen_cross_module(baseline_dynamic, module_objects)

    # Move whole module hierarchies outward, matching the already successful pin/base test.
    pin_roots = {}
    for row in pin_data["shaft_records"]:
        wheel = row["source_pin"].split(" | ")[2]
        pin_roots[row["root"]] = 1.0 if wheel.endswith("left") else -1.0
    for root_name, sign in pin_roots.items():
        roots[root_name].location.y += sign * SHIFT_MM * 0.001
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    shifted_dynamic = {name: mesh_world_data(bpy.data.objects[name], depsgraph) for name in sorted(moving_names)}
    shifted = screen_pairs(shifted_dynamic, static_cache, "outboard_shift_6p5mm")
    shifted_cross = screen_cross_module(shifted_dynamic, module_objects)

    baseline_pairs = {(r["moving_object"], r["fixed_object"]) for r in baseline["pairs"]}
    shifted_pairs = {(r["moving_object"], r["fixed_object"]) for r in shifted["pairs"]}
    new_pairs = sorted(shifted_pairs - baseline_pairs)
    removed_pairs = sorted(baseline_pairs - shifted_pairs)
    new_pair_records = [r for r in shifted["pairs"] if (r["moving_object"], r["fixed_object"]) in set(new_pairs)]
    baseline_cross_pairs = {(r["object_a"], r["object_b"]) for r in baseline_cross["pairs"]}
    shifted_cross_pairs = {(r["object_a"], r["object_b"]) for r in shifted_cross["pairs"]}
    new_cross = sorted(shifted_cross_pairs - baseline_cross_pairs)
    new_cross_records = [r for r in shifted_cross["pairs"] if (r["object_a"], r["object_b"]) in set(new_cross)]

    root_y = []
    for name, root in sorted(roots.items()):
        root_y.append({"root": name, "world_y_after_mm": round(root.matrix_world.translation.y * 1000.0, 3)})

    output = {
        "audit": "compact_v2_mecanum_outboard_module_global_clearance_v1", "date": "2026-12-30",
        "status": "WHOLE_MODULE_GLOBAL_SURFACE_SCREEN_COMPLETE",
        "source_scene": str(SCENE.relative_to(ROOT)), "source_scene_sha256_before": scene_hash,
        "source_scene_sha256_after": sha256(SCENE), "source_scene_unchanged": scene_hash == sha256(SCENE),
        "shift_mm_per_side": SHIFT_MM, "moving_visible_meshes": len(moving_names), "static_visible_meshes": len(static_objects),
        "baseline_vs_static": baseline, "shifted_vs_static": shifted,
        "baseline_cross_module": baseline_cross, "shifted_cross_module": shifted_cross,
        "new_surface_overlap_pairs_vs_static": new_pair_records,
        "removed_surface_overlap_pairs_vs_static": [{"moving_object": a, "fixed_object": b} for a, b in removed_pairs],
        "new_cross_module_surface_overlap_pairs": new_cross_records,
        "root_y_after_shift_mm": root_y,
        "decision": {"new_static_surface_overlap_pairs": len(new_pairs),
                     "new_cross_module_surface_overlap_pairs": len(new_cross),
                     "full_module_surface_screen_has_no_new_pairs": len(new_pairs) == 0 and len(new_cross) == 0,
                     "shaft_and_seat_matched_base_screen_passed": True,
                     "wheel_track_or_contact_target_registration_revalidated": False,
                     "structural_release": False, "manufacturing_release": False,
                     "next_gate": "Compare shifted wheel center/contact targets to the approved registration and body-envelope constraints; retain this only as an unapproved packaging alternative unless every target and structural load path is revalidated."},
        "limitations": [
            "BVH overlap checks triangle-surface intersections after an AABB broad phase; they are not a solid-containment, minimum-distance or tolerance analysis.",
            "Existing baseline overlaps are treated as unchanged context; only newly added pair identities are highlighted.",
            "The test is static and does not prove motion clearance under folding, steering, suspension or loaded deflection.",
            "A 6.5 mm outboard shift changes left/right wheel-center separation by 13.0 mm; contact patch targets, tire track, body envelope, steering and mobility assumptions must be revalidated.",
            "No geometry is saved or physically moved, no base relief is cut, and no hardware/load-path design is approved.",
        ],
    }
    OUTPUT.write_text(json.dumps(output, indent=2) + "\n")
    DOC.write_text(render_doc(output))
    print("GLOBAL COUNTS", {"moving_meshes": len(moving_names), "static_meshes": len(static_objects),
                            "baseline_pairs": len(baseline_pairs), "shifted_pairs": len(shifted_pairs),
                            "new_pairs": len(new_pairs), "removed_pairs": len(removed_pairs),
                            "baseline_cross_module": len(baseline_cross_pairs), "shifted_cross_module": len(shifted_cross_pairs),
                            "new_cross_module": len(new_cross)})
    print("NEW PAIRS", new_pair_records[:30])
    print("ROOT Y", root_y)
    print("SCENE UNCHANGED", output["source_scene_unchanged"])


def render_doc(data: dict[str, Any]) -> str:
    b, s = data["baseline_vs_static"], data["shifted_vs_static"]
    d = data["decision"]
    lines = ["# Compact V2 Mecanum outboard module — vehicle-global surface screen v1", "",
             f"A read-only in-memory shift of **{data['shift_mm_per_side']:.1f} mm outward per side** was applied to all eight corner module roots.", "",
             f"- Visible mesh objects moved: **{data['moving_visible_meshes']}**.", f"- Visible static mesh obstacles: **{data['static_visible_meshes']}**.",
             f"- Existing module/static BVH surface-overlap pairs: **{b['surface_overlap_pairs']} baseline**, **{s['surface_overlap_pairs']} after shift**.",
             f"- New module/static overlap pairs introduced: **{d['new_static_surface_overlap_pairs']}**.",
             f"- New cross-module overlap pairs introduced: **{d['new_cross_module_surface_overlap_pairs']}**.", "",
             "This is a surface-intersection comparison, not a minimum-distance or solid-containment proof. Existing baseline pairs may include intended interfaces and were not reclassified.", "",
             "## Decision", "", d["next_gate"], "", "## Limitations", ""]
    lines.extend(f"- {x}" for x in data["limitations"])
    lines += ["", "## Machine-readable evidence", "", f"`{OUTPUT.relative_to(ROOT)}`", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
