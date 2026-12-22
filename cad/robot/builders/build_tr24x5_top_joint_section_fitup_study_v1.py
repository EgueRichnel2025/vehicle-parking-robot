#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a parameterized hollow-section fit-up atlas for the TR24x5 top joint.

The model uses only section candidates and rigid offsets already declared by
the 3D space-frame model. Member ends are intentionally untrimmed; no connector
parts, welds, bolts, radii, materials or fabrication dimensions are invented.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_top_joint_section_fitup_study_v1"
OUT = ROOT / "cad/assemblies/test-benches" / CASE
RENDER_DIR = OUT / "renders"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
PNG = RENDER_DIR / f"{CASE}_overview.png"
MANIFEST = OUT / f"{CASE}.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)

STATUS = "UNTRIMMED_SECTION_FITUP_STUDY_NO_CONNECTOR_DESIGN"
SOURCE_MODEL = "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py"
CROSSHEAD_START_MM = -30.0
CROSSHEAD_END_MM = 330.0
COLUMN_START_Z_MM = -280.0
COLUMN_END_Z_MM = 40.0
CROSSHEAD_END_OFFSET_MM = 30.0
COLUMN_TOP_RIGID_OFFSET_MM = 40.0

CROSSHEAD_CANDIDATES = [
    {"name": "RHS_80x60x4", "breadth_mm": 80.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "RHS_80x80x4", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 4.0},
    {"name": "RHS_100x80x5", "breadth_mm": 100.0, "depth_mm": 80.0, "wall_mm": 5.0},
]
COLUMN_CANDIDATES = [
    {"name": "SHS_60x60x4", "breadth_mm": 60.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "SHS_80x80x5", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 5.0},
    {"name": "SHS_100x100x6", "breadth_mm": 100.0, "depth_mm": 100.0, "wall_mm": 6.0},
]

MATS = {}


