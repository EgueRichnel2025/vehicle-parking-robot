#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit outboard axial access to the existing 144 hexagonal retention-nut envelopes."""
from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_internal_hex_drive_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_retention_tool_access_v1.json"

NUT_PREFIX = "MECANUM_INBOARD_RETENTION_NUT_ENVELOPE |"
BOLT_PREFIX = "MECANUM_THROUGH_FASTENER_ENVELOPE |"
EXPECTED_NUTS = 144
EXPECTED_INTERFACES = 16
EXPECTED_SITES_PER_INTERFACE = 9

# Thin-wall sleeve proxy around a 7 mm circumscribed hex nut.
SOCKET_BORE_DIAMETER_MM = 7.2
SOCKET_OUTER_DIAMETER_MM = 9.2
SOCKET_INNER_RADIUS_MM = SOCKET_BORE_DIAMETER_MM / 2.0
SOCKET_OUTER_RADIUS_MM = SOCKET_OUTER_DIAMETER_MM / 2.0
SOCKET_WALL_MM = (SOCKET_OUTER_DIAMETER_MM - SOCKET_BORE_DIAMETER_MM) / 2.0
RADIAL_SAMPLE_RINGS_MM = (3.65, 4.10, 4.55)
ANGLES_PER_RING = 24
AXIAL_CORRIDOR_MM = 15.0
START_STANDOFF_MM = 0.1


def object_identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def build_visible_scene_tree(meshes):
    vertices = []
    polygons = []
    owners = []
    included = 0
    hidden = 0
    for obj in meshes:
        try:
            visible = obj.visible_get()
        except Exception:
            visible = not obj.hide_get()
        if not visible:
            hidden += 1
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        for polygon in obj.data.polygons:
            polygons.append(tuple(offset + index for index in polygon.vertices))
            owners.append(obj.name)
        included += 1
    if not polygons:
        raise RuntimeError("No visible scene mesh polygons found")
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False, epsilon=0.0), owners, included, hidden


