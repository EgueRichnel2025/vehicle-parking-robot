#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the compact V2 traction-drive study geometry.

The validator checks topology, dimensions, bore/shaft clearances, controller
packaging, and exact Boolean pair-intersection volumes for all eight corners.
It explicitly does not validate bearings, torque transfer, retention, materials,
loads, fatigue, FEA or manufacturing.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_drive_continuity_study_v1.blend"
BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_traction_drive_continuity_study_v1.json"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_traction_drive_continuity_study_v1_validation.json"


def object_bounds_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    points = [obj.matrix_world @ __import__("mathutils").Vector(corner) for corner in obj.bound_box]
    lower = [min(float(point[i]) for point in points) * 1000.0 for i in range(3)]
    upper = [max(float(point[i]) for point in points) * 1000.0 for i in range(3)]
    return {
        "min": lower,
        "max": upper,
        "center": [(lower[i] + upper[i]) / 2.0 for i in range(3)],
        "size": [upper[i] - lower[i] for i in range(3)],
    }


def mesh_stats(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    boundary = sum(len(edge.link_faces) == 1 for edge in bm.edges)
    loose = sum(len(edge.link_faces) == 0 for edge in bm.edges)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    volume = abs(float(bm.calc_volume(signed=True))) * 1_000_000_000.0
    adjacency = {vert.index: {edge.other_vert(vert).index for edge in vert.link_edges} for vert in bm.verts}
    seen: set[int] = set()
    components = 0
    for start in range(len(bm.verts)):
        if start in seen:
            continue
        components += 1
        seen.add(start)
        stack = [start]
        while stack:
            current = stack.pop()
            for neighbor in adjacency[current]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "boundary_edges": boundary,
        "loose_edges": loose,
        "non_manifold_edges": nonmanifold,
        "connected_components": components,
        "absolute_volume_mm3": volume,
        "closed_manifold": boundary == 0 and loose == 0 and nonmanifold == 0,
        "one_connected_component": components == 1,
        "positive_volume": volume > 0.0,
    }
    bm.free()
    return result


