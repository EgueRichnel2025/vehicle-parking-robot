#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Blender-side extraction of TR24x5 nut travel and screw-support geometry."""
from __future__ import annotations

import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "simulation/results/tr24x5_nut_travel_buckling_v1"
OUT.mkdir(parents=True, exist_ok=True)
NUT_NAMES = ("TR24x5 travelling nut block 1", "TR24x5 travelling nut block 2")
CASSETTE_STATIC_NAMES = (
    "TR24x5 screw | smooth axis envelope",
    "TR24x5 screw | bearing block inner",
    "TR24x5 screw | bearing block outer",
    "TR24x5 drive | gearbox envelope",
    "8 degree wedge | full-stroke prism",
)


def world_y_bounds(obj: bpy.types.Object) -> tuple[float, float]:
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    return min(p.y for p in points), max(p.y for p in points)


def object_record(obj: bpy.types.Object) -> dict:
    y_min, y_max = world_y_bounds(obj)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    location = evaluated.matrix_world.translation
    dimensions = evaluated.dimensions
    return {
        "name": obj.name,
        "world_location_mm": [float(v) for v in location],
        "world_dimensions_mm": [float(v) for v in dimensions],
        "world_y_bounds_mm": [float(y_min), float(y_max)],
    }


def extract_cassette() -> None:
    required = (*NUT_NAMES, *CASSETTE_STATIC_NAMES)
    missing = [name for name in required if bpy.data.objects.get(name) is None]
    if missing:
        raise RuntimeError(f"Required objects missing from cassette blend: {missing}")

    scene = bpy.context.scene
    start_frame, full_lift_frame = scene.frame_start, 36
    if start_frame != 1 or scene.frame_end < full_lift_frame:
        raise RuntimeError("Unexpected animation frame range for cassette source scene")
    static = {name: object_record(bpy.data.objects[name]) for name in CASSETTE_STATIC_NAMES}
    frames = []
    for frame in range(start_frame, full_lift_frame + 1):
        scene.frame_set(frame)
        frames.append({
            "frame": frame,
            "nut_blocks": [object_record(bpy.data.objects[name]) for name in NUT_NAMES],
            "wedge": object_record(bpy.data.objects["8 degree wedge | full-stroke prism"]),
        })
    result = {
        "study": "tr24x5_nut_travel_buckling_v1_cassette_extraction",
        "source_blend": "cad/assemblies/vehicle-robot/tr24x5_capture_lift_cassette_v1/tr24x5_capture_lift_cassette_v1.blend",
        "source_scene": scene.name,
        "blender_version": bpy.app.version_string,
        "units": "mm",
        "frame_range_analyzed": [start_frame, full_lift_frame],
        "frame_meaning": "frame 1 = retracted; frame 36 = full 40 mm lift / full wedge travel",
        "static_objects_at_open_frame": static,
        "frame_samples": frames,
        "limitations": [
            "The nut blocks are geometric envelopes; thread engagement length and load sharing between the two blocks are not specified by this scene.",
            "The screw envelope and bearing-block objects in this source scene are older 520 mm packaging proxies; the updated 620 mm shaft and bearing stations are extracted from the later shaft-bearing scene.",
            "No physical screw/nut contact, elastic deflection, manufacturing tolerance or dynamic motion is calculated.",
        ],
    }
    path = OUT / "cassette_scene_geometry.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(path),
        "frames": len(frames),
        "retracted_nut_centres_y_mm": [round(x["world_location_mm"][1], 3) for x in frames[0]["nut_blocks"]],
        "full_lift_nut_centres_y_mm": [round(x["world_location_mm"][1], 3) for x in frames[-1]["nut_blocks"]],
        "legacy_screw_envelope_y_mm": static[CASSETTE_STATIC_NAMES[0]]["world_y_bounds_mm"],
    }, indent=2))


def extract_bearing_detail() -> None:
    root_core = bpy.data.objects.get("Screw 1 | TR24x5 stepped shaft | root core Ø18.5")
    fixed_foot = bpy.data.objects.get("Screw 1 | TR24x5 stepped shaft | 7204 BEGAP DB/O cartridge | common mounting foot")
    floating_foot = bpy.data.objects.get("Screw 1 | TR24x5 stepped shaft | SKF NU 204 ECP floating bearing | mounting foot")
    if not all((root_core, fixed_foot, floating_foot)):
        raise RuntimeError("Required shaft-bearing geometry objects are missing")

    shaft_meta_path = ROOT / "cad/assemblies/vehicle-robot/tr24x5_shaft_bearing_detail_v1/tr24x5_shaft_bearing_detail_v1.json"
    metadata = json.loads(shaft_meta_path.read_text(encoding="utf-8"))
    shaft_meta = metadata["screw_shafts"]
    result = {
        "study": "tr24x5_nut_travel_buckling_v1_bearing_scene_extraction",
        "source_blend": "cad/assemblies/vehicle-robot/tr24x5_shaft_bearing_detail_v1/tr24x5_shaft_bearing_detail_v1.blend",
        "source_metadata": str(shaft_meta_path.relative_to(ROOT)),
        "source_scene": bpy.context.scene.name,
        "blender_version": bpy.app.version_string,
        "units": "mm",
        "shaft_root_core": object_record(root_core),
        "fixed_pair_housing_foot": object_record(fixed_foot),
        "distal_NU204_housing_foot": object_record(floating_foot),
        "threaded_section_y_mm": shaft_meta["threaded_section_y_mm"],
        "bearing_support_centres_y_mm": shaft_meta["bearing_support_centres_y_mm"],
        "root_diameter_mm": shaft_meta["thread_root_diameter_mm_assumed"],
        "lead_mm": shaft_meta["lead_mm"],
        "limitations": [
            "Bearing rings and housing feet are packaging representations; the housing feet do not establish final support stiffness or fits.",
            "Threaded-section endpoints are metadata from the design builder, not a verified thread model or supplier drawing.",
            "The axial compression boundary conditions at the bearing pair and travelling nut are not defined by geometry alone.",
        ],
    }
    path = OUT / "bearing_detail_scene_geometry.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(path),
        "root_core_y_bounds_mm": result["shaft_root_core"]["world_y_bounds_mm"],
        "fixed_pair_foot_y_bounds_mm": result["fixed_pair_housing_foot"]["world_y_bounds_mm"],
        "distal_foot_y_bounds_mm": result["distal_NU204_housing_foot"]["world_y_bounds_mm"],
        "support_centres_y_mm": result["bearing_support_centres_y_mm"],
        "threaded_section_y_mm": result["threaded_section_y_mm"],
    }, indent=2))


def main() -> None:
    if all(bpy.data.objects.get(name) is not None for name in NUT_NAMES):
        extract_cassette()
    else:
        extract_bearing_detail()


if __name__ == "__main__":
    main()