def sample_socket_shell(tree, owners, nut, outward_axis, outboard_face_local_y_mm):
    local_x = [float(vertex.co.x) * 1000.0 for vertex in nut.data.vertices]
    local_z = [float(vertex.co.z) * 1000.0 for vertex in nut.data.vertices]
    centre_x_mm = (min(local_x) + max(local_x)) / 2.0
    centre_z_mm = (min(local_z) + max(local_z)) / 2.0
    local_face = Vector((centre_x_mm / 1000.0, outboard_face_local_y_mm / 1000.0, centre_z_mm / 1000.0))
    world_face = nut.matrix_world @ local_face
    basis_x = (nut.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    basis_z = (nut.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    rows = []
    for ring_radius_mm in RADIAL_SAMPLE_RINGS_MM:
        for angle_index in range(ANGLES_PER_RING):
            angle = 2.0 * math.pi * angle_index / ANGLES_PER_RING
            radial = (ring_radius_mm / 1000.0) * (
                math.cos(angle) * basis_x + math.sin(angle) * basis_z
            )
            origin = world_face + radial + outward_axis * (START_STANDOFF_MM / 1000.0)
            location, _normal, face_index, distance = tree.ray_cast(
                origin, outward_axis, AXIAL_CORRIDOR_MM / 1000.0
            )
            rows.append({
                "ring_radius_mm": ring_radius_mm,
                "angle_deg": angle_index * 360.0 / ANGLES_PER_RING,
                "hit": location is not None,
                "distance_from_nut_face_mm": (
                    float(distance) * 1000.0 + START_STANDOFF_MM
                    if location is not None else None
                ),
                "blocking_object": (
                    owners[face_index]
                    if location is not None and face_index is not None and 0 <= face_index < len(owners)
                    else None
                ),
            })
    return rows, centre_x_mm, centre_z_mm, world_face


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    nuts = [obj for obj in meshes if obj.name.startswith(NUT_PREFIX)]
    bolts = [obj for obj in meshes if obj.name.startswith(BOLT_PREFIX)]
    if len(nuts) != EXPECTED_NUTS or len(bolts) != EXPECTED_NUTS:
        raise RuntimeError(f"Unexpected retention/bolt inventory: {len(nuts)}/{len(bolts)}")

    tree, face_owners, visible_count, hidden_count = build_visible_scene_tree(meshes)
    interfaces = {}
    rows = []
    blocker_counts = Counter()
    blocker_nearest = {}
    all_samples = 0
    all_hits = 0
    outward_orientations = 0

    for nut in sorted(nuts, key=lambda obj: obj.name):
        parts = object_identity(nut)
        if len(parts) != 3:
            raise RuntimeError(f"Unexpected nut identity: {nut.name}")
        robot, wheel, side = parts
        site_index = int(nut.get("reference_candidate_index", 0))
        interface = (robot, wheel, side)
        interfaces.setdefault(interface, {"nuts": 0, "rays": 0, "hits": 0})
        interfaces[interface]["nuts"] += 1

        # The lateral vehicle side is encoded by face_side, not wheel_position.
        outboard_sign = 1.0 if side == "LEFT" else -1.0
        outward_axis = Vector((0.0, outboard_sign, 0.0))
        local_y_axis = (nut.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
        orientation_dot = float(local_y_axis.dot(outward_axis))
        if abs(orientation_dot) < 0.99:
            raise RuntimeError(f"Retention nut axis is not aligned with vehicle width: {nut.name}")
        local_y = [float(vertex.co.y) * 1000.0 for vertex in nut.data.vertices]
        outboard_face_local_y = max(local_y) if orientation_dot > 0 else min(local_y)

        samples, centre_x, centre_z, world_face = sample_socket_shell(
            tree, face_owners, nut, outward_axis, outboard_face_local_y
        )
        hits = [sample for sample in samples if sample["hit"]]
        all_samples += len(samples)
        all_hits += len(hits)
        interfaces[interface]["rays"] += len(samples)
        interfaces[interface]["hits"] += len(hits)

        for hit in hits:
            blocker = hit["blocking_object"] or "UNKNOWN"
            blocker_counts[blocker] += 1
            distance = hit["distance_from_nut_face_mm"]
            if distance is not None:
                blocker_nearest[blocker] = min(blocker_nearest.get(blocker, math.inf), distance)

        rows.append({
            "retention_envelope": nut.name,
            "interface": list(interface),
            "site_index": site_index,
            "outboard_axis_world": list(outward_axis),
            "head_or_nut_centre_x_mm": centre_x,
            "head_or_nut_centre_z_mm": centre_z,
            "nut_outer_face_world_mm": [float(value) * 1000.0 for value in world_face],
            "nut_local_outboard_face_y_mm": outboard_face_local_y,
            "nut_to_vehicle_outboard_alignment_dot": orientation_dot,
            "socket_shell_ray_samples": len(samples),
            "socket_shell_ray_hits": len(hits),
            "all_samples_clear": not hits,
            "blocking_objects": sorted({hit["blocking_object"] for hit in hits if hit["blocking_object"]}),
            "failures": hits,
        })

    if len(interfaces) != EXPECTED_INTERFACES or any(
        values["nuts"] != EXPECTED_SITES_PER_INTERFACE for values in interfaces.values()
    ):
        raise RuntimeError("Unexpected distribution of retention envelopes across interfaces")

    interface_rows = [
        {"interface": list(key), **values, "all_samples_clear": values["hits"] == 0}
        for key, values in sorted(interfaces.items())
    ]
    all_clear_interfaces = sum(row["all_samples_clear"] for row in interface_rows)
    blockers = [
        {
            "object": name,
            "ray_hits": count,
            "nearest_hit_from_nut_face_mm": blocker_nearest.get(name),
        }
        for name, count in sorted(blocker_counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    report = {
        "audit": "compact_v2_mecanum_outboard_retention_tool_access_v1",
        "status": (
            "OUTBOARD_RETENTION_SOCKET_SHELL_CORRIDORS_CLEAR_GEOMETRY_ONLY"
            if all_hits == 0 else
            "OUTBOARD_RETENTION_SOCKET_SHELL_CORRIDORS_BLOCKED_GEOMETRY_ONLY"
        ),
        "source_scene": str(SCENE.relative_to(ROOT)),
        "counts": {
            "retention_envelopes": len(nuts),
            "fastener_shank_envelopes": len(bolts),
            "interfaces": len(interfaces),
            "retention_envelopes_per_interface": EXPECTED_SITES_PER_INTERFACE,
            "visible_obstacle_meshes": visible_count,
            "hidden_meshes_skipped": hidden_count,
            "socket_shell_ray_samples": all_samples,
            "socket_shell_ray_hits": all_hits,
            "interfaces_with_clear_all_samples": all_clear_interfaces,
            "interfaces_with_any_blocked_samples": len(interface_rows) - all_clear_interfaces,
        },
        "dimensions": {
            "existing_nut_circumscribed_diameter_mm": 7.0,
            "existing_nut_across_flats_mm": 7.0 * math.cos(math.pi / 6.0),
            "existing_nut_axial_thickness_mm": 2.5,
            "hypothetical_socket_bore_diameter_mm": SOCKET_BORE_DIAMETER_MM,
            "hypothetical_socket_outer_diameter_mm": SOCKET_OUTER_DIAMETER_MM,
            "hypothetical_socket_radial_wall_mm": SOCKET_WALL_MM,
            "sampled_shell_radii_mm": list(RADIAL_SAMPLE_RINGS_MM),
            "axial_corridor_mm": AXIAL_CORRIDOR_MM,
            "starting_standoff_mm": START_STANDOFF_MM,
        },
        "method": {
            "description": "Three radial rings and24 azimuthal rays per retention site, cast outboard from the exposed nut face through a15mm axial approach corridor.",
            "rays_per_site": len(RADIAL_SAMPLE_RINGS_MM) * ANGLES_PER_RING,
            "samples_probe_socket_shell_only": True,
            "target_nut_and_shank_are_not_counted_as_obstacles_when_inside_the_socket_bore": True,
            "limitations": [
                "This is a discrete ray screen of the socket wall, not a continuous swept-solid proof.",
                "The cylindrical shell is only a thin-wall socket envelope proxy; internal hex geometry, chamfer, lead-in and manufacturing tolerances are not modeled.",
                "The test does not validate a ratchet head, hand clearance, torque reaction, access around adjacent suspension/body parts beyond the sampled sleeve, or installation sequence.",
                "No hardware standard, material, torque, preload or structural capacity is selected.",
            ],
        },
        "interfaces": interface_rows,
        "blockers": blockers,
        "retention_sites": rows,
        "authorizations": {
            "socket_standard_selected": False,
            "retention_hardware_selected": False,
            "fastener_standard_selected": False,
            "thread_defined": False,
            "material_selected": False,
            "preload_defined": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "dimensions": report["dimensions"],
        "interfaces": report["interfaces"],
        "blockers": report["blockers"],
    }, indent=2))


if __name__ == "__main__":
    main()
