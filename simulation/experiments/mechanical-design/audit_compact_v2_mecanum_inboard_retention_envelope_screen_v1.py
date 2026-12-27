#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen inboard annular washer/nut envelopes around the drilled fastener corridors."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_retention_envelope_screen_v1.json"

PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
CARTRIDGE_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |"
ROLLER_PREFIX = "MECANUM_ROLLER |"
PIN_PREFIX = "MECANUM_ROLLER_AXLE_PIN |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"

OUTER_DIAMETERS_MM = (4.0, 5.0, 5.5, 6.0, 7.0, 8.0, 10.0)
AXIAL_THICKNESSES_MM = (0.5, 0.75, 1.0, 1.5, 2.0, 2.5)
HOLE_DIAMETER_MM = 3.2
HOLE_RADIAL_CLEARANCE_MM = 0.2
MIN_SAMPLE_RADIUS_MM = HOLE_DIAMETER_MM / 2.0 + HOLE_RADIAL_CLEARANCE_MM
RADIAL_SAMPLE_STEP_MM = 0.25
ANGULAR_SAMPLES = 32
START_INBOARD_OFFSET_MM = 0.2
AXIAL_SCREEN_DEPTH_MM = 5.0
SAFETY_GAP_MM = 0.2


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def load_sites():
    sites = {}
    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["robot_end"], row["wheel_position"], row["face_side"])
            sites.setdefault(key, []).append({
                "candidate_index": int(row["candidate_index"]),
                "x_mm": float(row["x_mm"]),
                "z_mm": float(row["z_mm"]),
            })
    if len(sites) != 16 or any(len(values) != 9 for values in sites.values()):
        raise RuntimeError("Expected nine attachment centres on each of the 16 interfaces")
    return sites


def build_wheel_internal_bvh(meshes):
    world_vertices = []
    polygons = []
    family_counts = {
        "standoffs": 0,
        "cartridges": 0,
        "rollers": 0,
        "pins": 0,
        "hub_sleeves": 0,
    }
    for obj in meshes:
        if obj.name.startswith(STANDOFF_PREFIX):
            family_counts["standoffs"] += 1
        elif obj.name.startswith(CARTRIDGE_PREFIX):
            family_counts["cartridges"] += 1
        elif obj.name.startswith(ROLLER_PREFIX):
            family_counts["rollers"] += 1
        elif obj.name.startswith(PIN_PREFIX):
            family_counts["pins"] += 1
        elif obj.name.startswith(HUB_PREFIX):
            family_counts["hub_sleeves"] += 1
        else:
            continue
        offset = len(world_vertices)
        world_vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        polygons.extend(tuple(offset + index for index in polygon.vertices) for polygon in obj.data.polygons)
    expected = {
        "standoffs": 18,
        "cartridges": 18,
        "rollers": 9,
        "pins": 9,
        "hub_sleeves": 1,
    }
    if family_counts != expected:
        raise RuntimeError(f"Unexpected internal inventory: {family_counts}")
    tree = BVHTree.FromPolygons(world_vertices, polygons, all_triangles=False, epsilon=0.0)
    return tree, family_counts, len(world_vertices), len(polygons)


