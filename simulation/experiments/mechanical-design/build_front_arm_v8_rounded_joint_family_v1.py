#!/usr/bin/env python3
"""Build a standalone Blender gallery of rounded V8 RHS/saddle/weld scenarios.

The output is a geometry study, not a manufacturing model or approved fit.
It never opens or overwrites the historical V7/V8 scenes.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from front_arm_v8_rounded_joint_geometry_v1 import (  # noqa: E402
    DEFAULT_RADIUS_SCENARIOS_MM,
    DEFAULT_TERMINATION_RUNOUT_MM,
    build_variant,
)

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_rounded_joint_family_v1.blend"
REPORT = ROOT / "cad/reports/robot/front_arm_v8_rounded_joint_family_v1.json"
RENDER = ROOT / "assets/renders/front_arm_v8_rounded_joint_family_v1/rounded_joint_family_gallery.png"
MM = 0.001


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--render", type=Path, default=RENDER)
    parser.add_argument("--radii-mm", default=",".join(str(v) for v in DEFAULT_RADIUS_SCENARIOS_MM))
    parser.add_argument("--runout-mm", type=float, default=DEFAULT_TERMINATION_RUNOUT_MM)
    parser.add_argument("--interface-gap-mm", type=float, default=0.0)
    parser.add_argument("--segments-per-corner", type=int, default=12)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return parser.parse_args(argv)


def _resample_loop(points: list[tuple[float, float]], count: int) -> list[tuple[float, float]]:
    closed = list(points) + [points[0]]
    lengths = [math.dist(closed[i], closed[i + 1]) for i in range(len(points))]
    perimeter = sum(lengths)
    if perimeter <= 0:
        raise ValueError("cannot resample a degenerate profile")
    result = []
    for index in range(count):
        target = perimeter * index / count
        cursor = 0.0
        for segment, length in enumerate(lengths):
            if target <= cursor + length or segment == len(lengths) - 1:
                t = 0.0 if length == 0 else (target - cursor) / length
                a, b = closed[segment], closed[segment + 1]
                result.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
                break
            cursor += length
    return result


def _recalc(mesh: bpy.types.Mesh) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def _material(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.35) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = 0.42
    return mat


def _mesh_object(name: str, vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]], collection: bpy.types.Collection, material: bpy.types.Material, props: dict) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    _recalc(mesh)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    for key, value in props.items():
        obj[key] = value
    return obj


def _rounded_rhs_shell(name: str, variant: dict, collection: bpy.types.Collection, material: bpy.types.Material, display_y_mm: float) -> bpy.types.Object:
    p = variant["parameters"]
    profiles = variant["profiles_yz_mm"]
    outer = _resample_loop(profiles["rhs_outer"], 128)
    inner = _resample_loop(profiles["rhs_inner_proxy"], 128)
    if len(outer) != len(inner):
        raise ValueError("RHS inner/outer loops must have matching resampled vertices")
    n = len(outer)
    x0, x1 = -50.0, 50.0
    yoff = display_y_mm
    vertices = []
    for x, loop in ((x0, outer), (x1, outer), (x0, inner), (x1, inner)):
        vertices.extend((x * MM, (y + yoff) * MM, z * MM) for y, z in loop)
    faces = []
    for i in range(n):
        j = (i + 1) % n
        # Outer and inner swept walls.
        faces.append((i, j, n + j, n + i))
        faces.append((2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j))
        # Annular cut faces at the two displayed open ends.
        faces.append((i, 2 * n + i, 2 * n + j, j))
        faces.append((n + i, n + j, 3 * n + j, 3 * n + i))
    obj = _mesh_object(name, vertices, faces, collection, material, {
        "component": "rounded_rectangular_hollow_section_scenario",
        "outer_dimensions_mm": [p["rhs_outer_width_mm"], p["rhs_outer_height_mm"]],
        "wall_thickness_nominal_mm": p["rhs_wall_mm"],
        "outer_corner_radius_scenario_mm": p["rhs_outer_corner_radius_mm"],
        "inner_corner_radius_proxy_mm": p["rhs_inner_corner_radius_proxy_mm"],
        "display_length_mm": x1 - x0,
        "display_only_translation_y_mm": yoff,
        "physical_measurement": False,
    })
    return obj


def _extruded_polygon(name: str, polygon_yz: list[tuple[float, float]], x0: float, x1: float, yoff: float, collection: bpy.types.Collection, material: bpy.types.Material, props: dict) -> bpy.types.Object:
    n = len(polygon_yz)
    vertices = [(x * MM, (y + yoff) * MM, z * MM) for x in (x0, x1) for y, z in polygon_yz]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return _mesh_object(name, vertices, faces, collection, material, props)


def _swept_triangular_bead(name: str, axis: str, cross_section: list[tuple[float, float]], start: float, end: float, runout: float, yoff: float, collection: bpy.types.Collection, material: bpy.types.Material, props: dict) -> bpy.types.Object:
    length = end - start
    if length <= 0 or 2 * runout > length:
        raise ValueError("bead path length must be at least twice the runout length")
    anchor = cross_section[0]
    eps = min(0.05, runout * 0.02)
    distances = [eps + (runout - eps) * i / 8 for i in range(9)]
    distances += [length - runout + (runout - eps) * i / 8 for i in range(9)]
    distances = sorted(set(round(d, 10) for d in distances if eps <= d <= length - eps))
    if len(distances) < 4:
        raise ValueError("bead path does not contain enough runout stations")
    vertices = []
    for distance in distances:
        left = distance
        right = length - distance
        edge_distance = min(left, right)
        if edge_distance < runout:
            u = edge_distance / runout
            scale = math.sqrt(max(0.0, 1.0 - (1.0 - u) ** 2))
        else:
            scale = 1.0
        for a, b in cross_section:
            aa = anchor[0] + (a - anchor[0]) * scale
            bb = anchor[1] + (b - anchor[1]) * scale
            if axis == "X":
                vertices.append(((start + distance) * MM, (aa + yoff) * MM, bb * MM))
            elif axis == "Z":
                vertices.append((aa * MM, (bb + yoff) * MM, (start + distance) * MM))
            else:
                raise ValueError(axis)
    nstations = len(distances)
    faces = [tuple((0 * 3 + i) for i in (2, 1, 0)), tuple(((nstations - 1) * 3 + i) for i in (0, 1, 2))]
    for station in range(nstations - 1):
        for edge in range(3):
            nxt = (edge + 1) % 3
            a = station * 3 + edge
            b = station * 3 + nxt
            c = (station + 1) * 3 + nxt
            d = (station + 1) * 3 + edge
            faces.append((a, b, c, d))
    return _mesh_object(name, vertices, faces, collection, material, props)


def _edge_manifold_counts(mesh: bpy.types.Mesh) -> dict[str, int]:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    non_manifold = sum(1 for edge in bm.edges if not edge.is_manifold)
    boundary = sum(1 for edge in bm.edges if edge.is_boundary)
    wire = sum(1 for edge in bm.edges if edge.is_wire)
    result = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
              "non_manifold_edges": non_manifold, "boundary_edges": boundary, "wire_edges": wire}
    bm.free()
    return result


def _add_text(name: str, body: str, location_mm: tuple[float, float, float], collection: bpy.types.Collection, material: bpy.types.Material) -> bpy.types.Object:
    curve = bpy.data.curves.new(name + "_Text", type="FONT")
    curve.body = body
    curve.size = 0.0090
    curve.extrude = 0.00015
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    obj.location = tuple(v * MM for v in location_mm)
    curve.materials.append(material)
    return obj


def _setup_camera(scene: bpy.types.Scene, focus_mm: tuple[float, float, float], ortho_mm: float) -> None:
    camera_data = bpy.data.cameras.new("V8_Rounded_Family_Camera")
    camera = bpy.data.objects.new("V8_Rounded_Family_Camera", camera_data)
    scene.collection.objects.link(camera)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = ortho_mm * MM
    camera.location = (focus_mm[0] * MM + 900 * MM, focus_mm[1] * MM - 1300 * MM, focus_mm[2] * MM + 1050 * MM)
    direction = Vector(tuple(v * MM for v in focus_mm)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera

    for name, loc, energy, size in (
        ("Key", (350, -500, 900), 1300, 750),
        ("Fill", (-600, 400, 550), 900, 650),
    ):
        light_data = bpy.data.lights.new(name, type="AREA")
        light_data.energy = energy
        light_data.shape = "DISK"
        light_data.size = size * MM
        light = bpy.data.objects.new(name, light_data)
        scene.collection.objects.link(light)
        light.location = tuple(v * MM for v in loc)
        light.rotation_euler = (Vector(tuple(v * MM for v in focus_mm)) - light.location).to_track_quat("-Z", "Y").to_euler()


def main() -> int:
    args = _args()
    try:
        radii = [float(value.strip()) for value in args.radii_mm.split(",") if value.strip()]
        if not radii or len(radii) != len(set(radii)):
            raise ValueError("radius list must be nonempty and unique")
        variants = [build_variant(outer_radius_mm=radius, interface_gap_mm=args.interface_gap_mm,
                                  termination_runout_mm=args.runout_mm,
                                  segments_per_corner=args.segments_per_corner) for radius in radii]
    except (ValueError, TypeError) as exc:
        print("ROUNDED_FAMILY_BLOCKED:", exc)
        return 2

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new("V8_Rounded_Family_World")
    scene.world.color = (0.045, 0.045, 0.045)
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"

    rhs_mat = _material("RHS | neutral steel proxy", (0.30, 0.42, 0.53, 1.0), 0.62)
    saddle_mat = _material("Saddle | machined steel proxy", (0.62, 0.66, 0.70, 1.0), 0.68)
    weld_mat = _material("Fillet proxy | highlighted", (0.92, 0.31, 0.08, 1.0), 0.25)
    label_mat = _material("Variant labels", (0.95, 0.95, 0.95, 1.0), 0.0)

    root_collection = bpy.data.collections.new("V8_ROUNDED_JOINT_SCENARIO_FAMILY")
    scene.collection.children.link(root_collection)
    manifest = []
    mesh_stats = []
    grid_columns = 4
    x_spacing, y_spacing = 175.0, 165.0
    for index, variant in enumerate(variants):
        radius = variant["parameters"]["rhs_outer_corner_radius_mm"]
        row, col = divmod(index, grid_columns)
        dx = (col - (grid_columns - 1) / 2.0) * x_spacing
        dy = (row - (len(variants) - 1) / grid_columns / 2.0) * y_spacing
        # Display-only scene offsets: never written into the local design dimensions.
        display_offset = (dx, dy)
        collection = bpy.data.collections.new(f"SCENARIO_R_{radius:g}MM")
        root_collection.children.link(collection)
        rhs = _rounded_rhs_shell(f"RHS_ROUNDED_R{radius:g}MM", variant, collection, rhs_mat, dy)
        # Shift saddle and weld assemblies along X for visual comparison only.
        # Apply both display translations to the created objects after geometry generation.
        yshift = dy
        xshift = dx
        for obj in [rhs]:
            obj.location.x += xshift * MM

        p = variant["parameters"]
        profiles = variant["profiles_yz_mm"]
        saddle = _extruded_polygon(
            f"SADDLE_U_MATCHED_R{radius:g}MM", profiles["saddle_polygon"],
            p["saddle_x_start_mm"], p["saddle_x_end_mm"], yshift,
            collection, saddle_mat,
            {"component": "rounded_profile_matched_U_saddle_scenario",
             "plate_thickness_nominal_mm": p["saddle_plate_thickness_mm"],
             "interface_gap_scenario_mm": p["saddle_interface_gap_scenario_mm"],
             "rhs_outer_radius_scenario_mm": radius,
             "display_only_translation_x_mm": xshift,
             "display_only_translation_y_mm": yshift,
             "physical_measurement": False},
        )
        saddle.location.x += xshift * MM

        bead_objects = []
        w = p["rhs_outer_width_mm"]
        ybase = w / 2.0
        zbase = p["lower_toe_z_mm"]
        leg = p["weld_leg_mm_assumed_not_selected"]
        x0, x1 = p["saddle_x_start_mm"], p["saddle_x_end_mm"]
        ztop = variant["weld_layout"]["straight_sidewall_tangent_z_mm"]
        for sign, side in ((-1, "LEFT"), (1, "RIGHT")):
            if sign > 0:
                toe_section = [(ybase, zbase), (ybase + leg, zbase), (ybase, zbase - leg)]
            else:
                toe_section = [(-ybase, zbase), (-ybase - leg, zbase), (-ybase, zbase - leg)]
            bead_objects.append(_swept_triangular_bead(
                f"WELD_{side}_LOWER_TOE_R{radius:g}MM", "X", toe_section,
                x0, x1, args.runout_mm, yshift, collection, weld_mat,
                {"component": "ideal_triangular_fillet_proxy_with_tapered_runout",
                 "side": side, "segment": "lower_toe", "assumed_leg_mm_not_selected": leg,
                 "runout_mm_scenario": args.runout_mm, "outer_radius_scenario_mm": radius,
                 "display_only_translation_x_mm": xshift, "display_only_translation_y_mm": yshift},
            ))
            for xedge, label, direction in ((x0, "FRONT", -1.0), (x1, "REAR", 1.0)):
                if sign > 0:
                    section_xy = [(xedge, ybase), (xedge, ybase + leg), (xedge + direction * leg, ybase)]
                else:
                    section_xy = [(xedge, -ybase), (xedge, -ybase - leg), (xedge + direction * leg, -ybase)]
                bead_objects.append(_swept_triangular_bead(
                    f"WELD_{side}_{label}_RETURN_R{radius:g}MM", "Z", section_xy,
                    zbase, ztop, args.runout_mm, yshift, collection, weld_mat,
                    {"component": "ideal_triangular_fillet_proxy_with_tapered_runout",
                     "side": side, "segment": label.lower() + "_return", "assumed_leg_mm_not_selected": leg,
                     "runout_mm_scenario": args.runout_mm, "outer_radius_scenario_mm": radius,
                     "display_only_translation_x_mm": xshift, "display_only_translation_y_mm": yshift},
                ))
        for obj in bead_objects:
            obj.location.x += xshift * MM
        label = _add_text(f"LABEL_R{radius:g}MM", f"R = {radius:g} mm", (dx - 42, dy - 59, 57), collection, label_mat)
        label.rotation_euler = (math.radians(90), 0, 0)
        label.location.x += xshift * MM

        objects = [rhs, saddle, *bead_objects]
        for obj in objects:
            stats = _edge_manifold_counts(obj.data)
            mesh_stats.append({"object": obj.name, **stats})
        manifest.append({
            "scenario_index": index,
            "outer_radius_mm": radius,
            "display_only_offset_mm": {"x": dx, "y": dy, "z": 0.0},
            "objects": [obj.name for obj in objects],
            "bead_count": len(bead_objects),
            "geometry": variant,
            "mesh_statistics": [item for item in mesh_stats if item["object"] in {obj.name for obj in objects}],
        })

    scene["study"] = "front_arm_v8_rounded_joint_family_v1"
    scene["scope"] = "independent geometry scenario gallery; no measured dimensions or engineering acceptance"
    scene["scenario_count"] = len(variants)
    scene["interface_gap_scenario_mm"] = args.interface_gap_mm
    scene["weld_leg_mm_assumed_not_selected"] = 3.0
    scene["weld_termination_runout_mm_scenario"] = args.runout_mm
    scene["fea_restart_authorized"] = False
    scene["manufacturing_release_authorized"] = False

    focus = (0.0, 0.0, 20.0)
    _setup_camera(scene, focus, ortho_mm=1050.0)
    scene.render.filepath = str(args.render)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.render.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output))

    report = {
        "schema_version": "1.0",
        "study": "front_arm_v8_rounded_joint_family_v1",
        "status": "rounded_geometry_scenario_gallery_generated",
        "scene": str(args.output),
        "render": str(args.render),
        "source_files": {
            "builder": "simulation/experiments/mechanical-design/build_front_arm_v8_rounded_joint_family_v1.py",
            "geometry_module": "simulation/experiments/mechanical-design/front_arm_v8_rounded_joint_geometry_v1.py",
            "reference_reports": [
                "cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json",
                "cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json"
            ]
        },
        "reference_basis": {
            "rhs_dimensions_mm": [76.0, 88.0, 4.5],
            "source": "legacy V8 concept reports, not physical metrology",
            "saddle_plate_mm": 12.0,
            "saddle_x_range_mm": [3.0, 25.0],
            "lower_toe_z_mm": 18.0,
            "weld_leg_mm_assumed_not_selected": 3.0,
        },
        "scenario_parameters": {"outer_radii_mm": radii, "interface_gap_scenario_mm": args.interface_gap_mm,
                                 "termination_runout_scenario_mm": args.runout_mm,
                                 "segments_per_corner": args.segments_per_corner},
        "scenarios": manifest,
        "termination_runout_sensitivity": [
            {
                "outer_radius_mm": radius,
                "runout_scenarios": [
                    {
                        "runout_mm": runout_value,
                        "path_length_mm": build_variant(outer_radius_mm=radius, interface_gap_mm=args.interface_gap_mm,
                                                         termination_runout_mm=runout_value,
                                                         segments_per_corner=args.segments_per_corner)["weld_layout"]["total_C_path_both_sides_mm"],
                        "effective_length_after_runouts_mm": build_variant(outer_radius_mm=radius, interface_gap_mm=args.interface_gap_mm,
                                                                             termination_runout_mm=runout_value,
                                                                             segments_per_corner=args.segments_per_corner)["weld_layout"]["effective_length_after_rounded_runouts_mm"],
                        "idealized_bead_volume_mm3": build_variant(outer_radius_mm=radius, interface_gap_mm=args.interface_gap_mm,
                                                                    termination_runout_mm=runout_value,
                                                                    segments_per_corner=args.segments_per_corner)["weld_layout"]["idealized_bead_volume_mm3"]
                    }
                    for runout_value in sorted(set((1.5, args.runout_mm)))
                ]
            }
            for radius in radii
        ],
        "mesh_statistics": mesh_stats,
        "validation": {
            "all_mesh_objects_manifold": all(item["non_manifold_edges"] == 0 for item in mesh_stats),
            "rhs_saddle_profile_match_max_error_mm": max(s["geometry"]["geometry_metrics"]["saddle_boundary_match_max_error_mm"] for s in manifest),
            "all_scenarios_have_six_bead_segments": all(s["bead_count"] == 6 for s in manifest),
            "display_offsets_are_not_design_dimensions": True,
            "physical_fit_checked": False,
            "weld_continuity_or_code_checked": False,
            "fea_performed": False,
        },
        "authorization": {"measurement_claim": False, "fit_acceptance": False,
                           "weld_design_approval": False, "fea_restart_authorized": False,
                           "manufacturing_release_authorized": False,
                           "vehicle_lifting_or_loaded_telescope_operation_authorized": False},
        "limitations": sorted({lim for variant in variants for lim in variant["limitations"]}) + [
            "The RHS inner corner is an approximate offset proxy; it is not a certified hollow-section corner model.",
            "The weld beads are ideal triangular solids with tapered end run-outs. The segment junctions are not fillet-blended or code-qualified.",
            "The gallery applies display-only XY translations so multiple variants can be inspected together; those offsets are not assembly coordinates.",
            "No global chassis packaging, fastener details, contact, residual stress, HAZ, defects, structural solve, or manufacturing drawing is included.",
        ],
        "decision": "Use this scene to compare geometric scenarios only. Select no radius as real until a manufacturer drawing or reliable product specification supplies it; refine the joint topology before FEA.",
    }
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("SCENE", args.output)
    print("REPORT", args.report)
    print("RENDER", args.render)
    print("SCENARIOS", len(manifest))
    print("MESH_OBJECTS", len(mesh_stats))
    print("ALL_MANIFOLD", report["validation"]["all_mesh_objects_manifold"])
    print("PROFILE_MATCH_MAX_ERROR_MM", report["validation"]["rhs_saddle_profile_match_max_error_mm"])
    print("FEA", False)
    print("MANUFACTURING_RELEASE", False)
    return 0 if report["validation"]["all_mesh_objects_manifold"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
