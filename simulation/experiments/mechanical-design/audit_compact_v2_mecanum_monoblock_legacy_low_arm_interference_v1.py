#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Quantify the legacy low-pivot arm overlap with Mecanum monoblocks and cap proxies."""
from __future__ import annotations

import json
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_legacy_low_arm_interference_v1.json"
CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
WHEEL_SIGNS = {
    "front_left": (-1, 1),
    "front_right": (-1, -1),
    "rear_left": (1, 1),
    "rear_right": (1, -1),
}


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def world_tree(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if not bm.faces:
        bm.free()
        raise RuntimeError(f"Object has no mesh faces: {obj.name}")
    bm.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree


def world_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(point[index] for point in points) for index in range(3)), tuple(max(point[index] for point in points) for index in range(3))


def aabb_overlap(first, second):
    a_min, a_max = first
    b_min, b_max = second
    return all(a_min[index] <= b_max[index] and b_min[index] <= a_max[index] for index in range(3))


def boolean_intersection_volume_mm3(first, second):
    a = bpy.data.objects.new(first.name + " | INTERSECTION CHECK", first.data.copy())
    b = bpy.data.objects.new(second.name + " | INTERSECTION CHECK", second.data.copy())
    bpy.context.scene.collection.objects.link(a)
    bpy.context.scene.collection.objects.link(b)
    a.matrix_world = first.matrix_world.copy()
    b.matrix_world = second.matrix_world.copy()
    bpy.ops.object.select_all(action="DESELECT")
    a.select_set(True)
    bpy.context.view_layer.objects.active = a
    modifier = a.modifiers.new(name="LEGACY_INTERSECTION_EXACT", type="BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean intersection failed: {result}")
    bm = bmesh.new()
    bm.from_mesh(a.data)
    volume = abs(float(bm.calc_volume(signed=True))) * 1e9 if bm.faces else 0.0
    bm.free()
    bpy.data.objects.remove(a, do_unlink=True)
    bpy.data.objects.remove(b, do_unlink=True)
    return volume


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    if len(caps) != 16 or len(monoblocks) != 16:
        raise RuntimeError(f"Expected 16 caps and monoblocks, got {len(caps)} / {len(monoblocks)}")
    cap_by_key = {identity(obj): obj for obj in caps}
    mono_by_key = {identity(obj): obj for obj in monoblocks}
    rows = []
    cap_collisions = 0
    monoblock_collisions = 0
    representative = None
    for key, cap in sorted(cap_by_key.items()):
        robot, wheel, side = key
        if wheel not in WHEEL_SIGNS:
            raise RuntimeError(f"Unknown wheel position: {wheel}")
        sx, sy = WHEEL_SIGNS[wheel]
        beam_name = f"{robot}_Arm_{sx}_{sy}_beam"
        beam = bpy.data.objects.get(beam_name)
        mono = mono_by_key[key]
        if beam is None or beam.type != "MESH":
            raise RuntimeError(f"Missing legacy low-pivot arm beam: {beam_name}")
        cap_box = world_bounds(cap)
        mono_box = world_bounds(mono)
        beam_box = world_bounds(beam)
        cap_candidate = aabb_overlap(cap_box, beam_box)
        mono_candidate = aabb_overlap(mono_box, beam_box)
        cap_pairs = len(world_tree(cap).overlap(world_tree(beam))) if cap_candidate else 0
        mono_pairs = len(world_tree(mono).overlap(world_tree(beam))) if mono_candidate else 0
        cap_collisions += int(cap_pairs > 0)
        monoblock_collisions += int(mono_pairs > 0)
        rows.append({
            "cap": cap.name,
            "monoblock": mono.name,
            "legacy_low_pivot_beam": beam.name,
            "cap_aabb_candidate": cap_candidate,
            "cap_surface_intersection_pairs": cap_pairs,
            "monoblock_aabb_candidate": mono_candidate,
            "monoblock_surface_intersection_pairs": mono_pairs,
        })
        if key == ("Front", "front_left", "LEFT"):
            representative = {
                "cap": cap.name,
                "monoblock": mono.name,
                "beam": beam.name,
                "cap_beam_boolean_intersection_volume_mm3": boolean_intersection_volume_mm3(cap, beam),
                "monoblock_beam_boolean_intersection_volume_mm3": boolean_intersection_volume_mm3(mono, beam),
            }

    status = (
        "LEGACY_LOW_PIVOT_ARM_PATH_COLLISION_BLOCKED_GEOMETRY_ONLY"
        if cap_collisions == 16 and monoblock_collisions == 16
        else "LEGACY_LOW_PIVOT_ARM_PATH_COLLISION_SCREEN_REQUIRES_REVIEW"
    )
    report = {
        "audit": "compact_v2_mecanum_monoblock_legacy_low_arm_interference_v1",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "method": "world-space AABB broad phase followed by BMesh BVHTree overlap; exact Boolean volume for one representative pair",
        "counts": {
            "caps": len(caps),
            "monoblocks": len(monoblocks),
            "legacy_low_pivot_beams_screened": 16,
            "cap_to_beam_intersections": cap_collisions,
            "monoblock_to_beam_intersections": monoblock_collisions,
        },
        "representative_exact_intersection_volume": representative,
        "interfaces": rows,
        "interpretation": [
            "The low-pivot scene contains active static arm-beam proxies that intersect the cap candidate on all 16 wheel-side interfaces.",
            "The original monoblocks also intersect the same arm beams on all 16 interfaces; the conflict predates the new cap geometry.",
            "For the representative Front/front_left/LEFT interface, Exact Boolean overlap volumes are recorded separately for the cap and original monoblock.",
            "This report preserves the blocked legacy arrangement as evidence. It does not classify the overlaps as an intended joint or structural contact.",
            "The later raised-pivot path is a separate kinematic proxy and must be checked independently; hiding low-pivot references is not itself proof of clearance.",
        ],
        "authorizations": {
            "low_pivot_arm_layout_accepted": False,
            "arm_to_mecanum_joint_defined": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": status,
        "counts": report["counts"],
        "representative_exact_intersection_volume": representative,
    }, indent=2))
    if cap_collisions != 16 or monoblock_collisions != 16:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
