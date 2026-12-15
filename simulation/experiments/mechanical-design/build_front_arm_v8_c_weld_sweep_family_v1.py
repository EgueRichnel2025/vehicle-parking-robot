#!/usr/bin/env python3
"""Build a standalone Blender family of continuous swept V8 C-weld proxies."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from front_arm_v8_c_weld_sweep_v1 import build_swept_bead  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_c_weld_sweep_family_v1.blend"
DEFAULT_REPORT = ROOT / "cad/reports/robot/front_arm_v8_c_weld_sweep_family_v1.json"
DEFAULT_RENDER = ROOT / "assets/renders/front_arm_v8_c_weld_sweep_family_v1/c_weld_sweep_family.png"
MM = 0.001


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--render", type=Path, default=DEFAULT_RENDER)
    parser.add_argument("--junction-radii-mm", default="1,2,3,4,5")
    parser.add_argument("--leg-mm", type=float, default=3.0)
    parser.add_argument("--runout-mm", type=float, default=3.0)
    parser.add_argument("--spacing-mm", type=float, default=0.5)
    parser.add_argument("--display-row-spacing-mm", type=float, default=100.0)
    parser.add_argument("--skip-render", action="store_true", help="save the scene and report without recomputing the preview")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return parser.parse_args(argv)


def _material(name: str, rgba: tuple[float, float, float, float], metallic: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = rgba
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = 0.36
    return mat


def _mesh_object(name: str, data: dict, row_y_mm: float, collection: bpy.types.Collection,
                 material: bpy.types.Material) -> bpy.types.Object:
    vertices = [(x * MM, (y + row_y_mm) * MM, z * MM) for x, y, z in data["vertices_mm"]]
    faces = [tuple(face) for face in data["faces"]]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj["component"] = "continuous_triangular_C_weld_sweep_proxy"
    obj["scenario_radius_mm"] = data["parameters"]["junction_radius_mm_scenario"]
    obj["side"] = data["side"]
    obj["assumed_leg_mm_not_selected"] = data["parameters"]["weld_leg_mm_assumed_not_selected"]
    obj["runout_mm_scenario"] = data["parameters"]["end_runout_mm_scenario"]
    obj["physical_measurement"] = False

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def _pair_overlap_count(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> int:
    bm_a = bmesh.new()
    bm_b = bmesh.new()
    bm_a.from_mesh(obj_a.data)
    bm_b.from_mesh(obj_b.data)
    tree_a = BVHTree.FromBMesh(bm_a, epsilon=1e-7)
    tree_b = BVHTree.FromBMesh(bm_b, epsilon=1e-7)
    count = len(tree_a.overlap(tree_b))
    bm_a.free()
    bm_b.free()
    return count


def _mesh_checks(obj: bpy.types.Object) -> dict:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    non_manifold_edges = sum(1 for edge in bm.edges if not edge.is_manifold)
    boundary_edges = sum(1 for edge in bm.edges if len(edge.link_faces) == 1)
    loose_edges = sum(1 for edge in bm.edges if len(edge.link_faces) == 0)
    signed_volume_m3 = bm.calc_volume(signed=True)
    bvh = BVHTree.FromBMesh(bm, epsilon=1e-7)
    overlaps = bvh.overlap(bvh)
    face_vertices = [set(v.index for v in face.verts) for face in bm.faces]
    self_intersections = []
    for a, b in overlaps:
        if a >= b:
            continue
        if face_vertices[a].isdisjoint(face_vertices[b]):
            self_intersections.append((a, b))
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "boundary_edges": boundary_edges,
        "non_manifold_edges": non_manifold_edges,
        "loose_edges": loose_edges,
        "signed_volume_mm3": signed_volume_m3 / (MM ** 3),
        "bvh_nonadjacent_overlap_pairs": len(self_intersections),
        "closed_manifold": non_manifold_edges == 0 and boundary_edges == 0 and loose_edges == 0,
        "positive_volume": signed_volume_m3 > 0,
        "no_nonadjacent_bvh_overlaps": len(self_intersections) == 0,
    }
    bm.free()
    return result


def _look_at(obj: bpy.types.Object, target: Vector) -> None:
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def _setup_camera_and_lights(center_y_mm: float, row_spacing_mm: float) -> None:
    target = Vector((0.014, center_y_mm * MM, 0.026))
    bpy.ops.object.camera_add(location=(0.17, (center_y_mm - 0.24 * 1000) * MM, 0.145))
    camera = bpy.context.object
    camera.name = "CAMERA_C_WELD_FAMILY"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = max(0.58, (4 * row_spacing_mm + 100) * MM)
    _look_at(camera, target)
    bpy.context.scene.camera = camera
    for name, location, energy, size in (
        ("KEY", (0.05, center_y_mm * MM - 0.12, 0.22), 700, 0.22),
        ("FILL", (-0.14, center_y_mm * MM + 0.18, 0.12), 450, 0.20),
        ("RIM", (0.10, center_y_mm * MM + 0.25, 0.20), 600, 0.16),
    ):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = "LIGHT_" + name
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        _look_at(light, target)


def main() -> None:
    args = _args()
    radii = [float(value.strip()) for value in args.junction_radii_mm.split(",") if value.strip()]
    if not radii or len(set(radii)) != len(radii):
        raise ValueError("junction radius list must be nonempty and unique")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.render.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)

    left_mat = _material("Weld proxy | left", (0.83, 0.28, 0.08, 1.0), 0.55)
    right_mat = _material("Weld proxy | right", (0.12, 0.43, 0.72, 1.0), 0.55)
    rows = []
    all_checks = []
    for index, radius in enumerate(radii):
        row_y = index * args.display_row_spacing_mm
        collection = bpy.data.collections.new(f"SCENARIO_JUNCTION_R{radius:g}MM")
        bpy.context.scene.collection.children.link(collection)
        row_items = []
        row_objects = []
        for side, material in (("LEFT", left_mat), ("RIGHT", right_mat)):
            data = build_swept_bead(side=side, junction_radius_mm=radius,
                                    weld_leg_mm=args.leg_mm, runout_mm=args.runout_mm,
                                    max_station_spacing_mm=args.spacing_mm)
            obj = _mesh_object(f"WELD_{side}_CONTINUOUS_C_R{radius:g}MM", data, row_y, collection, material)
            row_objects.append(obj)
            checks = _mesh_checks(obj)
            item = {
                "object": obj.name,
                "side": side,
                "radius_mm_scenario": radius,
                "path_station_count": data["path_station_count"],
                "path_length_mm": data["path_length_mm"],
                "geometry": data["topology"],
                "pre_blender_signed_volume_mm3": data["signed_volume_mm3"],
                "minimum_triangle_area_mm2": data["minimum_triangle_area_mm2"],
                "blender_mesh_checks": checks,
            }
            row_items.append(item)
            all_checks.append(item)
        pair_overlaps = _pair_overlap_count(row_objects[0], row_objects[1])
        rows.append({"radius_mm_scenario": radius, "display_row_y_mm": row_y,
                     "left_right_bvh_overlap_pairs": pair_overlaps, "beads": row_items})

    _setup_camera_and_lights((len(radii) - 1) * args.display_row_spacing_mm / 2.0, args.display_row_spacing_mm)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 48
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1050
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(args.render)
    scene.render.film_transparent = False
    scene.world.color = (0.035, 0.045, 0.06)
    scene.view_settings.view_transform = "AgX"
    scene["project"] = "Vehicle Parking Robot — V8 continuous C-weld sweep scenarios"
    scene["weld_leg_mm_assumed_not_selected"] = args.leg_mm
    scene["end_runout_mm_scenario"] = args.runout_mm
    scene["physical_measurement"] = False
    scene["structural_validation"] = False

    report = {
        "title": "Front arm V8 — continuous swept C-weld solid family",
        "status": "closed_sweep_geometry_generated_pending_engineering_review",
        "source_commit_context": "main at generation time",
        "assumptions": {
            "rhs_outer_width_mm_scenario": 76.0,
            "weld_leg_mm_assumed_not_selected": args.leg_mm,
            "end_runout_mm_scenario": args.runout_mm,
            "junction_radii_mm_scenarios": radii,
            "path_station_spacing_mm_max": args.spacing_mm,
            "arc_segments_per_junction": 32,
            "side_planes_y_mm": [-38.0, 38.0],
            "display_row_spacing_mm": args.display_row_spacing_mm,
            "physical_measurement": False,
        },
        "scenarios": rows,
        "validation": {
            "bead_object_count": len(all_checks),
            "all_closed_manifold": all(i["blender_mesh_checks"]["closed_manifold"] for i in all_checks),
            "all_positive_volume": all(i["blender_mesh_checks"]["positive_volume"] for i in all_checks),
            "no_nonadjacent_bvh_overlaps": all(i["blender_mesh_checks"]["no_nonadjacent_bvh_overlaps"] for i in all_checks),
            "all_single_connected_components": all(i["geometry"]["connected_component_count"] == 1 for i in all_checks),
            "all_edges_have_two_incident_faces": all(i["geometry"]["all_edges_incident_to_two_faces"] for i in all_checks),
            "all_meshes_have_sphere_topology_euler_2": all(i["geometry"]["euler_characteristic"] == 2 for i in all_checks),
            "left_right_beads_do_not_overlap": all(row["left_right_bvh_overlap_pairs"] == 0 for row in rows),
        },
        "not_performed": [
            "No fusion/Boolean union with the RHS or saddle; interfaces remain separate.",
            "No actual RHS corner, saddle root gap, torch access, weld toe/root radius or deposition shape is known.",
            "No weld standard, consumable, WPS/PQR, inspection, HAZ, residual stress or fatigue assessment.",
            "No conforming structural mesh or FEA has been generated from these solids.",
        ],
        "authorization": {
            "weld_size_selected": False,
            "weld_code_checked": False,
            "structural_design_approval": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_authorized": False,
        },
    }
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output))
    if not args.skip_render:
        bpy.ops.render.render(write_still=True)
    print("WELD_OBJECTS", len(all_checks))
    print("VALIDATION", json.dumps(report["validation"], sort_keys=True))
    print("BLEND", args.output)
    print("REPORT", args.report)
    print("RENDER", args.render)
    if not all(report["validation"].values()):
        raise RuntimeError("one or more continuous weld sweep mesh checks failed")


if __name__ == "__main__":
    main()
