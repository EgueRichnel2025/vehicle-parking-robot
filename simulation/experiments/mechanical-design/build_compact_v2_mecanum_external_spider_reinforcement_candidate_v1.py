#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a wheel-side external spider reinforcement around the inboard supports.

The scene also updates the roller bores and axle proxies to the inboard support
sizing scenario. All new geometry remains a packaging/fit concept, not a
structural or manufacturing release.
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

SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_standoff_candidate_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_reinforcement_candidate_v1.blend"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_external_spider_reinforcement_candidate_v1.json"
COLLECTION_NAME = "EXTERNAL SPIDER REINFORCEMENT | face-mounted | concept only"
PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT"
ROOT_IDS = {"front_left": 8, "front_right": 13, "rear_left": 18, "rear_right": 23}
REINFORCEMENT_THICKNESS_MM = 2.0
HUB_RING_INNER_RADIUS_MM = 19.6
HUB_RING_OUTER_RADIUS_MM = 22.5
SPOKE_ROOT_RADIUS_MM = 22.0
SPOKE_ROOT_WIDTH_MM = 8.0
SPOKE_TIP_WIDTH_MM = 10.0
PAD_RADIAL_SEMIMINOR_MM = 5.0
PAD_TANGENTIAL_SEMIMAJOR_MM = 5.0 / math.sin(math.radians(45.0))
PAD_SEGMENTS = 48


def load_base_builder():
    path = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py"
    spec = importlib.util.spec_from_file_location("mecanum_external_spider_base_builder", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Mecanum builder helpers from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def make_mesh_object(name, vertices, faces, collection, material, root, role, **props):
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)
    obj.parent = root
    obj["topology_role"] = role
    obj["study_status"] = "PACKAGING_AND_INTERFACE_SCREEN_ONLY_NOT_STRUCTURAL"
    obj["physical_component"] = False
    obj["carrier_load_path_validated"] = False
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    for key, value in props.items():
        obj[key] = value
    return obj


def add_prism_polygon(name, polygon_xz_mm, outer_face_y_mm, side, thickness_mm,
                      collection, material, root, role, **props):
    polygon = [Vector((float(x), float(z))) for x, z in polygon_xz_mm]
    count = len(polygon)
    y0 = side * outer_face_y_mm
    y1 = side * (outer_face_y_mm + thickness_mm)
    vertices = []
    for y in (y0, y1):
        vertices.extend((p.x * 0.001, y * 0.001, p.y * 0.001) for p in polygon)
    faces = [tuple(range(count)), tuple(range(count, 2 * count))[::-1]]
    for i in range(count):
        nxt = (i + 1) % count
        faces.append((i, nxt, count + nxt, count + i))
    return make_mesh_object(name, vertices, faces, collection, material, root, role,
                            reinforcement_thickness_mm=thickness_mm, face_side=side, **props)


def add_elliptical_support_pad(name, centre_xz, radial_direction, tangent_direction,
                               outer_face_y_mm, side, collection, material, root, roller_index, wheel_position):
    centre = Vector(centre_xz)
    radial = Vector(radial_direction).normalized()
    tangent = Vector(tangent_direction).normalized()
    polygon = []
    for index in range(PAD_SEGMENTS):
        angle = 2.0 * math.pi * index / PAD_SEGMENTS
        point = centre + radial * (PAD_RADIAL_SEMIMINOR_MM * math.cos(angle)) + tangent * (PAD_TANGENTIAL_SEMIMAJOR_MM * math.sin(angle))
        polygon.append((point.x, point.y))
    return add_prism_polygon(
        name, polygon, outer_face_y_mm, side, REINFORCEMENT_THICKNESS_MM,
        collection, material, root, "ELLIPTICAL_AXLE_SUPPORT_LOAD_SPREADING_PAD_PROXY",
        pad_radial_semiminor_mm=PAD_RADIAL_SEMIMINOR_MM,
        pad_tangential_semimajor_mm=PAD_TANGENTIAL_SEMIMAJOR_MM,
        roller_index=roller_index, wheel_position=wheel_position,
    )


