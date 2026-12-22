#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a schematic atlas of V2 rigid-arm kinematic offsets (not hardware)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_bench_rigid_offset_atlas_v2"
OUT = ROOT / "cad/assemblies/test-benches" / CASE
RENDER_DIR = OUT / "renders"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
PNG = RENDER_DIR / f"{CASE}_front.png"
MANIFEST = OUT / f"{CASE}.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)

STATUS = "KINEMATIC_RIGID_OFFSET_SCHEMATIC_NOT_PHYSICAL_JOINT"
MATERIALS = {}


def mat(name, color, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.42
    return material


def rod(name, a, b, radius, material, status_tag="SCHEMATIC_CENTERLINE"):
    start, end = Vector(a), Vector(b)
    delta = end - start
    if delta.length < 1e-9:
        raise ValueError(f"Zero-length schematic rod: {name}")
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24, radius=radius, depth=delta.length, location=(start + end) / 2.0
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(delta.normalized())
    obj.data.materials.append(material)
    obj["geometry_status"] = STATUS
    obj["schematic_role"] = status_tag
    obj["physical_component"] = False
    return obj


def marker(name, point, radius, material, role):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius, location=point)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    obj["geometry_status"] = STATUS
    obj["schematic_role"] = role
    obj["physical_component"] = False
    return obj


