#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export the aligned vehicle shell/glazing/trim as a wheel-free visual GLB.

The source Blender scene is opened read-only. Only three named vehicle
collections are exported; wheel/tyre parts, ground, lights and cameras are left
out so the MuJoCo pickup demo can retain its independently animated wheel joints.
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
DEFAULT_SOURCE = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend"
DEFAULT_OUTPUT = ROOT / "cad/exports/vehicle/elantra_se_2025_body_only_visual_v1.glb"
DEFAULT_REPORT = ROOT / "cad/reports/vehicle/elantra_se_2025_body_only_visual_v1.json"
VEHICLE_COLLECTIONS = (
    "01_BODY_SHELL",
    "02_GLAZING",
    "04_EXTERIOR_TRIM_AND_LIGHTS",
)
EXCLUDED_COLLECTIONS = (
    "03_WHEELS_AND_TYRES",
    "90_STUDIO_LIGHTS_AND_GROUND",
    "99_TECHNICAL_CAMERAS",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def bounds_for(objects: list[bpy.types.Object]) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    if not points:
        raise ValueError("No mesh geometry selected for export")
    minimum = [min(float(point[i]) for point in points) for i in range(3)]
    maximum = [max(float(point[i]) for point in points) for i in range(3)]
    return {
        "minimum_xyz_m": minimum,
        "maximum_xyz_m": maximum,
        "dimensions_xyz_m": [maximum[i] - minimum[i] for i in range(3)],
    }


def export_body_visual(source: Path, output: Path, report_path: Path) -> dict[str, Any]:
    if bpy.app.version < (5, 2, 0):
        raise RuntimeError(f"Blender 5.2+ required, found {bpy.app.version_string}")
    if not source.is_file():
        raise FileNotFoundError(source)
    source_hash_before = sha256(source)
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))

    missing = [name for name in (*VEHICLE_COLLECTIONS, *EXCLUDED_COLLECTIONS)
               if bpy.data.collections.get(name) is None]
    if missing:
        raise ValueError(f"Expected source collections missing: {missing}")
    selected_objects = [obj for collection_name in VEHICLE_COLLECTIONS
                        for obj in bpy.data.collections[collection_name].objects
                        if obj.type == "MESH"]
    selected_objects = list(dict.fromkeys(selected_objects))
    if not selected_objects:
        raise ValueError("No body, glazing or exterior-trim meshes found")
    excluded_objects = [obj for collection_name in EXCLUDED_COLLECTIONS
                        for obj in bpy.data.collections[collection_name].objects]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in selected_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = selected_objects[0]

    collection_counts = {
        name: sum(obj.type == "MESH" for obj in bpy.data.collections[name].objects)
        for name in VEHICLE_COLLECTIONS
    }
    excluded_mesh_counts = {
        name: sum(obj.type == "MESH" for obj in bpy.data.collections[name].objects)
        for name in EXCLUDED_COLLECTIONS
    }
    triangle_count = sum(max(0, len(poly.vertices) - 2)
                         for obj in selected_objects for poly in obj.data.polygons)
    material_names = sorted({material.name for obj in selected_objects
                             for material in obj.data.materials if material})
    source_bounds = bounds_for(selected_objects)

    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(output.resolve()),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
    )
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("Blender did not produce a non-empty body-only GLB")
    source_hash_after = sha256(source)
    checks = {
        "source_blend_unchanged": source_hash_before == source_hash_after,
        "expected_vehicle_collections_selected": all(name in collection_counts for name in VEHICLE_COLLECTIONS),
        "wheel_collection_excluded": excluded_mesh_counts["03_WHEELS_AND_TYRES"] > 0
            and not any("Tyre" in obj.name or "Tire" in obj.name for obj in selected_objects),
        "studio_ground_excluded": "Studio_Ground" not in {obj.name for obj in selected_objects},
        "body_shell_glazing_and_trim_present": all(collection_counts[name] > 0 for name in VEHICLE_COLLECTIONS),
        "export_file_written": output.stat().st_size > 0,
    }
    result = {
        "schema_version": 1,
        "status": "ALIGNED_VEHICLE_BODY_VISUAL_EXPORT_EXCLUDING_WHEELS",
        "source_blend": str(source.resolve().relative_to(ROOT.resolve())) if source.resolve().is_relative_to(ROOT.resolve()) else str(source.resolve()),
        "source_blend_sha256_before": source_hash_before,
        "source_blend_sha256_after": source_hash_after,
        "source_blend_unchanged": source_hash_before == source_hash_after,
        "blender_version": bpy.app.version_string,
        "included_collections": list(VEHICLE_COLLECTIONS),
        "excluded_collections": list(EXCLUDED_COLLECTIONS),
        "included_mesh_counts_by_collection": collection_counts,
        "excluded_mesh_counts_by_collection": excluded_mesh_counts,
        "mesh_object_count": len(selected_objects),
        "triangle_count_from_polygon_fan_triangulation": triangle_count,
        "unique_material_count": len(material_names),
        "material_names": material_names,
        "source_bounds_project_axes_m": source_bounds,
        "export_glb": str(output.resolve().relative_to(ROOT.resolve())) if output.resolve().is_relative_to(ROOT.resolve()) else str(output.resolve()),
        "export_glb_sha256": sha256(output),
        "export_glb_size_bytes": output.stat().st_size,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "Only the aligned proxy body's shell, glazing and exterior trim are exported; dynamic tyres, rims and hubs are omitted intentionally.",
            "This GLB is a visual asset, not OEM CAD or a collision mesh.",
            "The export preserves visual materials in GLB, but downstream VTK-to-STL conversion may flatten material and hierarchy information.",
            "All dimensions derive from a Blender proxy scene and are not physical measurements or manufacturing tolerances.",
        ],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> None:
    cli = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(cli)
    root = args.root.resolve()
    source = (args.source or root / DEFAULT_SOURCE.relative_to(ROOT)).resolve()
    output = (args.output or root / DEFAULT_OUTPUT.relative_to(ROOT)).resolve()
    report = (args.report or root / DEFAULT_REPORT.relative_to(ROOT)).resolve()
    result = export_body_visual(source, output, report)
    print(json.dumps({key: result[key] for key in (
        "mesh_object_count", "triangle_count_from_polygon_fan_triangulation",
        "unique_material_count", "source_bounds_project_axes_m", "checks", "all_checks_passed")}, indent=2))
    if not result["all_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
