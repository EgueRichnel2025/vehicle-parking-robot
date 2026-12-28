#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Ray-sample the full-depth candidate fastener corridors beyond each Mecanum side plate."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_fastener_internal_corridor_ray_screen_v1.json"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
CARTRIDGE_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |"
ROLLER_PREFIX = "MECANUM_ROLLER |"
PIN_PREFIX = "MECANUM_ROLLER_AXLE_PIN |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
HOLE_CLEARANCE_DIAMETER_MM = 3.2
RADIAL_SCREEN_LIMIT_MM = HOLE_CLEARANCE_DIAMETER_MM / 2.0 + 0.5
RAY_SAMPLE_RADII_MM = (0.0, 0.7, 1.4, 2.1)
RAY_SAMPLE_ANGLES = 16
START_INBOARD_OFFSET_MM = 0.2
MAX_RAY_DISTANCE_M = 0.5


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def load_sites():
    rows = {}
    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["robot_end"], row["wheel_position"], row["face_side"])
            rows.setdefault(key, []).append({
                "candidate_index": int(row["candidate_index"]),
                "x_mm": float(row["x_mm"]),
                "z_mm": float(row["z_mm"]),
            })
    if len(rows) != 16 or any(len(items) != 9 for items in rows.values()):
        raise RuntimeError("Expected nine reference sites for each of 16 wheel-side interfaces")
    return rows