def label(body, point, size=28, material=None):
    curve = bpy.data.curves.new(f"Label | {body}", "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.08
    obj = bpy.data.objects.new(f"LABEL | {body}", curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = point
    # Face the camera, which views the diagram from global -Y.
    obj.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    obj.data.materials.append(material or MATERIALS["text"])
    obj["annotation_only"] = True
    obj["geometry_status"] = STATUS
    return obj


def point3(origin, local):
    return tuple(float(origin[i] + local[i]) for i in range(3))


def build_floor_to_base_x(origin):
    ox, oy, oz = origin
    ref = point3(origin, (0, 0, 0))
    physical = point3(origin, (30, 0, 30))
    rod("BASE X | physical member centreline", point3(origin, (30, 0, 30)),
        point3(origin, (340, 0, 30)), 6, MATERIALS["beam"])
    rod("BASE X | rigid kinematic offset r=(30,0,30)", ref, physical,
        2.8, MATERIALS["offset"], "KINEMATIC_OFFSET_NOT_HARDWARE")
    marker("BASE X | floor reference node Z5", ref, 11, MATERIALS["reference"], "REFERENCE_NODE")
    marker("BASE X | physical beam end", physical, 8, MATERIALS["physical"], "PHYSICAL_MEMBER_END")
    rod("BASE X | floor reference plane", point3(origin, (-35, 0, -6)),
        point3(origin, (350, 0, -6)), 1.3, MATERIALS["ground"], "REFERENCE_PLANE")
    label("A  |  BASE X / FLOOR", point3(origin, (-10, 0, 140)), 33)
    label("r = (+30, 0, +30) mm", point3(origin, (10, 0, 95)), 25, MATERIALS["offset"])
    label("support node Z=5  →  beam axis Z=35", point3(origin, (-10, 0, -55)), 25)


def build_floor_to_base_y(origin):
    # Schematic view remaps global Y to the horizontal drawing axis.
    ref = point3(origin, (0, 0, 0))
    physical = point3(origin, (-25, 0, 30))
    rod("BASE Y | physical member centreline", point3(origin, (-335, 0, 30)),
        physical, 6, MATERIALS["beam"])
    rod("BASE Y | rigid kinematic offset r=(0,-25,30)", ref, physical,
        2.8, MATERIALS["offset"], "KINEMATIC_OFFSET_NOT_HARDWARE")
    marker("BASE Y | floor reference node", ref, 11, MATERIALS["reference"], "REFERENCE_NODE")
    marker("BASE Y | physical beam end", physical, 8, MATERIALS["physical"], "PHYSICAL_MEMBER_END")
    rod("BASE Y | floor reference plane", point3(origin, (-350, 0, -6)),
        point3(origin, (45, 0, -6)), 1.3, MATERIALS["ground"], "REFERENCE_PLANE")
    label("B  |  BASE Y / FLOOR", point3(origin, (-335, 0, 140)), 33)
    label("r = (0, −25, +30) mm", point3(origin, (-325, 0, 95)), 25, MATERIALS["offset"])
    label("drawing horizontal axis represents global Y", point3(origin, (-330, 0, -55)), 18)


def build_base_column(origin):
    ref = point3(origin, (0, 0, 0))
    beam_end = point3(origin, (0, 0, -25))
    rod("COLUMN BASE | base member centreline", point3(origin, (-300, 0, -25)),
        beam_end, 6, MATERIALS["beam"])
    rod("COLUMN BASE | rigid offset r=(0,0,-25)", ref, beam_end,
        2.8, MATERIALS["offset"], "KINEMATIC_OFFSET_NOT_HARDWARE")
    rod("COLUMN BASE | column centreline", ref, point3(origin, (0, 0, 310)),
        7, MATERIALS["column"])
    marker("COLUMN BASE | contact reference node Z60", ref, 11, MATERIALS["reference"], "REFERENCE_NODE")
    marker("COLUMN BASE | base member centreline end Z35", beam_end, 8, MATERIALS["physical"], "PHYSICAL_MEMBER_END")
    label("C  |  COLUMN / BASE", point3(origin, (-285, 0, 380)), 33)
    label("r = (0, 0, −25) mm", point3(origin, (-285, 0, 330)), 25, MATERIALS["offset"])
    label("column contact Z=60  /  base axis Z=35", point3(origin, (-285, 0, -100)), 18)


def build_top_joint(origin):
    ref = point3(origin, (0, 0, 0))
    column_end = point3(origin, (0, 0, 40))
    rod("TOP JOINT | column centreline", point3(origin, (0, 0, -310)),
        column_end, 7, MATERIALS["column"])
    rod("TOP JOINT | column top rigid offset r=(0,0,40)", ref, column_end,
        2.8, MATERIALS["offset"], "KINEMATIC_OFFSET_NOT_HARDWARE")
    # Crosshead has a 30 mm overhang beyond the column-axis reference node.
    rod("TOP JOINT | physical crosshead centreline", point3(origin, (-340, 0, 0)),
        point3(origin, (340, 0, 0)), 7, MATERIALS["beam"])
    marker("TOP JOINT | reference node at Z1100", ref, 11, MATERIALS["reference"], "REFERENCE_NODE")
    marker("TOP JOINT | physical column end Z1140", column_end, 8, MATERIALS["physical"], "PHYSICAL_MEMBER_END")
    rod("TOP JOINT | left crosshead overhang vector", point3(origin, (-310, 0, 0)),
        point3(origin, (-340, 0, 0)), 2.8, MATERIALS["offset"], "KINEMATIC_OFFSET_NOT_HARDWARE")
    rod("TOP JOINT | right crosshead overhang vector", point3(origin, (310, 0, 0)),
        point3(origin, (340, 0, 0)), 2.8, MATERIALS["offset"], "KINEMATIC_OFFSET_NOT_HARDWARE")
    marker("TOP JOINT | left reference", point3(origin, (-310, 0, 0)), 9, MATERIALS["reference"], "REFERENCE_NODE")
    marker("TOP JOINT | right reference", point3(origin, (310, 0, 0)), 9, MATERIALS["reference"], "REFERENCE_NODE")
    label("D  |  COLUMN TOP / CROSSHEAD", point3(origin, (-340, 0, 380)), 33)
    label("column: r = (0, 0, +40) mm", point3(origin, (-340, 0, 325)), 19, MATERIALS["offset"])
    label("crosshead overhang: ±30 mm in X", point3(origin, (-340, 0, -365)), 23, MATERIALS["offset"])


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    MATERIALS.update({
        "beam": mat("Physical member centreline | blue", (0.06, 0.28, 0.58), 0.10),
        "column": mat("Column centreline | graphite", (0.15, 0.20, 0.27), 0.10),
        "reference": mat("Reference node | blue", (0.03, 0.45, 0.92), 0.1),
        "physical": mat("Physical beam end | green", (0.10, 0.62, 0.30), 0.1),
        "offset": mat("Rigid kinematic offset | amber", (0.88, 0.32, 0.025), 0.0),
        "ground": mat("Floor reference | grey", (0.48, 0.54, 0.60), 0.0),
        "text": mat("Annotation | charcoal", (0.008, 0.012, 0.02), 0.0),
        "warning": mat("Warning | red", (0.62, 0.015, 0.015), 0.0),
    })

    # Four separate schematic panels; dimensions remain in millimetres.
    build_floor_to_base_x((-1300, 0, 0))
    build_floor_to_base_y((-450, 0, 0))
    build_base_column((400, 0, 250))
    build_top_joint((1350, 0, 360))

    label("TR24×5 — RIGID OFFSET ATLAS / V2", (-1450, 0, 820), 52)
    label("BLUE = REFERENCE NODE  |  GREEN = PHYSICAL MEMBER END  |  AMBER = KINEMATIC ARM", (-1450, 0, 760), 25)
    label("SCHEMATIC ONLY — THE AMBER ARMS ARE NOT PLATES, GUSSETS OR FABRICATED PARTS", (-1450, 0, 700), 23, MATERIALS["warning"])
    label("Offsets correct beam-line coordinates; connection stiffness and local geometry remain unmodelled.", (-1450, 0, 650), 25)

    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=(900, -4200, 550))
    camera = bpy.context.object
    camera.name = "CAMERA | rigid offset atlas front"
    target = Vector((0, 0, 170))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3600
    camera.data.clip_start = 1
    camera.data.clip_end = 10000
    scene.camera = camera

    bpy.ops.object.light_add(type="AREA", location=(-500, -1200, 1500))
    bpy.context.object.data.energy = 2300
    bpy.context.object.data.size = 2200
    bpy.ops.object.light_add(type="AREA", location=(1700, 900, 950))
    bpy.context.object.data.energy = 1500
    bpy.context.object.data.size = 1800

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = False
    scene.display.shading.show_cavity = False
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.88, 0.91, 0.95)
    scene.render.resolution_x = 2600
    scene.render.resolution_y = 1250
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PNG)
    scene["geometry_status"] = STATUS
    scene["physical_connection_geometry"] = False
    scene["structural_release"] = False

    metadata = {
        "case": CASE,
        "status": STATUS,
        "units": "mm",
        "scope": "Schematic view of five exact rigid-arm offset families used in the V2 beam model.",
        "offset_families": [
            {"name": "base_x_floor", "r_mm": [30.0, 0.0, 30.0]},
            {"name": "base_y_floor_front", "r_mm": [0.0, -25.0, 30.0]},
            {"name": "base_y_floor_rear", "r_mm": [0.0, 25.0, 30.0]},
            {"name": "base_to_column_contact", "r_mm": [0.0, 0.0, -25.0]},
            {"name": "column_top", "r_mm": [0.0, 0.0, 40.0]},
            {"name": "crosshead_overhang", "r_mm": [30.0, 0.0, 0.0]},
        ],
        "not_included": [
            "fabricated connector plates or brackets",
            "gussets, stiffeners and diaphragms",
            "welds, bolts, anchors or holes",
            "material thickness, grade or capacity",
            "local shell/solid finite-element model",
        ],
        "references": {
            "space_frame_solver": "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py",
            "space_frame_report": "simulation/results/tr24x5_bench_space_frame_v2/tr24x5_bench_space_frame_v2.json",
        },
        "exports": {
            "blend": str(BLEND.relative_to(ROOT)),
            "glb": str(GLB.relative_to(ROOT)),
            "render": str(PNG.relative_to(ROOT)),
        },
    }
    MANIFEST.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_apply=True)
    bpy.ops.render.render(write_still=True)
    for path in (BLEND, GLB, PNG, MANIFEST):
        if not path.is_file() or path.stat().st_size < 1000:
            raise RuntimeError(f"Missing or too-small export: {path}")
    print(json.dumps({
        "status": STATUS,
        "objects": len(scene.objects),
        "blend": str(BLEND),
        "glb": str(GLB),
        "render": str(PNG),
        "manifest": str(MANIFEST),
    }, indent=2))


if __name__ == "__main__":
    main()
