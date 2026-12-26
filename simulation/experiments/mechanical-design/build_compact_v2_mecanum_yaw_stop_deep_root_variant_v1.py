#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate 6x3 mm yaw-stop candidate with a 1.5 mm bridge embed.

The bridge and stop datum are preserved. Each fixed boss keeps its lower Z
contact datum while its height grows from 4.1 to 5.5 mm, increasing geometric
penetration into the bridge underside from 0.1 to 1.5 mm. This is an integral
geometry study, not a physical joint or structural rating.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
BASE_BUILDER_PATH = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_positive_stops_study_v1.py"
BASE_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json"
WIDTH_MM = 6.0
THICKNESS_MM = 3.0
RADIAL_MM = 6.0
TANGENTIAL_MM = 8.0
ROOT_EMBED_DEPTH_MM = 1.5
BLOCK_HEIGHT_MM = 4.0 + ROOT_EMBED_DEPTH_MM
BLOCK_CENTRE_Z_MM = -1.0 + BLOCK_HEIGHT_MM / 2.0
VARIANT = "6x3-deep-root-1p5"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_study_v1.blend"
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1.json"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_yaw_positive_stops_variants_v1/positive_yaw_stops_6x3_deep_root_1p5.png"


def load_base_builder():
    spec = importlib.util.spec_from_file_location("compact_v2_yaw_deep_root_base_builder", BASE_BUILDER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load baseline builder: {BASE_BUILDER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    base = load_base_builder()
    if not base.SOURCE.is_file() or not base.SOURCE_REPORT.is_file() or not BASE_REPORT.is_file():
        raise FileNotFoundError("Validated two-row yaw cartridge source and baseline stop reports are required.")
    source_report = json.loads(base.SOURCE_REPORT.read_text(encoding="utf-8"))
    baseline = json.loads(BASE_REPORT.read_text(encoding="utf-8"))
    source_hash = base.sha256(base.SOURCE)
    if source_hash != source_report.get("output_scene_sha256"):
        raise RuntimeError("Yaw cartridge source hash no longer matches its report.")
    if not json.loads((ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1_validation.json").read_text()).get("all_checks_passed"):
        raise RuntimeError("The yaw cartridge source must independently validate first.")

    base.FLAG_WIDTH_MM = WIDTH_MM
    base.FLAG_THICKNESS_MM = THICKNESS_MM
    base.STOP_TANGENTIAL_OFFSET_MM = WIDTH_MM / 2.0 + TANGENTIAL_MM / 2.0 + base.END_CLEARANCE_MM
    base.STOP_BLOCK_HEIGHT_MM = BLOCK_HEIGHT_MM
    base.STOP_BLOCK_CENTRE_Z_MM = BLOCK_CENTRE_Z_MM
    base.RENDER = RENDER

    bpy.ops.wm.open_mainfile(filepath=str(base.SOURCE))
    scene = bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    modules = source_report["system"]["modules"]
    if len(modules) != 8:
        raise RuntimeError(f"Expected 8 yaw modules, found {len(modules)}")
    module_records = [base.build_module(module) for module in modules]
    for module, record in zip(modules, module_records, strict=True):
        bridge = bpy.data.objects[module["bridge"]]
        bridge["stop_boss_union_overlap_mm"] = ROOT_EMBED_DEPTH_MM
        record["stop_boss_union_overlap_mm"] = ROOT_EMBED_DEPTH_MM
        record["stop_boss_exposed_height_below_bridge_mm"] = 4.0

    scene["study"] = "compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1"
    scene["status"] = "POSITIVE_YAW_STOP_DEEP_ROOT_GEOMETRY_STUDY_ONLY_NOT_RELEASED"
    scene["source_scene_sha256"] = source_hash
    scene["positive_yaw_stops_added_to_all_eight_modules"] = True
    scene["yaw_stop_variant"] = VARIANT
    scene["yaw_stop_flag_width_mm"] = WIDTH_MM
    scene["yaw_stop_flag_thickness_mm"] = THICKNESS_MM
    scene["stop_boss_root_embed_depth_mm"] = ROOT_EMBED_DEPTH_MM
    scene["stop_boss_height_mm"] = BLOCK_HEIGHT_MM
    scene["stop_boss_lower_contact_datum_mm"] = -1.0
    scene["stop_boss_centre_z_mm"] = BLOCK_CENTRE_Z_MM
    scene["stop_boss_union_embed_depth_mm"] = ROOT_EMBED_DEPTH_MM
    scene["stop_boss_exposed_height_below_bridge_mm"] = 4.0
    scene["yaw_stop_tangential_offset_mm"] = base.STOP_TANGENTIAL_OFFSET_MM
    scene["yaw_stop_operating_range_selected"] = False
    scene["positive_yaw_stop_load_capacity_verified"] = False
    scene["physical_boss_bridge_joint_defined"] = False
    scene["loaded_motion_authorized"] = False
    scene["vehicle_lifting_authorized"] = False
    scene["manufacturing_release_authorized"] = False

    representative = next(m for m in modules if m["robot"] == "Front" and int(m["sx"]) == -1 and int(m["sy"]) == 1)
    base.render_detail(representative)
    SCENE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE))

    records = copy.deepcopy(baseline)
    records["study"] = "compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1"
    records["status"] = "POSITIVE_YAW_STOP_DEEP_ROOT_GEOMETRY_STUDY_BUILT_PENDING_INDEPENDENT_VALIDATION"
    records["output_scene"] = str(SCENE.relative_to(ROOT))
    records["output_scene_sha256"] = base.sha256(SCENE)
    records["output_render"] = str(RENDER.relative_to(ROOT))
    arch = records["stop_architecture"]
    arch["flag_width_mm"] = WIDTH_MM
    arch["flag_thickness_mm"] = THICKNESS_MM
    arch["fixed_stop_boss_dimensions_mm"] = [RADIAL_MM, TANGENTIAL_MM, BLOCK_HEIGHT_MM]
    arch["nominal_tangential_end_clearance_mm"] = base.END_CLEARANCE_MM
    arch["stop_tangential_offset_formula"] = "flag_width / 2 + fixed_boss_tangential_size / 2 + nominal_end_gap"
    arch["stop_tangential_offset_mm"] = base.STOP_TANGENTIAL_OFFSET_MM
    arch["variant_id"] = VARIANT
    arch["variant_geometry_role"] = "6x3 dog with 1.5 mm geometric bridge embed; comparison only, not selected"
    arch["stop_block_lower_z_datum_mm"] = -1.0
    arch["stop_block_centre_z_mm"] = BLOCK_CENTRE_Z_MM
    arch["stop_block_height_mm"] = BLOCK_HEIGHT_MM
    arch["nominal_boolean_embed_depth_mm"] = ROOT_EMBED_DEPTH_MM
    arch["stop_feature_vertical_overlap_into_bridge_mm"] = ROOT_EMBED_DEPTH_MM
    arch["stop_boss_embed_depth_into_bridge_mm"] = ROOT_EMBED_DEPTH_MM
    arch["stop_block_lower_z_datum_mm"] = -1.0
    arch["stop_block_centre_z_mm"] = BLOCK_CENTRE_Z_MM
    arch["stop_block_upper_z_datum_mm"] = -1.0 + BLOCK_HEIGHT_MM
    arch["boss_exposed_height_below_bridge_mm"] = 4.0
    arch["module_positions"] = module_records
    records["limitations"] = list(records["limitations"]) + [
        "This is a separate geometry study of the 6x3 dog with a 1.5 mm vertical penetration into the support bridge; no physical attachment process or structural material is defined.",
        "The boss lower contact datum remains at -1.0 mm. The boss height grows to 5.5 mm, so the stop face extends higher into the bridge than the 4.1 mm baseline boss.",
        "The 1.5 mm penetration is geometric Boolean overlap, not a weld throat, press fit, adhesive bond or qualified root ligament.",
        "The deeper boss must pass its own independent topology, sweep, overtravel, drive/underbody proxy clearance and exact Boolean overlap checks before it is treated as a valid packaging candidate.",
        "This geometry change does not change the assumed impact energy or input peak torque. No material allowable, stress concentration factor, boss-root structural capacity or fatigue rating is calculated.",
    ]
    records["authorizations"]["variant_selected"] = False
    records["authorizations"]["variant_geometry_independently_validated"] = False
    records["authorizations"]["impact_load_capacity_verified"] = False
    records["authorizations"]["physical_boss_bridge_joint_defined"] = False
    records["authorizations"]["structural_design_approved"] = False
    records["authorizations"]["loaded_motion_authorized"] = False
    records["authorizations"]["vehicle_lifting_authorized"] = False
    records["authorizations"]["manufacturing_release_authorized"] = False
    records["outputs"] = {
        "builder": "simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_deep_root_variant_v1.py",
        "scene": str(SCENE.relative_to(ROOT)),
        "report": str(REPORT.relative_to(ROOT)),
        "render": str(RENDER.relative_to(ROOT)),
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": records["status"], "modules": len(module_records), "fixed_stop_bosses": 16,
        "flag_section_mm": [WIDTH_MM, THICKNESS_MM], "boss_dimensions_mm": [RADIAL_MM, TANGENTIAL_MM, BLOCK_HEIGHT_MM],
        "boss_lower_datum_mm": -1.0, "boss_upper_datum_mm": -1.0 + BLOCK_HEIGHT_MM,
        "embed_depth_mm": ROOT_EMBED_DEPTH_MM, "scene": str(SCENE), "scene_sha256": records["output_scene_sha256"],
        "report": str(REPORT), "render": str(RENDER),
    }, indent=2))


if __name__ == "__main__":
    main()
