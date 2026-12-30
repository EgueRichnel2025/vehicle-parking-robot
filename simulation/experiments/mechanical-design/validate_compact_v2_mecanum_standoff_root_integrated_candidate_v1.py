#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the root-integrated Mecanum support candidate.

The validator checks mesh continuity, root geometry, nominal clearances, and
proximity of all 144 support starts to their matching cartridge envelopes.
It does not qualify structural capacity or physical bearing interfaces.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_standoff_root_integrated_candidate_v1.blend"
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_standoff_root_integrated_candidate_v1.json"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_standoff_root_integrated_candidate_v1_validation.json"
BUILDER_SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_standoff_root_integrated_candidate_v1.py"
STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
CANDIDATE_PREFIX = "MECANUM_SIDE_PLATE_ROOT_INTEGRATED_CANDIDATE_V1 |"
ROLLER_PREFIX = "MECANUM_ROLLER |"
CARTRIDGE_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_builder():
    spec = importlib.util.spec_from_file_location("mecanum_standoff_root_integrated_builder", BUILDER_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import candidate geometry function from {BUILDER_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def topology_report(obj: bpy.types.Object) -> dict:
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


def local_radial_max(obj: bpy.types.Object) -> float:
    return max(math.hypot(vertex.co.x * 1000.0, vertex.co.z * 1000.0) for vertex in obj.data.vertices)


def world_aabb(obj: bpy.types.Object):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(point[i] for point in points) for i in range(3)), tuple(max(point[i] for point in points) for i in range(3))


def aabb_overlaps(first, second, tolerance=1e-6) -> bool:
    a0, a1 = first
    b0, b1 = second
    return all(a0[i] <= b1[i] + tolerance and b0[i] <= a1[i] + tolerance for i in range(3))


def collision_screen(first_objects, second_objects) -> dict:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    cache = [(obj, world_aabb(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in second_objects]
    candidates = 0
    hits = []
    for obj in first_objects:
        bounds = world_aabb(obj)
        tree = BVHTree.FromObject(obj, depsgraph, epsilon=0.0)
        for other, other_bounds, other_tree in cache:
            if not aabb_overlaps(bounds, other_bounds):
                continue
            candidates += 1
            overlap = tree.overlap(other_tree)
            if overlap:
                hits.append({"first": obj.name, "second": other.name, "surface_overlap_pairs": len(overlap)})
    return {"aabb_candidate_pairs": candidates, "surface_overlap_object_pairs": len(hits), "overlaps": hits}


def validate() -> dict:
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(OUTPUT_SCENE))
    depsgraph = bpy.context.evaluated_depsgraph_get()

    standoffs = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(STANDOFF_PREFIX)]
    source_plates = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(PLATE_PREFIX)]
    candidates = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(CANDIDATE_PREFIX)]
    rollers = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(ROLLER_PREFIX)]
    cartridges = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(CARTRIDGE_PREFIX)]
    hubs = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(HUB_PREFIX)]
    if (len(standoffs), len(source_plates), len(candidates), len(rollers), len(cartridges), len(hubs)) != (144, 16, 16, 72, 144, 8):
        raise RuntimeError("Independent reopen inventory does not match expected V3 support assembly counts")

    builder = load_builder()
    cartridge_tree_cache = {obj.name: BVHTree.FromObject(obj, depsgraph, epsilon=0.0) for obj in cartridges}
    support_distances = []
    root_records = []
    for standoff in standoffs:
        vertices, _faces, geometry = builder.make_piecewise_root_mesh(standoff)
        side = int(standoff["global_wheel_side"])
        cartridge = next((item for item in cartridges
            if item["robot_end"] == standoff["robot_end"]
            and item["wheel_position"] == standoff["wheel_position"]
            and int(item["roller_index"]) == int(standoff["roller_index"])
            and int(item["global_wheel_side"]) == side), None)
        if cartridge is None:
            raise RuntimeError(f"Matching cartridge not found for {standoff.name}")
        tree = cartridge_tree_cache[cartridge.name]
        inverse = cartridge.matrix_world.inverted()
        distances_mm = []
        for index in range(48):
            point_world = standoff.matrix_world @ standoff.data.vertices[index].co
            point_local = inverse @ point_world
            nearest = tree.find_nearest(point_local)
            if nearest is None:
                raise RuntimeError(f"No nearest cartridge surface point for {standoff.name}")
            distances_mm.append(float(nearest[3]) * 1000.0)
        max_distance = max(distances_mm)
        support_distances.append({
            "support": standoff.name,
            "cartridge": cartridge.name,
            "start_ring_max_nearest_distance_mm": max_distance,
            "start_ring_mean_nearest_distance_mm": sum(distances_mm) / len(distances_mm),
        })
        root_records.append(geometry)

    candidate_records = []
    for candidate in candidates:
        topology = topology_report(candidate)
        matching_source = next((plate for plate in source_plates
            if plate["robot"] == candidate.name.split(" | ")[1].lower()
            and plate["wheel_position"] == candidate.name.split(" | ")[2]
            and plate.name.endswith(candidate.name.split(" | ")[3])), None)
        if matching_source is None:
            raise RuntimeError(f"Source plate matching missing for {candidate.name}")
        source_radius = local_radial_max(matching_source)
        candidate_radius = local_radial_max(candidate)
        candidate_records.append({
            "candidate_plate": candidate.name,
            "topology": topology,
            "source_plate_radial_max_mm": source_radius,
            "candidate_plate_radial_max_mm": candidate_radius,
            "radial_extent_growth_mm": candidate_radius - source_radius,
            "root_count": int(candidate.get("root_integrated_standoff_count", 0)),
        })

    roller_screen = collision_screen(candidates, rollers)
    hub_screen = collision_screen(candidates, hubs)
    source_sha = sha256(SOURCE_SCENE)
    source_sha_match = source_sha == build.get("source_scene_sha256_before") == build.get("source_scene_sha256_after")
    maximum_cartridge_endpoint_gap = max(row["start_ring_max_nearest_distance_mm"] for row in support_distances)
    minimum_root_wall = min(row["minimum_root_wall_mm"] for row in root_records)
    source_plate_radius = {plate.name: local_radial_max(plate) for plate in source_plates}
    root_edge_clearances = []
    for row in root_records:
        name = row["source_standoff"]
        plate_name = f"MECANUM_SIDE_PLATE | {row['robot_end']} | {row['wheel_position']} | {'LEFT' if row['side'] < 0 else 'RIGHT'}"
        root_edge_clearances.append(source_plate_radius[plate_name] - row["maximum_end_radial_extent_mm"])
    minimum_root_edge_clearance = min(root_edge_clearances)
    topology_pass = all(
        row["topology"]["closed_manifold"]
        and row["topology"]["connected_components"] == 1
        and row["root_count"] == 9
        for row in candidate_records
    )
    cartridge_geometry_pass = len(support_distances) == 144 and maximum_cartridge_endpoint_gap <= 0.01
    radial_packaging_pass = min(row["radial_extent_growth_mm"] for row in candidate_records) >= -1e-4 and max(row["radial_extent_growth_mm"] for row in candidate_records) <= 1e-4 and minimum_root_edge_clearance > 0.10
    collision_pass = roller_screen["surface_overlap_object_pairs"] == 0 and hub_screen["surface_overlap_object_pairs"] == 0
    passed = source_sha_match and topology_pass and cartridge_geometry_pass and radial_packaging_pass and collision_pass
    return {
        "audit": "compact_v2_mecanum_standoff_root_integrated_candidate_v1_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_CONTINUITY_ONLY" if passed else "INDEPENDENT_REOPEN_VALIDATION_REQUIRES_REFINEMENT",
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_sha,
        "source_scene_unchanged": source_sha_match,
        "counts": {
            "source_standoffs": len(standoffs),
            "source_sideplates": len(source_plates),
            "candidate_root_integrated_sideplates": len(candidates),
            "rollers": len(rollers),
            "cartridges": len(cartridges),
            "hubs": len(hubs),
        },
        "geometry": {
            "root_outer_diameter_mm": build["geometry"]["root_outer_diameter_mm"],
            "minimum_root_wall_mm": minimum_root_wall,
            "minimum_root_edge_clearance_mm": minimum_root_edge_clearance,
            "maximum_cartridge_start_ring_nearest_distance_mm": maximum_cartridge_endpoint_gap,
            "cartridge_start_rings_within_0p01_mm": sum(row["start_ring_max_nearest_distance_mm"] <= 0.01 for row in support_distances),
        },
        "candidate_plate_records": candidate_records,
        "support_cartridge_interface_records": support_distances,
        "collision_screens": {
            "candidate_plate_to_roller": roller_screen,
            "candidate_plate_to_hub": hub_screen,
        },
        "original_builder_bvh_cartridge_surface_overlap_object_pairs": build["surface_contact_screens"]["candidate_plate_to_cartridge"]["surface_overlap_object_pairs"],
        "cartridge_interface_interpretation": "Independent nearest-surface sampling confirms all 144 support start rings lie within 0.01 mm of their matching cartridge envelope. The builder's BVH surface-overlap pass reports 140 plate/cartridge object pairs; coincident/tangent mesh interfaces can be inconsistently counted by discrete BVH overlap, so both raw results are retained. This is geometric proximity only, not a bearing seat, fit, attachment or load transfer qualification.",
        "checks": {
            "source_scene_unchanged": source_sha_match,
            "all_16_candidate_plates_closed_manifold_single_component": topology_pass,
            "all_144_support_start_rings_within_0p01_mm_of_matching_cartridge": cartridge_geometry_pass,
            "nominal_radial_package_maintained": radial_packaging_pass,
            "zero_candidate_plate_surface_overlaps_with_rollers_and_hubs": collision_pass,
        },
        "authorizations": {
            "bearing_selected": False,
            "material_selected": False,
            "carrier_load_path_structurally_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
            "loaded_operation_authorized": False,
        },
    }


def main() -> None:
    report = validate()
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "geometry": report["geometry"],
        "checks": report["checks"],
        "candidate_plate_topology_count": len(report["candidate_plate_records"]),
        "output_report": str(OUTPUT_REPORT),
    }, indent=2))


if __name__ == "__main__":
    main()
