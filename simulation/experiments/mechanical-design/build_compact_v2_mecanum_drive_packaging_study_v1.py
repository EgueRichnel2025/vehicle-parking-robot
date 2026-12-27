#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate 8-wheel Mecanum packaging study for compact V2.

This Blender scene retains the previous compact V2 traction-continuity variant
as hidden reference geometry, and adds a 9-roller 45-degree barrel-roller wheel
candidate, two drilled side plates, a hollow hub sleeve and Ø3 axle-pin proxies
at each of the eight drive corners.

The roller profile follows the published barrel approximation
rho(s)=sqrt(R^2-s^2*sin(gamma)^2)-d. Geometry is schematic; no bearing, material,
roller retention, motor/gearbox output design, torque or fabrication tolerances
are selected. The side-plate layout exceeds the previous 44mm wheel envelope.

Run from repository root:
    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.mobility.layout import ROLLER_HAND_BY_WHEEL, WHEEL_ORDER, WHEEL_POSITION_SIGNS
from src.mobility.compact_v2_mecanum_geometry import (
    MECANUM_ROLLER_COUNT, MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM,
    MECANUM_ROLLER_SKEW_ANGLE_DEG,
    MECANUM_TREAD_ENVELOPE_RADIUS_MM, MECANUM_ROLLER_Y_HALF_SPAN_MM,
    MECANUM_ROLLER_AXLE_BORE_MM, MECANUM_ROLLER_AXLE_PIN_MM,
    MECANUM_SIDE_PLATE_THICKNESS_MM, MECANUM_SIDE_PLATE_OUTER_RADIUS_MM,
    MECANUM_HUB_SLEEVE_OUTER_RADIUS_MM, MECANUM_HUB_SLEEVE_INNER_RADIUS_MM,
    COMPACT_V2_MECANUM_HALF_LENGTH_M, COMPACT_V2_MECANUM_HALF_WIDTH_M,
)

SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_drive_continuity_study_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_packaging_study_v1.blend"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_drive_packaging_study_v1.json"
OUTPUT_RENDER = ROOT / "assets/renders/compact_v2_mecanum_drive_packaging_study_v1/front_left_mecanum_wheel.png"
MM = 0.001
GAMMA = math.radians(MECANUM_ROLLER_SKEW_ANGLE_DEG)
ROLLER_COUNT = MECANUM_ROLLER_COUNT
ROLLER_RADIUS_CENTRE_MM = MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM
ROLLER_WHEEL_ENVELOPE_RADIUS_MM = MECANUM_TREAD_ENVELOPE_RADIUS_MM
ROLLER_CENTRELINE_RADIUS_MM = ROLLER_WHEEL_ENVELOPE_RADIUS_MM - ROLLER_RADIUS_CENTRE_MM
ROLLER_Y_HALF_SPAN_MM = MECANUM_ROLLER_Y_HALF_SPAN_MM
ROLLER_LENGTH_MM = 2.0 * ROLLER_Y_HALF_SPAN_MM / math.sin(GAMMA)
ROLLER_CORE_HALF_EXTENT_MM = max(
    abs(s * math.sin(GAMMA)) + barrel_radius * math.cos(GAMMA)
    for s in [(-ROLLER_LENGTH_MM / 2.0) + ROLLER_LENGTH_MM * i / 400.0 for i in range(401)]
    for barrel_radius in [max(0.0, math.sqrt(ROLLER_WHEEL_ENVELOPE_RADIUS_MM ** 2 - (s * math.sin(GAMMA)) ** 2) - ROLLER_CENTRELINE_RADIUS_MM)]
)
ROLLER_AXLE_BORE_MM = MECANUM_ROLLER_AXLE_BORE_MM
ROLLER_AXLE_PIN_MM = MECANUM_ROLLER_AXLE_PIN_MM
ROLLER_STATIONS = 24
ROLLER_CIRCUMFERENTIAL_SEGMENTS = 24
ROLLER_HAND = dict(ROLLER_HAND_BY_WHEEL)
WHEEL_POSITIONS = tuple(
    (name, x_sign * COMPACT_V2_MECANUM_HALF_LENGTH_M, y_sign * COMPACT_V2_MECANUM_HALF_WIDTH_M)
    for name, (x_sign, y_sign) in WHEEL_POSITION_SIGNS.items()
)
SIDE_PLATE_THICKNESS_MM = MECANUM_SIDE_PLATE_THICKNESS_MM
SIDE_PLATE_OUTER_RADIUS_MM = MECANUM_SIDE_PLATE_OUTER_RADIUS_MM
SIDE_PLATE_HUB_BORE_RADIUS_MM = 19.1
SIDE_PLATE_CENTRE_Y_MM = ROLLER_CORE_HALF_EXTENT_MM + SIDE_PLATE_THICKNESS_MM / 2.0
HUB_SLEEVE_OUTER_RADIUS_MM = MECANUM_HUB_SLEEVE_OUTER_RADIUS_MM
HUB_SLEEVE_INNER_RADIUS_MM = MECANUM_HUB_SLEEVE_INNER_RADIUS_MM
HUB_SLEEVE_LENGTH_MM = 2.0 * ROLLER_CORE_HALF_EXTENT_MM
PIN_EXTENSION_MM = 0.5


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def mat(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, roughness: float = 0.4) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.diffuse_color = rgba
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return material


