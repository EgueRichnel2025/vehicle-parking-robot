#!/usr/bin/env python3
"""Screen side torch access and simple insertion paths for the V8 relief saddle.

This is a Blender geometry screen on the existing R=2 mm scenario. It checks
normal-to-side ray obstruction and Boolean intersections at sampled rigid
translations. It is not a complete swept-volume, robot reach, torch, weld or
manufacturing validation.
"""
from __future__ import annotations

import json
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_relief_family_v1.blend"
REPORT = ROOT / "cad/reports/robot/front_arm_v8_relief_access_sequence_v1.json"
MM = 0.001
VOLUME_TOL_MM3 = 1e-5


def ray_hits(bvh: BVHTree, origin: Vector, direction: Vector, max_distance: float = 0.08):
    first = bvh.ray_cast(origin, direction, max_distance)
    if first[0] is None:
        return None
    second_origin = first[0] + direction * 1e-6
    second = bvh.ray_cast(second_origin, direction, max_distance)
    if second[0] is None:
        return {"entry_distance_mm": first[3] / MM, "exit_found": False}
    return {
        "entry_distance_mm": first[3] / MM,
        "exit_distance_from_entry_mm": second[3] / MM,
        "exit_found": True,
    }


def boolean_intersection_volume_mm3(a, b, translation_mm=(0.0, 0.0, 0.0)):
    temp = bpy.data.objects.new("TEMP_ACCESS_INTERSECTION", a.data.copy())
    bpy.context.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    temp.location += Vector(translation_mm) * MM
    modifier = temp.modifiers.new("TEMP_EXACT_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.context.view_layer.update()
    evaluated = temp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    volume = abs(bm.calc_volume(signed=True)) / (MM ** 3)
    face_count = len(bm.faces)
    bm.free()
    evaluated.to_mesh_clear()
    mesh_copy = temp.data
    bpy.data.objects.remove(temp, do_unlink=True)
    if mesh_copy.users == 0:
        bpy.data.meshes.remove(mesh_copy)
    return {"volume_mm3": volume, "intersection_faces": face_count,
            "collision_above_tolerance": volume > VOLUME_TOL_MM3}


def main():
    if not SCENE.exists():
        raise FileNotFoundError(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    saddle = bpy.data.objects["SADDLE_BASE_R12_SCENARIO.001"]  # R=2 mm row
    rhs = bpy.data.objects["RHS_R4p5_SCENARIO.001"]
    welds = [bpy.data.objects["WELD_LEFT_R2MM"], bpy.data.objects["WELD_RIGHT_R2MM"]]
    row_y_mm = 90.0

    # Screen direct lateral access at the 25 combinations of X/Z stations on
    # each side. The probe crosses the entire 12 mm nominal saddle side wall.
    bm = bmesh.new()
    bm.from_mesh(saddle.data)
    bm.transform(saddle.matrix_world)
    bvh = BVHTree.FromBMesh(bm, epsilon=1e-9)
    rays = []
    for side in ("LEFT", "RIGHT"):
        for x_mm in (5.0, 10.0, 15.0, 20.0, 24.0):
            for z_mm in (20.0, 25.0, 30.0, 35.0, 39.0):
                if side == "LEFT":
                    origin = Vector((x_mm * MM, (row_y_mm - 70.0) * MM, z_mm * MM))
                    direction = Vector((0.0, 1.0, 0.0))
                else:
                    origin = Vector((x_mm * MM, (row_y_mm + 70.0) * MM, z_mm * MM))
                    direction = Vector((0.0, -1.0, 0.0))
                hit = ray_hits(bvh, origin, direction)
                rays.append({"side": side, "x_mm": x_mm, "z_mm": z_mm, "hit": hit})
    bm.free()
    ray_hits_count = sum(item["hit"] is not None for item in rays)
    two_surface_hits = sum(bool(item["hit"] and item["hit"].get("exit_found")) for item in rays)
    wall_chords = [item["hit"]["exit_distance_from_entry_mm"] for item in rays
                   if item["hit"] and item["hit"].get("exit_found")]

    # Rigid translation samples from one side/below toward the final pose.
    # These are discrete collision screens, not continuous swept-volume proofs.
    path_offsets = {
        "axial_from_minus_x": [(v, 0.0, 0.0) for v in (-40, -32, -24, -16, -8, -4, -2, 0)],
        "vertical_from_below": [(0.0, 0.0, v) for v in (-40, -32, -24, -16, -8, -4, -2, 0)],
        "lateral_from_minus_y": [(0.0, v, 0.0) for v in (-40, -32, -24, -16, -8, -4, -2, 0)],
    }
    path_results = {}
    targets = [("RHS", rhs), ("WELD_LEFT", welds[0]), ("WELD_RIGHT", welds[1])]
    for path_name, offsets in path_offsets.items():
        samples = []
        for offset in offsets:
            component_intersections = {
                name: boolean_intersection_volume_mm3(saddle, target, offset)
                for name, target in targets
            }
            collisions = [name for name, result in component_intersections.items()
                          if result["collision_above_tolerance"]]
            samples.append({
                "saddle_translation_mm": list(offset),
                "component_intersections": component_intersections,
                "colliding_components": collisions,
                "collision": bool(collisions),
            })
        nonfinal = [item for item in samples if item["saddle_translation_mm"] != [0.0, 0.0, 0.0]]
        first = next((item for item in nonfinal if item["collision"]), None)
        final = samples[-1]
        path_results[path_name] = {
            "sample_count": len(samples),
            "max_translation_step_mm": 8.0,
            "samples": samples,
            "first_sampled_collision_translation_mm": first["saddle_translation_mm"] if first else None,
            "collision_free_to_final_pose": not any(item["collision"] for item in nonfinal),
            "final_pose_below_intersection_tolerance": not final["collision"],
        }

    report = {
        "study": "front_arm_v8_relief_access_sequence_v1",
        "status": "geometric_access_blockage_and_insertion_collision_screen",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "representative_scenario": {
            "junction_radius_mm": 2.0,
            "rhs_outer_corner_radius_mm_scenario": 4.5,
            "saddle_nominal_sidewall_thickness_mm": 12.0,
            "nominal_interface_gap_mm_scenario": 0.0,
            "weld_leg_mm_assumed_not_selected": 3.0,
            "physical_measurement": False,
        },
        "side_access_screen": {
            "method": "straight lateral rays through the saddle side wall toward the RHS side/weld region",
            "sample_count": len(rays),
            "ray_hits_on_saddle": ray_hits_count,
            "entry_and_exit_hits": two_surface_hits,
            "expected_sidewall_chord_mm": 12.0,
            "measured_chord_min_mm": min(wall_chords) if wall_chords else None,
            "measured_chord_max_mm": max(wall_chords) if wall_chords else None,
            "all_probes_cross_saddle_wall": ray_hits_count == len(rays) and two_surface_hits == len(rays),
            "samples": rays,
            "interpretation": "The direct normal-to-side access corridor is occupied by the saddle side wall at every sampled station. This does not exclude every possible angled torch pose; no torch body, nozzle, hand, robot, fixture or weld-pool envelope is modeled.",
        },
        "preweld_then_install_screen": {
            "method": "exact Boolean intersection volume at discrete rigid translations of the relieved saddle against the RHS and pre-existing weld solids",
            "volume_collision_tolerance_mm3": VOLUME_TOL_MM3,
            "paths": path_results,
            "interpretation": "The tested straight axial, vertical and lateral translation paths encounter solid intersections before the final pose. The final pose returns below the numerical volume threshold because the relief pockets are complementary to the weld proxies. Sampling is discrete and does not prove all possible insertion motions are impossible.",
        },
        "decision": "The current relieved wraparound saddle has no demonstrated weld/access/assembly sequence. Do not proceed to FEM or manufacturing on this interface. Redesign the attachment so the weld is externally accessible after assembly, or develop and prove a different split/sequence concept with a continuous swept-volume and real tool envelope.",
        "not_performed": [
            "No full 6-DOF swept-volume or rotational insertion search",
            "No torch/nozzle/hand/robot/fixture envelope or minimum clearance calculation",
            "No weld deposition, process, WPS/PQR, inspection or metallurgical validation",
            "No material/section strength, FEA, fatigue, proof test or vehicle lifting validation",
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
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("SIDE_ACCESS", json.dumps(report["side_access_screen"], sort_keys=True))
    for name, result in path_results.items():
        print("PATH", name, "first_collision", result["first_sampled_collision_translation_mm"],
              "collision_free", result["collision_free_to_final_pose"],
              "final_clear", result["final_pose_below_intersection_tolerance"])
    print("REPORT", REPORT)
    if not report["side_access_screen"]["all_probes_cross_saddle_wall"]:
        raise RuntimeError("side access screen did not cross the saddle wall at every sample")
    if not all(not item["collision_free_to_final_pose"] and item["final_pose_below_intersection_tolerance"]
               for item in path_results.values()):
        raise RuntimeError("unexpected insertion path result; inspect report before proceeding")


if __name__ == "__main__":
    main()
