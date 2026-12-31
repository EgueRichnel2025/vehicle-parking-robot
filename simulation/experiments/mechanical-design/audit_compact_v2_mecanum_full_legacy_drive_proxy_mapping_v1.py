#!/usr/bin/env python3
"""Read-only map of all 40 superseded drive references to eight study corners."""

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
OUTPUT = ROOT / (
    "simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1.json"
)
LEGACY_COLLECTION = (
    "90 | Original solid wheel, hub and short axle proxies | hidden reference"
)
ROBOTS = ("Front", "Rear")
CORNER_INDICES = (8, 13, 18, 23)
PARTS = (
    ("wheel", 0, "DRIVE_WHEEL_RING"),
    ("hub", 1, "WHEEL_HUB_RING"),
    ("gearbox", 2, "GEARBOX_ENVELOPE"),
    ("controller", 3, "CONTROLLER_ENVELOPE"),
    ("axle", 4, "CONTINUOUS_OUTPUT_SHAFT"),
)
AABB_TOLERANCE_MM = 0.001
CENTER_TOLERANCE_MM = 0.001
MINIMUM_CONTROLLER_SHAFT_GAP_MM = 14.9


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def world_bounds_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    low = [min(float(point[i]) for point in points) * 1000.0 for i in range(3)]
    high = [max(float(point[i]) for point in points) * 1000.0 for i in range(3)]
    return {"minimum": low, "maximum": high}


def dimensions_mm(bounds: dict) -> list[float]:
    return [
        bounds["maximum"][i] - bounds["minimum"][i]
        for i in range(3)
    ]


def center_mm(bounds: dict) -> list[float]:
    return [
        (bounds["maximum"][i] + bounds["minimum"][i]) / 2.0
        for i in range(3)
    ]


def max_bounds_delta_mm(left: dict, right: dict) -> float:
    return max(
        abs(left[side][axis] - right[side][axis])
        for side in ("minimum", "maximum")
        for axis in range(3)
    )


def mesh_fingerprint(obj: bpy.types.Object) -> str:
    """Hash mesh-local vertices and polygon loops, independent of object pose."""
    mesh = obj.data
    digest = hashlib.sha256()
    for vertex in mesh.vertices:
        for coordinate in vertex.co:
            digest.update(f"{float(coordinate):.9f},".encode("ascii"))
    digest.update(b"|")
    for polygon in mesh.polygons:
        digest.update(",".join(str(index) for index in polygon.vertices).encode("ascii"))
        digest.update(b";")
    return digest.hexdigest()


def topology(obj: bpy.types.Object) -> dict:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    unvisited = set(range(len(bm.verts)))
    components = []
    while unvisited:
        seed = unvisited.pop()
        stack = [seed]
        members = {seed}
        while stack:
            index = stack.pop()
            for edge in bm.verts[index].link_edges:
                other = edge.other_vert(bm.verts[index]).index
                if other in unvisited:
                    unvisited.remove(other)
                    members.add(other)
                    stack.append(other)
        components.append(len(members))

    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "connected_components": len(components),
        "component_vertex_counts": sorted(components, reverse=True),
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "wire_edges": sum(edge.is_wire for edge in bm.edges),
        "closed_manifold": (
            all(edge.is_manifold for edge in bm.edges)
            and all(not edge.is_boundary for edge in bm.edges)
            and all(not edge.is_wire for edge in bm.edges)
        ),
    }
    bm.free()
    return result


def is_close_vector(left: list[float], right: list[float], tolerance: float) -> bool:
    return all(abs(left[i] - right[i]) <= tolerance for i in range(3))


