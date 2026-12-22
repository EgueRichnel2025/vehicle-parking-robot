#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build base-column and floor-foot fit-up studies from the TR24x5 model.

Only section candidates, model coordinates, rigid offsets, and existing visual
foot-envelope dimensions are reused. No joint details, plates, welds, bolts,
anchors, holes, materials or fabrication specifications are invented.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SOURCE_MODEL = "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py"
SOURCE_PORTAL = "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py"
BASE_CANDIDATES = [
    {"name": "SHS_50x50x4", "breadth_mm": 50.0, "depth_mm": 50.0, "wall_mm": 4.0},
    {"name": "SHS_60x60x4", "breadth_mm": 60.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "SHS_80x80x5", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 5.0},
]
COLUMN_CANDIDATES = [
    {"name": "SHS_60x60x4", "breadth_mm": 60.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "SHS_80x80x5", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 5.0},
    {"name": "SHS_100x100x6", "breadth_mm": 100.0, "depth_mm": 100.0, "wall_mm": 6.0},
]
BASE_Z_CENTRELINE_MM = 35.0
COLUMN_BASE_REFERENCE_Z_MM = 60.0
BASE_TO_COLUMN_RIGID_OFFSET_MM = (0.0, 0.0, -25.0)
BASE_Y_PHYSICAL_END_Y_MM = 295.0
BASE_X_PHYSICAL_END_X_MM = 500.0
BASE_Y_END_RIGID_OFFSET_MM = 25.0
BASE_X_END_RIGID_OFFSET_MM = 30.0
FLOOR_CONTACT_Z_MM = 5.0
FOOT_PLATE_ENVELOPE_MM = (160.0, 650.0, 20.0)
FOOT_PLATE_CENTRE_Z_MM = 15.0
FOOT_PLATE_TOP_Z_MM = 25.0
FOOT_PLATE_HALF_X_MM = 80.0
FOOT_PLATE_HALF_Y_MM = 325.0
ANCHOR_MARKER_RADIUS_MM = 10.0
ANCHOR_MARKER_Y_MM = (-275.0, 275.0)
LONGITUDINAL_RAIL_CENTRE_Y_MM = (-270.0, 270.0)
BASE_MEMBER_AXIS_Z_MM = BASE_Z_CENTRELINE_MM


class Palette:
    def __init__(self):
        self.items = {}

    def mat(self, key, name, color, metallic=0.0):
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*color, 1.0)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1.0)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = 0.45
        self.items[key] = material
        return material

    def setup(self):
        self.mat("base", "Base SHS | desaturated blue", (0.12, 0.34, 0.52), 0.12)
        self.mat("column", "Column SHS | graphite", (0.28, 0.32, 0.37), 0.10)
        self.mat("plate", "Foot envelope | bronze wire", (0.65, 0.43, 0.16), 0.0)
        self.mat("node", "Reference node | blue", (0.03, 0.25, 0.95), 0.0)
        self.mat("warning", "Unresolved fit-up | red", (0.88, 0.04, 0.025), 0.0)
        self.mat("accent", "Reference geometry | amber", (0.95, 0.52, 0.04), 0.0)
        self.mat("text", "Annotation | charcoal", (0.015, 0.02, 0.025), 0.0)
        self.mat("floor", "Floor reference | grey", (0.48, 0.52, 0.56), 0.0)


M = Palette()


def tag(obj, status, role, metadata=None):
    obj["study_status"] = status
    obj["geometry_role"] = role
    obj["physical_component"] = False
    obj["fabrication_release"] = False
    if metadata:
        for key, value in metadata.items():
            obj[key] = value


def mapped_point(axis, origin, station, u, v):
    ox, oy, oz = origin
    if axis == "X":
        return (ox + station, oy + u, oz + v)
    if axis == "Y":
        return (ox + u, oy + station, oz + v)
    if axis == "Z":
        return (ox + u, oy + v, oz + station)
    raise ValueError(axis)