def tag(obj: bpy.types.Object, role: str, **metadata: Any) -> None:
    obj["study_status"] = "PACKAGING_STUDY_ONLY_NOT_RELEASED"
    obj["physical_component"] = False
    obj["dimensioned_for_fabrication"] = False
    obj["structural_release"] = False
    obj["bearing_design_approved"] = False
    obj["manufacturing_release_authorized"] = False
    obj["topology_role"] = role
    for key, value in metadata.items():
        obj[key] = value


def recalc_normals(mesh: bpy.types.Mesh) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def add_mesh(name: str, vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]], collection: bpy.types.Collection, material: bpy.types.Material, role: str, **metadata: Any) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_MESH")
    # All builder geometry inputs are expressed in millimetres; the vehicle
    # reference scene uses metres as Blender scene units.
    mesh.from_pydata([tuple(float(value) * MM for value in vertex) for vertex in vertices], [], faces)
    mesh.update()
    recalc_normals(mesh)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)
    tag(obj, role, **metadata)
    return obj


def basis(theta: float, hand: int) -> tuple[Vector, Vector, Vector]:
    radial = Vector((math.cos(theta), 0.0, math.sin(theta)))
    tangent = Vector((-math.sin(theta), 0.0, math.cos(theta)))
    axis = tangent * math.cos(GAMMA) + Vector((0.0, hand * math.sin(GAMMA), 0.0))
    cross = tangent * (-hand * math.sin(GAMMA)) + Vector((0.0, math.cos(GAMMA), 0.0))
    return radial, axis, cross


def barrel_profile_radius(s: float) -> float:
    radicand = ROLLER_WHEEL_ENVELOPE_RADIUS_MM ** 2 - (s * math.sin(GAMMA)) ** 2
    if radicand <= 0.0:
        return -1.0
    return math.sqrt(radicand) - ROLLER_CENTRELINE_RADIUS_MM


def barrel_mesh(name: str, theta: float, hand: int, material: bpy.types.Material, collection: bpy.types.Collection) -> bpy.types.Object:
    radial, axis, cross = basis(theta, hand)
    half_length = ROLLER_LENGTH_MM / 2.0
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    segment_count = ROLLER_CIRCUMFERENTIAL_SEGMENTS
    station_count = ROLLER_STATIONS
    inner_radius = ROLLER_AXLE_BORE_MM / 2.0

    # Two rings per axial station: barrel outside and through-bore inside.
    for station in range(station_count + 1):
        s = -half_length + 2.0 * half_length * station / station_count
        outside_radius = barrel_profile_radius(s)
        if outside_radius <= inner_radius + 0.75:
            raise ValueError(f"Barrel wall too thin at s={s:.3f}mm: rho={outside_radius:.3f}mm")
        centre = radial * ROLLER_CENTRELINE_RADIUS_MM + axis * s
        for surface_radius in (outside_radius, inner_radius):
            for index in range(segment_count):
                phi = 2.0 * math.pi * index / segment_count
                point = centre + surface_radius * (cross * math.cos(phi) + radial * math.sin(phi))
                vertices.append(tuple(point))

    outer_base = 0
    inner_base = segment_count
    ring_stride = 2 * segment_count
    for station in range(station_count):
        base0 = station * ring_stride
        base1 = (station + 1) * ring_stride
        for index in range(segment_count):
            nxt = (index + 1) % segment_count
            # Outside shell.
            faces.append((base0 + outer_base + index,
                          base0 + outer_base + nxt,
                          base1 + outer_base + nxt,
                          base1 + outer_base + index))
            # Inside bore shell, reverse winding.
            faces.append((base0 + inner_base + index,
                          base1 + inner_base + index,
                          base1 + inner_base + nxt,
                          base0 + inner_base + nxt))

    for index in range(segment_count):
        nxt = (index + 1) % segment_count
        first = 0
        last = station_count * ring_stride
        # Closed annular ends.
        faces.append((first + index, first + inner_base + index,
                      first + inner_base + nxt, first + nxt))
        faces.append((last + index, last + nxt,
                      last + inner_base + nxt, last + inner_base + index))

    obj = add_mesh(name, vertices, faces, collection, material, "HOLLOW_BARREL_MECANUM_ROLLER_PROXY",
                   roller_index=int(name.rsplit("|", 1)[-1].strip()), roller_angle_deg=45.0,
                   barrel_radius_centre_mm=ROLLER_RADIUS_CENTRE_MM,
                   barrel_radius_end_mm=barrel_profile_radius(half_length),
                   roller_axis_length_mm=ROLLER_LENGTH_MM,
                   through_bore_diameter_mm=ROLLER_AXLE_BORE_MM,
                   roller_hand="LEFT" if hand < 0 else "RIGHT")
    return obj


