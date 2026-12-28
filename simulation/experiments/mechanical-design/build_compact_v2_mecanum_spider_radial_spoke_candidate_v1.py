#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Prototype radial carrier spokes from the hub envelope to each inboard cartridge.

This is a collision-screened concept, not a structural carrier design.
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
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_spider_radial_spoke_candidate_v1.blend"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_spider_radial_spoke_candidate_v1.json"
COLLECTION_NAME = "SPIDER CANDIDATE | radial support spokes | not structural"
PREFIX = "MECANUM_INBOARD_SPIDER_RADIAL_SPOKE"
ROOT_IDS = {"front_left": 8, "front_right": 13, "rear_left": 18, "rear_right": 23}
SPOKE_WIDTH_MM = 2.5
SPOKE_THICKNESS_MM = 2.0
HUB_OVERLAP_MM = 0.5


def load_base_builder():
    path = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py"
    spec = importlib.util.spec_from_file_location("mecanum_spider_radial_base_builder", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Mecanum geometry helpers from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def add_spoke_mesh(name, start_xz, end_xz, y_mm, width_mm, thickness_mm, collection, material, root):
    start = Vector((start_xz[0], start_xz[1]))
    end = Vector((end_xz[0], end_xz[1]))
    direction = (end - start).normalized()
    side = Vector((-direction.y, direction.x))
    vertices = []
    for point, normal in ((start, -1.0), (end, +1.0)):
        for lateral in (-width_mm / 2.0, width_mm / 2.0):
            for axial in (-thickness_mm / 2.0, thickness_mm / 2.0):
                p = point + side * lateral
                vertices.append((p.x * 0.001, (y_mm + axial) * 0.001, p.y * 0.001))
    # Vertex order: start(-w,-t), start(-w,+t), start(+w,-t), start(+w,+t), repeat at end.
    faces = [
        (0, 1, 3, 2), (4, 6, 7, 5),
        (0, 4, 5, 1), (2, 3, 7, 6),
        (0, 2, 6, 4), (1, 5, 7, 3),
    ]
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)
    obj.parent = root
    obj["topology_role"] = "RADIAL_SPOKE_CARRIER_CONCEPT_PROXY"
    obj["study_status"] = "COLLISION_SCREEN_ONLY_NOT_STRUCTURAL"
    obj["physical_component"] = False
    obj["spoke_width_mm"] = width_mm
    obj["spoke_axial_thickness_mm"] = thickness_mm
    obj["hub_overlap_scenario_mm"] = HUB_OVERLAP_MM
    obj["bearing_selected"] = False
    obj["carrier_load_path_validated"] = False
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    return obj


def aabb(obj):
    points = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return tuple(min(p[i] for p in points) for i in range(3)), tuple(max(p[i] for p in points) for i in range(3))


def overlaps(a, b, eps=1e-6):
    a0, a1 = a
    b0, b1 = b
    return all(a0[i] <= b1[i] + eps and b0[i] <= a1[i] + eps for i in range(3))


