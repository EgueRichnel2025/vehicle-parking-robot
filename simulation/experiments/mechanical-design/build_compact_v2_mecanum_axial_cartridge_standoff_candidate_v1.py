#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prototype tapered axial standoffs from inboard cartridges to existing side plates.

This is a geometry concept only. The posts are not structurally sized or released.
"""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.simulation.mecanum_support_cartridge import InboardSupportCartridgeScenario

SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_cartridge_envelope_variant_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_standoff_candidate_v1.blend"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_axial_standoff_candidate_v1.json"
COLLECTION_NAME = "AXIAL STANDOFF CANDIDATE | cartridge to outer side plate"
PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF"
ROOT_IDS = {"front_left": 8, "front_right": 13, "rear_left": 18, "rear_right": 23}
STANDOFF_OUTER_DIAMETER_AT_CARTRIDGE_MM = 12.0
STANDOFF_OUTER_DIAMETER_AT_PLATE_MM = 10.0
STANDOFF_BORE_DIAMETER_MM = 8.088530451232796
RADIAL_SEGMENTS = 48


def load_base_builder():
    path = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py"
    spec = importlib.util.spec_from_file_location("mecanum_axial_standoff_base_builder", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Mecanum geometry helpers from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def make_tapered_tube(name, centre, axis, length_mm, outer_start_mm, outer_end_mm, bore_mm, collection, material, root):
    unit_axis = axis.normalized()
    reference = Vector((0.0, 0.0, 1.0))
    if abs(unit_axis.dot(reference)) > 0.95:
        reference = Vector((1.0, 0.0, 0.0))
    u = unit_axis.cross(reference).normalized()
    v = unit_axis.cross(u).normalized()
    rings = []
    for end, outer_radius in ((-1.0, outer_start_mm / 2.0), (1.0, outer_end_mm / 2.0)):
        ring_centre = centre + unit_axis * (end * length_mm / 2.0)
        for radius in (outer_radius, bore_mm / 2.0):
            points = []
            for index in range(RADIAL_SEGMENTS):
                phi = 2.0 * math.pi * index / RADIAL_SEGMENTS
                point = ring_centre + radius * (math.cos(phi) * u + math.sin(phi) * v)
                points.append(tuple(float(value) * 0.001 for value in point))
            rings.append(points)
    vertices = [point for ring in rings for point in ring]
    outer0, inner0, outer1, inner1 = 0, RADIAL_SEGMENTS, 2 * RADIAL_SEGMENTS, 3 * RADIAL_SEGMENTS
    faces = []
    for index in range(RADIAL_SEGMENTS):
        nxt = (index + 1) % RADIAL_SEGMENTS
        faces.append((outer0 + index, outer0 + nxt, outer1 + nxt, outer1 + index))
        faces.append((inner0 + index, inner1 + index, inner1 + nxt, inner0 + nxt))
        faces.append((outer0 + index, inner0 + index, inner0 + nxt, outer0 + nxt))
        faces.append((outer1 + index, outer1 + nxt, inner1 + nxt, inner1 + index))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)
    obj.parent = root
    obj["topology_role"] = "TAPERED_AXIAL_CARTRIDGE_STANDOFF_PROXY"
    obj["study_status"] = "PACKAGING_AND_INTERFACE_SCREEN_ONLY_NOT_STRUCTURAL"
    obj["physical_component"] = False
    obj["outer_diameter_at_cartridge_mm"] = outer_start_mm
    obj["outer_diameter_at_sideplate_mm"] = outer_end_mm
    obj["through_bore_diameter_mm"] = bore_mm
    obj["axial_length_mm"] = length_mm
    obj["carrier_load_path_validated"] = False
    obj["bearing_selected"] = False
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    return obj


def world_aabb(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(p[i] for p in points) for i in range(3)), tuple(max(p[i] for p in points) for i in range(3))


def aabb_overlaps(a, b, tolerance=1e-6):
    a0, a1 = a
    b0, b1 = b
    return all(a0[i] <= b1[i] + tolerance and b0[i] <= a1[i] + tolerance for i in range(3))


def collision_screen(first, second):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    second_data = [(obj, world_aabb(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in second]
    candidates = 0
    hits = []
    for obj in first:
        bounds = world_aabb(obj)
        bvh = BVHTree.FromObject(obj, depsgraph, epsilon=0.0)
        for other, other_bounds, other_bvh in second_data:
            if not aabb_overlaps(bounds, other_bounds):
                continue
            candidates += 1
            overlap = bvh.overlap(other_bvh)
            if overlap:
                hits.append({"first": obj.name, "second": other.name, "surface_intersection_pairs": len(overlap)})
    return candidates, hits


def main():
    scenario = InboardSupportCartridgeScenario()
    base = load_base_builder()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    rollers = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER |")]
    plates = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_SIDE_PLATE |")]
    hubs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_HOLLOW_HUB_SLEEVE |")]
    cartridges = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |")]
    if len(rollers) != 72 or len(plates) != 16 or len(hubs) != 8 or len(cartridges) != 144:
        raise RuntimeError(f"Unexpected source counts: rollers={len(rollers)}, plates={len(plates)}, hubs={len(hubs)}, cartridges={len(cartridges)}")
    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)
    material = bpy.data.materials.new("MECANUM | tapered axial standoff | study proxy")
    material.diffuse_color = (0.12, 0.68, 0.46, 1.0)
    standoff_lengths = []
    plate_inner_face_ys = []
    end_tread_clearances = []
    plate_outer_radii = []
    standoffs = []
    records = []
    end_clearances = []
    for robot in ("Front", "Rear"):
        for wheel_position, root_id in ROOT_IDS.items():
            root = bpy.data.objects.get(f"DRIVE_CORNER_ROOT | {robot} | {root_id}")
            if root is None:
                raise KeyError(f"Missing wheel root: {robot} {wheel_position}")
            hand = base.ROLLER_HAND[wheel_position]
            for roller_index in range(scenario.roller_count_per_wheel):
                theta = 2.0 * math.pi * roller_index / scenario.roller_count_per_wheel
                radial, axis, _cross = base.basis(theta, hand)
                for side in (-1, 1):
                    axis_sign = side / hand
                    outward_axis = axis * axis_sign
                    plate_suffix = "LEFT" if side < 0 else "RIGHT"
                    plate_obj = bpy.data.objects.get(f"MECANUM_SIDE_PLATE | {robot} | {wheel_position} | {plate_suffix}")
                    if plate_obj is None:
                        raise KeyError(f"Missing side plate for {robot} {wheel_position} {plate_suffix}")
                    plate_y_bounds = [float(vertex[1]) for vertex in plate_obj.bound_box]
                    plate_outer_radius = max(math.hypot(float(vertex.co.x), float(vertex.co.z)) for vertex in plate_obj.data.vertices) * 1000.0
                    inner_face_local_y = max(plate_y_bounds) if side < 0 else min(plate_y_bounds)
                    plate_inner_face_abs_y = abs(inner_face_local_y) * 1000.0
                    station_start = scenario.support_station_mm + scenario.cartridge_axial_width_mm / 2.0
                    station_end = plate_inner_face_abs_y / math.sin(base.GAMMA)
                    length = station_end - station_start
                    if length <= 0:
                        raise ValueError(f"Non-positive standoff length: {length}")
                    station_centre = axis_sign * (station_start + station_end) / 2.0
                    centre = radial * scenario.roller_centreline_radius_mm + axis * station_centre
                    name = f"{PREFIX} | {robot} | {wheel_position} | {roller_index:02d} | {'NEG' if side < 0 else 'POS'}"
                    obj = make_tapered_tube(
                        name, centre, outward_axis, length,
                        STANDOFF_OUTER_DIAMETER_AT_CARTRIDGE_MM,
                        STANDOFF_OUTER_DIAMETER_AT_PLATE_MM,
                        STANDOFF_BORE_DIAMETER_MM,
                        collection, material, root,
                    )
                    obj["robot_end"] = robot
                    obj["wheel_position"] = wheel_position
                    obj["roller_index"] = roller_index
                    obj["global_wheel_side"] = side
                    obj["start_station_from_roller_midplane_mm"] = station_start
                    obj["end_station_at_sideplate_inner_face_mm"] = station_end
                    obj["sideplate_inner_face_global_y_mm"] = side * plate_inner_face_abs_y
                    obj["nominal_end_contact_is_sideplate_inner_face"] = True
                    standoffs.append(obj)
                    standoff_lengths.append(length)
                    plate_inner_face_ys.append(plate_inner_face_abs_y)
                    plate_outer_radii.append(plate_outer_radius)
                    end_centre_xz = math.hypot(centre.x + outward_axis.x * length / 2.0,
                                               centre.z + outward_axis.z * length / 2.0)
                    end_clearances.append(plate_outer_radius - end_centre_xz - STANDOFF_OUTER_DIAMETER_AT_PLATE_MM / 2.0)
                    end_tread_clearances.append(scenario.tread_envelope_radius_mm - end_centre_xz - STANDOFF_OUTER_DIAMETER_AT_PLATE_MM / 2.0)
            records.append({"robot_end": robot, "wheel_position": wheel_position, "standoff_count": 18})

    bpy.context.view_layer.update()
    roller_candidates, roller_hits = collision_screen(standoffs, rollers)
    hub_candidates, hub_hits = collision_screen(standoffs, hubs)
    cartridge_candidates, cartridge_hits = collision_screen(standoffs, cartridges)
    plate_candidates, plate_hits = collision_screen(standoffs, plates)
    status = "AXIAL_STANDOFFS_CLEAR_ROLLERS_AND_HUBS_BUT_SIDEPLATE_EDGE_MARGIN_TIGHT" if not roller_hits and not hub_hits else "AXIAL_STANDOFF_COLLISIONS_FOUND"
    scene["study"] = "compact_v2_mecanum_axial_standoff_candidate_v1"
    scene["study_status"] = status
    scene["axial_standoff_count"] = len(standoffs)
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    report = {
        "audit": "compact_v2_mecanum_axial_standoff_candidate_v1",
        "status": status,
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "dimensions": {
            "wheel_assemblies": 8,
            "rollers": len(rollers),
            "cartridges": len(cartridges),
            "standoffs": len(standoffs),
            "standoffs_per_wheel": 18,
            "cartridge_outer_diameter_mm": scenario.cartridge_outer_diameter_mm,
            "standoff_start_outer_diameter_mm": STANDOFF_OUTER_DIAMETER_AT_CARTRIDGE_MM,
            "standoff_end_outer_diameter_mm": STANDOFF_OUTER_DIAMETER_AT_PLATE_MM,
            "standoff_bore_diameter_mm": STANDOFF_BORE_DIAMETER_MM,
            "standoff_axial_length_min_mm": min(standoff_lengths),
            "standoff_axial_length_max_mm": max(standoff_lengths),
            "standoff_radial_wall_at_start_mm": (STANDOFF_OUTER_DIAMETER_AT_CARTRIDGE_MM - STANDOFF_BORE_DIAMETER_MM) / 2.0,
            "standoff_radial_wall_at_end_mm": (STANDOFF_OUTER_DIAMETER_AT_PLATE_MM - STANDOFF_BORE_DIAMETER_MM) / 2.0,
            "roller_end_to_cartridge_inner_face_clearance_mm": scenario.inner_face_gap_mm,
            "cartridge_outer_face_to_sideplate_inner_face_axis_distance_mm": station_end - station_start,
            "sideplate_inner_face_y_min_mm": min(plate_inner_face_ys),
            "sideplate_inner_face_y_max_mm": max(plate_inner_face_ys),
            "sideplate_outer_radius_min_mm": min(plate_outer_radii),
            "sideplate_outer_radius_max_mm": max(plate_outer_radii),
            "minimum_standoff_end_outer_edge_clearance_to_sideplate_mm": min(end_clearances),
            "prior_geometric_ligament_reference_mm": 3.0,
            "end_outer_edge_margin_passes_prior_3mm_reference": min(end_clearances) >= 3.0,
            "nominal_standoff_end_outer_clearance_to_tread_envelope_mm": min(end_tread_clearances),
        },
        "wheel_layout": records,
        "collision_screen": {
            "method": "world-space AABB broad phase followed by Blender BVHTree surface-overlap test",
            "roller_screen": {"aabb_candidate_pairs": roller_candidates, "intersecting_object_pairs": len(roller_hits), "collisions": roller_hits},
            "hub_screen": {"aabb_candidate_pairs": hub_candidates, "intersecting_object_pairs": len(hub_hits), "collisions": hub_hits},
            "cartridge_interface_screen": {"aabb_candidate_pairs": cartridge_candidates, "surface_contact_pairs": len(cartridge_hits), "interfaces": cartridge_hits[:20]},
            "sideplate_interface_screen": {"aabb_candidate_pairs": plate_candidates, "surface_contact_pairs": len(plate_hits), "interfaces": plate_hits[:20]},
        },
        "limitations": [
            "Tapered standoffs are ideal hollow envelopes and do not include fillets, fasteners, welds, threads, retainers or a bearing seat design.",
            "The standoff-to-cartridge and standoff-to-sideplate contacts are intended interfaces; contact area, attachment and preload are not designed.",
            "The 10 mm sideplate-end diameter leaves only about 0.29 mm to the plate outer edge, below the earlier 3 mm geometric ligament reference; a local plate reinforcement or alternate pickup must be investigated.",
            "The 0.956 mm minimum radial standoff wall and 0.29 mm plate-edge margin are screening dimensions only and are not strength or fatigue acceptance criteria.",
            "No stress, stiffness, fatigue, buckling, contact pressure, fastener/weld-group, bearing life or nonlinear analysis is included.",
            "The 8.0885 mm bore and 7.8885 mm pin remain an illustrative uniform-load, 150 MPa screening scenario, not a material or hardware selection.",
        ],
        "authorizations": {"bearing_selected": False, "carrier_load_path_validated": False, "loaded_motion_authorized": False, "structural_release": False, "manufacturing_release_authorized": False},
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "scene": report["output_scene"], "dimensions": report["dimensions"], "collisions": {k: v["intersecting_object_pairs"] if "intersecting_object_pairs" in v else v["surface_contact_pairs"] for k,v in report["collision_screen"].items() if isinstance(v,dict)}}, indent=2))


if __name__ == "__main__":
    main()
