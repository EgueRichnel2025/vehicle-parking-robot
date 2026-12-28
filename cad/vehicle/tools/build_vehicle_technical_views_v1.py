#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a non-destructive, collection-layered vehicle reference with technical views.

The source Blender file is opened read-only and never saved over. A derived
blend copy is written with independently toggleable body, glazing, trim,
wheels and studio collections, plus orthographic technical cameras/renders.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/vehicle/blender/elantra_se_2025_body_reference_v1.blend"
OUTPUT_BLEND = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_technical_views_v1.blend"
OUTPUT_RENDERS = ROOT / "assets/renders/vehicle_technical_views_v1"
REPORT = ROOT / "cad/reports/vehicle/vehicle_technical_views_v1.json"
WIDTH = 1280
HEIGHT = 800

COLLECTIONS = {
    "BODY_SHELL": "01_BODY_SHELL",
    "GLAZING": "02_GLAZING",
    "WHEELS": "03_WHEELS_AND_TYRES",
    "TRIM": "04_EXTERIOR_TRIM_AND_LIGHTS",
    "STUDIO": "90_STUDIO_LIGHTS_AND_GROUND",
    "CAMERAS": "99_TECHNICAL_CAMERAS",
}

BODY_OBJECTS = {
    "SE2025_Lower_Body_With_Wheel_Arches",
    "SE2025_Greenhouse_Roof_And_Pillars",
    "SE2025_Sculpted_Hood",
    "SE2025_Trunk_Deck",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify(obj: bpy.types.Object) -> str:
    name = obj.name
    if obj.type in {"LIGHT"} or name == "Studio_Ground":
        return "STUDIO"
    if obj.type == "CAMERA":
        return "CAMERAS"
    if name in BODY_OBJECTS:
        return "BODY_SHELL"
    if any(token in name for token in ("Windshield", "_Window", "Mirror_Glass")):
        return "GLAZING"
    if any(token in name for token in ("_Tyre_", "_Alloy_Rim", "_Hub", "_Rim_Spoke_")):
        return "WHEELS"
    if name.startswith("SE2025_"):
        return "TRIM"
    raise ValueError(f"No non-destructive collection rule for source object {name!r} ({obj.type})")


def relink_to_collection(obj: bpy.types.Object, collection: bpy.types.Collection) -> None:
    for old_collection in list(obj.users_collection):
        old_collection.objects.unlink(obj)
    collection.objects.link(obj)


def vehicle_bounds(objects: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    corners = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    if not corners:
        raise RuntimeError("No vehicle geometry was found to frame technical views")
    minimum = Vector((min(v[i] for v in corners) for i in range(3)))
    maximum = Vector((max(v[i] for v in corners) for i in range(3)))
    return minimum, maximum


def create_orthographic_camera(
    collection: bpy.types.Collection,
    name: str,
    position: Vector,
    target: Vector,
    up_hint: Vector,
    ortho_scale: float,
) -> bpy.types.Object:
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = ortho_scale
    data.lens = 50.0
    camera = bpy.data.objects.new(name, data)
    collection.objects.link(camera)
    direction = (target - position).normalized()
    right = direction.cross(up_hint).normalized()
    true_up = right.cross(direction).normalized()
    rotation = Matrix((right, true_up, -direction)).transposed().to_quaternion()
    camera.location = position
    camera.rotation_mode = "QUATERNION"
    camera.rotation_quaternion = rotation
    camera.data.lens = 50.0
    return camera


def main() -> None:
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    source_hash_before = sha256(SOURCE)
    OUTPUT_BLEND.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_RENDERS.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    source_objects = list(bpy.data.objects)
    original_object_names = sorted(obj.name for obj in source_objects)
    source_geometry = [obj for obj in source_objects if obj.type in {"MESH", "CURVE", "SURFACE", "META", "FONT"} and obj.name != "Studio_Ground"]
    bounds_min, bounds_max = vehicle_bounds(source_geometry)
    target = (bounds_min + bounds_max) * 0.5
    dimensions = bounds_max - bounds_min

    new_collections: dict[str, bpy.types.Collection] = {}
    for key, name in COLLECTIONS.items():
        collection = bpy.data.collections.get(name)
        if collection is not None:
            raise RuntimeError(f"The source already contains generated collection {name!r}; refusing ambiguous rebuild")
        collection = bpy.data.collections.new(name)
        scene.collection.children.link(collection)
        collection.hide_viewport = False
        collection.hide_render = False
        new_collections[key] = collection

    grouped_names: dict[str, list[str]] = {key: [] for key in COLLECTIONS}
    for obj in source_objects:
        group = classify(obj)
        relink_to_collection(obj, new_collections[group])
        grouped_names[group].append(obj.name)

    # The derived scene keeps the source's materials/lights and uses a
    # bounded Eevee render profile for repeatable technical preview images.
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 15
    scene.render.film_transparent = False
    scene.render.use_file_extension = True

    camera_collection = new_collections["CAMERAS"]
    half_span = max(dimensions.x, dimensions.y, dimensions.z)
    views = [
        ("top", Vector((target.x, target.y, bounds_max.z + 8.0)), Vector((0, 1, 0)), max(dimensions.x, dimensions.y) * 1.28),
        ("front", Vector((bounds_max.x + 8.0, target.y, target.z)), Vector((0, 0, 1)), max(dimensions.y, dimensions.z) * 1.38),
        ("rear", Vector((bounds_min.x - 8.0, target.y, target.z)), Vector((0, 0, 1)), max(dimensions.y, dimensions.z) * 1.38),
        ("left_side", Vector((target.x, bounds_max.y + 8.0, target.z)), Vector((0, 0, 1)), max(dimensions.x, dimensions.z) * 1.28),
        ("isometric", target + Vector((6.0, -8.0, 5.0)), Vector((0, 0, 1)), half_span * 1.42),
    ]
    camera_records = {}
    render_records = {}
    cameras = {}
    for view_name, position, up_hint, scale in views:
        camera = create_orthographic_camera(
            camera_collection,
            f"TECH_{view_name.upper()}_ORTHO",
            position,
            target,
            up_hint,
            float(scale),
        )
        cameras[view_name] = camera
        camera_records[view_name] = {
            "camera": camera.name,
            "projection": "ORTHOGRAPHIC",
            "ortho_scale_m": float(scale),
            "position_m": [float(value) for value in position],
            "target_m": [float(value) for value in target],
        }
        scene.camera = camera
        output_path = OUTPUT_RENDERS / f"vehicle_{view_name}.png"
        scene.render.filepath = str(output_path)
        bpy.ops.render.render(write_still=True)
        if not output_path.is_file():
            raise RuntimeError(f"Blender did not write expected technical render {output_path}")
        render_records[view_name] = {
            "path": str(output_path.relative_to(ROOT)),
            "sha256": sha256(output_path),
            "width_px": WIDTH,
            "height_px": HEIGHT,
            "size_bytes": output_path.stat().st_size,
        }

    # Open the derived file on its useful overview camera; all content layers
    # are visible and can be hidden independently in the Outliner.
    scene.camera = cameras["isometric"]
    scene.render.filepath = str(OUTPUT_RENDERS / "vehicle_isometric.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))

    source_hash_after = sha256(SOURCE)
    report = {
        "schema_version": 1,
        "status": "DERIVED_COLLECTION_LAYERED_REFERENCE_AND_ORTHOGRAPHIC_TECHNICAL_VIEWS",
        "source_blend": str(SOURCE.relative_to(ROOT)),
        "source_blend_sha256_before": source_hash_before,
        "source_blend_sha256_after": source_hash_after,
        "derived_blend": str(OUTPUT_BLEND.relative_to(ROOT)),
        "derived_blend_sha256": sha256(OUTPUT_BLEND),
        "blender_version": bpy.app.version_string,
        "source_object_count": len(source_objects),
        "vehicle_geometry_bounds_m": {
            "min": [float(value) for value in bounds_min],
            "max": [float(value) for value in bounds_max],
            "dimensions": [float(value) for value in dimensions],
        },
        "collection_layers": {
            key: {
                "name": COLLECTIONS[key],
                "source_object_count": len(grouped_names[key]),
                "object_count": len(new_collections[key].objects),
                "objects": sorted(obj.name for obj in new_collections[key].objects),
                "toggle_method": "Outliner collection eye/monitor and render camera icon",
            }
            for key in COLLECTIONS
        },
        "technical_cameras": camera_records,
        "renders": render_records,
        "checks": {
            "source_blend_unchanged": source_hash_before == source_hash_after,
            "all_source_objects_classified": sum(len(names) for names in grouped_names.values()) == len(source_objects),
            "body_shell_layer_nonempty": bool(grouped_names["BODY_SHELL"]),
            "glazing_layer_nonempty": bool(grouped_names["GLAZING"]),
            "wheel_layer_contains_four_tyre_meshes": sum("_Tyre_" in name for name in grouped_names["WHEELS"]) == 4,
            "five_technical_views_rendered": len(render_records) == 5,
            "derived_blend_saved": OUTPUT_BLEND.is_file(),
        },
        "limitations": [
            "The source is a simplified visual reference model, not OEM body CAD or a validated underbody model.",
            "Hiding collection 01_BODY_SHELL reveals only the separated visual layers present in this source; it does not reveal a complete mechanical chassis or interior.",
            "The technical views are orthographic presentation renders, not dimensioned manufacturing drawings.",
            "The scene is a derivative; the source Blender file and source objects are preserved without direct edits.",
        ],
    }
    report["all_checks_passed"] = all(report["checks"].values())
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "derived_blend": report["derived_blend"],
        "source_object_count": report["source_object_count"],
        "collection_counts": {key: item["object_count"] for key, item in report["collection_layers"].items()},
        "render_views": sorted(render_records),
        "checks": report["checks"],
        "all_checks_passed": report["all_checks_passed"],
        "report": str(REPORT.relative_to(ROOT)),
    }, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