def screen(beams, rollers):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    roller_data = [(obj, aabb(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in rollers]
    candidate_count = 0
    collision_pairs = []
    for beam in beams:
        beam_bounds = aabb(beam)
        beam_bvh = BVHTree.FromObject(beam, depsgraph, epsilon=0.0)
        for roller, roller_bounds, roller_bvh in roller_data:
            if not overlaps(beam_bounds, roller_bounds):
                continue
            candidate_count += 1
            intersections = beam_bvh.overlap(roller_bvh)
            if intersections:
                collision_pairs.append({"spoke": beam.name, "roller": roller.name, "surface_intersection_pairs": len(intersections)})
    return candidate_count, collision_pairs


def main():
    scenario = InboardSupportCartridgeScenario()
    base = load_base_builder()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    rollers = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith("MECANUM_ROLLER |")]
    if len(rollers) != 72:
        raise RuntimeError(f"Expected 72 rollers; found {len(rollers)}")
    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)
    material = bpy.data.materials.new("MECANUM | spider radial spoke concept | study")
    material.diffuse_color = (0.92, 0.42, 0.12, 1.0)
    beams = []
    layout = []
    for robot in ("Front", "Rear"):
        for wheel_position, root_id in ROOT_IDS.items():
            root = bpy.data.objects.get(f"DRIVE_CORNER_ROOT | {robot} | {root_id}")
            if root is None:
                raise KeyError(f"Missing wheel root: {robot} {wheel_position}")
            hand = base.ROLLER_HAND[wheel_position]
            hub_outer_radius = float(base.HUB_SLEEVE_OUTER_RADIUS_MM)
            for roller_index in range(scenario.roller_count_per_wheel):
                theta = 2.0 * math.pi * roller_index / scenario.roller_count_per_wheel
                radial, axis, _cross = base.basis(theta, hand)
                for side in (-1, 1):
                    s = side * scenario.support_station_mm / hand
                    centre = radial * scenario.roller_centreline_radius_mm + axis * s
                    centre_xz = Vector((centre.x, centre.z))
                    radial_direction = centre_xz.normalized()
                    centre_radius = centre_xz.length
                    # The spoke ends at the inward radial tangent of the 12 mm cartridge.
                    outer_support_radius = centre_radius - scenario.cartridge_outer_diameter_mm / 2.0
                    start_radius = hub_outer_radius - HUB_OVERLAP_MM
                    start_xz = radial_direction * start_radius
                    end_xz = radial_direction * outer_support_radius
                    y_mm = side * scenario.support_station_mm * math.sin(base.GAMMA)
                    name = f"{PREFIX} | {robot} | {wheel_position} | {roller_index:02d} | {'NEG' if side < 0 else 'POS'}"
                    beam = add_spoke_mesh(name, (start_xz.x, start_xz.y), (end_xz.x, end_xz.y), y_mm,
                                          SPOKE_WIDTH_MM, SPOKE_THICKNESS_MM, collection, material, root)
                    beam["roller_index"] = roller_index
                    beam["support_side"] = side
                    beam["support_station_mm"] = scenario.support_station_mm
                    beam["inner_hub_radius_start_mm"] = start_radius
                    beam["cartridge_inner_tangent_radius_mm"] = outer_support_radius
                    beam["wheel_position"] = wheel_position
                    beam["robot_end"] = robot
                    beams.append(beam)
            layout.append({"robot_end": robot, "wheel_position": wheel_position, "spokes": 18})

    bpy.context.view_layer.update()
    candidates, collisions = screen(beams, rollers)
    status = "RADIAL_SPOKES_CLEAR_OF_ROLLER_MESHES_CANDIDATE_ONLY" if not collisions else "RADIAL_SPOKES_INTERSECT_ROLLER_MESHES_REDESIGN_REQUIRED"
    scene["study"] = "compact_v2_mecanum_spider_radial_spoke_candidate_v1"
    scene["study_status"] = status
    scene["radial_spoke_count"] = len(beams)
    scene["carrier_load_path_validated"] = False
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    report = {
        "audit": "compact_v2_mecanum_spider_radial_spoke_candidate_v1",
        "status": status,
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "scenario": {
            "wheel_assemblies": 8,
            "rollers": 72,
            "spokes": len(beams),
            "spokes_per_wheel": 18,
            "spoke_width_mm": SPOKE_WIDTH_MM,
            "spoke_axial_thickness_mm": SPOKE_THICKNESS_MM,
            "support_station_mm": scenario.support_station_mm,
            "cartridge_outer_diameter_mm": scenario.cartridge_outer_diameter_mm,
            "hub_overlap_scenario_mm": HUB_OVERLAP_MM,
            "spoke_route": "straight radial in local wheel plane from hub sleeve to inward tangent of each cartridge envelope",
        },
        "wheel_layout": layout,
        "roller_collision_screen": {
            "method": "world-space AABB broad phase then Blender BVHTree surface-overlap",
            "aabb_candidate_pairs": candidates,
            "surface_intersection_object_pairs": len(collisions),
            "collisions": collisions,
        },
        "limitations": [
            "Spokes are simple rectangular prism envelopes without fillets, gussets, joints or real cartridge seats.",
            "Spokes intentionally overlap the existing hub sleeve by 0.5 mm to illustrate a possible hub pickup; the joint is not modelled or validated.",
            "The spoke route is evaluated against the existing roller barrel meshes only; non-roller components, other carrier parts, bearings and assembled tolerances need further checks.",
            "The 2.5 mm spoke width and 2.0 mm thickness are geometry placeholders, not calculated structural dimensions.",
            "No bending, torsion, fatigue, local buckling, fastener, weld, bearing, contact or load-path analysis is included.",
        ],
        "authorizations": {
            "bearing_selected": False,
            "carrier_load_path_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "scene": report["output_scene"], "spokes": len(beams), "collision_candidates": candidates, "collision_pairs": collisions[:30]}, indent=2))


if __name__ == "__main__":
    main()
