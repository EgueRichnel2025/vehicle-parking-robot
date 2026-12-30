#!/usr/bin/env python3
"""Build a geometry-only through-pin / shared-carrier packaging screen.

The study drills nine coaxial pin passages through each root-integrated side
plate and external spider monoblock, unions the perforated parts into one
carrier mesh, and replaces the 72 short pin proxies with continuous extended
shafts. It preserves both the V3 source and the prior root-integrated source.
No retention hardware, material, fit, load capacity, or release is selected.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = Path("cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend")
BASE_SCENE = Path("cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_standoff_root_integrated_candidate_v1.blend")
SITE_REPORT = Path("simulation/results/compact_v2_mecanum_pin_keeper_cap_packaging_v1.json")
OUTPUT_SCENE = Path("cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend")
OUTPUT_REPORT = Path("simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json")
COLLECTION_NAME = "MECANUM THROUGH-PIN SHARED CARRIER SCREEN V1"
CANDIDATE_PREFIX = "MECANUM_THROUGH_PIN_CARRIER_SCREEN_V1 |"
PIN_PREFIX = "MECANUM_AXLE_THROUGH_PIN_SCREEN_V1 |"
BORE_DIAMETER_MM = 8.088530451232796
BORE_SEGMENTS = 128
SHAFT_SEGMENTS = 128
SHAFT_EXTENSION_BEYOND_SUPPORT_MM = 9.5
BORE_INNER_OVERRUN_MM = 0.5
SHAFT_RADIUS_MM_MIN = 3.8
SHAFT_RADIUS_MM_MAX = 10.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def mesh_stats(mesh: bpy.types.Mesh) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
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
        "nonmanifold_edges": sum(1 for edge in bm.edges if not edge.is_manifold),
        "boundary_edges": sum(1 for edge in bm.edges if edge.is_boundary),
        "connected_components": components,
        "closed_manifold": all(edge.is_manifold for edge in bm.edges),
        "volume_mm3": round(volume / (0.001 ** 3), 6),
    }
    bm.free()
    return result


def _apply_boolean(target: bpy.types.Object, cutter: bpy.types.Object, operation: str, solver: str) -> None:
    modifier = target.modifiers.new(name=f"THROUGH_PIN_{operation}_{solver}", type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = solver
    modifier.object = cutter
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def _remove_boolean_zero_volume_slivers(obj: bpy.types.Object) -> list[dict[str, Any]]:
    """Remove only tiny isolated coplanar surface patches from Boolean output.

    The observed remnants are 5-vertex/3-face islands with ~1e-15 mm3 volume,
    <=0.0041 mm2 area and <0.31 mm extent. They are treated as numerical
    coplanar Boolean slivers, not load-bearing material. Any larger component
    is retained and remains visible in the carrier component count.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    unseen = set(bm.verts)
    removals: list[dict[str, Any]] = []
    while unseen:
        stack = [unseen.pop()]
        vertices = []
        while stack:
            vertex = stack.pop()
            vertices.append(vertex)
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
        vertex_set = set(vertices)
        faces = {face for vertex in vertices for face in vertex.link_faces}
        edges = {edge for vertex in vertices for edge in vertex.link_edges}
        probe = bmesh.new()
        mapping = {vertex: probe.verts.new(vertex.co) for vertex in vertices}
        for face in faces:
            try:
                probe.faces.new([mapping[vertex] for vertex in face.verts])
            except ValueError:
                pass
        probe.normal_update()
        area_mm2 = sum(face.calc_area() for face in probe.faces) * 1e6
        volume_mm3 = abs(probe.calc_volume(signed=True)) * 1e9 if probe.faces else 0.0
        world_points = [obj.matrix_world @ vertex.co for vertex in vertices]
        extents_mm = [
            (max(point[index] for point in world_points) - min(point[index] for point in world_points)) * 1000.0
            for index in range(3)
        ]
        maximum_extent_mm = max(extents_mm, default=0.0)
        is_zero_volume_sliver = (
            len(vertices) <= 8
            and len(faces) <= 5
            and volume_mm3 <= 1e-8
            and area_mm2 <= 0.01
            and maximum_extent_mm <= 0.4
        )
        if is_zero_volume_sliver:
            removals.append({
                "vertices": len(vertices),
                "edges": len(edges),
                "faces": len(faces),
                "volume_mm3": volume_mm3,
                "surface_area_mm2": area_mm2,
                "bbox_extents_mm": extents_mm,
                "cleanup_reason": "isolated coplanar Boolean sliver below 1e-8 mm3, 0.01 mm2 and 0.4 mm maximum extent",
            })
            bmesh.ops.delete(bm, geom=list(vertex_set), context="VERTS")
        probe.free()
    bm.to_mesh(obj.data)
    obj.data.update()
    bm.free()
    return removals


