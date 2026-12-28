#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Integrate the independently studied raised-pivot arm path with the nine-lobe cap candidate."""
from __future__ import annotations

import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
CAP_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_candidate_v1.blend"
ARM_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_lift_arm_path_study_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1.json"
RAISED_COLLECTION = "07 | Raised-pivot arm path and tip-drop carriage candidate"
LEGACY_COLLECTION = "Compact_v2_Animated_Arm_Proxies"
CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"


def main() -> None:
    if not CAP_SCENE.is_file() or not ARM_SCENE.is_file():
        raise FileNotFoundError("Cap candidate or raised-pivot arm study scene missing")
    bpy.ops.wm.open_mainfile(filepath=str(CAP_SCENE))
    scene = bpy.context.scene

    legacy = bpy.data.collections.get(LEGACY_COLLECTION)
    if legacy is None:
        raise RuntimeError(f"Legacy arm collection missing: {LEGACY_COLLECTION}")
    legacy.name = "90 | Original low-pivot arm path | hidden comparison reference"
    for obj in legacy.objects:
        obj.hide_set(True)
        obj.hide_render = True
        obj["integration_role"] = "HIDDEN_LEGACY_LOW_PIVOT_COMPARISON_ONLY"

    with bpy.data.libraries.load(str(ARM_SCENE), link=False) as (data_from, data_to):
        if RAISED_COLLECTION not in data_from.collections:
            raise RuntimeError(f"Raised arm collection not found in source: {RAISED_COLLECTION}")
        data_to.collections = [RAISED_COLLECTION]
    raised_collection = data_to.collections[0]
    if raised_collection is None:
        raise RuntimeError("Raised arm collection failed to load")
    raised_collection.name = "07 | Raised-pivot arm path | imported kinematic proxy"
    scene.collection.children.link(raised_collection)

    raised_meshes = [obj for obj in raised_collection.objects if obj.type == "MESH"]
    raised_datums = [obj for obj in raised_collection.objects if obj.type == "EMPTY"]
    if len(raised_meshes) != 32 or len(raised_datums) != 8:
        raise RuntimeError(f"Expected 32 raised arm meshes and 8 pivot datums, got {len(raised_meshes)} / {len(raised_datums)}")

    arm_actions = 0
    for obj in raised_meshes + raised_datums:
        obj.hide_set(False)
        if obj.type == "MESH":
            obj.hide_render = False
        obj["integration_source"] = str(ARM_SCENE.relative_to(ROOT))
        if obj.animation_data and obj.animation_data.action:
            arm_actions += 1

    caps = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(MONOBLOCK_PREFIX)]
    if len(caps) != 16 or len(monoblocks) != 16:
        raise RuntimeError(f"Expected 16 caps and monoblocks, got {len(caps)} / {len(monoblocks)}")

    scene.frame_start = 1
    scene.frame_end = 181
    scene["study"] = "compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1"
    scene["study_status"] = "RAISED_PIVOT_ARM_PATH_IMPORTED_DYNAMIC_CLEARANCE_VALIDATION_PENDING"
    scene["cap_count"] = len(caps)
    scene["monoblock_count"] = len(monoblocks)
    scene["raised_arm_mesh_count"] = len(raised_meshes)
    scene["raised_pivot_datum_count"] = len(raised_datums)
    scene["legacy_low_pivot_arm_collection_hidden"] = True
    scene["raised_arm_path_source_scene"] = str(ARM_SCENE.relative_to(ROOT))
    scene["raised_arm_path_frame_range"] = [1, 181]
    scene["pivot_lift_stroke_mm"] = 47.0
    scene["structural_release"] = False
    scene["loaded_motion_authorized"] = False
    scene["manufacturing_release_authorized"] = False

    scene.frame_set(1)
    bpy.context.view_layer.update()
    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "audit": "compact_v2_mecanum_nine_lobe_clamp_cap_raised_pivot_arm_integration_candidate_v1",
        "status": "RAISED_PIVOT_ARM_PATH_IMPORTED_VALIDATION_PENDING",
        "source_cap_scene": str(CAP_SCENE.relative_to(ROOT)),
        "source_arm_scene": str(ARM_SCENE.relative_to(ROOT)),
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "counts": {
            "caps": len(caps),
            "monoblocks": len(monoblocks),
            "raised_arm_meshes": len(raised_meshes),
            "raised_pivot_datums": len(raised_datums),
            "legacy_hidden_arm_meshes": sum(1 for obj in legacy.objects if obj.type == "MESH"),
            "raised_animated_meshes_and_datums": arm_actions,
        },
        "arm_path": {
            "source_study": "compact_v2_mecanum_pivot_lift_arm_path_study_v1",
            "frame_range": [1, 181],
            "pivot_lift_stroke_mm": 47.0,
            "motion_sequence": "folded-low / raise-pivot / swing-high / telescope / pad-contact / recover / retract / swing-high / lower",
            "arm_parts_per_corner": ["outer beam", "telescopic slide", "sidewall pad", "tip-drop carriage"],
        },
        "interpretation": [
            "The original low-pivot arm proxies are retained but hidden as comparison references; they are not the active path in this candidate scene.",
            "The raised-pivot arm collection is imported from the later 181-frame kinematic study with its animation actions preserved.",
            "The Mecanum and cap geometry is not modified by this scene integration.",
            "This builder only assembles existing geometry proxies. Dynamic clearance validation must be run after reopening the saved scene.",
            "The pivot-lift mechanism remains abstract and is not a physical guide, actuator, lock or rated support.",
            "No structural, loaded-motion or manufacturing release is authorized.",
        ],
        "authorizations": {
            "pivot_lift_hardware_selected": False,
            "arm_structure_validated": False,
            "cap_fastener_selected": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
