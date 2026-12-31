#!/usr/bin/env python3
"""Independent reopen validation for the complete 40-object traction-drive map."""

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
    "simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1.json"
)
OUTPUT = ROOT / (
    "simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1_validation.json"
)
COLLECTION = "90 | Original solid wheel, hub and short axle proxies | hidden reference"
ROBOTS = ("Front", "Rear")
CORNERS = (8, 13, 18, 23)
AABB_TOL_MM = 0.001
SHIFT_MM = 24.0
GAP_MIN_MM = 14.9


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def bounds(obj):
    corners = [obj.matrix_world @ Vector(point) for point in obj.bound_box]
    return (
        [min(float(point[i]) for point in corners) * 1000.0 for i in range(3)],
        [max(float(point[i]) for point in corners) * 1000.0 for i in range(3)],
    )


def center(box):
    return [(box[0][i] + box[1][i]) / 2.0 for i in range(3)]


def dimensions(box):
    return [box[1][i] - box[0][i] for i in range(3)]


def topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.edges.ensure_lookup_table()
    unvisited = set(range(len(bm.verts)))
    components = []
    while unvisited:
        seed = unvisited.pop()
        stack = [seed]
        members = {seed}
        while stack:
            current = stack.pop()
            for edge in bm.verts[current].link_edges:
                other = edge.other_vert(bm.verts[current]).index
                if other in unvisited:
                    unvisited.remove(other)
                    members.add(other)
                    stack.append(other)
        components.append(len(members))
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "components": len(components),
        "nonmanifold": sum(not edge.is_manifold for edge in bm.edges),
        "boundary": sum(edge.is_boundary for edge in bm.edges),
    }
    result["closed_manifold"] = (
        result["nonmanifold"] == 0 and result["boundary"] == 0
        and all(not edge.is_wire for edge in bm.edges)
    )
    bm.free()
    return result


def near(left, right, tolerance=AABB_TOL_MM):
    return all(abs(left[i] - right[i]) <= tolerance for i in range(3))


