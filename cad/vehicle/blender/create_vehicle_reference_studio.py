#!/usr/bin/env python3
"""Create the first Blender studio scene for Vehicle Parking Robot.

The imported Elantra geometry is deliberately tagged as a REFERENCE PROXY.
It is useful for scale, wheel positions and robot packaging only. It is not a
cinematic-quality exterior body.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import Iterable
import bpy
from mathutils import Vector

EXPECTED_LENGTH_M = 4.676
EXPECTED_WIDTH_M = 1.826
EXPECTED_HEIGHT_M = 1.415
SCENE_NAME = "Vehicle Parking Robot | Vehicle Reference Studio"


def parse_repo_root() -> Path:
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if args:
            candidate = Path(args[0]).expanduser().resolve()
            if candidate.exists():
                return candidate
            raise FileNotFoundError(f"Repository root not found: {candidate}")
    script_path = Path(__file__).resolve()
    possible = script_path.parents[3] if len(script_path.parents) > 3 else None
    if possible and (possible / "cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf").exists():
        return possible
    known = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
    if (known / "cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf").exists():
        return known
    raise FileNotFoundError("Cannot locate vehicle-parking-robot repository.")


def linear_channel(value: int) -> float:
    v = value / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def hex_rgba(value: str, alpha: float = 1.0):
    value = value.lstrip("#")
    return (linear_channel(int(value[0:2], 16)),
            linear_channel(int(value[2:4], 16)),
            linear_channel(int(value[4:6], 16)), alpha)


def set_input(node, names: Iterable[str], value) -> None:
    for name in names:
        socket = node.inputs.get(name)
        if socket is not None:
            socket.default_value = value
            return


def make_material(name, color, *, metallic=0.0, roughness=0.45, coat=0.0, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    rgba = hex_rgba(color, alpha)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        set_input(bsdf, ("Base Color",), rgba)
        set_input(bsdf, ("Metallic",), metallic)
        set_input(bsdf, ("Roughness",), roughness)
        set_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
        set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.22)
        if alpha < 1.0:
            set_input(bsdf, ("Alpha",), alpha)
    if alpha < 1.0 and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    return mat


def get_mesh_bounds(objects):
    points = []
    for obj in objects:
        if obj.type == "MESH":
            points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    if not points:
        raise RuntimeError("No mesh geometry was imported from the reference glTF.")
    minimum = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    maximum = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    return minimum, maximum


def move_to_collection(obj, collection):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def create_area_light(collection, name, location, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name=name, type="AREA")
    data.energy, data.shape, data.size, data.color = energy, "DISK", size, color
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = location
    point_at(obj, (0.0, 0.0, 0.7))
    return obj


def create_materials():
    return {
        "paint": make_material("MAT | Metallic Blue | Reference Finish", "#1686C7", metallic=0.58, roughness=0.24, coat=0.34),
        "glass": make_material("MAT | Automotive Glass | Proxy", "#172B3B", metallic=0.18, roughness=0.12, coat=0.22, alpha=0.96),
        "rubber": make_material("MAT | Tire Rubber", "#111416", roughness=0.88),
        "rim": make_material("MAT | Aluminum Wheel", "#ADB8C4", metallic=0.82, roughness=0.27),
        "dark": make_material("MAT | Graphite Trim", "#171E24", metallic=0.28, roughness=0.38),
        "red": make_material("MAT | Rear Lamp Red", "#A91F2B", metallic=0.12, roughness=0.24),
        "floor": make_material("MAT | Studio Floor", "#AEB8C2", roughness=0.72),
    }


def assign_materials(objects, mats):
    # VTK's glTF exporter renames actors mesh0..mesh30. Their export order
    # follows cad/vehicle/builders/build_vehicle_reference.py exactly.
    tire_ids = {11, 16, 21, 26}
    rim_ids = {12, 14, 17, 19, 22, 24, 27, 29}
    hub_ids = {13, 15, 18, 20, 23, 25, 28, 30}
    glass_ids = {2, 3, 4, 5}
    red_ids = {7, 9}
    dark_ids = {6, 8, 10} | hub_ids
    for obj in objects:
        if obj.type != "MESH":
            continue
        index = int(obj.name[4:]) if obj.name.startswith("mesh") and obj.name[4:].isdigit() else -1
        if index in tire_ids:
            mat = mats["rubber"]
        elif index in rim_ids:
            mat = mats["rim"]
        elif index in glass_ids:
            mat = mats["glass"]
        elif index in red_ids:
            mat = mats["red"]
        elif index in dark_ids:
            mat = mats["dark"]
        else:
            mat = mats["paint"]
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def create_studio(scene, mats):
    studio = bpy.data.collections.new("02 | STUDIO | Lights, Floor & Camera")
    scene.collection.children.link(studio)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.012))
    floor = bpy.context.object
    floor.name = "Studio Floor | Neutral Preview Only"
    move_to_collection(floor, studio)
    floor.data.materials.append(mats["floor"])
    create_area_light(studio, "Key | Large Softbox", (3.5, -4.5, 6.5), 1450, 5.0)
    create_area_light(studio, "Fill | Broad Softbox", (-3.5, -1.5, 4.2), 950, 4.5, (0.78, 0.86, 1.0))
    create_area_light(studio, "Rim | Rear Strip", (-1.0, 4.2, 5.0), 1250, 3.5, (0.88, 0.94, 1.0))
    camera_data = bpy.data.cameras.new("Camera | Three-quarter Vehicle Review")
    camera = bpy.data.objects.new("Camera | Three-quarter Vehicle Review", camera_data)
    studio.objects.link(camera)
    camera.location = (7.2, -8.5, 4.6)
    camera_data.lens = 52
    point_at(camera, (0.0, 0.0, 0.78))
    scene.camera = camera
    axis = bpy.data.objects.new("Vehicle Axis | +X = Front / +Z = Up", None)
    studio.objects.link(axis)
    axis.empty_display_type = "ARROWS"
    axis.empty_display_size = 0.6
    axis.hide_render = True


def main():
    repo = parse_repo_root()
    source = repo / "cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf"
    if not source.exists():
        raise FileNotFoundError(f"Reference glTF not found: {source}")
    out_dir = repo / "cad/vehicle/blender"
    render_dir = repo / "assets/renders"
    out_dir.mkdir(parents=True, exist_ok=True)
    render_dir.mkdir(parents=True, exist_ok=True)
    blend_path = out_dir / "vehicle_reference_studio_v1.blend"
    report_path = out_dir / "vehicle_reference_studio_v1_report.json"
    preview_path = render_dir / "blender_vehicle_reference_studio_v1.png"

    if bpy.app.version < (5, 2, 0):
        raise RuntimeError(f"Blender 5.2+ required; found {bpy.app.version_string}")
    engines = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE" in engines:
        render_engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in engines:
        render_engine = "BLENDER_EEVEE_NEXT"
    else:
        raise RuntimeError(f"No supported Eevee engine found: {sorted(engines)}")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        if collection.users == 0:
            bpy.data.collections.remove(collection)

    scene = bpy.context.scene
    scene.name = SCENE_NAME
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    scene.render.engine = render_engine
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = str(preview_path)

    world = bpy.data.worlds.new("World | Pale Blue-grey Studio") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = hex_rgba("#DCE5ED")
        bg.inputs[1].default_value = 0.32

    vehicle_collection = bpy.data.collections.new("01 | VEHICLE | SIMPLIFIED REFERENCE PROXY")
    scene.collection.children.link(vehicle_collection)
    if not hasattr(bpy.ops.import_scene, "gltf"):
        raise RuntimeError("Blender glTF import operator is unavailable.")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(source))
    imported = [obj for obj in bpy.data.objects if obj not in before]
    if not imported:
        raise RuntimeError("The glTF importer returned no objects.")
    for obj in imported:
        move_to_collection(obj, vehicle_collection)

    source_minimum, source_maximum = get_mesh_bounds(imported)
    source_dimensions = source_maximum - source_minimum

    # VTK's glTF export/import path places source Z-up height on Blender Y
    # and source Y-transverse on Blender Z. Recover the original engineering
    # frame with -90 degrees around X: (x, y, z)_src -> (x, z, -y)_Blender.
    minimum = Vector((source_minimum.x, source_minimum.z, -source_maximum.y))
    maximum = Vector((source_maximum.x, source_maximum.z, -source_minimum.y))
    raw = maximum - minimum
    if min(raw) <= 0:
        raise RuntimeError(f"Invalid imported bounds after axis conversion: {tuple(raw)}")
    scale = EXPECTED_LENGTH_M / raw.x

    parent = bpy.data.objects.new("REFERENCE ONLY | Elantra Envelope Parent", None)
    vehicle_collection.objects.link(parent)
    parent.empty_display_type = "CUBE"
    parent.empty_display_size = 0.22
    parent.rotation_euler.x = -1.5707963267948966
    parent["source_axis_mapping"] = "glTF Y-up to Blender Z-up: rotate -90 degrees around X; X remains longitudinal"
    parent["model_status"] = "SIMPLIFIED DIMENSIONAL PROXY — NOT CINEMATIC EXTERIOR"
    parent["reference_vehicle"] = "Hyundai Elantra SE 2025 US specification (provisional visual reference)"
    parent["reference_length_m"] = EXPECTED_LENGTH_M
    parent["source_file"] = str(source.relative_to(repo))
    parent["scale_factor_applied"] = scale

    original_matrices = {obj.name: obj.matrix_world.copy() for obj in imported}
    for obj in imported:
        obj.parent = parent
        obj.matrix_world = original_matrices[obj.name]
    parent.scale = (scale, scale, scale)
    parent.location = (
        -((minimum.x + maximum.x) * 0.5) * scale,
        -((minimum.y + maximum.y) * 0.5) * scale,
        -minimum.z * scale,
    )

    mats = create_materials()
    assign_materials(imported, mats)
    create_studio(scene, mats)
    parent["IMPORTANT"] = "Do not use as final cinematic body. Replace with detailed exterior model after visual review."

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.type = "MATERIAL"

    measured = {
        "length_x_m": round(raw.x * scale, 4),
        "width_y_m": round(raw.y * scale, 4),
        "height_z_m": round(raw.z * scale, 4),
    }
    report = {
        "blender_version": bpy.app.version_string,
        "render_engine": render_engine,
        "scene": SCENE_NAME,
        "source_gltf": str(source),
        "output_blend": str(blend_path),
        "preview_png": str(preview_path),
        "model_status": "SIMPLIFIED REFERENCE PROXY — NOT CINEMATIC EXTERIOR",
        "coordinate_assumption": "source glTF Y-up converted to Blender Z-up by -90 degrees around X; X remains longitudinal/front",
        "source_bounds_gltf": {
            "min": [round(v, 5) for v in source_minimum],
            "max": [round(v, 5) for v in source_maximum],
            "dimensions": [round(v, 5) for v in source_dimensions],
        },
        "bounds_after_axis_conversion": {
            "min": [round(v, 5) for v in minimum],
            "max": [round(v, 5) for v in maximum],
            "dimensions": [round(v, 5) for v in raw],
        },
        "normalization_scale_factor": scale,
        "normalized_dimensions_m": measured,
        "reference_dimensions_m": {
            "length": EXPECTED_LENGTH_M,
            "width": EXPECTED_WIDTH_M,
            "height": EXPECTED_HEIGHT_M,
        },
        "width_height_check": {
            "width_delta_m": round(measured["width_y_m"] - EXPECTED_WIDTH_M, 4),
            "height_delta_m": round(measured["height_z_m"] - EXPECTED_HEIGHT_M, 4),
        },
        "notes": [
            "Studio setup and dimension-normalized proxy review scene only.",
            "Source glTF is a simplified envelope, not a detailed OEM exterior body.",
            "Check orientation, proportions and wheel positions visually before downstream use.",
            "No physical fitment, underbody clearance, strength or safety validation is implied.",
            "Production-quality exterior must be sourced or modelled separately.",
        ],
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print("\n=== VEHICLE REFERENCE STUDIO CREATED ===")
    print(f"Blender: {bpy.app.version_string}")
    print(f"Render engine: {render_engine}")
    print(f"Imported objects: {len(imported)}")
    print(f"Saved scene: {blend_path}")
    print(f"Report: {report_path}")
    print(f"Preview target: {preview_path}")
    print(f"Normalized dimensions (m): {measured}")
    print("STATUS: REFERENCE PROXY ONLY — NOT FINAL CINEMATIC CAR")


if __name__ == "__main__":
    main()
