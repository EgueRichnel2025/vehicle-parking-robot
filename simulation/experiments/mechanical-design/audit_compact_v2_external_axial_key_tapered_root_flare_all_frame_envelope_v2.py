#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the sharp root-flare clamp against every integer frame of the saved telescope animation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json"
REPORT = ROOT / "cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.json"
EXPECTED_START = 1
EXPECTED_END = 241
AABB_EPSILON_M = 1e-9
VOLUME_COLLISION_THRESHOLD_MM3 = 0.001


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def world_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return [[min(point[axis] for point in points), max(point[axis] for point in points)] for axis in range(3)]


def separation(a, b):
    gaps = []
    for axis in range(3):
        if a[axis][1] < b[axis][0]:
            gaps.append(b[axis][0] - a[axis][1])
        elif b[axis][1] < a[axis][0]:
            gaps.append(a[axis][0] - b[axis][1])
        else:
            gaps.append(0.0)
    return gaps


def exact_intersection_volume_mm3(a, b):
    temp = bpy.data.objects.new("_TEMP_ALL_FRAME_ROOT_FLARE_INTERSECTION", a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    modifier = temp.modifiers.new("_TEMP_EXACT_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.context.view_layer.objects.active = temp
    temp.select_set(True)
    bpy.context.view_layer.update()
    if "FINISHED" not in bpy.ops.object.modifier_apply(modifier=modifier.name):
        raise RuntimeError(f"Exact intersection failed: {a.name} / {b.name}")
    mesh = temp.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    volume = abs(bm.calc_volume(signed=True)) * abs(temp.matrix_world.to_3x3().determinant()) * 1e9
    bm.free()
    bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def assembly_components():
    names = [
        "ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH",
        "ROOT_CLAMP_BOTTOM_CAP",
        "ROOT_CLAMP_NEGATIVE_SIDE_CHEEK",
        "ROOT_CLAMP_POSITIVE_SIDE_CHEEK",
    ]
    for index, suffix in ((1, "N"), (1, "P"), (2, "N"), (2, "P")):
        names.extend(
            [
                f"ROOT_CLAMP_M6_BOLT_SHAFT_{index}{suffix}",
                f"ROOT_CLAMP_M6_HEAD_{index}{suffix}",
                f"ROOT_CLAMP_M6_NUT_{index}{suffix}",
            ]
        )
    return [bpy.data.objects[name] for name in names]


def main():
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    scene_hash = digest(SCENE)
    if build.get("output_scene_sha256") != scene_hash:
        raise RuntimeError("Sharp-flare scene hash does not match its builder report.")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    if (scene.frame_start, scene.frame_end) != (EXPECTED_START, EXPECTED_END):
        raise RuntimeError(
            f"Unexpected saved timeline: {scene.frame_start}..{scene.frame_end}; "
            f"expected {EXPECTED_START}..{EXPECTED_END}."
        )

    assembly = assembly_components()
    stages = sorted(
        (
            obj
            for obj in bpy.data.objects
            if obj.type == "MESH"
            and obj.name.startswith(("TELESCOPE_STAGE1_OUTER | ", "TELESCOPE_STAGE2_INNER | "))
        ),
        key=lambda obj: obj.name,
    )
    if len(assembly) != 16 or len(stages) != 16:
        raise RuntimeError(f"Expected 16 clamp components and 16 stages; got {len(assembly)} and {len(stages)}.")

    frame_summary = []
    collisions = []
    exact_candidates = []
    total_pairs = total_aabb_candidates = total_exact_tests = 0
    global_minimum_positive_gap = None
    global_minimum_positive_gap_case = None

    for frame in range(EXPECTED_START, EXPECTED_END + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        stage_bounds = {stage.name: world_bounds(stage) for stage in stages}
        frame_candidates = frame_exact_tests = frame_collisions = 0
        frame_min_positive_gap = None
        frame_min_positive_gap_case = None
        for component in assembly:
            component_bounds = world_bounds(component)
            for stage in stages:
                delta = separation(component_bounds, stage_bounds[stage.name])
                total_pairs += 1
                distance = sum(value * value for value in delta) ** 0.5
                if distance > AABB_EPSILON_M:
                    if frame_min_positive_gap is None or distance < frame_min_positive_gap:
                        frame_min_positive_gap = distance
                        frame_min_positive_gap_case = {
                            "clamp_component": component.name,
                            "telescope_stage": stage.name,
                            "aabb_separation_world_mm": [round(value * 1000.0, 6) for value in delta],
                        }
                    continue

                frame_candidates += 1
                total_aabb_candidates += 1
                frame_exact_tests += 1
                total_exact_tests += 1
                volume = exact_intersection_volume_mm3(component, stage)
                hit = volume > VOLUME_COLLISION_THRESHOLD_MM3
                if hit:
                    frame_collisions += 1
                    collisions.append(
                        {
                            "frame": frame,
                            "clamp_component": component.name,
                            "telescope_stage": stage.name,
                            "intersection_volume_mm3": round(volume, 6),
                        }
                    )
                if len(exact_candidates) < 250:
                    exact_candidates.append(
                        {
                            "frame": frame,
                            "clamp_component": component.name,
                            "telescope_stage": stage.name,
                            "intersection_volume_mm3": round(volume, 6),
                            "collision": hit,
                        }
                    )

        if frame_min_positive_gap is not None and (
            global_minimum_positive_gap is None or frame_min_positive_gap < global_minimum_positive_gap
        ):
            global_minimum_positive_gap = frame_min_positive_gap
            global_minimum_positive_gap_case = {
                "frame": frame,
                **frame_min_positive_gap_case,
                "minimum_aabb_distance_mm": round(frame_min_positive_gap * 1000.0, 6),
            }
        frame_summary.append(
            {
                "frame": frame,
                "pairs_screened": len(assembly) * len(stages),
                "aabb_candidates": frame_candidates,
                "exact_tests": frame_exact_tests,
                "collisions": frame_collisions,
                "minimum_positive_aabb_distance_mm": (
                    round(frame_min_positive_gap * 1000.0, 6) if frame_min_positive_gap is not None else None
                ),
                "minimum_positive_gap_pair": frame_min_positive_gap_case,
            }
        )

    expected_pairs = (EXPECTED_END - EXPECTED_START + 1) * len(assembly) * len(stages)
    checks = {
        "scene_hash_matches_builder_report": scene_hash == build["output_scene_sha256"],
        "saved_animation_covers_expected_241_integer_frames": (scene.frame_start, scene.frame_end)
        == (EXPECTED_START, EXPECTED_END),
        "sixteen_clamp_and_fastener_components_found": len(assembly) == 16,
        "sixteen_front_and_rear_telescope_stage_proxies_found": len(stages) == 16,
        "all_241_integer_frames_screened": len(frame_summary) == 241
        and [item["frame"] for item in frame_summary] == list(range(1, 242)),
        "all_61696_component_stage_pairs_screened": total_pairs == expected_pairs == 61696,
        "every_aabb_candidate_received_exact_boolean_test": total_aabb_candidates == total_exact_tests,
        "no_exact_intersection_above_volume_threshold": not collisions,
    }
    result = {
        "schema_version": "1.0",
        "study": "compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2",
        "status": (
            "SHARP_TAPERED_FLARE_CLEAR_OF_SAVED_TELESCOPE_PROXIES_AT_ALL_241_INTEGER_FRAMES"
            if all(checks.values())
            else "SHARP_TAPERED_FLARE_FRAME_SWEEP_REQUIRES_REVIEW"
        ),
        "scene": str(SCENE.relative_to(ROOT)),
        "scene_sha256": scene_hash,
        "builder_report": str(BUILD.relative_to(ROOT)),
        "frame_range": [EXPECTED_START, EXPECTED_END],
        "frame_count": len(frame_summary),
        "clamp_component_count": len(assembly),
        "telescope_stage_count": len(stages),
        "pairs_per_frame": len(assembly) * len(stages),
        "total_pairs_screened": total_pairs,
        "total_aabb_candidates": total_aabb_candidates,
        "total_exact_tests": total_exact_tests,
        "aabb_disjoint_pairs": total_pairs - total_aabb_candidates,
        "collision_count": len(collisions),
        "collisions": collisions,
        "exact_candidate_samples": exact_candidates,
        "global_minimum_positive_aabb_distance_mm": (
            round(global_minimum_positive_gap * 1000.0, 6) if global_minimum_positive_gap is not None else None
        ),
        "global_minimum_positive_gap_case": global_minimum_positive_gap_case,
        "frame_summary": frame_summary,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "Every integer frame of the saved 1..241 telescope animation is tested; sub-frame continuous collision detection is not performed.",
            "AABB-disjoint pairs cannot intersect; every overlapping AABB candidate receives Blender Exact Boolean INTERSECT.",
            "The saved animation's telescope stages are tested against the 16 root-clamp and M6 proxy components; no dynamic yaw is included.",
            "All geometry is CAD proxy geometry, not physical metrology; tolerance, loaded deflection and structural capacity are not assessed.",
        ],
        "authorizations": {
            "all_integer_animation_frames_screened": len(frame_summary) == 241,
            "subframe_continuous_collision_detection_verified": False,
            "dynamic_yaw_verified": False,
            "loaded_deflection_verified": False,
            "structural_release": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "status": result["status"],
                "frame_count": result["frame_count"],
                "total_pairs": total_pairs,
                "AABB_candidates": total_aabb_candidates,
                "exact_tests": total_exact_tests,
                "collisions": len(collisions),
                "minimum_positive_clearance_mm": result["global_minimum_positive_aabb_distance_mm"],
                "checks": checks,
                "report": str(REPORT),
            },
            indent=2,
        )
    )
    if not all(checks.values()):
        raise RuntimeError(f"All-frame sharp-flare envelope failed: {checks}")


if __name__ == "__main__":
    main()
