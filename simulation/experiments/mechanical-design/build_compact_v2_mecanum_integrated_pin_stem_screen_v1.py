#!/usr/bin/env python3
"""Screen a pin-end keeper stem in the existing Mecanum support tunnel.

This is a deliberately non-destructive, geometry-only negative retrofit screen.
It compares the local support-union topology with exact intersections against
existing wheel-side structures, and checks all 144 pin ends for mesh-surface
contacts. It does not select a retention design or authorize operation.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = Path("cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend")
INPUT_REPORT = Path("simulation/results/compact_v2_mecanum_pin_keeper_cap_packaging_v1.json")
OUTPUT_SCENE = Path("cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_integrated_pin_stem_screen_v1.blend")
OUTPUT_REPORT = Path("simulation/results/compact_v2_mecanum_integrated_pin_stem_screen_v1.json")
MM = 0.001

PARAMS = {
    "stem_diameter_mm": 7.95,
    "nominal_pin_end_gap_mm": 0.10,
    "cylinder_segments": 128,
    "fit_basis": "previously measured discrete support-tunnel ray screen; not a tolerance fit",
}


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
    bm.faces.ensure_lookup_table()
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
        "connected_components": components,
        "volume_mm3": round(volume / (MM ** 3), 6),
    }
    bm.free()
    return result


def make_stem(record: dict[str, Any], collection: bpy.types.Collection) -> bpy.types.Object:
    center = Vector(record["center_mm"])
    axis = Vector(record["axis"]).normalized()
    outward_sign = float(record["outward_sign"])
    pin_end = float(record["pin_end_station_mm"])
    support_end = float(record["standoff_outer_station_mm"])
    gap = PARAMS["nominal_pin_end_gap_mm"]
    length = abs(pin_end - support_end) - gap
    if length <= 0:
        raise RuntimeError(f"Invalid stem length for {record['pin']}")
    # The stem starts at the outer support-tunnel mouth and stops one nominal
    # gap short of the corresponding pin end.
    inner_stop = pin_end - outward_sign * gap
    center_station = 0.5 * (support_end + inner_stop)
    direction = -outward_sign * axis
    world_center = (center + axis * center_station) * MM
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=PARAMS["cylinder_segments"],
        radius=0.5 * PARAMS["stem_diameter_mm"] * MM,
        depth=length * MM,
        location=tuple(world_center),
    )
    obj = bpy.context.object
    token = record["pin"].split(" | ", 1)[1]
    side = record["standoff"].rsplit(" | ", 1)[-1]
    obj.name = f"INTEGRATED_PIN_STEM_SCREEN | {token} | {side}"
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction)
    for old_collection in list(obj.users_collection):
        old_collection.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def evaluated_tree(obj: bpy.types.Object, depsgraph) -> BVHTree:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    polygons = [tuple(poly.vertices) for poly in mesh.polygons]
    tree = BVHTree.FromPolygons(vertices, polygons, all_triangles=False)
    evaluated.to_mesh_clear()
    return tree


def collection_tree(objects: list[bpy.types.Object], depsgraph) -> tuple[BVHTree | None, list[str]]:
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


def exact_probe(mesh_obj: bpy.types.Object, target: bpy.types.Object, operation: str, *, apply_rotation: bool = False) -> dict[str, Any]:
    probe = mesh_obj.copy()
    probe.data = mesh_obj.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    if apply_rotation:
        bpy.ops.object.select_all(action="DESELECT")
        probe.select_set(True)
        bpy.context.view_layer.objects.active = probe
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    modifier = probe.modifiers.new(name=f"STUDY_{operation}", type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.object = target
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = mesh_stats(probe.data)
        return {
            "target": target.name,
            "operation": operation,
            "rotation_transform_applied_before_boolean": apply_rotation,
            "mesh": stats,
            "positive_volume": stats["volume_mm3"] > 1e-6,
        }
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)


def exact_support_union(stem: bpy.types.Object, support: bpy.types.Object) -> dict[str, Any]:
    base = support.copy()
    base.data = support.data.copy()
    bpy.context.scene.collection.objects.link(base)
    modifier = base.modifiers.new(name="STUDY_STEM_SUPPORT_UNION", type="BOOLEAN")
    modifier.operation = "UNION"
    modifier.solver = "EXACT"
    modifier.object = stem
    bpy.ops.object.select_all(action="DESELECT")
    base.select_set(True)
    bpy.context.view_layer.objects.active = base
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = mesh_stats(base.data)
        return {
            "operation": "EXACT_UNION_STEM_WITH_EXISTING_STANDOFF",
            "mesh": stats,
            "single_connected_component": stats["connected_components"] == 1,
            "closed_manifold": stats["nonmanifold_edges"] == 0,
        }
    finally:
        bpy.data.objects.remove(base, do_unlink=True)


def build_report_and_scene() -> dict[str, Any]:
    source_path = ROOT / SOURCE_SCENE
    input_path = ROOT / INPUT_REPORT
    source_hash_before = sha256(source_path)
    input_hash = sha256(input_path)
    prior = json.loads(input_path.read_text(encoding="utf-8"))
    records = prior["site_records"]
    if len(records) != 144:
        raise RuntimeError(f"Expected 144 pin-end records, got {len(records)}")
    if len({item["pin"] for item in records}) != 72:
        raise RuntimeError("The source report does not describe exactly 72 pins")

    collection = bpy.data.collections.new("INTEGRATED_PIN_STEM_SCREEN_REJECTED_V1")
    bpy.context.scene.collection.children.link(collection)
    stems: dict[str, bpy.types.Object] = {}
    all_lengths: list[float] = []
    for record in records:
        stem = make_stem(record, collection)
        stems[record["standoff"]] = stem
        all_lengths.append(float(record["standoff_to_pin_recess_mm"]) - PARAMS["nominal_pin_end_gap_mm"])

    depsgraph = bpy.context.evaluated_depsgraph_get()
    roots = {item["root"] for item in records}
    root_objects = {name: bpy.data.objects.get(name) for name in roots}
    surface_overlap_pairs = 0
    stems_with_surface_overlaps = 0
    obstacle_totals: Counter[str] = Counter()
    side_plate_stems: set[str] = set()
    spider_stems: set[str] = set()
    overlap_examples: list[dict[str, Any]] = []
    site_by_standoff = {item["standoff"]: item for item in records}

    for root_name, root_obj in root_objects.items():
        if root_obj is None:
            raise RuntimeError(f"Missing root {root_name}")
        obstacles = [
            obj for obj in bpy.context.scene.objects
            if obj.type == "MESH" and obj.parent == root_obj and obj.name not in stems
        ]
        obstacle_tree, owners = collection_tree(obstacles, depsgraph)
        for record in records:
            if record["root"] != root_name:
                continue
            stem = stems[record["standoff"]]
            pairs = obstacle_tree.overlap(evaluated_tree(stem, depsgraph)) if obstacle_tree else []
            counts = Counter(owners[pair[0]] for pair in pairs)
            surface_overlap_pairs += len(pairs)
            obstacle_totals.update(counts)
            if any(name.startswith("MECANUM_SIDE_PLATE | ") for name in counts):
                side_plate_stems.add(stem.name)
            if any(name.startswith("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | ") for name in counts):
                spider_stems.add(stem.name)
            if pairs:
                stems_with_surface_overlaps += 1
                if len(overlap_examples) < 30:
                    overlap_examples.append({
                        "stem": stem.name,
                        "surface_pair_count": len(pairs),
                        "blockers": dict(counts.most_common()),
                    })

    # Exact Boolean probes are deliberately limited to one representative end.
    representative = records[0]
    stem = stems[representative["standoff"]]
    support = bpy.data.objects[representative["standoff"]]
    root_label = representative["root"].split(" | ")[-1]
    corner = "Front" if "Front" in representative["root"] else "Rear"
    face = "LEFT" if representative["outward_sign"] < 0 else "RIGHT"
    side_plate_name = f"MECANUM_SIDE_PLATE | {corner} | front_left | {face}"
    monoblock_name = f"MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | {corner} | front_left | {face}"
    ring_name = f"DRIVE_WHEEL_RING | {corner} | {root_label}"
    pin = bpy.data.objects[representative["pin"]]
    cartridge = bpy.data.objects[representative["cartridge"]]
    targets = [
        bpy.data.objects[name]
        for name in (side_plate_name, monoblock_name, ring_name)
        if bpy.data.objects.get(name) is not None
    ]
    exact_intersections = [exact_probe(stem, target, "INTERSECT") for target in targets]
    transform_applied_intersections = [
        exact_probe(stem, target, "INTERSECT", apply_rotation=True) for target in targets
    ]
    exact_intersections.extend([
        exact_probe(stem, pin, "INTERSECT"),
        exact_probe(stem, cartridge, "INTERSECT"),
    ])
    support_union = exact_support_union(stem, support)
    stem_stats = mesh_stats(stem.data)

    source_hash_after = sha256(source_path)
    report = {
        "audit": "compact_v2_mecanum_integrated_pin_stem_screen_v1",
        "date": "2026-12-30",
        "status": "STEM_ONLY_RETROFIT_REJECTED_BY_STRUCTURAL_INTERSECTION_AND_DISCONNECTED_SUPPORT",
        "source_scene": str(SOURCE_SCENE),
        "candidate_scene": str(OUTPUT_SCENE),
        "input_report": str(INPUT_REPORT),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "source_scene_unchanged": source_hash_before == source_hash_after,
        "input_report_sha256": input_hash,
        "counts": {
            "roller_pins": 72,
            "pin_end_sites": 144,
            "candidate_stems": len(stems),
            "wheel_interfaces": len(roots),
        },
        "parameters": {
            **PARAMS,
            "stem_length_min_max_mm": [round(min(all_lengths), 6), round(max(all_lengths), 6)],
            "nominal_pin_end_gap_is_an_illustrative_geometry_target": True,
        },
        "candidate_stem_mesh": stem_stats,
        "inherited_support_tunnel_screen": {
            "sampled_rays": prior["boss_bore_radial_screen"]["sampled_rays"],
            "sampled_minimum_bore_radius_mm": prior["boss_bore_radial_screen"]["sampled_minimum_bore_radius_mm"],
            "candidate_stem_radius_mm": PARAMS["stem_diameter_mm"] / 2,
            "minimum_sampled_radial_clearance_mm": prior["boss_bore_radial_screen"]["sampled_minimum_radial_clearance_mm"],
            "source": "PR #34 cap-boss tunnel ray screen, reused without upgrading its discrete sampling limits",
        },
        "representative_support_union": support_union,
        "representative_exact_intersections": exact_intersections,
        "representative_boolean_transform_sensitivity": {
            "rotation_applied_results": transform_applied_intersections,
            "classification_sensitive_targets": [
                original["target"] for original, transformed in zip(exact_intersections, transform_applied_intersections)
                if original["positive_volume"] != transformed["positive_volume"]
            ],
            "interpretation": "A classification change after applying the candidate object rotation is treated as Boolean-method sensitivity, not as a confirmed solid intersection.",
        },
        "all_site_surface_collision_screen": {
            "candidate_stems_with_surface_overlaps": stems_with_surface_overlaps,
            "candidate_stems_with_side_plate_surface_overlaps": len(side_plate_stems),
            "candidate_stems_with_spider_monoblock_surface_overlaps": len(spider_stems),
            "candidate_stems_total": len(stems),
            "surface_triangle_pair_count": surface_overlap_pairs,
            "blocker_triangle_pair_totals": dict(obstacle_totals.most_common()),
            "examples": overlap_examples,
            "limitation": "BVH surface-overlap only; fully contained solids can have no surface-surface overlap. Representative exact Boolean volumes are reported separately.",
        },
        "authorizations": {
            "pin_retention_selected": False,
            "carrier_architecture_selected": False,
            "stem_fit_or_interference_selected": False,
            "assembly_sequence_validated": False,
            "fastener_standard_selected": False,
            "thrust_solution_selected": False,
            "measured_axial_load_available": False,
            "material_allowables_selected": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
        "limitations": [
            "The 7.95 mm stem uses a discrete sampled tunnel-clearance proxy; it does not establish a press fit, running fit, tolerance or retention force.",
            "The exact union with the target standoff preserves two connected components, so the candidate stem is not physically attached to that support in the tested geometry.",
            "The representative stem has positive exact-volume intersection with existing side-plate and drive-wheel-ring meshes; it cannot be added as a drop-in stem without a structural cut/re-layout.",
            "The all-site BVH check is a triangle-surface screen; only one representative site receives exact Boolean volume probes.",
            "The stem has no independent mechanical lock or validated assembly sequence; a solid stopper may require a split/removable carrier to install after pin placement.",
            "The V3 source scene consists of faceted study meshes/proxies and has no qualified physical joints, material allowables or measured axial pin loads.",
            "Pin retention and roller/bushing thrust remain separate open interfaces.",
        ],
        "next_gate": "Do not refine this stem as a retrofit. Redesign a split/connected carrier and sideplate/monoblock geometry first, then re-open assembly sequence, load path, axial thrust and service access as a unified architecture.",
    }
    OUTPUT_REPORT_PATH = ROOT / OUTPUT_REPORT
    OUTPUT_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    scene_path = ROOT / OUTPUT_SCENE
    scene_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_path))
    return report


if __name__ == "__main__":
    result = build_report_and_scene()
    print(json.dumps({
        "status": result["status"],
        "counts": result["counts"],
        "stem_mesh": result["candidate_stem_mesh"],
        "support_union": result["representative_support_union"],
        "exact_intersections": result["representative_exact_intersections"],
        "surface_screen": {
            key: value for key, value in result["all_site_surface_collision_screen"].items()
            if key not in ("examples", "blocker_triangle_pair_totals")
        },
        "source_scene_unchanged": result["source_scene_unchanged"],
    }, indent=2))