def add_hub_reinforcement_ring(name, outer_face_y_mm, side, collection, material, root):
    segments = 96
    vertices = []
    # Four rings: outer/inner on the plate-contact and outboard faces.
    for y in (side * outer_face_y_mm, side * (outer_face_y_mm + REINFORCEMENT_THICKNESS_MM)):
        for radius in (HUB_RING_OUTER_RADIUS_MM, HUB_RING_INNER_RADIUS_MM):
            for i in range(segments):
                angle = 2.0 * math.pi * i / segments
                vertices.append((radius * math.cos(angle) * 0.001, y * 0.001, radius * math.sin(angle) * 0.001))
    outer0, inner0, outer1, inner1 = 0, segments, 2 * segments, 3 * segments
    faces = []
    for i in range(segments):
        nxt = (i + 1) % segments
        faces.extend([
            (outer0 + i, outer0 + nxt, outer1 + nxt, outer1 + i),
            (inner0 + i, inner1 + i, inner1 + nxt, inner0 + nxt),
            (outer0 + i, inner0 + i, inner0 + nxt, outer0 + nxt),
            (outer1 + i, outer1 + nxt, inner1 + nxt, inner1 + i),
        ])
    return make_mesh_object(
        name, vertices, faces, collection, material, root,
        "ANNULAR_HUB_LOAD_DISTRIBUTION_RING_PROXY",
        inner_radius_mm=HUB_RING_INNER_RADIUS_MM,
        outer_radius_mm=HUB_RING_OUTER_RADIUS_MM,
        reinforcement_thickness_mm=REINFORCEMENT_THICKNESS_MM,
    )