def radial_samples(max_radius_mm):
    samples = []
    radius = MIN_SAMPLE_RADIUS_MM
    while radius <= max_radius_mm + 1e-9:
        for angle_index in range(ANGULAR_SAMPLES):
            angle = 2.0 * math.pi * angle_index / ANGULAR_SAMPLES
            samples.append((
                radius,
                math.degrees(angle),
                radius * math.cos(angle),
                radius * math.sin(angle),
            ))
        radius += RADIAL_SAMPLE_STEP_MM
    return samples


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    if len(plates) != 16:
        raise RuntimeError(f"Expected 16 drilled side plates, got {len(plates)}")
    plate_by_key = {identity(obj): obj for obj in plates}
    sites_by_key = load_sites()

    internal_by_wheel = {}
    for robot, wheel, _side in sites_by_key:
        wheel_key = (robot, wheel)
        if wheel_key in internal_by_wheel:
            continue
        wheel_prefix = f"{robot} | {wheel} |"
        internal_meshes = [
            obj for obj in meshes
            if (
                (obj.name.startswith(STANDOFF_PREFIX)
                 or obj.name.startswith(CARTRIDGE_PREFIX)
                 or obj.name.startswith(ROLLER_PREFIX)
                 or obj.name.startswith(PIN_PREFIX))
                and wheel_prefix in obj.name
            ) or obj.name == f"{HUB_PREFIX} {robot} | {wheel}"
        ]
        tree, counts, vertex_count, polygon_count = build_wheel_internal_bvh(internal_meshes)
        internal_by_wheel[wheel_key] = {
            "tree": tree,
            "counts": counts,
            "mesh_count": len(internal_meshes),
            "vertex_count": vertex_count,
            "polygon_count": polygon_count,
        }

    interfaces = []
    aggregate = {
        (diameter, thickness): {
            "candidate_sites_checked": 0,
            "candidate_sites_with_clear_envelope": 0,
            "interfaces_with_all_nine_clear": 0,
            "minimum_first_obstacle_distance_mm": None,
            "maximum_first_obstacle_distance_mm": None,
        }
        for diameter in OUTER_DIAMETERS_MM
        for thickness in AXIAL_THICKNESSES_MM
    }
    total_ray_samples = 0

    for key in sorted(sites_by_key):
        robot, wheel, side = key
        plate = plate_by_key[key]
        sites = sites_by_key[key]
        wheel_data = internal_by_wheel[(robot, wheel)]
        tree = wheel_data["tree"]
        local_y_values = [float(vertex.co.y) for vertex in plate.data.vertices]
        inner_face_y = max(local_y_values) if side == "LEFT" else min(local_y_values)
        inward_sign = 1.0 if side == "LEFT" else -1.0
        direction = (plate.matrix_world.to_3x3() @ Vector((0.0, inward_sign, 0.0))).normalized()

        interface = {
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "side_plate": plate.name,
            "internal_obstacle_inventory": wheel_data["counts"],
            "internal_obstacle_mesh_count": wheel_data["mesh_count"],
            "internal_obstacle_vertices": wheel_data["vertex_count"],
            "internal_obstacle_polygons": wheel_data["polygon_count"],
            "side_plate_inner_face_local_y_mm": inner_face_y * 1000.0,
            "sampling": {
                "inner_annulus_radius_mm": MIN_SAMPLE_RADIUS_MM,
                "maximum_annulus_radius_mm": max(OUTER_DIAMETERS_MM) / 2.0,
                "radial_step_mm": RADIAL_SAMPLE_STEP_MM,
                "angles_per_radial_ring": ANGULAR_SAMPLES,
                "axial_screen_depth_mm": AXIAL_SCREEN_DEPTH_MM,
            },
            "candidate_sites": [],
        }
        site_clearance_by_diameter = {diameter: [] for diameter in OUTER_DIAMETERS_MM}

        for site in sites:
            maximum_radius = max(OUTER_DIAMETERS_MM) / 2.0
            samples = radial_samples(maximum_radius)
            clearance_samples = []
            for radius_mm, angle_deg, dx_mm, dz_mm in samples:
                local_origin = Vector((
                    (site["x_mm"] + dx_mm) / 1000.0,
                    inner_face_y + inward_sign * START_INBOARD_OFFSET_MM / 1000.0,
                    (site["z_mm"] + dz_mm) / 1000.0,
                ))
                origin_world = plate.matrix_world @ local_origin
                hit_location, _normal, face_index, distance = tree.ray_cast(
                    origin_world, direction, AXIAL_SCREEN_DEPTH_MM / 1000.0
                )
                distance_mm = float(distance) * 1000.0 if hit_location is not None and distance is not None else AXIAL_SCREEN_DEPTH_MM
                total_ray_samples += 1
                clearance_samples.append({
                    "radius_from_axis_mm": radius_mm,
                    "angle_deg": angle_deg,
                    "first_obstacle_distance_mm": distance_mm,
                    "hit_face_index": int(face_index) if hit_location is not None else None,
                })

            per_diameter = []
            for diameter in OUTER_DIAMETERS_MM:
                outer_radius = diameter / 2.0
                relevant = [row for row in clearance_samples if row["radius_from_axis_mm"] <= outer_radius - 0.05 + 1e-9]
                if not relevant:
                    raise RuntimeError(f"No annular samples for diameter {diameter}")
                minimum_clearance = min(row["first_obstacle_distance_mm"] for row in relevant)
                site_clearance_by_diameter[diameter].append(minimum_clearance)
                per_diameter.append({
                    "illustrative_outer_envelope_diameter_mm": diameter,
                    "annular_sample_count": len(relevant),
                    "minimum_first_obstacle_distance_mm": minimum_clearance,
                    "maximum_first_obstacle_distance_mm": max(row["first_obstacle_distance_mm"] for row in relevant),
                    "minimum_clearance_sample": min(relevant, key=lambda row: row["first_obstacle_distance_mm"]),
                })

            interface["candidate_sites"].append({
                "candidate_index": site["candidate_index"],
                "centre_x_mm": site["x_mm"],
                "centre_z_mm": site["z_mm"],
                "per_diameter_screen": per_diameter,
            })

        for diameter in OUTER_DIAMETERS_MM:
            site_minima = site_clearance_by_diameter[diameter]
            for thickness in AXIAL_THICKNESSES_MM:
                fitted = sum(1 for clearance in site_minima if clearance >= thickness + SAFETY_GAP_MM)
                row = aggregate[(diameter, thickness)]
                row["candidate_sites_checked"] += len(sites)
                row["candidate_sites_with_clear_envelope"] += fitted
                if fitted == len(sites):
                    row["interfaces_with_all_nine_clear"] += 1
                minimum = min(site_minima)
                maximum = max(site_minima)
                current_min = row["minimum_first_obstacle_distance_mm"]
                current_max = row["maximum_first_obstacle_distance_mm"]
                row["minimum_first_obstacle_distance_mm"] = minimum if current_min is None else min(current_min, minimum)
                row["maximum_first_obstacle_distance_mm"] = maximum if current_max is None else max(current_max, maximum)
        interfaces.append(interface)

    aggregate_rows = []
    for (diameter, thickness), values in sorted(aggregate.items()):
        aggregate_rows.append({
            "illustrative_outer_envelope_diameter_mm": diameter,
            "illustrative_axial_thickness_mm": thickness,
            "required_free_axial_depth_including_safety_gap_mm": thickness + SAFETY_GAP_MM,
            **values,
        })

    report = {
        "audit": "compact_v2_mecanum_inboard_retention_envelope_screen_v1",
        "status": "INBOARD_RETENTION_ENVELOPE_GEOMETRY_SCREEN_COMPLETED_NO_HARDWARE_SELECTED",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "method": "combined world-space BVHTree per wheel, sampled radial annular rays from the inboard side of the side plate",
        "envelope_definition": {
            "shape": "conservative annular circular envelope around each 3.2 mm clearance passage",
            "inner_radius_mm": MIN_SAMPLE_RADIUS_MM,
            "radial_sample_step_mm": RADIAL_SAMPLE_STEP_MM,
            "angular_samples_per_ring": ANGULAR_SAMPLES,
            "outer_diameters_mm": list(OUTER_DIAMETERS_MM),
            "axial_thicknesses_mm": list(AXIAL_THICKNESSES_MM),
            "safety_gap_mm": SAFETY_GAP_MM,
            "maximum_ray_depth_mm": AXIAL_SCREEN_DEPTH_MM,
        },
        "counts": {
            "interfaces": len(interfaces),
            "candidate_sites": sum(len(interface["candidate_sites"]) for interface in interfaces),
            "wheel_internal_bvhs": len(internal_by_wheel),
            "internal_mesh_inventory_per_wheel": internal_by_wheel[next(iter(internal_by_wheel))]["counts"],
            "internal_meshes_per_wheel": internal_by_wheel[next(iter(internal_by_wheel))]["mesh_count"],
            "radial_annulus_rays_cast": total_ray_samples,
        },
        "aggregate_scenarios": aggregate_rows,
        "interfaces": interfaces,
        "interpretation": [
            "The sampled annulus excludes the 3.2 mm central fastener passage and screens the surrounding washer/nut bearing envelope.",
            "Every radial sample ray starts 0.2 mm inboard of the inner side-plate face and proceeds toward the wheel centre for up to 5 mm.",
            "An envelope passes only if every sampled point in its annular cross-section has at least the stated axial thickness plus a 0.2 mm safety gap before the first internal obstacle.",
            "The envelope is a circular conservative proxy, not an actual washer or hex nut standard; its planar contact and bearing face are not modelled.",
            "The discrete sample grid can miss small local intrusions and does not prove continuous 3D clearance or tolerance robustness.",
            "No fastener, washer, nut, thread, material, preload, contact pressure, local bending, joint capacity or structural release is selected or validated.",
        ],
        "authorizations": {
            "inboard_washer_or_nut_selected": False,
            "continuous_retention_envelope_clearance_proven": False,
            "through_fastener_architecture_selected": False,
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
        "aggregate_scenarios": aggregate_rows,
    }, indent=2))


if __name__ == "__main__":
    main()
