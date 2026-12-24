#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate compact V2 Mecanum frame/shaft support packaging study.

The source Mecanum scene remains unchanged and is preserved as hidden reference
geometry. This variant shifts each longitudinal side rail 4 mm inward, changes
the rail to a closed hollow section sized around the existing power-module
proxy, raises its top to provide a Ø30 mm axle-seat ligament, and drills two
through-holes per rail. Sixteen short Ø29.8/22.5 mm plain-guide sleeve proxies
are inserted at the two side walls of each rail to screen the continuous Ø22 mm
shaft passage. Covers and power-module envelopes follow the revised rail.

All dimensions are packaging-study assumptions only. No bearing, rail strength,
weld, mounting fastener, material, fatigue or fabrication design is approved.

Run from repository root:
    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_rail_support_study_v1.py
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_packaging_study_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_rail_support_study_v1.blend"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_rail_support_study_v1.json"
OUTPUT_RENDER = ROOT / "assets/renders/compact_v2_mecanum_rail_support_study_v1/rail_and_wheel_interface.png"
MM = 0.001
RAIL_SHIFT_INBOARD_MM = 4.0
RAIL_LENGTH_MM = 560.0
RAIL_WIDTH_MM = 40.0
RAIL_HEIGHT_MM = 53.0
RAIL_BOTTOM_Z_MM = 12.0
RAIL_CENTRE_Z_MM = RAIL_BOTTOM_Z_MM + RAIL_HEIGHT_MM / 2.0
RAIL_CENTRE_Y_ABS_MM = 128.0 - RAIL_SHIFT_INBOARD_MM
RAIL_WALL_MM = 3.0
RAIL_CAVITY_END_WALL_MM = 3.0
AXLE_BORE_DIAMETER_MM = 30.0
AXLE_SLEEVE_OD_MM = 29.8
AXLE_SLEEVE_ID_MM = 22.5
AXLE_WALL_SLEEVE_LENGTH_MM = 3.0
AXLE_SHAFT_DIAMETER_MM = 22.0
AXLE_SLEEVE_RADIAL_CLEARANCE_MM = (AXLE_BORE_DIAMETER_MM - AXLE_SLEEVE_OD_MM) / 2.0
SHAFT_RADIAL_CLEARANCE_MM = (AXLE_SLEEVE_ID_MM - AXLE_SHAFT_DIAMETER_MM) / 2.0
TOP_COVER_CENTRE_Z_MM = RAIL_BOTTOM_Z_MM + RAIL_HEIGHT_MM + 3.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def material(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, roughness: float = 0.45) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    result = bpy.data.materials.new(name)
    result.diffuse_color = rgba
    result.use_nodes = True
    bsdf = result.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return result


def recalc_normals(mesh: bpy.types.Mesh) -> None:
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def mesh_object(name: str, vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]], collection: bpy.types.Collection, mat: bpy.types.Material, role: str, **props: Any) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj["study_status"] = "PACKAGING_STUDY_ONLY_NOT_RELEASED"
    obj["physical_component"] = False
    obj["dimensioned_for_fabrication"] = False
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    obj["topology_role"] = role
    for key, value in props.items():
        obj[key] = value
    return obj


def box_vertices(xmin: float, xmax: float, ymin: float, ymax: float, zmin: float, zmax: float) -> list[tuple[float, float, float]]:
    return [
        (xmin, ymin, zmin), (xmax, ymin, zmin), (xmax, ymax, zmin), (xmin, ymax, zmin),
        (xmin, ymin, zmax), (xmax, ymin, zmax), (xmax, ymax, zmax), (xmin, ymax, zmax),
    ]