def _duplicate_to_collection(source: bpy.types.Object, collection: bpy.types.Collection, name: str) -> bpy.types.Object:
    duplicate = source.copy()
    duplicate.data = source.data.copy()
    collection.objects.link(duplicate)
    duplicate.name = name
    world = source.matrix_world.copy()
    duplicate.parent = source.parent
    duplicate.matrix_world = world
    return duplicate


def _cutter_for_site(site: dict[str, Any]) -> bpy.types.Object:
    center = Vector(site["center_mm"])
    axis = Vector(site["axis"]).normalized()
    sign = float(site["outward_sign"])
    pin_end = float(site["pin_end_station_mm"])
    support_outer = float(site["standoff_outer_station_mm"])
    extension = SHAFT_EXTENSION_BEYOND_SUPPORT_MM
    # Extend outward far enough for the shaft to project beyond the whole
    # carrier, and slightly inward beyond the pin-end/support interface.
    outer_end = support_outer + sign * extension
    inner_end = pin_end - sign * BORE_INNER_OVERRUN_MM
    length = abs(inner_end - outer_end)
    center_station = 0.5 * (inner_end + outer_end)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=BORE_SEGMENTS,
        radius=0.5 * BORE_DIAMETER_MM * 0.001,
        depth=length * 0.001,
        location=tuple((center + axis * center_station) * 0.001),
    )
    obj = bpy.context.object
    obj.name = "__THROUGH_PIN_BORE_CUTTER__"
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(axis)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return obj


def _joined_cutter(sites: list[dict[str, Any]]) -> bpy.types.Object:
    cutters = [_cutter_for_site(site) for site in sites]
    bpy.ops.object.select_all(action="DESELECT")
    for cutter in cutters:
        cutter.select_set(True)
    bpy.context.view_layer.objects.active = cutters[0]
    bpy.ops.object.join()
    cutter = cutters[0]
    cutter.name = "NINE_COAXIAL_THROUGH_PIN_BORE_CUTTERS"
    return cutter


def _make_shaft(pin_sites: list[dict[str, Any]], collection: bpy.types.Collection, root: bpy.types.Object) -> tuple[bpy.types.Object, dict[str, Any]]:
    if len(pin_sites) != 2:
        raise RuntimeError(f"Expected two end records for pin {pin_sites[0]['pin']}, got {len(pin_sites)}")
    negative = next((site for site in pin_sites if float(site["outward_sign"]) < 0), None)
    positive = next((site for site in pin_sites if float(site["outward_sign"]) > 0), None)
    if negative is None or positive is None:
        raise RuntimeError(f"Cannot classify negative/positive support ends for {pin_sites[0]['pin']}")
    center = Vector(pin_sites[0]["center_mm"])
    axis = Vector(pin_sites[0]["axis"]).normalized()
    if any((Vector(site["center_mm"]) - center).length > 1e-4 for site in pin_sites):
        raise RuntimeError(f"Pin-end center mismatch for {pin_sites[0]['pin']}")
    negative_outer = float(negative["standoff_outer_station_mm"])
    positive_outer = float(positive["standoff_outer_station_mm"])
    start = negative_outer - SHAFT_EXTENSION_BEYOND_SUPPORT_MM
    end = positive_outer + SHAFT_EXTENSION_BEYOND_SUPPORT_MM
    length = end - start
    if length <= 0:
        raise RuntimeError(f"Non-positive extended shaft length for {pin_sites[0]['pin']}")
    diameter = max(float(site["pin_diameter_mm"]) for site in pin_sites)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=SHAFT_SEGMENTS,
        radius=0.5 * diameter * 0.001,
        depth=length * 0.001,
        location=tuple((center + axis * (0.5 * (start + end))) * 0.001),
    )
    obj = bpy.context.object
    token = pin_sites[0]["pin"].split(" | ", 1)[1]
    obj.name = f"{PIN_PREFIX} {token}"
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(axis)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    world = obj.matrix_world.copy()
    obj.parent = root
    obj.matrix_world = world
    for previous in list(obj.users_collection):
        if previous != collection:
            previous.objects.unlink(obj)
    if collection not in obj.users_collection:
        collection.objects.link(obj)
    obj["candidate_role"] = "CONTINUOUS_AXLE_THROUGH_PIN_GEOMETRY_SCREEN_ONLY"
    obj["source_pin"] = pin_sites[0]["pin"]
    obj["diameter_mm"] = diameter
    obj["length_mm"] = length
    obj["external_extension_each_end_mm"] = SHAFT_EXTENSION_BEYOND_SUPPORT_MM
    obj["thread_or_groove_defined"] = False
    obj["retention_hardware_selected"] = False
    obj["physical_component"] = False
    details = {
        "source_pin": pin_sites[0]["pin"],
        "root": root.name,
        "diameter_mm": diameter,
        "length_mm": length,
        "negative_outer_support_station_mm": negative_outer,
        "positive_outer_support_station_mm": positive_outer,
        "negative_tip_station_mm": start,
        "positive_tip_station_mm": end,
        "axis": list(axis),
        "center_mm": list(center),
    }
    return obj, details


