#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a 144-site oblique Mecanum stationary-pin retention geometry candidate.

All hardware, threads, materials, loads and capacities remain illustrative or
unselected. The builder duplicates the source scene and never saves over it.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.blend"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.json"
OUTPUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.csv"
MM = 0.001

P = {
    "neck_diameter_mm": 3.4,
    "neck_overlap_into_monoblock_mm": 0.2,
    "neck_end_after_monoblock_face_mm": 0.5,
    "boss_diameter_mm": 5.4,
    "boss_end_after_monoblock_face_mm": 1.8,
    "monoblock_clearance_bore_diameter_mm": 2.4,
    "pin_tap_drill_diameter_mm": 1.7,
    "pin_thread_engagement_scenario_mm": 3.0,
    "thread_root_proxy_diameter_mm": 1.3,
    "screw_shank_diameter_mm": 2.0,
    "head_seat_diameter_mm": 4.4,
    "head_seat_depth_mm": 1.05,
    "screw_head_diameter_mm": 3.6,
    "screw_head_height_mm": 1.0,
    "head_recess_mm": 0.05,
    "sideplate_shank_access_diameter_mm": 2.8,
    "sideplate_shank_access_extra_after_inner_face_mm": 2.0,
    "segments": 48,
    "seat_support_radii_mm": [1.25, 1.4, 1.55, 1.7, 1.85, 1.95],
    "seat_support_angles": 32,
    "seat_surface_tolerance_mm": 0.04,
    "seat_normal_alignment_min_abs_dot": 0.98,
    "reference_wheel_width_mm": 40.741876,
    "wheel_package_limit_mm": 44.0,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def world_vertices_mm(obj: bpy.types.Object) -> list[Vector]:
    return [(obj.matrix_world @ vertex.co) * 1000.0 for vertex in obj.data.vertices]


def mesh_tree(obj: bpy.types.Object) -> BVHTree:
    return BVHTree.FromPolygons(
        world_vertices_mm(obj),
        [tuple(poly.vertices) for poly in obj.data.polygons],
        all_triangles=False,
    )


def mesh_stats(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    volume = abs(bm.calc_volume(signed=True)) if bm.faces else 0.0
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "nonmanifold_edges": nonmanifold,
        "connected_components": components,
        "volume_mm3": round(volume / MM**3, 6),
        "watertight_manifold": nonmanifold == 0 and components == 1 and volume > 0.0,
    }
    bm.free()
    return result


def pca_pin_geometry(obj: bpy.types.Object) -> tuple[np.ndarray, np.ndarray, float, float, float]:
    points = np.asarray([np.asarray(obj.matrix_world @ vertex.co) * 1000.0 for vertex in obj.data.vertices])
    centre = points.mean(axis=0)
    eigenvalues, eigenvectors = np.linalg.eigh(np.cov((points - centre).T))
    axis = eigenvectors[:, int(np.argmax(eigenvalues))]
    axis = axis / np.linalg.norm(axis)
    projections = (points - centre) @ axis
    radial_vectors = points - centre - np.outer(projections, axis)
    diameter = 2.0 * float(np.max(np.linalg.norm(radial_vectors, axis=1)))
    return centre, axis, float(projections.min()), float(projections.max()), diameter


def choose_monoblock_by_ray(
    candidates: list[bpy.types.Object], pin_end_mm: np.ndarray, outward: np.ndarray
) -> bpy.types.Object:
    hits: list[tuple[float, bpy.types.Object]] = []
    origin = Vector(pin_end_mm + outward * 0.01)
    direction = Vector(outward)
    for obj in candidates:
        hit = mesh_tree(obj).ray_cast(origin, direction, 50.0)
        if hit[0] is not None:
            hits.append((float(hit[3]), obj))
    if not hits:
        raise RuntimeError(f"No external-spider monoblock intersects pin axis: {[o.name for o in candidates]}")
    return min(hits, key=lambda item: item[0])[1]


def basis_for_axis(axis_values: list[float] | np.ndarray) -> tuple[Vector, Vector, Vector]:
    axis = Vector(axis_values).normalized()
    reference = Vector((1.0, 0.0, 0.0))
    if abs(axis.dot(reference)) > 0.90:
        reference = Vector((0.0, 1.0, 0.0))
    u = axis.cross(reference).normalized()
    v = axis.cross(u).normalized()
    return axis, u, v


def append_stepped_solid(
    bm: bmesh.types.BMesh,
    target_inverse: Matrix,
    pin_end_world_mm: list[float],
    outward_axis_world: list[float],
    sections: list[tuple[float, float]],
    segments: int,
) -> None:
    """Append one watertight stepped cylinder into a target-local BMesh.

    Each section is (axial_station_mm, radius_mm). Repeated stations with
    different radii create a perpendicular shoulder, not overlapping shells.
    """
    if len(sections) < 2 or any(radius <= 0.0 for _station, radius in sections):
        raise ValueError("Stepped solid needs at least two positive-radius sections")
    axis, u, v = basis_for_axis(outward_axis_world)
    end = Vector(pin_end_world_mm)
    rings: list[list[bmesh.types.BMVert]] = []
    for station, radius in sections:
        ring: list[bmesh.types.BMVert] = []
        centre_mm = end + axis * float(station)
        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            point_mm = centre_mm + float(radius) * (math.cos(angle) * u + math.sin(angle) * v)
            local_m = target_inverse @ (point_mm * MM)
            ring.append(bm.verts.new(local_m))
        rings.append(ring)
    for lower, upper in zip(rings[:-1], rings[1:]):
        for index in range(segments):
            next_index = (index + 1) % segments
            bm.faces.new((lower[index], lower[next_index], upper[next_index], upper[index]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))


def build_cutter_object(
    target: bpy.types.Object,
    shape_records: list[dict[str, Any]],
    name: str,
) -> bpy.types.Object:
    bm = bmesh.new()
    inverse = target.matrix_world.inverted()
    for record in shape_records:
        append_stepped_solid(
            bm,
            inverse,
            record["pin_end_world_mm"],
            record["outward_axis_world"],
            record["sections"],
            P["segments"],
        )
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_MESH")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.matrix_world = target.matrix_world.copy()
    obj["temporary_cutter"] = True
    return obj


def apply_boolean(target: bpy.types.Object, cutter: bpy.types.Object, operation: str, name: str) -> None:
    modifier = target.modifiers.new(name=name, type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.context.view_layer.update()
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def make_world_cylinder(
    name: str,
    diameter_mm: float,
    start_station_mm: float,
    end_station_mm: float,
    pin_end_world_mm: list[float],
    outward_axis_world: list[float],
    role: str,
) -> bpy.types.Object:
    axis, _u, _v = basis_for_axis(outward_axis_world)
    centre_mm = Vector(pin_end_world_mm) + axis * ((start_station_mm + end_station_mm) / 2.0)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=diameter_mm * MM / 2.0,
        depth=(end_station_mm - start_station_mm) * MM,
        location=tuple(centre_mm * MM),
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(axis)
    bpy.context.view_layer.update()
    obj["topology_role"] = role
    obj["physical_component"] = False
    obj["selected_fastener"] = False
    obj["manufacturing_release_authorized"] = False
    return obj


def clone_candidate(source: bpy.types.Object, collection: bpy.types.Collection, name: str, role: str) -> bpy.types.Object:
    obj = source.copy()
    obj.data = source.data.copy()
    obj.name = name
    collection.objects.link(obj)
    obj.matrix_world = source.matrix_world.copy()
    obj.hide_set(False)
    obj.hide_render = False
    obj["topology_role"] = role
    obj["physical_component"] = False
    obj["retention_architecture_selected"] = False
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    return obj


def seat_support_summary(tree: BVHTree, site: dict[str, Any]) -> dict[str, Any]:
    axis, u, v = basis_for_axis(site["outward_axis_world"])
    pin_end = Vector(site["pin_end_world_mm"])
    seat_plane = pin_end + axis * site["seat_floor_station_mm"]
    sample_count = 0
    supported_count = 0
    maximum_distance = 0.0
    minimum_alignment = 1.0
    for radius in P["seat_support_radii_mm"]:
        for index in range(P["seat_support_angles"]):
            angle = 2.0 * math.pi * index / P["seat_support_angles"]
            point = seat_plane + radius * (math.cos(angle) * u + math.sin(angle) * v)
            nearest = tree.find_nearest(point)
            if nearest[0] is None:
                sample_count += 1
                continue
            _location, normal, _face_index, distance = nearest
            alignment = abs(float(Vector(normal).dot(axis)))
            maximum_distance = max(maximum_distance, float(distance))
            minimum_alignment = min(minimum_alignment, alignment)
            if distance <= P["seat_surface_tolerance_mm"] and alignment >= P["seat_normal_alignment_min_abs_dot"]:
                supported_count += 1
            sample_count += 1
    return {
        "sample_count": sample_count,
        "supported_sample_count": supported_count,
        "supported_fraction": supported_count / max(1, sample_count),
        "maximum_nearest_surface_distance_mm": maximum_distance,
        "minimum_abs_surface_normal_alignment": minimum_alignment,
        "fully_supported": supported_count == sample_count,
    }


def intersection_volume_mm3(first: bpy.types.Object, second: bpy.types.Object, name: str) -> float:
    a = first.copy()
    a.data = first.data.copy()
    bpy.context.scene.collection.objects.link(a)
    a.matrix_world = first.matrix_world.copy()
    b = second.copy()
    b.data = second.data.copy()
    bpy.context.scene.collection.objects.link(b)
    b.matrix_world = second.matrix_world.copy()
    modifier = a.modifiers.new(name=name, type="BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.ops.object.select_all(action="DESELECT")
    a.select_set(True)
    bpy.context.view_layer.objects.active = a
    bpy.context.view_layer.update()
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bm = bmesh.new()
    bm.from_mesh(a.data)
    volume = abs(bm.calc_volume(signed=True)) / MM**3 if bm.faces else 0.0
    bm.free()
    bpy.data.objects.remove(a, do_unlink=True)
    bpy.data.objects.remove(b, do_unlink=True)
    return float(volume)


def sideplate_edge_ligament_mm(
    sideplate: bpy.types.Object,
    pin_end_world_mm: list[float],
    outward_axis_world: list[float],
    slot_diameter_mm: float,
) -> dict[str, Any]:
    root = sideplate.parent
    if root is None:
        raise RuntimeError(f"Sideplate has no reference root: {sideplate.name}")
    inverse = root.matrix_world.inverted()
    end_local = inverse @ (Vector(pin_end_world_mm) * MM)
    axis_local = (inverse.to_3x3() @ Vector(outward_axis_world)).normalized()
    points_local = [inverse @ (sideplate.matrix_world @ vertex.co) for vertex in sideplate.data.vertices]
    y_values = [point.y / MM for point in points_local]
    radial_values = [math.hypot(point.x / MM, point.z / MM) for point in points_local]
    outer_radius = max(radial_values)
    if abs(axis_local.y) < 1e-6:
        raise RuntimeError(f"Pin axis is too parallel to sideplate plane: {sideplate.name}")
    projected_radius = (slot_diameter_mm / 2.0) / abs(float(axis_local.y))
    margins: list[dict[str, float]] = []
    for y_face in (min(y_values), max(y_values)):
        station = (y_face - end_local.y / MM) / float(axis_local.y)
        if station < -1e-6:
            continue
        point = end_local / MM + axis_local * station
        radial_centre = math.hypot(float(point.x), float(point.z))
        margins.append({
            "sideplate_y_face_mm": float(y_face),
            "line_station_mm": float(station),
            "radial_slot_centre_mm": radial_centre,
            "projected_slot_major_radius_mm": projected_radius,
            "outer_radius_mm": outer_radius,
            "estimated_outer_edge_ligament_mm": outer_radius - radial_centre - projected_radius,
        })
    if not margins:
        raise RuntimeError(f"Pin axis does not cross sideplate bounds: {sideplate.name}")
    return {
        "minimum_estimated_outer_edge_ligament_mm": min(row["estimated_outer_edge_ligament_mm"] for row in margins),
        "sideplate_outer_radius_mm": outer_radius,
        "slot_projected_major_radius_mm": projected_radius,
        "face_checks": margins,
        "method": "conservative radial envelope at both sideplate Y faces; no tolerance stack",
    }


def run_builder() -> dict[str, Any]:
    source_hash_before = sha256(SOURCE_SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    bpy.context.view_layer.update()
    if sha256(SOURCE_SCENE) != source_hash_before:
        raise RuntimeError("Source scene hash changed during load")

    scene_objects = list(bpy.context.scene.objects)
    pins = sorted(
        [obj for obj in scene_objects if obj.name.startswith("MECANUM_ROLLER_AXLE_PIN | ")],
        key=lambda obj: obj.name,
    )
    source_monoblocks: dict[tuple[str, str, str], bpy.types.Object] = {}
    source_sideplates: dict[tuple[str, str, str], bpy.types.Object] = {}
    for obj in scene_objects:
        if obj.name.startswith("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | "):
            parts = obj.name.split(" | ")
            source_monoblocks[(parts[1], parts[2], parts[3])] = obj
        elif obj.name.startswith("MECANUM_SIDE_PLATE | "):
            parts = obj.name.split(" | ")
            source_sideplates[(parts[1], parts[2], parts[3])] = obj
    if len(pins) != 72 or len(source_monoblocks) != 16 or len(source_sideplates) != 16:
        raise RuntimeError(f"Expected 72 pins, 16 monoblocks and 16 sideplates; got {len(pins)}, {len(source_monoblocks)}, {len(source_sideplates)}")

    collection = bpy.data.collections.new("MECANUM_OBLIQUE_PIN_RETENTION_NECK_BOSS_CANDIDATE_V1")
    bpy.context.scene.collection.children.link(collection)
    candidate_monoblocks: dict[str, bpy.types.Object] = {}
    candidate_sideplates: dict[str, bpy.types.Object] = {}
    candidate_pins: dict[str, bpy.types.Object] = {}
    for key, source in source_monoblocks.items():
        candidate_monoblocks[source.name] = clone_candidate(
            source, collection,
            source.name.replace("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK", "MECANUM_PIN_RETENTION_NECK_BOSS_MONOBLOCK_CANDIDATE"),
            "SPIDER_MONOBLOCK_WITH_OBLIQUE_NECK_AND_HEAD_BOSS_PROXY",
        )
    for key, source in source_sideplates.items():
        candidate_sideplates[source.name] = clone_candidate(
            source, collection,
            source.name.replace("MECANUM_SIDE_PLATE", "MECANUM_PIN_RETENTION_SIDE_PLATE_CANDIDATE"),
            "SIDEPLATE_WITH_OBLIQUE_SHANK_ACCESS_BORE_PROXY",
        )
    for source in pins:
        candidate_pins[source.name] = clone_candidate(
            source, collection,
            source.name.replace("MECANUM_ROLLER_AXLE_PIN", "MECANUM_PIN_RETENTION_TAPPED_AXLE_PIN_CANDIDATE"),
            "STATIONARY_ROLLER_PIN_WITH_BLIND_TAP_DRILL_PROXY",
        )

    monoblock_boss_shapes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    monoblock_bore_shapes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    sideplate_access_shapes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    pin_drill_shapes: dict[str, list[dict[str, Any]]] = defaultdict(list)
    sites: list[dict[str, Any]] = []
    fasteners: dict[str, dict[str, bpy.types.Object]] = {}
    sideplate_clearance_records: list[dict[str, Any]] = []

    for pin in pins:
        parts = pin.name.split(" | ")
        robot_end, wheel_position = parts[1], parts[2]
        pin_index = int(parts[3])
        centre, axis, projection_min, projection_max, pin_diameter = pca_pin_geometry(pin)
        if pin.parent is None:
            raise RuntimeError(f"Pin has no wheel root: {pin.name}")
        for sign_name, sign, endpoint_station in (("NEG", -1.0, projection_min), ("POS", 1.0, projection_max)):
            outward = sign * axis
            pin_end = centre + endpoint_station * axis
            mono_candidates = [source_monoblocks[(robot_end, wheel_position, side)] for side in ("LEFT", "RIGHT")]
            mono_source = choose_monoblock_by_ray(mono_candidates, pin_end, outward)
            face_side = mono_source.name.split(" | ")[-1]
            plate_source = source_sideplates[(robot_end, wheel_position, face_side)]
            mono_tree = mesh_tree(mono_source)
            inner_hit = mono_tree.ray_cast(Vector(pin_end + outward * 0.01), Vector(outward), 50.0)
            outer_hit = mono_tree.ray_cast(Vector(pin_end + outward * 25.0), Vector(-outward), 60.0)
            if inner_hit[0] is None or outer_hit[0] is None:
                raise RuntimeError(f"Cannot resolve both monoblock faces for {pin.name} {sign_name}")
            inner_station = 0.01 + float(inner_hit[3])
            outer_station = 25.0 - float(outer_hit[3])
            axial_wall = outer_station - inner_station
            if not (0.1 < axial_wall < 8.0):
                raise RuntimeError(f"Unexpected monoblock wall thickness {axial_wall:.4f} mm for {pin.name} {sign_name}")

            neck_start = outer_station - P["neck_overlap_into_monoblock_mm"]
            boss_start = outer_station + P["neck_end_after_monoblock_face_mm"]
            boss_end = outer_station + P["boss_end_after_monoblock_face_mm"]
            seat_floor = boss_end - P["head_seat_depth_mm"]
            side_access_end = inner_station + P["sideplate_shank_access_extra_after_inner_face_mm"]
            if not (neck_start < boss_start < boss_end and seat_floor > boss_start):
                raise RuntimeError(f"Invalid stepped boss stations for {pin.name} {sign_name}")

            outward_list = [float(value) for value in outward]
            end_list = [float(value) for value in pin_end]
            monoblock_boss_shapes[mono_source.name].append({
                "pin_end_world_mm": end_list,
                "outward_axis_world": outward_list,
                "sections": [
                    (neck_start, P["neck_diameter_mm"] / 2.0),
                    (boss_start, P["neck_diameter_mm"] / 2.0),
                    (boss_start, P["boss_diameter_mm"] / 2.0),
                    (boss_end, P["boss_diameter_mm"] / 2.0),
                ],
            })
            monoblock_bore_shapes[mono_source.name].append({
                "pin_end_world_mm": end_list,
                "outward_axis_world": outward_list,
                "sections": [
                    (0.0, P["monoblock_clearance_bore_diameter_mm"] / 2.0),
                    (seat_floor, P["monoblock_clearance_bore_diameter_mm"] / 2.0),
                    (seat_floor, P["head_seat_diameter_mm"] / 2.0),
                    (boss_end + 0.2, P["head_seat_diameter_mm"] / 2.0),
                ],
            })
            sideplate_access_shapes[plate_source.name].append({
                "pin_end_world_mm": end_list,
                "outward_axis_world": outward_list,
                "sections": [
                    (0.0, P["sideplate_shank_access_diameter_mm"] / 2.0),
                    (side_access_end, P["sideplate_shank_access_diameter_mm"] / 2.0),
                ],
            })
            pin_drill_shapes[pin.name].append({
                "pin_end_world_mm": end_list,
                "outward_axis_world": outward_list,
                "sections": [
                    (-P["pin_thread_engagement_scenario_mm"] - 0.1, P["pin_tap_drill_diameter_mm"] / 2.0),
                    (0.0, P["pin_tap_drill_diameter_mm"] / 2.0),
                ],
            })

            side_margin = sideplate_edge_ligament_mm(
                plate_source, end_list, outward_list, P["sideplate_shank_access_diameter_mm"]
            )
            site_id = f"{robot_end}:{wheel_position}:R{pin_index:02d}:{sign_name}"
            site = {
                "site_id": site_id,
                "pin_source": pin.name,
                "robot_end": robot_end,
                "wheel_position": wheel_position,
                "roller_index": pin_index,
                "end": sign_name,
                "monoblock_source": mono_source.name,
                "monoblock_candidate": candidate_monoblocks[mono_source.name].name,
                "sideplate_source": plate_source.name,
                "sideplate_candidate": candidate_sideplates[plate_source.name].name,
                "pin_candidate": candidate_pins[pin.name].name,
                "pin_diameter_measured_from_mesh_mm": pin_diameter,
                "pin_tap_drill_diameter_mm": P["pin_tap_drill_diameter_mm"],
                "pin_remaining_radial_wall_mm": (pin_diameter - P["pin_tap_drill_diameter_mm"]) / 2.0,
                "pin_thread_engagement_scenario_mm": P["pin_thread_engagement_scenario_mm"],
                "outward_axis_world": outward_list,
                "pin_end_world_mm": end_list,
                "monoblock_inner_intersection_station_mm": inner_station,
                "monoblock_outer_intersection_station_mm": outer_station,
                "monoblock_axial_wall_thickness_mm": axial_wall,
                "neck_start_station_mm": neck_start,
                "boss_start_station_mm": boss_start,
                "boss_end_station_mm": boss_end,
                "seat_floor_station_mm": seat_floor,
                "neck_radial_wall_mm": (P["neck_diameter_mm"] - P["monoblock_clearance_bore_diameter_mm"]) / 2.0,
                "boss_radial_wall_mm": (P["boss_diameter_mm"] - P["head_seat_diameter_mm"]) / 2.0,
                "shank_radial_clearance_mm": (P["monoblock_clearance_bore_diameter_mm"] - P["screw_shank_diameter_mm"]) / 2.0,
                "head_radial_clearance_mm": (P["head_seat_diameter_mm"] - P["screw_head_diameter_mm"]) / 2.0,
                "head_recess_mm": P["head_recess_mm"],
                "thread_root_radial_clearance_mm": (P["pin_tap_drill_diameter_mm"] - P["thread_root_proxy_diameter_mm"]) / 2.0,
                "sideplate_shank_access_end_station_mm": side_access_end,
                "sideplate_edge_ligament": side_margin,
            }
            sites.append(site)

            fastener_key = site_id
            shank = make_world_cylinder(
                f"M2_STATIONARY_PIN_RETENTION_SHANK_PROXY | {site_id}",
                P["screw_shank_diameter_mm"], 0.0, seat_floor, end_list, outward_list,
                "M2_SHANK_ENVELOPE_NOT_SELECTED_HARDWARE",
            )
            thread = make_world_cylinder(
                f"M2_STATIONARY_PIN_RETENTION_THREAD_ROOT_PROXY | {site_id}",
                P["thread_root_proxy_diameter_mm"], -P["pin_thread_engagement_scenario_mm"], 0.0,
                end_list, outward_list, "SMOOTH_THREAD_ROOT_ENVELOPE_NOT_THREAD_GEOMETRY",
            )
            head = make_world_cylinder(
                f"M2_STATIONARY_PIN_RETENTION_HEAD_PROXY | {site_id}",
                P["screw_head_diameter_mm"], seat_floor, seat_floor + P["screw_head_height_mm"],
                end_list, outward_list, "LOW_PROFILE_HEAD_ENVELOPE_NOT_SELECTED_HARDWARE",
            )
            fasteners[site_id] = {"shank": shank, "thread_root": thread, "head": head}

    if len(sites) != 144:
        raise RuntimeError(f"Expected 144 pin-end sites, got {len(sites)}")
    if any(len(group) != 9 for group in monoblock_boss_shapes.values()):
        raise RuntimeError("Each monoblock candidate must receive exactly nine boss stations")
    if any(len(group) != 9 for group in monoblock_bore_shapes.values()):
        raise RuntimeError("Each monoblock candidate must receive exactly nine stepped bores")
    if any(len(group) != 9 for group in sideplate_access_shapes.values()):
        raise RuntimeError("Each sideplate candidate must receive exactly nine access bores")
    if any(len(group) != 2 for group in pin_drill_shapes.values()):
        raise RuntimeError("Each pin candidate must receive two blind tap drills")

    # One robust compound Boolean per feature family and target object.
    for source_name, shapes in monoblock_boss_shapes.items():
        target = candidate_monoblocks[source_name]
        cutter = build_cutter_object(target, shapes, f"__BOSS_STEPS__{source_name}")
        apply_boolean(target, cutter, "UNION", "integral_neck_and_raised_head_bosses")
        target["neck_and_boss_count"] = len(shapes)
        target["neck_diameter_mm"] = P["neck_diameter_mm"]
        target["boss_diameter_mm"] = P["boss_diameter_mm"]
    for source_name, shapes in monoblock_bore_shapes.items():
        target = candidate_monoblocks[source_name]
        cutter = build_cutter_object(target, shapes, f"__STEPPED_PIN_ACCESS_BORES__{source_name}")
        apply_boolean(target, cutter, "DIFFERENCE", "pin_shank_bores_and_head_seats")
        target["oblique_pin_bore_count"] = len(shapes)
        target["clearance_bore_diameter_mm"] = P["monoblock_clearance_bore_diameter_mm"]
        target["head_seat_diameter_mm"] = P["head_seat_diameter_mm"]
        target["head_seat_depth_mm"] = P["head_seat_depth_mm"]
    for source_name, shapes in sideplate_access_shapes.items():
        target = candidate_sideplates[source_name]
        cutter = build_cutter_object(target, shapes, f"__OBLIQUE_SHANK_ACCESS__{source_name}")
        apply_boolean(target, cutter, "DIFFERENCE", "oblique_shank_access_bores")
        target["oblique_shank_access_bore_count"] = len(shapes)
        target["access_bore_diameter_mm"] = P["sideplate_shank_access_diameter_mm"]
    for source_name, shapes in pin_drill_shapes.items():
        target = candidate_pins[source_name]
        cutter = build_cutter_object(target, shapes, f"__BLIND_PIN_TAP_DRILLS__{source_name}")
        apply_boolean(target, cutter, "DIFFERENCE", "blind_pin_tap_drill_envelopes")
        target["blind_tap_drill_count"] = len(shapes)
        target["tap_drill_diameter_mm"] = P["pin_tap_drill_diameter_mm"]
        target["tap_drill_depth_mm"] = P["pin_thread_engagement_scenario_mm"] + 0.1

    # Validate closed topology and component counts from the saved target meshes.
    monoblock_validation = {name: mesh_stats(obj) for name, obj in candidate_monoblocks.items()}
    sideplate_validation = {name: mesh_stats(obj) for name, obj in candidate_sideplates.items()}
    pin_validation = {name: mesh_stats(obj) for name, obj in candidate_pins.items()}

    # Independently sample the perpendicular head-seat annulus on all 144 sites.
    monoblock_trees = {name: mesh_tree(obj) for name, obj in candidate_monoblocks.items()}
    seat_records = []
    for site in sites:
        support = seat_support_summary(monoblock_trees[site["monoblock_source"]], site)
        seat_records.append({"site_id": site["site_id"], **support})
    for site, support in zip(sites, seat_records):
        site["head_seat_support"] = {key: value for key, value in support.items() if key != "site_id"}

    # Coplanar spider/sideplate interfaces are checked by the independent
    # projected-triangle validator after the scene is saved. Exact 3D Boolean
    # intersection volumes are not a reliable acceptance metric for coincident
    # contact faces and are intentionally not used here.
    interface_records: list[dict[str, Any]] = []

    # Full site-specific access clearances and aggregate screening.
    sideplate_ligaments = [site["sideplate_edge_ligament"]["minimum_estimated_outer_edge_ligament_mm"] for site in sites]
    max_abs_axis_y = max(abs(site["outward_axis_world"][1]) for site in sites)
    width_increment = 2.0 * P["boss_end_after_monoblock_face_mm"] * max_abs_axis_y
    candidate_width = P["reference_wheel_width_mm"] + width_increment

    # Test exact solid intersections for one matched pair of pin-end sites on
    # each of the eight wheel modules; all 144 sites retain explicit analytic
    # radial/axial clearances in the site register.
    wheel_sample_sites: dict[tuple[str, str], dict[str, Any]] = {}
    for site in sites:
        wheel_sample_sites.setdefault((site["robot_end"], site["wheel_position"]), site)
    exact_fastener_checks = []
    for key, site in sorted(wheel_sample_sites.items()):
        parts = fasteners[site["site_id"]]
        mono = candidate_monoblocks[site["monoblock_source"]]
        plate = candidate_sideplates[site["sideplate_source"]]
        pin = candidate_pins[site["pin_source"]]
        exact_fastener_checks.append({
            "site_id": site["site_id"],
            "shank_vs_monoblock_mm3": intersection_volume_mm3(parts["shank"], mono, "sample_shank_monoblock_intersection"),
            "head_vs_monoblock_mm3": intersection_volume_mm3(parts["head"], mono, "sample_head_monoblock_intersection"),
            "shank_vs_sideplate_mm3": intersection_volume_mm3(parts["shank"], plate, "sample_shank_sideplate_intersection"),
            "head_vs_sideplate_mm3": intersection_volume_mm3(parts["head"], plate, "sample_head_sideplate_intersection"),
            "thread_root_vs_pin_mm3": intersection_volume_mm3(parts["thread_root"], pin, "sample_thread_pin_intersection"),
        })

    source_hash_after = sha256(SOURCE_SCENE)
    if source_hash_before != source_hash_after:
        raise RuntimeError("The source Blender scene changed during candidate generation")

    # Hide original study proxies in the candidate presentation; keep them in
    # the file for traceability. Never save back to SOURCE_SCENE.
    for source in list(source_monoblocks.values()) + list(source_sideplates.values()) + pins:
        source.hide_set(True)
        source.hide_render = True

    counts = {
        "source_pins": len(pins),
        "pin_end_sites": len(sites),
        "source_monoblocks": len(source_monoblocks),
        "candidate_monoblocks": len(candidate_monoblocks),
        "candidate_sideplates": len(candidate_sideplates),
        "candidate_tapped_pins": len(candidate_pins),
        "shank_envelopes": sum(1 for site in sites),
        "thread_root_envelopes": sum(1 for site in sites),
        "head_envelopes": sum(1 for site in sites),
        "sites_per_monoblock": sorted({sum(1 for site in sites if site["monoblock_source"] == name) for name in source_monoblocks}),
    }
    topology_summary = {
        "all_monoblocks_watertight_one_component": all(value["watertight_manifold"] for value in monoblock_validation.values()),
        "all_sideplates_watertight_one_component": all(value["watertight_manifold"] for value in sideplate_validation.values()),
        "all_pins_watertight_one_component": all(value["watertight_manifold"] for value in pin_validation.values()),
        "monoblock_nonmanifold_edges_total": sum(value["nonmanifold_edges"] for value in monoblock_validation.values()),
        "sideplate_nonmanifold_edges_total": sum(value["nonmanifold_edges"] for value in sideplate_validation.values()),
        "pin_nonmanifold_edges_total": sum(value["nonmanifold_edges"] for value in pin_validation.values()),
    }
    support_summary = {
        "site_count": len(seat_records),
        "fully_supported_site_count": sum(record["fully_supported"] for record in seat_records),
        "minimum_supported_fraction": min(record["supported_fraction"] for record in seat_records),
        "maximum_supported_fraction": max(record["supported_fraction"] for record in seat_records),
        "maximum_nearest_surface_distance_mm": max(record["maximum_nearest_surface_distance_mm"] for record in seat_records),
        "minimum_abs_surface_normal_alignment": min(record["minimum_abs_surface_normal_alignment"] for record in seat_records),
    }
    collision_summary = {
        "interface_validation": "DEFERRED_TO_INDEPENDENT_PROJECTED_TRIANGLE_CLIP_AUDIT",
        "exact_fastener_sample_sites": len(exact_fastener_checks),
        "maximum_shank_vs_monoblock_mm3": max(row["shank_vs_monoblock_mm3"] for row in exact_fastener_checks),
        "maximum_head_vs_monoblock_mm3": max(row["head_vs_monoblock_mm3"] for row in exact_fastener_checks),
        "maximum_shank_vs_sideplate_mm3": max(row["shank_vs_sideplate_mm3"] for row in exact_fastener_checks),
        "maximum_head_vs_sideplate_mm3": max(row["head_vs_sideplate_mm3"] for row in exact_fastener_checks),
        "maximum_thread_root_vs_pin_mm3": max(row["thread_root_vs_pin_mm3"] for row in exact_fastener_checks),
    }

    report = {
        "audit": "compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1",
        "status": "OBLIQUE_PIN_RETENTION_NECK_BOSS_GEOMETRY_SCREEN_ONLY_NOT_STRUCTURAL_VALIDATION",
        "source": {
            "scene": str(SOURCE_SCENE.relative_to(ROOT)),
            "scene_sha256_before": source_hash_before,
            "scene_sha256_after": source_hash_after,
            "source_scene_unchanged": source_hash_before == source_hash_after,
        },
        "parameters": P,
        "counts": counts,
        "geometry_summary": {
            "minimum_monoblock_axial_wall_mm": min(site["monoblock_axial_wall_thickness_mm"] for site in sites),
            "maximum_monoblock_axial_wall_mm": max(site["monoblock_axial_wall_thickness_mm"] for site in sites),
            "minimum_neck_radial_wall_mm": min(site["neck_radial_wall_mm"] for site in sites),
            "minimum_boss_radial_wall_mm": min(site["boss_radial_wall_mm"] for site in sites),
            "minimum_pin_remaining_radial_wall_mm": min(site["pin_remaining_radial_wall_mm"] for site in sites),
            "minimum_shank_radial_clearance_mm": min(site["shank_radial_clearance_mm"] for site in sites),
            "minimum_head_radial_clearance_mm": min(site["head_radial_clearance_mm"] for site in sites),
            "minimum_thread_root_radial_clearance_mm": min(site["thread_root_radial_clearance_mm"] for site in sites),
            "minimum_sideplate_estimated_outer_edge_ligament_mm": min(sideplate_ligaments),
            "total_wheel_width_increment_mm": width_increment,
            "candidate_wheel_width_screen_mm": candidate_width,
            "reference_package_limit_mm": P["wheel_package_limit_mm"],
            "remaining_reference_package_margin_mm": P["wheel_package_limit_mm"] - candidate_width,
            "head_recess_mm": P["head_recess_mm"],
        },
        "topology_summary": topology_summary,
        "monoblock_validation": monoblock_validation,
        "sideplate_validation": sideplate_validation,
        "pin_validation": pin_validation,
        "head_seat_support_summary": support_summary,
        "collision_summary": collision_summary,
        "exact_fastener_sample_checks": exact_fastener_checks,
        "site_records": sites,
        "authorizations": {
            "stationary_pin_retention_architecture_selected": False,
            "M2_fastener_standard_selected": False,
            "pin_thread_form_or_tolerance_selected": False,
            "thread_engagement_qualified": False,
            "roller_thrust_retention_selected": False,
            "bearing_or_bushing_selected": False,
            "structural_analysis_authorized": False,
            "structural_release": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "M2 dimensions, thread-root cylinder, tap-drill, neck and boss dimensions are geometry scenarios only; no ISO/ASME fastener standard or catalogue part is selected.",
            "The blind pin tap drill is smooth: thread form, pitch, tolerance class, engagement strength, edge break, tapping method, torque, locking and fatigue are not modelled.",
            "The screw envelope retains only the stationary roller axle pin. It does not define the rotating roller's axial thrust faces, thrust washers, bearing endplay or lubrication.",
            "The sideplate access bore, neck and boss are derived from the current proxy scene. Tolerances, plate material/strength, fatigue, local bearing stress, tear-out and fastener preload are not analysed.",
            "The sideplate ligament estimate is a radial-envelope screen at both Y faces, not a manufacturing tolerance stack or a structural minimum.",
            "The source wheel, pin, spider, sideplate, standoffs and bearing cartridges remain CAD proxies; physical_component remains false.",
            "The package-width screen uses the existing 40.741876 mm proxy wheel envelope and a 44.0 mm reference limit; no tire, chassis or vehicle clearance validation is implied.",
            "No physical fit, thread test, proof load, structural FEA, fatigue analysis or independent engineering approval is included.",
        ],
        "next_gate": "Review all 144 sites and the per-wheel package margin; obtain exact fastener and pin material/thread data, resolve rotating-roller thrust retention separately, then define loads, tolerances and validation evidence before structural design.",
    }

    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    report["candidate_scene"] = str(OUTPUT_SCENE.relative_to(ROOT))
    report["candidate_scene_sha256"] = sha256(OUTPUT_SCENE)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    csv_fields = [
        "site_id", "pin_source", "robot_end", "wheel_position", "roller_index", "end",
        "monoblock_source", "sideplate_source", "pin_diameter_measured_from_mesh_mm",
        "pin_tap_drill_diameter_mm", "pin_remaining_radial_wall_mm", "pin_thread_engagement_scenario_mm",
        "monoblock_inner_intersection_station_mm", "monoblock_outer_intersection_station_mm",
        "monoblock_axial_wall_thickness_mm", "neck_start_station_mm", "boss_start_station_mm",
        "boss_end_station_mm", "seat_floor_station_mm", "neck_radial_wall_mm", "boss_radial_wall_mm",
        "shank_radial_clearance_mm", "head_radial_clearance_mm", "head_recess_mm",
        "thread_root_radial_clearance_mm", "sideplate_shank_access_end_station_mm",
        "sideplate_minimum_estimated_outer_edge_ligament_mm",
    ]
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=csv_fields, lineterminator=chr(10))
        writer.writeheader()
        for site in sites:
            writer.writerow({
                **{key: site.get(key) for key in csv_fields if key != "sideplate_minimum_estimated_outer_edge_ligament_mm"},
                "sideplate_minimum_estimated_outer_edge_ligament_mm": site["sideplate_edge_ligament"]["minimum_estimated_outer_edge_ligament_mm"],
            })

    return report


def main() -> None:
    report = run_builder()
    print(json.dumps({
        "audit": report["audit"],
        "status": report["status"],
        "counts": report["counts"],
        "geometry_summary": report["geometry_summary"],
        "topology_summary": report["topology_summary"],
        "head_seat_support_summary": report["head_seat_support_summary"],
        "collision_summary": report["collision_summary"],
        "candidate_scene": report["candidate_scene"],
        "report": str(OUTPUT_REPORT.relative_to(ROOT)),
        "csv": str(OUTPUT_CSV.relative_to(ROOT)),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