BOX_FACES = (
    (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
    (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
)


def cylinder_y_mesh(name: str, x: float, y: float, z: float, radius_mm: float, length_mm: float, segments: int, collection: bpy.types.Collection, mat: bpy.types.Material, role: str) -> bpy.types.Object:
    vertices: list[tuple[float, float, float]] = []
    r = radius_mm * MM
    half = length_mm * MM / 2.0
    for yy in (y - half, y + half):
        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            vertices.append((x + r * math.cos(angle), yy, z + r * math.sin(angle)))
    faces = []
    for index in range(segments):
        nxt = (index + 1) % segments
        faces.append((index, nxt, segments + nxt, segments + index))
    faces.append(tuple(range(segments - 1, -1, -1)))
    faces.append(tuple(segments + index for index in range(segments)))
    return mesh_object(name, vertices, faces, collection, mat, role)


def annular_sleeve_y(name: str, x_mm: float, y_mm: float, z_mm: float,
                     outer_diameter_mm: float, inner_diameter_mm: float,
                     length_mm: float, collection: bpy.types.Collection,
                     mat: bpy.types.Material) -> bpy.types.Object:
    segments = 64
    x, y, z = x_mm * MM, y_mm * MM, z_mm * MM
    outer, inner = outer_diameter_mm * MM / 2.0, inner_diameter_mm * MM / 2.0
    half = length_mm * MM / 2.0
    vertices: list[tuple[float, float, float]] = []
    for yy, radius in ((y - half, outer), (y + half, outer), (y - half, inner), (y + half, inner)):
        for index in range(segments):
            angle = 2.0 * math.pi * index / segments
            vertices.append((x + radius * math.cos(angle), yy, z + radius * math.sin(angle)))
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
    return mesh_object(name, vertices, faces, collection, mat, "PLAIN_GUIDE_SLEEVE_PROXY_NOT_A_SELECTED_BEARING",
                       outer_diameter_mm=outer_diameter_mm,
                       inner_diameter_mm=inner_diameter_mm,
                       axial_length_mm=length_mm,
                       radial_clearance_to_rail_bore_mm=AXLE_SLEEVE_RADIAL_CLEARANCE_MM,
                       radial_clearance_to_shaft_mm=SHAFT_RADIAL_CLEARANCE_MM,
                       bearing_type_selected=False)


def apply_exact_difference(target: bpy.types.Object, cutter: bpy.types.Object, name: str) -> None:
    modifier = target.modifiers.new(name, "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.context.view_layer.objects.active = target
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean cut failed: {name}")
    cutter_mesh = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    if cutter_mesh.users == 0:
        bpy.data.meshes.remove(cutter_mesh)


def duplicate_at_world(name: str, source: bpy.types.Object, collection: bpy.types.Collection,
                       target_bounds_centre_mm: tuple[float, float, float], role: str) -> bpy.types.Object:
    """Duplicate a proxy and place its actual world-space bounds centre at target."""
    obj = source.copy()
    obj.data = source.data.copy()
    obj.name = name
    collection.objects.link(obj)
    matrix = source.matrix_world.copy()
    local_centre = sum((Vector(corner) for corner in source.bound_box), Vector()) / 8.0
    transformed_local_centre = matrix.to_3x3() @ local_centre
    target = Vector(tuple(value * MM for value in target_bounds_centre_mm))
    matrix.translation = target - transformed_local_centre
    obj.matrix_world = matrix
    obj["study_status"] = "PACKAGING_STUDY_ONLY_NOT_RELEASED"
    obj["physical_component"] = False
    obj["dimensioned_for_fabrication"] = False
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    obj["topology_role"] = role
    return obj




def trim_mecanum_pin_end_projections(trim_each_end_mm: float = 1.2) -> list[dict[str, Any]]:
    """Trim roller axle pin ends to sit inside the side-plate outer faces.

    The original schematic pin proxy extended 0.5mm beyond each side plate.
    This rail-integration variant removes 1.2mm at each end to clear the
    shifted rail. No retention hardware is implied by the flush end condition.
    """
    changed = []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.get("topology_role") != "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION":
            continue
        mesh = obj.data
        if len(mesh.vertices) < 40:
            raise ValueError(f"Unexpected roller pin topology: {obj.name}")
        first_centre = sum((v.co.copy() for v in mesh.vertices[:20]), Vector()) / 20.0
        second_centre = sum((v.co.copy() for v in mesh.vertices[20:40]), Vector()) / 20.0
        axis = (second_centre - first_centre).normalized()
        midpoint = (first_centre + second_centre) / 2.0
        old_length = (second_centre - first_centre).length / MM
        new_half = (old_length / 2.0 - trim_each_end_mm) * MM
        for vertex in mesh.vertices:
            relative = vertex.co - midpoint
            projection = relative.dot(axis)
            clipped = max(-new_half, min(new_half, projection))
            vertex.co -= axis * (projection - clipped)
        mesh.update()
        obj["original_pin_length_mm"] = old_length
        obj["pin_end_trim_each_side_mm"] = trim_each_end_mm
        obj["pin_length_mm"] = old_length - 2.0 * trim_each_end_mm
        obj["pin_end_condition"] = "FLUSH_INSET_WITHIN_SIDE_PLATE_FACES_SCENARIO"
        obj["axial_retention_defined"] = False
        changed.append({"object": obj.name, "old_length_mm": old_length, "new_length_mm": old_length - 2.0 * trim_each_end_mm})
    return changed

def make_hollow_rail(robot: str, side_sign: int, source_rail: bpy.types.Object,
                     origin_x_mm: float, collection: bpy.types.Collection,
                     rail_mat: bpy.types.Material, cutter_mat: bpy.types.Material) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    x0, x1 = origin_x_mm - RAIL_LENGTH_MM / 2.0, origin_x_mm + RAIL_LENGTH_MM / 2.0
    yc = side_sign * RAIL_CENTRE_Y_ABS_MM
    y0, y1 = yc - RAIL_WIDTH_MM / 2.0, yc + RAIL_WIDTH_MM / 2.0
    z0, z1 = RAIL_BOTTOM_Z_MM, RAIL_BOTTOM_Z_MM + RAIL_HEIGHT_MM
    rail = mesh_object(
        f"HOLLOW_SIDE_RAIL | {robot} | {'LEFT' if side_sign > 0 else 'RIGHT'}",
        box_vertices(x0 * MM, x1 * MM, y0 * MM, y1 * MM, z0 * MM, z1 * MM),
        BOX_FACES,
        collection,
        rail_mat,
        "HOLLOW_SIDE_RAIL_WITH_TWO_AXLE_BORE_STATIONS",
        outer_length_mm=RAIL_LENGTH_MM,
        outer_width_mm=RAIL_WIDTH_MM,
        outer_height_mm=RAIL_HEIGHT_MM,
        wall_thickness_mm=RAIL_WALL_MM,
        centre_y_mm=yc,
        centre_z_mm=RAIL_CENTRE_Z_MM,
        source_rail_name=source_rail.name,
        source_rail_shift_inboard_mm=RAIL_SHIFT_INBOARD_MM,
        axle_bore_diameter_mm=AXLE_BORE_DIAMETER_MM,
        power_module_cavity=True,
    )

    # Leave 3mm end caps and 3mm walls around a full-length inner cavity.
    cavity_x0, cavity_x1 = x0 + RAIL_CAVITY_END_WALL_MM, x1 - RAIL_CAVITY_END_WALL_MM
    cavity_y0, cavity_y1 = y0 + RAIL_WALL_MM, y1 - RAIL_WALL_MM
    cavity_z0, cavity_z1 = z0 + RAIL_WALL_MM, z1 - RAIL_WALL_MM
    cavity = mesh_object(
        f"TEMP_RAIL_CAVITY | {robot} | {side_sign}",
        box_vertices((cavity_x0 - 0.1) * MM, (cavity_x1 + 0.1) * MM,
                     cavity_y0 * MM, cavity_y1 * MM, cavity_z0 * MM, cavity_z1 * MM),
        BOX_FACES,
        collection,
        cutter_mat,
        "TEMPORARY_CAVITY_CUTTER",
    )
    apply_exact_difference(rail, cavity, "HOLLOW_POWER_MODULE_BAY_EXACT")

    wheel_xs = (origin_x_mm - 180.0, origin_x_mm + 180.0)
    hole_cutters = []
    for index, x in enumerate(wheel_xs):
        cutter = cylinder_y_mesh(
            f"TEMP_AXLE_BORE | {robot} | {side_sign} | {index}",
            x * MM,
            yc * MM,
            45.0 * MM,
            AXLE_BORE_DIAMETER_MM / 2.0,
            RAIL_WIDTH_MM + 2.0,
            64,
            collection,
            cutter_mat,
            "TEMPORARY_AXLE_BORE_CUTTER",
        )
        apply_exact_difference(rail, cutter, f"AXLE_BORE_{index + 1}_EXACT")
        hole_cutters.append(cutter)

    # Recalculate face normals after the Boolean operations.
    bm = __import__("bmesh").new()
    bm.from_mesh(rail.data)
    __import__("bmesh").ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(rail.data)
    bm.free()
    rail.data.update()

    sleeves = []
    for wheel_index, x in enumerate(wheel_xs):
        for wall_sign in (-1, +1):
            wall_centre_y = yc + wall_sign * (RAIL_WIDTH_MM / 2.0 - RAIL_WALL_MM / 2.0)
            sleeve = annular_sleeve_y(
                f"AXLE_GUIDE_SLEEVE | {robot} | {side_sign} | {wheel_index} | {wall_sign}",
                x,
                wall_centre_y,
                45.0,
                AXLE_SLEEVE_OD_MM,
                AXLE_SLEEVE_ID_MM,
                RAIL_WALL_MM,
                collection,
                material("RAIL STUDY | Guide sleeve proxy", (0.73, 0.57, 0.28, 1.0), 0.68, 0.3),
            )
            sleeves.append(sleeve)
    return rail, sleeves


def add_render(scene: bpy.types.Scene, visible: set[bpy.types.Object], target_mm: tuple[float, float, float], output_path: Path) -> None:
    saved = {obj: obj.hide_render for obj in scene.objects}
    for obj in scene.objects:
        obj.hide_render = obj not in visible
    target = Vector(tuple(value * MM for value in target_mm))
    bpy.ops.object.camera_add(location=target + Vector((0.19, 0.21, 0.18)))
    camera = bpy.context.object
    camera.name = "RAIL_SUPPORT_STUDY_CAMERA"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.22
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
    source_hash = sha256(SOURCE_SCENE)
    trimmed_pins = trim_mecanum_pin_end_projections(1.2)
    if len(trimmed_pins) != 72:
        raise RuntimeError(f"Expected 72 roller axle pins, trimmed {len(trimmed_pins)}")

    collection = bpy.data.collections.new("05 | Hollow side-rail and axle-guide packaging study")
    bpy.context.scene.collection.children.link(collection)
    rail_mat = material("RAIL STUDY | Hollow steel section proxy", (0.27, 0.36, 0.46, 1.0), 0.72, 0.3)
    cutter_mat = material("RAIL STUDY | Temporary Boolean cutter", (1, 0, 1, 1), 0.0, 0.5)
    cover_mat = material("RAIL STUDY | Top access cover proxy", (0.49, 0.57, 0.65, 1), 0.72, 0.3)
    module_mat = material("RAIL STUDY | Power module reference", (0.14, 0.19, 0.25, 1), 0.3, 0.45)

    rail_records = []
    sleeve_objects = []
    visible_preview: set[bpy.types.Object] = set()
    preview_target = (-1180.0, 170.0, 45.0)

    for robot, origin_x in (("Front", -1360.0), ("Rear", 1360.0)):
        for side_sign in (+1, -1):
            base_index = 0 if side_sign > 0 else 3
            source_rail = bpy.data.objects[f"{robot}_Compact_v2_Base_{base_index:02d}"]
            old_cover = bpy.data.objects[f"{robot}_Compact_v2_Base_{base_index + 1:02d}"]
            old_module = bpy.data.objects[f"{robot}_Compact_v2_Base_{base_index + 2:02d}"]
            source_rail.hide_set(True)
            source_rail.hide_render = True
            source_rail["superseded_by_rail_support_variant"] = True
            old_cover.hide_set(True)
            old_cover.hide_render = True
            old_cover["superseded_by_rail_support_variant"] = True
            old_module.hide_set(True)
            old_module.hide_render = True
            old_module["superseded_by_rail_support_variant"] = True

            rail, sleeves = make_hollow_rail(robot, side_sign, source_rail, origin_x, collection, rail_mat, cutter_mat)
            sleeve_objects.extend(sleeves)
            new_cover = duplicate_at_world(
                f"RAIL_TOP_ACCESS_COVER | {robot} | {side_sign}",
                old_cover,
                collection,
                (origin_x, side_sign * RAIL_CENTRE_Y_ABS_MM, TOP_COVER_CENTRE_Z_MM),
                "REMOVABLE_POWER_MODULE_ACCESS_COVER_PROXY",
            )
            new_module = duplicate_at_world(
                f"POWER_MODULE_ENVELOPE | {robot} | {side_sign}",
                old_module,
                collection,
                (origin_x, side_sign * RAIL_CENTRE_Y_ABS_MM, 33.0),
                "INTERNAL_POWER_MODULE_ENVELOPE_REFERENCE",
            )
            rail_records.append({
                "robot": robot.lower(),
                "side": "left" if side_sign > 0 else "right",
                "source_rail_name": source_rail.name,
                "new_rail_name": rail.name,
                "new_cover_name": new_cover.name,
                "new_power_module_name": new_module.name,
                "guide_sleeve_names": [obj.name for obj in sleeves],
                "rail_geometry_mm": {
                    "length": RAIL_LENGTH_MM,
                    "width": RAIL_WIDTH_MM,
                    "height": RAIL_HEIGHT_MM,
                    "y_centre": side_sign * RAIL_CENTRE_Y_ABS_MM,
                    "z_min": RAIL_BOTTOM_Z_MM,
                    "z_max": RAIL_BOTTOM_Z_MM + RAIL_HEIGHT_MM,
                    "wall_thickness": RAIL_WALL_MM,
                    "power_module_cavity_length": RAIL_LENGTH_MM - 2 * RAIL_CAVITY_END_WALL_MM,
                    "power_module_cavity_width": RAIL_WIDTH_MM - 2 * RAIL_WALL_MM,
                    "power_module_cavity_height": RAIL_HEIGHT_MM - 2 * RAIL_WALL_MM,
                    "axle_bore_diameter": AXLE_BORE_DIAMETER_MM,
                },
                "guide_sleeve_count": len(sleeves),
            })
            if robot == "Front" and side_sign > 0:
                wheel_root = bpy.data.objects.get("DRIVE_CORNER_ROOT | Front | 8")
                if wheel_root:
                    visible_preview.add(wheel_root)
                visible_preview.update([rail, new_cover, new_module, *sleeves])
                # Show the matching wheel components and shaft.
                for obj in bpy.data.objects:
                    if obj.type == "MESH" and (
                        obj.name.startswith("MECANUM_ROLLER | Front | front_left |")
                        or obj.name.startswith("MECANUM_SIDE_PLATE | Front | front_left |")
                        or obj.name in ("MECANUM_HOLLOW_HUB_SLEEVE | Front | front_left", "CONTINUOUS_OUTPUT_SHAFT | Front | 8")
                    ):
                        visible_preview.add(obj)

    scene = bpy.context.scene
    scene["study"] = "compact_v2_mecanum_rail_support_study_v1"
    scene["status"] = "HOLLOW_RAIL_AND_GUIDE_SLEEVE_PACKAGING_VARIANT_NOT_RELEASED"
    scene["rail_shift_inboard_mm"] = RAIL_SHIFT_INBOARD_MM
    scene["rail_height_mm"] = RAIL_HEIGHT_MM
    scene["axle_bore_diameter_mm"] = AXLE_BORE_DIAMETER_MM
    scene["manufacturing_release_authorized"] = False
    scene["structural_release_authorized"] = False
    scene["loaded_motion_authorized"] = False
    scene["vehicle_lifting_authorized"] = False

    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_RENDER.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    add_render(scene, visible_preview, preview_target, OUTPUT_RENDER)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "case": "compact_v2_mecanum_rail_support_study_v1",
        "status": "HOLLOW_RAIL_AND_GUIDE_SLEEVE_VARIANT_BUILT_PENDING_INDEPENDENT_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "output_scene_sha256": sha256(OUTPUT_SCENE),
        "output_render": str(OUTPUT_RENDER.relative_to(ROOT)),
        "units": "mm",
        "design_scenario": {
            "rail_shift_inboard_mm": RAIL_SHIFT_INBOARD_MM,
            "rail_outer_section_mm": [RAIL_LENGTH_MM, RAIL_WIDTH_MM, RAIL_HEIGHT_MM],
            "rail_bottom_z_mm": RAIL_BOTTOM_Z_MM,
            "rail_top_z_mm": RAIL_BOTTOM_Z_MM + RAIL_HEIGHT_MM,
            "rail_wall_mm": RAIL_WALL_MM,
            "rail_end_wall_mm": RAIL_CAVITY_END_WALL_MM,
            "rail_cavity_section_mm": [RAIL_WIDTH_MM - 2 * RAIL_WALL_MM, RAIL_HEIGHT_MM - 2 * RAIL_WALL_MM],
            "axle_bore_diameter_mm": AXLE_BORE_DIAMETER_MM,
            "guide_sleeve_od_mm": AXLE_SLEEVE_OD_MM,
            "guide_sleeve_id_mm": AXLE_SLEEVE_ID_MM,
            "guide_sleeve_length_mm": AXLE_WALL_SLEEVE_LENGTH_MM,
            "shaft_diameter_mm": AXLE_SHAFT_DIAMETER_MM,
            "guide_sleeve_to_bore_radial_clearance_mm": AXLE_SLEEVE_RADIAL_CLEARANCE_MM,
            "guide_sleeve_to_shaft_radial_clearance_mm": SHAFT_RADIAL_CLEARANCE_MM,
            "top_cover_centre_z_mm": TOP_COVER_CENTRE_Z_MM,
        },
        "pin_end_trim": {
            "trimmed_pin_count": len(trimmed_pins),
            "trim_each_end_mm": 1.2,
            "records": trimmed_pins,
            "purpose": "Eliminate the previous 0.5mm pin protrusion beyond side plates at the inboard rail interface; ends are inset 0.7mm relative to plate outer faces in this study.",
        },
        "system": {
            "robots": 2,
            "hollow_rails": len(rail_records),
            "axle_stations": 8,
            "guide_sleeves": len(sleeve_objects),
            "rail_records": rail_records,
        },
        "limitations": [
            "The hollow side rail, 4mm inward shift, 53mm section height and 3mm walls are packaging assumptions, not a measured or structurally selected frame section.",
            "The 30mm bores and 29.8/22.5mm guide sleeves are geometric guide-seat proxies. A plain sleeve is not a selected bearing and has no material, fit class, lubrication, wear or load rating.",
            "The 5mm top ligament over each Ø30mm bore is only a geometric screen. No local stress, fatigue, buckling, weld, bolt or stiffness check is performed.",
            "The power module is placed inside the hollow rail cavity, but no mounting brackets, harness, connector, cooling, sealing or service access are modeled.",
            "The top access cover is a simple proxy; its fasteners and sealing are not designed.",
            "The output shaft still has only scenario-level engagement into a generic gearbox envelope. No supplier-backed output bearing or coupling is defined.",
            "No physical measurement, load, torque, traction, braking, FEA, prototype test, lifting or manufacturing release is established.",
        ],
        "authorizations": {
            "rail_section_selected": False,
            "bearing_type_selected": False,
            "guide_sleeve_material_selected": False,
            "shaft_fit_selected": False,
            "rail_strength_approved": False,
            "rail_mounting_and_welds_approved": False,
            "power_module_mounting_approved": False,
            "motor_gearbox_output_interface_approved": False,
            "fea_authorized": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_authorized": False,
        },
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output_scene": str(OUTPUT_SCENE),
        "output_report": str(OUTPUT_REPORT),
        "output_render": str(OUTPUT_RENDER),
        "rail_count": len(rail_records),
        "guide_sleeve_count": len(sleeve_objects),
        "rail_y_centres_mm": [item["rail_geometry_mm"]["y_centre"] for item in rail_records],
        "rail_z_top_mm": RAIL_BOTTOM_Z_MM + RAIL_HEIGHT_MM,
    }, indent=2))


if __name__ == "__main__":
    main()
