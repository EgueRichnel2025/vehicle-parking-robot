#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a root-integrated, piecewise-tapered Mecanum inboard support candidate.

Geometry prototype only. It preserves the V3 source scene and creates new
side-plate meshes by Boolean-unioning nine support tubes into each plate.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_standoff_root_integrated_candidate_v1.blend"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_standoff_root_integrated_candidate_v1.json"
COLLECTION_NAME = "MECANUM INBOARD STANDOFF ROOT-INTEGRATED CANDIDATE V1"
PREFIX = "MECANUM_SIDE_PLATE_ROOT_INTEGRATED_CANDIDATE_V1"
STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
ROLLER_PREFIX = "MECANUM_ROLLER |"
CARTRIDGE_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
RADIAL_SEGMENTS = 48
ROOT_OUTER_DIAMETER_MM = 9.2
START_OUTER_DIAMETER_MM = 12.0
BORE_DIAMETER_MM = 8.088530451232796
ROOT_OVERLAP_INTO_SIDEPLATE_MM = 0.35


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def make_piecewise_root_mesh(standoff: bpy.types.Object) -> tuple[list[tuple[float, float, float]], list[tuple[int, ...]], dict]:
    """Rebuild a tapered tube with a constant root land through the oblique cut.

    The original V3 support extrapolated its taper past the nominal centreline
    plate station at the high-station side of the oblique cut. That reduced the
    local wall below its nominal end wall. Here the 12->9.2 mm taper ends at the
    nominal centreline station and remains cylindrical (9.2 mm OD) thereafter.
    """
    side = int(standoff["global_wheel_side"])
    nominal_length = float(standoff["axial_length_mm"])
    target_y = float(standoff["clipped_end_target_local_y_mm"]) + side * ROOT_OVERLAP_INTO_SIDEPLATE_MM
    ring_count = int(standoff["end_ring_vertex_count"])
    if ring_count != RADIAL_SEGMENTS:
        raise ValueError(f"Unexpected radial segment count on {standoff.name}: {ring_count}")

    # The original mesh's first ring is the uncut 12 mm outer ring in wheel-root coordinates.
    start_points = [standoff.data.vertices[index].co.copy() * 1000.0 for index in range(ring_count)]
    centre = sum(start_points, Vector()) / ring_count
    axis = (start_points[1] - start_points[0]).cross(start_points[2] - start_points[1]).normalized()
    if axis.y * side < 0.0:
        axis.negate()
    u = (start_points[0] - centre).normalized()
    v = axis.cross(u).normalized()

    outer_start = START_OUTER_DIAMETER_MM / 2.0
    outer_root = ROOT_OUTER_DIAMETER_MM / 2.0
    inner_radius = BORE_DIAMETER_MM / 2.0
    taper_slope = (outer_root - outer_start) / nominal_length

    start_outer: list[Vector] = []
    start_inner: list[Vector] = []
    end_outer: list[Vector] = []
    end_inner: list[Vector] = []
    stations: list[float] = []
    local_walls: list[float] = []

    for index in range(ring_count):
        phi = 2.0 * math.pi * index / ring_count
        q = math.cos(phi) * u + math.sin(phi) * v
        start_outer.append(centre + outer_start * q)
        start_inner.append(centre + inner_radius * q)

        # First solve on the taper. If the oblique plane intersects beyond its
        # nominal end, solve against the constant-OD root land instead of
        # extrapolating the taper to a thinner, unintended section.
        denominator = axis.y + taper_slope * q.y
        if abs(denominator) < 1e-8:
            raise ValueError(f"Degenerate taper/plane intersection for {standoff.name}")
        station = (target_y - centre.y - outer_start * q.y) / denominator
        if station < 0.0:
            station = (target_y - centre.y - outer_start * q.y) / axis.y
            outer_radius_at_cut = outer_start
        elif station > nominal_length:
            station = (target_y - centre.y - outer_root * q.y) / axis.y
            outer_radius_at_cut = outer_root
        else:
            outer_radius_at_cut = outer_start + taper_slope * station
        inner_station = (target_y - centre.y - inner_radius * q.y) / axis.y
        if outer_radius_at_cut <= inner_radius:
            raise ValueError(f"Root wall collapses for {standoff.name}")

        end_outer.append(centre + axis * station + outer_radius_at_cut * q)
        end_inner.append(centre + axis * inner_station + inner_radius * q)
        stations.append(station)
        local_walls.append(outer_radius_at_cut - inner_radius)

    points = start_outer + start_inner + end_outer + end_inner
    vertices = [tuple(float(component) * 0.001 for component in point) for point in points]
    outer0, inner0 = 0, ring_count
    outer1, inner1 = 2 * ring_count, 3 * ring_count
    faces: list[tuple[int, ...]] = []
    for index in range(ring_count):
        nxt = (index + 1) % ring_count
        faces.extend((
            (outer0 + index, outer0 + nxt, outer1 + nxt, outer1 + index),
            (inner0 + index, inner1 + index, inner1 + nxt, inner0 + nxt),
            (outer0 + index, inner0 + index, inner0 + nxt, outer0 + nxt),
            (outer1 + index, outer1 + nxt, inner1 + nxt, inner1 + index),
        ))

    radial_extents = [math.hypot(point.x, point.z) for point in end_outer]
    details = {
        "source_standoff": standoff.name,
        "robot_end": str(standoff["robot_end"]),
        "wheel_position": str(standoff["wheel_position"]),
        "roller_index": int(standoff["roller_index"]),
        "side": side,
        "nominal_taper_length_mm": nominal_length,
        "root_outer_diameter_mm": ROOT_OUTER_DIAMETER_MM,
        "start_outer_diameter_mm": START_OUTER_DIAMETER_MM,
        "bore_diameter_mm": BORE_DIAMETER_MM,
        "root_overlap_into_sideplate_mm": ROOT_OVERLAP_INTO_SIDEPLATE_MM,
        "end_plane_target_y_mm": target_y,
        "maximum_end_station_mm": max(stations),
        "minimum_end_station_mm": min(stations),
        "minimum_root_wall_mm": min(local_walls),
        "maximum_end_radial_extent_mm": max(radial_extents),
    }
    return vertices, faces, details