def aabb(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return tuple(min(p[i] for p in points) for i in range(3)), tuple(max(p[i] for p in points) for i in range(3))


def aabb_overlap(a, b, eps=1e-6):
    a0, a1 = a
    b0, b1 = b
    return all(a0[i] <= b1[i] + eps and b0[i] <= a1[i] + eps for i in range(3))


def surface_screen(first, second):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    second_data = [(obj, aabb(obj), BVHTree.FromObject(obj, depsgraph, epsilon=0.0)) for obj in second]
    candidates = 0
    collisions = []
    for obj in first:
        bounds = aabb(obj)
        tree = BVHTree.FromObject(obj, depsgraph, epsilon=0.0)
        for other, other_bounds, other_tree in second_data:
            if not aabb_overlap(bounds, other_bounds):
                continue
            candidates += 1
            overlap = tree.overlap(other_tree)
            if overlap:
                collisions.append({"first": obj.name, "second": other.name, "surface_intersection_pairs": len(overlap)})
    return candidates, collisions


def main():
    scenario = InboardSupportCartridgeScenario()
    base = load_base_builder()
    base.ROLLER_AXLE_BORE_MM = scenario.roller_bore_diameter_mm
    base.ROLLER_AXLE_PIN_MM = scenario.pin_diameter_mm
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    old_rollers = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER |")]
    old_pins = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER_AXLE_PIN |")]
    plates = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_SIDE_PLATE |")]
    if len(old_rollers) != 72 or len(old_pins) != 72 or len(plates) != 16:
        raise RuntimeError(f"Unexpected base counts: rollers={len(old_rollers)} pins={len(old_pins)} plates={len(plates)}")

    # Replace the old 3.2 mm roller bores and 3 mm through-pins with the inboard sizing scenario.
    roller_metadata = []
    for old in old_rollers:
        name = old.name
        parts = [p.strip() for p in name.split("|")]
        robot, wheel_position, roller_index = parts[1], parts[2], int(parts[3])
        root = old.parent
        collections = list(old.users_collection)
        material = old.data.materials[0] if old.data.materials else None
        if material is None:
            raise RuntimeError(f"Roller has no material: {name}")
        bpy.data.objects.remove(old, do_unlink=True)
        theta = 2.0 * math.pi * roller_index / scenario.roller_count_per_wheel
        _radial, _axis, _cross = base.basis(theta, base.ROLLER_HAND[wheel_position])
        new = base.barrel_mesh(name, theta, base.ROLLER_HAND[wheel_position], material, collections[0])
        new.parent = root
        new["through_bore_diameter_mm"] = scenario.roller_bore_diameter_mm
        new["bore_redesign_scenario"] = "INBOARD_SUPPORT_UNIFORM_LOAD_150MPA_PIN_SIZE"
        roller_metadata.append({"robot_end": robot, "wheel_position": wheel_position, "roller_index": roller_index})

    old_pin_metadata = {}
    for old in old_pins:
        parts = [p.strip() for p in old.name.split("|")]
        key = (parts[1], parts[2], int(parts[3]))
        old_pin_metadata[key] = (old.parent, list(old.users_collection), old.data.materials[0] if old.data.materials else None)
        bpy.data.objects.remove(old, do_unlink=True)

    new_pins = []
    pin_length = 2.0 * (scenario.support_station_mm + scenario.cartridge_axial_width_mm / 2.0)
    for (robot, wheel_position, roller_index), (root, collections, material) in old_pin_metadata.items():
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
        pin.parent = root
        new_pins.append(pin)

    collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(collection)
    material = bpy.data.materials.new("MECANUM | external spider reinforcement | concept proxy")
    material.diffuse_color = (0.78, 0.55, 0.18, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = material.diffuse_color
        shader.inputs["Metallic"].default_value = 0.45
        shader.inputs["Roughness"].default_value = 0.32

    reinforcement_objects = []
    reinforcement_records = []
    plate_outer_faces = []
    support_pad_outer_margins = []
    for robot in ("Front", "Rear"):
        for wheel_position, root_id in ROOT_IDS.items():
            root = bpy.data.objects.get(f"DRIVE_CORNER_ROOT | {robot} | {root_id}")
            if root is None:
                raise KeyError(f"Missing wheel root: {robot} {wheel_position}")
            hand = base.ROLLER_HAND[wheel_position]
            for side in (-1, 1):
                plate_side = "LEFT" if side < 0 else "RIGHT"
                plate = bpy.data.objects.get(f"MECANUM_SIDE_PLATE | {robot} | {wheel_position} | {plate_side}")
                if plate is None:
                    raise KeyError(f"Missing plate: {robot} {wheel_position} {plate_side}")
                y_bounds = [float(v[1]) for v in plate.bound_box]
                outer_face_abs_y = abs(min(y_bounds) if side < 0 else max(y_bounds)) * 1000.0
                plate_outer_faces.append(outer_face_abs_y)
                ring = add_hub_reinforcement_ring(
                    f"{PREFIX}_HUB_RING | {robot} | {wheel_position} | {plate_side}",
                    outer_face_abs_y, side, collection, material, root,
                )
                reinforcement_objects.append(ring)
                for roller_index in range(scenario.roller_count_per_wheel):
                    theta = 2.0 * math.pi * roller_index / scenario.roller_count_per_wheel
                    radial, axis, _cross = base.basis(theta, hand)
                    inner_face_y = outer_face_abs_y - base.SIDE_PLATE_THICKNESS_MM
                    axis_station = side * inner_face_y / (hand * math.sin(base.GAMMA))
                    support_centre = radial * scenario.roller_centreline_radius_mm + axis * axis_station
                    centre_xz = Vector((support_centre.x, support_centre.z))
                    radial_direction = centre_xz.normalized()
                    tangent_direction = Vector((axis.x, axis.z)).normalized()
                    centre_radius = centre_xz.length
                    pad = add_elliptical_support_pad(
                        f"{PREFIX}_SUPPORT_PAD | {robot} | {wheel_position} | {roller_index:02d} | {plate_side}",
                        (centre_xz.x, centre_xz.y), radial_direction, tangent_direction,
                        outer_face_abs_y, side, collection, material, root,
                        roller_index, wheel_position,
                    )
                    reinforcement_objects.append(pad)
                    # Radial arm runs from the central ring to the inboard edge of the ellipse.
                    arm_start_radius = SPOKE_ROOT_RADIUS_MM
                    arm_end_radius = centre_radius - (PAD_RADIAL_SEMIMINOR_MM - 1.0)
                    start = radial_direction * arm_start_radius
                    end = radial_direction * arm_end_radius
                    half_start = tangent_direction * (SPOKE_ROOT_WIDTH_MM / 2.0)
                    half_end = tangent_direction * (SPOKE_TIP_WIDTH_MM / 2.0)
                    polygon = [
                        (start.x - half_start.x, start.y - half_start.y),
                        (start.x + half_start.x, start.y + half_start.y),
                        (end.x + half_end.x, end.y + half_end.y),
                        (end.x - half_end.x, end.y - half_end.y),
                    ]
                    arm = add_prism_polygon(
                        f"{PREFIX}_RADIAL_ARM | {robot} | {wheel_position} | {roller_index:02d} | {plate_side}",
                        polygon, outer_face_abs_y, side, REINFORCEMENT_THICKNESS_MM,
                        collection, material, root, "RADIAL_LOAD_DISTRIBUTION_ARM_PROXY",
                        roller_index=roller_index, wheel_position=wheel_position,
                        root_width_mm=SPOKE_ROOT_WIDTH_MM, tip_width_mm=SPOKE_TIP_WIDTH_MM,
                        start_radius_mm=arm_start_radius, end_radius_mm=arm_end_radius,
                    )
                    reinforcement_objects.append(arm)
                    support_pad_outer_margins.append(base.SIDE_PLATE_OUTER_RADIUS_MM - (centre_radius + PAD_RADIAL_SEMIMINOR_MM))
                reinforcement_records.append({"robot_end": robot, "wheel_position": wheel_position, "side": plate_side, "radial_arms": 9, "elliptical_support_pads": 9, "hub_rings": 1})

    bpy.context.view_layer.update()
    rollers = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_ROLLER |")]
    hubs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_HOLLOW_HUB_SLEEVE |")]
    cartridges = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |")]
    standoffs = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_INBOARD_AXIAL_STANDOFF |")]
    sideplates = [o for o in scene.objects if o.type == "MESH" and o.name.startswith("MECANUM_SIDE_PLATE |")]
    obstacles = rollers + hubs + cartridges + standoffs + new_pins
    structure_candidates, structure_hits = surface_screen(reinforcement_objects, obstacles)
    pin_candidates, pin_hits = surface_screen(new_pins, rollers)

    local_outer_radius = max(
        math.hypot(float(v.co.x), float(v.co.z)) * 1000.0
        for obj in reinforcement_objects for v in obj.data.vertices
    )
    outer_diameter = 2.0 * local_outer_radius
    axial_width = 2.0 * (max(plate_outer_faces) + REINFORCEMENT_THICKNESS_MM)
    status = "EXTERNAL_SPIDER_FITS_ROLLER_HUB_ENVELOPES_WITHIN_AXIAL_PACKAGE_EDGE_MARGIN_TIGHT" if not structure_hits and not pin_hits and outer_diameter <= 2.0 * scenario.tread_envelope_radius_mm and axial_width <= 44.0 else "EXTERNAL_SPIDER_GEOMETRY_REQUIRES_REDESIGN"
    scene["study"] = "compact_v2_mecanum_external_spider_reinforcement_candidate_v1"
    scene["study_status"] = status
    scene["roller_bore_redesign_mm"] = scenario.roller_bore_diameter_mm
    scene["roller_pin_redesign_mm"] = scenario.pin_diameter_mm
    scene["external_spider_reinforcement_thickness_mm"] = REINFORCEMENT_THICKNESS_MM
    scene["structural_release"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "audit": "compact_v2_mecanum_external_spider_reinforcement_candidate_v1",
        "status": status,
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "geometry": {
            "wheel_assemblies": 8,
            "rollers": len(rollers),
            "roller_bore_diameter_mm": scenario.roller_bore_diameter_mm,
            "roller_pin_diameter_mm": scenario.pin_diameter_mm,
            "roller_pin_length_mm": pin_length,
            "roller_support_span_mm": scenario.support_span_mm,
            "cartridges": len(cartridges),
            "axial_standoffs": len(standoffs),
            "new_axle_pins": len(new_pins),
            "reinforcement_components": len(reinforcement_objects),
            "hub_rings": 16,
            "radial_arms": 144,
            "elliptical_support_pads": 144,
            "reinforcement_thickness_mm": REINFORCEMENT_THICKNESS_MM,
            "hub_ring_inner_radius_mm": HUB_RING_INNER_RADIUS_MM,
            "hub_ring_outer_radius_mm": HUB_RING_OUTER_RADIUS_MM,
            "support_pad_radial_semiminor_mm": PAD_RADIAL_SEMIMINOR_MM,
            "support_pad_tangential_semimajor_mm": PAD_TANGENTIAL_SEMIMAJOR_MM,
            "minimum_support_pad_centerline_radial_margin_mm": min(support_pad_outer_margins),
            "actual_reinforcement_radial_overshoot_beyond_tread_envelope_mm": max(0.0, local_outer_radius - scenario.tread_envelope_radius_mm),
            "reinforcement_outer_envelope_passes": outer_diameter <= 2.0 * scenario.tread_envelope_radius_mm,
            "maximum_reinforcement_outer_diameter_mm": outer_diameter,
            "nominal_tread_envelope_diameter_mm": 2.0 * scenario.tread_envelope_radius_mm,
            "radial_clearance_to_tread_envelope_mm": scenario.tread_envelope_radius_mm - local_outer_radius,
            "total_axial_wheel_width_mm": axial_width,
            "axial_packaging_limit_mm": 44.0,
            "remaining_axial_margin_mm": 44.0 - axial_width,
            "sideplate_thickness_mm": base.SIDE_PLATE_THICKNESS_MM,
        },
        "wheel_layout": reinforcement_records,
        "collision_screen": {
            "method": "world-space AABB broad phase followed by Blender BVHTree surface-overlap test",
            "reinforcement_to_existing_mecanum_components": {
                "aabb_candidate_pairs": structure_candidates,
                "surface_intersection_object_pairs": len(structure_hits),
                "collisions": structure_hits[:50],
                "scope": "72 re-bored rollers, 8 hubs, 144 cartridges, 144 axial standoffs and 72 replacement pins; sideplate face contacts are intentional and screened separately as interfaces",
            },
            "replacement_pin_to_rebored_roller": {
                "aabb_candidate_pairs": pin_candidates,
                "surface_intersection_object_pairs": len(pin_hits),
                "collisions": pin_hits[:50],
            },
            "sideplate_contact_interfaces": {"expected_reinforcement_to_plate_contacts": 16, "one_external_spider_per_side_per_wheel": True},
        },
        "known_interface_gaps": [
            "The original 3.2 mm roller-pin holes in the side plates remain unchanged and are not used as the inboard pin supports.",
            "Axial standoff feet contact the inner plate faces; external reinforcement pads lie on the opposite face at the projected contact footprint. Bonding, fasteners or other attachment details are not modelled.",
            "Axial retention of the new roller pins at the cartridge envelopes is undefined.",
        ],
        "limitations": [
            "The external spider is represented by overlapping ring, radial-arm and elliptical-pad envelope meshes, not a production-ready single-piece part.",
            "The 2 mm reinforcement thickness, 8/10 mm arm widths and ring radii are packaging assumptions, not strength-derived dimensions.",
            "The 0.29 mm outer-edge margin remains below the earlier 3 mm geometric reference; the pad is deliberately contained within the existing 43.7 mm plate radius and does not repair this margin.",
            "No plate bending, stress concentration, local bearing, fastener/weld group, fatigue, buckling, stiffness, bearing-life or nonlinear contact calculations have been performed.",
            "No material, bearing, pin retention method, lubrication method or manufacturing process is selected.",
        ],
        "authorizations": {"bearing_selected": False, "carrier_load_path_validated": False, "loaded_motion_authorized": False, "structural_release": False, "manufacturing_release_authorized": False},
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "scene": report["output_scene"], "geometry": report["geometry"], "collisions": {k: v["surface_intersection_object_pairs"] for k,v in report["collision_screen"].items() if isinstance(v,dict) and "surface_intersection_object_pairs" in v}}, indent=2))
    if status == "EXTERNAL_SPIDER_GEOMETRY_REQUIRES_REDESIGN":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
