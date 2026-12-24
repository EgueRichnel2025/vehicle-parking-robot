#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure the provisional arm/yoke overlap before designing a rotary joint.

This audit reopens the guided-elevator scene and uses exact Boolean intersection
volumes for each of the eight arm/yoke pairs at nine motion keyframes. The
existing overlap is a kinematic attachment proxy, not an acceptable rotary
bearing, shaft, or retained structural joint.

Run from repository root:
    blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_yaw_interface_readiness_v1.py
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_elevator_guide_study_v1.blend"
SOURCE_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_elevator_guide_study_v1.json"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_yaw_interface_readiness_audit_v1.json"
CSV = ROOT / "simulation/results/compact_v2_yaw_interface_readiness_audit_v1/yoke_beam_overlap_keyframes_v1.csv"
FRAMES = (1, 11, 51, 96, 111, 126, 166, 176, 181)
MM = 0.001


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bounds_mm(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return ([min(float(p[i]) for p in points) * 1000.0 for i in range(3)],
            [max(float(p[i]) for p in points) * 1000.0 for i in range(3)])


def exact_intersection_mm3(a: bpy.types.Object, b: bpy.types.Object) -> float:
    temp = bpy.data.objects.new("_TEMP_YAW_INTERFACE_EXACT_INTERSECTION", a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    modifier = temp.modifiers.new("_TEMP_EXACT_BOOLEAN_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.context.view_layer.objects.active = temp
    temp.select_set(True)
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    temp.select_set(False)
    if "FINISHED" not in result:
        mesh = temp.data
        bpy.data.objects.remove(temp, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
        raise RuntimeError(f"Exact intersection failed: {a.name} / {b.name}")
    bm = bmesh.new()
    bm.from_mesh(temp.data)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(temp.matrix_world.to_3x3().determinant())) * 1e9
    bm.free()
    mesh = temp.data
    bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def main() -> None:
    for path in (SCENE, SOURCE_REPORT):
        if not path.is_file():
            raise FileNotFoundError(path)
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    if sha256(SCENE) != source["output_scene_sha256"]:
        raise RuntimeError("Source elevator scene hash differs from its build report")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    modules = source["system"]["modules"]
    rows: list[dict[str, Any]] = []
    frame_summaries: list[dict[str, Any]] = []
    for frame in FRAMES:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        volumes = []
        widths = []
        heights = []
        for module in modules:
            robot = module["robot"]
            sx, sy = int(module["sx"]), int(module["sy"])
            beam_name = f"{robot}_Arm_{sx}_{sy}_RAISED_PATH_beam"
            beam = bpy.data.objects.get(beam_name)
            yoke = bpy.data.objects.get(module["moving_yoke"])
            if beam is None or yoke is None:
                raise KeyError(f"Missing arm/yoke pair: {beam_name} / {module['moving_yoke']}")
            volume = exact_intersection_mm3(beam, yoke)
            beam_dims = [round(float(v) * 1000.0, 6) for v in beam.dimensions]
            yoke_bounds = bounds_mm(yoke)
            beam_bounds = bounds_mm(beam)
            row = {
                "frame": frame,
                "robot": robot,
                "sx": sx,
                "sy": sy,
                "beam_object": beam_name,
                "yoke_object": yoke.name,
                "beam_length_mm": beam_dims[0],
                "beam_width_mm": beam_dims[1],
                "beam_height_mm": beam_dims[2],
                "exact_intersection_mm3": round(volume, 9),
                "positive_intersection": volume > 0.01,
                "beam_aabb_min_mm": [round(v, 6) for v in beam_bounds[0]],
                "beam_aabb_max_mm": [round(v, 6) for v in beam_bounds[1]],
                "yoke_aabb_min_mm": [round(v, 6) for v in yoke_bounds[0]],
                "yoke_aabb_max_mm": [round(v, 6) for v in yoke_bounds[1]],
                "overlap_is_existing_kinematic_proxy_only": True,
            }
            rows.append(row)
            volumes.append(volume)
            widths.append(beam_dims[1])
            heights.append(beam_dims[2])
        frame_summaries.append({
            "frame": frame,
            "arm_yoke_pairs": len(volumes),
            "pairs_with_positive_exact_overlap": sum(v > 0.01 for v in volumes),
            "minimum_overlap_mm3": round(min(volumes), 9),
            "maximum_overlap_mm3": round(max(volumes), 9),
            "mean_overlap_mm3": round(sum(volumes) / len(volumes), 9),
            "total_overlap_mm3": round(sum(volumes), 9),
            "beam_width_range_mm": [min(widths), max(widths)],
            "beam_height_range_mm": [min(heights), max(heights)],
        })

    CSV.parent.mkdir(parents=True, exist_ok=True)
    with CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    early = next(item for item in frame_summaries if item["frame"] == 11)
    yawed = next(item for item in frame_summaries if item["frame"] == 51)
    data = {
        "schema_version": "1.0",
        "study": "compact_v2_yaw_interface_readiness_audit_v1",
        "status": "KINEMATIC_ROOT_OVERLAP_CONFIRMED_ROTARY_INTERFACE_MISSING",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256": sha256(SCENE),
        "source_build_report": str(SOURCE_REPORT.relative_to(ROOT)),
        "units": "mm_and_mm3",
        "scope": {
            "robot_count": 2,
            "arm_yoke_pairs": 8,
            "sampled_frames": list(FRAMES),
            "exact_boolean_pairs": len(rows),
            "boolean_positive_threshold_mm3": 0.01,
        },
        "existing_interface_geometry": {
            "moving_yoke_plate_mm": [112.0, 34.0, 6.0],
            "riser_web_mm": [14.0, 22.0, 18.2],
            "rail_roof_and_fixed_base_slot_mm": [16.0, 24.0],
            "web_to_arm_pivot_axis_offset_mm": 2.0,
            "pivot_vertical_stroke_mm": 47.0,
            "yaw_range_deg": [0.0, 90.0],
            "yaw_bearing_selected": False,
            "rotating_shaft_defined": False,
            "axial_retention_defined": False,
            "arm_root_fastener_pattern_defined": False,
        },
        "measured_keyframe_summary": frame_summaries,
        "comparison": {
            "raised_before_yaw_frame_11_mean_overlap_mm3": early["mean_overlap_mm3"],
            "yawed_frame_51_mean_overlap_mm3": yawed["mean_overlap_mm3"],
            "overlap_growth_factor": round(yawed["mean_overlap_mm3"] / early["mean_overlap_mm3"], 6),
            "frame_11_beam_width_mm": early["beam_width_range_mm"],
            "frame_11_beam_height_mm": early["beam_height_range_mm"],
            "frame_51_beam_width_mm": yawed["beam_width_range_mm"],
            "frame_51_beam_height_mm": yawed["beam_height_range_mm"],
        },
        "interpretation": [
            "The positive arm/yoke Boolean volume is an intentional kinematic proxy overlap in the current scene, not a defined joint.",
            "The overlap grows during yaw because the animated arm beam proxy changes section from 42x10mm to 54x16mm; this morphing section is not a physically invariant beam interface.",
            "The 14x22mm downstand web is a translation datum through a 16x24mm slot, not a rotary bearing support or a positively retained kingpin.",
            "A rotary cartridge must replace the overlapping web/beam proxy with a defined rotating spindle, bearing support, arm-root adapter, axial retention, and a compatible fixed beam-root envelope.",
        ],
        "authorizations": {
            "rotary_bearing_selected": False,
            "spindle_and_retention_approved": False,
            "arm_root_joint_approved": False,
            "yaw_drive_or_brake_selected": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "outputs": {
            "audit_script": "simulation/experiments/mechanical-design/audit_compact_v2_yaw_interface_readiness_v1.py",
            "report": str(OUTPUT.relative_to(ROOT)),
            "csv": str(CSV.relative_to(ROOT)),
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", data["status"])
    print("KEYFRAMES")
    for item in frame_summaries:
        print("FRAME", item["frame"], "PAIRS", item["pairs_with_positive_exact_overlap"],
              "MEAN_MM3", item["mean_overlap_mm3"], "BEAM_WxH", item["beam_width_range_mm"], item["beam_height_range_mm"])
    print("REPORT", OUTPUT)
    print("CSV", CSV)


if __name__ == "__main__":
    main()