def cylinder_mesh_along_axis(name: str, centre: Vector, axis: Vector, radius_mm: float, length_mm: float,
                             segments: int, collection: bpy.types.Collection, material: bpy.types.Material,
                             role: str, **metadata: Any) -> bpy.types.Object:
    unit_axis = axis.normalized()
    reference = Vector((0.0, 0.0, 1.0))
    if abs(unit_axis.dot(reference)) > 0.95:
        reference = Vector((1.0, 0.0, 0.0))
    u = unit_axis.cross(reference).normalized()
    v = unit_axis.cross(u).normalized()
    vertices = []
    for side in (-1.0, +1.0):
        ring_center = centre + unit_axis * (side * length_mm / 2.0)
        for index in range(segments):
            phi = 2.0 * math.pi * index / segments
            p = ring_center + (radius_mm * math.cos(phi)) * u + (radius_mm * math.sin(phi)) * v
            vertices.append(tuple(p))
    faces = []
    for index in range(segments):
        nxt = (index + 1) % segments
        faces.append((index, nxt, segments + nxt, segments + index))
    faces.append(tuple(range(segments - 1, -1, -1)))
    faces.append(tuple(segments + index for index in range(segments)))
    return add_mesh(name, vertices, faces, collection, material, role, **metadata)


def annular_plate_mesh(name: str, centre_y: float, outer_radius: float, inner_radius: float,
                       thickness: float, collection: bpy.types.Collection,
                       material: bpy.types.Material, roller_holes: list[tuple[Vector, Vector]],
                       cutter_material: bpy.types.Material) -> bpy.types.Object:
    segments = 96
    y0, y1 = centre_y - thickness / 2.0, centre_y + thickness / 2.0
    vertices: list[tuple[float, float, float]] = []
    # Outer bottom, outer top, inner bottom, inner top.
    for y, radius in ((y0, outer_radius), (y1, outer_radius), (y0, inner_radius), (y1, inner_radius)):
        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            vertices.append((radius * math.cos(angle), y, radius * math.sin(angle)))
    outer0, outer1, inner0, inner1 = 0, segments, 2 * segments, 3 * segments
    faces: list[tuple[int, ...]] = []
    for index in range(segments):
        nxt = (index + 1) % segments
        faces.append((outer0 + index, outer0 + nxt, outer1 + nxt, outer1 + index))
        faces.append((inner0 + index, inner1 + index, inner1 + nxt, inner0 + nxt))
        faces.append((outer1 + index, outer1 + nxt, inner1 + nxt, inner1 + index))
        faces.append((outer0 + index, inner0 + index, inner0 + nxt, outer0 + nxt))
    maximum_hole_centre_radius = max(math.hypot(float(centre.x), float(centre.z)) for centre, _ in roller_holes)
    minimum_hole_to_outer_edge_ligament = outer_radius - maximum_hole_centre_radius - 1.6
    plate = add_mesh(name, vertices, faces, collection, material, "MECANUM_SIDE_PLATE_PROXY",
                     outer_diameter_mm=2.0 * outer_radius,
                     central_clearance_bore_mm=2.0 * inner_radius,
                     plate_thickness_mm=thickness,
                     roller_axle_holes=len(roller_holes),
                     roller_axle_hole_diameter_mm=3.2,
                     maximum_hole_centre_radius_mm=maximum_hole_centre_radius,
                     minimum_hole_to_outer_edge_ligament_mm=minimum_hole_to_outer_edge_ligament)

    # A single disconnected cutter mesh performs nine exact diagonal bore cuts.
    cutter_vertices: list[tuple[float, float, float]] = []
    cutter_faces: list[tuple[int, ...]] = []
    cutter_segments = 20
    cutter_length = thickness / math.sin(GAMMA) + 1.4
    for centre, axis in roller_holes:
        unit_axis = axis.normalized()
        reference = Vector((0.0, 0.0, 1.0))
        if abs(unit_axis.dot(reference)) > 0.95:
            reference = Vector((1.0, 0.0, 0.0))
        u = unit_axis.cross(reference).normalized()
        v = unit_axis.cross(u).normalized()
        base = len(cutter_vertices)
        for end in (-1.0, +1.0):
            ring_centre = centre + unit_axis * (end * cutter_length / 2.0)
            for index in range(cutter_segments):
                phi = 2.0 * math.pi * index / cutter_segments
                point = ring_centre + 1.6 * math.cos(phi) * u + 1.6 * math.sin(phi) * v
                cutter_vertices.append(tuple(point))
        for index in range(cutter_segments):
            nxt = (index + 1) % cutter_segments
            cutter_faces.append((base + index, base + nxt,
                                 base + cutter_segments + nxt, base + cutter_segments + index))
        cutter_faces.append(tuple(base + index for index in range(cutter_segments)))
        cutter_faces.append(tuple(base + cutter_segments + index for index in range(cutter_segments)))
    cutter = add_mesh(name + "__HOLE_CUTTER_TEMP", cutter_vertices, cutter_faces,
                      collection, cutter_material, "TEMPORARY_SIDE_PLATE_BORE_CUTTER")
    modifier = plate.modifiers.new("NINE_DIAGONAL_ROLLER_AXLE_HOLES_EXACT", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.context.view_layer.objects.active = plate
    plate.select_set(True)
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    plate.select_set(False)
    if "FINISHED" not in result:
        raise RuntimeError(f"Failed side plate Boolean for {name}")
    cutter_mesh = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    if cutter_mesh.users == 0:
        bpy.data.meshes.remove(cutter_mesh)
    return plate


def annular_sleeve(name: str, outer_radius: float, inner_radius: float, length: float,
                   collection: bpy.types.Collection, material: bpy.types.Material) -> bpy.types.Object:
    segments = 96
    y0, y1 = -length / 2.0, length / 2.0
    vertices = []
    for y, radius in ((y0, outer_radius), (y1, outer_radius), (y0, inner_radius), (y1, inner_radius)):
        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            vertices.append((radius * math.cos(angle), y, radius * math.sin(angle)))
    outer0, outer1, inner0, inner1 = 0, segments, 2 * segments, 3 * segments
    faces = []
    for index in range(segments):
        nxt = (index + 1) % segments
        faces.extend((
            (outer0 + index, outer0 + nxt, outer1 + nxt, outer1 + index),
            (inner0 + index, inner1 + index, inner1 + nxt, inner0 + nxt),
            (outer1 + index, outer1 + nxt, inner1 + nxt, inner1 + index),
            (outer0 + index, inner0 + index, inner0 + nxt, outer0 + nxt),
        ))
    return add_mesh(name, vertices, faces, collection, material, "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
                    outside_diameter_mm=2 * outer_radius,
                    bore_diameter_mm=2 * inner_radius,
                    length_mm=length,
                    diametral_clearance_to_output_shaft_mm=2 * inner_radius - 22.0)


def render_corner(scene: bpy.types.Scene, visible: set[bpy.types.Object], output_path: Path, target: Vector) -> None:
    saved = {obj: obj.hide_render for obj in scene.objects}
    for obj in scene.objects:
        obj.hide_render = obj not in visible
    bpy.ops.object.camera_add(location=target + Vector((0.17, 0.20, 0.15)))
    camera = bpy.context.object
    camera.name = "MECANUM_STUDY_CAMERA"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.21
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = False
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (0.035, 0.045, 0.06)
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(output_path)
    bpy.ops.render.render(write_still=True)
    scene.camera = None
    bpy.data.objects.remove(camera, do_unlink=True)
    for obj, hidden in saved.items():
        obj.hide_render = hidden


def main() -> None:
    if not SOURCE_SCENE.is_file():
        raise FileNotFoundError(SOURCE_SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    bpy.context.view_layer.update()
    source_hash = sha256_file(SOURCE_SCENE)

    study_collection = bpy.data.collections.new("04 | Mecanum 9-barrel roller packaging study | eight corners")
    bpy.context.scene.collection.children.link(study_collection)
    materials = {
        "roller": mat("MECANUM | Barrel roller | elastomer proxy", (0.16, 0.20, 0.24, 1.0), 0.0, 0.78),
        "plate": mat("MECANUM | Side plate | alloy proxy", (0.52, 0.60, 0.68, 1.0), 0.78, 0.28),
        "hub": mat("MECANUM | Hollow hub sleeve | alloy proxy", (0.72, 0.43, 0.10, 1.0), 0.72, 0.28),
        "pin": mat("MECANUM | Roller axle pin | steel proxy", (0.80, 0.82, 0.84, 1.0), 0.86, 0.22),
        "cutter": mat("TEMP | Boolean cutter", (1.0, 0.0, 1.0, 1.0), 0.0, 0.5),
    }

    scene = bpy.context.scene
    corner_records = []
    visible_for_render: set[bpy.types.Object] = set()
    render_target = None
    roller_half_length = ROLLER_LENGTH_MM / 2.0
    roller_end_radius = barrel_profile_radius(roller_half_length)
    plate_inner_face_y = SIDE_PLATE_CENTRE_Y_MM - SIDE_PLATE_THICKNESS_MM / 2.0
    plate_outer_face_y = SIDE_PLATE_CENTRE_Y_MM + SIDE_PLATE_THICKNESS_MM / 2.0

    for robot in ("Front", "Rear"):
        robot_collection = bpy.data.collections.new(f"{robot} | Four Mecanum wheel assemblies")
        study_collection.children.link(robot_collection)
        for wheel_position, x, y in WHEEL_POSITIONS:
            root_name = f"DRIVE_CORNER_ROOT | {robot} | {dict(zip([p[0] for p in WHEEL_POSITIONS], [8,13,18,23]))[wheel_position]}"
            root = bpy.data.objects.get(root_name)
            if root is None:
                raise KeyError(f"Missing continuity-study drive root {root_name}")
            corner_collection = bpy.data.collections.new(f"{robot} | {wheel_position} | Mecanum X pattern")
            robot_collection.children.link(corner_collection)
            hand = ROLLER_HAND[wheel_position]
            roller_objects = []
            roller_bases: list[tuple[Vector, Vector, Vector]] = []
            for index in range(ROLLER_COUNT):
                theta = 2.0 * math.pi * index / ROLLER_COUNT
                base = basis(theta, hand)
                roller_bases.append(base)
                roller = barrel_mesh(f"MECANUM_ROLLER | {robot} | {wheel_position} | {index:02d}",
                                     theta, hand, materials["roller"], corner_collection)
                roller.parent = root
                roller_objects.append(roller)

            # Roller axle line positions at the centre plane of the side plates.
            side_holes: dict[int, list[tuple[Vector, Vector]]] = {-1: [], +1: []}
            for theta, (radial, axis, cross) in zip(
                [2.0 * math.pi * index / ROLLER_COUNT for index in range(ROLLER_COUNT)], roller_bases
            ):
                for side in (-1, +1):
                    s_centre = side * SIDE_PLATE_CENTRE_Y_MM / (hand * math.sin(GAMMA))
                    centre = radial * ROLLER_CENTRELINE_RADIUS_MM + axis * s_centre
                    side_holes[side].append((centre, axis))

            side_plates = []
            for side in (-1, +1):
                plate_name = f"MECANUM_SIDE_PLATE | {robot} | {wheel_position} | {'LEFT' if side < 0 else 'RIGHT'}"
                plate = annular_plate_mesh(
                    plate_name,
                    side * SIDE_PLATE_CENTRE_Y_MM,
                    SIDE_PLATE_OUTER_RADIUS_MM,
                    SIDE_PLATE_HUB_BORE_RADIUS_MM,
                    SIDE_PLATE_THICKNESS_MM,
                    corner_collection,
                    materials["plate"],
                    side_holes[side],
                    materials["cutter"],
                )
                plate.parent = root
                side_plates.append(plate)

            hub = annular_sleeve(
                f"MECANUM_HOLLOW_HUB_SLEEVE | {robot} | {wheel_position}",
                HUB_SLEEVE_OUTER_RADIUS_MM,
                HUB_SLEEVE_INNER_RADIUS_MM,
                HUB_SLEEVE_LENGTH_MM,
                corner_collection,
                materials["hub"],
            )
            hub.parent = root

            pins = []
            pin_half_length = (SIDE_PLATE_CENTRE_Y_MM + SIDE_PLATE_THICKNESS_MM / 2.0) / math.sin(GAMMA) + PIN_EXTENSION_MM
            pin_length = 2.0 * pin_half_length
            for index, (theta, (radial, axis, cross)) in enumerate(zip(
                [2.0 * math.pi * i / ROLLER_COUNT for i in range(ROLLER_COUNT)], roller_bases
            )):
                pin_centre = radial * ROLLER_CENTRELINE_RADIUS_MM
                pin = cylinder_mesh_along_axis(
                    f"MECANUM_ROLLER_AXLE_PIN | {robot} | {wheel_position} | {index:02d}",
                    pin_centre,
                    axis,
                    ROLLER_AXLE_PIN_MM / 2.0,
                    pin_length,
                    20,
                    corner_collection,
                    materials["pin"],
                    "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
                    pin_diameter_mm=ROLLER_AXLE_PIN_MM,
                    pin_length_mm=pin_length,
                    roller_index=index,
                    diametral_clearance_to_roller_bore_mm=ROLLER_AXLE_BORE_MM - ROLLER_AXLE_PIN_MM,
                    axial_retention_defined=False,
                )
                pin.parent = root
                pins.append(pin)

            # Hide old smooth wheel and hub ring in this candidate scene only.
            old_wheel_name = f"DRIVE_WHEEL_RING | {robot} | {dict(zip([p[0] for p in WHEEL_POSITIONS], [8,13,18,23]))[wheel_position]}"
            old_hub_name = f"WHEEL_HUB_RING | {robot} | {dict(zip([p[0] for p in WHEEL_POSITIONS], [8,13,18,23]))[wheel_position]}"
            for old_name in (old_wheel_name, old_hub_name):
                old = bpy.data.objects.get(old_name)
                if old is not None:
                    old.hide_set(True)
                    old.hide_render = True
                    old["preserved_hidden_reference"] = True

            for obj in roller_objects + side_plates + [hub] + pins:
                tag(obj,
                    obj.get("topology_role", "MECANUM_PROXY"),
                    wheel_position=wheel_position,
                    robot=robot.lower(),
                    handedness="LEFT" if hand < 0 else "RIGHT",
                    architecture_selection="NOT_SELECTED",
                    physical_component=False)

            roller_width_bounds = []
            for obj in roller_objects:
                points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
                roller_width_bounds.extend([point.y * 1000.0 for point in points])
            roller_core_width = max(roller_width_bounds) - min(roller_width_bounds)
            full_width = 2.0 * plate_outer_face_y
            corner_records.append({
                "robot": robot.lower(),
                "wheel_position": wheel_position,
                "handedness": "LEFT" if hand < 0 else "RIGHT",
                "wheel_centre_xy_m": {"x": x, "y": y},
                "kinematic_coefficients": {
                    "vx": 1.0,
                    "vy": -float(hand),
                    "yaw_rate": -(y + hand * x),
                    "equation": "r * omega_y = vx - hand * vy - (y + hand * x) * yaw_rate",
                },
                "object_names": {
                    "rollers": [obj.name for obj in roller_objects],
                    "side_plates": [obj.name for obj in side_plates],
                    "hub_sleeve": hub.name,
                    "roller_pins": [obj.name for obj in pins],
                },
                "geometry_mm": {
                    "roller_count": ROLLER_COUNT,
                    "roller_centre_radius_mm": ROLLER_RADIUS_CENTRE_MM,
                    "roller_end_radius_mm": roller_end_radius,
                    "roller_wheel_envelope_radius_mm": ROLLER_WHEEL_ENVELOPE_RADIUS_MM,
                    "roller_axis_length_mm": ROLLER_LENGTH_MM,
                    "roller_axial_core_width_mm": roller_core_width,
                    "side_plate_outer_diameter_mm": 2.0 * SIDE_PLATE_OUTER_RADIUS_MM,
                    "side_plate_thickness_mm": SIDE_PLATE_THICKNESS_MM,
                    "hub_sleeve_outer_diameter_mm": 2.0 * HUB_SLEEVE_OUTER_RADIUS_MM,
                    "hub_sleeve_bore_diameter_mm": 2.0 * HUB_SLEEVE_INNER_RADIUS_MM,
                    "complete_wheel_axial_width_mm": full_width,
                    "current_smooth_wheel_envelope_width_mm": 44.0,
                    "axial_width_excess_vs_current_mm": full_width - 44.0,
            "outer_diameter_excess_vs_current_mm": 2.0 * SIDE_PLATE_OUTER_RADIUS_MM - 90.0,
                    "side_plate_inner_face_y_mm": plate_inner_face_y,
                    "side_plate_outer_face_y_mm": plate_outer_face_y,
                    "roller_axle_pin_diameter_mm": ROLLER_AXLE_PIN_MM,
                    "roller_bore_diameter_mm": ROLLER_AXLE_BORE_MM,
                },
                "scope": {
                    "physical_component": False,
                    "bearing_selected": False,
                    "roller_material_selected": False,
                    "side_plate_mounting_selected": False,
                    "hub_to_side_plate_fastening_selected": False,
                    "roller_axle_retention_selected": False,
                    "motor_gearbox_selected": False,
                    "traction_load_capacity_verified": False,
                    "manufacturing_release": False,
                },
            })
            if robot == "Front" and wheel_position == "front_left":
                render_target = root.matrix_world.translation.copy()
                visible_for_render.update((root, *roller_objects, *side_plates, hub, *pins))

    scene = bpy.context.scene
    scene["study"] = "compact_v2_mecanum_drive_packaging_study_v1"
    scene["status"] = "GEOMETRY_PACKAGING_STUDY_ONLY_NOT_RELEASED"
    scene["mecanum_pattern"] = "X_PATTERN_FL_RR_LEFT_FR_RL_RIGHT"
    scene["wheel_count"] = 8
    scene["roller_count_per_wheel"] = ROLLER_COUNT
    scene["roller_profile_reference"] = "BARREL_APPROXIMATION_RHO_SQRT_R2_MINUS_S_SIN_GAMMA2_MINUS_D"
    scene["current_44mm_wheel_width_exceeded"] = True
    scene["manufacturing_release_authorized"] = False
    scene["loaded_motion_authorized"] = False
    scene["vehicle_lifting_authorized"] = False

    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_RENDER.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    render_corner(scene, visible_for_render, OUTPUT_RENDER, render_target)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "case": "compact_v2_mecanum_drive_packaging_study_v1",
        "status": "MECANUM_GEOMETRY_VARIANT_BUILT_PENDING_INDEPENDENT_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "output_render": str(OUTPUT_RENDER.relative_to(ROOT)),
        "units": "mm",
        "design_basis": {
            "roller_count_per_wheel": ROLLER_COUNT,
            "roller_skew_angle_deg": 45.0,
            "roller_radius_at_midspan_mm": ROLLER_RADIUS_CENTRE_MM,
            "wheel_envelope_radius_parameter_mm": ROLLER_WHEEL_ENVELOPE_RADIUS_MM,
            "roller_centreline_radius_mm": ROLLER_CENTRELINE_RADIUS_MM,
        "roller_core_half_extent_y_mm": ROLLER_CORE_HALF_EXTENT_MM,
            "roller_axis_length_mm": ROLLER_LENGTH_MM,
            "roller_end_radius_mm": roller_end_radius,
            "roller_axle_pin_diameter_mm": ROLLER_AXLE_PIN_MM,
            "roller_bore_diameter_mm": ROLLER_AXLE_BORE_MM,
            "roller_handedness_pattern": ROLLER_HAND,
            "coverage_arc_deg": math.degrees(2.0 * math.asin(ROLLER_LENGTH_MM * math.sin(GAMMA) / (2.0 * 45.0))),
            "roller_sector_deg": 360.0 / ROLLER_COUNT,
        },
        "system": {
            "robot_count": 2,
            "wheel_count": len(corner_records),
            "roller_count_total": len(corner_records) * ROLLER_COUNT,
            "side_plate_count": len(corner_records) * 2,
            "hub_sleeve_count": len(corner_records),
            "roller_axle_pin_count": len(corner_records) * ROLLER_COUNT,
        },
        "corners": corner_records,
        "kinematic_sign_audit": {
            "wheel_order": list(WHEEL_ORDER),
            "positive_wheel_axis": "global +Y",
            "roller_angle_deg": 45.0,
            "equation": "r * omega_y = vx - hand * vy - (y + hand * x) * yaw_rate",
            "expected_full_yaw_lever_m": 0.180 + 0.170,
            "yaw_lever_min_m": min(abs(item["kinematic_coefficients"]["yaw_rate"]) for item in corner_records),
            "yaw_lever_max_m": max(abs(item["kinematic_coefficients"]["yaw_rate"]) for item in corner_records),
            "all_corners_use_full_L_plus_W_yaw_lever": all(
                abs(abs(item["kinematic_coefficients"]["yaw_rate"]) - (0.180 + 0.170)) < 1e-9
                for item in corner_records
            ),
        },
        "packaging_summary": {
            "roller_core_axial_width_mm": max(item["geometry_mm"]["roller_axial_core_width_mm"] for item in corner_records),
            "complete_wheel_axial_width_mm": max(item["geometry_mm"]["complete_wheel_axial_width_mm"] for item in corner_records),
            "current_smooth_wheel_width_mm": 44.0,
            "axial_excess_with_side_plates_mm": full_width - 44.0,
            "nominal_outer_diameter_mm": 2.0 * SIDE_PLATE_OUTER_RADIUS_MM,
            "current_smooth_wheel_outer_diameter_mm": 90.0,
            "outer_diameter_excess_vs_current_mm": 2.0 * SIDE_PLATE_OUTER_RADIUS_MM - 90.0,
            "packaging_status": "SIDE_PLATE_OD_AND_AXIAL_WIDTH_EXCEED_CURRENT_COMPACT_V2_WHEEL_ENVELOPE",
        },
        "limitations": [
            "This is a packaging candidate using approximated barrel roller surfaces, not a released roller design or a verified commercial Mecanum wheel.",
            "The barrel profile approximates the published ideal contact envelope; its tessellated mesh is not a manufacturing profile and no tolerance, crown, end radius or surface finish is selected.",
            "The side plates and hub sleeve are simple geometric proxies. Their fastening, load paths, stiffness and fatigue are not defined.",
            "Roller pins are simple solid proxies. No bearing or bushing, thrust restraint, seal, lubrication, wear allowance or retention feature is modelled.",
            "The complete wheel width including two 3mm side plates is approximately 49.23mm, exceeding the existing 44mm wheel proxy by 5.23mm. The side plate diameter is 94mm, exceeding the existing 90mm wheel proxy by 4mm. The current chassis packaging must be redesigned or the wheel arrangement reworked.",
            "The 45-degree roller pattern and ideal kinematic matrix do not prove traction, load sharing, floor-joint handling, braking, motor torque, power, thermal capacity, stability or obstacle clearance.",
            "The old compact wheel, hub, motor and controller references remain hidden and unmodified. The new side plates do not establish compatibility with the previous V5 pivot/load path or the vehicle underbody.",
        ],
        "authorizations": {
            "locomotion_architecture_selected": False,
            "mecanum_wheel_geometry_released": False,
            "roller_material_selected": False,
            "roller_bearings_selected": False,
            "side_plate_mounting_approved": False,
            "hub_to_side_plate_fastening_approved": False,
            "traction_motor_selected": False,
            "traction_load_capacity_verified": False,
            "braking_and_fail_safe_hold_approved": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    report["output_scene_sha256"] = sha256_file(OUTPUT_SCENE)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output_scene": str(OUTPUT_SCENE),
        "report": str(OUTPUT_REPORT),
        "render": str(OUTPUT_RENDER),
        "wheel_count": len(corner_records),
        "roller_count_total": len(corner_records) * ROLLER_COUNT,
        "roller_end_radius_mm": roller_end_radius,
        "roller_core_width_mm": report["packaging_summary"]["roller_core_axial_width_mm"],
        "complete_wheel_width_mm": report["packaging_summary"]["complete_wheel_axial_width_mm"],
    }, indent=2))


if __name__ == "__main__":
    main()
