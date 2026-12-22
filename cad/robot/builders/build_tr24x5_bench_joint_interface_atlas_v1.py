#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a Blender atlas of TR24x5 joint interface zones, not connection details."""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_bench_joint_interface_atlas_v1"
OUT = ROOT / "cad/assemblies/test-benches" / CASE
RENDER_DIR = OUT / "renders"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
PNG = RENDER_DIR / f"{CASE}_front.png"
FOOT_PLAN_PNG = RENDER_DIR / f"{CASE}_foot_plan.png"
MANIFEST = OUT / f"{CASE}.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)

STATUS = "INTERFACE_LOCATION_ONLY_NOT_CONNECTION_DETAIL"
MAT = {}


def make_material(name, color, metallic=0.15, roughness=0.45):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return material


def cube(name, location, dimensions, material, wire=False, bevel=0.0, properties=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if wire:
        mod = obj.modifiers.new("Interface envelope outline only", "WIREFRAME")
        mod.thickness = 1.2
        mod.use_replace = True
    if bevel:
        mod = obj.modifiers.new("Visual edge softening only", "BEVEL")
        mod.width = min(bevel, min(dimensions) * 0.15)
        mod.segments = 2
    obj["geometry_status"] = STATUS
    obj["physical_connection_detail"] = False
    if properties:
        for key, value in properties.items():
            obj[key] = value
    return obj


def cylinder(name, location, radius, depth, material, properties=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    obj["geometry_status"] = STATUS
    obj["physical_connection_detail"] = False
    if properties:
        for key, value in properties.items():
            obj[key] = value
    return obj


def line(name, start, end, radius=1.2, material=None):
    a, b = Vector(start), Vector(end)
    delta = b - a
    obj = cylinder(name, (a + b) / 2, radius, delta.length, material or MAT["dimension"])
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(delta.normalized())
    obj["geometry_status"] = STATUS
    return obj


def label(body, location, size=18, material=None, rotation=None):
    curve = bpy.data.curves.new("Label " + body, "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.15
    obj = bpy.data.objects.new("LABEL | " + body, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if rotation is None:
        rotation = (math.pi / 2.0, 0.0, 0.0)  # face the front orthographic camera
    obj.rotation_euler = rotation
    obj.data.materials.append(material or MAT["text"])
    obj["annotation_only"] = True
    return obj


def axis_marker(origin, scale=70):
    x, y, z = origin
    line("AXIS X", (x, y, z), (x + scale, y, z), 2.0, MAT["x"])
    line("AXIS Y", (x, y, z), (x, y + scale, z), 2.0, MAT["y"])
    line("AXIS Z", (x, y, z), (x, y, z + scale), 2.0, MAT["z"])
    label("X", (x + scale + 5, y, z), 12, MAT["x"])
    label("Y", (x, y + scale + 5, z), 12, MAT["y"])
    label("Z", (x, y, z + scale + 5), 12, MAT["z"])


def build_top_joint(offset_x=-700.0):
    # CAD envelope bounds around the left column/crosshead intersection.
    cube("TOP JOINT | column envelope 60x60", (offset_x, 0, 1100), (60, 60, 220), MAT["column"], bevel=1.5,
         properties={"source_cad_proxy": "upright 60x60 envelope", "section_is_not_selected": True})
    cube("TOP JOINT | crosshead envelope 80x80", (offset_x, 0, 1100), (360, 80, 80), MAT["beam"], bevel=1.5,
         properties={"source_cad_proxy": "crosshead section envelope 80x80"})
    cube("TOP JOINT | overlap region 60x60x80", (offset_x, 0, 1100), (60, 60, 80), MAT["zone"], wire=True,
         properties={"overlap_envelope_mm": "60x60x80", "plate_thickness_assigned": False,
                     "weld_spec_assigned": False, "bolt_pattern_assigned": False})
    # The physical column extends beyond the FEM node; the line is just an annotation.
    line("TOP JOINT | FEM node to physical column end offset", (offset_x, -68, 1100), (offset_x, -68, 1140), 1.4, MAT["dimension"])
    label("TOP NODE Z=1100", (offset_x + 45, -78, 1090), 22, MAT["text"])
    label("CAD COLUMN END Z=1140  (+40 mm)", (offset_x + 45, -78, 1145), 22, MAT["dimension"])
    label("TOP JOINT — CONNECTION NOT DESIGNED", (offset_x - 180, -115, 1300), 28, MAT["red"])
    label("Overlap envelope 60 x 60 x 80 mm only", (offset_x - 180, -115, 1260), 20, MAT["text"])
    axis_marker((offset_x - 150, 90, 980), 55)


def build_column_base_joint(offset_x=0.0):
    cube("BASE COLUMN JOINT | column envelope", (offset_x, 0, 180), (60, 60, 240), MAT["column"], bevel=1.5,
         properties={"CAD_column_bottom_plane_z_mm": 60.0})
    cube("BASE COLUMN JOINT | transverse base beam", (offset_x, 0, 35), (50, 300, 50), MAT["beam"], bevel=1.5,
         properties={"CAD_base_beam_envelope": "50x590x50; local segment shown for context"})
    cube("BASE COLUMN JOINT | contact footprint 50x60", (offset_x, 0, 60), (50, 60, 0.8), MAT["zone"],
         properties={"visual_plane_only": True, "physical_plate_thickness_assigned": False})
    cylinder("BASE COLUMN JOINT | FEM node marker", (offset_x, 0, 35), 7, 5, MAT["dimension"])
    line("BASE COLUMN JOINT | FEM-to-contact offset 25mm", (offset_x + 65, 0, 35), (offset_x + 65, 0, 60), 1.5, MAT["dimension"])
    label("CONTACT PLANE Z=60", (offset_x + 80, -25, 62), 22, MAT["dimension"])
    label("FEM NODE Z=35  (+25 mm)", (offset_x + 80, -25, 30), 22, MAT["text"])
    label("COLUMN / BASE JOINT", (offset_x - 140, -185, 370), 28, MAT["text"])
    label("Contact patch 50 x 60 mm — topology unselected", (offset_x - 140, -185, 335), 20, MAT["red"])
    axis_marker((offset_x + 105, 110, 90), 55)


def build_foot_corner(offset_x=700.0):
    cube("FOOT DETAIL | transverse base member", (offset_x, 0, 35), (50, 590, 50), MAT["beam"], wire=True,
         properties={"CAD_proxy_only": True})
    cube("FOOT DETAIL | longitudinal base member", (offset_x, -270, 35), (300, 50, 50), MAT["column"], wire=True,
         properties={"CAD_proxy_only": True})
    cube("FOOT DETAIL | foot plate envelope 160x650x20", (offset_x, 0, 15), (160, 650, 20), MAT["plate"], bevel=1.0,
         properties={"visual_envelope_dimensions_mm": "160x650x20", "structural_thickness_selected": False})
    # Cylinders represent the current anchor markers, not holes or anchor rods.
    for y in (-275.0, 275.0):
        cylinder(f"FOOT DETAIL | visual anchor marker y={y:+.0f}",
                 (offset_x, y, 27), 10, 5, MAT["red"],
                 properties={"is_hole": False, "anchor_spec_assigned": False})
    cube("FOOT DETAIL | ground reference plane", (offset_x, 0, 4.5), (230, 700, 1.0), MAT["ground"],
         properties={"plane_only": True, "concrete_spec_assigned": False})
    line("FOOT DETAIL | FEM to floor offset 30mm", (offset_x + 105, -270, 35), (offset_x + 105, -270, 5), 1.5, MAT["dimension"])
    line("FOOT DETAIL | support to marker Y offset 5mm",
         (offset_x + 80, -270, 27), (offset_x + 80, -275, 27), 1.5, MAT["dimension"])
    label("FEM SUPPORT Z=35", (offset_x + 120, -285, 35), 22, MAT["text"])
    label("PLATE BOTTOM Z=5  (−30 mm)", (offset_x + 120, -285, 2), 22, MAT["dimension"])
    label("FOOT / ANCHOR ZONE", (offset_x - 180, -380, 500), 28, MAT["text"])
    label("Markers only — no hole / anchor / embedment design", (offset_x - 180, -380, 465), 20, MAT["red"])
    axis_marker((offset_x - 140, 360, 5), 55)


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    MAT.update({
        "column": make_material("Column proxy | graphite", (0.20, 0.27, 0.34), 0.45),
        "beam": make_material("Beam proxy | blue steel", (0.13, 0.37, 0.60), 0.35),
        "zone": make_material("Intersection envelope | amber", (0.96, 0.57, 0.08), 0.15),
        "plate": make_material("Foot plate envelope | grey", (0.42, 0.48, 0.55), 0.55),
        "ground": make_material("Ground reference | pale", (0.70, 0.74, 0.78), 0.0),
        "dimension": make_material("Dimensions | orange", (0.90, 0.34, 0.08), 0.0),
        "text": make_material("Labels | dark", (0.035, 0.045, 0.06), 0.0),
        "red": make_material("Not designed | red", (0.80, 0.06, 0.04), 0.0),
        "x": make_material("Axis X", (0.85, 0.08, 0.08), 0.0),
        "y": make_material("Axis Y", (0.05, 0.55, 0.15), 0.0),
        "z": make_material("Axis Z", (0.05, 0.20, 0.80), 0.0),
    })
    build_top_joint()
    build_column_base_joint()
    build_foot_corner()
    label("TR24x5 — JOINT INTERFACE ATLAS / CONCEPT ONLY", (-1050, -470, 1500), 42, MAT["text"])
    label("INTERFACE GEOMETRY ONLY — NO PLATE / WELD / BOLT / ANCHOR SIZING", (-1050, -470, 1445), 26, MAT["red"])

    bpy.ops.object.camera_add(location=(0, -4000, 720))
    camera = bpy.context.object
    camera.name = "CAMERA | joint interface atlas"
    target = Vector((0, 0, 720))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2500
    camera.data.clip_start = 1
    camera.data.clip_end = 10000
    bpy.context.scene.camera = camera

    bpy.ops.object.light_add(type="AREA", location=(-500, -1000, 2000))
    bpy.context.object.data.energy = 2300
    bpy.context.object.data.size = 1500
    bpy.ops.object.light_add(type="AREA", location=(1100, 800, 1400))
    bpy.context.object.data.energy = 1500
    bpy.context.object.data.size = 1200

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.background_type = "WORLD"
    if scene.world:
        scene.world.color = (0.82, 0.85, 0.89)
    scene.render.resolution_x = 2400
    scene.render.resolution_y = 1800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PNG)
    scene["geometry_status"] = STATUS
    scene["connection_capacity_assigned"] = False
    scene["fabrication_release"] = False

    metadata = {
        "case": CASE,
        "status": STATUS,
        "units": "mm",
        "scope": "Three close-up interface location studies: top beam-column intersection, column-to-base crossmember contact, and base-foot/anchor marker zone.",
        "not_included": [
            "plate thickness or dimensions",
            "gusset and stiffener sizing",
            "weld size, type, length or inspection",
            "bolt or anchor diameter, grade, spacing or embedment",
            "concrete, grout, floor or bearing capacity",
            "local structural analysis or fabrication release",
        ],
        "references": {
            "interface_register": "simulation/results/tr24x5_bench_joint_interfaces_v1/tr24x5_bench_joint_interface_register_v1.json",
            "space_frame_model": "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v1.py",
        },
        "exports": {
            "blend": str(BLEND.relative_to(ROOT)),
            "glb": str(GLB.relative_to(ROOT)),
            "front_render": str(PNG.relative_to(ROOT)),
            "foot_plan_render": str(FOOT_PLAN_PNG.relative_to(ROOT)),
        },
    }
    MANIFEST.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_apply=True)
    # Front elevation: keeps the three interface zones and their vertical offsets legible.
    bpy.ops.render.render(write_still=True)
    # Separate plan view focuses on the base plate footprint and two anchor markers.
    plan_camera_data = bpy.data.cameras.new("CAMERA DATA | foot plan")
    plan_camera = bpy.data.objects.new("CAMERA | foot plan", plan_camera_data)
    scene.collection.objects.link(plan_camera)
    plan_camera.location = (700.0, 0.0, 4000.0)
    plan_target = Vector((700.0, 0.0, 20.0))
    plan_camera.rotation_euler = (plan_target - plan_camera.location).to_track_quat("-Z", "Y").to_euler()
    plan_camera.data.type = "ORTHO"
    plan_camera.data.ortho_scale = 800.0
    plan_camera.data.clip_start = 1.0
    plan_camera.data.clip_end = 10000.0
    # Hide elevation labels in the plan image; add plan-specific flat annotations.
    text_objects = [obj for obj in scene.objects if obj.get("annotation_only")]
    for obj in text_objects:
        obj.hide_render = True
    plan_label = bpy.data.curves.new("Foot plan title", "FONT")
    plan_label.body = "FOOT PLATE PLAN — VISUAL ANCHOR MARKERS ONLY"
    plan_label.size = 28
    plan_obj = bpy.data.objects.new("LABEL | foot plan title", plan_label)
    scene.collection.objects.link(plan_obj)
    plan_obj.location = (360, -390, 65)
    plan_obj.data.materials.append(MAT["text"])
    plan_obj["annotation_only"] = True
    scene.camera = plan_camera
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 900
    scene.render.filepath = str(FOOT_PLAN_PNG)
    bpy.ops.render.render(write_still=True)
    for obj in text_objects:
        obj.hide_render = False
    plan_obj.hide_render = True
    scene.camera = camera
    scene.render.resolution_x = 2400
    scene.render.resolution_y = 1800
    scene.render.filepath = str(PNG)
    for path in (BLEND, GLB, PNG, FOOT_PLAN_PNG, MANIFEST):
        if not path.exists() or path.stat().st_size < 1000:
            raise RuntimeError(f"Expected output missing or too small: {path}")
    print(json.dumps({
        "blend": str(BLEND),
        "glb": str(GLB),
        "render": str(PNG),
        "foot_plan_render": str(FOOT_PLAN_PNG),
        "manifest": str(MANIFEST),
        "objects": len(bpy.context.scene.objects),
        "status": STATUS,
    }, indent=2))


if __name__ == "__main__":
    main()