def main():
    scene_hash_before = digest(SCENE)
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE), load_ui=False)
    reference_collection = bpy.data.collections.get(COLLECTION)
    if reference_collection is None:
        raise RuntimeError("The hidden-reference collection is missing")

    checked = []
    for robot in ROBOTS:
        for corner in CORNERS:
            root_name = f"DRIVE_CORNER_ROOT | {robot} | {corner}"
            root = bpy.data.objects.get(root_name)
            if root is None:
                raise RuntimeError(f"Missing root {root_name}")

            pair_specs = (
                (0, "DRIVE_WHEEL_RING", "wheel"),
                (1, "WHEEL_HUB_RING", "hub"),
                (2, "GEARBOX_ENVELOPE", "gearbox"),
                (3, "CONTROLLER_ENVELOPE", "controller"),
                (4, "CONTINUOUS_OUTPUT_SHAFT", "axle"),
            )
            pair_checks = {}
            for offset, candidate_prefix, role in pair_specs:
                legacy_name = f"{robot}_Compact_v2_Base_{corner + offset:02d}"
                if role == "controller":
                    candidate_name = (
                        f"{candidate_prefix} | {robot} | {corner} | shifted_inboard_24mm"
                    )
                else:
                    candidate_name = f"{candidate_prefix} | {robot} | {corner}"

                legacy = bpy.data.objects.get(legacy_name)
                candidate = bpy.data.objects.get(candidate_name)
                if legacy is None or candidate is None:
                    raise RuntimeError(f"Missing mapping {legacy_name} -> {candidate_name}")
                if legacy.name not in reference_collection.objects:
                    raise RuntimeError(f"{legacy_name} is outside the reference collection")

                old_box = bounds(legacy)
                new_box = bounds(candidate)
                old_center = center(old_box)
                new_center = center(new_box)
                old_dims = dimensions(old_box)
                new_dims = dimensions(new_box)
                shift = [new_center[i] - old_center[i] for i in range(3)]
                new_topology = topology(candidate)

                common = (
                    bool(legacy.get("superseded_by_study_variant", False))
                    and legacy.hide_get()
                    and legacy.hide_render
                    and candidate.parent is not None
                    and candidate.parent.name == root_name
                )
                role_ok = False

                if role in ("wheel", "hub"):
                    aabb_match = max(
                        abs(old_box[side][axis] - new_box[side][axis])
                        for side in (0, 1) for axis in range(3)
                    ) <= AABB_TOL_MM
                    bore_ok = float(candidate.get("bore_diameter_mm", 0.0)) > 0
                    role_ok = (
                        aabb_match and bore_ok and new_topology["closed_manifold"]
                    )
                elif role == "gearbox":
                    role_ok = (
                        max(abs(old_dims[i] - new_dims[i]) for i in range(3))
                        <= AABB_TOL_MM
                        and candidate.get("topology_role")
                        == "GENERIC_GEARBOX_ENVELOPE_REFERENCE"
                        and not new_topology["closed_manifold"]
                        and candidate.get("physical_component") is False
                    )
                elif role == "controller":
                    hub = bpy.data.objects[f"WHEEL_HUB_RING | {robot} | {corner}"]
                    side = 1 if center(bounds(hub))[1] > 0 else -1
                    expected_shift = [0.0, -side * SHIFT_MM, 0.0]
                    role_ok = (
                        near(old_dims, new_dims)
                        and near(shift, expected_shift)
                        and candidate.get("topology_role")
                        == "GENERIC_CONTROLLER_ENVELOPE_REFERENCE"
                        and not new_topology["closed_manifold"]
                    )
                elif role == "axle":
                    contains_old = (
                        new_box[0][1] <= old_box[0][1] + AABB_TOL_MM
                        and new_box[1][1] >= old_box[1][1] - AABB_TOL_MM
                    )
                    role_ok = (
                        abs(new_dims[1] - 98.0) <= AABB_TOL_MM
                        and abs(new_dims[0] - old_dims[0]) <= AABB_TOL_MM
                        and abs(new_dims[2] - old_dims[2]) <= AABB_TOL_MM
                        and contains_old
                        and new_topology["closed_manifold"]
                        and candidate.get("axial_retention_defined") is False
                    )

                pair_checks[role] = bool(common and role_ok)
                checked.append({
                    "legacy": legacy_name,
                    "candidate": candidate_name,
                    "role": role,
                    "common_reference_checks_passed": bool(common),
                    "role_checks_passed": bool(role_ok),
                    "candidate_topology": new_topology,
                    "candidate_dimensions_mm": new_dims,
                    "center_shift_mm": shift,
                    "candidate_superseded_flag_inherited": bool(
                        candidate.get("superseded_by_study_variant", False)
                    ),
                })

            shaft = bpy.data.objects[
                f"CONTINUOUS_OUTPUT_SHAFT | {robot} | {corner}"
            ]
            controller = bpy.data.objects[
                f"CONTROLLER_ENVELOPE | {robot} | {corner} | shifted_inboard_24mm"
            ]
            shaft_box = bounds(shaft)
            controller_box = bounds(controller)
            hub = bpy.data.objects[f"WHEEL_HUB_RING | {robot} | {corner}"]
            side = 1 if center(bounds(hub))[1] > 0 else -1
            gap = (
                shaft_box[0][1] - controller_box[1][1]
                if side > 0
                else controller_box[0][1] - shaft_box[1][1]
            )
            pair_checks["controller_shaft_gap"] = gap >= GAP_MIN_MM
            checked.append({
                "corner": f"{robot}/{corner}",
                "controller_shaft_gap_mm": gap,
                "controller_shaft_gap_passed": pair_checks["controller_shaft_gap"],
            })
            if not all(pair_checks.values()):
                raise RuntimeError(
                    f"Independent validation failed for {robot}/{corner}: {pair_checks}"
                )

    scene_hash_after = digest(SCENE)
    unchanged = scene_hash_before == scene_hash_after
    if not unchanged:
        raise RuntimeError("Source scene changed during independent validation")

    pair_items = [item for item in checked if "role" in item]
    gap_items = [item for item in checked if "controller_shaft_gap_mm" in item]
    summary = {
        "legacy_candidate_pairs_checked": len(pair_items),
        "corners_checked": len(gap_items),
        "reference_objects_hidden_and_superseded": sum(
            item["common_reference_checks_passed"] for item in pair_items
        ),
        "closed_annular_wheels_hubs_and_shafts": sum(
            item["role"] in ("wheel", "hub", "axle")
            and item["candidate_topology"]["closed_manifold"]
            for item in pair_items
        ),
        "open_generic_gearbox_controller_envelopes": sum(
            item["role"] in ("gearbox", "controller")
            and not item["candidate_topology"]["closed_manifold"]
            for item in pair_items
        ),
        "controller_shaft_gap_checks": len(gap_items),
        "minimum_controller_shaft_gap_mm": min(
            item["controller_shaft_gap_mm"] for item in gap_items
        ),
        "source_scene_unchanged": unchanged,
    }
    if summary["legacy_candidate_pairs_checked"] != 40:
        raise RuntimeError("Expected 40 legacy/candidate pairs")
    if summary["reference_objects_hidden_and_superseded"] != 40:
        raise RuntimeError("Not all 40 legacy references passed common checks")
    if summary["closed_annular_wheels_hubs_and_shafts"] != 24:
        raise RuntimeError("Expected 24 closed wheel/hub/shaft candidates")
    if summary["open_generic_gearbox_controller_envelopes"] != 16:
        raise RuntimeError("Expected 16 open gearbox/controller envelope copies")

    validation = {
        "schema_version": 1,
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED",
        "source_scene_sha256_before": scene_hash_before,
        "source_scene_sha256_after": scene_hash_after,
        "source_scene_unchanged": unchanged,
        "source_scene_saved": False,
        "summary": summary,
        "checks": checked,
        "decisions": {
            "all_40_legacy_objects_remain_reference_only": True,
            "candidate_envelopes_are_not_physical_parts": True,
            "physical_source_authority": "NOT_ESTABLISHED",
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
        "summary": summary,
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