def make_bundle_mesh(standoffs: list[bpy.types.Object], bundle_name: str, parent: bpy.types.Object):
    all_vertices: list[tuple[float, float, float]] = []
    all_faces: list[tuple[int, ...]] = []
    per_standoff = []
    for standoff in standoffs:
        vertices, faces, details = make_piecewise_root_mesh(standoff)
        offset = len(all_vertices)
        all_vertices.extend(vertices)
        all_faces.extend(tuple(offset + index for index in face) for face in faces)
        per_standoff.append(details)
    mesh = bpy.data.meshes.new(bundle_name + "_MESH")
    mesh.from_pydata(all_vertices, [], all_faces)
    mesh.update()
    bundle = bpy.data.objects.new(bundle_name, mesh)
    bpy.context.scene.collection.objects.link(bundle)
    bundle.parent = parent
    bundle["candidate_role"] = "NINE_PIECEWISE_TAPERED_STANDOFF_ROOTS_FOR_BOOLEAN_UNION"
    bundle["physical_component"] = False
    return bundle, per_standoff


def mesh_topology(obj: bpy.types.Object) -> dict:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    boundary = sum(edge.is_boundary for edge in bm.edges)
    unseen = {vertex.index for vertex in bm.verts}
    components = 0
    while unseen:
        components += 1
        seed = unseen.pop()
        stack = [bm.verts[seed]]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other.index in unseen:
                    unseen.remove(other.index)
                    stack.append(other)
    bm.free()
    return {
        "vertices": len(obj.data.vertices),
        "edges": len(obj.data.edges),
        "faces": len(obj.data.polygons),
        "nonmanifold_edges": nonmanifold,
        "boundary_edges": boundary,
        "connected_components": components,
        "closed_manifold": nonmanifold == 0 and boundary == 0,
    }


def world_aabb(obj: bpy.types.Object):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(point[i] for point in points) for i in range(3)), tuple(max(point[i] for point in points) for i in range(3))


def aabb_overlaps(first, second, tolerance=1e-6):
    a0, a1 = first
    b0, b1 = second
    return all(a0[i] <= b1[i] + tolerance and b0[i] <= a1[i] + tolerance for i in range(3))


