#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and independently recheck the V8 matched weld-relief scenario."""
from __future__ import annotations

import json
from pathlib import Path

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_assembly_fusion_relief_v1.blend"
REPORT_PATH = ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1.json"
OUTPUT_PATH = ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1_validation.json"


def boolean_intersection_volume(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> dict:
    temporary = bpy.data.objects.new("_TEMP_FUSION_RELIEF_INTERSECTION", obj_a.data.copy())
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
        raise RuntimeError(f"Exact Boolean intersection failed for {obj_a.name}/{obj_b.name}")
    bm = bmesh.new()
    bm.from_mesh(temporary.data)
    vertices, faces = len(bm.verts), len(bm.faces)
    volume = abs(float(bm.calc_volume(signed=True))) * 1_000_000_000.0
    bm.free()
    mesh = temporary.data
    bpy.data.objects.remove(temporary, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return {"intersection_vertices": vertices, "intersection_faces": faces, "intersection_volume_mm3": volume}


def mesh_summary(obj: bpy.types.Object) -> dict:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    edge_count = len(bm.edges)
    summary = {
        "vertices": len(bm.verts),
        "edges": edge_count,
        "faces": len(bm.faces),
        "boundary_edges": sum(len(edge.link_faces) == 1 for edge in bm.edges),
        "loose_edges": sum(len(edge.link_faces) == 0 for edge in bm.edges),
        "non_manifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "signed_volume_mm3": float(bm.calc_volume(signed=True)) * 1_000_000_000.0,
    }
    adjacency = {vert.index: {edge.other_vert(vert).index for edge in vert.link_edges} for vert in bm.verts}
    seen: set[int] = set()
    components = 0
    for start in range(len(bm.verts)):
        if start in seen:
            continue
        components += 1
        stack = [start]
        seen.add(start)
        while stack:
            for nxt in adjacency[stack.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
    summary["connected_components"] = components
    summary["closed_manifold"] = summary["boundary_edges"] == 0 and summary["loose_edges"] == 0 and summary["non_manifold_edges"] == 0
    summary["positive_volume"] = summary["signed_volume_mm3"] > 0
    bm.free()
    return summary


def main() -> None:
    if not SCENE_PATH.is_file() or not REPORT_PATH.is_file():
        raise FileNotFoundError("Build the V8 fusion-relief scene before validation")
    source_report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    bpy.context.view_layer.update()
    rhs = bpy.data.objects["RHS_76x88x4p5_R4p5_SCENARIO"]
    saddle = bpy.data.objects["SADDLE_U_R12_MATCHED_FUSION_RELIEF_SCENARIO"]
    left = bpy.data.objects["WELD_LEFT_CONTINUOUS_C"]
    right = bpy.data.objects["WELD_RIGHT_CONTINUOUS_C"]

    mesh_stats = {obj.name: mesh_summary(obj) for obj in (rhs, saddle, left, right)}
    intersections = {
        "rhs_to_saddle": boolean_intersection_volume(rhs, saddle),
        "saddle_to_left_weld": boolean_intersection_volume(saddle, left),
        "saddle_to_right_weld": boolean_intersection_volume(saddle, right),
        "left_weld_to_right_weld": boolean_intersection_volume(left, right),
    }
    side_plane_checks = {}
    for side, weld in (("LEFT", left), ("RIGHT", right)):
        y_values = [float((weld.matrix_world @ vertex.co).y) * 1000.0 for vertex in weld.data.vertices]
        if side == "LEFT":
            passed = all(y <= -38.0 + 1e-4 for y in y_values)
            minimum_clearance = min(-38.0 - y for y in y_values)
        else:
            passed = all(y >= 38.0 - 1e-4 for y in y_values)
            minimum_clearance = min(y - 38.0 for y in y_values)
        side_plane_checks[side] = {
            "all_bead_vertices_on_or_outside_rhs_outer_side_plane": passed,
            "minimum_outward_clearance_mm": minimum_clearance,
        }

    mesh_checks = {
        name + "_closed_manifold": item["closed_manifold"]
        for name, item in mesh_stats.items()
    }
    mesh_checks.update({name + "_positive_volume": item["positive_volume"] for name, item in mesh_stats.items()})
    mesh_checks["relieved_saddle_is_single_component"] = mesh_stats[saddle.name]["connected_components"] == 1
    mesh_checks["relief_volume_matches_builder_report_within_0p02mm3"] = abs(
        abs(mesh_stats[saddle.name]["signed_volume_mm3"]) - source_report["relief_operation"]["relieved_saddle_volume_mm3"]
    ) < 0.02

    intersection_checks = {
        key + "_below_1e-6_mm3": value["intersection_volume_mm3"] < 1e-6
        for key, value in intersections.items()
    }
    checks = {
        **mesh_checks,
        **intersection_checks,
        "left_bead_rhs_side_plane_screen_passes": side_plane_checks["LEFT"]["all_bead_vertices_on_or_outside_rhs_outer_side_plane"],
        "right_bead_rhs_side_plane_screen_passes": side_plane_checks["RIGHT"]["all_bead_vertices_on_or_outside_rhs_outer_side_plane"],
        "all_engineering_authorizations_false": all(value is False for value in source_report["scope"].values()),
    }
    passed = all(checks.values())
    report = {
        "study": "front_arm_v8_joint_assembly_fusion_relief_v1_validation",
        "status": "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_ENGINEERING_RELEASE" if passed else "VALIDATION_NOT_PASSED",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "source_geometry_report": str(REPORT_PATH.relative_to(ROOT)),
        "mesh_statistics": mesh_stats,
        "pair_intersection_results": intersections,
        "rhs_side_plane_checks": side_plane_checks,
        "checks": checks,
        "all_checks_passed": passed,
        "limitations": [
            "Exact Boolean complementarity verifies only the generated tessellated scenario; it does not define a real weld preparation or fusion boundary.",
            "The RHS/bead contact uses an analytic side-plane half-space screen because the interface is coplanar; Boolean contact volume alone is ambiguous.",
            "No physical dimensions, section certificates, weld procedure, weld size, material properties, structural calculation, fatigue, FEA or fabrication release is established.",
            "No V5 attachment compatibility or vehicle lifting authorization is implied.",
        ],
        "authorization": {
            "fit_accepted": False,
            "weld_size_selected": False,
            "weld_code_checked": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_authorized": False,
        },
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "checks": checks,
                      "pair_intersection_results": intersections,
                      "validation_report": str(OUTPUT_PATH)}, indent=2))
    if not passed:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
