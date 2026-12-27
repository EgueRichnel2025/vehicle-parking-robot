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
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_integrated_plane_clipped_candidate_v1.blend"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1.json"
COLLECTION_NAME = "INTEGRATED REBORED AXLE AND PLANE-CLIPPED SUPPORT CANDIDATE"
PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED"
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


def make_plane_clipped_tapered_tube(name, start_centre, axis, length_mm, target_y_mm, outer_start_mm, outer_end_mm, bore_mm, collection, material, root):
    """Create a tapered annular tube whose outboard cut is exactly on a Y plane.

    The end-ring axial station is solved independently at every angular vertex.
    This produces a true oblique planar cut instead of a plane normal to the
    roller axis, preventing the tube from protruding through the side plate.
    """
    unit_axis = axis.normalized()
    if abs(unit_axis.y) < 1e-8:
        raise ValueError("Standoff axis must cross the side-plate Y plane")
    reference = Vector((0.0, 0.0, 1.0))
    if abs(unit_axis.dot(reference)) > 0.95:
        reference = Vector((1.0, 0.0, 0.0))
    u = unit_axis.cross(reference).normalized()
    v = unit_axis.cross(u).normalized()
    outer_start = outer_start_mm / 2.0
    outer_end = outer_end_mm / 2.0
    inner_radius = bore_mm / 2.0

    start_outer_points = []
    start_inner_points = []
    end_outer_points = []
    end_inner_points = []
    end_stations = []
    outer_end_stations = []

    for index in range(RADIAL_SEGMENTS):
        phi = 2.0 * math.pi * index / RADIAL_SEGMENTS
        q = math.cos(phi) * u + math.sin(phi) * v
        start_outer_points.append(start_centre + outer_start * q)
        start_inner_points.append(start_centre + inner_radius * q)

        for radius_start, radius_end, destination in (
            (outer_start, outer_end, end_outer_points),
            (inner_radius, inner_radius, end_inner_points),
        ):
            taper_slope = (radius_end - radius_start) / length_mm
            denominator = unit_axis.y + taper_slope * q.y
            if abs(denominator) < 1e-8:
                raise ValueError("Degenerate plane/sidewall intersection")
            station = (target_y_mm - start_centre.y - radius_start * q.y) / denominator
            radius_at_cut = radius_start + taper_slope * station
            point = start_centre + unit_axis * station + radius_at_cut * q
            if destination is end_outer_points and radius_at_cut <= inner_radius:
                raise ValueError("Plane clipping collapses the standoff wall")
            destination.append(point)
            end_stations.append(station)
            if destination is end_outer_points:
                outer_end_stations.append(station)

    ordered_points = start_outer_points + start_inner_points + end_outer_points + end_inner_points
    vertices = [tuple(float(value) * 0.001 for value in point) for point in ordered_points]
    outer0, inner0 = 0, RADIAL_SEGMENTS
    outer1, inner1 = 2 * RADIAL_SEGMENTS, 3 * RADIAL_SEGMENTS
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
    end_outer_radial_extent = max(math.hypot(point.x, point.z) for point in end_outer_points)
    max_end_wall = min(
        outer_start + (outer_end - outer_start) * station / length_mm - inner_radius
        for station in outer_end_stations
    )
    obj["topology_role"] = "TAPERED_AXIAL_STANDOFF_WITH_OBLIQUE_PLANE_CUT"
    obj["study_status"] = "PACKAGING_AND_INTERFACE_SCREEN_ONLY_NOT_STRUCTURAL"
    obj["physical_component"] = False
    obj["outer_diameter_at_cartridge_mm"] = outer_start_mm
    obj["outer_diameter_at_sideplate_mm"] = outer_end_mm
    obj["through_bore_diameter_mm"] = bore_mm
    obj["axial_length_mm"] = length_mm
    obj["clipped_end_target_local_y_mm"] = target_y_mm
    obj["end_outer_ring_start_index"] = outer1
    obj["end_inner_ring_start_index"] = inner1
    obj["end_ring_vertex_count"] = RADIAL_SEGMENTS
    obj["clipped_end_outer_radial_extent_mm"] = end_outer_radial_extent
    obj["clipped_end_axial_station_min_mm"] = min(end_stations)
    obj["clipped_end_axial_station_max_mm"] = max(end_stations)
    obj["minimum_radial_wall_at_clipped_end_mm"] = max_end_wall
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
    base_default_roller_axis_length_mm = float(base.ROLLER_LENGTH_MM)
    # This CAD assembly is the compact axial-width variant, not the default
    # wider 17.94 mm Y half-span. Reuse the exact variant length from its
    # support scenario when rebuilding the bored roller shells.
    base.ROLLER_Y_HALF_SPAN_MM = scenario.roller_axis_length_mm * math.sin(base.GAMMA) / 2.0
    base.ROLLER_LENGTH_MM = scenario.roller_axis_length_mm
    base.ROLLER_AXLE_BORE_MM = scenario.roller_bore_diameter_mm
    base.ROLLER_AXLE_PIN_MM = scenario.pin_diameter_mm
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    old_rollers = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER |")]
    old_pins = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER_AXLE_PIN |")]
    if len(old_rollers) != 72 or len(old_pins) != 72:
        raise RuntimeError(f"Unexpected original roller and pin counts: {len(old_rollers)} rollers, {len(old_pins)} pins")

    # Rebuild rollers to the enlarged inboard-support bore before checking clearances.
    for old in old_rollers:
        parts = [part.strip() for part in old.name.split("|")]
        wheel_position, roller_index = parts[2], int(parts[3])
        root_obj = old.parent
        collections = list(old.users_collection)
        material = old.data.materials[0] if old.data.materials else None
        if material is None:
            raise RuntimeError(f"Roller has no material: {old.name}")
        old_name = old.name
        bpy.data.objects.remove(old, do_unlink=True)
        theta = 2.0 * math.pi * roller_index / scenario.roller_count_per_wheel
        rebuilt = base.barrel_mesh(old_name, theta, base.ROLLER_HAND[wheel_position], material, collections[0])
        rebuilt.parent = root_obj
        rebuilt["through_bore_diameter_mm"] = scenario.roller_bore_diameter_mm
        rebuilt["bore_redesign_scenario"] = "INBOARD_SUPPORT_UNIFORM_LOAD_150MPA_PIN_SIZE"
        rebuilt["structural_release"] = False
        rebuilt["manufacturing_release_authorized"] = False

    old_pin_metadata = {}
    for old in old_pins:
        parts = [part.strip() for part in old.name.split("|")]
        key = (parts[1], parts[2], int(parts[3]))
        old_pin_metadata[key] = (old.parent, list(old.users_collection), old.data.materials[0] if old.data.materials else None)
        bpy.data.objects.remove(old, do_unlink=True)

    pin_length = 2.0 * (scenario.support_station_mm + scenario.cartridge_axial_width_mm / 2.0)
    replacement_pins = []
    for (robot, wheel_position, roller_index), (root_obj, collections, material) in old_pin_metadata.items():
        if material is None:
            raise RuntimeError(f"Pin has no material: {robot} {wheel_position} {roller_index}")
        theta = 2.0 * math.pi * roller_index / scenario.roller_count_per_wheel
        radial, axis, _cross = base.basis(theta, base.ROLLER_HAND[wheel_position])
        pin = base.cylinder_mesh_along_axis(
            f"MECANUM_ROLLER_AXLE_PIN | {robot} | {wheel_position} | {roller_index:02d}",
            radial * scenario.roller_centreline_radius_mm,
            axis,
            scenario.pin_diameter_mm / 2.0,
            pin_length,
            32,
            collections[0], material,
            "INBOARD_SUPPORTED_ROLLER_PIN_PROXY_RETENTION_UNDEFINED",
            pin_diameter_mm=scenario.pin_diameter_mm,
            pin_length_mm=pin_length,
            roller_index=roller_index,
            diametral_clearance_to_roller_bore_mm=scenario.bore_to_pin_diametral_clearance_mm,
            bearing_support_span_mm=scenario.support_span_mm,
            axial_retention_defined=False,
            support_architecture="TWO_INBOARD_END_CARTRIDGES",
        )
        pin.parent = root_obj
        replacement_pins.append(pin)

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
    end_plane_deviations = []
    end_plane_protrusions = []
    clipped_end_stations = []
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
                    start_centre = radial * scenario.roller_centreline_radius_mm + outward_axis * station_start
                    target_y = side * plate_inner_face_abs_y
                    name = f"{PREFIX} | {robot} | {wheel_position} | {roller_index:02d} | {'NEG' if side < 0 else 'POS'}"
                    obj = make_plane_clipped_tapered_tube(
                        name, start_centre, outward_axis, length, target_y,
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
                    mesh_y = [float(vertex.co.y) * 1000.0 for vertex in obj.data.vertices]
                    if side < 0:
                        end_plane_protrusions.append(max(0.0, target_y - min(mesh_y)))
                    else:
                        end_plane_protrusions.append(max(0.0, max(mesh_y) - target_y))
                    end_outer_start = int(obj["end_outer_ring_start_index"])
                    end_inner_start = int(obj["end_inner_ring_start_index"])
                    ring_count = int(obj["end_ring_vertex_count"])
                    end_ring_indices = list(range(end_outer_start, end_outer_start + ring_count)) + list(range(end_inner_start, end_inner_start + ring_count))
                    end_plane_deviations.append(max(abs(mesh_y[index] - target_y) for index in end_ring_indices))
                    clipped_end_stations.extend((float(obj["clipped_end_axial_station_min_mm"]), float(obj["clipped_end_axial_station_max_mm"])))
                    standoff_lengths.append(length)
                    plate_inner_face_ys.append(plate_inner_face_abs_y)
                    plate_outer_radii.append(plate_outer_radius)
                    end_outer_radius = float(obj["clipped_end_outer_radial_extent_mm"])
                    end_clearances.append(plate_outer_radius - end_outer_radius)
                    end_tread_clearances.append(scenario.tread_envelope_radius_mm - end_outer_radius)
            records.append({"robot_end": robot, "wheel_position": wheel_position, "standoff_count": 18})

    bpy.context.view_layer.update()
    roller_candidates, roller_hits = collision_screen(standoffs, rollers)
    hub_candidates, hub_hits = collision_screen(standoffs, hubs)
    cartridge_candidates, cartridge_hits = collision_screen(standoffs, cartridges)
    plate_candidates, plate_hits = collision_screen(standoffs, plates)
    pin_roller_candidates, pin_roller_hits = collision_screen(replacement_pins, rollers)
    pin_cartridge_candidates, pin_cartridge_hits = collision_screen(replacement_pins, cartridges)
    standoff_pin_candidates, standoff_pin_hits = collision_screen(standoffs, replacement_pins)
    plane_clip_passes = max(end_plane_deviations, default=math.inf) <= 1e-5 and max(end_plane_protrusions, default=math.inf) <= 1e-5
    status = "INTEGRATED_REBORED_SUPPORT_GEOMETRY_SCREEN_PASSED" if not roller_hits and not hub_hits and not pin_roller_hits and not pin_cartridge_hits and not standoff_pin_hits and plane_clip_passes else "INTEGRATED_REBORED_SUPPORT_GEOMETRY_REQUIRES_REDESIGN"
    scene["study"] = "compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1"
    scene["study_status"] = status
    scene["axial_standoff_count"] = len(standoffs)
    scene["roller_axis_length_redesign_mm"] = scenario.roller_axis_length_mm
    scene["roller_bore_redesign_mm"] = scenario.roller_bore_diameter_mm
    scene["roller_pin_redesign_mm"] = scenario.pin_diameter_mm
    scene["replacement_axle_pin_count"] = len(replacement_pins)
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    report = {
        "audit": "compact_v2_mecanum_inboard_integrated_plane_clipped_candidate_v1",
        "status": status,
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "dimensions": {
            "wheel_assemblies": 8,
            "rollers": len(rollers),
            "cartridges": len(cartridges),
            "standoffs": len(standoffs),
            "standoffs_per_wheel": 18,
            "replacement_axle_pins": len(replacement_pins),
            "roller_bore_diameter_mm": scenario.roller_bore_diameter_mm,
            "roller_pin_diameter_mm": scenario.pin_diameter_mm,
            "roller_pin_length_mm": pin_length,
            "roller_axis_length_in_support_scenario_mm": scenario.roller_axis_length_mm,
            "base_builder_default_roller_axis_length_before_variant_override_mm": base_default_roller_axis_length_mm,
            "rebuilt_roller_axis_length_min_mm": min(float(obj.get("roller_axis_length_mm", -1)) for obj in rollers),
            "rebuilt_roller_axis_length_max_mm": max(float(obj.get("roller_axis_length_mm", -1)) for obj in rollers),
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
            "maximum_clipped_end_plane_deviation_mm": max(end_plane_deviations),
            "maximum_protrusion_through_sideplate_inner_plane_mm": max(end_plane_protrusions),
            "minimum_clipped_end_radial_wall_mm": min(float(obj["minimum_radial_wall_at_clipped_end_mm"]) for obj in standoffs),
            "clipped_end_plane_geometry_passes": plane_clip_passes,
            "clipped_end_axial_station_min_mm": min(clipped_end_stations),
            "clipped_end_axial_station_max_mm": max(clipped_end_stations),
        },
        "wheel_layout": records,
        "collision_screen": {
            "method": "world-space AABB broad phase followed by Blender BVHTree surface-overlap test",
            "roller_screen": {"aabb_candidate_pairs": roller_candidates, "intersecting_object_pairs": len(roller_hits), "collisions": roller_hits},
            "hub_screen": {"aabb_candidate_pairs": hub_candidates, "intersecting_object_pairs": len(hub_hits), "collisions": hub_hits},
            "cartridge_interface_screen": {"aabb_candidate_pairs": cartridge_candidates, "surface_contact_pairs": len(cartridge_hits), "interfaces": cartridge_hits[:20]},
            "sideplate_interface_screen": {"aabb_candidate_pairs": plate_candidates, "surface_contact_pairs": len(plate_hits), "interfaces": plate_hits[:20]},
            "replacement_pin_to_rebuilt_roller": {"aabb_candidate_pairs": pin_roller_candidates, "intersecting_object_pairs": len(pin_roller_hits), "collisions": pin_roller_hits[:20]},
            "replacement_pin_to_cartridge": {"aabb_candidate_pairs": pin_cartridge_candidates, "intersecting_object_pairs": len(pin_cartridge_hits), "collisions": pin_cartridge_hits[:20]},
            "standoff_to_replacement_pin": {"aabb_candidate_pairs": standoff_pin_candidates, "intersecting_object_pairs": len(standoff_pin_hits), "collisions": standoff_pin_hits[:20]},
        },
        "limitations": [
            "The 72 rollers are rebuilt to the 8.0885 mm bore scenario and all 72 axle proxies are replaced with 7.8885 mm pins; actual axial retention remains undefined.",
            "Tapered standoffs are ideal hollow envelopes and do not include fillets, fasteners, welds, threads, retainers or a bearing seat design.",
            "The standoff-to-cartridge and standoff-to-sideplate contacts are intended interfaces; contact area, attachment and preload are not designed.",
            "The outboard tube end is clipped to the measured sideplate inner-face plane at every inner and outer ring vertex; local plate-edge margin still requires separate review.",
            "The tapered wall and clipped-end plate-edge margins are screening dimensions only and are not strength or fatigue acceptance criteria.",
            "No stress, stiffness, fatigue, buckling, contact pressure, fastener/weld-group, bearing life or nonlinear analysis is included.",
            "The 8.0885 mm bore and 7.8885 mm pin remain an illustrative uniform-load, 150 MPa screening scenario, not a material or hardware selection.",
        ],
        "authorizations": {"bearing_selected": False, "carrier_load_path_validated": False, "loaded_motion_authorized": False, "structural_release": False, "manufacturing_release_authorized": False},
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "scene": report["output_scene"], "dimensions": report["dimensions"], "collisions": {k: v.get("intersecting_object_pairs", v.get("surface_contact_pairs")) for k,v in report["collision_screen"].items() if isinstance(v,dict)}}, indent=2))


if __name__ == "__main__":
    main()
