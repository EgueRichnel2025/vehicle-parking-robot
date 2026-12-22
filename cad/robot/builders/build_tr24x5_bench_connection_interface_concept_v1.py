#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a non-fabrication CAD atlas of TR24x5 frame connection interfaces.

This scene reuses only member/foot envelope dimensions already present in the
portal concept. It deliberately does not create plate thicknesses, gusset
sizes, weld beads, bolt holes, anchors or a rated structural connection.
"""
from __future__ import annotations

import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_bench_connection_interface_concept_v1"
OUT = ROOT / "cad/assemblies/test-benches" / CASE
RENDER_DIR = OUT / "renders"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
FRONT_PNG = RENDER_DIR / f"{CASE}_elevations.png"
FOOT_PNG = RENDER_DIR / f"{CASE}_foot_plan.png"
MANIFEST = OUT / f"{CASE}.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)

STATUS = "CONNECTION_INTERFACE_CONCEPT_ENVELOPES_ONLY_NO_FABRICATION_RELEASE"
MATERIALS: dict[str, bpy.types.Material] = {}


def material(name: str, color, metallic: float = 0.0, alpha: float = 1.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, alpha)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, alpha)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = 0.48
    if alpha < 1.0:
        mat.blend_method = "BLEND"
        mat.use_nodes = True
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def tag(obj, role: str, *, physical_component: bool = False, details=None):
    obj["geometry_status"] = STATUS
    obj["interface_role"] = role
    obj["physical_component"] = physical_component
    obj["fabrication_release"] = False
    if details:
        for key, value in details.items():
            if value is not None:
                obj[key] = value


def box(name: str, location, dimensions, mat, role: str, details=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Envelope edge softening | display only", "BEVEL")
    bevel.width = 1.2
    bevel.segments = 2
    tag(obj, role, physical_component=False, details=details)
    return obj


def surface(name: str, points, mat, role: str):
    verts = [tuple(map(float, point)) for point in points]
    mesh = bpy.data.meshes.new(f"{name} | zero-thickness surface")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    tag(obj, role, physical_component=False, details={"thickness_mm": "NOT_DEFINED_ZERO_THICKNESS_DISPLAY_SURFACE"})
    return obj


def line(name: str, points, radius: float, mat, role: str):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for item, point in zip(spline.points, points):
        item.co = (*map(float, point), 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    tag(obj, role)
    return obj


def cylinder(name: str, location, radius: float, depth: float, mat, role: str):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    tag(obj, role, details={"is_hole_or_anchor": False})
    return obj


def label(text: str, location, size: float = 24, mat=None, role="ANNOTATION_ONLY"):
    curve = bpy.data.curves.new(f"Label | {text}", "FONT")
    curve.body = text
    curve.size = size
    curve.extrude = 0.0
    obj = bpy.data.objects.new(f"LABEL | {text}", curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    # Elevation views face a camera looking from global -Y.
    obj.rotation_euler = (1.57079632679, 0.0, 0.0)
    obj.data.materials.append(mat or MATERIALS["text"])
    tag(obj, role)
    return obj


def orient_front_camera(target, ortho_scale, filepath, resolution=(2400, 1350)):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=(target[0], -3200.0, target[2] + 220.0))
    camera = bpy.context.object
    camera.name = f"CAMERA | {Path(filepath).stem}"
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = ortho_scale
    camera.data.clip_start = 1.0
    camera.data.clip_end = 10000.0
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(filepath)
    bpy.ops.render.render(write_still=True)
    return camera


def build_top_interface(origin_x=-650.0):
    """Local elevation of the existing 80x80/60x60 visual envelopes."""
    x = origin_x
    # Existing portal builder envelopes: crosshead 80 high; upright 60x60.
    box("TOP | crosshead envelope 80x80", (x, 0, 100), (760, 80, 80), MATERIALS["beam"],
        "MEMBER_ENVELOPE_NOT_SELECTED_SECTION", {"source_dimensions_mm": [760, 80, 80]})
    box("TOP | column envelope 60x60", (x, 0, -20), (60, 60, 320), MATERIALS["column"],
        "MEMBER_ENVELOPE_NOT_SELECTED_SECTION", {"source_dimensions_mm": [60, 60, 320]})
    # The existing model's physical column end is 40 mm above the top FEM node.
    surface("TOP | column end reference surface 60x60", [
        (x - 30, -31, 140), (x + 30, -31, 140),
        (x + 30, 31, 140), (x - 30, 31, 140),
    ], MATERIALS["contact"], "CONTACT_REFERENCE_SURFACE_NOT_A_PLATE")
    # Outline, not a weld bead or connector plate.
    line("TOP | interface boundary trace", [
        (x - 40, -42, 60), (x + 40, -42, 60),
        (x + 40, -42, 140), (x - 40, -42, 140), (x - 40, -42, 60),
    ], 1.8, MATERIALS["trace"], "INTERFACE_BOUNDARY_TRACE_NOT_WELD")
    cylinder("TOP | FEM reference node Z1100", (x, -70, 100), 8, 8, MATERIALS["node"], "FEM_REFERENCE_NODE")
    label("A  |  TRAVERSE - MONTANT", (x - 340, -90, 285), 30)
    label("Enveloppes visuelles : traverse 80x80 / montant 60x60", (x - 340, -90, 245), 19)
    label("Recouvrement CAO-FEM déclaré : 60 x 60 x 80 mm", (x - 340, -90, -235), 19)
    label("Extrémité du montant Z=1140 / noeud FEM Z=1100", (x - 340, -90, -270), 18)
    label("Plaques, goussets, diaphragmes et soudures : NON DEFINIS", (x - 340, -90, -305), 18, MATERIALS["warning"])


def build_base_interface(origin_x=650.0):
    """Local elevation: column footprint over the transverse base-member top."""
    x = origin_x
    # Remap global Y to the horizontal drawing axis for readability.
    box("BASE | transverse member envelope 50x50", (x, 0, 35), (590, 50, 50), MATERIALS["base"],
        "MEMBER_ENVELOPE_NOT_SELECTED_SECTION", {"source_dimensions_mm": [590, 50, 50], "global_axis": "Y shown horizontally"})
    box("BASE | column envelope 60x60", (x, 0, 210), (60, 60, 300), MATERIALS["column"],
        "MEMBER_ENVELOPE_NOT_SELECTED_SECTION", {"source_dimensions_mm": [60, 60, 300]})
    surface("BASE | nominal contact patch 50x50", [
        (x - 25, -26, 60), (x + 25, -26, 60),
        (x + 25, 26, 60), (x - 25, 26, 60),
    ], MATERIALS["contact"], "CONTACT_REFERENCE_SURFACE_NOT_A_PLATE")
    # A 60x60 column on a 50x50 transverse member leaves 5 mm nominal overhang each side.
    for dx in (-25, 25):
        line(f"BASE | member edge x={dx:+.0f}", [(x + dx, -34, 60), (x + dx, 34, 60)],
             1.5, MATERIALS["trace"], "CONTACT_EDGE_TRACE")
    cylinder("BASE | FEM column-base node Z60", (x, -72, 60), 8, 8, MATERIALS["node"], "FEM_REFERENCE_NODE")
    label("B  |  MONTANT - TRAVERSE DE BASE", (x - 280, -90, 400), 30)
    label("Enveloppes candidates minimales : montant 60x60 / base 50x50", (x - 280, -90, 360), 18)
    label("Débord géométrique nominal : 5 mm par côté", (x - 280, -90, -55), 19)
    label("Plan de contact géométrique Z=60 mm", (x - 280, -90, -90), 19)
    label("Renfort local, platine ou soudure : NON DEFINIS", (x - 280, -90, -125), 19, MATERIALS["warning"])


def build_foot_plan(origin_x=2100.0):
    """Plan-view of one existing long foot envelope and its blocked markers."""
    x = origin_x
    # The 160x650x20 envelope is inherited from the original concept builder.
    box("FOOT | existing plate envelope 160x650x20", (x, 0, 15), (160, 650, 20), MATERIALS["plate"],
        "EXISTING_VISUAL_FOOT_ENVELOPE_NOT_PLATE_DESIGN", {"source_dimensions_mm": [160, 650, 20]})
    box("FOOT | transverse base-member envelope 50x590x50", (x, 0, 35), (50, 590, 50), MATERIALS["base"],
        "MEMBER_ENVELOPE_NOT_SELECTED_SECTION", {"source_dimensions_mm": [50, 590, 50], "global_axis": "Y"})
    for y in (-270, 270):
        box(f"FOOT | longitudinal rail at y={y:+.0f}", (x, y, 35), (340, 50, 50), MATERIALS["beam"],
            "MEMBER_ENVELOPE_NOT_SELECTED_SECTION", {"source_dimensions_mm": [340, 50, 50]})
    # These are the original visual marker coordinates. They are intentionally red:
    # each marker axis is contained inside the transverse member envelope.
    for y in (-275, 275):
        cylinder(f"FOOT | BLOCKED anchor marker y={y:+.0f}", (x, y, 63), 10, 8,
                 MATERIALS["warning"], "BLOCKED_VISUAL_MARKER_NOT_HOLE_OR_ANCHOR")
        line(f"FOOT | blocked marker axis y={y:+.0f}", [(x, y, 8), (x, y, 86)],
             1.4, MATERIALS["warning"], "BLOCKED_MARKER_AXIS_NOT_ANCHOR")
    # Outline of the inherited foot-envelope perimeter, not a plate edge to manufacture.
    line("FOOT | visual envelope perimeter", [
        (x - 80, -325, 27), (x + 80, -325, 27),
        (x + 80, 325, 27), (x - 80, 325, 27), (x - 80, -325, 27),
    ], 1.5, MATERIALS["trace"], "EXISTING_VISUAL_ENVELOPE_TRACE")


def setup_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    MATERIALS.update({
        "beam": material("Crosshead | muted blue", (0.12, 0.30, 0.52), 0.12),
        "column": material("Column | graphite", (0.24, 0.29, 0.34), 0.10),
        "base": material("Base members | steel blue", (0.22, 0.38, 0.48), 0.08),
        "plate": material("Existing foot envelope | bronze", (0.48, 0.36, 0.18), 0.08),
        "contact": material("Contact reference | cyan", (0.05, 0.72, 0.82), 0.0),
        "trace": material("Interface trace | amber", (0.95, 0.56, 0.06), 0.0),
        "node": material("FEM reference node | blue", (0.03, 0.38, 0.95), 0.0),
        "warning": material("Blocked / undefined | red", (0.82, 0.035, 0.025), 0.0),
        "text": material("Annotation | charcoal", (0.015, 0.02, 0.03), 0.0),
        "ground": material("Floor plane | grey", (0.66, 0.69, 0.72), 0.0),
    })
    build_top_interface()
    build_base_interface()
    build_foot_plan()
    label("TR24x5 | ATLAS DES INTERFACES DE LIAISON - V1", (-1100, -100, 520), 42)
    label("ENVELOPPES EXISTANTES / CONTACTS DE REFERENCE / AUCUNE PIECE DE LIAISON DIMENSIONNEE", (-1100, -100, 475), 21, MATERIALS["warning"])

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (0.88, 0.90, 0.93)
    scene.render.image_settings.file_format = "PNG"
    scene["geometry_status"] = STATUS
    scene["physical_connection_geometry"] = False
    scene["structural_release"] = False


def export_all():
    scene = bpy.context.scene
    # Render two complementary views: elevation for top/base joints, plan for foot.
    front_camera = orient_front_camera((0, 0, 45), 2400, FRONT_PNG)
    bpy.data.objects.remove(front_camera, do_unlink=True)

    # Top-down camera for the foot panel only.
    bpy.ops.object.camera_add(location=(2100, 0, 1800))
    foot_camera = bpy.context.object
    foot_camera.name = "CAMERA | foot plate plan"
    foot_camera.rotation_euler = (0.0, 0.0, 0.0)
    foot_camera.rotation_euler = (0.0, 0.0, 0.0)
    foot_camera.rotation_euler = Vector((0.0, 0.0, -1.0)).to_track_quat("-Z", "Y").to_euler()
    foot_camera.data.type = "ORTHO"
    foot_camera.data.ortho_scale = 860
    foot_camera.data.clip_start = 1
    foot_camera.data.clip_end = 5000
    scene.camera = foot_camera
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1400
    scene.render.filepath = str(FOOT_PNG)
    bpy.ops.render.render(write_still=True)
    scene.camera = foot_camera

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_apply=True)

    metadata = {
        "case": CASE,
        "status": STATUS,
        "units": "mm",
        "scope": "Local interface atlas using inherited solid envelope proxies and reference/contact traces. It is not a plate/gusset/weld/bolt/anchor design.",
        "interface_families": [
            {"id": "TOP_LEFT_AND_RIGHT", "type": "crosshead_to_column", "count": 2,
             "source_overlap_envelope_mm": [60.0, 60.0, 80.0],
             "open_items": ["actual profile and wall thickness", "end preparation", "gusset/diaphragm topology", "weld or bolt details", "local wall checks"]},
            {"id": "BASE_COLUMN_LEFT_AND_RIGHT", "type": "column_to_transverse_base_member", "count": 2,
             "reference_candidate_envelopes_mm": {"column": [60.0, 60.0], "base_member": [50.0, 50.0]},
             "nominal_overhang_each_side_mm": 5.0,
             "open_items": ["selected profiles", "contact detail", "local wall reinforcement", "plate/gusset topology", "weld or bolt details"]},
            {"id": "FOUR_FLOOR_SUPPORTS", "type": "base_grillage_to_floor", "count": 4,
             "inherited_visual_foot_envelope_mm": [160.0, 650.0, 20.0],
             "blocked_marker_coordinates_local_mm": [[0.0, -275.0], [0.0, 275.0]],
             "open_items": ["true anchor pattern", "plate sizing", "anchor type/diameter/grade/embedment", "concrete slab properties", "base contact/grout"]},
        ],
        "source_dimensions": {
            "portal_builder": "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py",
            "space_frame_model": "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py",
            "joint_register": "simulation/results/tr24x5_bench_joint_interfaces_v2/tr24x5_bench_joint_interface_register_v2.json",
        },
        "not_defined": [
            "plate thicknesses or detailed plate boundaries",
            "gusset/diaphragm/stiffener dimensions",
            "weld process, type, throat, length or inspection class",
            "bolt diameter, grade, count, pitch, edge distance or hole geometry",
            "anchor type, diameter, grade, spacing or embedment",
            "concrete grade, slab thickness, edge distance or breakout resistance",
            "local shell/solid FEA, mesh or connection stiffness",
        ],
        "critical_geometry_observation": "The inherited anchor markers at local Y=±275 mm are located inside the 50 mm transverse base-member envelope; they are blocked visual markers, not holes or valid anchor coordinates.",
        "physical_component_geometry_created": False,
        "structural_release": False,
        "decision": "INTERFACE_ATLAS_ONLY_DO_NOT_FABRICATE_OR_LOAD",
        "exports": {
            "blend": str(BLEND.relative_to(ROOT)),
            "glb": str(GLB.relative_to(ROOT)),
            "elevations_render": str(FRONT_PNG.relative_to(ROOT)),
            "foot_plan_render": str(FOOT_PNG.relative_to(ROOT)),
        },
    }
    MANIFEST.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    for path in (BLEND, GLB, FRONT_PNG, FOOT_PNG, MANIFEST):
        if not path.is_file() or path.stat().st_size < 1000:
            raise RuntimeError(f"Missing or too-small export: {path}")
    print(json.dumps({
        "status": STATUS,
        "objects": len(scene.objects),
        "blend": str(BLEND),
        "glb": str(GLB),
        "elevations_render": str(FRONT_PNG),
        "foot_plan_render": str(FOOT_PNG),
        "manifest": str(MANIFEST),
    }, indent=2))


if __name__ == "__main__":
    setup_scene()
    export_all()
