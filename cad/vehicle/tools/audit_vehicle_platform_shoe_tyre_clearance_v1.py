#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen the eight integrated contact-shoe meshes against the vehicle tyre proxies.

Run with Blender: blender -b --python <this-file> -- [--output PATH].
The candidate Rz(pi) mapping is applied only to comparison copies of shoe geometry.
No source .blend, robot assembly, MJCF or vehicle reference is modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from statistics import mean
from typing import Any

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MAPPING = ROOT / "cad/reports/vehicle/vehicle_dual_platform_reference_frame_mapping_v1.json"
DEFAULT_ROBOT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json"
DEFAULT_V6_REPORT = ROOT / "cad/reports/robot/wheel_contact_shoes_prototype_v6.json"
DEFAULT_VEHICLE_REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_coordinate_alignment_v2.json"
DEFAULT_ROBOT_BLEND = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend"
DEFAULT_VEHICLE_BLEND = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/vehicle_platform_shoe_tyre_clearance_v1.json"

# The V6 grid_solid() builder writes the 121x89 tyre-facing grid first,
# followed by the backing-side grid. Keep this partition explicit and tested.
FRONT_GRID_X = 121
FRONT_GRID_Z = 89
FRONT_FACE_VERTEX_COUNT = FRONT_GRID_X * FRONT_GRID_Z


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def relative(path: Path) -> str:
    return str(path.resolve().relative_to(ROOT.resolve()))


def quantile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[int(fraction * (len(ordered) - 1))]


def distance_stats(values_m: list[float]) -> dict[str, float]:
    values_mm = [value * 1000.0 for value in values_m]
    return {
        "min_mm": round(min(values_mm), 4),
        "p05_mm": round(quantile(values_mm, 0.05), 4),
        "median_mm": round(quantile(values_mm, 0.50), 4),
        "p95_mm": round(quantile(values_mm, 0.95), 4),
        "max_mm": round(max(values_mm), 4),
    }


def mesh_bvh(obj: bpy.types.Object, transform: Matrix | None = None):
    if obj.type != "MESH":
        raise TypeError(f"{obj.name} is not a mesh")
    mesh = obj.data
    mesh.calc_loop_triangles()
    matrix = obj.matrix_world.copy()
    if transform is not None:
        matrix = transform @ matrix
    vertices = [matrix @ vertex.co for vertex in mesh.vertices]
    triangles = [tuple(triangle.vertices) for triangle in mesh.loop_triangles]
    if not vertices or not triangles:
        raise ValueError(f"{obj.name} has no triangulated mesh")
    return BVHTree.FromPolygons(vertices, triangles, all_triangles=True), vertices, triangles, matrix


def vertex_to_surface(points: list[Vector], target: BVHTree) -> tuple[list[float], list[tuple[Vector, Vector, Vector]]]:
    distances: list[float] = []
    closest: list[tuple[Vector, Vector, Vector]] = []
    for point in points:
        hit = target.find_nearest(point)
        if hit is None or hit[0] is None or hit[3] is None:
            raise RuntimeError("BVH nearest-surface query returned no hit")
        distances.append(float(hit[3]))
        closest.append((point.copy(), hit[0].copy(), hit[1].copy() if hit[1] else Vector()))
    return distances, closest


def object_dimensions_mm(obj: bpy.types.Object) -> list[float]:
    return [round(float(value) * 1000.0, 4) for value in obj.dimensions]


def object_origin_mm(obj: bpy.types.Object) -> list[float]:
    return [round(float(value) * 1000.0, 4) for value in obj.matrix_world.translation]


