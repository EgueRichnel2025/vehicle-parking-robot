#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build three separate schematic Blender mockups for V3 base-foot joint concepts.

Only the existing V3 proxy envelopes are dimensioned references. Every connector
is represented by a zero-thickness surface or graphic line and is explicitly
excluded from fabrication, structural and anchorage use.
"""
from __future__ import annotations
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_v3_base_foot_architecture_mockups_v1"
OUT = ROOT / "cad/assemblies/test-benches" / CASE
RENDERS = OUT / "renders"
MANIFEST = OUT / f"{CASE}.json"
ARCH_STUDY = ROOT / "simulation/results/tr24x5_v3_base_foot_connection_architecture_study_v1/tr24x5_v3_base_foot_connection_architecture_study_v1.json"
GEOMETRY_REGISTER = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
CAD_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)

STATUS = "SCHEMATIC_MOCKUP_ZERO_THICKNESS_CONNECTOR_MARKERS_NOT_FOR_FABRICATION"
DISPLAY_EXPLODE_Z_MM = -35.0
LINE_RADIUS_MM = 2.2  # purely graphical line weight; not a member dimension


def mat(name: str, color: tuple[float, float, float], metallic: float = 0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = 0.42
    return material


def tag(obj, role: str, extra: dict | None = None):
    obj["study_status"] = STATUS
    obj["topology_role"] = role
    obj["physical_component"] = False
    obj["dimensioned_for_fabrication"] = False
    obj["structural_release"] = False
    if extra:
        for key, value in extra.items():
            obj[key] = value


def segment(name: str, a, b, radius: float, material, role: str):
    start, end = Vector(a), Vector(b)
    delta = end - start
    if delta.length < 1e-7:
        raise ValueError(f"Zero-length graphical edge: {name}")
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=delta.length, location=(start + end) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(delta.normalized())
    obj.data.materials.append(material)
    tag(obj, role, {"line_radius_mm": radius, "line_radius_is_graphical_only": True})
    return obj


def wire_box(name: str, centre, dimensions, material, role: str, extra: dict | None = None):
    half = [v / 2 for v in dimensions]
    cx, cy, cz = centre
    pts = [(cx + sx * half[0], cy + sy * half[1], cz + sz * half[2])
           for sx, sy, sz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    for idx, (i, j) in enumerate(edges):
        segment(f"{name} | edge {idx+1}", pts[i], pts[j], LINE_RADIUS_MM, material, role)
    if extra:
        prefix = name + " | edge "
        for obj in bpy.context.scene.objects:
            if obj.name.startswith(prefix):
                for key, value in extra.items():
                    obj[key] = value


def plane(name: str, bounds_xy, z: float, material, role: str, extra: dict | None = None):
    (x0, y0), (x1, y1) = bounds_xy
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)], [], [(0,1,2,3)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    tag(obj, role, {"surface_thickness_mm": 0.0, "display_explode_offset_z_mm": DISPLAY_EXPLODE_Z_MM, **(extra or {})})
    for idx in range(4):
        a = [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)][idx]
        b = [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)][(idx+1)%4]
        segment(f"{name} | outline {idx+1}", a, b, 2.8, material, "ZERO_THICKNESS_SURFACE_OUTLINE")
    return obj


def vertical_plane(name: str, points, material, role: str):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], [tuple(range(len(points)))])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    tag(obj, role, {"surface_thickness_mm": 0.0, "display_explode_offset_z_mm": DISPLAY_EXPLODE_Z_MM})
    for idx, a in enumerate(points):
        b = points[(idx+1)%len(points)]
        segment(f"{name} | outline {idx+1}", a, b, 2.8, material, "ZERO_THICKNESS_SURFACE_OUTLINE")
    return obj


def label(body: str, location, size: float, material, camera):
    curve = bpy.data.curves.new("Label | " + body, "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.0
    obj = bpy.data.objects.new("LABEL | " + body, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = camera.rotation_euler
    obj.data.materials.append(material)
    tag(obj, "ANNOTATION_ONLY")
    return obj


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for data in (bpy.data.materials,):
        for block in list(data):
            data.remove(block)


def build_base_references(cad: dict, palette: dict):
    geometry = cad["geometry"]
    member_specs = geometry["base_frame_proxy_members"]
    wanted = {"front_base_longitudinal_proxy", "rear_base_longitudinal_proxy", "left_base_transverse_proxy"}
    members = [m for m in member_specs if m["member_id"] in wanted]
    if len(members) != 3:
        raise ValueError("CAD manifest does not define the expected three members at the left base node")
    feet = [x for x in geometry["base_foot_envelope_proxies"] if x["member_id"] == "left_base_foot_envelope_proxy"]
    if len(feet) != 1:
        raise ValueError("Missing left base-foot envelope proxy")
    foot = feet[0]
    foot_centre = foot["centre_portal_xyz_mm"]
    foot_dims = foot["envelope_dimensions_xyz_mm"]
    foot_x_bounds = [foot_centre[0] - foot_dims[0]/2, foot_centre[0] + foot_dims[0]/2]
    for member in members:
        centre = list(member["centre_portal_xyz_mm"])
        dimensions = list(member["envelope_dimensions_xyz_mm"])
        extra = {"source_member_id": member["member_id"], "display_crop_of_full_member_proxy": False}
        if member["member_group"] == "longitudinal_base":
            source_bounds = [centre[0]-dimensions[0]/2, centre[0]+dimensions[0]/2]
            crop_bounds = [max(source_bounds[0], foot_x_bounds[0]-40.0), min(source_bounds[1], foot_x_bounds[1]+40.0)]
            centre[0] = (crop_bounds[0] + crop_bounds[1]) / 2
            dimensions[0] = crop_bounds[1] - crop_bounds[0]
            extra.update({
                "display_crop_of_full_member_proxy": True,
                "display_crop_bounds_x_mm": crop_bounds,
                "display_crop_note": "Local node crop only; not a member-end or fabrication cut definition.",
            })
        wire_box(member["member_id"] + " | local node crop", centre, dimensions, palette["members"], "EXISTING_CAD_MEMBER_ENVELOPE_REFERENCE_ONLY", extra)
    wire_box(foot["member_id"] + " | current envelope", foot["centre_portal_xyz_mm"], foot["envelope_dimensions_xyz_mm"], palette["foot"], "EXISTING_FOOT_PROXY_REFERENCE_ONLY")
    return members, foot


def setup_camera_and_scene(option_id: str, palette: dict):
    target = Vector((-470.0, 0.0, 20.0))
    bpy.ops.object.camera_add(location=target + Vector((-1050.0, -1450.0, 1050.0)))
    camera = bpy.context.object
    camera.name = "CAMERA | base-foot architecture close-up"
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1120.0
    camera.data.lens = 55
    camera.data.clip_start = 1.0
    camera.data.clip_end = 10000.0
    bpy.context.scene.camera = camera

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (0.91, 0.93, 0.96)
    scene.render.resolution_x = 1500
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene["study_status"] = STATUS
    scene["architecture_id"] = option_id
    scene["physical_component_geometry_present"] = False
    scene["structural_release"] = False
    scene["anchor_design_present"] = False
    return camera


def add_exclusion_annotations(camera, palette: dict, option_title: str):
    # Place text in the camera plane, within dedicated top/bottom margins.
    q = camera.rotation_euler.to_quaternion()
    right = q @ Vector((1, 0, 0))
    up = q @ Vector((0, 1, 0))
    toward_camera = q @ Vector((0, 0, 1))
    origin = Vector((-470.0, 0.0, 20.0)) + toward_camera * 175.0
    lines = [
        (option_title, 23, palette["text"], 380.0),
        ("NOEUD GAUCHE | INTERFACE REPRESENTATIVE", 15, palette["text"], 345.0),
        ("SURFACES SANS EPAISSEUR | PAS DE TROUS, BOULONS NI CORDONS", 13, palette["warning"], -360.0),
        ("ECART D'EXPLOSION GRAPHIQUE UNIQUEMENT | ANCRAGE DALLE EXCLU", 13, palette["text"], -395.0),
    ]
    for body, size, material, screen_y in lines:
        position = origin + right * (-480.0) + up * screen_y
        label(body, position, size, material, camera)


def connector_option_a(foot: dict, palette: dict):
    c = foot["centre_portal_xyz_mm"]
    d = foot["envelope_dimensions_xyz_mm"]
    x0, x1 = c[0]-d[0]/2, c[0]+d[0]/2
    y0, y1 = c[1]-d[1]/2, c[1]+d[1]/2
    z = c[2]-d[2]/2 + DISPLAY_EXPLODE_Z_MM
    plane("OPTION A | continuous underframe shoe | zero-thickness concept", [[x0,y0],[x1,y1]], z, palette["connector"], "CONTINUOUS_SHOE_TOPOLOGY_MARKER", {
        "concept_id": "A_CONTINUOUS_UNDERFRAME_SHOE",
        "footprint_source": "EXISTING_BASE_FOOT_PROXY_XY_BOUNDS",
        "no_plate_thickness_selected": True,
    })


def connector_option_b(register: dict, palette: dict):
    frame = register["portal_base_frame_interfaces"]
    interactions = [x for x in frame["base_member_to_foot_envelope_interactions"] if x["foot_envelope_member_id"] == "left_base_foot_envelope_proxy"]
    if len(interactions) != 3:
        raise ValueError("Expected three existing proxy interaction footprints for the left foot")
    order = {"front_base_longitudinal_proxy": 0, "rear_base_longitudinal_proxy": 1, "left_base_transverse_proxy": 2}
    for item in sorted(interactions, key=lambda x: order[x["base_member_id"]]):
        bounds = item["proxy_overlap_bounds_xyz_mm"]
        display_z = 10.0 + DISPLAY_EXPLODE_Z_MM - order[item["base_member_id"]] * 12.0
        plane("OPTION B | local seat | " + item["base_member_id"], [[bounds[0][0],bounds[0][1]],[bounds[1][0],bounds[1][1]]], display_z, palette["connector"], "LOCAL_SEAT_TOPOLOGY_MARKER", {
            "concept_id": "B_THREE_LOCAL_SEATS_AND_NODE_CASSETTE",
            "associated_member_id": item["base_member_id"],
            "source_proxy_interaction_id": item["interface_id"],
            "footprint_source": "EXISTING_AABB_INTERSECTION_ONLY",
            "display_staging_extra_z_mm": -order[item["base_member_id"]] * 12.0,
            "no_plate_thickness_selected": True,
        })


def connector_option_c(foot: dict, members: list[dict], palette: dict):
    # Base surface uses the existing foot-envelope footprint; cheeks use member
    # outer faces. All are zero-thickness topology markers shifted for display.
    c = foot["centre_portal_xyz_mm"]
    d = foot["envelope_dimensions_xyz_mm"]
    x0, x1 = c[0]-d[0]/2, c[0]+d[0]/2
    y0, y1 = c[1]-d[1]/2, c[1]+d[1]/2
    z0 = min(m["centre_portal_xyz_mm"][2]-m["envelope_dimensions_xyz_mm"][2]/2 for m in members) + DISPLAY_EXPLODE_Z_MM
    z1 = max(m["centre_portal_xyz_mm"][2]+m["envelope_dimensions_xyz_mm"][2]/2 for m in members) + DISPLAY_EXPLODE_Z_MM
    plane("OPTION C | detachable shoe sole | zero-thickness concept", [[x0,y0],[x1,y1]], z0, palette["connector"], "CLAMPING_SHOE_BASE_TOPOLOGY_MARKER", {
        "concept_id": "C_DEMOUNTABLE_CLAMPING_SHOE",
        "no_plate_thickness_selected": True,
    })
    longitudinal = [m for m in members if m["member_group"] == "longitudinal_base"]
    transverse = [m for m in members if m["member_group"] == "transverse_base"]
    for member in longitudinal:
        mc, md = member["centre_portal_xyz_mm"], member["envelope_dimensions_xyz_mm"]
        xa, xb = max(x0, mc[0]-md[0]/2), min(x1, mc[0]+md[0]/2)
        for side, yy in (("outer",mc[1]-md[1]/2),("inner",mc[1]+md[1]/2)):
            vertical_plane("OPTION C | longitudinal clamp cheek | " + member["member_id"] + " | " + side,
                [(xa,yy,z0),(xb,yy,z0),(xb,yy,z1),(xa,yy,z1)], palette["clamp"], "CLAMP_CHEEK_TOPOLOGY_MARKER")
    for member in transverse:
        mc, md = member["centre_portal_xyz_mm"], member["envelope_dimensions_xyz_mm"]
        ya, yb = max(y0, mc[1]-md[1]/2), min(y1, mc[1]+md[1]/2)
        for side, xx in (("outer",mc[0]-md[0]/2),("inner",mc[0]+md[0]/2)):
            vertical_plane("OPTION C | transverse clamp cheek | " + member["member_id"] + " | " + side,
                [(xx,ya,z0),(xx,yb,z0),(xx,yb,z1),(xx,ya,z1)], palette["clamp"], "CLAMP_CHEEK_TOPOLOGY_MARKER")


def export_one(option: dict, cad: dict, register: dict):
    reset_scene()
    palette = {
        "members": mat("Reference members | graphite blue", (0.18, 0.27, 0.36), 0.15),
        "foot": mat("Existing foot envelope | bronze", (0.58, 0.38, 0.13), 0.1),
        "connector": mat("Connector topology marker | cyan", (0.04, 0.62, 0.82), 0.05),
        "clamp": mat("Clamp cheeks | amber", (0.95, 0.48, 0.08), 0.05),
        "text": mat("Annotation | dark", (0.03, 0.04, 0.05)),
        "warning": mat("Warning annotation | red", (0.78, 0.035, 0.025)),
    }
    members, foot = build_base_references(cad, palette)
    camera = setup_camera_and_scene(option["id"], palette)
    if option["id"] == "CONTINUOUS_UNDERFRAME_SHOE":
        connector_option_a(foot, palette)
    elif option["id"] == "THREE_LOCAL_SEATS_AND_NODE_CASSETTE":
        connector_option_b(register, palette)
    elif option["id"] == "DEMOUNTABLE_CLAMPING_SHOE":
        connector_option_c(foot, members, palette)
    else:
        raise ValueError(f"Unknown architecture: {option['id']}")
    option_title = {
        "CONTINUOUS_UNDERFRAME_SHOE": "OPTION A | SEMELLE CONTINUE SOUS BATI",
        "THREE_LOCAL_SEATS_AND_NODE_CASSETTE": "OPTION B | TROIS SIEGES + CASSETTE DE NOEUD",
        "DEMOUNTABLE_CLAMPING_SHOE": "OPTION C | SABOT DEMONTABLE A JOUES",
    }[option["id"]]
    add_exclusion_annotations(camera, palette, option_title)

    scene = bpy.context.scene
    slug = option["id"].lower()
    blend_path = OUT / f"{slug}.blend"
    glb_path = OUT / f"{slug}.glb"
    png_path = RENDERS / f"{slug}.png"
    scene.render.filepath = str(png_path)
    scene["architecture_name"] = option["name"]
    scene["architecture_code"] = option["code"]
    scene["display_explode_offset_z_mm"] = DISPLAY_EXPLODE_Z_MM
    scene["selection_status"] = "NOT_SELECTED"
    scene["anchorage_scope"] = "EXCLUDED"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB", export_apply=True)
    bpy.ops.render.render(write_still=True)

    for path in (blend_path, glb_path, png_path):
        if not path.is_file() or path.stat().st_size < 1000:
            raise RuntimeError(f"Invalid Blender export: {path}")
    return {
        "code": option["code"],
        "id": option["id"],
        "name": option["name"],
        "status": "SCHEMATIC_ZERO_THICKNESS_NOT_FOR_FABRICATION",
        "selection": "NOT_SELECTED",
        "files": {
            "blend": str(blend_path.relative_to(ROOT)),
            "glb": str(glb_path.relative_to(ROOT)),
            "render": str(png_path.relative_to(ROOT)),
        },
        "object_count": len(scene.objects),
        "physical_connector_parts": 0,
        "zero_thickness_topology_marker_count": sum(1 for o in scene.objects if o.get("topology_role", "").endswith("TOPOLOGY_MARKER")),
        "dimensioned_for_fabrication": False,
    }


def main():
    architecture = json.loads(ARCH_STUDY.read_text(encoding="utf-8"))
    cad = json.loads(CAD_MANIFEST.read_text(encoding="utf-8"))
    register = json.loads(GEOMETRY_REGISTER.read_text(encoding="utf-8"))
    options = architecture["alternatives"]
    if len(options) != 3 or any(x.get("selection") != "NOT_SELECTED" for x in options):
        raise ValueError("Expected three unselected architecture alternatives")
    exports = [export_one(option, cad, register) for option in options]
    result = {
        "case": CASE,
        "status": STATUS,
        "scope": "Three separate representative left-side base-node mockups based on current V3 proxy geometry.",
        "source_files": [
            str(CAD_MANIFEST.relative_to(ROOT)),
            str(GEOMETRY_REGISTER.relative_to(ROOT)),
            str(ARCH_STUDY.relative_to(ROOT)),
        ],
        "reference_geometry": "Base member and foot reference envelopes are inherited from the V3 CAD manifest. Longitudinal members are visually cropped to the left node for framing only; source member geometry is not changed and no section is inferred.",
        "display_explode_offset_z_mm": DISPLAY_EXPLODE_Z_MM,
        "display_offset_note": "Connector topology markers are moved below the current frame only to expose their form. This is not a physical gap, shim, fit-up or assembly position.",
        "connector_representation": "ZERO_THICKNESS_SURFACES_AND_GRAPHICAL_EDGES_ONLY",
        "not_included": [
            "Plate, gusset, cheek or seat thickness",
            "Weld beads, weld sizes, bolts, holes, pins or anchor geometry",
            "Material grades, preload, friction or tolerances",
            "Concrete slab, grout, anchorage or foundation boundary conditions",
            "Structural calculations, FEA or fabrication approval",
        ],
        "selection": "ALL_OPTIONS_REMAIN_UNSELECTED",
        "architectures": exports,
        "decision": "USE_ONLY_FOR_VISUAL_COMPARISON_AND_REVIEW_NOT_FOR_DIMENSIONING_OR_FABRICATION",
    }
    MANIFEST.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": STATUS, "architectures": [{"id":x["id"],"blend":x["files"]["blend"],"glb":x["files"]["glb"],"render":x["files"]["render"]} for x in exports], "manifest":str(MANIFEST)}, indent=2))


if __name__ == "__main__":
    main()