def exact_intersection_volume(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> float:
    temporary = bpy.data.objects.new("_TEMP_DRIVE_INTERFACE_BOOLEAN", obj_a.data.copy())
    bpy.context.scene.collection.objects.link(temporary)
    temporary.matrix_world = obj_a.matrix_world.copy()
    modifier = temporary.modifiers.new("_TEMP_EXACT_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = obj_b
    bpy.context.view_layer.objects.active = temporary
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Exact Boolean intersection failed: {obj_a.name} / {obj_b.name}")
    bm = bmesh.new()
    bm.from_mesh(temporary.data)
    volume = abs(float(bm.calc_volume(signed=True))) * 1_000_000_000.0
    bm.free()
    mesh = temporary.data
    bpy.data.objects.remove(temporary, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def interval_gap(a_min: float, a_max: float, b_min: float, b_max: float) -> float:
    if a_max < b_min:
        return b_min - a_max
    if b_max < a_min:
        return a_min - b_max
    return -min(a_max, b_max) + max(a_min, b_min)


def main() -> None:
    if not SCENE_PATH.is_file() or not BUILD_REPORT.is_file():
        raise FileNotFoundError("Build the continuity-study scene before validation")
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    bpy.context.view_layer.update()

    corner_results: list[dict[str, Any]] = []
    object_counts = {key: 0 for key in ("wheel", "hub", "shaft", "gearbox", "controller", "root")}
    all_checks: dict[str, bool] = {}
    max_intersection = 0.0
    min_controller_gap = float("inf")
    source_originals_hidden = 0

    for source in build["corners"]:
        names = source["study_object_names"]
        objects = {key: bpy.data.objects.get(name) for key, name in names.items()}
        if any(obj is None for obj in objects.values()):
            raise KeyError(f"Missing study objects after reopen: {source['corner_id']}")
        wheel, hub, shaft, gearbox, controller, root = (
            objects[key] for key in ("wheel", "hub", "shaft", "gearbox_envelope", "controller_envelope", "root")
        )
        for key, obj in (("wheel", wheel), ("hub", hub), ("shaft", shaft), ("gearbox", gearbox), ("controller", controller), ("root", root)):
            object_counts[key] += 1

        stats = {key: mesh_stats(obj) for key, obj in (("wheel", wheel), ("hub", hub), ("shaft", shaft), ("gearbox", gearbox), ("controller", controller))}
        dims = {key: object_bounds_mm(obj) for key, obj in (("wheel", wheel), ("hub", hub), ("shaft", shaft), ("gearbox", gearbox), ("controller", controller))}
        source_names = source["source_object_names"]
        originals = {key: bpy.data.objects.get(name) for key, name in source_names.items()}
        for key in ("wheel", "hub", "gearbox", "controller", "axle"):
            original = originals[key]
            if original is None:
                raise KeyError(f"Missing preserved original proxy {source['corner_id']} {key}")
            if original.hide_get() and original.hide_render:
                source_originals_hidden += 1

        # The controller's moved envelope and the continuous shaft are compared
        # by world AABB. This is a conservative packaging screen.
        controller_gap = interval_gap(
            dims["controller"]["min"][1], dims["controller"]["max"][1],
            dims["shaft"]["min"][1], dims["shaft"]["max"][1],
        )
        min_controller_gap = min(min_controller_gap, controller_gap)
        side_sign = source["scenario"]["controller_inboard_shift_mm"]
        original_controller_bounds = object_bounds_mm(originals["controller"])
        controller_axis = original_controller_bounds["center"][1]
        moved_controller_axis = dims["controller"]["center"][1]
        controller_shift_actual = moved_controller_axis - controller_axis
        controller_side_sign = 1 if controller_axis > 0 else -1

        pair_intersections = {
            "wheel_hub": exact_intersection_volume(wheel, hub),
            "hub_shaft": exact_intersection_volume(hub, shaft),
            "wheel_shaft": exact_intersection_volume(wheel, shaft),
        }
        max_intersection = max(max_intersection, *pair_intersections.values())
        corner_checks = {
            "wheel_closed_manifold": stats["wheel"]["closed_manifold"],
            "wheel_one_component": stats["wheel"]["one_connected_component"],
            "hub_closed_manifold": stats["hub"]["closed_manifold"],
            "hub_one_component": stats["hub"]["one_connected_component"],
            "shaft_closed_manifold": stats["shaft"]["closed_manifold"],
            "shaft_one_component": stats["shaft"]["one_connected_component"],
            "gearbox_reference_nonphysical": gearbox.get("physical_component") is False,
            "controller_reference_nonphysical": controller.get("physical_component") is False,
            "controller_shift_matches_24mm_scenario": abs(abs(controller_shift_actual) - 24.0) < 0.02,
            "controller_shift_toward_tunnel": abs(moved_controller_axis) < abs(controller_axis) and controller_shift_actual * controller_side_sign < 0,
            "controller_axial_gap_to_shaft_at_least_14p9mm": controller_gap >= 14.9,
            "wheel_hub_bore_clearance_is_0p2mm_diametral": abs(float(wheel["bore_diameter_mm"]) - float(hub["outer_diameter_mm"]) - 0.2) < 0.001,
            "hub_shaft_bore_clearance_is_0p2mm_diametral": abs(float(hub["bore_diameter_mm"]) - float(shaft["nominal_diameter_mm"]) - 0.2) < 0.001,
            "shaft_engages_full_8mm_hub_width": abs(float(shaft["hub_engagement_mm"]) - float(hub["axial_width_mm"])) < 0.02,
            "shaft_inserts_13mm_into_gearbox_envelope": abs(float(shaft["gearbox_envelope_insertion_mm"]) - 13.0) < 1e-6,
            "exact_pair_intersections_below_1e_6mm3": all(value < 1e-6 for value in pair_intersections.values()),
            "no_engineering_authorizations_set": all(value is False for value in source["scope"].values()),
        }
        for name, value in corner_checks.items():
            all_checks[f"{source['corner_id']}::{name}"] = bool(value)
        corner_results.append({
            "corner_id": source["corner_id"],
            "object_names": names,
            "bounds_mm": dims,
            "mesh_statistics": stats,
            "exact_pair_intersections_mm3": pair_intersections,
            "controller_shift_actual_mm": round(controller_shift_actual, 6),
            "controller_to_shaft_aabb_gap_mm": round(controller_gap, 6),
            "checks": corner_checks,
            "all_checks_passed": all(corner_checks.values()),
        })

    counts_checks = {
        "eight_roots_present": object_counts["root"] == 8,
        "eight_wheel_rings_present": object_counts["wheel"] == 8,
        "eight_hub_rings_present": object_counts["hub"] == 8,
        "eight_continuous_shafts_present": object_counts["shaft"] == 8,
        "eight_gearbox_envelopes_present": object_counts["gearbox"] == 8,
        "eight_controller_envelopes_present": object_counts["controller"] == 8,
        "all_40_source_drive_proxy_objects_preserved_hidden": source_originals_hidden == 40,
        "maximum_exact_pair_intersection_below_1e_6mm3": max_intersection < 1e-6,
        "minimum_controller_gap_at_least_14p9mm": min_controller_gap >= 14.9,
        "all_engineering_authorizations_false": all(value is False for value in build["authorizations"].values()),
    }
    all_checks.update(counts_checks)
    passed = all(all_checks.values())
    report = {
        "case": "compact_v2_traction_drive_continuity_study_v1_validation",
        "status": "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY" if passed else "VALIDATION_NOT_PASSED",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "units": "mm",
        "object_counts": object_counts,
        "source_original_drive_proxy_objects_preserved_hidden": source_originals_hidden,
        "system_summary": {
            "corner_count": len(corner_results),
            "maximum_pair_intersection_mm3": max_intersection,
            "minimum_controller_to_shaft_aabb_gap_mm": min_controller_gap,
        },
        "corners": corner_results,
        "checks": all_checks,
        "all_checks_passed": passed,
        "limitations": [
            "The clearance values are geometric scenario values, not selected fits or manufacturing tolerances.",
            "The gearbox remains a solid envelope proxy; shaft insertion does not prove an output bearing, seal, rotor or coupling.",
            "The wheel/hub/shaft concentricity and Boolean separation do not establish torque transfer, fatigue life or axial retention.",
            "No selected motor, motor torque/speed, gear ratio, voltage, current, braking, battery or thermal design is included.",
            "No bearing, material, fastener, keyway, spline, load, FEA, physical test or manufacturing release is included.",
        ],
        "authorizations": {
            "wheel_hub_fit_accepted": False,
            "gearbox_output_interface_accepted": False,
            "bearing_design_approved": False,
            "torque_transfer_approved": False,
            "axial_retention_approved": False,
            "traction_drive_torque_approved": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
        },
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "object_counts": object_counts,
        "source_original_drive_proxy_objects_preserved_hidden": source_originals_hidden,
        "system_summary": report["system_summary"],
        "failed_checks": [name for name, value in all_checks.items() if not value],
        "validation_report": str(OUTPUT_REPORT),
    }, indent=2))
    if not passed:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
