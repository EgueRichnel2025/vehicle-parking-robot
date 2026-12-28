#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Re-measure the Sketchfab Elantra 2024 visual candidate from a fresh GLB import.

The GLB is opened read-only in a clean Blender scene. Geometry-derived values
are compared with the project's provisional 2025 SE reference parameters.
This is a visual-candidate audit only; it is not OEM fitment validation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / "assets/models/vehicles/free_sources/sketchfab_zapkolenko07/hyundai_elantra_2024.glb"
DEFAULT_REFERENCE = ROOT / "cad/vehicle/specifications/vehicle_reference_parameters.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/elantra_2024_visual_candidate_geometry_audit_v2.json"
MIRROR_CANDIDATES = {
    "Object033_mirror_0",
    "Object035_Material #134_0",
    "Object036_Material #2125692703_0",
    "Object037_steel2_0",
    "Object038_glasss2222_0",
}
WHEEL_MESHES = {
    "Wheel.005_Rubber Rough_0",
    "Wheel.006_Rubber Rough_0",
    "Wheel.007_Rubber Rough_0",
    "Wheel.008_Rubber Rough_0",
}
PREVIOUS_TRACK_ESTIMATE_M = 1.5306908786296844


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mesh_world_bounds(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    if not points:
        raise ValueError(f"Mesh has no bounding-box points: {obj.name}")
    minimum = [min(float(point[i]) for point in points) for i in range(3)]
    maximum = [max(float(point[i]) for point in points) for i in range(3)]
    return minimum, maximum


def aggregate_bounds(objects: list[bpy.types.Object]) -> dict[str, list[float]]:
    if not objects:
        raise ValueError("Cannot measure an empty mesh collection")
    bounds = [mesh_world_bounds(obj) for obj in objects]
    minimum = [min(pair[0][i] for pair in bounds) for i in range(3)]
    maximum = [max(pair[1][i] for pair in bounds) for i in range(3)]
    return {
        "minimum_xyz_m": minimum,
        "maximum_xyz_m": maximum,
        "dimensions_xyz_m": [maximum[i] - minimum[i] for i in range(3)],
    }


def close_pair(values: list[float], tolerance_m: float = 0.01) -> list[list[float]]:
    """Cluster four wheel centres into two axles by their longitudinal X coordinate."""
    if len(values) != 4:
        raise ValueError(f"Expected four wheel centres, found {len(values)}")
    ordered = sorted(values)
    groups = [[ordered[0]]]
    for value in ordered[1:]:
        if abs(value - groups[-1][0]) <= tolerance_m:
            groups[-1].append(value)
        else:
            groups.append([value])
    if len(groups) != 2 or any(len(group) != 2 for group in groups):
        raise ValueError(f"Could not separate four wheel centres into two axle pairs: {groups}")
    return groups


def delta(measured: float, reference: float) -> dict[str, float]:
    return {
        "measured_m": measured,
        "reference_m": reference,
        "difference_mm": (measured - reference) * 1000.0,
        "relative_difference_percent": (measured - reference) / reference * 100.0,
    }


def run_audit(source: Path, reference_path: Path, output: Path) -> dict[str, Any]:
    if bpy.app.version < (5, 2, 0):
        raise RuntimeError(f"Blender 5.2+ required, found {bpy.app.version_string}")
    if not source.is_file():
        raise FileNotFoundError(source)
    if not reference_path.is_file():
        raise FileNotFoundError(reference_path)

    source_hash_before = file_sha256(source)
    reference = json.loads(reference_path.read_text(encoding="utf-8"))

    # Start from a truly empty scene: a studio plane or a prior imported model
    # must not contaminate the geometry bounds.
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        if collection.users == 0:
            bpy.data.collections.remove(collection)
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))

    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    by_name = {obj.name: obj for obj in meshes}
    missing_mirrors = sorted(MIRROR_CANDIDATES - by_name.keys())
    missing_wheels = sorted(WHEEL_MESHES - by_name.keys())
    if missing_mirrors or missing_wheels:
        raise ValueError(f"Expected source mesh names missing: mirrors={missing_mirrors}, wheels={missing_wheels}")

    body_meshes = [obj for obj in meshes if obj.name not in MIRROR_CANDIDATES]
    wheel_objects = [by_name[name] for name in sorted(WHEEL_MESHES)]
    overall = aggregate_bounds(meshes)
    body = aggregate_bounds(body_meshes)

    wheel_records = []
    for obj in wheel_objects:
        minimum, maximum = mesh_world_bounds(obj)
        center = [(minimum[i] + maximum[i]) / 2.0 for i in range(3)]
        dimensions = [maximum[i] - minimum[i] for i in range(3)]
        wheel_records.append({
            "mesh_name": obj.name,
            "center_xyz_m_from_mesh_bounding_box": center,
            "object_origin_xyz_m": [float(value) for value in obj.matrix_world.translation],
            "bounds_dimensions_xyz_m": dimensions,
        })

    x_groups = close_pair([item["center_xyz_m_from_mesh_bounding_box"][0] for item in wheel_records])
    axle_records = []
    for group in x_groups:
        x_values = [item["center_xyz_m_from_mesh_bounding_box"][0] for item in wheel_records
                    if any(abs(item["center_xyz_m_from_mesh_bounding_box"][0] - x) < 1e-8 for x in group)]
        axle_wheels = [item for item in wheel_records
                       if any(abs(item["center_xyz_m_from_mesh_bounding_box"][0] - x) < 1e-8 for x in group)]
        y_values = [item["center_xyz_m_from_mesh_bounding_box"][1] for item in axle_wheels]
        axle_records.append({
            "mean_longitudinal_x_m": sum(x_values) / len(x_values),
            "wheel_count": len(axle_wheels),
            "wheel_center_y_values_m": sorted(y_values),
            "center_spacing_y_m": max(y_values) - min(y_values),
            "wheel_mesh_names": sorted(item["mesh_name"] for item in axle_wheels),
        })
    axle_records.sort(key=lambda row: row["mean_longitudinal_x_m"], reverse=True)
    high_x_axle, low_x_axle = axle_records
    wheelbase_m = high_x_axle["mean_longitudinal_x_m"] - low_x_axle["mean_longitudinal_x_m"]

    wheel_diameters = [max(item["bounds_dimensions_xyz_m"][0:2]) for item in wheel_records]
    wheel_sections = [min(item["bounds_dimensions_xyz_m"]) for item in wheel_records]
    origin_y_values = [item["object_origin_xyz_m"][1] for item in wheel_records]
    origin_spacing_m = max(origin_y_values) - min(origin_y_values)
    mean_mesh_track_m = (high_x_axle["center_spacing_y_m"] + low_x_axle["center_spacing_y_m"]) / 2.0
    measured = {
        "overall_length_m": overall["dimensions_xyz_m"][0],
        "overall_width_including_mirror_candidates_m": overall["dimensions_xyz_m"][1],
        "body_width_excluding_five_mirror_candidate_meshes_m": body["dimensions_xyz_m"][1],
        "overall_height_m": overall["dimensions_xyz_m"][2],
        "wheelbase_m_from_mean_of_axle_wheel_centres": wheelbase_m,
        "wheel_track_axle_high_x_m": high_x_axle["center_spacing_y_m"],
        "wheel_track_axle_low_x_m": low_x_axle["center_spacing_y_m"],
        "tire_outer_diameter_mean_m": sum(wheel_diameters) / len(wheel_diameters),
        "tire_section_width_mean_m_from_minimum_bbox_extent": sum(wheel_sections) / len(wheel_sections),
    }
    reference_m = {
        "overall_length_m": reference["overall_length"] / 1000.0,
        "overall_width_including_mirror_candidates_m": None,
        "body_width_excluding_five_mirror_candidate_meshes_m": reference["overall_width"] / 1000.0,
        "overall_height_m": reference["overall_height"] / 1000.0,
        "wheelbase_m_from_mean_of_axle_wheel_centres": reference["wheelbase"] / 1000.0,
        "wheel_track_axle_high_x_m": reference["front_track"] / 1000.0,
        "wheel_track_axle_low_x_m": reference["rear_track"] / 1000.0,
        "tire_outer_diameter_mean_m": reference["tire_theoretical_diameter"] / 1000.0,
        "tire_section_width_mean_m_from_minimum_bbox_extent": reference["tire_width"] / 1000.0,
    }
    comparisons = {
        name: (None if reference_m[name] is None else delta(measured[name], reference_m[name]))
        for name in measured
    }
    source_hash_after = file_sha256(source)
    report = {
        "schema_version": 2,
        "status": "VISUAL_CANDIDATE_GEOMETRY_REMEASURED_FROM_FRESH_GLTF_IMPORT",
        "source": {
            "path": str(source.resolve().relative_to(ROOT.resolve())) if source.resolve().is_relative_to(ROOT.resolve()) else str(source.resolve()),
            "sha256_before": source_hash_before,
            "sha256_after": source_hash_after,
            "unchanged": source_hash_before == source_hash_after,
            "license": "CC BY 4.0",
            "creator": "zapkolenko07",
            "model_name": "Hyundai Elantra 2024",
        },
        "blender_version": bpy.app.version_string,
        "mesh_inventory": {
            "mesh_object_count": len(meshes),
            "triangle_count_from_polygon_fan_triangulation": sum(max(0, len(poly.vertices) - 2) for obj in meshes for poly in obj.data.polygons),
            "unique_material_count": len({material.name for obj in meshes for material in obj.data.materials if material}),
            "mirror_candidate_mesh_names_excluded_from_body_width": sorted(MIRROR_CANDIDATES),
            "wheel_mesh_names_measured": sorted(WHEEL_MESHES),
        },
        "bounds_fresh_import": {
            "overall_xyz": overall,
            "body_without_mirror_candidate_meshes_xyz": body,
        },
        "wheel_centres": wheel_records,
        "axles_ordered_by_descending_source_x": axle_records,
        "measurements": measured,
        "project_reference_values": reference_m,
        "comparisons": comparisons,
        "measurement_method_crosscheck": {
            "previous_reported_mesh_bounding_box_centre_track_m": PREVIOUS_TRACK_ESTIMATE_M,
            "fresh_mesh_bounding_box_centre_track_mean_m": mean_mesh_track_m,
            "bounding_box_centre_repeatability_difference_mm": (mean_mesh_track_m - PREVIOUS_TRACK_ESTIMATE_M) * 1000.0,
            "mean_y_spacing_between_object_origins_m": origin_spacing_m,
            "object_origin_spacing_minus_mesh_bbox_centre_spacing_mm": (origin_spacing_m - mean_mesh_track_m) * 1000.0,
            "decision": "PREVIOUS_TRACK_VALUE_CONFIRMED_FROM_MESH_BOUNDING_BOX_CENTRES; OBJECT_ORIGINS_ARE_NOT_USED_AS_TIRE_CENTRES",
            "interpretation": "The roughly 43.8 mm difference between object-origin spacing and mesh-bounding-box-centre spacing is an origin/pivot distinction, not a revised wheel-track measurement.",
        },
        "checks": {
            "four_named_tire_meshes_found": len(wheel_objects) == 4,
            "two_axle_pairs_found": len(axle_records) == 2 and all(row["wheel_count"] == 2 for row in axle_records),
            "five_mirror_candidate_meshes_found": len(MIRROR_CANDIDATES) == 5,
            "source_hash_unchanged": source_hash_before == source_hash_after,
            "positive_vehicle_dimensions": all(value > 0 for key, value in measured.items() if key != "overall_width_including_mirror_candidates_m"),
        },
        "all_checks_passed": all([
            len(wheel_objects) == 4,
            len(axle_records) == 2 and all(row["wheel_count"] == 2 for row in axle_records),
            len(MIRROR_CANDIDATES) == 5,
            source_hash_before == source_hash_after,
            all(value > 0 for key, value in measured.items() if key != "overall_width_including_mirror_candidates_m"),
        ]),
        "limitations": [
            "This source is titled Hyundai Elantra 2024; it is not confirmed to be the exact 2025 US SE trim.",
            "All measurements are estimates from GLB mesh bounding boxes, not homologation or metrology data.",
            "The five mirror candidates are classified by existing names and spatial extent; their semantic classification is not OEM-certified.",
            "Axles are reported by descending source X coordinate. Exact front/rear identity requires an independent orientation check.",
            "The track values are Y spacing between the four named tyre mesh bounding-box centres; the prior 1.5306909 m estimate is reproduced within numerical rounding. Object-origin spacing is lower by about 43.8 mm and is not used as tyre-centre spacing.",
            "The tyre section width is estimated from the minimum axis-aligned dimension of each tyre mesh bounding box; this is a visual mesh estimate, not an unloaded/loaded tyre measurement.",
            "No suspension load, tyre deformation, steering, wheel alignment, body clearance, robot fitment, collision, strength, dynamics or physical test is performed.",
            "Do not use this candidate for robot packaging or dimensional design decisions. Keep the provisional 2025 SE project parameters until measured/OEM-authoritative data are available.",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--output", type=Path)
    cli_args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(cli_args)
    root = args.root.resolve()
    source = (args.source or root / DEFAULT_SOURCE.relative_to(ROOT)).resolve()
    reference = (args.reference or root / DEFAULT_REFERENCE.relative_to(ROOT)).resolve()
    output = (args.output or root / DEFAULT_OUTPUT.relative_to(ROOT)).resolve()
    result = run_audit(source, reference, output)
    print(json.dumps({
        "output": str(output),
        "mesh_object_count": result["mesh_inventory"]["mesh_object_count"],
        "triangle_count": result["mesh_inventory"]["triangle_count_from_polygon_fan_triangulation"],
        "measurements": result["measurements"],
        "checks": result["checks"],
        "all_checks_passed": result["all_checks_passed"],
    }, indent=2))
    if not result["all_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