def _carrier_outer_station(carrier: bpy.types.Object, site: dict[str, Any]) -> float:
    center = Vector(site["center_mm"])
    axis = Vector(site["axis"]).normalized()
    outward_sign = float(site["outward_sign"])
    stations: list[float] = []
    for vertex in carrier.data.vertices:
        world = (carrier.matrix_world @ vertex.co) * 1000.0
        delta = world - center
        station = delta.dot(axis)
        radial = (delta - axis * station).length
        if SHAFT_RADIUS_MM_MIN <= radial <= SHAFT_RADIUS_MM_MAX:
            if outward_sign < 0 and station < 0:
                stations.append(station)
            elif outward_sign > 0 and station > 0:
                stations.append(station)
    if not stations:
        raise RuntimeError(f"Cannot identify carrier outer face near {site['standoff']}")
    return min(stations) if outward_sign < 0 else max(stations)


def _object_tree(obj: bpy.types.Object, depsgraph) -> BVHTree:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    polygons = [tuple(poly.vertices) for poly in mesh.polygons]
    tree = BVHTree.FromPolygons(vertices, polygons, all_triangles=False)
    evaluated.to_mesh_clear()
    return tree


def _combined_tree(objects: list[bpy.types.Object], depsgraph) -> tuple[BVHTree | None, list[str]]:
    vertices: list[Vector] = []
    polygons: list[tuple[int, ...]] = []
    owners: list[str] = []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        offset = len(vertices)
        vertices.extend(evaluated.matrix_world @ vertex.co for vertex in mesh.vertices)
        polygons.extend(tuple(offset + index for index in poly.vertices) for poly in mesh.polygons)
        owners.extend([obj.name] * len(mesh.polygons))
        evaluated.to_mesh_clear()
    if not vertices or not polygons:
        return None, owners
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False), owners


def _exact_intersection(shaft: bpy.types.Object, carrier: bpy.types.Object) -> dict[str, Any]:
    probe = shaft.copy()
    probe.data = shaft.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name="SCREEN_EXACT_SHAFT_CARRIER_INTERSECTION", type="BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = carrier
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = mesh_stats(probe.data)
        volume = stats["volume_mm3"]
        return {
            "carrier": carrier.name,
            "intersection_mesh": stats,
            "intersection_volume_mm3": volume,
            "classification": "NO_POSITIVE_VOLUME" if volume <= 1e-4 else "POSITIVE_VOLUME_REQUIRES_RELAYOUT",
            "note": "Exact Boolean output at or below 1e-4 mm³ is treated as a numerical near-zero, not proof of continuous clearance.",
        }
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)


