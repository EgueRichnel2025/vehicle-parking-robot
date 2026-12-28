#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create an aligned derivative of the detailed Elantra reference Blender scene.

The input blend is read-only. Vehicle mesh objects are rotated 180 degrees
about world Z so named FRONT/LEFT features conform to project +X/+Y axes.
Technical cameras remain fixed in the project's declared world frame.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_technical_views_v1.blend"
DEFAULT_OUTPUT_BLEND = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend"
DEFAULT_REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_coordinate_alignment_v2.json"
DEFAULT_AUDIT = ROOT / "cad/reports/vehicle/vehicle_reference_geometry_coordinate_aligned_v2.json"
DEFAULT_RENDER_DIR = ROOT / "assets/renders/vehicle_technical_views_v2"
VEHICLE_COLLECTIONS = (
    "01_BODY_SHELL", "02_GLAZING", "03_WHEELS_AND_TYRES", "04_EXTERIOR_TRIM_AND_LIGHTS",
)
CAMERA_VIEWS = {
    "front": "TECH_FRONT_ORTHO",
    "rear": "TECH_REAR_ORTHO",
    "left_side": "TECH_LEFT_SIDE_ORTHO",
    "top": "TECH_TOP_ORTHO",
    "isometric": "TECH_ISOMETRIC_ORTHO",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_audit_module():
    audit_path = ROOT / "cad/vehicle/tools/audit_vehicle_reference_geometry_v1.py"
    spec = importlib.util.spec_from_file_location("vehicle_reference_geometry_audit_v1", audit_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load vehicle geometry audit module: {audit_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_aligned_derivative(source: Path, output_blend: Path,
                             report_path: Path, audit_path: Path,
                             render_dir: Path) -> dict:
    if not source.is_file():
        raise FileNotFoundError(source)
    source_hash_before = sha256(source)
    collection_counts = {}
    for collection_name in VEHICLE_COLLECTIONS:
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            raise ValueError(f"missing vehicle collection {collection_name}")
        meshes = [obj for obj in collection.objects if obj.type == "MESH"]
        if not meshes:
            raise ValueError(f"no mesh objects found in {collection_name}")
        collection_counts[collection_name] = len(meshes)

    rotate_z_180 = Matrix.Rotation(3.141592653589793, 4, "Z")
    transformed_objects = []
    for collection_name in VEHICLE_COLLECTIONS:
        collection = bpy.data.collections[collection_name]
        for obj in collection.objects:
            if obj.type != "MESH":
                continue
            if obj.parent is not None:
                raise ValueError(f"unexpected parent on vehicle mesh {obj.name}: {obj.parent.name}")
            obj.matrix_world = rotate_z_180 @ obj.matrix_world
            transformed_objects.append(obj.name)

    # Preserve the technical cameras in the declared +X-front/+Y-left world frame.
    for view_name, camera_name in CAMERA_VIEWS.items():
        camera = bpy.data.objects.get(camera_name)
        if camera is None or camera.type != "CAMERA":
            raise ValueError(f"missing technical camera for {view_name}: {camera_name}")
    bpy.context.scene.camera = bpy.data.objects[CAMERA_VIEWS["isometric"]]

    output_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_blend))
    output_blend_hash = sha256(output_blend)

    audit_module = load_audit_module()
    geometry_audit = audit_module.audit_vehicle_reference(
        ROOT / "cad/vehicle/specifications/vehicle_reference_parameters.json", output_blend
    )
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(geometry_audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    render_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    original_engine = scene.render.engine
    original_resolution = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
    scene.render.engine = original_engine
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    render_records = {}
    for view_name, camera_name in CAMERA_VIEWS.items():
        scene.camera = bpy.data.objects[camera_name]
        render_path = render_dir / f"vehicle_{view_name}.png"
        scene.render.filepath = str(render_path)
        bpy.ops.render.render(write_still=True)
        if not render_path.is_file() or render_path.stat().st_size <= 0:
            raise RuntimeError(f"Blender did not write expected technical view: {render_path}")
        render_records[view_name] = {
            "camera": camera_name,
            "path": str(render_path.resolve().relative_to(ROOT.resolve())),
            "sha256": sha256(render_path),
            "size_bytes": render_path.stat().st_size,
            "width_px": 1280,
            "height_px": 800,
        }

    scene.render.engine = original_engine
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = original_resolution
    scene.camera = bpy.data.objects[CAMERA_VIEWS["isometric"]]
    # Save again with the isometric camera active and the derivative's final scene settings.
    bpy.ops.wm.save_as_mainfile(filepath=str(output_blend))
    output_blend_hash = sha256(output_blend)
    source_hash_after = sha256(source)
    report = {
        "schema_version": 1,
        "status": "DERIVED_REFERENCE_ROTATED_180_DEG_Z_TO_MATCH_PROJECT_MAP_AXES",
        "source_blend": str(source.resolve().relative_to(ROOT.resolve())),
        "source_blend_sha256_before": source_hash_before,
        "source_blend_sha256_after": source_hash_after,
        "source_blend_unchanged": source_hash_before == source_hash_after,
        "output_blend": str(output_blend.resolve().relative_to(ROOT.resolve())),
        "output_blend_sha256": output_blend_hash,
        "blender_version": bpy.app.version_string,
        "coordinate_correction": {
            "operation": "180 degree proper rotation about world +Z",
            "matrix": [[-1.0, 0.0, 0.0, 0.0], [0.0, -1.0, 0.0, 0.0],
                       [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]],
            "reason": "source named FRONT and LEFT groups occupied -X and -Y, contrary to project +X front/+Y left convention",
            "transformed_mesh_objects": len(transformed_objects),
            "collection_mesh_object_counts": collection_counts,
            "technical_cameras_kept_in_project_world_frame": CAMERA_VIEWS,
        },
        "post_alignment_geometry_audit": str(audit_path.resolve().relative_to(ROOT.resolve())),
        "post_alignment_geometry_audit_passed": geometry_audit["all_checks_passed"],
        "post_alignment_measured": geometry_audit["measured"],
        "renders": render_records,
        "limitations": [
            "This operation corrects a coordinate-frame orientation in a derived visual reference; it does not alter or authenticate the underlying vehicle design.",
            "The model remains simplified visual CAD, not complete OEM body/chassis CAD.",
            "A coordinate-aligned vehicle reference does not resolve ROB-02/MOB-01 or prove platform-to-tire fit.",
            "The 2 mm comparisons belong to the geometry audit and are not manufacturing tolerances.",
        ],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(report_path), "output_blend": str(output_blend),
                      "source_unchanged": report["source_blend_unchanged"],
                      "post_alignment_checks": geometry_audit["checks"],
                      "all_geometry_checks_passed": geometry_audit["all_checks_passed"],
                      "render_count": len(render_records)}, indent=2))
    if not report["source_blend_unchanged"] or not geometry_audit["all_checks_passed"]:
        raise SystemExit(2)
    return report


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-blend", type=Path, default=Path(bpy.data.filepath))
    parser.add_argument("--output-blend", type=Path, default=DEFAULT_OUTPUT_BLEND)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--audit-report", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--render-dir", type=Path, default=DEFAULT_RENDER_DIR)
    args = parser.parse_args(argv)
    build_aligned_derivative(args.source_blend, args.output_blend, args.report,
                             args.audit_report, args.render_dir)

if __name__ == "__main__":
    main()