def hollow_member(name, axis, origin, start, end, width, depth, wall, material, status, metadata=None):
    if end <= start or min(width, depth, wall) <= 0 or 2 * wall >= min(width, depth):
        raise ValueError(f"Invalid section parameters for {name}")
    outer = [(-width/2, -depth/2), (width/2, -depth/2),
             (width/2, depth/2), (-width/2, depth/2)]
    iw, ih = width - 2*wall, depth - 2*wall
    inner = [(-iw/2, -ih/2), (iw/2, -ih/2),
             (iw/2, ih/2), (-iw/2, ih/2)]
    verts = []
    for station, loop in ((start, outer), (end, outer), (start, inner), (end, inner)):
        verts.extend(mapped_point(axis, origin, station, u, v) for u, v in loop)
    faces = []
    for i in range(4):
        j = (i + 1) % 4
        faces.extend(((i, j, 4+j, 4+i), (8+i, 12+i, 12+j, 8+j),
                      (i, j, 8+j, 8+i), (4+i, 4+j, 12+j, 12+i)))
    mesh = bpy.data.meshes.new(f"{name} | ideal hollow section")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    tag(obj, status, "IDEAL_SHARP_CORNER_HOLLOW_SECTION_CANDIDATE", {
        "section_width_mm": width,
        "section_depth_mm": depth,
        "wall_thickness_mm": wall,
        "corner_radius_mm": "UNKNOWN_SHARP_CORNER_IDEALIZATION",
        "end_treatment": "OPEN_SQUARE_CUT_REFERENCE_NOT_FABRICATION_DETAIL",
        **(metadata or {}),
    })
    return obj


def curve_line(name, points, radius, material, status, role):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points)-1)
    for item, point in zip(spline.points, points):
        item.co = (*map(float, point), 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    tag(obj, status, role)
    return obj


def label(body, location, size, status, material=None):
    text = bpy.data.curves.new(f"Label | {body}", "FONT")
    text.body = body
    text.size = size
    obj = bpy.data.objects.new(f"LABEL | {body}", text)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (math.pi/2, 0, 0)
    obj.data.materials.append(material or M.items["text"])
    tag(obj, status, "ANNOTATION_ONLY")
    return obj


def box_wire(name, centre, dims, material, status, role):
    cx, cy, cz = centre
    dx, dy, dz = (v/2 for v in dims)
    points = [(cx+sx*dx, cy+sy*dy, cz+sz*dz)
              for sx, sy, sz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),
             (0,4),(1,5),(2,6),(3,7)]
    for i, j in edges:
        curve_line(f"{name} | edge {i+1}-{j+1}", [points[i], points[j]], 1.6,
                   material, status, role)


def setup_scene(status, title, subtitle):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    M.setup()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (0.90, 0.92, 0.95)
    scene["study_status"] = status
    scene["physical_connection_geometry"] = False
    scene["fabrication_release"] = False
    label(title, (-220, -270, 650), 34, status)
    label(subtitle, (-220, -270, 610), 18, status, M.items["warning"])
    return scene