def build() -> dict[str, Any]:
    source_path = ROOT / SOURCE_SCENE
    base_path = ROOT / BASE_SCENE
    site_path = ROOT / SITE_REPORT
    source_hash_before = sha256(source_path)
    base_hash = sha256(base_path)
    sites_report_hash = sha256(site_path)
    site_data = json.loads(site_path.read_text(encoding="utf-8"))
    sites = site_data["site_records"]
    if len(sites) != 144 or len({item["pin"] for item in sites}) != 72:
        raise RuntimeError("Expected 72 pins and 144 end records; refusing partial carrier build")

    bpy.ops.wm.open_mainfile(filepath=str(base_path))
    scene = bpy.context.scene
    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    metadata: dict[str, dict[str, Any]] = {}
    for site in sites:
        standoff = bpy.data.objects.get(site["standoff"])
        if standoff is None:
            raise RuntimeError(f"Missing source standoff {site['standoff']}")
        global_side = int(standoff["global_wheel_side"])
        side_name = "LEFT" if global_side < 0 else "RIGHT"
        robot_end = str(standoff["robot_end"])
        wheel_position = str(standoff["wheel_position"])
        key = f"{robot_end} | {wheel_position} | {side_name}"
        grouped[key].append(site)
        metadata[key] = {
            "robot_end": robot_end,
            "wheel_position": wheel_position,
            "side_name": side_name,
            "global_side": global_side,
            "root_name": site["root"],
            "source_plate_name": f"MECANUM_SIDE_PLATE_ROOT_INTEGRATED_CANDIDATE_V1 | {robot_end} | {wheel_position} | {side_name}",
            "source_monoblock_name": f"MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | {robot_end} | {wheel_position} | {side_name}",
        }
    if len(grouped) != 16 or any(len(group) != 9 for group in grouped.values()):
        raise RuntimeError(f"Expected 16 side carriers with nine pin ends each; found {len(grouped)} groups")

    carriers: dict[str, bpy.types.Object] = {}
    carrier_records: list[dict[str, Any]] = []
    for key in sorted(grouped):
        group = sorted(grouped[key], key=lambda item: item["pin"])
        info = metadata[key]
        original_plate = bpy.data.objects.get(info["source_plate_name"])
        original_monoblock = bpy.data.objects.get(info["source_monoblock_name"])
        if original_plate is None or original_monoblock is None:
            raise RuntimeError(f"Missing plate/monoblock source for {key}")
        plate = _duplicate_to_collection(original_plate, collection, f"{CANDIDATE_PREFIX} {key}")
        mono = _duplicate_to_collection(original_monoblock, collection, f"TEMP PERFORATED MONOBLOCK | {key}")
        cutters = _joined_cutter(group)
        _apply_boolean(plate, cutters, "DIFFERENCE", "MANIFOLD")
        _apply_boolean(mono, cutters, "DIFFERENCE", "MANIFOLD")
        bpy.data.objects.remove(cutters, do_unlink=True)
        plate_after_drilling = mesh_stats(plate.data)
        monoblock_after_drilling = mesh_stats(mono.data)
        union_modifier = plate.modifiers.new(name="ASSEMBLE_PERFORATED_EXTERNAL_MONOBLOCK", type="BOOLEAN")
        union_modifier.operation = "UNION"
        union_modifier.solver = "MANIFOLD"
        union_modifier.object = mono
        bpy.ops.object.select_all(action="DESELECT")
        plate.select_set(True)
        bpy.context.view_layer.objects.active = plate
        bpy.ops.object.modifier_apply(modifier=union_modifier.name)
        bpy.data.objects.remove(mono, do_unlink=True)
        pre_cleanup_stats = mesh_stats(plate.data)
        zero_volume_slivers_removed = _remove_boolean_zero_volume_slivers(plate)
        combined_stats = mesh_stats(plate.data)
        carrier_name = plate.name
        plate["candidate_role"] = "ROOT_INTEGRATED_SIDEPLATE_PLUS_PERFORATED_MONOBLOCK"
        plate["through_pin_bore_count"] = 9
        plate["through_pin_bore_diameter_mm"] = BORE_DIAMETER_MM
        plate["boolean_solver"] = "MANIFOLD"
        plate["carrier_load_path_structurally_validated"] = False
        plate["structural_release"] = False
        plate["manufacturing_release_authorized"] = False
        carriers[key] = plate
        carrier_records.append({
            "carrier_key": key,
            "carrier": carrier_name,
            "source_plate": original_plate.name,
            "source_monoblock": original_monoblock.name,
            "through_bore_count": 9,
            "bore_diameter_mm": BORE_DIAMETER_MM,
            "bore_cutter_extension_each_end_mm": SHAFT_EXTENSION_BEYOND_SUPPORT_MM,
            "plate_after_boring": plate_after_drilling,
            "monoblock_after_boring": monoblock_after_drilling,
            "combined_carrier_before_zero_volume_cleanup": pre_cleanup_stats,
            "zero_volume_boolean_slivers_removed": zero_volume_slivers_removed,
            "combined_carrier": combined_stats,
            "single_closed_manifold_carrier": combined_stats["connected_components"] == 1 and combined_stats["closed_manifold"],
        })
        original_plate.hide_set(True)
        original_plate.hide_render = True
        original_monoblock.hide_set(True)
        original_monoblock.hide_render = True

    # Replace the old short pin meshes with extended through-shaft proxies.
    pins_grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for site in sites:
        pins_grouped[site["pin"]].append(site)
    shafts: dict[str, bpy.types.Object] = {}
    shaft_records: list[dict[str, Any]] = []
    for pin_name in sorted(pins_grouped):
        pin_sites = pins_grouped[pin_name]
        root = bpy.data.objects.get(pin_sites[0]["root"])
        if root is None:
            raise RuntimeError(f"Missing root {pin_sites[0]['root']}")
        shaft, detail = _make_shaft(pin_sites, collection, root)
        shaft_stats = mesh_stats(shaft.data)
        detail["mesh"] = shaft_stats
        shaft_records.append(detail)
        shafts[pin_name] = shaft
        original_pin = bpy.data.objects.get(pin_name)
        if original_pin is None:
            raise RuntimeError(f"Missing original pin {pin_name}")
        original_pin.hide_set(True)
        original_pin.hide_render = True

    # Retain the connected carrier's end-face projection margin at all 144 sites.
    projections = []
    for site in sites:
        standoff = bpy.data.objects[site["standoff"]]
        side_name = "LEFT" if int(standoff["global_wheel_side"]) < 0 else "RIGHT"
        key = f"{standoff['robot_end']} | {standoff['wheel_position']} | {side_name}"
        carrier = carriers[key]
        outer_station = _carrier_outer_station(carrier, site)
        sign = float(site["outward_sign"])
        shaft_tip = float(site["standoff_outer_station_mm"]) + sign * SHAFT_EXTENSION_BEYOND_SUPPORT_MM
        protrusion = sign * (shaft_tip - outer_station)
        projections.append({
            "pin": site["pin"],
            "standoff": site["standoff"],
            "carrier": carrier.name,
            "outward_sign": sign,
            "carrier_outer_face_station_mm": outer_station,
            "shaft_tip_station_mm": shaft_tip,
            "shaft_protrusion_beyond_carrier_mm": protrusion,
        })

    # Exact intersections for one pin per wheel interface, at both carrier ends.
    exact_probes = []
    representative_pin_names = sorted(
        pin_name for pin_name in pins_grouped if pin_name.endswith(" | 00")
    )
    for pin_name in representative_pin_names:
        shaft = shafts[pin_name]
        for site in pins_grouped[pin_name]:
            standoff = bpy.data.objects[site["standoff"]]
            side_name = "LEFT" if int(standoff["global_wheel_side"]) < 0 else "RIGHT"
            key = f"{standoff['robot_end']} | {standoff['wheel_position']} | {side_name}"
            exact_probes.append({
                "pin": pin_name,
                "end": site["standoff"].rsplit(" | ", 1)[-1],
                **_exact_intersection(shaft, carriers[key]),
            })

    # Scene-wide wheel-local BVH screen: shafts vs rollers, cartridges, hubs,
    # wheel rings, and other still-visible wheel assemblies. Old support/pin
    # and old carrier meshes are intentionally omitted because they are replaced.
    depsgraph = bpy.context.evaluated_depsgraph_get()
    roots = sorted({site["root"] for site in sites})
    ignored_prefixes = (
        "MECANUM_ROLLER_AXLE_PIN |",
        "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |",
        "MECANUM_SIDE_PLATE |",
        "MECANUM_SIDE_PLATE_ROOT_INTEGRATED_CANDIDATE_V1 |",
        "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |",
    )
    collision_total = 0
    shafts_with_surface_overlaps = 0
    obstacle_totals: Counter[str] = Counter()
    collision_examples: list[dict[str, Any]] = []
    for root_name in roots:
        root = bpy.data.objects[root_name]
        obstacle_objects = [
            obj for obj in scene.objects
            if obj.type == "MESH" and obj.parent == root and not obj.hide_get()
            and not any(obj.name.startswith(prefix) for prefix in ignored_prefixes)
            and obj.name not in {carrier.name for carrier in carriers.values()}
            and not obj.name.startswith(PIN_PREFIX)
        ]
        obstacle_tree, owner_names = _combined_tree(obstacle_objects, depsgraph)
        local_shafts = [shaft for pin_name, shaft in shafts.items() if pins_grouped[pin_name][0]["root"] == root_name]
        for shaft in local_shafts:
            shaft_tree = _object_tree(shaft, depsgraph)
            pairs = obstacle_tree.overlap(shaft_tree) if obstacle_tree else []
            counts = Counter(owner_names[pair[0]] for pair in pairs)
            collision_total += len(pairs)
            obstacle_totals.update(counts)
            if pairs:
                shafts_with_surface_overlaps += 1
                if len(collision_examples) < 40:
                    collision_examples.append({
                        "shaft": shaft.name,
                        "surface_pair_count": len(pairs),
                        "blockers": dict(counts.most_common()),
                    })

    source_hash_after = sha256(source_path)
    report = {
        "audit": "compact_v2_mecanum_through_pin_carrier_screen_v1",
        "date": "2026-12-30",
        "status": "THROUGH_PIN_SHARED_CARRIER_GEOMETRY_SCREEN_COMPLETE_RETENTION_AND_STRUCTURAL_RELEASE_BLOCKED",
        "source_scene": str(SOURCE_SCENE),
        "base_candidate_scene": str(BASE_SCENE),
        "candidate_scene": str(OUTPUT_SCENE),
        "site_report": str(SITE_REPORT),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "source_scene_unchanged": source_hash_before == source_hash_after,
        "base_candidate_scene_sha256": base_hash,
        "site_report_sha256": sites_report_hash,
        "counts": {
            "roller_pins": len(shafts),
            "pin_end_sites": len(projections),
            "shared_side_carriers": len(carriers),
            "bored_carrier_interfaces": len(carrier_records),
            "through_bores": sum(item["through_bore_count"] for item in carrier_records),
            "representative_exact_pin_to_carrier_probes": len(exact_probes),
            "wheel_roots": len(roots),
        },
        "parameters": {
            "carrier_bore_diameter_mm": BORE_DIAMETER_MM,
            "shaft_extension_beyond_support_face_each_end_mm": SHAFT_EXTENSION_BEYOND_SUPPORT_MM,
            "bore_inner_overrun_past_pin_end_mm": BORE_INNER_OVERRUN_MM,
            "bore_cylinder_segments": BORE_SEGMENTS,
            "shaft_cylinder_segments": SHAFT_SEGMENTS,
            "boolean_solver": "MANIFOLD",
            "shaft_diameters_are_reused_from_existing_v3_pin_mesh_measurements": True,
            "through_pin_geometry_is_a_cylindrical_proxy_without_grooves_threads_or_heads": True,
        },
        "carrier_records": carrier_records,
        "boolean_cleanup_summary": {
            "carriers_with_zero_volume_slivers_removed": sum(bool(row["zero_volume_boolean_slivers_removed"]) for row in carrier_records),
            "zero_volume_slivers_removed": sum(len(row["zero_volume_boolean_slivers_removed"]) for row in carrier_records),
            "total_removed_sliver_surface_area_mm2": round(sum(item["surface_area_mm2"] for row in carrier_records for item in row["zero_volume_boolean_slivers_removed"]), 9),
            "maximum_removed_sliver_volume_mm3": max((item["volume_mm3"] for row in carrier_records for item in row["zero_volume_boolean_slivers_removed"]), default=0.0),
            "rule": "remove only isolated components with <=8 vertices, <=5 faces, volume <=1e-8 mm3, area <=0.01 mm2 and maximum extent <=0.4 mm; record every removed component",
        },
        "shaft_records": shaft_records,
        "pin_end_protrusion_records": projections,
        "pin_end_protrusion_summary_mm": {
            "minimum_beyond_carrier": round(min(item["shaft_protrusion_beyond_carrier_mm"] for item in projections), 6),
            "maximum_beyond_carrier": round(max(item["shaft_protrusion_beyond_carrier_mm"] for item in projections), 6),
            "all_ends_positive": all(item["shaft_protrusion_beyond_carrier_mm"] > 0 for item in projections),
        },
        "representative_exact_pin_carrier_intersections": exact_probes,
        "all_pin_environment_surface_screen": {
            "shafts_with_surface_overlaps": shafts_with_surface_overlaps,
            "shafts_total": len(shafts),
            "surface_triangle_pair_count": collision_total,
            "blocker_triangle_pair_totals": dict(obstacle_totals.most_common()),
            "examples": collision_examples,
            "scope": "Per-wheel DRIVE_CORNER_ROOT meshes: visible rollers, cartridges, wheel rings, hubs and remaining wheel components. The original pins, standoffs, original plates, old root-integrated plates and old monoblocks are excluded because the candidate carriers/shafts replace them. This is a discrete BVH surface-overlap screen, not a continuous clearance or vehicle-global service-access proof.",
        },
        "authorizations": {
            "through_pin_architecture_selected": False,
            "pin_groove_or_thread_selected": False,
            "retention_hardware_selected": False,
            "carrier_fit_or_tolerance_selected": False,
            "bearing_or_thrust_solution_selected": False,
            "material_allowables_selected": False,
            "measured_axial_load_available": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
        "limitations": [
            "The through-bores are candidate geometric passages in proxy sideplate/monoblock meshes; no manufactured hole tolerance, surface finish, alignment tolerance or fit is qualified.",
            "The MANIFOLD solver returns closed single-component carrier meshes for this digital study; this is not proof that a physical plate/monoblock can be manufactured as one connected part or assembled in the same sequence.",
            "The original external spider monoblock is perforated into separate components before it is Boolean-unioned into the root-integrated plate. The combined carrier is connected, but the standalone monoblock is not a separate single-piece reinforcement after perforation.",
            "The extended shafts have no circlip groove, thread, integral shoulder, nut, lock feature, or validated assembly/maintenance sequence.",
            "The positive shaft protrusion is only a packaging envelope; it does not establish the bearing face, head/retainer seat, tool access, thread engagement or external service envelope.",
            "Pin bending/fatigue, groove stress concentration, material strength, actual axial loads, contact pressure, bearing life, thrust reaction, FEA and physical tests are not included.",
            "BVH surface-overlap and representative Exact Boolean probes do not establish continuous tolerance clearance or structural capacity.",
        ],
        "next_gate": "Screen an external positive retainer at the protruding pin ends and verify local bearing seat, tool approach and vehicle-global service clearance. Preserve separate proof for pin retention and roller/bushing thrust; do not release ROB-02 or MOB-01 from this geometry-only study.",
    }
    out_path = ROOT / OUTPUT_REPORT
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    scene_path = ROOT / OUTPUT_SCENE
    scene_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_path))
    return report


if __name__ == "__main__":
    result = build()
    print(json.dumps({
        "status": result["status"],
        "counts": result["counts"],
        "protrusion": result["pin_end_protrusion_summary_mm"],
        "carrier_components": sorted({row["combined_carrier"]["connected_components"] for row in result["carrier_records"]}),
        "nonmanifold_carriers": sum(row["combined_carrier"]["nonmanifold_edges"] > 0 for row in result["carrier_records"]),
        "exact_probe_volumes_mm3": [item["intersection_volume_mm3"] for item in result["representative_exact_pin_carrier_intersections"]],
        "collision_summary": {
            "shafts_with_surface_overlaps": result["all_pin_environment_surface_screen"]["shafts_with_surface_overlaps"],
            "surface_triangle_pair_count": result["all_pin_environment_surface_screen"]["surface_triangle_pair_count"],
            "blocker_count": len(result["all_pin_environment_surface_screen"]["blocker_triangle_pair_totals"]),
        },
        "source_scene_unchanged": result["source_scene_unchanged"],
    }, indent=2))
