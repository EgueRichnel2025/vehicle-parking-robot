#!/usr/bin/env python3
"""Read-only topology and provenance audit for superseded Base_08/Base_09 meshes."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / (
    "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/"
    "compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"
)
PREVIOUS_REPORT = ROOT / (
    "simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1.json"
)
OUTPUT = ROOT / (
    "simulation/results/compact_v2_mecanum_legacy_base_proxy_reconciliation_v1.json"
)
REFERENCE_COLLECTION = (
    "90 | Original solid wheel, hub and short axle proxies | hidden reference"
)
PLATFORMS = ("Front", "Rear")
MM_PER_M = 1000.0
AABB_TOLERANCE_M = 1e-7


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def world_aabb(obj: bpy.types.Object) -> dict[str, list[float]]:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return {
        "minimum_m": [min(float(point[i]) for point in corners) for i in range(3)],
        "maximum_m": [max(float(point[i]) for point in corners) for i in range(3)],
    }


def aabb_delta(left: dict, right: dict) -> float:
    return max(
        abs(left[bound][axis] - right[bound][axis])
        for bound in ("minimum_m", "maximum_m")
        for axis in range(3)
    )


def mesh_topology(obj: bpy.types.Object) -> dict:
    if obj.type != "MESH":
        raise TypeError(f"{obj.name} is not a mesh")

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    unseen = set(range(len(bm.verts)))
    components = []
    while unseen:
        seed = unseen.pop()
        stack = [seed]
        vertex_ids = {seed}
        while stack:
            current = stack.pop()
            for edge in bm.verts[current].link_edges:
                neighbour = edge.other_vert(bm.verts[current]).index
                if neighbour in unseen:
                    unseen.remove(neighbour)
                    vertex_ids.add(neighbour)
                    stack.append(neighbour)

        component_edges = [
            edge for edge in bm.edges
            if edge.verts[0].index in vertex_ids
            and edge.verts[1].index in vertex_ids
        ]
        component_faces = [
            face for face in bm.faces
            if all(vertex.index in vertex_ids for vertex in face.verts)
        ]
        world_points = [
            obj.matrix_world @ bm.verts[index].co for index in vertex_ids
        ]
        minimum = [min(float(point[i]) for point in world_points) for i in range(3)]
        maximum = [max(float(point[i]) for point in world_points) for i in range(3)]
        dimensions = [maximum[i] - minimum[i] for i in range(3)]
        boundary_edges = sum(edge.is_boundary for edge in component_edges)
        euler_characteristic = (
            len(vertex_ids) - len(component_edges) + len(component_faces)
        )
        planar = min(dimensions) <= 1e-7
        components.append({
            "vertices": len(vertex_ids),
            "edges": len(component_edges),
            "triangular_faces": len(component_faces),
            "boundary_edges": boundary_edges,
            "euler_characteristic": euler_characteristic,
            "world_dimensions_m": dimensions,
            "planar": planar,
            "one_boundary_loop_disk": (
                planar
                and euler_characteristic == 1
                and boundary_edges == len(vertex_ids)
            ),
        })

    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "triangular_faces_only": all(len(face.verts) == 3 for face in bm.faces),
        "connected_components": len(components),
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "wire_edges": sum(edge.is_wire for edge in bm.edges),
        "components": sorted(
            components, key=lambda item: item["vertices"], reverse=True
        ),
    }
    bm.free()
    return result


def rounded_aabb(aabb: dict) -> dict:
    return {
        key: [round(value, 9) for value in values]
        for key, values in aabb.items()
    }


def main() -> None:
    source_hash_before = sha256(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE), load_ui=False)

    previous = json.loads(PREVIOUS_REPORT.read_text(encoding="utf-8"))
    prior_checks = previous["legacy_open_proxy_baseline_checks"]
    prior_by_proxy = {item["legacy_proxy"]: item for item in prior_checks}

    records = []
    for platform in PLATFORMS:
        for suffix, replacement_prefix in (
            ("08", "DRIVE_WHEEL_RING"),
            ("09", "WHEEL_HUB_RING"),
        ):
            legacy_name = f"{platform}_Compact_v2_Base_{suffix}"
            replacement_name = f"{replacement_prefix} | {platform} | 8"
            legacy = bpy.data.objects.get(legacy_name)
            replacement = bpy.data.objects.get(replacement_name)
            if legacy is None or replacement is None:
                raise RuntimeError(
                    f"Missing required object: {legacy_name} / {replacement_name}"
                )

            legacy_collections = [collection.name for collection in legacy.users_collection]
            is_reference_collection = REFERENCE_COLLECTION in legacy_collections
            superseded = bool(legacy.get("superseded_by_study_variant", False))
            legacy_topology = mesh_topology(legacy)
            replacement_topology = mesh_topology(replacement)
            legacy_bounds = world_aabb(legacy)
            replacement_bounds = world_aabb(replacement)
            bounds_delta = aabb_delta(legacy_bounds, replacement_bounds)

            replacement_bore = replacement.get("bore_diameter_mm")
            replacement_outer = replacement.get("outer_diameter_mm")
            replacement_width = replacement.get("axial_width_mm")
            disk_components = [
                component for component in legacy_topology["components"]
                if component["one_boundary_loop_disk"]
            ]
            prior = prior_by_proxy.get(legacy_name)
            if prior is None:
                raise RuntimeError(f"No prior Boolean baseline for {legacy_name}")

            records.append({
                "platform": platform,
                "legacy_object": legacy_name,
                "legacy_mesh": legacy.data.name,
                "legacy_collection_names": legacy_collections,
                "legacy_reference_collection": is_reference_collection,
                "superseded_by_study_variant": superseded,
                "hidden_for_render": bool(legacy.hide_render),
                "hidden_in_view_layer": bool(legacy.hide_get()),
                "visible_in_view_layer": bool(legacy.visible_get()),
                "legacy_topology": legacy_topology,
                "legacy_world_aabb": rounded_aabb(legacy_bounds),
                "replacement_object": replacement_name,
                "replacement_topology": replacement_topology,
                "replacement_world_aabb": rounded_aabb(replacement_bounds),
                "replacement_aabb_max_delta_m": bounds_delta,
                "replacement_aabb_matches": bounds_delta <= AABB_TOLERANCE_M,
                "replacement_topology_role": str(
                    replacement.get("topology_role", "")
                ),
                "replacement_outer_diameter_mm": (
                    float(replacement_outer) if replacement_outer is not None else None
                ),
                "replacement_bore_diameter_mm": (
                    float(replacement_bore) if replacement_bore is not None else None
                ),
                "replacement_axial_width_mm": (
                    float(replacement_width) if replacement_width is not None else None
                ),
                "legacy_planar_disk_components": len(disk_components),
                "legacy_caps_have_single_boundary_loop": (
                    len(disk_components) == 2
                ),
                "prior_shaft": prior["shaft"],
                "prior_positive_boolean_volume_mm3": prior[
                    "baseline_shaft_intersection"
                ]["volume_mm3"],
                "prior_boolean_classification": prior[
                    "baseline_shaft_intersection"
                ]["classification"],
                "prior_interpretation": prior["interpretation"],
                "classification": (
                    "SUPERSEDED_OPEN_REFERENCE_PROXY_NOT_CURRENT_CLOSED_RING"
                    if is_reference_collection and superseded
                    else "UNRESOLVED_LEGACY_GEOMETRY_ROLE"
                ),
            })

    source_hash_after = sha256(SCENE)
    if source_hash_before != source_hash_after:
        raise RuntimeError("The source Blender scene changed during read-only audit")

    all_reference_only = all(
        row["legacy_reference_collection"] and row["superseded_by_study_variant"]
        for row in records
    )
    all_old_meshes_open = all(
        row["legacy_topology"]["connected_components"] == 3
        and row["legacy_topology"]["nonmanifold_edges"] == 160
        and row["legacy_topology"]["boundary_edges"] == 160
        for row in records
    )
    all_two_caps_are_disks = all(
        row["legacy_planar_disk_components"] == 2
        and row["legacy_caps_have_single_boundary_loop"]
        for row in records
    )
    all_replacements_closed = all(
        row["replacement_topology"]["connected_components"] == 1
        and row["replacement_topology"]["nonmanifold_edges"] == 0
        and row["replacement_topology"]["boundary_edges"] == 0
        and row["replacement_topology"]["wire_edges"] == 0
        for row in records
    )
    all_aabbs_match = all(row["replacement_aabb_matches"] for row in records)
    all_current_study_bores_defined = all(
        row["replacement_outer_diameter_mm"] is not None
        and row["replacement_bore_diameter_mm"] is not None
        and row["replacement_axial_width_mm"] is not None
        for row in records
    )

    report = {
        "schema_version": 1,
        "status": (
            "LEGACY_BASE_PROXY_RECONCILED_AS_SUPERSEDED_REFERENCE_ONLY"
            if all((
                all_reference_only,
                all_old_meshes_open,
                all_two_caps_are_disks,
                all_replacements_closed,
                all_aabbs_match,
                all_current_study_bores_defined,
            ))
            else "LEGACY_BASE_PROXY_RECONCILIATION_INCOMPLETE"
        ),
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "source_scene_unchanged": source_hash_before == source_hash_after,
        "source_scene_saved": False,
        "tolerance": {
            "aabb_comparison_m": AABB_TOLERANCE_M,
            "aabb_comparison_mm": AABB_TOLERANCE_M * MM_PER_M,
            "purpose": "numeric equality check only; not a fit or manufacturing tolerance",
        },
        "summary": {
            "legacy_objects_audited": len(records),
            "reference_collection_objects": sum(
                row["legacy_reference_collection"] for row in records
            ),
            "marked_superseded": sum(
                row["superseded_by_study_variant"] for row in records
            ),
            "open_nonmanifold_legacy_objects": sum(
                row["legacy_topology"]["nonmanifold_edges"] > 0 for row in records
            ),
            "legacy_objects_with_two_planar_disk_caps": sum(
                row["legacy_caps_have_single_boundary_loop"] for row in records
            ),
            "matching_current_study_replacements": sum(
                row["replacement_aabb_matches"] for row in records
            ),
            "closed_manifold_replacements": sum(
                row["replacement_topology"]["nonmanifold_edges"] == 0
                and row["replacement_topology"]["boundary_edges"] == 0
                for row in records
            ),
            "prior_positive_boolean_baselines": sum(
                row["prior_boolean_classification"] == "POSITIVE_VOLUME_INTERSECTION"
                for row in records
            ),
        },
        "decision": {
            "legacy_base_08_09_are_current_authoritative_collision_solids": False,
            "current_study_replacement_is_manufacturing_authority": False,
            "exclude_legacy_objects_from_current_closed_solid_collision_set": True,
            "retain_legacy_objects_as_hidden_provenance_references": True,
            "reason": (
                "Each old proxy is explicitly in the hidden-reference collection and "
                "marked superseded. Its disconnected open shell has two planar cap "
                "components with one boundary loop each (disk topology), while the "
                "matching current study ring has a closed manifold mesh and a declared "
                "central bore. Their matching AABBs explain why the old solid-cylinder "
                "envelope intersects the shaft even though the annular study candidate "
                "is a different geometry."
            ),
            "positive_boolean_interpretation": (
                "LEGACY_FILLED_CENTRAL_BORE_REFERENCE_PROXY_INTERSECTION_NOT_A_CURRENT "
                "STUDY_RING_COLLISION"
            ),
            "physical_source_authority": "NOT_RESOLVED",
            "fit_tolerance_or_manufacturing_release": False,
            "loaded_or_physical_validation": False,
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
        },
        "records": records,
        "limits": [
            "The current ring objects are packaging-study proxies, not released parts.",
            "The legacy full-cylinder references are retained; no source mesh was deleted or edited.",
            "Matching AABBs establish envelope correspondence, not surface identity.",
            "The prior positive Boolean results against the open legacy meshes are not accepted as authoritative collisions.",
            "Whether an actual physical source component should retain the original solid-cylinder form remains unresolved.",
            "No fits, tolerances, loads, materials, FEA, fatigue, physical assembly, tool access, or manufacturing release are validated.",
        ],
    }

    print("GATES=" + json.dumps({"reference_only": all_reference_only, "old_open": all_old_meshes_open, "caps": all_two_caps_are_disks, "replacement_closed": all_replacements_closed, "aabb": all_aabbs_match, "bores": all_current_study_bores_defined}, indent=2))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "summary": report["summary"],
        "source_scene_unchanged": report["source_scene_unchanged"],
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
