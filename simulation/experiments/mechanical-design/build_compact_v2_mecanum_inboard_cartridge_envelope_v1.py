#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build 144 inboard Mecanum support-cartridge envelopes in a separate scene.

The objects are geometric placeholders, not selected bearings or a structural
spider. The source eight-wheel packaging scene is reopened and left unchanged.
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

SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_width_variant_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_cartridge_envelope_variant_v1.blend"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_cartridge_envelope_v1.json"
COLLECTION_NAME = "INBOARD SUPPORT CARTRIDGE ENVELOPES | 144 position screen"
OBJECT_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE"
ROOT_IDS = {"front_left": 8, "front_right": 13, "rear_left": 18, "rear_right": 23}


def load_base_builder():
    path = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py"
    spec = importlib.util.spec_from_file_location("mecanum_inboard_support_base_builder", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load wheel geometry helpers from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def annular_cartridge_mesh(name: str, centre: Vector, axis: Vector, outer_radius_mm: float,
                            bore_radius_mm: float, width_mm: float, collection,
                            material, segments: int = 48):
    unit_axis = axis.normalized()
    reference = Vector((0.0, 0.0, 1.0))
    if abs(unit_axis.dot(reference)) > 0.95:
        reference = Vector((1.0, 0.0, 0.0))
    u = unit_axis.cross(reference).normalized()
    v = unit_axis.cross(u).normalized()
    vertices = []
    for end in (-1.0, 1.0):
        end_centre = centre + unit_axis * (end * width_mm / 2.0)
        for radius in (outer_radius_mm, bore_radius_mm):
            for index in range(segments):
                phi = 2.0 * math.pi * index / segments
                point = end_centre + radius * (math.cos(phi) * u + math.sin(phi) * v)
                vertices.append(tuple(float(value) * 0.001 for value in point))
    outer0, inner0, outer1, inner1 = 0, segments, 2 * segments, 3 * segments
    faces = []
    for index in range(segments):
        nxt = (index + 1) % segments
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
    obj["topology_role"] = "INBOARD_SUPPORT_CARTRIDGE_ENVELOPE_PROXY"
    obj["study_status"] = "PACKAGING_STUDY_ONLY_NOT_RELEASED"
    obj["physical_component"] = False
    obj["bearing_selected"] = False
    obj["carrier_load_path_validated"] = False
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    obj["outer_diameter_mm"] = 2.0 * outer_radius_mm
    obj["bore_diameter_mm"] = 2.0 * bore_radius_mm
    obj["axial_width_mm"] = width_mm
    obj["cartridge_centre_radius_from_wheel_axis_mm"] = math.hypot(float(centre.x), float(centre.z))
    obj.parent = None
    return obj


def world_aabb(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        tuple(min(point[axis] for point in points) for axis in range(3)),
        tuple(max(point[axis] for point in points) for axis in range(3)),
    )


def aabb_overlaps(first, second, tolerance_m: float = 1e-6) -> bool:
    a0, a1 = first
    b0, b1 = second
    return all(a0[i] <= b1[i] + tolerance_m and b0[i] <= a1[i] + tolerance_m for i in range(3))


def mesh_surface_intersections(cartridges, existing_meshes):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    existing_data = []
    for obj in existing_meshes:
        existing_data.append((obj, world_aabb(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)))
    candidate_pairs = 0
    collisions = []
    for cartridge in cartridges:
        bounds = world_aabb(cartridge)
        cartridge_bvh = BVHTree.FromObject(cartridge, depsgraph, epsilon=0.0)
        for other, other_bounds, other_bvh in existing_data:
            if not aabb_overlaps(bounds, other_bounds):
                continue
            candidate_pairs += 1
            overlap = cartridge_bvh.overlap(other_bvh)
            if overlap:
                collisions.append({"cartridge": cartridge.name, "other": other.name, "surface_intersection_pairs": len(overlap)})
    return candidate_pairs, collisions


def main():
    scenario = InboardSupportCartridgeScenario()
    base = load_base_builder()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    existing = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_")]
    roller_objects = [obj for obj in existing if obj.name.startswith("MECANUM_ROLLER |")]
    if len(roller_objects) != scenario.wheel_assembly_count * scenario.roller_count_per_wheel:
        raise RuntimeError(f"Expected 72 wheel rollers, found {len(roller_objects)}")
    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)
    material = bpy.data.materials.new("MECANUM | inboard cartridge envelope | study proxy")
    material.diffuse_color = (0.16, 0.48, 0.78, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = material.diffuse_color
        shader.inputs["Metallic"].default_value = 0.45
        shader.inputs["Roughness"].default_value = 0.28

    cartridges = []
    wheel_records = []
    for robot in ("Front", "Rear"):
        for wheel_position, root_id in ROOT_IDS.items():
            root_name = f"DRIVE_CORNER_ROOT | {robot} | {root_id}"
            root = bpy.data.objects.get(root_name)
            if root is None:
                raise KeyError(f"Missing wheel root: {root_name}")
            hand = base.ROLLER_HAND[wheel_position]
            for roller_index in range(scenario.roller_count_per_wheel):
                theta = 2.0 * math.pi * roller_index / scenario.roller_count_per_wheel
                radial, axis, _cross = base.basis(theta, hand)
                roller_centre = radial * scenario.roller_centreline_radius_mm
                for side in (-1, 1):
                    # The sign maps to global wheel-side Y despite left/right roller hand.
                    axial_station = side * scenario.support_station_mm / hand
                    centre = roller_centre + axis * axial_station
                    name = f"{OBJECT_PREFIX} | {robot} | {wheel_position} | {roller_index:02d} | {'NEG' if side < 0 else 'POS'}"
                    obj = annular_cartridge_mesh(
                        name, centre, axis,
                        scenario.cartridge_outer_diameter_mm / 2.0,
                        scenario.roller_bore_diameter_mm / 2.0,
                        scenario.cartridge_axial_width_mm,
                        collection, material,
                    )
                    obj.parent = root
                    obj["robot_end"] = robot
                    obj["wheel_position"] = wheel_position
                    obj["roller_index"] = roller_index
                    obj["global_wheel_side"] = side
                    obj["signed_axis_station_mm"] = axial_station
                    obj["support_station_absolute_mm"] = scenario.support_station_mm
                    obj["inner_face_clearance_to_roller_end_mm"] = scenario.inner_face_gap_mm
                    obj["pin_diameter_scenario_mm"] = scenario.pin_diameter_mm
                    obj["not_a_bearing_selection"] = True
                    cartridges.append(obj)
            wheel_records.append({"robot_end": robot, "wheel_position": wheel_position, "root_name": root_name, "roller_count": scenario.roller_count_per_wheel, "cartridge_position_count": scenario.roller_count_per_wheel * 2})

    bpy.context.view_layer.update()
    candidate_pairs, collisions = mesh_surface_intersections(cartridges, existing)
    status = "CARTRIDGE_ENVELOPES_BUILT_NO_EXISTING_MECANUM_SURFACE_INTERSECTIONS_CARRIER_UNDESIGNED" if not collisions else "CARTRIDGE_ENVELOPE_COLLISIONS_FOUND_REVIEW_REQUIRED"
    scene["study"] = "compact_v2_mecanum_inboard_cartridge_envelope_v1"
    scene["study_status"] = status
    scene["cartridge_position_count"] = len(cartridges)
    scene["carrier_load_path_validated"] = False
    scene["bearing_selected"] = False
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "audit": "compact_v2_mecanum_inboard_cartridge_envelope_v1",
        "status": status,
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "geometry": scenario.as_report(),
        "assembly_counts": {
            "wheel_assemblies": len(wheel_records),
            "rollers": len(roller_objects),
            "cartridge_envelopes": len(cartridges),
            "existing_mecanum_mesh_components": len(existing),
        },
        "wheel_layout": wheel_records,
        "collision_screen": {
            "method": "world-space AABB broad phase followed by Blender BVHTree surface-overlap test",
            "aabb_candidate_pairs": candidate_pairs,
            "exact_surface_intersection_pairs": sum(item["surface_intersection_pairs"] for item in collisions),
            "collision_object_pairs": len(collisions),
            "collisions": collisions,
            "screen_scope": "all 168 existing MECANUM_* mesh objects across all eight wheel assemblies",
        },
        "limitations": [
            "Cartridge meshes are ideal annular envelopes, not selected bearings, bushes, races or manufactured components.",
            "The existing roller geometry remains unchanged with its 3.2 mm bore; the 8.0885 mm bore is a separate redesign scenario and is not cut into this source scene.",
            "Existing 3 mm axle-pin proxies remain unchanged; no enlarged pin is modelled through the roller barrels.",
            "No connected spider, carrier, lug, fastener, weld, press fit, retention, lubrication or service architecture is defined.",
            "Surface-overlap checks are a geometric screen; they do not establish stiffness, fatigue strength, bearing life, contact stress, thermal behaviour or manufacturing feasibility.",
            "The 150 MPa pin sizing threshold and 12 mm cartridge outer diameter are assumptions from the prior sensitivity study, not material or bearing selections.",
        ],
        "authorizations": {
            "bearing_selected": False,
            "carrier_load_path_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)), "output_report": str(OUTPUT_REPORT.relative_to(ROOT)), "assembly_counts": report["assembly_counts"], "collision_screen": report["collision_screen"]}, indent=2))
    if collisions:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