def configure_camera(target, location, ortho_scale, resolution, png):
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=location)
    camera = bpy.context.object
    camera.name = "CAMERA | fit-up study"
    camera.rotation_euler = (Vector(target)-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = ortho_scale
    camera.data.clip_start = 1.0
    camera.data.clip_end = 12000.0
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(png)


def save_exports(case, out, manifest, png, blend, glb):
    out.mkdir(parents=True, exist_ok=True)
    (out / "renders").mkdir(parents=True, exist_ok=True)
    manifest_path = out / f"{case}.json"
    blend_path = out / f"{case}.blend"
    glb_path = out / f"{case}.glb"
    png_path = out / "renders" / f"{case}_overview.png"
    manifest["exports"] = {
        "blend": str(blend_path.relative_to(ROOT)),
        "glb": str(glb_path.relative_to(ROOT)),
        "overview_png": str(png_path.relative_to(ROOT)),
        "manifest": str(manifest_path.relative_to(ROOT)),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB", export_apply=True)
    bpy.ops.render.render(write_still=True)
    for path in (manifest_path, blend_path, glb_path, png_path):
        if not path.is_file() or path.stat().st_size < 1000:
            raise RuntimeError(f"Invalid export: {path}")
    return {"blend": str(blend_path), "glb": str(glb_path), "png": str(png_path), "manifest": str(manifest_path)}


def base_column_metrics(base, column):
    base_top = BASE_Z_CENTRELINE_MM + base["depth_mm"]/2
    base_bottom = BASE_Z_CENTRELINE_MM - base["depth_mm"]/2
    column_bottom = COLUMN_BASE_REFERENCE_Z_MM
    signed_gap = column_bottom - base_top
    common_x = min(base["breadth_mm"], column["breadth_mm"])
    return {
        "base_member_outer_top_z_mm": base_top,
        "base_member_outer_bottom_z_mm": base_bottom,
        "column_physical_bottom_z_mm": column_bottom,
        "base_top_to_column_bottom_signed_gap_mm": signed_gap,
        "vertical_outer_envelope_interference_mm": max(0.0, -signed_gap),
        "vertical_clear_gap_mm": max(0.0, signed_gap),
        "shared_transverse_width_x_mm": common_x,
        "column_overhang_each_side_x_mm": max(0.0, (column["breadth_mm"]-base["breadth_mm"])/2),
        "base_ledge_each_side_x_mm": max(0.0, (base["breadth_mm"]-column["breadth_mm"])/2),
        "column_footprint_supported_width_fraction_by_outer_envelope": round(common_x/column["breadth_mm"], 6),
        "base_to_column_reference_rigid_offset_xyz_mm": list(BASE_TO_COLUMN_RIGID_OFFSET_MM),
        "interpretation": "OUTER_ENVELOPE_FITUP_ONLY_NOT_BEARING_OR_CONNECTION_CAPACITY",
    }


def build_base_column_study():
    case = "tr24x5_base_column_fitup_study_v1"
    status = "BASE_COLUMN_SECTION_FITUP_ONLY_NO_CONNECTION_DESIGN"
    out = ROOT / "cad/assemblies/test-benches" / case
    png = out / "renders" / f"{case}_overview.png"
    scene = setup_scene(status, "TR24x5 | BASE–COLUMN FIT-UP STUDY V1",
                        "9 unselected SHS pairs | sharp-corner envelopes | no plate, weld, bolt or reinforcement design")
    configs = []
    dx, dz = 650.0, 440.0
    index = 0
    for row, base in enumerate(BASE_CANDIDATES):
        for col_idx, column in enumerate(COLUMN_CANDIDATES):
            index += 1
            ox, oz = col_idx*dx, -row*dz
            base_meta = {"section_name": base["name"], "candidate_status": "UNSELECTED"}
            col_meta = {"section_name": column["name"], "candidate_status": "UNSELECTED"}
            # The two half-members terminate at the shared column-base reference plane.
            hollow_member(f"BASE {index:02d} | front half | {base['name']}", "Y", (ox, 0, BASE_Z_CENTRELINE_MM),
                          -BASE_Y_PHYSICAL_END_Y_MM, 0.0, base["breadth_mm"], base["depth_mm"], base["wall_mm"],
                          M.items["base"], status, base_meta)
            hollow_member(f"BASE {index:02d} | rear half | {base['name']}", "Y", (ox, 0, BASE_Z_CENTRELINE_MM),
                          0.0, BASE_Y_PHYSICAL_END_Y_MM, base["breadth_mm"], base["depth_mm"], base["wall_mm"],
                          M.items["base"], status, base_meta)
            hollow_member(f"COLUMN {index:02d} | {column['name']}", "Z", (ox, 0, 0.0),
                          COLUMN_BASE_REFERENCE_Z_MM, 300.0, column["breadth_mm"], column["depth_mm"], column["wall_mm"],
                          M.items["column"], status, col_meta)
            curve_line(f"BASE {index:02d} | FEM column-base reference Z60",
                       [(ox-100,-145,COLUMN_BASE_REFERENCE_Z_MM),(ox+100,-145,COLUMN_BASE_REFERENCE_Z_MM)],
                       1.5, M.items["node"], status, "FEM_REFERENCE_NODE_Z60")
            metrics = base_column_metrics(base, column)
            label(f"Base {base['name']} / Column {column['name']}",
                  (ox-260,-205,oz+215), 15, status)
            label(f"Signed top gap: {metrics['base_top_to_column_bottom_signed_gap_mm']:+.0f} mm",
                  (ox-260,-205,oz-215), 13, status, M.items["warning"])
            label(f"Column overhang / side: {metrics['column_overhang_each_side_x_mm']:.0f} mm",
                  (ox-260,-205,oz-240), 12, status)
            configs.append({
                "configuration_id": f"BASE-COL-{index:02d}",
                "base_member": {**base, "axis": "GLOBAL_Y", "physical_end_positions_y_mm": [-295.0, 0.0, 295.0]},
                "column": {**column, "axis": "GLOBAL_Z", "physical_bottom_z_mm": 60.0},
                "reference_geometry": {
                    "column_base_reference_node_xyz_mm": [0.0, 0.0, 60.0],
                    "base_member_centerline_z_mm": 35.0,
                    "base_member_end_rigid_offset_xyz_mm": [0.0, 0.0, -25.0],
                },
                "fitup_screen": metrics,
                "selection_status": "UNSELECTED_CANDIDATE",
                "connection_parts_included": False,
            })
    configure_camera((dx, 0, -dz), (dx, -3900, 800), 2900, (3600, 2200), png)
    manifest = {
        "case": case,
        "status": status,
        "date": "2026-12-22",
        "units": "mm",
        "source_model": SOURCE_MODEL,
        "section_candidates": {"base": BASE_CANDIDATES, "column": COLUMN_CANDIDATES},
        "configuration_count": len(configs),
        "configurations": configs,
        "screening_method": "Axis-aligned sharp-corner outer-envelope heights and widths only; no Boolean trim, bearing, weld, contact or local stress calculation.",
        "not_included": ["selected profile", "cut/cope geometry", "seat or cap plate", "gussets or diaphragms", "welds or bolts", "material grades", "bearing/contact analysis", "shell/solid FEA"],
        "decision": "DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_STUDY",
    }
    return save_exports(case, out, manifest, png, None, None)


def foot_metrics(base):
    width = float(base["breadth_mm"])
    depth = float(base["depth_mm"])
    bottom_z = BASE_MEMBER_AXIS_Z_MM-depth/2
    top_z = BASE_MEMBER_AXIS_Z_MM+depth/2
    half = width/2
    rail_offset = abs(ANCHOR_MARKER_Y_MM[1]-LONGITUDINAL_RAIL_CENTRE_Y_MM[1])
    return {
        "base_member_outer_bottom_z_mm": bottom_z,
        "base_member_outer_top_z_mm": top_z,
        "floor_contact_reference_z_mm": FLOOR_CONTACT_Z_MM,
        "member_bottom_to_floor_signed_gap_mm": bottom_z-FLOOR_CONTACT_Z_MM,
        "member_intrusion_below_floor_reference_mm": max(0.0, FLOOR_CONTACT_Z_MM-bottom_z),
        "member_clearance_above_floor_reference_mm": max(0.0, bottom_z-FLOOR_CONTACT_Z_MM),
        "existing_foot_plate_envelope_mm": list(FOOT_PLATE_ENVELOPE_MM),
        "existing_foot_plate_outer_z_mm": [5.0, 25.0],
        "plate_top_to_member_bottom_signed_gap_mm": bottom_z-FOOT_PLATE_TOP_Z_MM,
        "plate_to_member_outer_envelope_interference_mm": max(0.0, FOOT_PLATE_TOP_Z_MM-bottom_z),
        "plate_overhang_each_side_global_x_mm": FOOT_PLATE_HALF_X_MM-half,
        "plate_overhang_each_end_global_y_mm": FOOT_PLATE_HALF_Y_MM-BASE_Y_PHYSICAL_END_Y_MM,
        "anchor_marker_local_positions_xy_mm": [[0.0, y] for y in ANCHOR_MARKER_Y_MM],
        "anchor_marker_radius_mm_visual_only": ANCHOR_MARKER_RADIUS_MM,
        "anchor_marker_to_transverse_member_centerline_x_mm": 0.0,
        "anchor_marker_to_longitudinal_rail_centerline_y_mm": rail_offset,
        "anchor_marker_inside_longitudinal_member_outer_envelope": rail_offset < half,
        "anchor_marker_margin_inside_longitudinal_outer_envelope_mm": max(0.0, half-rail_offset),
        "anchor_marker_to_transverse_member_physical_open_end_y_mm": BASE_Y_PHYSICAL_END_Y_MM-max(abs(y) for y in ANCHOR_MARKER_Y_MM),
        "anchor_marker_requires_undefined_member_wall_penetrations": True,
        "base_member_crossing_count": 2,
        "base_member_crossing_outer_envelope_overlap_box_mm": [width, width, depth],
        "base_member_crossing_outer_envelope_overlap_volume_mm3": width*width*depth,
        "interpretation": "EXISTING_VISUAL_FOOT_ENVELOPE_AND_MEMBER_AXIS_INTERSECTIONS_ONLY_NOT_AN_ANCHOR_OR_FOOTING_DESIGN",
    }


def build_foot_study():
    case = "tr24x5_floor_foot_interface_fitup_study_v1"
    status = "FLOOR_FOOT_INTERFACE_FITUP_ONLY_NO_ANCHOR_DESIGN"
    out = ROOT / "cad/assemblies/test-benches" / case
    png = out / "renders" / f"{case}_overview.png"
    scene = setup_scene(status, "TR24x5 | FLOOR / FOOT FIT-UP STUDY V1",
                        "3 base-section variants | inherited visual plate envelope | red axes are not anchors or holes")
    configs = []
    origins = (0.0, 1500.0, 3000.0)
    for index, (base, ox) in enumerate(zip(BASE_CANDIDATES, origins), 1):
        width, depth, wall = base["breadth_mm"], base["depth_mm"], base["wall_mm"]
        meta = {"section_name": base["name"], "same_candidate_used_for_base_x_and_base_y": True}
        # Transverse base rail on the column line, split only at the inherited end planes.
        hollow_member(f"FOOT {index:02d} | transverse base rail {base['name']}", "Y", (ox,0,BASE_MEMBER_AXIS_Z_MM),
                      -BASE_Y_PHYSICAL_END_Y_MM, BASE_Y_PHYSICAL_END_Y_MM, width, depth, wall,
                      M.items["base"], status, meta)
        # Two longitudinal rails cross the transverse rail at the inherited support lines.
        for rail_i, y in enumerate(LONGITUDINAL_RAIL_CENTRE_Y_MM, 1):
            hollow_member(f"FOOT {index:02d} | longitudinal rail {rail_i} {base['name']}", "X", (ox,y,BASE_MEMBER_AXIS_Z_MM),
                          -BASE_X_PHYSICAL_END_X_MM, BASE_X_PHYSICAL_END_X_MM, width, depth, wall,
                          M.items["base"], status, meta)
            curve_line(f"FOOT {index:02d} | FEM floor support node {rail_i}",
                       [(ox-35,y,FLOOR_CONTACT_Z_MM),(ox+35,y,FLOOR_CONTACT_Z_MM)],
                       2.0, M.items["node"], status, "FEM_FLOOR_SUPPORT_REFERENCE_Z5")
        # Inherited foot envelope shown as an outlined reference, never as a solid plate.
        box_wire(f"FOOT {index:02d} | existing 160x650x20 visual plate envelope",
                 (ox,0,FOOT_PLATE_CENTRE_Z_MM), FOOT_PLATE_ENVELOPE_MM,
                 M.items["plate"], status, "EXISTING_VISUAL_ENVELOPE_NOT_A_DESIGNED_PLATE")
        curve_line(f"FOOT {index:02d} | floor contact datum Z5",
                   [(ox-120,-360,FLOOR_CONTACT_Z_MM),(ox+120,-360,FLOOR_CONTACT_Z_MM)],
                   1.6, M.items["floor"], status, "FLOOR_REFERENCE_ONLY")
        for marker_i, y in enumerate(ANCHOR_MARKER_Y_MM, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=ANCHOR_MARKER_RADIUS_MM, depth=8,
                                                location=(ox,y,27))
            marker = bpy.context.object
            marker.name = f"FOOT {index:02d} | visual anchor marker {marker_i} — NOT AN ANCHOR"
            marker.data.materials.append(M.items["warning"])
            tag(marker, status, "VISUAL_MARKER_NOT_HOLE_OR_ANCHOR", {"specification": "NONE"})
            curve_line(f"FOOT {index:02d} | marker axis {marker_i}",
                       [(ox,y,0),(ox,y,95)], 1.5, M.items["warning"], status,
                       "MARKER_AXIS_CROSSES_UNRESOLVED_MEMBER_ENVELOPES")
        metrics = foot_metrics(base)
        label(f"{base['name']} | t={wall:g} mm", (ox-420,-390,205), 21, status)
        label(f"Plate/member envelope penetration: {metrics['plate_to_member_outer_envelope_interference_mm']:.0f} mm",
              (ox-420,-390,-95), 14, status, M.items["warning"])
        label(f"Member below floor reference: {metrics['member_intrusion_below_floor_reference_mm']:.0f} mm",
              (ox-420,-390,-120), 13, status, M.items["warning"])
        label("Red = unlocated anchor path / member-wall penetration", (ox-420,-390,-145), 12, status, M.items["warning"])
        configs.append({
            "configuration_id": f"FOOT-{index:02d}",
            "base_section": {**base, "used_for": ["base_x", "base_y"]},
            "existing_visual_foot_envelope": {
                "dimensions_xyz_mm": list(FOOT_PLATE_ENVELOPE_MM),
                "centre_xyz_local_mm": [0.0, 0.0, FOOT_PLATE_CENTRE_Z_MM],
                "status": "INHERITED_VISUAL_ENVELOPE_NOT_A_DESIGNED_PLATE",
            },
            "physical_member_end_reference": {
                "transverse_base_y_ends_mm": [-295.0, 295.0],
                "longitudinal_base_x_ends_mm": [-500.0, 500.0],
                "base_member_centerline_z_mm": 35.0,
                "floor_support_reference_z_mm": 5.0,
                "base_y_end_rigid_offset_xyz_mm": [0.0, 25.0, 30.0],
                "base_x_end_rigid_offset_xyz_mm": [30.0, 0.0, 30.0],
            },
            "fitup_screen": metrics,
            "anchor_and_plate_design_status": "UNDEFINED_NO_HOLES_OR_ANCHORS",
            "selection_status": "UNSELECTED_CANDIDATE",
        })
    configure_camera((1500,0,40), (1500,-5200,1250), 4250, (3600,2100), png)
    manifest = {
        "case": case,
        "status": status,
        "date": "2026-12-22",
        "units": "mm",
        "source_model": SOURCE_MODEL,
        "source_foot_envelope": SOURCE_PORTAL,
        "member_candidates": BASE_CANDIDATES,
        "inherited_visual_foot_envelope": {
            "dimensions_xyz_mm": list(FOOT_PLATE_ENVELOPE_MM),
            "centre_z_mm": FOOT_PLATE_CENTRE_Z_MM,
            "floor_contact_reference_z_mm": FLOOR_CONTACT_Z_MM,
            "anchor_marker_positions_xy_mm": [[0.0,y] for y in ANCHOR_MARKER_Y_MM],
        },
        "configuration_count": len(configs),
        "configurations": configs,
        "screening_method": "Plan and height envelope comparison using inherited coordinates. Member crossings are outer-envelope intersections only; marker axes are visual placeholders. No physical plate, anchor, hole, concrete or contact design.",
        "not_included": ["plate thickness or final dimensions", "anchor product, diameter, embedment or hole", "edge-distance or concrete breakout check", "grout/contact specification", "rebar and slab data", "member cut/cope geometry", "welds or bolts", "material grade", "local FEA"],
        "decision": "DO_NOT_FABRICATE_OR_LOAD_FROM_THIS_STUDY",
    }
    return save_exports(case, out, manifest, png, None, None)


def main():
    results = {}
    results["base_column"] = build_base_column_study()
    results["floor_foot"] = build_foot_study()
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
