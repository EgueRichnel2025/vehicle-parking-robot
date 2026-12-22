#!/usr/bin/env python3
"""Build a separate Blender scene of measured RHS and saddle pocket profiles only.

Run with Blender: blender -b --python <this-file> -- [--package ...] [--gate ...]
No original V7/V8 assembly scene is opened or modified.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from front_arm_v8_joint_profile_geometry_v1 import (  # noqa: E402
    DEFAULT_GATE,
    DEFAULT_PACKAGE,
    prepare_scene_payload,
)

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_measured_profile_visualization_v1.blend"
REPORT = ROOT / "cad/reports/robot/front_arm_v8_joint_profile_scene_v1.json"
MM = 0.001


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=DEFAULT_PACKAGE)
    parser.add_argument("--gate", type=Path, default=DEFAULT_GATE)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--report", type=Path, default=REPORT)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return parser.parse_args(argv)


def _curve(collection, name, points_yz, x_mm, cyclic, material, transform=None):
    curve = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve.dimensions = "3D"
    spline = curve.splines.new("POLY")
    spline.points.add(len(points_yz) - 1)
    for index, (y_mm, z_mm) in enumerate(points_yz):
        point = Vector((x_mm * MM, y_mm * MM, z_mm * MM))
        if transform is not None:
            point = transform @ point
        spline.points[index].co = (point.x, point.y, point.z, 1.0)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    curve.materials.append(material)
    obj["geometry_scope"] = "measured_section_curve_only_not_a_solid"
    obj["station_x_mm"] = x_mm
    return obj


def main() -> int:
    args = _args()
    try:
        package = json.loads(args.package.read_text(encoding="utf-8"))
        gate = json.loads(args.gate.read_text(encoding="utf-8"))
        payload = prepare_scene_payload(package, gate)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print("PROFILE_SCENE_BLOCKED:", exc)
        return 2

    # Create a fresh, independent scene. No source assembly is opened.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    collection = bpy.data.collections.new("V8_MEASURED_SECTION_PROFILES_REVIEW_ONLY")
    scene.collection.children.link(collection)
    rhs_material = bpy.data.materials.new("Measured RHS outer profile")
    saddle_material = bpy.data.materials.new("Measured saddle pocket boundary")
    rhs_material.diffuse_color = (0.12, 0.42, 0.85, 1.0)
    saddle_material.diffuse_color = (0.9, 0.42, 0.12, 1.0)

    translation = payload["rhs_to_saddle_transform"]["translation_mm"]
    rotation = payload["rhs_to_saddle_transform"]["rotation_deg"]
    transform = Euler((math.radians(rotation["x"]), math.radians(rotation["y"]), math.radians(rotation["z"])), "XYZ").to_matrix().to_4x4()
    transform.translation = Vector((translation["x"] * MM, translation["y"] * MM, translation["z"] * MM))

    objects = []
    for station in payload["station_data"]:
        label = station["station"]
        x_mm = station["x_mm"]
        objects.append(_curve(
            collection, f"RHS_OUTER_PROFILE_{label}", station["rhs_outer_loop_yz_mm"],
            x_mm, True, rhs_material, transform,
        ).name)
        objects.append(_curve(
            collection, f"SADDLE_POCKET_BOUNDARY_{label}", station["saddle_pocket_path_yz_mm"],
            x_mm, False, saddle_material,
        ).name)

    scene["study"] = "front_arm_v8_joint_profile_visualization_v1"
    scene["scope"] = "measured station curves only; no solids, welds, contact or manufacturing geometry"
    scene["source_input_sha256"] = payload["source_input_sha256"]
    scene["reviewer"] = payload["approval"]["name_or_id"]
    scene["manufacturing_release_authorized"] = False

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output))
    report = {
        "schema_version": "1.0",
        "study": "front_arm_v8_joint_profile_scene_v1",
        "status": "profile_visualization_only",
        "scene": str(args.output),
        "source_input_sha256": payload["source_input_sha256"],
        "reviewer": payload["approval"],
        "stations": [item["station"] for item in payload["station_data"]],
        "objects": objects,
        "solid_geometry_created": False,
        "manufacturing_release_authorized": False,
        "limitations": [
            "This scene contains only section curves, not RHS or saddle solids.",
            "No wall inner profile or corner wall thickness is inferred.",
            "No saddle outer envelope or weld geometry is created.",
            "No contact, interference acceptance, structural assessment or manufacturing release is implied.",
        ],
    }
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("SCENE", args.output)
    print("REPORT", args.report)
    print("STATIONS", len(payload["station_data"]))
    print("CURVES", len(objects))
    print("SOLIDS", 0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
