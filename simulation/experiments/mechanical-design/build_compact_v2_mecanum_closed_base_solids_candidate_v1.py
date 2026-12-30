#!/usr/bin/env python3
"""Weld duplicate vertices on 16 Compact V2 base cuboids and re-screen Mecanum pins.

The source meshes already contain all six triangulated faces of each cuboid. Their
vertices are duplicated per face, leaving six disconnected open shells. This
builder merges only coincident vertices (1e-6 scene-local units); it does not
move vertices, change faces, resize objects, or invent any geometry. The source
presentation and through-pin scenes are opened read-only. A new scene is saved.
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path.cwd()
BASE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
PRESENTATION_SCENE = BASE / "elantra_se_2025_robot_presentation_platforms_only_v1.blend"
SOURCE_SCENE = BASE / "compact_v2_mecanum_through_pin_carrier_screen_v1.blend"
OUTPUT_SCENE = BASE / "compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
OLD_GLOBAL_REPORT = ROOT / "simulation/results/compact_v2_mecanum_global_pin_base_clearance_v1.json"
OLD_SEAT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_coaxial_retainer_seat_carrier_screen_v1.json"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_closed_base_solids_screen_v1.json"
BASE_OBJECTS = [f"{robot}_Compact_v2_Base_{index:02d}" for robot in ("Front", "Rear") for index in range(8)]
MERGE_DISTANCE_LOCAL = 1e-6
SEAT_OD_MM = 11.0
SEAT_ID_MM = 8.2
SEAT_FACE_BEHIND_PIN_TIP_MM = 2.5
SEAT_EMBED_BEYOND_DEEPEST_HIT_MM = 1.5
SEAT_SEGMENTS = 96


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
    sizes: list[int] = []
    while unseen:
        seed = unseen.pop()
        stack = [seed]
        count = 1
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
                    count += 1
        sizes.append(count)
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "connected_components": len(sizes),
        "component_vertex_counts": sorted(sizes, reverse=True),
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "signed_local_volume": bm.calc_volume(signed=True) if bm.faces else 0.0,
        "surface_area_local": sum(face.calc_area() for face in bm.faces),
    }
    result["closed_manifold"] = bool(bm.faces) and result["nonmanifold_edges"] == 0 and result["boundary_edges"] == 0
    bm.free()
    return result


def world_mesh_signature(obj: bpy.types.Object) -> str:
    points = sorted({tuple(round(float(value) * 1000.0, 6) for value in obj.matrix_world @ vertex.co) for vertex in obj.data.vertices})
    faces = []
    for polygon in obj.data.polygons:
        coords = sorted(tuple(round(float(value) * 1000.0, 6) for value in obj.matrix_world @ obj.data.vertices[index].co) for index in polygon.vertices)
        faces.append(tuple(coords))
    payload = json.dumps({"points_mm": points, "triangles_or_polygons_mm": sorted(faces)}, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def world_bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lower = [min(point[index] for point in corners) * 1000.0 for index in range(3)]
    upper = [max(point[index] for point in corners) * 1000.0 for index in range(3)]
    return {"min": lower, "max": upper, "dimensions": [upper[i] - lower[i] for i in range(3)]}


def reference_scene_signatures() -> dict[str, str]:
    bpy.ops.wm.open_mainfile(filepath=str(PRESENTATION_SCENE))
    collection = bpy.data.collections.get("Compact_v2_Actual_Base_CAD")
    if collection is None:
        raise RuntimeError("Presentation scene is missing Compact_v2_Actual_Base_CAD")
    result = {}
    for name in BASE_OBJECTS:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH" or obj.name not in collection.objects:
            raise RuntimeError(f"Expected base CAD object missing from presentation collection: {name}")
        result[name] = world_mesh_signature(obj)
    return result


def weld_base_object(obj: bpy.types.Object) -> dict[str, Any]:
    before_matrix = [list(row) for row in obj.matrix_world]
    before_signature = world_mesh_signature(obj)
    before_bbox = world_bbox_mm(obj)
    before_topology = topology(obj)
    before_coords = {tuple(round(float(value), 9) for value in vertex.co) for vertex in obj.data.vertices}
    if len(before_coords) != 8 or len(obj.data.polygons) != 12:
        raise RuntimeError(f"{obj.name} is not the expected six triangulated faces of a cuboid")
    if before_topology["connected_components"] != 6 or before_topology["nonmanifold_edges"] != 24 or before_topology["boundary_edges"] != 24:
        raise RuntimeError(f"Unexpected pre-repair topology for {obj.name}: {before_topology}")

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=MERGE_DISTANCE_LOCAL)
    bm.normal_update()
    bm.to_mesh(obj.data)
    obj.data.update()
    bm.free()

    after_topology = topology(obj)
    after_matrix = [list(row) for row in obj.matrix_world]
    after_bbox = world_bbox_mm(obj)
    after_signature = world_mesh_signature(obj)
    after_coords = {tuple(round(float(value), 9) for value in vertex.co) for vertex in obj.data.vertices}
    dims_local = [max(vertex.co[i] for vertex in obj.data.vertices) - min(vertex.co[i] for vertex in obj.data.vertices) for i in range(3)]
    analytic_local_box_volume = math.prod(dims_local)
    volume_error = after_topology["signed_local_volume"] - analytic_local_box_volume

    record = {
        "object": obj.name,
        "mesh_data": obj.data.name,
        "pre_repair": before_topology,
        "post_repair": after_topology,
        "world_bbox_before_mm": before_bbox,
        "world_bbox_after_mm": after_bbox,
        "world_matrix_unchanged": before_matrix == after_matrix,
        "world_surface_geometry_signature_before": before_signature,
        "world_surface_geometry_signature_after": after_signature,
        "world_surface_geometry_unchanged": before_signature == after_signature,
        "unique_local_vertex_positions_before": len(before_coords),
        "unique_local_vertex_positions_after": len(after_coords),
        "local_coordinate_set_unchanged": before_coords == after_coords,
        "analytic_local_bbox_volume_mm3": analytic_local_box_volume,
        "signed_mesh_volume_mm3": after_topology["signed_local_volume"],
        "volume_error_mm3": volume_error,
    }
    if not (
        after_topology["vertices"] == 8
        and after_topology["edges"] == 18
        and after_topology["faces"] == 12
        and after_topology["connected_components"] == 1
        and after_topology["nonmanifold_edges"] == 0
        and after_topology["boundary_edges"] == 0
        and after_topology["closed_manifold"]
        and before_matrix == after_matrix
        and before_bbox == after_bbox
        and before_signature == after_signature
        and before_coords == after_coords
        and abs(volume_error) <= 1e-6
        and after_topology["signed_local_volume"] > 0
    ):
        raise RuntimeError(f"Base solid reconstruction failed validation for {obj.name}: {record}")
    return record


def mesh_world_data(obj: bpy.types.Object, depsgraph) -> tuple[list[Vector], list[tuple[int, ...]], tuple[list[float], list[float]]]:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        matrix = evaluated.matrix_world
        vertices = [matrix @ vertex.co for vertex in mesh.vertices]
        faces = [tuple(poly.vertices) for poly in mesh.polygons]
    finally:
        evaluated.to_mesh_clear()
    bounds = ([min(vertex[i] for vertex in vertices) for i in range(3)], [max(vertex[i] for vertex in vertices) for i in range(3)])
    return vertices, faces, bounds


def bounds_overlap(a, b) -> bool:
    return all(a[0][i] <= b[1][i] + 1e-6 and b[0][i] <= a[1][i] + 1e-6 for i in range(3))


def matching_base_for_pin(shaft: dict[str, Any]) -> str:
    platform, wheel, _index = shaft["source_pin"].split(" | ", 1)[1].split(" | ")
    suffix = "00" if wheel.endswith("left") else "03"
    return f"{platform}_Compact_v2_Base_{suffix}"


def boolean_intersection_volume_mm3(source_obj: bpy.types.Object, target_obj: bpy.types.Object) -> dict[str, Any]:
    probe = source_obj.copy()
    probe.data = source_obj.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name="CLOSED_BASE_EXACT_INTERSECTION_SCREEN", type="BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = target_obj
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = topology(probe)
        determinant = abs(probe.matrix_world.to_3x3().determinant())
        volume_mm3 = abs(stats["signed_local_volume"]) * determinant * 1e9
        return {
            "vertices": stats["vertices"],
            "edges": stats["edges"],
            "faces": stats["faces"],
            "connected_components": stats["connected_components"],
            "nonmanifold_edges": stats["nonmanifold_edges"],
            "boundary_edges": stats["boundary_edges"],
            "closed_manifold": stats["closed_manifold"],
            "intersection_volume_mm3": volume_mm3,
            "classification": "POSITIVE_CLOSED_SOLID_INTERSECTION" if volume_mm3 > 1e-4 else "NO_POSITIVE_INTERSECTION",
        }
    except Exception as exc:
        return {"classification": "EXACT_BOOLEAN_ERROR", "error": f"{type(exc).__name__}: {exc}", "closed_manifold": False}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)


def build_seat_pad_world_mesh(end: dict[str, Any], shaft: dict[str, Any]) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]]]:
    axis = Vector(shaft["axis"]).normalized()
    sign = float(end["outward_sign"])
    outward = axis * sign
    center = Vector(shaft["center_mm"])
    tip_station = float(shaft["positive_tip_station_mm"] if sign > 0 else shaft["negative_tip_station_mm"])
    tip = center + axis * tip_station
    deepest_hit = float(end["source_carrier_deepest_radial_hit_mm"])
    face_center = tip - outward * SEAT_FACE_BEHIND_PIN_TIP_MM
    root_center = tip - outward * (deepest_hit + SEAT_EMBED_BEYOND_DEEPEST_HIT_MM)
    reference = Vector((1.0, 0.0, 0.0))
    if abs(reference.dot(outward)) > 0.9:
        reference = Vector((0.0, 1.0, 0.0))
    u = (reference - outward * reference.dot(outward)).normalized()
    v = outward.cross(u).normalized()
    outer = SEAT_OD_MM * 0.5
    inner = SEAT_ID_MM * 0.5
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    for station in (face_center, root_center):
        for radius in (outer, inner):
            for index in range(SEAT_SEGMENTS):
                theta = 2.0 * math.pi * index / SEAT_SEGMENTS
                world_m = (station + (u * math.cos(theta) + v * math.sin(theta)) * radius) * 0.001
                vertices.append(tuple(world_m))
    def ix(axial: int, ring: int, j: int) -> int:
        return axial * 2 * SEAT_SEGMENTS + ring * SEAT_SEGMENTS + (j % SEAT_SEGMENTS)
    for j in range(SEAT_SEGMENTS):
        k = (j + 1) % SEAT_SEGMENTS
        faces.extend((
            (ix(0, 0, j), ix(0, 0, k), ix(1, 0, k), ix(1, 0, j)),
            (ix(0, 1, k), ix(0, 1, j), ix(1, 1, j), ix(1, 1, k)),
            (ix(0, 0, k), ix(0, 0, j), ix(0, 1, j), ix(0, 1, k)),
            (ix(1, 0, j), ix(1, 0, k), ix(1, 1, k), ix(1, 1, j)),
        ))
    return vertices, faces


def visible_scene_surface_screen(shaft_records: list[dict[str, Any]]) -> dict[str, Any]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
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
        vertices, faces, bounds = mesh_world_data(obj, depsgraph)
        if vertices and faces:
            obstacles.append({"object": obj.name, "bounds": bounds, "tree": BVHTree.FromPolygons(vertices, faces, all_triangles=False)})

    records = []
    obstacle_totals: Counter[str] = Counter()
    for shaft in shaft_records:
        suffix = shaft["source_pin"].split(" | ", 1)[1]
        shaft_name = "MECANUM_AXLE_THROUGH_PIN_SCREEN_V1 | " + suffix
        obj = bpy.data.objects[shaft_name]
        vertices, faces, bounds = mesh_world_data(obj, depsgraph)
        tree = BVHTree.FromPolygons(vertices, faces, all_triangles=False)
        overlaps = []
        for obstacle in obstacles:
            if obstacle["object"] == shaft_name or not bounds_overlap(bounds, obstacle["bounds"]):
                continue
            pairs = tree.overlap(obstacle["tree"])
            if pairs:
                overlaps.append({"object": obstacle["object"], "triangle_pair_count": len(pairs)})
                obstacle_totals[obstacle["object"]] += len(pairs)
        records.append({"pin": shaft["source_pin"], "shaft_object": shaft_name, "surface_overlaps": overlaps,
                        "triangle_pair_count": sum(item["triangle_pair_count"] for item in overlaps)})
    return {
        "method": "Vehicle-global BVH triangle-surface overlaps against all visible mesh objects after world AABB prefilter; excludes only the tested shaft object.",
        "visible_mesh_obstacles": len(obstacles),
        "shafts_total": len(records),
        "shafts_with_surface_overlaps": sum(bool(row["surface_overlaps"]) for row in records),
        "total_triangle_pair_hits": sum(row["triangle_pair_count"] for row in records),
        "obstacle_pair_totals": dict(obstacle_totals),
        "records": records,
    }


def audit_all_pin_solid_intersections(shaft_records: list[dict[str, Any]]) -> dict[str, Any]:
    by_pin = {row["source_pin"]: row for row in shaft_records}
    results = []
    for index, shaft in enumerate(shaft_records, 1):
        suffix = shaft["source_pin"].split(" | ", 1)[1]
        shaft_obj = bpy.data.objects["MECANUM_AXLE_THROUGH_PIN_SCREEN_V1 | " + suffix]
        base_name = matching_base_for_pin(shaft)
        base_obj = bpy.data.objects[base_name]
        result = boolean_intersection_volume_mm3(shaft_obj, base_obj)
        results.append({"pin": shaft["source_pin"], "base": base_name, "result": result})
        if index % 18 == 0:
            print("PIN EXACT PROGRESS", index, "positive", sum(item["result"].get("intersection_volume_mm3", 0.0) > 1e-4 for item in results))
    positive = [row for row in results if row["result"].get("intersection_volume_mm3", 0.0) > 1e-4]
    vols = [row["result"]["intersection_volume_mm3"] for row in positive]
    return {
        "method": "Blender Boolean INTERSECT / EXACT between each through-pin shaft and its corresponding closed, welded base cuboid.",
        "shafts_total": len(results),
        "positive_closed_solid_intersections": len(positive),
        "no_positive_intersection": sum(row["result"].get("intersection_volume_mm3", 0.0) <= 1e-4 for row in results),
        "boolean_errors": sum(row["result"]["classification"] == "EXACT_BOOLEAN_ERROR" for row in results),
        "positive_intersection_volume_summary_mm3": {
            "minimum": min(vols) if vols else 0.0,
            "median": statistics.median(vols) if vols else 0.0,
            "maximum": max(vols) if vols else 0.0,
            "total": sum(vols),
        },
        "all_positive_intersections_closed_manifold": all(row["result"].get("closed_manifold", False) for row in positive),
        "records": results,
    }


def audit_all_retainer_seat_intersections(pin_data: dict[str, Any], seat_data: dict[str, Any]) -> dict[str, Any]:
    shafts = {row["source_pin"]: row for row in pin_data["shaft_records"]}
    results = []
    for index, end in enumerate(seat_data["per_pin_end_seat_records"], 1):
        shaft = shafts[end["pin"]]
        base_name = matching_base_for_pin(shaft)
        base_obj = bpy.data.objects[base_name]
        vertices, faces = build_seat_pad_world_mesh(end, shaft)
        mesh = bpy.data.meshes.new(f"TEMP_RETENTION_SEAT_INTERSECTION_{index:03d}")
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(f"TEMP_RETENTION_SEAT_INTERSECTION_{index:03d}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        result = boolean_intersection_volume_mm3(obj, base_obj)
        results.append({"pin": end["pin"], "end": end["end"], "base": base_name, "result": result})
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        if index % 36 == 0:
            print("SEAT EXACT PROGRESS", index, "positive", sum(row["result"].get("intersection_volume_mm3", 0.0) > 1e-4 for row in results))
    positive = [row for row in results if row["result"].get("intersection_volume_mm3", 0.0) > 1e-4]
    vols = [row["result"]["intersection_volume_mm3"] for row in positive]
    return {
        "method": "Regenerates the rejected V1 annular pad envelopes from its recorded shaft tips and 24-ray face profile; Blender Boolean INTERSECT / EXACT against the matching closed base cuboid.",
        "seat_pads_total": len(results),
        "positive_closed_solid_intersections": len(positive),
        "no_positive_intersection": sum(row["result"].get("intersection_volume_mm3", 0.0) <= 1e-4 for row in results),
        "boolean_errors": sum(row["result"]["classification"] == "EXACT_BOOLEAN_ERROR" for row in results),
        "positive_intersection_volume_summary_mm3": {
            "minimum": min(vols) if vols else 0.0,
            "median": statistics.median(vols) if vols else 0.0,
            "maximum": max(vols) if vols else 0.0,
            "total": sum(vols),
        },
        "all_positive_intersections_closed_manifold": all(row["result"].get("closed_manifold", False) for row in positive),
        "records": results,
    }


def main() -> None:
    for path in (PRESENTATION_SCENE, SOURCE_SCENE, PIN_REPORT, OLD_GLOBAL_REPORT, OLD_SEAT_REPORT):
        if not path.is_file():
            raise FileNotFoundError(path)
    source_scene_hash = sha256(SOURCE_SCENE)
    presentation_hash = sha256(PRESENTATION_SCENE)
    pin_report_hash = sha256(PIN_REPORT)
    global_report_hash = sha256(OLD_GLOBAL_REPORT)
    seat_report_hash = sha256(OLD_SEAT_REPORT)
    pin_data = load_json(PIN_REPORT)
    old_global_data = load_json(OLD_GLOBAL_REPORT)
    seat_data = load_json(OLD_SEAT_REPORT)

    reference_signatures = reference_scene_signatures()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    bpy.context.view_layer.update()
    base_records = []
    for name in BASE_OBJECTS:
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH":
            raise RuntimeError(f"Base cuboid not found in through-pin scene: {name}")
        signature_before = world_mesh_signature(obj)
        if signature_before != reference_signatures[name]:
            raise RuntimeError(f"Base geometry differs from presentation source for {name}")
        record = weld_base_object(obj)
        record["presentation_source_world_signature"] = reference_signatures[name]
        record["matches_presentation_source_geometry"] = True
        base_records.append(record)

    # Save a new independent scene; never overwrite the source .blend.
    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    # Reopen and verify the written file independently.
    bpy.ops.wm.open_mainfile(filepath=str(OUTPUT_SCENE))
    reopened_base_records = []
    for name in BASE_OBJECTS:
        obj = bpy.data.objects[name]
        stats = topology(obj)
        reopened_base_records.append({"object": name, "topology": stats, "world_surface_geometry_signature": world_mesh_signature(obj),
                                      "world_bbox_mm": world_bbox_mm(obj)})
        if not (stats["vertices"] == 8 and stats["edges"] == 18 and stats["faces"] == 12 and stats["connected_components"] == 1
                and stats["nonmanifold_edges"] == 0 and stats["boundary_edges"] == 0 and stats["closed_manifold"]
                and stats["signed_local_volume"] > 0):
            raise RuntimeError(f"Reopened base cuboid failed topology check: {name}: {stats}")

    surface_screen = visible_scene_surface_screen(pin_data["shaft_records"])
    pin_exact = audit_all_pin_solid_intersections(pin_data["shaft_records"])
    seat_exact = audit_all_retainer_seat_intersections(pin_data, seat_data)

    source_scene_unchanged = sha256(SOURCE_SCENE) == source_scene_hash
    presentation_unchanged = sha256(PRESENTATION_SCENE) == presentation_hash
    report = {
        "audit": "compact_v2_mecanum_closed_base_solids_screen_v1",
        "date": "2026-12-30",
        "status": "BASE_CUBOID_TOPOLOGY_REPAIRED_GLOBAL_PIN_INTERSECTIONS_REMEASURED_RETENTION_BLOCKED",
        "source_presentation_scene": str(PRESENTATION_SCENE.relative_to(ROOT)),
        "source_through_pin_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "candidate_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "pin_source_report": str(PIN_REPORT.relative_to(ROOT)),
        "prior_open_base_clearance_report": str(OLD_GLOBAL_REPORT.relative_to(ROOT)),
        "prior_rejected_seat_report": str(OLD_SEAT_REPORT.relative_to(ROOT)),
        "source_presentation_scene_sha256": presentation_hash,
        "source_through_pin_scene_sha256_before": source_scene_hash,
        "source_through_pin_scene_sha256_after": sha256(SOURCE_SCENE),
        "source_presentation_scene_unchanged": presentation_unchanged,
        "source_through_pin_scene_unchanged": source_scene_unchanged,
        "pin_source_report_sha256": pin_report_hash,
        "prior_global_report_sha256": global_report_hash,
        "prior_seat_report_sha256": seat_report_hash,
        "counts": {"base_cuboids_repaired": len(base_records), "base_cuboids_reopened_and_verified": len(reopened_base_records),
                   "through_pin_shafts": len(pin_data["shaft_records"]), "pin_end_sites": len(pin_data["pin_end_protrusion_records"]),
                   "rejected_retainer_seat_envelopes_rechecked": len(seat_data["per_pin_end_seat_records"])},
        "repair_method": {
            "operation": "bmesh.ops.remove_doubles",
            "distance_in_mesh_local_units": MERGE_DISTANCE_LOCAL,
            "geometry_operation": "Merge only coincident duplicate vertices at the shared corners of six already-existing triangulated cuboid faces.",
            "no_geometry_added_or_moved": True,
            "no_face_added_or_deleted": True,
            "object_world_transforms_modified": False,
            "selected_objects": BASE_OBJECTS,
            "scope_note": "Only the 16 chassis base members 00–07 on Front and Rear platforms are welded. Other scene meshes are unchanged.",
        },
        "per_base_cuboid_records": base_records,
        "reopened_candidate_records": reopened_base_records,
        "topology_summary": {
            "before_each": {"vertices": 24, "edges": 30, "faces": 12, "connected_components": 6, "nonmanifold_edges": 24, "boundary_edges": 24},
            "after_each": {"vertices": 8, "edges": 18, "faces": 12, "connected_components": 1, "nonmanifold_edges": 0, "boundary_edges": 0, "closed_manifold": True},
            "all_16_base_members_closed_manifold": len(reopened_base_records) == 16 and all(row["topology"]["closed_manifold"] for row in reopened_base_records),
            "all_16_world_surface_geometries_preserved": all(row["world_surface_geometry_signature"] == reference_signatures[row["object"]] for row in reopened_base_records),
            "all_16_volumes_equal_local_axis_aligned_bbox_volume": all(abs(row["volume_error_mm3"]) <= 1e-6 for row in base_records),
        },
        "vehicle_global_shaft_surface_screen": surface_screen,
        "shaft_to_closed_base_exact_intersections": pin_exact,
        "rejected_v1_seat_to_closed_base_exact_intersections": seat_exact,
        "decision": {
            "base_mesh_topology_repaired_without_geometry_change": True,
            "all_16_selected_base_members_are_closed_solids": all(row["topology"]["closed_manifold"] for row in reopened_base_records),
            "through_pin_global_clearance_proven": surface_screen["shafts_with_surface_overlaps"] == 0,
            "through_pin_vs_base_intersections_present": pin_exact["positive_closed_solid_intersections"] > 0,
            "prior_coaxial_seat_candidate_released": False,
            "retainer_standard_selected": False,
            "shaft_groove_or_thread_selected": False,
            "roller_bushing_thrust_path_closed": False,
            "next_gate": "Use the exact closed-solid intersection results to redesign the wheel/base integration: remove the measured shaft/base interferences in a new architecture, then repeat the 72-shaft and 144-retainer-site global checks before selecting hardware.",
        },
        "authorizations": {
            "base_geometry_topology_repaired": True,
            "base_geometry_position_or_dimensions_changed": False,
            "through_pin_clearance_accepted": False,
            "coaxial_retainer_seat_accepted": False,
            "retainer_hardware_selected": False,
            "shaft_groove_or_thread_selected": False,
            "bearing_or_thrust_solution_selected": False,
            "measured_axial_load_available": False,
            "structural_fea_ready": False,
            "physical_test_complete": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
        "limitations": [
            "The sixteen source base members are six-face triangulated cuboids. The operation only welded coincident vertices; it did not add or alter the existing geometric surfaces.",
            "These are still source CAD/design cuboids, not physically surveyed or OEM-certified chassis measurements.",
            "The exact shaft intersection volume is valid only for the closed proxy meshes and current static candidate pose; it does not quantify load, stress, tolerances, deflection or motion.",
            "The prior coaxial retainer-seat V1 is still rejected. Its exact intersections against the closed base members are recorded here, but no replacement seat is selected.",
            "Pin axial retention and roller/bushing thrust retention remain separate unresolved interfaces.",
            "ROB-02 and MOB-01 remain BLOCKED.",
        ],
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "candidate_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "report": str(OUTPUT_REPORT.relative_to(ROOT)),
        "source_presentation_unchanged": presentation_unchanged,
        "source_through_pin_unchanged": source_scene_unchanged,
        "base_cuboids_repaired": len(base_records),
        "all_16_closed": report["topology_summary"]["all_16_base_members_closed_manifold"],
        "global_surface_shafts_overlapping": surface_screen["shafts_with_surface_overlaps"],
        "shafts_with_positive_solid_intersections": pin_exact["positive_closed_solid_intersections"],
        "pin_intersection_volume_summary_mm3": pin_exact["positive_intersection_volume_summary_mm3"],
        "seat_pads_with_positive_solid_intersections": seat_exact["positive_closed_solid_intersections"],
        "seat_intersection_volume_summary_mm3": seat_exact["positive_intersection_volume_summary_mm3"],
    }, indent=2))


if __name__ == "__main__":
    main()
