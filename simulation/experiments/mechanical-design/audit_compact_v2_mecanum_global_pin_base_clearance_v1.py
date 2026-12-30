#!/usr/bin/env python3
"""Screen all through-pin shafts and coaxial seat envelopes against base proxies.

The four vehicle base objects are open, disconnected, non-manifold mesh envelopes.
BVH intersections and Exact Boolean outputs are intentionally reported as
blocking diagnostics only, not as qualified watertight-solid interference data.
The source .blend is opened read-only and is never saved.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path.cwd()
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
SEAT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_coaxial_retainer_seat_carrier_screen_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_global_pin_base_clearance_v1.json"
BASE_NAMES = ("Front_Compact_v2_Base_00", "Front_Compact_v2_Base_03", "Rear_Compact_v2_Base_00", "Rear_Compact_v2_Base_03")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def topology(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    unseen = set(bm.verts)
    components: list[int] = []
    while unseen:
        seed = unseen.pop()
        stack = [seed]
        size = 1
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
                    size += 1
        components.append(size)
    result = {
        "vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
        "connected_components": len(components),
        "component_vertex_counts": sorted(components, reverse=True),
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
    }
    result["closed_manifold"] = bool(bm.faces) and result["nonmanifold_edges"] == 0 and result["boundary_edges"] == 0
    bm.free()
    return result


def world_mesh(obj: bpy.types.Object, depsgraph) -> tuple[list[Vector], list[tuple[int, ...]], tuple[list[float], list[float]]]:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        matrix = evaluated.matrix_world
        vertices = [matrix @ vertex.co for vertex in mesh.vertices]
        faces = [tuple(poly.vertices) for poly in mesh.polygons]
    finally:
        evaluated.to_mesh_clear()
    bounds = (
        [min(vertex[i] for vertex in vertices) for i in range(3)],
        [max(vertex[i] for vertex in vertices) for i in range(3)],
    )
    return vertices, faces, bounds


def bounds_overlap(a, b) -> bool:
    return all(a[0][i] <= b[1][i] + 1e-6 and b[0][i] <= a[1][i] + 1e-6 for i in range(3))


def target_base(shaft: dict[str, Any]) -> str:
    platform, wheel, _index = shaft["source_pin"].split(" | ", 1)[1].split(" | ")
    suffix = "00" if wheel.endswith("left") else "03"
    return f"{platform}_Compact_v2_Base_{suffix}"


def exact_boolean_diagnostic(shaft_obj: bpy.types.Object, base_obj: bpy.types.Object) -> dict[str, Any]:
    probe = shaft_obj.copy()
    probe.data = shaft_obj.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name="DIAGNOSTIC_EXACT_SHAFT_BASE_INTERSECTION", type="BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = base_obj
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        bm = bmesh.new()
        bm.from_mesh(probe.data)
        volume = abs(bm.calc_volume(signed=True)) * 1e9 if bm.faces else 0.0
        record = {
            "vertices": len(bm.verts), "faces": len(bm.faces),
            "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
            "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
            "exact_boolean_output_volume_mm3_diagnostic_only": volume,
            "classification": "POSITIVE_EXACT_OUTPUT_DIAGNOSTIC" if volume > 1e-4 else "EMPTY_OR_NEAR_ZERO_EXACT_OUTPUT_DIAGNOSTIC",
            "authoritative_solid_interference_proof": False,
        }
        bm.free()
        return record
    except Exception as exc:
        return {"classification": "EXACT_BOOLEAN_ERROR_DIAGNOSTIC", "authoritative_solid_interference_proof": False, "error": f"{type(exc).__name__}: {exc}"}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)


def main() -> None:
    for path in (SCENE, PIN_REPORT, SEAT_REPORT):
        if not path.exists():
            raise FileNotFoundError(path)
    scene_hash_before = sha256(SCENE)
    pin_hash = sha256(PIN_REPORT)
    seat_hash = sha256(SEAT_REPORT)
    pin_data = load_json(PIN_REPORT)
    seat_data = load_json(SEAT_REPORT)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    depsgraph = bpy.context.evaluated_depsgraph_get()

    bases = {name: bpy.data.objects[name] for name in BASE_NAMES}
    base_records = [{"object": name, "topology": topology(obj)} for name, obj in bases.items()]

    # Cache every visible mesh in world coordinates, retaining the shaft itself
    # as an obstacle for every other object and testing all 72 shafts globally.
    obstacles = []
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        try:
            if not obj.visible_get(view_layer=bpy.context.view_layer):
                continue
        except TypeError:
            if obj.hide_get() or obj.hide_viewport:
                continue
        vertices, faces, bounds = world_mesh(obj, depsgraph)
        if vertices and faces:
            obstacles.append({"name": obj.name, "bounds": bounds, "tree": BVHTree.FromPolygons(vertices, faces, all_triangles=False)})

    shaft_bvh_records = []
    exact_records = []
    for shaft in pin_data["shaft_records"]:
        suffix = shaft["source_pin"].split(" | ", 1)[1]
        shaft_name = "MECANUM_AXLE_THROUGH_PIN_SCREEN_V1 | " + suffix
        shaft_obj = bpy.data.objects[shaft_name]
        vertices, faces, bounds = world_mesh(shaft_obj, depsgraph)
        tree = BVHTree.FromPolygons(vertices, faces, all_triangles=False)
        overlaps = []
        for obstacle in obstacles:
            if obstacle["name"] == shaft_name or not bounds_overlap(bounds, obstacle["bounds"]):
                continue
            pairs = tree.overlap(obstacle["tree"])
            if pairs:
                overlaps.append({"object": obstacle["name"], "triangle_pair_count": len(pairs)})
        shaft_bvh_records.append({
            "pin": shaft["source_pin"], "root": shaft["root"], "shaft_object": shaft_name,
            "surface_overlaps": overlaps, "triangle_pair_count": sum(item["triangle_pair_count"] for item in overlaps),
        })
        base_name = target_base(shaft)
        exact_records.append({"pin": shaft["source_pin"], "root": shaft["root"], "base_proxy": base_name,
                              "result": exact_boolean_diagnostic(shaft_obj, bases[base_name])})
        if len(shaft_bvh_records) % 18 == 0:
            print("PROGRESS", len(shaft_bvh_records), "shafts; BVH overlaps", sum(bool(x["surface_overlaps"]) for x in shaft_bvh_records))

    obstacle_totals: Counter[str] = Counter()
    for record in shaft_bvh_records:
        for item in record["surface_overlaps"]:
            obstacle_totals[item["object"]] += item["triangle_pair_count"]
    positive_exact = [x for x in exact_records if x["result"]["classification"] == "POSITIVE_EXACT_OUTPUT_DIAGNOSTIC"]
    empty_exact = [x for x in exact_records if x["result"]["classification"] == "EMPTY_OR_NEAR_ZERO_EXACT_OUTPUT_DIAGNOSTIC"]
    exact_errors = [x for x in exact_records if x["result"]["classification"] == "EXACT_BOOLEAN_ERROR_DIAGNOSTIC"]
    seat_overlaps: Counter[str] = Counter()
    for item in seat_data["collision_screen"]["overlap_examples"]:
        for overlap in item["candidate_pad_surface_overlaps"]:
            seat_overlaps[overlap["object"]] += overlap["triangle_pair_count"]

    scene_hash_after = sha256(SCENE)
    report = {
        "audit": "compact_v2_mecanum_global_pin_base_clearance_v1",
        "date": "2026-12-30",
        "status": "VEHICLE_GLOBAL_PIN_BASE_CLEARANCE_NOT_DEMONSTRATED_COAXIAL_SEAT_CANDIDATE_REJECTED",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "pin_report": str(PIN_REPORT.relative_to(ROOT)),
        "seat_report": str(SEAT_REPORT.relative_to(ROOT)),
        "source_scene_sha256_before": scene_hash_before,
        "source_scene_sha256_after": scene_hash_after,
        "source_scene_unchanged": scene_hash_before == scene_hash_after,
        "pin_report_sha256": pin_hash,
        "seat_report_sha256": seat_hash,
        "counts": {"through_pin_shafts": len(pin_data["shaft_records"]), "visible_mesh_obstacles": len(obstacles),
                   "base_proxy_meshes": len(base_records), "seat_pads": seat_data["collision_screen"]["seat_pads_total"]},
        "base_proxy_topology": {
            "records": base_records,
            "all_base_meshes_closed_manifold": all(x["topology"]["closed_manifold"] for x in base_records),
            "interpretation": "Each base object is six disconnected open quad patches, not a stitched watertight solid. Boolean volumes against these surfaces are diagnostic only.",
        },
        "through_pin_vehicle_global_surface_screen": {
            "method": "BVH triangle-surface overlap after world-space AABB prefilter against every visible mesh object; exclude only the tested shaft itself.",
            "shafts_total": len(shaft_bvh_records),
            "shafts_with_surface_overlaps": sum(bool(x["surface_overlaps"]) for x in shaft_bvh_records),
            "total_triangle_pair_hits": sum(x["triangle_pair_count"] for x in shaft_bvh_records),
            "obstacle_pair_totals": dict(obstacle_totals),
            "records": shaft_bvh_records,
            "interpretation": "32/72 shaft proxies intersect the four base-envelope meshes. This is a blocking surface-clearance signal, not authoritative closed-solid interference volume.",
        },
        "through_pin_base_exact_boolean_diagnostics": {
            "method": "Blender Boolean INTERSECT / EXACT for each shaft against its side-specific base envelope.",
            "positive_exact_outputs": len(positive_exact), "empty_or_near_zero_outputs": len(empty_exact), "errors": len(exact_errors),
            "authoritative_solid_interference_proof": False, "records": exact_records,
            "interpretation": "The four target base meshes are open/non-manifold; even positive closed Boolean outputs are diagnostic only and cannot certify true solid-overlap volume.",
        },
        "coaxial_retainer_seat_screen": {
            "seat_pads_with_surface_overlaps": seat_data["collision_screen"]["seat_pads_with_surface_overlaps"],
            "seat_pads_total": seat_data["collision_screen"]["seat_pads_total"],
            "total_triangle_pair_hits": seat_data["collision_screen"]["total_triangle_pair_hits"],
            "seat_to_seat_overlap_count": seat_data["collision_screen"]["seat_to_seat_overlap_count"],
            "obstacle_pair_totals": dict(seat_overlaps),
            "all_overlapping_obstacles_are_base_proxies": set(seat_overlaps).issubset(set(BASE_NAMES)),
            "carrier_topology": seat_data["rejected_diagnostic_topology_summary"],
            "interpretation": "40/144 seat sleeves intersect the same four open base envelopes. The diagnostic seat scene is rejected, despite the 16 carrier unions passing mesh-topology checks.",
        },
        "decision": {
            "vehicle_global_pin_clearance_proven": False,
            "coaxial_retainer_seat_candidate_accepted": False,
            "coaxial_retainer_seat_candidate_rejected": True,
            "base_proxy_geometry_authoritative": False,
            "retainer_standard_selected": False,
            "shaft_groove_or_thread_selected": False,
            "roller_bushing_thrust_path_closed": False,
            "next_gate": "Reconstruct or obtain authoritative closed chassis/base solids, then re-run all 72 shaft and 144 seat-site clearance checks before redesigning or selecting retention hardware.",
        },
        "authorizations": {"vehicle_global_pin_clearance_accepted": False, "base_proxy_geometry_authoritative": False,
                            "coaxial_retainer_seat_selected": False, "retainer_hardware_selected": False,
                            "shaft_groove_or_thread_selected": False, "roller_bushing_thrust_solution_selected": False,
                            "measured_axial_load_available": False, "structural_fea_ready": False,
                            "structural_release": False, "manufacturing_release": False, "loaded_operation": False},
        "limitations": [
            "Each of the four base objects has 24 vertices, 30 edges, 12 faces, six disconnected components, 24 non-manifold edges and 24 boundary edges.",
            "Base objects are non-watertight surface-envelope proxies. Their signed volume and Exact Boolean intersection outputs are not authoritative solid-interference measurements.",
            "BVH overlap detects intersecting surfaces, not qualified contact pressure, tolerance stack, deflection or collision-free motion.",
            "The 11 mm OD / 8.2 mm bore tubular seat, 2.5 mm face offset and 1.5 mm embed margin are diagnostic geometry only; the candidate is rejected by global base-envelope overlaps.",
            "Seat carrier union topology does not establish seat strength, wall thickness, attachment load path, shaft stress, fatigue, FEA or physical performance.",
            "Tool access, retainer installation/removal, service sequence and operational clearance remain unverified.",
            "Pin axial retention and roller/bushing thrust retention remain separate open interfaces.",
            "ROB-02 and MOB-01 remain BLOCKED.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT.relative_to(ROOT)), "source_scene_unchanged": report["source_scene_unchanged"],
                      "base_meshes_closed": report["base_proxy_topology"]["all_base_meshes_closed_manifold"],
                      "shafts_with_surface_overlaps": report["through_pin_vehicle_global_surface_screen"]["shafts_with_surface_overlaps"],
                      "positive_exact_diagnostics": len(positive_exact), "seat_pads_with_overlaps": seat_data["collision_screen"]["seat_pads_with_surface_overlaps"]}, indent=2))


if __name__ == "__main__":
    main()
