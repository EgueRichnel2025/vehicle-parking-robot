#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen Mecanum wheel packaging against compact V2 fixed base components.

First applies a world-space AABB candidate screen, then evaluates exact Blender
Boolean intersections only for positive-volume AABB candidates. The study
scene remains untouched; all tested solids are copied before intersection.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_packaging_study_v1.blend"
REPORT_DIR = ROOT / "simulation/results/compact_v2_mecanum_base_clearance_audit_v1"
REPORT_JSON = REPORT_DIR / "compact_v2_mecanum_base_clearance_audit_v1.json"
REPORT_CSV = REPORT_DIR / "compact_v2_mecanum_base_clearance_pairs_v1.csv"


def world_bounds(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        [min(float(point[i]) for point in points) for i in range(3)],
        [max(float(point[i]) for point in points) for i in range(3)],
    )


def aabb_intersection_dims(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> list[float]:
    return [max(0.0, min(a[1][i], b[1][i]) - max(a[0][i], b[0][i])) for i in range(3)]


def exact_intersection_volume_mm3(a: bpy.types.Object, b: bpy.types.Object) -> float:
    temporary = bpy.data.objects.new("_TEMP_MECANUM_BASE_INTERSECTION", a.data.copy())
    bpy.context.scene.collection.objects.link(temporary)
    temporary.matrix_world = a.matrix_world.copy()
    modifier = temporary.modifiers.new("_TEMP_BOOLEAN_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.context.view_layer.objects.active = temporary
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean intersection failed: {a.name} / {b.name}")
    bm = bmesh.new()
    bm.from_mesh(temporary.data)
    # bmesh volume is expressed in the temporary mesh's local coordinates.
    # The source CAD uses mm-valued mesh vertices with a 0.001 object scale;
    # include the world-transform determinant before converting m^3 to mm^3.
    world_scale_determinant = abs(float(temporary.matrix_world.to_3x3().determinant()))
    volume = abs(float(bm.calc_volume(signed=True))) * world_scale_determinant * 1e9
    bm.free()
    mesh = temporary.data
    bpy.data.objects.remove(temporary, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def object_role(obj: bpy.types.Object) -> str:
    return str(obj.get("topology_role", "REFERENCE_OR_BASE_COMPONENT"))


def main() -> None:
    if not SCENE_PATH.is_file():
        raise FileNotFoundError(SCENE_PATH)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    bpy.context.view_layer.update()

    mecanum_roles = {
        "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY",
        "HOLLOW_BARREL_MECANUM_ROLLER_PROXY",
        "MECANUM_SIDE_PLATE_PROXY",
        "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
        "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
    }
    mecanum_objects = [
        obj for obj in bpy.data.objects
        if obj.type == "MESH"
        and obj.get("study_status") == "PACKAGING_STUDY_ONLY_NOT_RELEASED"
        and obj.get("topology_role") in mecanum_roles
    ]
    base_collection = bpy.data.collections.get("Compact_v2_Actual_Base_CAD")
    if base_collection is None:
        raise KeyError("Compact_v2_Actual_Base_CAD collection is missing")
    base_objects = [
        obj for obj in base_collection.objects
        if obj.type == "MESH" and not obj.hide_get() and obj.get("superseded_by_study_variant") is not True
    ]
    other_envelopes = [
        obj for obj in bpy.data.objects
        if obj.type == "MESH" and (obj.name.startswith("GEARBOX_ENVELOPE | ") or obj.name.startswith("CONTROLLER_ENVELOPE | "))
        and obj.get("study_status") == "PACKAGING_STUDY_ONLY_NOT_RELEASED"
    ]
    obstructions = base_objects + other_envelopes
    bounds = {obj.name: world_bounds(obj) for obj in mecanum_objects + obstructions}

    pairs = []
    positive_aabb_count = 0
    exact_positive_count = 0
    max_intersection = 0.0
    for candidate in mecanum_objects:
        candidate_bounds = bounds[candidate.name]
        for obstruction in obstructions:
            obstruction_bounds = bounds[obstruction.name]
            overlap = aabb_intersection_dims(candidate_bounds, obstruction_bounds)
            if not all(dim > 1e-9 for dim in overlap):
                continue
            positive_aabb_count += 1
            volume = exact_intersection_volume_mm3(candidate, obstruction)
            max_intersection = max(max_intersection, volume)
            if volume > 1e-6:
                exact_positive_count += 1
            pairs.append({
                "mecanum_object": candidate.name,
                "mecanum_role": object_role(candidate),
                "obstruction_object": obstruction.name,
                "obstruction_role": object_role(obstruction),
                "aabb_overlap_xyz_mm": [round(value * 1000.0, 6) for value in overlap],
                "exact_intersection_volume_mm3": round(volume, 12),
                "positive_exact_intersection_above_1e_6mm3": volume > 1e-6,
            })

    summary = {
        "case": "compact_v2_mecanum_base_clearance_audit_v1",
        "status": "NO_EXACT_BASE_INTERFERENCES_IN_GEOMETRY_STUDY" if exact_positive_count == 0 else "EXACT_GEOMETRY_INTERFERENCES_FOUND",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "units": "mm",
        "mecanum_candidate_mesh_count": len(mecanum_objects),
        "candidate_roles": {role: sum(obj.get("topology_role") == role for obj in mecanum_objects) for role in sorted(mecanum_roles)},
        "candidate_object_names_unique": len({obj.name for obj in mecanum_objects}) == len(mecanum_objects),
        "base_obstruction_mesh_count": len(base_objects),
        "gearbox_controller_envelope_count": len(other_envelopes),
        "total_obstruction_mesh_count": len(obstructions),
        "positive_aabb_candidate_pair_count": positive_aabb_count,
        "exact_boolean_pair_count": len(pairs),
        "exact_positive_intersection_pair_count": exact_positive_count,
        "self_pairs_evaluated": 0,
        "maximum_exact_intersection_mm3": max_intersection,
        "interpretation": (
            "Exact positive-volume interference pairs are evaluated using unique Mecanum component objects only; self-pairs and gearbox/controller objects as candidates are excluded. "
            "Boolean mesh-local volume is transformed to world volume using the object matrix determinant before conversion to mm3. "
            "This does not assess deflection, operating clearance, bearing loads, cable routing, roller contact or manufacturing tolerances."
        ),
        "checks": {
            "all_eight_wheels_contribute_candidate_meshes": len({obj.get("wheel_position") for obj in mecanum_objects if obj.get("wheel_position") is not None}) == 4 and len({obj.get("robot") for obj in mecanum_objects if obj.get("wheel_position") is not None}) == 2,
            "candidate_meshes_present": len(mecanum_objects) == 8 * (1 + 9 + 2 + 1 + 9),
            "candidate_objects_are_unique_and_not_obstructions": not ({obj.name for obj in mecanum_objects} & {obj.name for obj in obstructions}),
            "base_obstruction_set_present": len(base_objects) > 0,
            "all_aabb_candidate_pairs_exactly_checked": len(pairs) == positive_aabb_count,
            "no_exact_positive_interference_above_1e_6mm3": exact_positive_count == 0,
        },
        "authorizations": {
            "wheel_packaging_released": False,
            "operating_clearance_accepted": False,
            "bearing_and_roller_load_capacity_approved": False,
            "traction_and_braking_approved": False,
            "manufacturing_release_authorized": False,
            "loaded_motion_authorized": False,
        },
        "limitations": [
            "The AABB screen is conservative; exact Boolean is evaluated only for pairs with positive AABB overlap.",
            "All component geometries remain non-physical packaging proxies. The 94mm diameter and 49.23mm width remain greater than the original 90mm x 44mm wheel envelope.",
            "No running clearance margin, elastic deflection, roller load, bearing support, cable, seal, lubrication or service accessibility is analysed.",
            "No structural, fatigue, traction, braking, obstacle, floor discontinuity, safety or manufacturing validation is included.",
        ],
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps({**summary, "pairs": pairs}, indent=2) + "\n", encoding="utf-8")
    with REPORT_CSV.open("w", newline="", encoding="utf-8") as output:
        fields = list(pairs[0]) if pairs else ["mecanum_object", "obstruction_object", "aabb_overlap_xyz_mm", "exact_intersection_volume_mm3"]
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(pairs)
    print(json.dumps({key: value for key, value in summary.items() if key != "limitations"}, indent=2))
    if not all(summary["checks"].values()):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
