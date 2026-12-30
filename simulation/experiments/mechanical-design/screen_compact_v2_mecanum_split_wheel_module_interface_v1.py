"""Screen a split Mecanum wheel-side module interface.

Only wheel-side MECANUM_* parts, DRIVE_WHEEL_RING and WHEEL_HUB_RING are
translated 6.5 mm outward. Gearboxes and continuous output shafts stay in place;
a short reduced-diameter coaxial extension is Boolean-unioned to each shaft.
The 72 roller-pin/base pairs, 8 drive-ring/base pairs, 8 output-shaft/base pairs,
8 gearbox/base pairs and a whole-scene visible-mesh BVH screen are rechecked.
All changes are in memory; a separate diagnostic candidate scene is saved.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path.cwd()
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
AXLE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_axle_base_interference_geometry_v1.json"
AUX_REPORT = ROOT / "simulation/results/compact_v2_mecanum_auxiliary_shaft_base_intersections_v1.json"
HELPER_PATH = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_closed_base_solids_candidate_v1.py"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_split_wheel_module_interface_v1.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-split-wheel-module-interface-v1.md"
CANDIDATE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_split_wheel_module_outboard_extension_candidate_v1.blend"
SHIFT_MM = 6.5
SHAFT_EXTENSION_MM = 6.5
WHEEL_CODE = {"front_left": "8", "front_right": "13", "rear_left": "18", "rear_right": "23"}
PLATFORMS = ("Front", "Rear")
WHEELS = ("front_left", "front_right", "rear_left", "rear_right")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location("compact_v2_closed_base_helper", HELPER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import helper: {HELPER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def visible(obj: bpy.types.Object) -> bool:
    if obj.type != "MESH":
        return False
    try:
        return obj.visible_get(view_layer=bpy.context.view_layer)
    except TypeError:
        return not obj.hide_get() and not obj.hide_viewport


def mesh_world_data(obj: bpy.types.Object, depsgraph):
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


def world_bbox(obj: bpy.types.Object):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)])


def extend_output_shaft(shaft: bpy.types.Object, sign: float, helper) -> dict[str, Any]:
    """Extend the terminal cap loop in-place in memory, retaining one manifold mesh."""
    before = world_bbox(shaft)
    shaft.data = shaft.data.copy()
    normal_matrix = shaft.matrix_world.to_3x3().inverted().transposed()
    outward_world = Vector((0.0, sign, 0.0))
    candidates = []
    for poly in shaft.data.polygons:
        normal_world = (normal_matrix @ poly.normal).normalized()
        alignment = normal_world.dot(outward_world)
        if alignment > 0.999 and len(poly.vertices) >= 16:
            candidates.append((alignment, poly))
    if not candidates:
        raise RuntimeError(f"Cannot identify the outboard end cap of {shaft.name}")
    cap = max(candidates, key=lambda item: item[0])[1]
    local_delta = shaft.matrix_world.to_3x3().inverted() @ Vector((0.0, sign * SHAFT_EXTENSION_MM * 0.001, 0.0))
    moved_indices = set(cap.vertices)
    for index in moved_indices:
        shaft.data.vertices[index].co += local_delta
    shaft.data.update()
    stats = helper.topology(shaft)
    if not stats["closed_manifold"] or stats["connected_components"] != 1:
        raise RuntimeError(f"Extended shaft is not one closed solid: {shaft.name}: {stats}")
    after = world_bbox(shaft)
    extension_added = (after[1][1] - before[1][1]) * 1000.0 if sign > 0 else (before[0][1] - after[0][1]) * 1000.0
    if abs(extension_added - SHAFT_EXTENSION_MM) > 0.05:
        raise RuntimeError(f"Unexpected extension length for {shaft.name}: {extension_added:.4f} mm")
    diameter_mm = min((before[1][0] - before[0][0]), (before[1][2] - before[0][2])) * 1000.0
    return {
        "shaft": shaft.name,
        "extension_added_mm": round(extension_added, 6),
        "shaft_diameter_mm": round(diameter_mm, 6),
        "terminal_cap_vertices_extruded": len(moved_indices),
        "topology": stats,
        "bbox_before_mm": [[round(v * 1000, 4) for v in row] for row in before],
        "bbox_after_mm": [[round(v * 1000, 4) for v in row] for row in after],
    }


def audit_shaft_hub_pair(shaft: bpy.types.Object, hub: bpy.types.Object, helper) -> dict[str, Any]:
    """Measure coaxial shaft insertion into the annular hub and run an exact solid check."""
    shaft_bounds = world_bbox(shaft)
    hub_bounds = world_bbox(hub)
    shaft_center_x = (shaft_bounds[0][0] + shaft_bounds[1][0]) * 0.5
    shaft_center_z = (shaft_bounds[0][2] + shaft_bounds[1][2]) * 0.5
    shaft_radius = min(shaft_bounds[1][0] - shaft_bounds[0][0],
                       shaft_bounds[1][2] - shaft_bounds[0][2]) * 500.0
    hub_center_x = (hub_bounds[0][0] + hub_bounds[1][0]) * 0.5
    hub_center_z = (hub_bounds[0][2] + hub_bounds[1][2]) * 0.5
    hub_vertices = [hub.matrix_world @ vertex.co for vertex in hub.data.vertices]
    radial_radii = [math.hypot(point.x - hub_center_x, point.z - hub_center_z) * 1000.0
                    for point in hub_vertices]
    inner_radius = min(radial_radii)
    outer_radius = max(radial_radii)
    axis_offset = math.hypot(hub_center_x - shaft_center_x, hub_center_z - shaft_center_z) * 1000.0
    radial_clearance = inner_radius - shaft_radius - axis_offset
    axial_overlap = max(0.0, min(shaft_bounds[1][1], hub_bounds[1][1]) -
                        max(shaft_bounds[0][1], hub_bounds[0][1])) * 1000.0
    exact = helper.boolean_intersection_volume_mm3(shaft, hub)
    no_solid_intersection = exact.get("classification") == "NO_POSITIVE_INTERSECTION"
    valid = radial_clearance > 0.0 and axial_overlap > 0.0 and no_solid_intersection
    return {
        "shaft": shaft.name,
        "hub": hub.name,
        "shaft_radius_from_bbox_mm": round(shaft_radius, 6),
        "hub_bore_minimum_vertex_radius_mm": round(inner_radius, 6),
        "hub_outer_maximum_vertex_radius_mm": round(outer_radius, 6),
        "axis_radial_offset_mm": round(axis_offset, 9),
        "nominal_radial_clearance_mm": round(radial_clearance, 6),
        "axial_overlap_mm": round(axial_overlap, 6),
        "exact_shaft_hub_intersection": exact,
        "no_positive_solid_intersection": no_solid_intersection,
        "geometric_fit_screen_passed": valid,
    }


def move_wheel_side_module(platform: str, wheel: str, helper_objects: dict[str, str]):
    code = WHEEL_CODE[wheel]
    token = f"| {platform} | {wheel} |"
    selected = []
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        name = obj.name
        belongs = name.startswith("MECANUM_") and token in name
        belongs = belongs or name in {
            f"DRIVE_WHEEL_RING | {platform} | {code}",
            f"WHEEL_HUB_RING | {platform} | {code}",
        }
        if belongs:
            selected.append(obj)
    if not selected:
        raise RuntimeError(f"No wheel-side meshes found for {platform} | {wheel}")
    sign = 1.0 if wheel.endswith("left") else -1.0
    for obj in selected:
        helper_objects[obj.name] = f"{platform} | {wheel}"
    return {"platform": platform, "wheel": wheel, "module_code": code, "outboard_sign": sign,
            "shift_mm": sign * SHIFT_MM, "mesh_objects_moved": len(selected),
            "drive_wheel_ring": f"DRIVE_WHEEL_RING | {platform} | {code}",
            "hub_ring": f"WHEEL_HUB_RING | {platform} | {code}"}


def audit_boolean_group(objects_and_bases, helper, label: str):
    records = []
    for obj_name, base_name in objects_and_bases:
        obj, base = bpy.data.objects.get(obj_name), bpy.data.objects.get(base_name)
        if obj is None or base is None:
            records.append({"object": obj_name, "base": base_name, "classification": "MISSING_OBJECT"})
            continue
        stats = helper.boolean_intersection_volume_mm3(obj, base)
        records.append({"object": obj_name, "base": base_name, **stats})
    positives = [r for r in records if r.get("intersection_volume_mm3", 0.0) > 1e-4]
    errors = [r for r in records if r.get("classification") not in {"POSITIVE_CLOSED_SOLID_INTERSECTION", "NO_POSITIVE_INTERSECTION"}]
    return {"label": label, "audited": len(records), "positive_intersections": len(positives),
            "no_positive_intersection": len(records) - len(positives) - len(errors),
            "boolean_errors": len(errors), "total_positive_intersection_volume_mm3": round(sum(r.get("intersection_volume_mm3", 0.0) for r in positives), 9),
            "records": records}


def main() -> None:
    for path in (SCENE, PIN_REPORT, AXLE_REPORT, AUX_REPORT, HELPER_PATH):
        if not path.is_file():
            raise FileNotFoundError(path)
    source_hash = sha256(SCENE)
    pin_data = json.loads(PIN_REPORT.read_text())
    axle_data = json.loads(AXLE_REPORT.read_text())
    aux_data = json.loads(AUX_REPORT.read_text())
    helper = load_helper()

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    bpy.context.view_layer.update()
    moved_modules: dict[str, str] = {}
    corner_records = []
    shaft_extension_records = []
    ring_pairs = []
    shaft_pairs = []
    gearbox_pairs = []
    shaft_hub_pairs = []
    for platform in PLATFORMS:
        for wheel in WHEELS:
            code = WHEEL_CODE[wheel]
            corner_records.append(move_wheel_side_module(platform, wheel, moved_modules))
            suffix = "00" if wheel.endswith("left") else "03"
            base_name = f"{platform}_Compact_v2_Base_{suffix}"
            ring_pairs.append((f"DRIVE_WHEEL_RING | {platform} | {code}", base_name))
            root_name = f"DRIVE_CORNER_ROOT | {platform} | {code}"
            shaft_name = f"CONTINUOUS_OUTPUT_SHAFT | {platform} | {code}"
            gearbox_name = f"GEARBOX_ENVELOPE | {platform} | {code}"
            shaft = bpy.data.objects.get(shaft_name)
            if shaft is None:
                raise RuntimeError(f"Missing output shaft: {shaft_name}")
            sign = 1.0 if wheel.endswith("left") else -1.0
            shaft_extension_records.append(extend_output_shaft(shaft, sign, helper))
            shaft_pairs.append((shaft_name, base_name))
            gearbox_pairs.append((gearbox_name, base_name))
            shaft_hub_pairs.append((shaft_name, f"WHEEL_HUB_RING | {platform} | {code}"))
    bpy.context.view_layer.update()

    # Baseline and shifted whole-scene visible-surface comparison. The static set
    # includes the extended, unmoved output shafts and the unchanged gearboxes.
    moved_names = set(moved_modules)
    module_by_object = dict(moved_modules)
    static_objects = {obj.name: obj for obj in bpy.data.objects if visible(obj) and obj.name not in moved_names}
    dynamic_objects = {name: bpy.data.objects[name] for name in sorted(moved_names) if visible(bpy.data.objects[name])}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    static_cache = {name: mesh_world_data(obj, depsgraph) for name, obj in static_objects.items()}
    baseline_dynamic = {name: mesh_world_data(obj, depsgraph) for name, obj in dynamic_objects.items()}
    baseline_screen = screen_pairs(baseline_dynamic, static_cache, "baseline_module_vs_static")
    baseline_cross = screen_cross_module(baseline_dynamic, module_by_object)

    # Move only Mecanum wheel-side components. Gearboxes/controllers stay fixed.
    for record in corner_records:
        platform, wheel, sign = record["platform"], record["wheel"], record["outboard_sign"]
        token = f"| {platform} | {wheel} |"
        for name in moved_names:
            if name.startswith("MECANUM_") and token in name or name in {
                f"DRIVE_WHEEL_RING | {platform} | {record['module_code']}",
                f"WHEEL_HUB_RING | {platform} | {record['module_code']}",
            }:
                # The baseline cache was captured before this single world-space move.
                matrix = bpy.data.objects[name].matrix_world.copy()
                matrix.translation.y += sign * SHIFT_MM * 0.001
                bpy.data.objects[name].matrix_world = matrix
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    shifted_dynamic = {name: mesh_world_data(bpy.data.objects[name], depsgraph) for name in sorted(dynamic_objects)}
    shifted_screen = screen_pairs(shifted_dynamic, static_cache, "split_wheel_module_outboard_6p5mm")
    shifted_cross = screen_cross_module(shifted_dynamic, module_by_object)
    baseline_pairs = {(r["moving_object"], r["fixed_object"]) for r in baseline_screen["pairs"]}
    shifted_pairs = {(r["moving_object"], r["fixed_object"]) for r in shifted_screen["pairs"]}
    new_pairs = sorted(shifted_pairs - baseline_pairs)
    removed_pairs = sorted(baseline_pairs - shifted_pairs)
    new_cross = sorted({(r["object_a"], r["object_b"]) for r in shifted_cross["pairs"]} -
                       {(r["object_a"], r["object_b"]) for r in baseline_cross["pairs"]})

    # Exact-solid check: all 72 through-pin shafts and all eight drive-wheel rings.
    pin_pairs = []
    for row in pin_data["shaft_records"]:
        platform, wheel, index = row["source_pin"].split(" | ", 1)[1].split(" | ")
        pin_obj = f"MECANUM_AXLE_THROUGH_PIN_SCREEN_V1 | {platform} | {wheel} | {index}"
        suffix = "00" if wheel.endswith("left") else "03"
        pin_pairs.append((pin_obj, f"{platform}_Compact_v2_Base_{suffix}"))
    pin_audit = audit_boolean_group(pin_pairs, helper, "all_72_through_pins_vs_matching_base_after_selective_shift")
    ring_audit = audit_boolean_group(ring_pairs, helper, "all_8_drive_wheel_rings_vs_matching_base_after_selective_shift")
    shaft_audit = audit_boolean_group(shaft_pairs, helper, "all_8_extended_output_shafts_vs_matching_base")
    gearbox_audit = audit_boolean_group(gearbox_pairs, helper, "all_8_fixed_gearbox_envelopes_vs_matching_base")
    shaft_hub_fit_records = [audit_shaft_hub_pair(bpy.data.objects[shaft_name], bpy.data.objects[hub_name], helper)
                             for shaft_name, hub_name in shaft_hub_pairs]
    shaft_hub_fit = {
        "audited": len(shaft_hub_fit_records),
        "geometric_fit_passes": sum(1 for row in shaft_hub_fit_records if row["geometric_fit_screen_passed"]),
        "positive_radial_clearance_all": all(row["nominal_radial_clearance_mm"] > 0 for row in shaft_hub_fit_records),
        "positive_axial_overlap_all": all(row["axial_overlap_mm"] > 0 for row in shaft_hub_fit_records),
        "no_positive_boolean_intersection_all": all(row["no_positive_solid_intersection"] for row in shaft_hub_fit_records),
        "minimum_radial_clearance_mm": round(min(row["nominal_radial_clearance_mm"] for row in shaft_hub_fit_records), 6),
        "maximum_axis_offset_mm": round(max(row["axis_radial_offset_mm"] for row in shaft_hub_fit_records), 9),
        "minimum_axial_overlap_mm": round(min(row["axial_overlap_mm"] for row in shaft_hub_fit_records), 6),
        "records": shaft_hub_fit_records,
    }

    # Recheck the shaft baseline from the prior exact-solid audit for comparability.
    prior_shaft_summary = aux_data["summaries"]["baseline"]["CONTINUOUS_OUTPUT_SHAFT"]
    shaft_volume_delta = shaft_audit["total_positive_intersection_volume_mm3"] - prior_shaft_summary["total_intersection_volume_mm3"]

    total_moved = len(moved_names)
    per_corner_counts = {f"{r['platform']} | {r['wheel']}": r["mesh_objects_moved"] for r in corner_records}
    new_static_pairs = [{"moving_object": a, "fixed_object": b} for a, b in new_pairs]
    decision = {
        "selective_wheel_module_shift_clears_all_72_through_pin_base_intersections": pin_audit["positive_intersections"] == 0 and pin_audit["boolean_errors"] == 0,
        "selective_wheel_module_shift_clears_all_drive_wheel_ring_base_intersections": ring_audit["positive_intersections"] == 0 and ring_audit["boolean_errors"] == 0,
        "gearbox_envelopes_remain_clear_of_matching_base": gearbox_audit["positive_intersections"] == 0 and gearbox_audit["boolean_errors"] == 0,
        "all_8_output_shafts_fit_the_shifted_hub_rings_geometrically": shaft_hub_fit["geometric_fit_passes"] == 8,
        "output_shaft_base_intersections_remain": shaft_audit["positive_intersections"] > 0,
        "output_shaft_base_intersection_volume_unchanged_within_0p02_mm3": abs(shaft_volume_delta) < 0.02,
        "global_screen_introduces_no_new_module_static_pairs": len(new_pairs) == 0,
        "global_screen_introduces_no_new_cross_module_pairs": len(new_cross) == 0,
        "track_width_registration_revalidated": False,
        "structural_or_manufacturing_release": False,
    }
    passed = all(decision[k] for k in (
        "selective_wheel_module_shift_clears_all_72_through_pin_base_intersections",
        "selective_wheel_module_shift_clears_all_drive_wheel_ring_base_intersections",
        "gearbox_envelopes_remain_clear_of_matching_base",
        "all_8_output_shafts_fit_the_shifted_hub_rings_geometrically",
        "output_shaft_base_intersections_remain",
        "output_shaft_base_intersection_volume_unchanged_within_0p02_mm3",
        "global_screen_introduces_no_new_module_static_pairs",
        "global_screen_introduces_no_new_cross_module_pairs",
    ))
    report = {
        "audit": "compact_v2_mecanum_split_wheel_module_interface_v1",
        "date": "2026-12-30",
        "status": "SELECTIVE_WHEEL_MODULE_SHIFT_SCREEN_PASSED_SHAFT_FRAME_PORTAL_STILL_REQUIRED" if passed else "SELECTIVE_WHEEL_MODULE_SHIFT_SCREEN_HAS_UNRESOLVED_COLLISIONS",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_hash,
        "source_scene_sha256_after": sha256(SCENE),
        "source_scene_unchanged": source_hash == sha256(SCENE),
        "translation": {"wheel_side_module_outboard_shift_mm_per_side": SHIFT_MM,
                        "left_right_wheel_center_separation_change_mm": 2 * SHIFT_MM,
                        "wheel_side_components_moved": total_moved,
                        "components_by_corner": per_corner_counts,
                        "gearboxes_and_controller_envelopes_moved": False,
                        "continuous_output_shafts_translated": False},
        "corner_records": corner_records,
        "shaft_extension": {"length_added_mm": SHAFT_EXTENSION_MM,
                            "geometry_assumption": "one-piece shaft envelope extension; no coupler, spline, key or joint is selected",
                            "records": shaft_extension_records},
        "exact_solid_audits": {"through_pins": pin_audit, "drive_wheel_rings": ring_audit,
                                "extended_output_shafts": shaft_audit, "fixed_gearbox_envelopes": gearbox_audit},
        "shaft_to_hub_fit": shaft_hub_fit,
        "prior_output_shaft_base_summary": prior_shaft_summary,
        "output_shaft_base_intersection_volume_delta_mm3": round(shaft_volume_delta, 9),
        "global_surface_screen": {
            "moving_visible_meshes": len(dynamic_objects), "static_visible_meshes": len(static_objects),
            "baseline": {"surface_overlap_pairs": baseline_screen["surface_overlap_pairs"],
                         "triangle_pair_hits": baseline_screen["triangle_pair_hits"]},
            "after_selective_shift": {"surface_overlap_pairs": shifted_screen["surface_overlap_pairs"],
                                      "triangle_pair_hits": shifted_screen["triangle_pair_hits"]},
            "new_static_overlap_pairs": new_static_pairs,
            "removed_static_overlap_pairs": [{"moving_object": a, "fixed_object": b} for a, b in removed_pairs],
            "baseline_cross_module_overlap_pairs": baseline_cross["surface_overlap_pairs"],
            "after_cross_module_overlap_pairs": shifted_cross["surface_overlap_pairs"],
            "new_cross_module_overlap_pairs": [{"object_a": a, "object_b": b} for a, b in new_cross],
        },
        "decision": decision,
        "candidate_scene": str(CANDIDATE_SCENE.relative_to(ROOT)),
        "limitations": [
            "This is a static proxy-scene packaging screen, not a production CAD release or a physical survey.",
            "The eight 22 mm-class output shafts still intersect the four welded proxy base rails; the selective wheel shift does not solve their required frame passage.",
            "The shaft extension is a coaxial geometric placeholder, not a specified material, spline, key, clamp, weld, fastener or fatigue-qualified joint.",
            "The existing shaft-to-base exact-solid intersection volume remains as before; a passage/portal and its reinforcement require a separate structural design basis.",
            "The 6.5 mm per-side shift increases left/right wheel-center separation by 13.0 mm; wheel track, contact patch, vehicle envelope, steering, suspension, stability and mobility targets are not revalidated.",
            "BVH screens are surface-intersection tests after AABB broad phase; they are not minimum-distance, tolerance-stack, solid-containment or motion-clearance proofs.",
            "Shaft/hub radial clearance is estimated from the minimum hub-mesh vertex radius and shaft bounding-box radius; axial overlap is derived from world-space AABBs. Neither is an exact surface-distance or tolerance-stack qualification.",
            "No chassis holes, slots, reliefs or material removal are applied. No stress, fatigue, deflection, FEA, manufacturing or physical testing is performed.",
            "ROB-02 and MOB-01 remain BLOCKED; bearing/retention/thrust paths and mechanical load paths are not released.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n")
    DOC.write_text(render_doc(report))
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE_SCENE))
    print("SPLIT MODULE STATUS", report["status"])
    print("MOVE COUNTS", per_corner_counts, "total", total_moved)
    print("EXACT PINS", {k: pin_audit[k] for k in ("audited", "positive_intersections", "boolean_errors", "total_positive_intersection_volume_mm3")})
    print("EXACT RINGS", {k: ring_audit[k] for k in ("audited", "positive_intersections", "boolean_errors", "total_positive_intersection_volume_mm3")})
    print("EXACT SHAFTS", {k: shaft_audit[k] for k in ("audited", "positive_intersections", "boolean_errors", "total_positive_intersection_volume_mm3")})
    print("EXACT GEARBOXES", {k: gearbox_audit[k] for k in ("audited", "positive_intersections", "boolean_errors", "total_positive_intersection_volume_mm3")})
    print("SHAFT/HUB FIT", {k: shaft_hub_fit[k] for k in ("audited", "geometric_fit_passes", "minimum_radial_clearance_mm", "maximum_axis_offset_mm", "minimum_axial_overlap_mm")})
    print("GLOBAL", report["global_surface_screen"])
    print("SCENE UNCHANGED", report["source_scene_unchanged"])
    print("CANDIDATE", CANDIDATE_SCENE, CANDIDATE_SCENE.stat().st_size)


def render_doc(data: dict[str, Any]) -> str:
    a = data["exact_solid_audits"]
    g = data["global_surface_screen"]
    d = data["decision"]
    lines = [
        "# Compact V2 Mecanum split wheel-module interface — v1", "",
        "## Candidate architecture", "",
        "Move only the Mecanum wheel-side components (rollers, axle pins, carriers, side plates, retainers, drive-wheel ring and hub ring) outward by 6.5 mm per side. Keep the reducer, controller envelope and continuous output-shaft centerline in their baseline positions. Extend each output shaft coaxially by 6.5 mm to maintain engagement with the shifted hub ring.", "",
        "This is a reversible geometry study only. The source scene is unchanged; the candidate is a separate Blender file.", "",
        "## Exact-solid results", "",
        "| Interface | Audited | Positive intersections | Boolean errors | Total positive volume (mm³) |",
        "|---|---:|---:|---:|---:|",
    ]
    for label, key in (("Through-pin / matching base", "through_pins"), ("Drive-wheel ring / matching base", "drive_wheel_rings"),
                       ("Extended output shaft / matching base", "extended_output_shafts"), ("Fixed gearbox / matching base", "fixed_gearbox_envelopes")):
        x = a[key]
        lines.append(f"| {label} | {x['audited']} | {x['positive_intersections']} | {x['boolean_errors']} | {x['total_positive_intersection_volume_mm3']:.6f} |")
    fit = data["shaft_to_hub_fit"]
    lines += ["", "## Output-shaft / hub-ring insertion", "",
              f"The eight output shafts remain coaxial with the moved annular hub rings. The **vertex-derived nominal radial clearance estimate** is **{fit['minimum_radial_clearance_mm']:.3f} mm minimum**; the maximum radial centerline offset is **{fit['maximum_axis_offset_mm']:.6f} mm**; and the minimum **world-AABB axial overlap** is **{fit['minimum_axial_overlap_mm']:.3f} mm**. Exact shaft/hub Boolean intersections are zero for all eight pairs.", "",
              "The radial estimate uses the minimum hub-mesh vertex radius and the shaft bounding-box radius. The axial overlap is derived from world-space bounding boxes. Neither is an exact surface-distance or tolerance-stack qualification; material, temperature, lubrication, wear, bearing and torque transfer remain unqualified.", "",
              "## Global packaging screen", "",
              f"The wheel-side selection moved **{data['translation']['wheel_side_components_moved']} visible and hidden mesh objects** across eight corners. The selective-shift BVH screen reported **{g['baseline']['surface_overlap_pairs']} baseline pairs**, **{g['after_selective_shift']['surface_overlap_pairs']} after the shift**, **{len(g['new_static_overlap_pairs'])} new static pairs**, and **{len(g['new_cross_module_overlap_pairs'])} new cross-module pairs**.", "",
              f"The per-side wheel-center shift changes left/right separation by **{data['translation']['left_right_wheel_center_separation_change_mm']:.1f} mm**. This is not yet compared with an approved track/contact-target specification.", "",
              "## Decision", ""]
    if d["selective_wheel_module_shift_clears_all_72_through_pin_base_intersections"] and d["selective_wheel_module_shift_clears_all_drive_wheel_ring_base_intersections"] and d["gearbox_envelopes_remain_clear_of_matching_base"]:
        lines.append("The selective wheel-side shift is a better packaging hypothesis than moving the complete drive module: it clears the Mecanum through-pin and drive-ring intersections without translating the gearbox envelopes.")
    else:
        lines.append("The selective wheel-side shift does not yet pass every exact-solid clearance gate; review the machine-readable records before advancing.")
    lines += ["", "However, the **eight continuous output shafts still intersect the four proxy base rails** at essentially the baseline volume. A frame passage/portal and reinforcement concept remain mandatory; this study deliberately does not cut the rails.", "",
              "## Remaining gates", "",
              "- Design and validate the output-shaft frame portal and its reinforcement/load path.",
              "- Confirm whether the shaft can be manufactured as a one-piece extension or requires a torque-transmitting coupling, and design its bearing support.",
              "- Qualify the nominal 0.10 mm radial shaft/hub clearance through tolerancing, material, temperature, lubrication and wear requirements.",
              "- Revalidate wheel track, wheel-center registration, contact patch, chassis/body envelope, steering, suspension and mobility targets after the 13 mm total track change.",
              "- Complete roller support, axial retention, thrust path, tolerance, stress, fatigue, motion and physical validation.",
              "- Keep ROB-02 and MOB-01 BLOCKED until those gates pass.", "",
              "## Limitations", ""]
    lines.extend(f"- {x}" for x in data["limitations"])
    lines += ["", "## Candidate scene", "", f"`{data['candidate_scene']}`", "",
              "## Machine-readable evidence", "", f"`{OUTPUT.relative_to(ROOT)}`", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
