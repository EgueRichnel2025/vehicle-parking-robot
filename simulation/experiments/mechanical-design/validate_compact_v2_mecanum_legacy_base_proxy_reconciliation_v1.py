#!/usr/bin/env python3
"""Independently reopen and verify the legacy Base_08/Base_09 classification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / (
    "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/"
    "compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"
)
REPORT = ROOT / (
    "simulation/results/compact_v2_mecanum_legacy_base_proxy_reconciliation_v1.json"
)
OUTPUT = ROOT / (
    "simulation/results/compact_v2_mecanum_legacy_base_proxy_reconciliation_v1_validation.json"
)
REFERENCE_COLLECTION = (
    "90 | Original solid wheel, hub and short axle proxies | hidden reference"
)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def bounds(obj: bpy.types.Object) -> list[list[float]]:
    points = [obj.matrix_world @ Vector(point) for point in obj.bound_box]
    return [
        [min(float(point[axis]) for point in points) for axis in range(3)],
        [max(float(point[axis]) for point in points) for axis in range(3)],
    ]


def independently_measure(obj: bpy.types.Object) -> dict:
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    unvisited = set(range(len(bm.verts)))
    components = []
    while unvisited:
        root = unvisited.pop()
        queue = [root]
        members = {root}
        while queue:
            index = queue.pop()
            for edge in bm.verts[index].link_edges:
                other = edge.other_vert(bm.verts[index]).index
                if other in unvisited:
                    unvisited.remove(other)
                    members.add(other)
                    queue.append(other)

        edges = [
            edge for edge in bm.edges
            if edge.verts[0].index in members and edge.verts[1].index in members
        ]
        faces = [
            face for face in bm.faces
            if all(vertex.index in members for vertex in face.verts)
        ]
        xyz = [obj.matrix_world @ bm.verts[index].co for index in members]
        extent = [
            max(float(point[axis]) for point in xyz)
            - min(float(point[axis]) for point in xyz)
            for axis in range(3)
        ]
        boundary_count = sum(edge.is_boundary for edge in edges)
        euler = len(members) - len(edges) + len(faces)
        planar = min(extent) <= 1e-7
        components.append({
            "vertices": len(members),
            "edges": len(edges),
            "faces": len(faces),
            "boundary_edges": boundary_count,
            "euler": euler,
            "planar": planar,
            "disk_cap": (
                planar and euler == 1 and boundary_count == len(members)
            ),
        })

    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "components": len(components),
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "disk_caps": sum(component["disk_cap"] for component in components),
        "component_vertices": sorted(
            component["vertices"] for component in components
        ),
    }
    bm.free()
    return result


def main() -> None:
    scene_hash_before = file_sha256(SCENE)
    audit = json.loads(REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE), load_ui=False)

    checks = []
    for platform in ("Front", "Rear"):
        for suffix, prefix in (("08", "DRIVE_WHEEL_RING"), ("09", "WHEEL_HUB_RING")):
            legacy_name = f"{platform}_Compact_v2_Base_{suffix}"
            replacement_name = f"{prefix} | {platform} | 8"
            legacy = bpy.data.objects[legacy_name]
            replacement = bpy.data.objects[replacement_name]
            source_topology = independently_measure(legacy)
            replacement_topology = independently_measure(replacement)
            source_bounds = bounds(legacy)
            replacement_bounds = bounds(replacement)
            delta = max(
                abs(source_bounds[side][axis] - replacement_bounds[side][axis])
                for side in range(2) for axis in range(3)
            )

            checks.append({
                "legacy_object": legacy_name,
                "reference_collection_present": REFERENCE_COLLECTION in [
                    collection.name for collection in legacy.users_collection
                ],
                "superseded_flag": bool(
                    legacy.get("superseded_by_study_variant", False)
                ),
                "hidden_render_and_viewport": bool(
                    legacy.hide_render and legacy.hide_get() and not legacy.visible_get()
                ),
                "legacy_topology": source_topology,
                "replacement_object": replacement_name,
                "replacement_is_closed_manifold": (
                    replacement_topology["components"] == 1
                    and replacement_topology["nonmanifold_edges"] == 0
                    and replacement_topology["boundary_edges"] == 0
                ),
                "replacement_topology": replacement_topology,
                "replacement_bore_mm": float(replacement["bore_diameter_mm"]),
                "replacement_outer_diameter_mm": float(replacement["outer_diameter_mm"]),
                "aabb_delta_m": delta,
                "aabb_matches_within_1e_7_m": delta <= 1e-7,
                "two_disk_caps_confirmed": source_topology["disk_caps"] == 2,
            })

    prior_checks = audit["records"]
    prior_positive = all(
        item["prior_boolean_classification"] == "POSITIVE_VOLUME_INTERSECTION"
        for item in prior_checks
    )
    all_ok = (
        scene_hash_before == audit["source_scene_sha256_before"]
        and len(checks) == 4
        and all(check["reference_collection_present"] for check in checks)
        and all(check["superseded_flag"] for check in checks)
        and all(check["hidden_render_and_viewport"] for check in checks)
        and all(
            check["legacy_topology"]["components"] == 3
            and check["legacy_topology"]["nonmanifold_edges"] == 160
            and check["legacy_topology"]["boundary_edges"] == 160
            and check["legacy_topology"]["component_vertices"] == [40, 40, 80]
            for check in checks
        )
        and all(check["two_disk_caps_confirmed"] for check in checks)
        and all(check["replacement_is_closed_manifold"] for check in checks)
        and all(check["aabb_matches_within_1e_7_m"] for check in checks)
        and all(check["replacement_bore_mm"] > 0 for check in checks)
        and prior_positive
    )
    scene_hash_after = file_sha256(SCENE)
    all_ok = all_ok and scene_hash_before == scene_hash_after

    validation = {
        "schema_version": 1,
        "status": (
            "INDEPENDENT_REOPEN_VALIDATION_PASSED"
            if all_ok else "INDEPENDENT_REOPEN_VALIDATION_FAILED"
        ),
        "source_scene_sha256_before": scene_hash_before,
        "source_scene_sha256_after": scene_hash_after,
        "source_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_scene_saved": False,
        "legacy_objects_reopened": len(checks),
        "reference_and_superseded_flags_confirmed": sum(
            check["reference_collection_present"] and check["superseded_flag"]
            for check in checks
        ),
        "two_open_disk_caps_confirmed": sum(
            check["two_disk_caps_confirmed"] for check in checks
        ),
        "closed_study_replacements_confirmed": sum(
            check["replacement_is_closed_manifold"] for check in checks
        ),
        "matching_aabb_pairs_confirmed": sum(
            check["aabb_matches_within_1e_7_m"] for check in checks
        ),
        "prior_positive_boolean_baselines_confirmed": sum(
            item["prior_boolean_classification"] == "POSITIVE_VOLUME_INTERSECTION"
            for item in prior_checks
        ),
        "checks": checks,
        "decision": {
            "legacy_proxy_collision_authority": False,
            "current_study_ring_manufacturing_authority": False,
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
        },
    }
    OUTPUT.write_text(
        json.dumps(validation, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": validation["status"],
        "legacy_objects_reopened": validation["legacy_objects_reopened"],
        "two_open_disk_caps_confirmed": validation["two_open_disk_caps_confirmed"],
        "closed_study_replacements_confirmed": validation["closed_study_replacements_confirmed"],
        "matching_aabb_pairs_confirmed": validation["matching_aabb_pairs_confirmed"],
        "source_scene_unchanged": validation["source_scene_unchanged"],
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2))
    if not all_ok:
        raise RuntimeError("Independent validation did not pass")


if __name__ == "__main__":
    main()