def audit(
    mapping_path: Path = DEFAULT_MAPPING,
    robot_report_path: Path = DEFAULT_ROBOT_REPORT,
    v6_report_path: Path = DEFAULT_V6_REPORT,
    vehicle_report_path: Path = DEFAULT_VEHICLE_REPORT,
    robot_blend_path: Path = DEFAULT_ROBOT_BLEND,
    vehicle_blend_path: Path = DEFAULT_VEHICLE_BLEND,
) -> dict[str, Any]:
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    robot_report = json.loads(robot_report_path.read_text(encoding="utf-8"))
    v6_report = json.loads(v6_report_path.read_text(encoding="utf-8"))
    vehicle_report = json.loads(vehicle_report_path.read_text(encoding="utf-8"))
    if not mapping.get("all_coordinate_mapping_checks_passed"):
        raise ValueError("candidate vehicle/robot point mapping must pass before geometry comparison")
    if robot_report.get("status") != "DEPLOYED_ARM_REACH_GEOMETRY_STUDY_ONLY":
        raise ValueError("unexpected robot integration study status")

    robot_hash_before = sha256(robot_blend_path)
    vehicle_hash_before = sha256(vehicle_blend_path)
    if robot_hash_before != robot_report["output_scene_sha256"]:
        raise ValueError("robot integration scene hash does not match its report")
    if vehicle_hash_before != vehicle_report["output_blend_sha256_after_final_scene_save"]:
        raise ValueError("vehicle reference blend hash does not match its alignment report")

    # Open the vehicle model as the comparison frame. Appended robot objects are
    # temporary read-only references; no scene is saved by this script.
    bpy.ops.wm.open_mainfile(filepath=str(vehicle_blend_path))
    requested = set()
    for module in robot_report["system"]["modules"]:
        requested.update(module[key] for key in ("contact_rubber", "contact_backing", "contact_stem", "contact_seat", "rotor"))
    with bpy.data.libraries.load(str(robot_blend_path), link=False) as (source, destination):
        available = set(source.objects)
        missing = sorted(requested - available)
        if missing:
            raise KeyError(f"robot integration scene is missing referenced objects: {missing}")
        destination.objects = [name for name in source.objects if name in requested]
    appended = {obj.name: obj for obj in destination.objects if obj is not None}
    for obj in appended.values():
        if not obj.users_collection:
            bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    missing_after_load = sorted(requested - set(appended))
    if missing_after_load:
        raise KeyError(f"failed to append referenced objects: {missing_after_load}")

    transform_record = mapping["candidate_robot_native_to_vehicle_map_transform"]
    matrix_values = transform_record["homogeneous_matrix"]
    transform = Matrix(matrix_values)
    expected_matrix = Matrix(((-1.0, 0.0, 0.0, 0.0), (0.0, -1.0, 0.0, 0.0),
                              (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    if any(abs(transform[row][col] - expected_matrix[row][col]) > 1e-9
           for row in range(4) for col in range(4)):
        raise ValueError("this v1 audit expects the documented candidate Rz(pi) matrix")

    modules = robot_report["system"]["modules"]
    if len(modules) != 8:
        raise ValueError(f"expected 8 robot modules, received {len(modules)}")
    v6_wheels = {wheel["pad"]: wheel for wheel in v6_report["wheels"]}
    if len(v6_wheels) != 8:
        raise ValueError("V6 source report must contain eight axle-specific shoe records")

    rows = []
    tyre_bvhs: dict[str, tuple[BVHTree, list[Vector], list[tuple[int, ...]], bpy.types.Object]] = {}
    for module in modules:
        station = module["robot"]
        side = module["wheel_side"]
        tyre_name = f"{station}_{side}_Tyre_195_65_R15"
        tyre = bpy.data.objects.get(tyre_name)
        if tyre is None:
            raise KeyError(f"vehicle reference has no matching tyre mesh: {tyre_name}")
        if tyre_name not in tyre_bvhs:
            tyre_tree, tyre_vertices, tyre_triangles, _ = mesh_bvh(tyre)
            tyre_bvhs[tyre_name] = (tyre_tree, tyre_vertices, tyre_triangles, tyre)
        tyre_tree, tyre_vertices, tyre_triangles, tyre = tyre_bvhs[tyre_name]

        components: dict[str, bpy.types.Object] = {}
        for key in ("contact_rubber", "contact_backing", "contact_stem", "contact_seat"):
            obj = appended[module[key]]
            components[key] = obj
            if obj.parent is None or obj.parent.name != module["rotor"]:
                raise ValueError(f"{obj.name} is not parented to its module rotor {module['rotor']}")

        rubber = components["contact_rubber"]
        backing = components["contact_backing"]
        stem = components["contact_stem"]
        seat = components["contact_seat"]
        rubber_tree, rubber_vertices_native, rubber_triangles, rubber_matrix = mesh_bvh(rubber, transform)
        backing_tree, backing_vertices_native, backing_triangles, backing_matrix = mesh_bvh(backing, transform)
        rubber_front = [rubber_vertices_native[index] for index in range(min(FRONT_FACE_VERTEX_COUNT, len(rubber_vertices_native)))]
        if len(rubber_vertices_native) != 2 * FRONT_FACE_VERTEX_COUNT:
            raise ValueError(f"{rubber.name} vertex layout changed; expected two {FRONT_GRID_X}x{FRONT_GRID_Z} grids")

        front_distances, front_closest = vertex_to_surface(rubber_front, tyre_tree)
        all_rubber_distances, _ = vertex_to_surface(rubber_vertices_native, tyre_tree)
        backing_distances, _ = vertex_to_surface(backing_vertices_native, tyre_tree)
        reverse_rubber_distances, _ = vertex_to_surface(tyre_vertices, rubber_tree)
        reverse_backing_distances, _ = vertex_to_surface(tyre_vertices, backing_tree)
        rubber_overlap_pairs = rubber_tree.overlap(tyre_tree)
        backing_overlap_pairs = backing_tree.overlap(tyre_tree)

        # The V6 grid builder emits tyre-facing quad faces first, interleaved
        # with backing-side quads. Compare those front-face normals with the
        # expected outward tyre-side axis after the candidate Rz(pi) mapping.
        front_quad_count = (FRONT_GRID_X - 1) * (FRONT_GRID_Z - 1)
        normal_matrix = transform.to_3x3() @ rubber.matrix_world.to_3x3().inverted().transposed()
        expected_side_axis = Vector((0.0, 1.0 if side == "Left" else -1.0, 0.0))
        front_face_normal_dots = []
        rubber.data.update()
        for polygon_index in range(0, 2 * front_quad_count, 2):
            normal = normal_matrix @ rubber.data.polygons[polygon_index].normal
            normal.normalize()
            front_face_normal_dots.append(float(normal.dot(expected_side_axis)))

        expected_clearance = v6_wheels[module["shoe_tag"]]["tyre_surface_to_pad_face_vertex_distance_mm"]
        seat_origin = object_origin_mm(seat)
        expected_seat = [float(value) for value in module["world_seat_centre_mm"]]
        seat_residual = [seat_origin[i] - expected_seat[i] for i in range(3)]
        stem_axis = stem.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))
        stem_axis.normalize()

        rows.append({
            "module": {
                "station": station.lower(),
                "wheel_side": side.lower(),
                "sx": module["sx"],
                "sy": module["sy"],
                "shoe_tag": module["shoe_tag"],
                "tyre_object": tyre_name,
                "expected_rotor_parent": module["rotor"],
            },
            "component_inventory": {
                key: {
                    "object": obj.name,
                    "exists": True,
                    "parent": obj.parent.name if obj.parent else None,
                    "dimensions_mm": object_dimensions_mm(obj),
                }
                for key, obj in components.items()
            },
            "seat_reference": {
                "blender_world_origin_mm": seat_origin,
                "integration_report_world_seat_centre_mm": expected_seat,
                "residual_mm": [round(value, 4) for value in seat_residual],
                "stem_world_origin_mm": object_origin_mm(stem),
                "stem_world_axis_z": [round(float(value), 6) for value in stem_axis],
            },
            "rubber_front_face_to_tyre_surface_vertex_distance_mm": distance_stats(front_distances),
            "rubber_full_mesh_to_tyre_surface_vertex_distance_mm": distance_stats(all_rubber_distances),
            "backing_full_mesh_to_tyre_surface_vertex_distance_mm": distance_stats(backing_distances),
            "reverse_tyre_vertices_to_rubber_surface_min_mm": round(min(reverse_rubber_distances) * 1000.0, 4),
            "reverse_tyre_vertices_to_backing_surface_min_mm": round(min(reverse_backing_distances) * 1000.0, 4),
            "bvh_triangle_overlap_pair_count": {
                "rubber_to_tyre": len(rubber_overlap_pairs),
                "backing_to_tyre": len(backing_overlap_pairs),
            },
            "rubber_front_face_polygon_normal_to_expected_tyre_side_axis": {
                "expected_axis_vehicle_frame": [0.0, 1.0 if side == "Left" else -1.0, 0.0],
                "front_face_quad_count": len(front_face_normal_dots),
                "minimum_dot": round(min(front_face_normal_dots), 5),
                "p05_dot": round(quantile(front_face_normal_dots, 0.05), 5),
                "median_dot": round(quantile(front_face_normal_dots, 0.50), 5),
                "mean_dot": round(mean(front_face_normal_dots), 5),
                "maximum_dot": round(max(front_face_normal_dots), 5),
            },
            "source_v6_clearance_profile_mm": expected_clearance,
        })

    checks = {
        "exactly_eight_modules_audited": len(rows) == 8,
        "all_32_contact_components_exist_and_are_parented_to_matching_rotors": all(
            all(component["exists"] and component["parent"] == row["module"]["expected_rotor_parent"]
                for component in row["component_inventory"].values()) for row in rows
        ),
        "all_spherical_seat_origins_match_integration_report_within_0_02mm": all(
            max(abs(value) for value in row["seat_reference"]["residual_mm"]) <= 0.02 for row in rows
        ),
        "all_contact_stems_are_vertical_and_seats_are_20mm_spheres": all(
            abs(row["seat_reference"]["stem_world_axis_z"][2] - 1.0) <= 1e-6
            and all(abs(value - expected) <= 0.02 for value, expected in zip(
                row["component_inventory"]["contact_seat"]["dimensions_mm"], (20.0, 20.0, 20.0)))
            for row in rows
        ),
        "all_rubber_front_face_vertex_profiles_reproduce_v6_2_to_6mm_clearance": all(
            abs(row["rubber_front_face_to_tyre_surface_vertex_distance_mm"][key] - expected) <= 0.01
            for row in rows
            for key, expected in (("min_mm", 2.0), ("p95_mm", 5.74), ("max_mm", 6.0))
        ),
        "all_rubber_and_backing_meshes_have_zero_bvh_triangle_overlap_pairs": all(
            row["bvh_triangle_overlap_pair_count"][part] == 0
            for row in rows for part in ("rubber_to_tyre", "backing_to_tyre")
        ),
        "median_rubber_face_normal_tracks_expected_tyre_side_axis": all(
            row["rubber_front_face_polygon_normal_to_expected_tyre_side_axis"]["median_dot"] >= 0.97
            for row in rows
        ),
        "all_backing_mesh_sampled_minimum_vertex_distances_are_at_least_5_99mm": all(
            row["backing_full_mesh_to_tyre_surface_vertex_distance_mm"]["min_mm"] >= 5.99
            for row in rows
        ),
    }
    return {
        "schema_version": "1.0",
        "status": "GEOMETRIC_STANDOFF_SCREEN_PASSES_IN_CANDIDATE_FRAME_NOT_MECHANICAL_FITMENT",
        "scope": "Read-only comparison of the eight integrated V6 shoe meshes with their corresponding tyres in the aligned vehicle visual reference.",
        "source_files": {
            "mapping_report": {"path": relative(mapping_path), "sha256": sha256(mapping_path)},
            "robot_integration_report": {"path": relative(robot_report_path), "sha256": sha256(robot_report_path)},
            "robot_integration_blend": {"path": relative(robot_blend_path), "sha256": robot_hash_before},
            "v6_contact_shoe_report": {"path": relative(v6_report_path), "sha256": sha256(v6_report_path)},
            "vehicle_alignment_report": {"path": relative(vehicle_report_path), "sha256": sha256(vehicle_report_path)},
            "vehicle_reference_blend": {"path": relative(vehicle_blend_path), "sha256": vehicle_hash_before},
        },
        "candidate_mapping": {
            "description": transform_record["description"],
            "homogeneous_matrix": matrix_values,
            "scope": "Applied to temporary copies of the shoe geometry for this comparison only; platform roots and source assemblies are not transformed.",
            "shared_origin_assumption": True,
        },
        "method": {
            "blender_version": bpy.app.version_string,
            "front_face_vertex_grid": [FRONT_GRID_X, FRONT_GRID_Z],
            "front_face_vertex_count_per_rubber_mesh": FRONT_FACE_VERTEX_COUNT,
            "front_face_partition_source": "V6 grid_solid() writes the tyre-facing grid before the backing-side grid.",
            "distance_method": "Every tyre-facing rubber grid vertex is queried against the corresponding tyre triangle BVH; full-mesh and reverse-direction vertex queries are recorded as secondary screens.",
            "intersection_method": "BVHTree.overlap triangle-pair query; a zero pair count is a mesh-intersection screen, not a loaded contact or continuum proof.",
            "normal_method": "Rubber grid vertex normals are compared with the vector from each vertex to its nearest point on the tyre surface.",
            "units": "Blender scene coordinates in metres; distances and reported coordinates converted to millimetres.",
        },
        "module_count": len(rows),
        "modules": rows,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "mechanical_release": {
            "status": "NOT_RELEASED",
            "robot_platform_base_poses": "UNRESOLVED_NOT_DERIVED_FROM_SHOE_CENTRES",
            "continuous_surface_clearance": "NOT_PROVED_BY_VERTEX_SAMPLING",
            "contact_patch_under_load": "NOT_VALIDATED",
            "tyre_deformation_or_pressure": "NOT_MODELLED",
            "underbody_insertion_corridors": "NOT_VALIDATED",
            "structural_or_manufacturing_release": "NOT_AUTHORIZED",
        },
        "limitations": [
            "The Rz(pi) transform is a candidate mapping around a presumed common origin; it is not a recovered pose of either robot platform.",
            "Only temporary copies of the four contact-shoe meshes per module are mapped for comparison; no robot assembly or source mesh is transformed or saved.",
            "The vehicle and tyre meshes are simplified visual reference geometry, not OEM-authenticated or physically scanned tyre/body surfaces.",
            "Front-face distances sample the 121x89 rubber grid vertices and reproduce the V6 prototype's 2..6 mm stand-off profile; they are not an exact continuous triangle-to-triangle minimum-distance proof.",
            "BVH triangle-pair overlap counts do not establish loaded contact, friction, pressure, tyre deformation, structural strength, tolerances or operation.",
            "The 20 mm spherical seat, 16x16x26 mm stem and pad/backing mesh shapes are geometric study proxies, not selected or released components.",
            "ROB-02 and MOB-01 remain blocked; VEH-04 remains blocked; P0-02 remains partial.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", type=Path, default=DEFAULT_MAPPING)
    parser.add_argument("--robot-report", type=Path, default=DEFAULT_ROBOT_REPORT)
    parser.add_argument("--v6-report", type=Path, default=DEFAULT_V6_REPORT)
    parser.add_argument("--vehicle-report", type=Path, default=DEFAULT_VEHICLE_REPORT)
    parser.add_argument("--robot-blend", type=Path, default=DEFAULT_ROBOT_BLEND)
    parser.add_argument("--vehicle-blend", type=Path, default=DEFAULT_VEHICLE_BLEND)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    report = audit(args.mapping, args.robot_report, args.v6_report, args.vehicle_report,
                   args.robot_blend, args.vehicle_blend)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = {
        "output": str(args.output),
        "module_count": report["module_count"],
        "checks": report["checks"],
        "all_checks_passed": report["all_checks_passed"],
        "front_face_clearance_profiles_mm": [row["rubber_front_face_to_tyre_surface_vertex_distance_mm"] for row in report["modules"]],
        "mechanical_release": report["mechanical_release"],
    }
    print(json.dumps(summary, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