def main() -> None:
    source_hash_before = sha256_file(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE), load_ui=False)
    collection = bpy.data.collections.get(LEGACY_COLLECTION)
    if collection is None:
        raise RuntimeError(f"Missing legacy reference collection: {LEGACY_COLLECTION}")

    records = []
    corner_records = []
    failures = []

    for robot in ROBOTS:
        for corner in CORNER_INDICES:
            wheel_legacy = bpy.data.objects.get(
                f"{robot}_Compact_v2_Base_{corner:02d}"
            )
            hub_legacy = bpy.data.objects.get(
                f"{robot}_Compact_v2_Base_{corner + 1:02d}"
            )
            if wheel_legacy is None or hub_legacy is None:
                raise RuntimeError(f"Missing wheel/hub legacy object {robot}/{corner}")

            hub_center = center_mm(world_bounds_mm(hub_legacy))
            side_sign = 1 if hub_center[1] > 0 else -1
            root_name = f"DRIVE_CORNER_ROOT | {robot} | {corner}"
            root = bpy.data.objects.get(root_name)
            if root is None:
                raise RuntimeError(f"Missing candidate root {root_name}")

            pair_rows = []
            for part, offset, prefix in PARTS:
                legacy_name = f"{robot}_Compact_v2_Base_{corner + offset:02d}"
                legacy = bpy.data.objects.get(legacy_name)
                if legacy is None:
                    raise RuntimeError(f"Missing legacy object {legacy_name}")
                if legacy.name not in collection.objects:
                    raise RuntimeError(f"{legacy_name} is not in the hidden reference collection")

                if part == "controller":
                    candidate_name = (
                        f"{prefix} | {robot} | {corner} | shifted_inboard_24mm"
                    )
                else:
                    candidate_name = f"{prefix} | {robot} | {corner}"
                candidate = bpy.data.objects.get(candidate_name)
                if candidate is None:
                    raise RuntimeError(f"Missing study candidate {candidate_name}")

                old_bounds = world_bounds_mm(legacy)
                new_bounds = world_bounds_mm(candidate)
                old_dims = dimensions_mm(old_bounds)
                new_dims = dimensions_mm(new_bounds)
                old_center = center_mm(old_bounds)
                new_center = center_mm(new_bounds)
                center_shift = [
                    new_center[i] - old_center[i] for i in range(3)
                ]
                old_topology = topology(legacy)
                new_topology = topology(candidate)
                same_local_mesh = mesh_fingerprint(legacy) == mesh_fingerprint(candidate)
                aabb_delta = max_bounds_delta_mm(old_bounds, new_bounds)

                checks: dict[str, bool] = {
                    "legacy_marked_superseded": bool(
                        legacy.get("superseded_by_study_variant", False)
                    ),
                    "legacy_hidden_viewport": bool(legacy.hide_get()),
                    "legacy_hidden_render": bool(legacy.hide_render),
                    "candidate_belongs_to_expected_root": (
                        candidate.parent is not None
                        and candidate.parent.name == root_name
                    ),
                }

                if part in ("wheel", "hub"):
                    checks["candidate_world_aabb_matches_legacy"] = (
                        aabb_delta <= AABB_TOLERANCE_MM
                    )
                    checks["candidate_closed_manifold"] = new_topology["closed_manifold"]
                    checks["candidate_has_declared_through_bore"] = (
                        float(candidate.get("bore_diameter_mm", 0.0)) > 0.0
                    )
                elif part == "gearbox":
                    checks["candidate_envelope_aabb_matches_legacy"] = (
                        aabb_delta <= AABB_TOLERANCE_MM
                    )
                    checks["candidate_retains_same_proxy_mesh"] = same_local_mesh
                    checks["candidate_role_is_generic_envelope"] = (
                        candidate.get("topology_role")
                        == "GENERIC_GEARBOX_ENVELOPE_REFERENCE"
                    )
                    checks["candidate_explicitly_not_physical"] = (
                        candidate.get("physical_component") is False
                    )
                elif part == "controller":
                    expected_shift = [0.0, -side_sign * 24.0, 0.0]
                    checks["candidate_retains_same_proxy_mesh"] = same_local_mesh
                    checks["candidate_dimensions_match_legacy"] = is_close_vector(
                        old_dims, new_dims, CENTER_TOLERANCE_MM
                    )
                    checks["candidate_shifted_24mm_inboard"] = is_close_vector(
                        center_shift, expected_shift, CENTER_TOLERANCE_MM
                    )
                    checks["candidate_role_is_generic_envelope"] = (
                        candidate.get("topology_role")
                        == "GENERIC_CONTROLLER_ENVELOPE_REFERENCE"
                    )
                elif part == "axle":
                    checks["candidate_diameter_matches_legacy"] = (
                        abs(old_dims[0] - new_dims[0]) <= CENTER_TOLERANCE_MM
                        and abs(old_dims[2] - new_dims[2]) <= CENTER_TOLERANCE_MM
                    )
                    checks["candidate_axially_contains_legacy_proxy"] = (
                        new_bounds["minimum"][1]
                        <= old_bounds["minimum"][1] + CENTER_TOLERANCE_MM
                        and new_bounds["maximum"][1]
                        >= old_bounds["maximum"][1] - CENTER_TOLERANCE_MM
                    )
                    checks["candidate_is_closed_manifold"] = new_topology["closed_manifold"]
                    checks["candidate_length_about_98mm"] = (
                        abs(new_dims[1] - 98.0) <= CENTER_TOLERANCE_MM
                    )
                    checks["candidate_retention_still_undefined"] = (
                        candidate.get("axial_retention_defined") is False
                    )

                if not all(checks.values()):
                    failures.append({
                        "legacy": legacy_name,
                        "candidate": candidate_name,
                        "failed_checks": [key for key, value in checks.items() if not value],
                    })

                row = {
                    "part": part,
                    "legacy_object": legacy_name,
                    "candidate_object": candidate_name,
                    "legacy_dimensions_mm": old_dims,
                    "candidate_dimensions_mm": new_dims,
                    "legacy_center_mm": old_center,
                    "candidate_center_mm": new_center,
                    "candidate_center_shift_mm": center_shift,
                    "maximum_aabb_difference_mm": aabb_delta,
                    "legacy_topology": old_topology,
                    "candidate_topology": new_topology,
                    "legacy_reference_state": {
                        "superseded_by_study_variant": checks["legacy_marked_superseded"],
                        "hidden_viewport": checks["legacy_hidden_viewport"],
                        "hidden_render": checks["legacy_hidden_render"],
                        "collection": LEGACY_COLLECTION,
                    },
                    "candidate_state": {
                        "topology_role": str(candidate.get("topology_role", "")),
                        "study_status": str(candidate.get("study_status", "")),
                        "physical_component": bool(candidate.get("physical_component", False)),
                        "dimensioned_for_fabrication": bool(
                            candidate.get("dimensioned_for_fabrication", False)
                        ),
                        "structural_release": bool(candidate.get("structural_release", False)),
                        "manufacturing_release_authorized": bool(
                            candidate.get("manufacturing_release_authorized", False)
                        ),
                        "superseded_flag_present_on_candidate": bool(
                            candidate.get("superseded_by_study_variant", False)
                        ),
                        "superseded_flag_note": (
                            "Inherited by duplicate_reference() after the original object "
                            "was tagged; do not use this flag alone to identify active study "
                            "objects. Root membership and topology_role identify the study copy."
                            if candidate.get("superseded_by_study_variant", False)
                            else None
                        ),
                    },
                    "checks": checks,
                }
                pair_rows.append(row)
                records.append(row)

            shaft = bpy.data.objects[
                f"CONTINUOUS_OUTPUT_SHAFT | {robot} | {corner}"
            ]
            controller = bpy.data.objects[
                f"CONTROLLER_ENVELOPE | {robot} | {corner} | shifted_inboard_24mm"
            ]
            shaft_bounds = world_bounds_mm(shaft)
            controller_bounds = world_bounds_mm(controller)
            # The shaft and controller are separated along the axle's world Y axis.
            if side_sign > 0:
                gap = shaft_bounds["minimum"][1] - controller_bounds["maximum"][1]
            else:
                gap = controller_bounds["minimum"][1] - shaft_bounds["maximum"][1]
            corner_records.append({
                "robot": robot,
                "corner_index": corner,
                "side_sign": side_sign,
                "legacy_object_names": [row["legacy_object"] for row in pair_rows],
                "candidate_object_names": [row["candidate_object"] for row in pair_rows],
                "controller_shaft_aabb_gap_mm": gap,
                "controller_shaft_gap_screen_passes": (
                    gap >= MINIMUM_CONTROLLER_SHAFT_GAP_MM
                ),
            })
            if gap < MINIMUM_CONTROLLER_SHAFT_GAP_MM:
                failures.append({
                    "corner": f"{robot}/{corner}",
                    "failed_checks": ["controller_shaft_aabb_gap"],
                    "gap_mm": gap,
                })

    source_hash_after = sha256_file(SCENE)
    source_unchanged = source_hash_before == source_hash_after
    if not source_unchanged:
        failures.append({"failed_checks": ["source_scene_unchanged"]})

    counts = {
        part: sum(row["part"] == part for row in records)
        for part, _, _ in PARTS
    }
    old_open = sum(not row["legacy_topology"]["closed_manifold"] for row in records)
    new_closed = sum(row["candidate_topology"]["closed_manifold"] for row in records)
    new_open = len(records) - new_closed
    all_checks_pass = not failures and len(records) == 40 and len(corner_records) == 8

    report = {
        "schema_version": 1,
        "status": (
            "ALL_40_LEGACY_DRIVE_REFERENCES_MAPPED_TO_8_STUDY_CORNERS"
            if all_checks_pass
            else "LEGACY_DRIVE_REFERENCE_MAPPING_INCOMPLETE"
        ),
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "source_scene_unchanged": source_unchanged,
        "source_scene_saved": False,
        "legacy_collection": LEGACY_COLLECTION,
        "tolerances": {
            "aabb_and_center_comparison_mm": AABB_TOLERANCE_MM,
            "purpose": "numeric correspondence threshold, not a fit or manufacturing tolerance",
            "controller_shaft_aabb_gap_screen_mm": MINIMUM_CONTROLLER_SHAFT_GAP_MM,
            "purpose_gap": "repeat of the existing nominal AABB packaging screen, not a safety clearance requirement",
        },
        "summary": {
            "legacy_objects": len(records),
            "study_corners": len(corner_records),
            "legacy_parts_per_corner": 5,
            "mapped_by_part": counts,
            "legacy_objects_marked_superseded": sum(
                row["legacy_reference_state"]["superseded_by_study_variant"]
                for row in records
            ),
            "legacy_objects_hidden_in_viewport_and_render": sum(
                row["legacy_reference_state"]["hidden_viewport"]
                and row["legacy_reference_state"]["hidden_render"]
                for row in records
            ),
            "legacy_open_nonmanifold_objects": old_open,
            "candidate_closed_manifold_objects": new_closed,
            "candidate_open_envelope_objects": new_open,
            "candidate_open_envelope_count_by_role": {
                "generic_gearbox": sum(
                    row["part"] == "gearbox"
                    and not row["candidate_topology"]["closed_manifold"]
                    for row in records
                ),
                "generic_controller": sum(
                    row["part"] == "controller"
                    and not row["candidate_topology"]["closed_manifold"]
                    for row in records
                ),
            },
            "controller_shaft_gap_checks": len(corner_records),
            "minimum_controller_shaft_aabb_gap_mm": min(
                row["controller_shaft_aabb_gap_mm"] for row in corner_records
            ),
            "maximum_controller_shaft_aabb_gap_mm": max(
                row["controller_shaft_aabb_gap_mm"] for row in corner_records
            ),
            "passed_pair_checks": sum(all(row["checks"].values()) for row in records),
            "failed_pair_checks": len(failures),
        },
        "decisions": {
            "all_40_original_objects_are_superseded_references": all(
                row["legacy_reference_state"]["superseded_by_study_variant"]
                and row["legacy_reference_state"]["hidden_viewport"]
                and row["legacy_reference_state"]["hidden_render"]
                for row in records
            ),
            "wheel_and_hub_have_annular_closed_study_variants": all(
                row["candidate_topology"]["closed_manifold"]
                for row in records if row["part"] in ("wheel", "hub")
            ),
            "continuous_shafts_replace_short_open_axle_proxies": all(
                row["candidate_topology"]["closed_manifold"]
                for row in records if row["part"] == "axle"
            ),
            "gearbox_and_controller_remain_open_generic_envelopes": all(
                not row["candidate_topology"]["closed_manifold"]
                for row in records if row["part"] in ("gearbox", "controller")
            ),
            "physical_source_authority": "NOT_ESTABLISHED_BY_THIS_REFERENCE_STUDY",
            "manufacturing_or_structural_release": False,
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
        },
        "corners": corner_records,
        "records": records,
        "failures": failures,
        "limits": [
            "All study replacements are packaging proxies; they are not OEM-derived or manufacturing-authorized parts.",
            "The generic gearbox and controller envelope meshes are six disconnected planar faces, not closed physical casings.",
            "The source platform scene is a presentation/CAD proxy, not traceable supplier geometry or measured physical metrology.",
            "The 0.2 mm diametral bore clearances and 24 mm controller shift remain scenario values, not tolerances or validated placement limits.",
            "Controller/shaft AABB separation does not assess connectors, wiring, cooling, fastener access or service routing.",
            "No bearing selection, fits, axial retention, torque coupling, material, strength, fatigue, FEA, physical assembly or loaded operation is validated.",
        ],
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "summary": report["summary"],
        "source_scene_unchanged": source_unchanged,
        "failures": failures,
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2))
    if not all_checks_pass:
        raise RuntimeError(f"Mapping audit failed: {len(failures)} issues")


if __name__ == "__main__":
    main()
