#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fuse each integrated Mecanum external spider into one watertight proxy solid."""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integrated_external_spider_candidate_v1.blend"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_external_spider_monoblock_candidate_v1.json"
PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_INTEGRATED"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
TREAD_RADIUS_MM = 44.2
AXIAL_LIMIT_MM = 44.0


def object_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(p[i] for p in points) for i in range(3)), tuple(max(p[i] for p in points) for i in range(3))


def aabb_overlap(a, b, eps=1e-6):
    a0, a1 = a
    b0, b1 = b
    return all(a0[i] <= b1[i] + eps and b0[i] <= a1[i] + eps for i in range(3))


def surface_screen(first, second):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    second_data = [(obj, object_bounds(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in second]
    candidates = 0
    hits = []
    for obj in first:
        bounds = object_bounds(obj)
        tree = BVHTree.FromObject(obj, depsgraph, epsilon=0.0)
        for other, other_bounds, other_tree in second_data:
            if not aabb_overlap(bounds, other_bounds):
                continue
            candidates += 1
            overlap = tree.overlap(other_tree)
            if overlap:
                hits.append({"first": obj.name, "second": other.name, "surface_intersection_pairs": len(overlap)})
    return candidates, hits


def recalculate_mesh_normals(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def topology_metrics(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    boundary_edges = sum(1 for edge in bm.edges if edge.is_boundary)
    nonmanifold_edges = sum(1 for edge in bm.edges if len(edge.link_faces) > 2 or edge.is_wire)
    components = 0
    unseen = set(bm.verts)
    while unseen:
        components += 1
        seed = unseen.pop()
        stack = [seed]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    volume = abs(float(bm.calc_volume(signed=True))) * 1e9
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "boundary_or_nonmanifold_edges": nonmanifold_edges,
        "connected_components": components,
        "volume_mm3": volume,
        "watertight": boundary_edges == 0 and nonmanifold_edges == 0,
    }
    bm.free()
    return result


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    components = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(PREFIX)]
    if len(components) != 304:
        raise RuntimeError(f"Expected 304 reinforcement proxies, got {len(components)}")

    groups: dict[tuple[str, str, str], list] = {}
    for obj in components:
        parts = [part.strip() for part in obj.name.split("|")]
        if len(parts) < 4:
            raise RuntimeError(f"Unexpected reinforcement object name: {obj.name}")
        key = (parts[1], parts[2], parts[-1])
        groups.setdefault(key, []).append(obj)
    if len(groups) != 16 or any(len(items) != 19 for items in groups.values()):
        raise RuntimeError(f"Expected 16 groups of 19 components; got {len(groups)} groups with {[len(v) for v in groups.values()]}")

    collection = bpy.data.collections.new("FUSED EXTERNAL SPIDER MONOBLOCKS | 16 wheel-side parts")
    scene.collection.children.link(collection)
    fused = []
    topology = []
    for (robot, wheel, side), items in sorted(groups.items()):
        ring = next((obj for obj in items if "_HUB_RING |" in obj.name), None)
        if ring is None:
            raise RuntimeError(f"Missing hub ring for {(robot, wheel, side)}")
        # The collection-operand boolean left disconnected shells and open edges.
        # Fuse each arm and its matching pad sequentially after normalizing operand
        # winding. The alternating order grows one continuous carrier from the hub.
        operands = sorted(
            [obj for obj in items if obj is not ring],
            key=lambda obj: (
                int(obj.name.split("|")[3].strip()),
                0 if "_RADIAL_ARM |" in obj.name else 1,
            ),
        )
        recalculate_mesh_normals(ring.data)
        for index, original in enumerate(operands, 1):
            duplicate = bpy.data.objects.new(original.name + " | UNION OPERAND", original.data.copy())
            scene.collection.objects.link(duplicate)
            duplicate.matrix_world = original.matrix_world.copy()
            recalculate_mesh_normals(duplicate.data)

            bpy.ops.object.select_all(action="DESELECT")
            ring.select_set(True)
            bpy.context.view_layer.objects.active = ring
            modifier = ring.modifiers.new(name=f"FUSE_COMPONENT_{index:02d}", type="BOOLEAN")
            modifier.operation = "UNION"
            modifier.solver = "EXACT"
            modifier.operand_type = "OBJECT"
            modifier.object = duplicate
            bpy.context.view_layer.update()
            result = bpy.ops.object.modifier_apply(modifier=modifier.name)
            bpy.data.objects.remove(duplicate, do_unlink=True)
            if "FINISHED" not in result:
                raise RuntimeError(f"Boolean union did not finish for {(robot, wheel, side, index)}: {result}")

        for original in operands:
            bpy.data.objects.remove(original, do_unlink=True)

        old_name = ring.name
        ring.name = f"{MONOBLOCK_PREFIX} | {robot} | {wheel} | {side}"
        ring.data.name = ring.name + "_MESH"
        if collection not in ring.users_collection:
            collection.objects.link(ring)
        ring["topology_role"] = "FUSED_EXTERNAL_SPIDER_MONOBLOCK_PROXY"
        ring["study_status"] = "PACKAGING_AND_TOPOLOGY_SCREEN_ONLY_NOT_STRUCTURAL"
        ring["source_component_count"] = 19
        ring["boolean_union_method"] = "SEQUENTIAL_EXACT_OBJECT_UNION_WITH_NORMAL_RECALCULATION"
        ring["physical_component"] = False
        ring["carrier_load_path_validated"] = False
        ring["bearing_selected"] = False
        ring["structural_release"] = False
        ring["manufacturing_release_authorized"] = False
        ring["axial_retention_defined"] = False
        ring["wheel_position"] = wheel
        ring["robot_end"] = robot
        ring["face_side"] = side
        metrics = topology_metrics(ring)
        metrics.update({"object": ring.name, "robot_end": robot, "wheel_position": wheel, "face_side": side})
        topology.append(metrics)
        fused.append(ring)
        print(f"FUSED {old_name} -> {ring.name}: {metrics['faces']} faces, {metrics['connected_components']} component(s), watertight={metrics['watertight']}")

    bpy.context.view_layer.update()
    rollers = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER |")]
    pins = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER_AXLE_PIN |")]
    hubs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_HOLLOW_HUB_SLEEVE |")]
    cartridges = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |")]
    standoffs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |")]
    plates = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_SIDE_PLATE |")]
    obstacles = rollers + pins + hubs + cartridges + standoffs
    candidates, hits = surface_screen(fused, obstacles)

    radial_extents = [math.hypot(float(v.co.x), float(v.co.z)) * 1000.0 for obj in fused for v in obj.data.vertices]
    max_radius = max(radial_extents)
    outer_diameter = 2.0 * max_radius
    half_width = max(abs(float(v.co.y)) * 1000.0 for obj in fused for v in obj.data.vertices)
    axial_width = 2.0 * half_width
    plate_radii = [max(math.hypot(float(v.co.x), float(v.co.z)) for v in obj.data.vertices) * 1000.0 for obj in plates]
    overhang = max_radius - min(plate_radii)
    all_topology_pass = all(row["watertight"] and row["connected_components"] == 1 and row["volume_mm3"] > 0.0 for row in topology)
    counts_pass = len(fused) == 16 and len(rollers) == 72 and len(pins) == 72 and len(standoffs) == 144
    envelope_pass = outer_diameter <= 2.0 * TREAD_RADIUS_MM and axial_width <= AXIAL_LIMIT_MM
    status = "EXTERNAL_SPIDER_MONOBLOCK_TOPOLOGY_AND_PACKAGING_PASS_GEOMETRY_ONLY" if counts_pass and all_topology_pass and not hits and envelope_pass else "EXTERNAL_SPIDER_MONOBLOCK_REQUIRES_REDESIGN"

    scene["study"] = "compact_v2_mecanum_external_spider_monoblock_candidate_v1"
    scene["study_status"] = status
    scene["external_spider_monoblock_count"] = len(fused)
    scene["external_spider_source_proxy_count"] = 304
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    report = {
        "audit": "compact_v2_mecanum_external_spider_monoblock_candidate_v1",
        "status": status,
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "counts": {
            "monoblocks": len(fused), "original_proxy_components": len(components),
            "wheel_assemblies": 8, "rollers": len(rollers), "replacement_pins": len(pins),
            "cartridges": len(cartridges), "axial_standoffs": len(standoffs),
        },
        "topology": {
            "all_monoblocks_watertight": all(row["watertight"] for row in topology),
            "all_monoblocks_single_connected_component": all(row["connected_components"] == 1 for row in topology),
            "minimum_volume_mm3": min(row["volume_mm3"] for row in topology),
            "maximum_volume_mm3": max(row["volume_mm3"] for row in topology),
            "parts": topology,
        },
        "geometry": {
            "maximum_outer_diameter_mm": outer_diameter,
            "nominal_tread_envelope_diameter_mm": 2.0 * TREAD_RADIUS_MM,
            "minimum_radial_clearance_to_tread_envelope_mm": TREAD_RADIUS_MM - max_radius,
            "maximum_axial_width_mm": axial_width,
            "axial_packaging_limit_mm": AXIAL_LIMIT_MM,
            "remaining_axial_margin_mm": AXIAL_LIMIT_MM - axial_width,
            "maximum_radial_overhang_beyond_sideplate_mm": overhang,
        },
        "collision_screen": {
            "method": "world-space AABB broad phase followed by Blender BVHTree surface-overlap test",
            "reinforcement_to_rollers_pins_hubs_cartridges_and_standoffs": {
                "aabb_candidate_pairs": candidates,
                "surface_intersection_object_pairs": len(hits),
                "collisions": hits,
            },
        },
        "limitations": [
            "The Boolean union creates one watertight proxy solid per wheel-side assembly, but does not create a released or validated structural carrier.",
            "Contact area and attachment of each monoblock to the sideplate are not designed; fasteners, welds, preload and local plate bending remain unvalidated.",
            "Pin axial retention remains undefined.",
            "The support standoff minimum local radial wall remains approximately 0.288 mm and its sideplate-edge margin remains approximately 0.260 mm.",
            "The monoblocks are checked for topology, packaging and intersections only; no stress, stiffness, fatigue, buckling, bearing-life or loaded kinematic analysis is included.",
        ],
        "authorizations": {
            "bearing_selected": False, "carrier_load_path_validated": False,
            "loaded_motion_authorized": False, "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({"status": status, "counts": report["counts"], "topology": {k: v for k, v in report["topology"].items() if k != "parts"}, "geometry": report["geometry"], "collision_pairs": len(hits)}, indent=2))
    if status == "EXTERNAL_SPIDER_MONOBLOCK_REQUIRES_REDESIGN":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
