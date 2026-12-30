#!/usr/bin/env python3
"""Build and preserve a rejected diagnostic coaxial annular seat for all through-pin ends.

The source through-pin scene is opened in Blender and never overwritten. The new
seat sleeves are joined into independent carrier copies and written to a new
candidate scene. This is packaging geometry, rejected due to global base-envelope surface overlaps; not a selected retainer or release.
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path.cwd()
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
RETENTION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_end_retainer_screen_v1.json"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_coaxial_retainer_seat_carrier_rejected_diagnostic_v1.blend"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_coaxial_retainer_seat_carrier_screen_v1.json"
COLLECTION_NAME = "MECANUM COAXIAL RETAINER SEAT CARRIER CANDIDATE V1"
PAD_PREFIX = "MECANUM_COAXIAL_RETENTION_SEAT_V1 |"

# Geometry-only envelope chosen from the source support mesh sampling:
# radius 5.5 mm was the largest screened radius with all 24 radial samples
# reaching the existing carrier on every pin end.
SEAT_OUTER_DIAMETER_MM = 11.0
SEAT_BORE_DIAMETER_MM = 8.2
RADIAL_PROFILE_RADIUS_MM = SEAT_OUTER_DIAMETER_MM / 2.0
SEAT_FACE_BEHIND_PIN_TIP_MM = 2.5
EMBED_BEYOND_DEEPEST_SOURCE_HIT_MM = 1.5
SEAT_SEGMENTS = 96
AABB_EPSILON_M = 1e-6


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def bbox_for_points(points: list[Vector]) -> tuple[Vector, Vector]:
    return (
        Vector(tuple(min(p[i] for p in points) for i in range(3))),
        Vector(tuple(max(p[i] for p in points) for i in range(3))),
    )


def bbox_overlaps(a: tuple[Vector, Vector], b: tuple[Vector, Vector]) -> bool:
    return all(a[0][i] <= b[1][i] + AABB_EPSILON_M and b[0][i] <= a[1][i] + AABB_EPSILON_M for i in range(3))


def mesh_stats(mesh: bpy.types.Mesh) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    unseen = set(bm.verts)
    components: list[int] = []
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
        components.append(count)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    boundary = sum(edge.is_boundary for edge in bm.edges)
    volume = bm.calc_volume(signed=True) * 1e9 if bm.faces else 0.0
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "connected_components": len(components),
        "component_vertex_counts": sorted(components, reverse=True),
        "nonmanifold_edges": nonmanifold,
        "boundary_edges": boundary,
        "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0,
        "signed_volume_mm3": volume,
    }
    bm.free()
    return result


def build_annular_pad_geometry(
    end: dict[str, Any], shaft: dict[str, Any], root: bpy.types.Object
) -> tuple[list[Vector], list[tuple[int, ...]], dict[str, Any]]:
    axis = Vector(shaft["axis"]).normalized()
    sign = float(end["outward_sign"])
    outward = axis * sign
    center = Vector(shaft["center_mm"])
    tip_station = float(shaft["positive_tip_station_mm"] if sign > 0 else shaft["negative_tip_station_mm"])
    tip = center + axis * tip_station
    deepest_source_hit = float(end["outboard_seat_probe"]["ray_distance_max_mm"])
    face_center = tip - outward * SEAT_FACE_BEHIND_PIN_TIP_MM
    root_center = tip - outward * (deepest_source_hit + EMBED_BEYOND_DEEPEST_SOURCE_HIT_MM)
    length = deepest_source_hit + EMBED_BEYOND_DEEPEST_SOURCE_HIT_MM - SEAT_FACE_BEHIND_PIN_TIP_MM
    if length <= 0:
        raise RuntimeError(f"Invalid seat sleeve length for {end['pin']} {end['end']}: {length}")

    reference = Vector((1.0, 0.0, 0.0))
    if abs(reference.dot(outward)) > 0.9:
        reference = Vector((0.0, 1.0, 0.0))
    u = (reference - outward * reference.dot(outward)).normalized()
    v = outward.cross(u).normalized()
    root_inverse = root.matrix_world.inverted()

    outer_radius = 0.5 * SEAT_OUTER_DIAMETER_MM
    inner_radius = 0.5 * SEAT_BORE_DIAMETER_MM
    vertices: list[Vector] = []
    faces: list[tuple[int, ...]] = []
    # Two axial stations; each station contains outer and inner circumferential loops.
    for station_center in (face_center, root_center):
        for radius in (outer_radius, inner_radius):
            for index in range(SEAT_SEGMENTS):
                theta = 2.0 * math.pi * index / SEAT_SEGMENTS
                world_m = (station_center + (u * math.cos(theta) + v * math.sin(theta)) * radius) * 0.001
                vertices.append(root_inverse @ world_m)

    def index(axial: int, radial_loop: int, j: int) -> int:
        return axial * 2 * SEAT_SEGMENTS + radial_loop * SEAT_SEGMENTS + (j % SEAT_SEGMENTS)

    for j in range(SEAT_SEGMENTS):
        k = (j + 1) % SEAT_SEGMENTS
        # Outer wall, inner wall, outer face, embedded rear face.
        faces.extend((
            (index(0, 0, j), index(0, 0, k), index(1, 0, k), index(1, 0, j)),
            (index(0, 1, k), index(0, 1, j), index(1, 1, j), index(1, 1, k)),
            (index(0, 0, k), index(0, 0, j), index(0, 1, j), index(0, 1, k)),
            (index(1, 0, j), index(1, 0, k), index(1, 1, k), index(1, 1, j)),
        ))

    # World-space points for collision tests.
    world_points = [root.matrix_world @ vertex for vertex in vertices]
    record = {
        "pin": end["pin"],
        "end": end["end"],
        "outward_sign": sign,
        "carrier": end["carrier"],
        "shaft_diameter_mm": float(shaft["diameter_mm"]),
        "shaft_tip_station_mm": tip_station,
        "source_carrier_radial_profile_radius_mm": RADIAL_PROFILE_RADIUS_MM,
        "source_carrier_deepest_radial_hit_mm": deepest_source_hit,
        "seat_face_behind_pin_tip_mm": SEAT_FACE_BEHIND_PIN_TIP_MM,
        "shaft_projection_beyond_new_seat_face_mm": SEAT_FACE_BEHIND_PIN_TIP_MM,
        "sleeve_embed_beyond_deepest_radial_hit_mm": EMBED_BEYOND_DEEPEST_SOURCE_HIT_MM,
        "sleeve_length_mm": length,
        "seat_outer_diameter_mm": SEAT_OUTER_DIAMETER_MM,
        "seat_bore_diameter_mm": SEAT_BORE_DIAMETER_MM,
        "radial_seat_width_mm": outer_radius - inner_radius,
        "shaft_to_seat_bore_radial_clearance_mm": inner_radius - 0.5 * float(shaft["diameter_mm"]),
        "face_center_world_mm": list(face_center),
        "root_center_world_mm": list(root_center),
    }
    return world_points, faces, record


def bvh_from_world(points: list[Vector], faces: list[tuple[int, ...]]) -> BVHTree:
    return BVHTree.FromPolygons(points, faces, all_triangles=False)


def build_obstacle_cache(excluded_carrier_names: set[str]) -> tuple[list[dict[str, Any]], int]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    cache: list[dict[str, Any]] = []
    visible_meshes = 0
    for obj in bpy.data.objects:
        if obj.name in excluded_carrier_names or obj.type != "MESH":
            continue
        try:
            if not obj.visible_get(view_layer=bpy.context.view_layer):
                continue
        except TypeError:
            if obj.hide_get() or obj.hide_viewport:
                continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            if not mesh.vertices or not mesh.polygons:
                continue
            matrix = evaluated.matrix_world
            points = [matrix @ vertex.co for vertex in mesh.vertices]
            bounds = bbox_for_points(points)
            faces = [tuple(poly.vertices) for poly in mesh.polygons]
            tree = bvh_from_world(points, faces)
            cache.append({"name": obj.name, "bounds": bounds, "tree": tree})
            visible_meshes += 1
        finally:
            evaluated.to_mesh_clear()
    return cache, visible_meshes


def main() -> None:
    for path in (SOURCE_SCENE, PIN_REPORT, RETENTION_REPORT):
        if not path.exists():
            raise FileNotFoundError(path)
    source_scene_hash_before = sha256(SOURCE_SCENE)
    pin_report_hash = sha256(PIN_REPORT)
    retention_report_hash = sha256(RETENTION_REPORT)
    pin_data = load_json(PIN_REPORT)
    retention_data = load_json(RETENTION_REPORT)

    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    if len(pin_data["carrier_records"]) != 16 or len(pin_data["shaft_records"]) != 72 or len(retention_data["per_pin_end_records"]) != 144:
        raise RuntimeError("Unexpected source coverage")

    shaft_by_pin = {record["source_pin"]: record for record in pin_data["shaft_records"]}
    carrier_records = pin_data["carrier_records"]
    carrier_by_name = {record["carrier"]: record for record in carrier_records}
    end_records = retention_data["per_pin_end_records"]
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in end_records:
        if record["carrier"] not in carrier_by_name:
            raise RuntimeError(f"Unknown carrier for {record['pin']}: {record['carrier']}")
        grouped[record["carrier"]].append(record)

    # Collision-test the 144 isolated annular pads against all other visible
    # scene meshes. The target carrier is excluded because the pads are intended
    # to be integrated into it; the shaft itself remains an obstacle.
    pad_geometries: dict[str, tuple[list[Vector], list[tuple[int, ...]], dict[str, Any], BVHTree, tuple[Vector, Vector]]] = {}
    pad_records: list[dict[str, Any]] = []
    for end in end_records:
        shaft = shaft_by_pin[end["pin"]]
        root = bpy.data.objects[shaft["root"]]
        points, faces, record = build_annular_pad_geometry(end, shaft, root)
        tree = bvh_from_world(points, faces)
        bounds = bbox_for_points(points)
        pad_geometries[end["pin"] + " | " + end["end"]] = (points, faces, record, tree, bounds)
        pad_records.append(record)

    obstacle_cache, visible_mesh_count = build_obstacle_cache(set())
    pad_collision_records: list[dict[str, Any]] = []
    for key, (_points, _faces, record, pad_tree, pad_bounds) in pad_geometries.items():
        overlaps: list[dict[str, Any]] = []
        for obstacle in obstacle_cache:
            if obstacle["name"] == record["carrier"]:
                continue
            if not bbox_overlaps(pad_bounds, obstacle["bounds"]):
                continue
            pairs = pad_tree.overlap(obstacle["tree"])
            if pairs:
                overlaps.append({"object": obstacle["name"], "triangle_pair_count": len(pairs)})
        pad_collision_records.append({
            "pin": record["pin"],
            "end": record["end"],
            "candidate_pad_surface_overlaps": overlaps,
            "candidate_pad_surface_overlap_pair_count": sum(item["triangle_pair_count"] for item in overlaps),
        })

    # Detect pad-to-pad surface intersections (different seat envelopes must not
    # intersect before their carrier unions). AABB prefilter keeps this tractable.
    pad_items = list(pad_geometries.items())
    seat_pair_overlaps: list[dict[str, Any]] = []
    for i, (key_a, a) in enumerate(pad_items):
        for key_b, b in pad_items[i + 1:]:
            if not bbox_overlaps(a[4], b[4]):
                continue
            pairs = a[3].overlap(b[3])
            if pairs:
                seat_pair_overlaps.append({"seat_a": key_a, "seat_b": key_b, "triangle_pair_count": len(pairs)})

    # Build an independent pad array per carrier and union it to that carrier.
    collection = bpy.data.collections.new(COLLECTION_NAME)
    bpy.context.scene.collection.children.link(collection)
    carrier_build_records: list[dict[str, Any]] = []
    for carrier_name, carrier_record in carrier_by_name.items():
        entries = [item for item in pad_records if item["carrier"] == carrier_name]
        if len(entries) != 9:
            raise RuntimeError(f"Expected nine retainer seat pads at {carrier_name}, got {len(entries)}")
        carrier = bpy.data.objects.get(carrier_name)
        if carrier is None or carrier.type != "MESH":
            raise RuntimeError(f"Missing carrier mesh {carrier_name}")
        root = carrier.parent
        vertices: list[Vector] = []
        faces: list[tuple[int, ...]] = []
        for item in entries:
            _points, local_faces, _record, _tree, _bounds = pad_geometries[item["pin"] + " | " + item["end"]]
            # The local vertices are recovered from the same construction function.
            end = next(x for x in end_records if x["pin"] == item["pin"] and x["end"] == item["end"])
            shaft = shaft_by_pin[end["pin"]]
            world_points, _unused_faces, _unused_record = build_annular_pad_geometry(end, shaft, root)
            local_points = [root.matrix_world.inverted() @ point for point in world_points]
            offset = len(vertices)
            vertices.extend(local_points)
            faces.extend(tuple(offset + idx for idx in face) for face in local_faces)

        pad_mesh = bpy.data.meshes.new(f"TEMP_COAXIAL_RETENTION_SEATS | {carrier_record['carrier_key']}")
        pad_mesh.from_pydata([tuple(v) for v in vertices], [], faces)
        pad_mesh.update()
        pad_obj = bpy.data.objects.new(f"TEMP_COAXIAL_RETENTION_SEAT_ARRAY | {carrier_record['carrier_key']}", pad_mesh)
        collection.objects.link(pad_obj)
        pad_obj.parent = root
        pad_obj.matrix_world = root.matrix_world.copy()

        pre_union_pad_stats = mesh_stats(pad_obj.data)
        if pre_union_pad_stats["connected_components"] != 9 or not pre_union_pad_stats["closed_manifold"]:
            raise RuntimeError(f"Invalid seat pad array at {carrier_name}: {pre_union_pad_stats}")

        before_stats = mesh_stats(carrier.data)
        modifier = carrier.modifiers.new(name="UNION_COAXIAL_RETENTION_SEAT_PADS_V1", type="BOOLEAN")
        modifier.operation = "UNION"
        modifier.solver = "MANIFOLD"
        modifier.object = pad_obj
        bpy.ops.object.select_all(action="DESELECT")
        carrier.select_set(True)
        bpy.context.view_layer.objects.active = carrier
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        bpy.data.objects.remove(pad_obj, do_unlink=True)

        after_stats = mesh_stats(carrier.data)
        carrier["coaxial_retainer_seat_screen_v1"] = True
        carrier["seat_count"] = 9
        carrier["seat_outer_diameter_mm"] = SEAT_OUTER_DIAMETER_MM
        carrier["seat_bore_diameter_mm"] = SEAT_BORE_DIAMETER_MM
        carrier["seat_face_behind_pin_tip_mm"] = SEAT_FACE_BEHIND_PIN_TIP_MM
        carrier["seat_axis_normal_to_pin_axis"] = True
        carrier["structural_release"] = False
        carrier["manufacturing_release_authorized"] = False
        carrier_build_records.append({
            "carrier_key": carrier_record["carrier_key"],
            "carrier": carrier_name,
            "seat_count": 9,
            "pad_array_before_union": pre_union_pad_stats,
            "carrier_before_union": before_stats,
            "carrier_after_union": after_stats,
            "single_closed_manifold_carrier": after_stats["connected_components"] == 1 and after_stats["closed_manifold"],
        })

    # Save a new candidate scene; never overwrite the input scene.
    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    # Reopen the saved candidate independently and recheck all 16 carrier meshes.
    bpy.ops.wm.open_mainfile(filepath=str(OUTPUT_SCENE))
    reopened_carrier_records: list[dict[str, Any]] = []
    for carrier_record in carrier_records:
        carrier = bpy.data.objects[carrier_record["carrier"]]
        stats = mesh_stats(carrier.data)
        reopened_carrier_records.append({
            "carrier_key": carrier_record["carrier_key"],
            "carrier": carrier.name,
            "mesh": stats,
            "single_closed_manifold_carrier": stats["connected_components"] == 1 and stats["closed_manifold"],
        })

    scene_hash_after = sha256(SOURCE_SCENE)
    lengths = [float(record["sleeve_length_mm"]) for record in pad_records]
    radial_clearances = [float(record["shaft_to_seat_bore_radial_clearance_mm"]) for record in pad_records]
    collisions = [record for record in pad_collision_records if record["candidate_pad_surface_overlaps"]]
    report = {
        "audit": "compact_v2_mecanum_coaxial_retainer_seat_carrier_screen_v1",
        "date": "2026-12-30",
        "status": "COAXIAL_SEAT_GEOMETRY_REJECTED_GLOBAL_BASE_ENVELOPE_INTERFERENCE",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "rejected_diagnostic_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "source_pin_report": str(PIN_REPORT.relative_to(ROOT)),
        "source_retainer_report": str(RETENTION_REPORT.relative_to(ROOT)),
        "source_scene_sha256_before": source_scene_hash_before,
        "source_scene_sha256_after": scene_hash_after,
        "source_scene_unchanged": source_scene_hash_before == scene_hash_after,
        "source_pin_report_sha256": pin_report_hash,
        "source_retainer_report_sha256": retention_report_hash,
        "counts": {
            "shafts": len(pin_data["shaft_records"]),
            "pin_end_sites": len(end_records),
            "shared_side_carriers": len(carrier_records),
            "seat_pads_created": len(pad_records),
            "visible_mesh_obstacles_screened": visible_mesh_count,
        },
        "geometry_parameters": {
            "seat_outer_diameter_mm": SEAT_OUTER_DIAMETER_MM,
            "seat_bore_diameter_mm": SEAT_BORE_DIAMETER_MM,
            "seat_radial_width_mm": 0.5 * (SEAT_OUTER_DIAMETER_MM - SEAT_BORE_DIAMETER_MM),
            "radial_profile_sample_radius_mm": RADIAL_PROFILE_RADIUS_MM,
            "source_radial_profile_samples_per_end": 24,
            "seat_face_behind_existing_pin_tip_mm": SEAT_FACE_BEHIND_PIN_TIP_MM,
            "seat_projection_for_existing_shaft_mm": SEAT_FACE_BEHIND_PIN_TIP_MM,
            "embed_beyond_deepest_source_hit_mm": EMBED_BEYOND_DEEPEST_SOURCE_HIT_MM,
            "cylindrical_segments_per_seat": SEAT_SEGMENTS,
            "boolean_solver": "MANIFOLD",
            "boss_is_annular_and_bored": True,
            "seat_face_normal_to_pin_axis": True,
            "hardware_standard_selected": False,
        },
        "sleeve_length_summary_mm": {
            "minimum": min(lengths),
            "median": statistics.median(lengths),
            "maximum": max(lengths),
        },
        "shaft_to_seat_bore_radial_clearance_summary_mm": {
            "minimum": min(radial_clearances),
            "maximum": max(radial_clearances),
        },
        "collision_screen": {
            "method": "Per-seat BVH surface overlap after AABB prefilter against all visible scene mesh objects, excluding only the target carrier which receives the seat pad. Seat shafts and all other wheel/vehicle meshes remain obstacles.",
            "seat_pads_with_surface_overlaps": len(collisions),
            "seat_pads_total": len(pad_records),
            "total_triangle_pair_hits": sum(item["candidate_pad_surface_overlap_pair_count"] for item in collisions),
            "overlap_examples": collisions[:100],
            "seat_to_seat_surface_overlaps": seat_pair_overlaps,
            "seat_to_seat_overlap_count": len(seat_pair_overlaps),
            "scope_limit": "BVH surface intersections on mesh proxies; not a continuous swept-volume, tolerance, deflection or contact-pressure proof.",
        },
        "carrier_union_records": carrier_build_records,
        "saved_rejected_diagnostic_reopen_records": reopened_carrier_records,
        "rejected_diagnostic_topology_summary": {
            "carrier_count": len(reopened_carrier_records),
            "carriers_single_closed_manifold": sum(record["single_closed_manifold_carrier"] for record in reopened_carrier_records),
            "carriers_with_nonmanifold_edges": sum(record["mesh"]["nonmanifold_edges"] > 0 for record in reopened_carrier_records),
            "carriers_with_boundary_edges": sum(record["mesh"]["boundary_edges"] > 0 for record in reopened_carrier_records),
        },
        "per_pin_end_seat_records": pad_records,
        "decision": {
            "coaxial_seat_geometry_candidate_built_but_rejected": True,
            "coaxial_seat_geometry_candidate_rejected": True,
            "rejection_reason": "40 of 144 seat pads intersect four open, disconnected, non-manifold base proxy meshes; vehicle-global clearance is not established.",
            "seat_geometry_selected": False,
            "DIN471_or_DIN6799_retainer_selected": False,
            "shaft_groove_or_thread_selected": False,
            "roller_bushing_thrust_path_closed": False,
            "vehicle_global_service_tool_access_proven": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
            "next_gate": "Do not use this rejected diagnostic scene as accepted design geometry. Reconstruct or obtain closed authoritative chassis/base solids, establish vehicle-global shaft clearance, and only then redesign the retainer seat.",
        },
        "authorizations": {
            "seat_geometry_selected": False,
            "DIN471_or_DIN6799_retainer_selected": False,
            "shaft_groove_or_thread_selected": False,
            "shaft_diameter_or_material_selected": False,
            "bearing_or_thrust_solution_selected": False,
            "measured_axial_load_available": False,
            "seat_contact_pressure_validated": False,
            "structural_fea_ready": False,
            "fatigue_validation_complete": False,
            "physical_test_complete": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
        "limitations": [
            "REJECTED diagnostic only: 40/144 annular seat sleeves intersect four open, non-manifold chassis/base proxy meshes; do not use this scene as accepted design geometry.",
            "The 11 mm OD / 8.2 mm bore sleeve is a geometry-only envelope based on the radius-5.5 mm radial probe; it is not a selected retainer seat specification.",
            "The 2.5 mm shaft projection beyond the new seat face is a packaging allowance, not a selected shaft extension or standard-compatible groove stack.",
            "The sleeve passes through the carrier at an oblique angle and has a length set by the deepest sampled source-carrier hit plus a 1.5 mm geometric embed margin; the embed margin is not a structural engagement requirement.",
            "The source radial profile uses 24 discrete rays at one radius per pin end. It does not sample a complete swept annular contact surface or exact solid containment at every point.",
            "The post-union connected closed mesh check establishes topology only; it does not establish bond strength, stiffness, wall thickness, contact pressure, fatigue or load capacity.",
            "The BVH collision check finds 40/144 seat-pad overlaps with Front/Rear_Compact_v2_Base_00/_03. These four base meshes are open and non-manifold; overlaps are a blocking geometry signal, not an authoritative solid-volume result.",
            "The separate vehicle-global through-pin screen finds 32/72 shaft surface overlaps with the same four base mesh envelopes. Vehicle-global clearance is not demonstrated.",
            "Tool approach, retaining-ring installation/removal, maintenance sequence and service accessibility remain unverified.",
            "Actual retainer dimensions, shaft groove, groove stress concentration, shaft material/hardness, measured axial load and supplier tolerances remain undefined.",
            "Pin retention remains separate from roller/bushing retention and the roller axial-thrust path; those interfaces remain open.",
            "The four vehicle base proxy meshes are six disconnected open quad patches each, with 24 non-manifold and 24 boundary edges; Exact Boolean volumes against them are diagnostic only.",
            "ROB-02 and MOB-01 remain BLOCKED.",
        ],
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "rejected_diagnostic_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "report": str(OUTPUT_REPORT.relative_to(ROOT)),
        "source_scene_unchanged": report["source_scene_unchanged"],
        "counts": report["counts"],
        "sleeve_length_summary_mm": report["sleeve_length_summary_mm"],
        "seat_surface_collisions": len(collisions),
        "seat_to_seat_overlaps": len(seat_pair_overlaps),
        "rejected_diagnostic_topology_summary": report["rejected_diagnostic_topology_summary"],
    }, indent=2))


if __name__ == "__main__":
    main()