def material(name, color, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.42
    return mat


def tag(obj, role, metadata=None):
    obj["study_status"] = STATUS
    obj["geometry_role"] = role
    obj["physical_component"] = False
    obj["fabrication_release"] = False
    if metadata:
        for key, value in metadata.items():
            obj[key] = value


def map_section_point(axis, origin, station, u, v):
    ox, oy, oz = origin
    if axis == "X":
        return (ox + station, oy + u, oz + v)
    if axis == "Z":
        return (ox + u, oy + v, oz + station)
    raise ValueError(f"Unsupported extrusion axis: {axis}")


def hollow_box_extrusion(name, axis, origin, start, end, width, height, wall, mat, metadata):
    """Sharp-corner ideal hollow rectangular section, open at both ends."""
    values = (start, end, width, height, wall)
    if not all(math.isfinite(float(v)) for v in values):
        raise ValueError("Non-finite section geometry")
    if end <= start or width <= 0 or height <= 0 or wall <= 0:
        raise ValueError("Invalid hollow-section dimensions")
    if 2.0 * wall >= min(width, height):
        raise ValueError("Wall thickness leaves no internal opening")

    outer = [
        (-width / 2, -height / 2),
        ( width / 2, -height / 2),
        ( width / 2,  height / 2),
        (-width / 2,  height / 2),
    ]
    inner_w, inner_h = width - 2.0 * wall, height - 2.0 * wall
    inner = [
        (-inner_w / 2, -inner_h / 2),
        ( inner_w / 2, -inner_h / 2),
        ( inner_w / 2,  inner_h / 2),
        (-inner_w / 2,  inner_h / 2),
    ]
    verts = []
    for station, loop in ((start, outer), (end, outer), (start, inner), (end, inner)):
        verts.extend(map_section_point(axis, origin, station, u, v) for u, v in loop)

    faces = []
    for i in range(4):
        j = (i + 1) % 4
        # Exterior and interior longitudinal wall faces.
        faces.append((i, j, 4 + j, 4 + i))
        faces.append((8 + i, 12 + i, 12 + j, 8 + j))
        # Annular end faces at the physical cut planes.
        faces.append((i, j, 8 + j, 8 + i))
        faces.append((4 + i, 4 + j, 12 + j, 12 + i))

    mesh = bpy.data.meshes.new(f"{name} | ideal sharp-corner hollow section")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    tag(obj, "UNTRIMMED_HOLLOW_SECTION_CANDIDATE", {
        **metadata,
        "corner_radius_mm": "UNKNOWN_SHARP_CORNER_IDEALIZATION",
        "end_condition": "OPEN_ANNULAR_CUT_FACE_NOT_A_DESIGNED_CONNECTION",
    })
    return obj


def curve_line(name, points, radius, mat, role):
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


def text_label(body, location, size=18, mat=None):
    text = bpy.data.curves.new(f"Label | {body}", "FONT")
    text.body = body
    text.size = size
    text.extrude = 0.0
    obj = bpy.data.objects.new(f"LABEL | {body}", text)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (math.pi / 2, 0, 0)
    obj.data.materials.append(mat or MATS["text"])
    tag(obj, "ANNOTATION_ONLY")
    return obj


def crosshead_variants():
    variants = []
    for section in CROSSHEAD_CANDIDATES:
        if section["breadth_mm"] == section["depth_mm"]:
            variants.append({
                **section,
                "orientation_code": "SQUARE_NO_ROTATION_DIFFERENCE",
                "global_y_width_mm": section["breadth_mm"],
                "global_z_depth_mm": section["depth_mm"],
            })
        else:
            variants.extend([
                {
                    **section,
                    "orientation_code": "BREADTH_ALONG_GLOBAL_Y_DEPTH_ALONG_GLOBAL_Z",
                    "global_y_width_mm": section["breadth_mm"],
                    "global_z_depth_mm": section["depth_mm"],
                },
                {
                    **section,
                    "orientation_code": "ROTATED_90_DEG_BREADTH_ALONG_GLOBAL_Z",
                    "global_y_width_mm": section["depth_mm"],
                    "global_z_depth_mm": section["breadth_mm"],
                },
            ])
    return variants


def evaluate_fitup(cross, column):
    """Gross aligned-envelope overlap only; not contact or capacity analysis."""
    beam_y = float(cross["global_y_width_mm"])
    beam_z = float(cross["global_z_depth_mm"])
    col_x = float(column["breadth_mm"])
    col_y = float(column["depth_mm"])

    overlap_x = max(
        0.0,
        min(CROSSHEAD_END_MM, col_x / 2.0)
        - max(CROSSHEAD_START_MM, -col_x / 2.0),
    )
    overlap_y = max(0.0, min(beam_y, col_y))
    overlap_z = max(
        0.0,
        min(beam_z / 2.0, COLUMN_END_Z_MM)
        - max(-beam_z / 2.0, COLUMN_START_Z_MM),
    )
    signed_crosshead_end_gap = CROSSHEAD_END_OFFSET_MM - col_x / 2.0
    return {
        "gross_envelope_overlap_box_global_XYZ_mm": [
            round(overlap_x, 6), round(overlap_y, 6), round(overlap_z, 6)
        ],
        "gross_envelope_overlap_volume_mm3": round(overlap_x * overlap_y * overlap_z, 6),
        "crosshead_end_plane_vs_column_outboard_face_signed_gap_mm": round(signed_crosshead_end_gap, 6),
        "crosshead_end_intrusion_inside_column_outer_X_envelope_mm": round(max(0.0, -signed_crosshead_end_gap), 6),
        "outboard_gap_to_column_outer_X_face_mm": round(max(0.0, signed_crosshead_end_gap), 6),
        "column_end_protrusion_above_crosshead_top_face_mm": round(
            max(0.0, COLUMN_END_Z_MM - beam_z / 2.0), 6
        ),
        "column_end_recess_below_crosshead_top_face_mm": round(
            max(0.0, beam_z / 2.0 - COLUMN_END_Z_MM), 6
        ),
        "interpretation": "GROSS_ALIGNED_ENVELOPE_INTERSECTION_ONLY_TRIM_AND_CONNECTION_UNRESOLVED",
    }


def build_configuration(index, cross, column, grid_x, grid_z):
    origin = (grid_x, 0.0, grid_z)
    cross_meta = {
        "section_name": cross["name"],
        "section_external_global_YZ_mm": [cross["global_y_width_mm"], cross["global_z_depth_mm"]],
        "wall_mm": cross["wall_mm"],
        "orientation_code": cross["orientation_code"],
        "source_model": SOURCE_MODEL,
    }
    col_meta = {
        "section_name": column["name"],
        "section_external_global_XY_mm": [column["breadth_mm"], column["depth_mm"]],
        "wall_mm": column["wall_mm"],
        "source_model": SOURCE_MODEL,
    }

    hollow_box_extrusion(
        f"CONFIG {index:02d} | Crosshead {cross['name']} | {cross['orientation_code']}",
        "X", origin, CROSSHEAD_START_MM, CROSSHEAD_END_MM,
        cross["global_y_width_mm"], cross["global_z_depth_mm"], cross["wall_mm"],
        MATS["crosshead"], cross_meta,
    )
    hollow_box_extrusion(
        f"CONFIG {index:02d} | Column {column['name']}",
        "Z", origin, COLUMN_START_Z_MM, COLUMN_END_Z_MM,
        column["breadth_mm"], column["depth_mm"], column["wall_mm"],
        MATS["column"], col_meta,
    )

    # Local datum: FEM top-joint node at Z=0. Orange line marks the physical
    # column end at +40 mm; amber line marks the physical crosshead end at -30 mm.
    curve_line(
        f"CONFIG {index:02d} | FEM reference datum",
        [(grid_x - 16, -145, grid_z), (grid_x + 16, -145, grid_z)],
        1.5, MATS["node"], "FEM_REFERENCE_NODE_Z0",
    )
    curve_line(
        f"CONFIG {index:02d} | column physical end datum Z+40",
        [(grid_x - 95, -150, grid_z + COLUMN_END_Z_MM),
         (grid_x + 95, -150, grid_z + COLUMN_END_Z_MM)],
        1.3, MATS["warning"], "COLUMN_PHYSICAL_END_DATUM_Z_PLUS_40",
    )
    curve_line(
        f"CONFIG {index:02d} | crosshead physical end datum X-30",
        [(grid_x + CROSSHEAD_START_MM, -155, grid_z - 90),
         (grid_x + CROSSHEAD_START_MM, -155, grid_z + 90)],
        1.3, MATS["accent"], "CROSSHEAD_PHYSICAL_END_DATUM_X_MINUS_30",
    )

    text_label(
        f"{cross['name']} | {cross['orientation_code'].replace('_', ' ')}",
        (grid_x - 235, -205, grid_z + 190), 13,
    )
    text_label(
        f"{column['name']} | t={column['wall_mm']:g} mm",
        (grid_x - 235, -205, grid_z + 164), 14,
    )
    fit = evaluate_fitup(cross, column)
    text_label(
        f"Overlap envelope X/Y/Z: {fit['gross_envelope_overlap_box_global_XYZ_mm']} mm",
        (grid_x - 235, -205, grid_z - 225), 10, MATS["warning"],
    )

    return {
        "configuration_id": f"TOP-{index:02d}",
        "crosshead": {
            "name": cross["name"],
            "breadth_mm": cross["breadth_mm"],
            "depth_mm": cross["depth_mm"],
            "wall_mm": cross["wall_mm"],
            "orientation_code": cross["orientation_code"],
            "external_global_YZ_mm": [cross["global_y_width_mm"], cross["global_z_depth_mm"]],
            "physical_end_local_X_mm": CROSSHEAD_START_MM,
            "centreline_axis": "GLOBAL_X",
        },
        "column": {
            "name": column["name"],
            "breadth_mm": column["breadth_mm"],
            "depth_mm": column["depth_mm"],
            "wall_mm": column["wall_mm"],
            "external_global_XY_mm": [column["breadth_mm"], column["depth_mm"]],
            "physical_top_end_local_Z_mm": COLUMN_END_Z_MM,
            "centreline_axis": "GLOBAL_Z",
        },
        "reference_geometry": {
            "FEM_node_local_xyz_mm": [0.0, 0.0, 0.0],
            "crosshead_physical_end_offset_xyz_mm": [-CROSSHEAD_END_OFFSET_MM, 0.0, 0.0],
            "column_physical_top_end_offset_xyz_mm": [0.0, 0.0, COLUMN_TOP_RIGID_OFFSET_MM],
            "crosshead_display_span_local_X_mm": [CROSSHEAD_START_MM, CROSSHEAD_END_MM],
            "column_display_span_local_Z_mm": [COLUMN_START_Z_MM, COLUMN_END_Z_MM],
        },
        "fitup_screen": fit,
        "selection_status": "UNSELECTED_CANDIDATE",
        "connection_parts_included": False,
    }


def setup_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    MATS.update({
        "crosshead": material("Crosshead RHS | blue steel", (0.12, 0.34, 0.56), 0.15),
        "column": material("Column SHS | graphite", (0.28, 0.33, 0.38), 0.10),
        "node": material("FEM reference | blue", (0.02, 0.25, 0.95), 0.0),
        "warning": material("Physical datum | red-orange", (0.90, 0.08, 0.025), 0.0),
        "accent": material("Crosshead end datum | amber", (0.98, 0.55, 0.04), 0.0),
        "text": material("Annotation | charcoal", (0.02, 0.025, 0.03), 0.0),
    })

    variants = crosshead_variants()
    configurations = []
    grid_dx = 570.0
    grid_dz = 510.0
    for row, column in enumerate(COLUMN_CANDIDATES):
        for col_idx, cross in enumerate(variants):
            index = row * len(variants) + col_idx + 1
            configurations.append(build_configuration(
                index, cross, column,
                grid_x=col_idx * grid_dx,
                grid_z=-row * grid_dz,
            ))

    centre_x = (len(variants) - 1) * grid_dx / 2.0
    centre_z = -(len(COLUMN_CANDIDATES) - 1) * grid_dz / 2.0
    text_label("TR24x5 | TOP JOINT — HOLLOW SECTION FIT-UP ATLAS V1",
               (-250, -230, 570), 34, MATS["text"])
    text_label("15 unselected combinations | untrimmed candidate tubes | no connector design",
               (-250, -230, 525), 20, MATS["warning"])
    text_label("Blue = RHS crosshead | Graphite = SHS column | Red = physical-end datum",
               (-250, -230, 492), 17, MATS["text"])
    text_label("FEM node Z=0 | column physical end Z=+40 | crosshead physical end X=-30",
               (-250, -230, 460), 16, MATS["text"])

    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=(centre_x, -4900.0, centre_z + 1120.0))
    camera = bpy.context.object
    camera.name = "CAMERA | top joint fit-up atlas"
    target = Vector((centre_x, 0.0, centre_z))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 3350.0
    camera.data.clip_start = 1.0
    camera.data.clip_end = 12000.0
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (0.90, 0.92, 0.95)
    scene.render.resolution_x = 3600
    scene.render.resolution_y = 2400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PNG)
    scene["study_status"] = STATUS
    scene["selected_crosshead"] = False
    scene["selected_column"] = False
    scene["fabrication_release"] = False
    scene["connection_geometry_included"] = False

    summary = {
        "case": CASE,
        "status": STATUS,
        "date": "2026-12-22",
        "units": "mm",
        "source_model": SOURCE_MODEL,
        "reference_convention": {
            "FEM_top_joint_node_local_xyz_mm": [0.0, 0.0, 0.0],
            "column_top_physical_end_local_xyz_mm": [0.0, 0.0, COLUMN_TOP_RIGID_OFFSET_MM],
            "crosshead_physical_end_local_xyz_mm": [-CROSSHEAD_END_OFFSET_MM, 0.0, 0.0],
            "crosshead_axis": "GLOBAL_X",
            "column_axis": "GLOBAL_Z",
        },
        "candidate_catalogues": {
            "crosshead": CROSSHEAD_CANDIDATES,
            "column": COLUMN_CANDIDATES,
        },
        "crosshead_orientation_variants": variants,
        "configuration_count": len(configurations),
        "configurations": configurations,
        "screening_method": (
            "Aligned axis-aligned outer-envelope intersection only. Sharp corners, "
            "no radii, no Boolean trimming, no contact, no local wall deformation, "
            "no loads, no material strength and no connection capacity."
        ),
        "not_included": [
            "selected section or section orientation",
            "cutting, cope, notch, cope radius or fish-mouth fit-up",
            "connection plates, caps, diaphragms or gussets",
            "welds, weld sizes, bolts, holes or fastener patterns",
            "material grade, manufacturing tolerances or corrosion allowance",
            "shell/solid FEA, contact or local stress analysis",
        ],
        "required_next_inputs": [
            "actual supplier section data including corner radii and tolerances",
            "selected crosshead and column sections/orientation",
            "physical assembly and cut/fit-up preference",
            "joining process and shop accessibility/capability",
            "approved load combinations and material grades",
        ],
        "decision": "DO_NOT_FABRICATE_OR_LOAD_FROM_THIS_FITUP_STUDY",
        "exports": {
            "blend": str(BLEND.relative_to(ROOT)),
            "glb": str(GLB.relative_to(ROOT)),
            "overview_png": str(PNG.relative_to(ROOT)),
            "manifest": str(MANIFEST.relative_to(ROOT)),
        },
    }
    MANIFEST.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_apply=True)
    bpy.ops.render.render(write_still=True)

    for path in (BLEND, GLB, PNG, MANIFEST):
        if not path.is_file() or path.stat().st_size < 1000:
            raise RuntimeError(f"Missing or invalid export: {path}")
    print(json.dumps({
        "status": STATUS,
        "configuration_count": len(configurations),
        "objects": len(scene.objects),
        "blend": str(BLEND),
        "glb": str(GLB),
        "overview_png": str(PNG),
        "manifest": str(MANIFEST),
    }, indent=2))


def main():
    setup_scene()


if __name__ == "__main__":
    main()