def bvh_tree_world(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if not bm.faces:
        bm.free()
        raise RuntimeError(f"Internal obstacle has no faces: {obj.name}")
    bm.transform(obj.matrix_world)
    tree = BVHTree.FromBMesh(bm, epsilon=0.0)
    bm.free()
    return tree


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    if len(plates) != 16 or len(caps) != 16 or len(monoblocks) != 16:
        raise RuntimeError(f"Expected 16 plates, caps and monoblocks; got {len(plates)}/{len(caps)}/{len(monoblocks)}")

    sites_by_key = load_sites()
    plate_by_key = {identity(obj): obj for obj in plates}
    cap_by_key = {identity(obj): obj for obj in caps}
    mono_by_key = {identity(obj): obj for obj in monoblocks}

    interfaces = []
    total_rays = 0
    clear_rays = 0
    hit_rows = []

    for key in sorted(sites_by_key):
        robot, wheel, side = key
        plate = plate_by_key[key]
        cap = cap_by_key[key]
        monoblock = mono_by_key[key]

        wheel_prefix = f"{robot} | {wheel} |"
        internal_obstacles = [
            obj for obj in meshes
            if (
                obj.name.startswith(STANDOFF_PREFIX) or obj.name.startswith(CARTRIDGE_PREFIX)
                or obj.name.startswith(ROLLER_PREFIX) or obj.name.startswith(PIN_PREFIX)
                or obj.name.startswith(HUB_PREFIX)
            )
            and (
                obj.name == f"{HUB_PREFIX} {robot} | {wheel}"
                or wheel_prefix in obj.name
            )
        ]
        standoffs = [obj for obj in internal_obstacles if obj.name.startswith(STANDOFF_PREFIX)]
        cartridges = [obj for obj in internal_obstacles if obj.name.startswith(CARTRIDGE_PREFIX)]
        rollers = [obj for obj in internal_obstacles if obj.name.startswith(ROLLER_PREFIX)]
        pins = [obj for obj in internal_obstacles if obj.name.startswith(PIN_PREFIX)]
        hubs = [obj for obj in internal_obstacles if obj.name.startswith(HUB_PREFIX)]
        if (len(standoffs), len(cartridges), len(rollers), len(pins), len(hubs)) != (18, 18, 9, 9, 1):
            raise RuntimeError(
                f"Unexpected internal obstacle counts for {robot}/{wheel}: "
                f"{len(standoffs)}/{len(cartridges)}/{len(rollers)}/{len(pins)}/{len(hubs)}"
            )
        obstacle_trees = [(obj, bvh_tree_world(obj)) for obj in internal_obstacles]

        plate_local_y = [float(vertex.co.y) for vertex in plate.data.vertices]
        inner_local_y = max(plate_local_y) if side == "LEFT" else min(plate_local_y)
        inward_sign = 1.0 if side == "LEFT" else -1.0
        direction = (plate.matrix_world.to_3x3() @ Vector((0.0, inward_sign, 0.0))).normalized()
        interface_row = {
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "side_plate": plate.name,
            "monoblock": monoblock.name,
            "cap": cap.name,
            "internal_obstacle_counts": {
                "standoffs": len(standoffs),
                "cartridges": len(cartridges),
                "rollers": len(rollers),
                "pins": len(pins),
                "hub_sleeves": len(hubs),
            },
            "hole_diameter_mm": HOLE_CLEARANCE_DIAMETER_MM,
            "radial_ray_sample_limit_mm": RADIAL_SCREEN_LIMIT_MM,
            "ray_samples_per_hole": len(RAY_SAMPLE_RADII_MM) * RAY_SAMPLE_ANGLES - (RAY_SAMPLE_ANGLES - 1),
            "candidate_holes": [],
        }

        for site in sites_by_key[key]:
            site_rows = []
            x_mm = site["x_mm"]
            z_mm = site["z_mm"]
            for ring_index, radius_mm in enumerate(RAY_SAMPLE_RADII_MM):
                angle_count = 1 if radius_mm == 0.0 else RAY_SAMPLE_ANGLES
                for angle_index in range(angle_count):
                    angle = 0.0 if radius_mm == 0.0 else 2.0 * math.pi * angle_index / angle_count
                    local_x = x_mm + radius_mm * math.cos(angle)
                    local_z = z_mm + radius_mm * math.sin(angle)
                    local_origin = Vector((
                        local_x / 1000.0,
                        inner_local_y + inward_sign * START_INBOARD_OFFSET_MM / 1000.0,
                        local_z / 1000.0,
                    ))
                    origin_world = plate.matrix_world @ local_origin
                    first_hit = None
                    nearest = math.inf
                    for obstacle, tree in obstacle_trees:
                        location, normal, face_index, distance = tree.ray_cast(
                            origin_world, direction, MAX_RAY_DISTANCE_M
                        )
                        if location is not None and distance is not None and distance < nearest:
                            nearest = float(distance)
                            first_hit = {
                                "obstacle": obstacle.name,
                                "distance_mm": float(distance) * 1000.0,
                                "face_index": int(face_index),
                            }
                    total_rays += 1
                    clear = first_hit is None
                    clear_rays += int(clear)
                    if not clear:
                        hit_rows.append({
                            "interface": f"{robot}/{wheel}/{side}",
                            "candidate_index": site["candidate_index"],
                            "sample_radius_mm": radius_mm,
                            "sample_angle_deg": math.degrees(angle),
                            **first_hit,
                        })
                    site_rows.append({
                        "sample_radius_mm": radius_mm,
                        "sample_angle_deg": math.degrees(angle),
                        "clear": clear,
                        "first_hit": first_hit,
                    })
            interface_row["candidate_holes"].append({
                "candidate_index": site["candidate_index"],
                "centre_x_mm": x_mm,
                "centre_z_mm": z_mm,
                "ray_samples": site_rows,
                "all_samples_clear": all(row["clear"] for row in site_rows),
            })
        interface_row["all_candidate_samples_clear"] = all(
            hole["all_samples_clear"] for hole in interface_row["candidate_holes"]
        )
        interfaces.append(interface_row)

    status = "INTERNAL_FASTENER_CORRIDOR_RAY_SCREEN_PASSED_GEOMETRY_ONLY" if total_rays == clear_rays else "INTERNAL_FASTENER_CORRIDOR_RAY_SCREEN_REQUIRES_REVIEW"
    report = {
        "audit": "compact_v2_mecanum_through_fastener_internal_corridor_ray_screen_v1",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "method": "world-space BVHTree ray casts from the inboard side of each side plate through the internal wheel component envelope",
        "path_scope": "internal clearance only, starting just inboard of the side plate; cap, monoblock and side-plate material bores are not cut or validated by this audit",
        "ray_sampling": {
            "hole_clearance_diameter_mm": HOLE_CLEARANCE_DIAMETER_MM,
            "radial_sample_limit_mm": RADIAL_SCREEN_LIMIT_MM,
            "sample_radii_mm": list(RAY_SAMPLE_RADII_MM),
            "samples_per_noncentral_ring": RAY_SAMPLE_ANGLES,
            "rays_per_hole": 1 + (len(RAY_SAMPLE_RADII_MM) - 1) * RAY_SAMPLE_ANGLES,
            "start_inboard_offset_mm": START_INBOARD_OFFSET_MM,
            "maximum_ray_distance_mm": MAX_RAY_DISTANCE_M * 1000.0,
        },
        "counts": {
            "interfaces": len(interfaces),
            "candidate_holes": sum(len(interface["candidate_holes"]) for interface in interfaces),
            "internal_obstacle_mesh_families_counted": 5,
            "internal_obstacle_meshes_screened": sum(sum(interface["internal_obstacle_counts"].values()) for interface in interfaces),
            "rays_total": total_rays,
            "rays_clear": clear_rays,
            "rays_with_obstacle_hits": len(hit_rows),
        },
        "minimum_ray_screen_distance_mm": MAX_RAY_DISTANCE_M * 1000.0,
        "obstacle_hits": hit_rows,
        "interfaces": interfaces,
        "interpretation": [
            "All rays start 0.2 mm inboard of the inner face of their corresponding side plate and point toward the centre of the wheel.",
            "Each hole is sampled at its centre and three radial rings (0.7, 1.4 and 2.1 mm) with 16 angular samples per ring.",
            "The outer ray ring is 2.1 mm from the centre, representing a 3.2 mm nominal hole radius plus 0.5 mm radial clearance.",
            "The audit checks projected internal obstacles using the actual saved Blender meshes and world-space ray directions; it is an independent sample-based check, not a continuous swept-cylinder proof.",
            "This audit deliberately excludes the cap, monoblock and side-plate solids from obstacle hits because their through-bores have not yet been created; those three layers still require coordinated hole geometry.",
            "No fastener family, nut, thread, preload, tool-access envelope, joint strength, structural release or manufacturing release is selected.",
        ],
        "authorizations": {
            "through_bore_geometry_created": False,
            "continuous_cylindrical_clearance_proven": False,
            "fastener_selected": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": status,
        "counts": report["counts"],
        "ray_sampling": report["ray_sampling"],
        "obstacle_hits_sample": hit_rows[:12],
    }, indent=2))
    if total_rays != clear_rays:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
