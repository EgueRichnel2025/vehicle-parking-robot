#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an isolated V8 saddle scenario with matching geometric weld-relief pockets.

The baseline V8 scene is not modified. The saddle candidate is cut by exact
Boolean differences using the two assumed C-weld solids. This removes the
previous saddle/weld volumetric intrusion in the geometry scenario; it does not
select a weld, prove physical fusion, or authorize FEA/fabrication/lifting.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from build_front_arm_v8_joint_assembly_v1 import (  # noqa: E402
    create_mesh,
    material,
    mesh_stats,
    rhs_shell,
    saddle_solid,
)
from front_arm_v8_rounded_joint_geometry_v1 import build_variant  # noqa: E402
from front_arm_v8_c_weld_sweep_v1 import build_swept_bead  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
COMPACT_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
BASELINE_BLEND = COMPACT_DIR / "front_arm_v8_joint_assembly_v1.blend"
OUTPUT_BLEND = COMPACT_DIR / "front_arm_v8_joint_assembly_fusion_relief_v1.blend"
OUTPUT_REPORT = ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1.json"
OUTPUT_RENDER = ROOT / "assets/renders/front_arm_v8_joint_assembly_fusion_relief_v1/joint_assembly_fusion_relief.png"
MM = 0.001


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius-mm", type=float, default=4.5)
    parser.add_argument("--gap-mm", type=float, default=0.0)
    parser.add_argument("--junction-radius-mm", type=float, default=2.0)
    parser.add_argument("--leg-mm", type=float, default=3.0)
    parser.add_argument("--runout-mm", type=float, default=3.0)
    parser.add_argument("--skip-render", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return parser.parse_args(argv)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def boolean_difference(target: bpy.types.Object, cutter: bpy.types.Object, name: str) -> None:
    modifier = target.modifiers.new(name=name, type="BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    target.select_set(False)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean difference did not finish: {name}")


def setup_render(scene: bpy.types.Scene, render_path: Path) -> None:
    target = (0.014, 0.0, 0.023)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = False
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (0.035, 0.045, 0.06)
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(render_path)
    bpy.ops.object.camera_add(location=(0.15, -0.18, 0.13))
    camera = bpy.context.object
    camera.name = "CAMERA_FUSION_RELIEF_ASSEMBLY"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.19
    camera.rotation_euler = (
        __import__("mathutils").Vector(target) - camera.location
    ).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    for name, location, energy, size in (
        ("KEY", (0.03, -0.12, 0.16), 850, 0.14),
        ("FILL", (-0.12, 0.10, 0.08), 550, 0.12),
        ("RIM", (0.10, 0.16, 0.12), 700, 0.10),
    ):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = "LIGHT_" + name
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        light.rotation_euler = (
            __import__("mathutils").Vector(target) - light.location
        ).to_track_quat("-Z", "Y").to_euler()


def main() -> None:
    args = parse_args()
    if not BASELINE_BLEND.is_file():
        raise FileNotFoundError(BASELINE_BLEND)
    variant = build_variant(
        outer_radius_mm=args.radius_mm,
        interface_gap_mm=args.gap_mm,
        weld_leg_mm=args.leg_mm,
        termination_runout_mm=args.runout_mm,
    )
    for path in (OUTPUT_BLEND, OUTPUT_REPORT, OUTPUT_RENDER):
        path.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for group in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(group):
            if block.users == 0:
                group.remove(block)

    collection = bpy.data.collections.new("V8_JOINT_ASSEMBLY_MATCHED_WELD_RELIEF_SCENARIO")
    bpy.context.scene.collection.children.link(collection)
    rhs_material = material("RHS proxy | steel", (0.22, 0.34, 0.46, 1), 0.65)
    saddle_material = material("Saddle proxy | machined steel", (0.57, 0.63, 0.68, 1), 0.72)
    weld_left_material = material("Weld proxy | left", (0.92, 0.30, 0.08, 1), 0.32)
    weld_right_material = material("Weld proxy | right", (0.10, 0.43, 0.78, 1), 0.32)

    rhs = rhs_shell(variant, collection, rhs_material)
    saddle = saddle_solid(variant, collection, saddle_material)
    saddle.name = "SADDLE_U_R12_MATCHED_FUSION_RELIEF_SCENARIO"
    baseline_saddle_stats = mesh_stats(saddle)
    weld_objects: list[bpy.types.Object] = []
    for side, weld_material in (("LEFT", weld_left_material), ("RIGHT", weld_right_material)):
        bead = build_swept_bead(
            side=side,
            junction_radius_mm=args.junction_radius_mm,
            weld_leg_mm=args.leg_mm,
            runout_mm=args.runout_mm,
            max_station_spacing_mm=0.35,
        )
        weld = create_mesh(
            f"WELD_{side}_CONTINUOUS_C",
            bead["vertices_mm"],
            bead["faces"],
            collection,
            weld_material,
            {
                "component": "continuous_C_weld_solid_proxy",
                "junction_radius_mm_scenario": args.junction_radius_mm,
                "leg_mm_assumed_not_selected": args.leg_mm,
                "runout_mm_scenario": args.runout_mm,
                "physical_component": False,
                "manufacturing_release": False,
            },
        )
        weld_objects.append(weld)

    # Remove exactly the bead volume from the saddle proxy. The separate bead
    # bodies are retained as explicit geometry, so independent intersection
    # checks can verify the complementary interface after saving/reopening.
    for index, weld in enumerate(weld_objects, start=1):
        boolean_difference(saddle, weld, f"MATCHED_WELD_RELIEF_{index}")

    saddle["component"] = "machined_U_saddle_with_matching_weld_relief_scenario"
    saddle["weld_relief_method"] = "EXACT_BOOLEAN_DIFFERENCE_USING_MATCHING_C_WELD_PROXY"
    saddle["weld_relief_is_physical_specification"] = False
    saddle["weld_relief_authorizes_fusion"] = False
    saddle["measured"] = False

    final_saddle_stats = mesh_stats(saddle)
    initial_volume = abs(float(baseline_saddle_stats["signed_volume_mm3"]))
    final_volume = abs(float(final_saddle_stats["signed_volume_mm3"]))
    removed_volume = initial_volume - final_volume
    scene = bpy.context.scene
    scene["study"] = "front_arm_v8_joint_assembly_fusion_relief_v1"
    scene["status"] = "GEOMETRIC_RELIEF_SCENARIO_ONLY_NOT_A_WELD_OR_FABRICATION_RELEASE"
    scene["physical_measurement"] = False
    scene["structural_validation"] = False
    scene["weld_size_selected"] = False
    scene["fea_authorized"] = False
    scene["manufacturing_release_authorized"] = False
    scene["vehicle_lifting_authorized"] = False
    setup_render(scene, OUTPUT_RENDER)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))
    if not args.skip_render:
        bpy.ops.render.render(write_still=True)

    report = {
        "title": "Front arm V8 — matched saddle relief for separate C-weld scenario solids",
        "status": "GEOMETRIC_RELIEF_SCENARIO_CREATED_PENDING_INDEPENDENT_REOPEN_VALIDATION",
        "baseline_scene": str(BASELINE_BLEND.relative_to(ROOT)),
        "baseline_scene_sha256": file_sha256(BASELINE_BLEND),
        "output_scene": str(OUTPUT_BLEND.relative_to(ROOT)),
        "output_scene_sha256": file_sha256(OUTPUT_BLEND),
        "output_render": str(OUTPUT_RENDER.relative_to(ROOT)),
        "scenario": {
            "rhs_outer_width_mm": 76.0,
            "rhs_outer_height_mm": 88.0,
            "rhs_wall_mm": 4.5,
            "rhs_outer_corner_radius_mm": args.radius_mm,
            "saddle_plate_mm": 12.0,
            "interface_gap_mm": args.gap_mm,
            "saddle_x_mm": [3.0, 25.0],
            "weld_leg_mm_assumed_not_selected": args.leg_mm,
            "junction_radius_mm_scenario": args.junction_radius_mm,
            "runout_mm_scenario": args.runout_mm,
        },
        "relief_operation": {
            "method": "Two sequential Blender Exact Boolean DIFFERENCE operations, one for each assumed bead solid.",
            "target_component": saddle.name,
            "cutter_components": [obj.name for obj in weld_objects],
            "baseline_saddle_volume_mm3": initial_volume,
            "relieved_saddle_volume_mm3": final_volume,
            "removed_saddle_volume_mm3": removed_volume,
            "removed_volume_per_side_mm3": removed_volume / 2.0,
            "expected_effect": "Remove the exact volume occupied by each bead proxy so separate saddle and bead solids no longer volumetrically overlap.",
        },
        "mesh_statistics": {
            "baseline_saddle": baseline_saddle_stats,
            "relieved_saddle": final_saddle_stats,
            "welds": {obj.name: mesh_stats(obj) for obj in weld_objects},
            "rhs": mesh_stats(rhs),
        },
        "scope": {
            "physical_measurement": False,
            "weld_size_selected": False,
            "weld_profile_qualified": False,
            "fit_acceptance": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_authorized": False,
        },
        "limitations": [
            "The relief is a Boolean packaging/fusion-zone geometry scenario, not an approved weld preparation or machining drawing.",
            "The assumed 3 mm equal-leg bead, run-out, junction radius, RHS section and saddle thickness are not selected or physically measured.",
            "Exact geometric complementarity does not establish weld penetration, metallurgy, WPS/PQR, inspection, strength, fatigue or distortion.",
            "The RHS/saddle nominal zero-gap interface still requires a real fit/tolerance and conforming interface formulation.",
            "No V5 host compatibility, vehicle load path, FEA, manufacturing or vehicle lifting is authorized.",
        ],
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output_scene": str(OUTPUT_BLEND),
        "report": str(OUTPUT_REPORT),
        "baseline_saddle_volume_mm3": initial_volume,
        "relieved_saddle_volume_mm3": final_volume,
        "removed_volume_mm3": removed_volume,
        "relieved_saddle_mesh": final_saddle_stats,
    }, indent=2))


if __name__ == "__main__":
    main()
