#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add a study-only positive yaw stop pair to the two-row bearing cartridge.

The fixed stop bosses are Boolean-integrated into the yoke-mounted bridge. A
radial dog/flag is Boolean-integrated into the rotating spindle. The 0..90 deg
travel is copied from the existing kinematic animation as a packaging scenario;
it is not a selected or authorized operating range.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_study_v1.blend"
SOURCE_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_study_v1.blend"
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_yaw_positive_stops_study_v1/positive_yaw_stops_detail.png"
MM = 0.001
STOP_RANGE_DEG = 90.0
STOP_RADIUS_MM = 13.0
FLAG_INNER_RADIUS_MM = 4.8
FLAG_OUTER_RADIUS_MM = 16.2
FLAG_WIDTH_MM = 4.0
FLAG_THICKNESS_MM = 2.0
FLAG_COLLAR_OD_MM = 13.0
FLAG_COLLAR_BORE_MM = 9.8
FLAG_COLLAR_HEIGHT_MM = 2.0
STOP_BLOCK_RADIAL_MM = 6.0
STOP_BLOCK_TANGENTIAL_MM = 8.0
STOP_BLOCK_HEIGHT_MM = 4.1
STOP_BLOCK_CENTRE_Z_MM = 1.05
END_CLEARANCE_MM = 0.25
STOP_TANGENTIAL_OFFSET_MM = FLAG_WIDTH_MM / 2.0 + STOP_BLOCK_TANGENTIAL_MM / 2.0 + END_CLEARANCE_MM


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def make_box_mesh(name: str, center_mm: tuple[float, float, float], dims_mm: tuple[float, float, float]) -> bpy.types.Mesh:
    cx, cy, cz = (v * MM for v in center_mm)
    hx, hy, hz = (v * MM / 2.0 for v in dims_mm)
    vertices = [
        (cx + sx * hx, cy + sy * hy, cz + sz * hz)
        for sx, sy, sz in (
            (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
            (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1),
        )
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def make_ring_mesh(name: str, outer_d_mm: float, inner_d_mm: float, height_mm: float, segments: int = 96) -> bpy.types.Mesh:
    ro, ri, half = outer_d_mm * MM / 2.0, inner_d_mm * MM / 2.0, height_mm * MM / 2.0
    vertices = []
    for radius, z in ((ro, -half), (ro, half), (ri, -half), (ri, half)):
        vertices.extend((radius * math.cos(2.0 * math.pi * i / segments), radius * math.sin(2.0 * math.pi * i / segments), z) for i in range(segments))
    faces = []
    ob, ot, ib, it = 0, segments, 2 * segments, 3 * segments
    for i in range(segments):
        j = (i + 1) % segments
        faces.extend(((ob + i, ob + j, ot + j, ot + i), (ib + j, ib + i, it + i, it + j),
                      (ot + i, ot + j, it + j, it + i), (ob + j, ob + i, ib + i, ib + j)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def apply_boolean(target: bpy.types.Object, cutter_mesh: bpy.types.Mesh, transform: Any, label: str) -> None:
    cutter = bpy.data.objects.new("TEMP_POSITIVE_YAW_STOP_" + label, cutter_mesh)
    bpy.context.scene.collection.objects.link(cutter)
    cutter.matrix_world = transform.copy()
    modifier = target.modifiers.new("POSITIVE_YAW_STOP_" + label, "BOOLEAN")
    modifier.operation = "UNION"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    target.select_set(False)
    mesh = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    if "FINISHED" not in result:
        raise RuntimeError(f"Positive yaw-stop UNION failed for {target.name}: {label}")
    bm = bmesh.new()
    bm.from_mesh(target.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(target.data)
    bm.free()
    target.data.update()


def mesh_quality(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    boundary = sum(len(edge.link_faces) == 1 for edge in bm.edges)
    loose = sum(len(edge.link_faces) == 0 for edge in bm.edges)
    non_manifold = sum(not edge.is_manifold for edge in bm.edges)
    seen: set[int] = set()
    components = 0
    for vertex in bm.verts:
        if vertex.index in seen:
            continue
        components += 1
        seen.add(vertex.index)
        stack = [vertex]
        while stack:
            current = stack.pop()
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if other.index not in seen:
                    seen.add(other.index)
                    stack.append(other)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(obj.matrix_world.to_3x3().determinant())) * 1e9
    result = {
        "vertices": len(bm.verts),
        "faces": len(bm.faces),
        "boundary_edges": boundary,
        "loose_edges": loose,
        "non_manifold_edges": non_manifold,
        "connected_components": components,
        "volume_mm3": round(volume, 6),
        "closed_manifold": boundary == 0 and loose == 0 and non_manifold == 0,
        "single_component": components == 1,
        "positive_volume": volume > 0.0,
    }
    bm.free()
    return result


def stop_centres_yoke_local(sx: int, sy: int) -> dict[str, tuple[float, float, float]]:
    # Rotor pivot is offset by -sy*4mm from the yoke origin.
    start = (sx * STOP_RADIUS_MM, -sy * (4.0 + STOP_TANGENTIAL_OFFSET_MM), STOP_BLOCK_CENTRE_Z_MM)
    end = (-sx * STOP_TANGENTIAL_OFFSET_MM, sy * (STOP_RADIUS_MM - 4.0), STOP_BLOCK_CENTRE_Z_MM)
    return {"start": start, "end": end}


def build_module(module: dict[str, Any]) -> dict[str, Any]:
    sx, sy = int(module["sx"]), int(module["sy"])
    yoke = bpy.data.objects[module["yoke"]]
    rotor = bpy.data.objects[module["rotor"]]
    bridge = bpy.data.objects[module["bridge"]]
    spindle = bpy.data.objects[f"YAW_ROTATING_SPINDLE_D10 | {module['robot']} | sx{sx:+d} sy{sy:+d}"]
    centres = stop_centres_yoke_local(sx, sy)

    apply_boolean(
        bridge,
        make_box_mesh("FIXED_YAW_START_STOP_BOSS", centres["start"], (STOP_BLOCK_RADIAL_MM, STOP_BLOCK_TANGENTIAL_MM, STOP_BLOCK_HEIGHT_MM)),
        yoke.matrix_world,
        "FIXED_START_BOSS",
    )
    apply_boolean(
        bridge,
        make_box_mesh("FIXED_YAW_END_STOP_BOSS", centres["end"], (STOP_BLOCK_TANGENTIAL_MM, STOP_BLOCK_RADIAL_MM, STOP_BLOCK_HEIGHT_MM)),
        yoke.matrix_world,
        "FIXED_END_BOSS",
    )

    apply_boolean(
        spindle,
        make_ring_mesh("INTEGRAL_SPINDLE_STOP_COLLAR", FLAG_COLLAR_OD_MM, FLAG_COLLAR_BORE_MM, FLAG_COLLAR_HEIGHT_MM),
        rotor.matrix_world,
        "INTEGRAL_FLAG_COLLAR",
    )
    flag_length = FLAG_OUTER_RADIUS_MM - FLAG_INNER_RADIUS_MM
    flag_centre = (FLAG_INNER_RADIUS_MM + FLAG_OUTER_RADIUS_MM) / 2.0
    apply_boolean(
        spindle,
        make_box_mesh("INTEGRAL_RADIAL_YAW_STOP_FLAG", (flag_centre, 0.0, 0.0), (flag_length, FLAG_WIDTH_MM, FLAG_THICKNESS_MM)),
        rotor.matrix_world,
        "INTEGRAL_RADIAL_FLAG",
    )

    bridge["positive_yaw_stops_integrated"] = True
    bridge["positive_yaw_stop_range_scenario_deg"] = STOP_RANGE_DEG
    bridge["fixed_stop_boss_count"] = 2
    bridge["stop_boss_centres_yoke_local_mm"] = [list(centres["start"]), list(centres["end"])]
    bridge["stop_boss_dimensions_mm"] = [STOP_BLOCK_RADIAL_MM, STOP_BLOCK_TANGENTIAL_MM, STOP_BLOCK_HEIGHT_MM]
    bridge["stop_boss_union_overlap_mm"] = 0.1
    spindle["integral_yaw_stop_flag"] = True
    spindle["flag_radial_extent_mm"] = [FLAG_INNER_RADIUS_MM, FLAG_OUTER_RADIUS_MM]
    spindle["flag_width_mm"] = FLAG_WIDTH_MM
    spindle["flag_thickness_mm"] = FLAG_THICKNESS_MM
    spindle["stop_collar_od_bore_mm"] = [FLAG_COLLAR_OD_MM, FLAG_COLLAR_BORE_MM]
    spindle["nominal_end_gap_mm"] = END_CLEARANCE_MM
    return {
        "robot": module["robot"],
        "sx": sx,
        "sy": sy,
        "yoke": module["yoke"],
        "rotor": module["rotor"],
        "bridge": module["bridge"],
        "spindle": spindle.name,
        "stop_boss_centres_yoke_local_mm": {key: list(value) for key, value in centres.items()},
        "stop_boss_dimensions_mm": [STOP_BLOCK_RADIAL_MM, STOP_BLOCK_TANGENTIAL_MM, STOP_BLOCK_HEIGHT_MM],
        "stop_range_scenario_deg": STOP_RANGE_DEG,
        "stop_radius_mm": STOP_RADIUS_MM,
        "nominal_tangential_clearance_mm": END_CLEARANCE_MM,
        "stop_tangential_offset_mm": STOP_TANGENTIAL_OFFSET_MM,
    }


def render_detail(module: dict[str, Any]) -> None:
    scene = bpy.context.scene
    scene.frame_set(51)
    bpy.context.view_layer.update()
    visible = {
        module["yoke"], module["bridge"], module["housing"], module["arm_beam"],
        module["rotor"], f"YAW_ARM_ROOT_ADAPTER_PAD | {module['robot']} | sx{module['sx']:+d} sy{module['sy']:+d}",
        f"YAW_ROTOR_ROOT_HUB | {module['robot']} | sx{module['sx']:+d} sy{module['sy']:+d}",
        f"YAW_ROTATING_SPINDLE_D10 | {module['robot']} | sx{module['sx']:+d} sy{module['sy']:+d}",
    }
    visible.update(module["fixed_components"])
    visible.update(module["rotor_components"])
    original = {obj.name: obj.hide_render for obj in scene.objects}
    for obj in scene.objects:
        if obj.type == "MESH":
            obj.hide_render = obj.name not in visible
    pivot = bpy.data.objects[module["rotor"]].matrix_world.to_translation()
    camera_data = bpy.data.cameras.new("POSITIVE_YAW_STOP_DETAIL_CAMERA_DATA")
    camera = bpy.data.objects.new("POSITIVE_YAW_STOP_DETAIL_CAMERA", camera_data)
    scene.collection.objects.link(camera)
    camera.location = pivot + Vector((0.14, -0.19, -0.15))
    camera.rotation_euler = (pivot - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 0.105
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(RENDER)
    RENDER.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(camera_data)
    scene.camera = None
    for obj in scene.objects:
        if obj.name in original:
            obj.hide_render = original[obj.name]
    scene.frame_set(1)
    bpy.context.view_layer.update()


def main() -> None:
    if not SOURCE.is_file() or not SOURCE_REPORT.is_file():
        raise FileNotFoundError("The validated two-row yaw cartridge V1 scene/report is required.")
    source_report = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_hash = sha256(SOURCE)
    if source_hash != source_report.get("output_scene_sha256"):
        raise RuntimeError("Yaw cartridge V1 source scene hash does not match its builder report.")
    if not json.loads((ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1_validation.json").read_text()).get("all_checks_passed"):
        raise RuntimeError("Yaw cartridge V1 independent validation is not green.")

    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    modules = source_report["system"]["modules"]
    if len(modules) != 8:
        raise RuntimeError(f"Expected 8 yaw modules, found {len(modules)}")
    module_records = [build_module(module) for module in modules]

    scene["study"] = "compact_v2_mecanum_yaw_positive_stops_study_v1"
    scene["status"] = "TWO_STOP_POSITIVE_YAW_LIMIT_GEOMETRY_STUDY_ONLY_NOT_RELEASED"
    scene["source_scene_sha256"] = source_hash
    scene["positive_yaw_stops_added_to_all_eight_modules"] = True
    scene["yaw_stop_range_scenario_deg"] = STOP_RANGE_DEG
    scene["yaw_stop_operating_range_selected"] = False
    scene["positive_yaw_stop_load_capacity_verified"] = False
    scene["loaded_motion_authorized"] = False
    scene["vehicle_lifting_authorized"] = False
    scene["manufacturing_release_authorized"] = False

    front_left = next(m for m in modules if m["robot"] == "Front" and int(m["sx"]) == -1 and int(m["sy"]) == 1)
    render_detail(front_left)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    records = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_positive_stops_study_v1",
        "status": "TWO_STOP_POSITIVE_YAW_LIMIT_GEOMETRY_STUDY_ONLY_NOT_RELEASED",
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "source_builder_report": str(SOURCE_REPORT.relative_to(ROOT)),
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "output_scene_sha256": sha256(OUTPUT),
        "output_render": str(RENDER.relative_to(ROOT)),
        "units": "mm",
        "stop_architecture": {
            "type": "two fixed bridge-integrated stop bosses plus one integral radial spindle dog/flag",
            "modules": 8,
            "fixed_stop_bosses_per_module": 2,
            "total_fixed_stop_bosses": 16,
            "integral_rotating_flags": 8,
            "kinematic_range_scenario_deg": [0.0, STOP_RANGE_DEG],
            "range_basis": "the 0..90 degree travel used by the existing yaw-cartridge animation; not an established vehicle or mechanism requirement",
            "stop_radius_mm": STOP_RADIUS_MM,
            "flag_radial_extent_mm": [FLAG_INNER_RADIUS_MM, FLAG_OUTER_RADIUS_MM],
            "flag_width_mm": FLAG_WIDTH_MM,
            "flag_thickness_mm": FLAG_THICKNESS_MM,
            "integral_collar_od_bore_height_mm": [FLAG_COLLAR_OD_MM, FLAG_COLLAR_BORE_MM, FLAG_COLLAR_HEIGHT_MM],
            "fixed_stop_boss_dimensions_mm": [STOP_BLOCK_RADIAL_MM, STOP_BLOCK_TANGENTIAL_MM, STOP_BLOCK_HEIGHT_MM],
            "nominal_tangential_end_clearance_mm": END_CLEARANCE_MM,
            "stop_feature_vertical_overlap_into_bridge_mm": 0.1,
            "fixed_stops_integrated_by_exact_boolean_union": True,
            "rotating_stop_flag_integrated_into_spindle_by_exact_boolean_union": True,
            "module_positions": module_records,
        },
        "limitations": [
            "The 0..90 degree range is copied from the existing kinematic animation for packaging only; actual operating travel, hard-stop requirements and end-angle tolerances are not defined.",
            "The 0.25 mm tangential gap is a nominal CAD allowance; production tolerance, wear, temperature, elastic deflection and stop impact are not included.",
            "Stop bosses and spindle flag are ideal Boolean-integrated solids. No material, fastening process, weld, heat treatment or manufacturing route is selected.",
            "No impact energy, stopping torque, contact pressure, local bearing stress, spindle torsion, boss shear-out or fatigue calculation is performed.",
            "The yaw drive, brake, position sensor, homing/indexing, cable routing and emergency-stop strategy remain undefined.",
            "The two-row bearing housing, races and spindle remain unselected packaging proxies; bearing capacity and axial retention are not qualified.",
            "The study does not authorize loaded motion, vehicle lifting, structural release or manufacturing release.",
        ],
        "authorizations": {
            "positive_yaw_stop_geometry_added_to_eight_modules": len(module_records) == 8,
            "yaw_operating_range_selected": False,
            "stop_impact_load_capacity_verified": False,
            "spindle_torsional_capacity_verified": False,
            "bearing_selected": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "outputs": {
            "builder": "simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_positive_stops_study_v1.py",
            "scene": str(OUTPUT.relative_to(ROOT)),
            "report": str(REPORT.relative_to(ROOT)),
            "render": str(RENDER.relative_to(ROOT)),
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": records["status"], "modules": len(module_records), "fixed_stop_bosses": 16,
                      "integral_rotating_flags": 8, "scene": str(OUTPUT), "scene_sha256": records["output_scene_sha256"],
                      "report": str(REPORT), "render": str(RENDER)}, indent=2))


if __name__ == "__main__":
    main()