def surface_overlap_screen(first_objects, second_objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    second_cache = [(obj, world_aabb(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in second_objects]
    candidates = 0
    overlaps = []
    for obj in first_objects:
        bounds = world_aabb(obj)
        tree = BVHTree.FromObject(obj, depsgraph, epsilon=0.0)
        for other, other_bounds, other_tree in second_cache:
            if not aabb_overlaps(bounds, other_bounds):
                continue
            candidates += 1
            pairs = tree.overlap(other_tree)
            if pairs:
                overlaps.append({"first": obj.name, "second": other.name, "surface_overlap_pairs": len(pairs)})
    return {"aabb_candidate_pairs": candidates, "surface_overlap_object_pairs": len(overlaps), "overlaps": overlaps}


def main() -> None:
    source_sha_before = sha256(SOURCE_SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    source_sha_after_open = sha256(SOURCE_SCENE)

    original_standoffs = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(STANDOFF_PREFIX)]
    original_plates = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(PLATE_PREFIX)]
    rollers = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(ROLLER_PREFIX)]
    cartridges = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(CARTRIDGE_PREFIX)]
    hubs = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(HUB_PREFIX)]
    if (len(original_standoffs), len(original_plates), len(rollers), len(cartridges), len(hubs)) != (144, 16, 72, 144, 8):
        raise RuntimeError("Unexpected V3 source inventory; refusing to build a partial support candidate")

    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)
    candidate_plates = []
    all_standoff_details = []
    plate_records = []
    for plate in original_plates:
        robot = str(plate["robot"]).capitalize()
        wheel_position = str(plate["wheel_position"])
        side_name = "LEFT" if plate.name.endswith("LEFT") else "RIGHT"
        side = -1 if side_name == "LEFT" else 1
        root = plate.parent
        standoffs = [
            obj for obj in original_standoffs
            if str(obj["robot_end"]) == robot
            and str(obj["wheel_position"]) == wheel_position
            and int(obj["global_wheel_side"]) == side
        ]
        standoffs.sort(key=lambda obj: int(obj["roller_index"]))
        if len(standoffs) != 9:
            raise RuntimeError(f"Expected nine supports for {plate.name}, found {len(standoffs)}")

        bundle_name = f"TEMP ROOT BUNDLE | {robot} | {wheel_position} | {side_name}"
        bundle, root_details = make_bundle_mesh(standoffs, bundle_name, root)
        all_standoff_details.extend(root_details)

        candidate = bpy.data.objects.new(f"{PREFIX} | {robot} | {wheel_position} | {side_name}", plate.data.copy())
        collection.objects.link(candidate)
        candidate.parent = root
        candidate["topology_role"] = "SIDE_PLATE_WITH_NINE_BOOLEAN_UNIONED_INBOARD_STANDOFF_ROOTS"
        candidate["study_status"] = "GEOMETRY_CONTINUITY_CANDIDATE_NOT_STRUCTURAL_RELEASE"
        candidate["physical_component"] = False
        candidate["root_integrated_standoff_count"] = 9
        candidate["root_outer_diameter_mm"] = ROOT_OUTER_DIAMETER_MM
        candidate["root_overlap_into_plate_mm"] = ROOT_OVERLAP_INTO_SIDEPLATE_MM
        candidate["minimum_standoff_root_wall_mm"] = min(item["minimum_root_wall_mm"] for item in root_details)
        candidate["carrier_load_path_validated"] = False
        candidate["bearing_selected"] = False
        candidate["structural_release"] = False
        candidate["manufacturing_release_authorized"] = False

        modifier = candidate.modifiers.new("Union nine inboard standoff roots into side plate", "BOOLEAN")
        modifier.operation = "UNION"
        modifier.solver = "EXACT"
        modifier.object = bundle
        bpy.context.view_layer.objects.active = candidate
        candidate.select_set(True)
        bundle.select_set(False)
        try:
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        except Exception as exc:
            raise RuntimeError(f"Boolean union failed for {candidate.name}: {exc}") from exc
        bpy.data.objects.remove(bundle, do_unlink=True)

        topology = mesh_topology(candidate)
        if not topology["closed_manifold"] or topology["connected_components"] != 1:
            raise RuntimeError(f"Root union topology failed for {candidate.name}: {topology}")
        candidate["boolean_union_topology_closed_manifold"] = True
        candidate["boolean_union_connected_components"] = topology["connected_components"]
        candidate_plates.append(candidate)

        original_plate_radius = max(math.hypot(vertex.co.x * 1000.0, vertex.co.z * 1000.0) for vertex in plate.data.vertices)
        candidate_plate_radius = max(math.hypot(vertex.co.x * 1000.0, vertex.co.z * 1000.0) for vertex in candidate.data.vertices)
        plate_records.append({
            "candidate_plate": candidate.name,
            "source_plate": plate.name,
            "robot_end": robot,
            "wheel_position": wheel_position,
            "side": side_name,
            "integrated_standoff_count": len(standoffs),
            "topology": topology,
            "source_plate_outer_radius_mm": original_plate_radius,
            "candidate_plate_outer_radius_mm": candidate_plate_radius,
            "candidate_outer_radius_growth_mm": candidate_plate_radius - original_plate_radius,
            "root_wall_min_mm": min(item["minimum_root_wall_mm"] for item in root_details),
            "root_edge_clearance_min_mm": min(original_plate_radius - item["maximum_end_radial_extent_mm"] for item in root_details),
        })

    # Preserve the V3 reference objects in the new study file but hide them to
    # make the integrated candidate plates the active visual assembly.
    for obj in original_plates + original_standoffs:
        obj.hide_set(True)
        obj.hide_render = True

    bpy.context.view_layer.update()
    roller_screen = surface_overlap_screen(candidate_plates, rollers)
    hub_screen = surface_overlap_screen(candidate_plates, hubs)
    cartridge_screen = surface_overlap_screen(candidate_plates, cartridges)
    # Surface contact with cartridge envelopes is expected at the support's
    # inner end. The old and new support surfaces are not a selected bearing joint.

    source_unchanged = source_sha_before == source_sha_after_open == sha256(SOURCE_SCENE)
    minimum_root_wall = min(item["minimum_root_wall_mm"] for item in all_standoff_details)
    minimum_edge_clearance = min(item["root_edge_clearance_min_mm"] for item in plate_records)
    topology_pass = all(item["topology"]["closed_manifold"] and item["topology"]["connected_components"] == 1 for item in plate_records)
    packaging_pass = minimum_edge_clearance >= 0.10 and roller_screen["surface_overlap_object_pairs"] == 0 and hub_screen["surface_overlap_object_pairs"] == 0
    status = "ROOT_INTEGRATED_GEOMETRY_PASS_NOT_STRUCTURAL_RELEASE" if source_unchanged and topology_pass and packaging_pass else "ROOT_INTEGRATED_CANDIDATE_REQUIRES_REFINEMENT"

    scene["study"] = "compact_v2_mecanum_standoff_root_integrated_candidate_v1"
    scene["study_status"] = status
    scene["root_integrated_sideplate_count"] = len(candidate_plates)
    scene["root_integrated_standoff_count"] = len(all_standoff_details)
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "audit": "compact_v2_mecanum_standoff_root_integrated_candidate_v1",
        "status": status,
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_sha_before,
        "source_scene_sha256_after": sha256(SOURCE_SCENE),
        "source_scene_unchanged": source_unchanged,
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "geometry": {
            "wheel_assemblies": 8,
            "rollers": len(rollers),
            "source_sideplates": len(original_plates),
            "candidate_root_integrated_sideplates": len(candidate_plates),
            "source_standoffs": len(original_standoffs),
            "root_integrated_standoffs": len(all_standoff_details),
            "standoffs_per_sideplate": 9,
            "start_outer_diameter_mm": START_OUTER_DIAMETER_MM,
            "root_outer_diameter_mm": ROOT_OUTER_DIAMETER_MM,
            "bore_diameter_mm": BORE_DIAMETER_MM,
            "nominal_taper_length_mm": 6.491166341582547,
            "root_overlap_into_sideplate_mm": ROOT_OVERLAP_INTO_SIDEPLATE_MM,
            "minimum_root_wall_mm": minimum_root_wall,
            "minimum_nominal_root_edge_clearance_mm": minimum_edge_clearance,
            "maximum_root_end_station_mm": max(item["maximum_end_station_mm"] for item in all_standoff_details),
            "boolean_union_operation": "Blender Boolean Exact UNION, nine standoff roots joined into each side plate",
            "all_candidate_plates_closed_manifold_single_component": topology_pass,
        },
        "plate_records": plate_records,
        "standoff_records": all_standoff_details,
        "surface_contact_screens": {
            "candidate_plate_to_roller": roller_screen,
            "candidate_plate_to_hub": hub_screen,
            "candidate_plate_to_cartridge": cartridge_screen,
            "cartridge_contact_interpretation": "Surface contacts at the standoff-to-cartridge interface are expected geometry interfaces; no bearing, retainer, fit or load capacity is approved.",
        },
        "limitations": [
            "The Ø9.2 mm root land is a geometry compromise to retain nominal radial edge clearance; its 0.556 mm wall is not a strength criterion or allowable.",
            "The 0.146 mm nominal minimum edge clearance is a mesh geometry measurement, not a manufacturing tolerance or a continuous swept-clearance proof.",
            "Boolean union proves a single connected, closed mesh for this candidate geometry only; it does not define manufacturing process, weld, material continuity, fatigue, or structural capacity.",
            "The standoff-to-cartridge end remains an unqualified interface; cartridges are still solid envelope proxies and not selected bearings.",
            "Wheel loads remain provisional, and the phase/contact model remains rigid and static.",
            "No material, bearing, lubricant, fit, fatigue limit, FEA, physical proof test, loaded motion, manufacturing or vehicle lifting is approved.",
        ],
        "authorizations": {
            "root_geometry_boolean_union_passed": topology_pass,
            "bearing_selected": False,
            "material_selected": False,
            "carrier_load_path_structurally_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": status,
        "geometry": report["geometry"],
        "surface_contact_counts": {
            "rollers": roller_screen["surface_overlap_object_pairs"],
            "hubs": hub_screen["surface_overlap_object_pairs"],
            "cartridges_expected_interfaces": cartridge_screen["surface_overlap_object_pairs"],
        },
        "output_scene": str(OUTPUT_SCENE),
        "output_report": str(OUTPUT_REPORT),
    }, indent=2))


if __name__ == "__main__":
    main()
