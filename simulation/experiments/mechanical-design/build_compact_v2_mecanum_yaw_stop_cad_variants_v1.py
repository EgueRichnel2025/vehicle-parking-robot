#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build separate 6x3 mm and 8x4 mm positive yaw-stop CAD variants.

The validated 4x2 mm V1 study remains untouched. Each variant is regenerated
from the independently validated yaw-cartridge source scene using exact
Boolean unions, and its fixed bosses are repositioned to preserve the nominal
0.25 mm tangential end gap. This is geometry comparison only, not a rated stop.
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
VARIANTS = ((6.0, 3.0, "6x3"), (8.0, 4.0, "8x4"))


def load_base_builder():
    spec = importlib.util.spec_from_file_location("compact_v2_positive_yaw_stop_base_builder", BASE_BUILDER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load baseline builder: {BASE_BUILDER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    base = load_base_builder()
    if not base.SOURCE.is_file() or not base.SOURCE_REPORT.is_file() or not BASE_REPORT.is_file():
        raise FileNotFoundError("Validated cartridge source and baseline positive-stop report are required.")
    source_report = json.loads(base.SOURCE_REPORT.read_text(encoding="utf-8"))
    baseline_report = json.loads(BASE_REPORT.read_text(encoding="utf-8"))
    source_hash = base.sha256(base.SOURCE)
    if source_hash != source_report.get("output_scene_sha256"):
        raise RuntimeError("Yaw cartridge source scene hash no longer matches its validation report.")
    cartridge_validation = json.loads((ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1_validation.json").read_text(encoding="utf-8"))
    baseline_validation = json.loads((ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json").read_text(encoding="utf-8"))
    if cartridge_validation.get("all_checks_passed") is not True or baseline_validation.get("all_checks_passed") is not True:
        raise RuntimeError("Both the source cartridge and 4x2 mm baseline must independently validate first.")

    outputs = []
    for width_mm, thickness_mm, tag in VARIANTS:
        base.FLAG_WIDTH_MM = width_mm
        base.FLAG_THICKNESS_MM = thickness_mm
        base.STOP_TANGENTIAL_OFFSET_MM = width_mm / 2.0 + base.STOP_BLOCK_TANGENTIAL_MM / 2.0 + base.END_CLEARANCE_MM
        scene_path = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2" / f"compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_{tag}_study_v1.blend"
        report_path = ROOT / "cad/reports/robot" / f"compact_v2_mecanum_yaw_positive_stops_variant_{tag}_study_v1.json"
        render_path = ROOT / "assets/renders/compact_v2_mecanum_yaw_positive_stops_variants_v1" / f"positive_yaw_stops_{tag}.png"
        base.RENDER = render_path

        bpy.ops.wm.open_mainfile(filepath=str(base.SOURCE))
        scene = bpy.context.scene
        scene.frame_set(1)
        bpy.context.view_layer.update()
        modules = source_report["system"]["modules"]
        if len(modules) != 8:
            raise RuntimeError(f"Expected 8 yaw modules, found {len(modules)}")
        module_records = [base.build_module(module) for module in modules]

        scene["study"] = f"compact_v2_mecanum_yaw_positive_stops_variant_{tag}_study_v1"
        scene["status"] = "POSITIVE_YAW_STOP_CAD_VARIANT_GEOMETRY_STUDY_ONLY_NOT_RELEASED"
        scene["source_scene_sha256"] = source_hash
        scene["positive_yaw_stops_added_to_all_eight_modules"] = True
        scene["yaw_stop_range_scenario_deg"] = base.STOP_RANGE_DEG
        scene["yaw_stop_variant"] = tag
        scene["yaw_stop_flag_width_mm"] = width_mm
        scene["yaw_stop_flag_thickness_mm"] = thickness_mm
        scene["yaw_stop_tangential_offset_mm"] = base.STOP_TANGENTIAL_OFFSET_MM
        scene["yaw_stop_operating_range_selected"] = False
        scene["positive_yaw_stop_load_capacity_verified"] = False
        scene["loaded_motion_authorized"] = False
        scene["vehicle_lifting_authorized"] = False
        scene["manufacturing_release_authorized"] = False

        representative = next(m for m in modules if m["robot"] == "Front" and int(m["sx"]) == -1 and int(m["sy"]) == 1)
        base.render_detail(representative)
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(scene_path))

        records = copy.deepcopy(baseline_report)
        records["study"] = f"compact_v2_mecanum_yaw_positive_stops_variant_{tag}_study_v1"
        records["status"] = "POSITIVE_YAW_STOP_CAD_VARIANT_GEOMETRY_STUDY_BUILT_NOT_RELEASED"
        records["output_scene"] = str(scene_path.relative_to(ROOT))
        records["output_scene_sha256"] = base.sha256(scene_path)
        records["output_render"] = str(render_path.relative_to(ROOT))
        architecture = records["stop_architecture"]
        architecture["flag_width_mm"] = width_mm
        architecture["flag_thickness_mm"] = thickness_mm
        architecture["nominal_tangential_end_clearance_mm"] = base.END_CLEARANCE_MM
        architecture["stop_tangential_offset_formula"] = "flag_width / 2 + fixed_boss_tangential_size / 2 + nominal_end_gap"
        architecture["stop_tangential_offset_mm"] = base.STOP_TANGENTIAL_OFFSET_MM
        architecture["variant_id"] = tag
        architecture["variant_geometry_role"] = "separate analytic/CAD comparison candidate; not selected"
        architecture["module_positions"] = module_records
        records["limitations"] = list(records["limitations"]) + [
            "This scene is a geometry-only width/thickness variant of the 4x2 mm baseline. It has not yet passed its own independent topology, motion, hard-stop engagement or vehicle-proxy clearance validator.",
            "The stop-boss tangential offset is increased with flag width to preserve the nominal 0.25 mm CAD gap; the resulting boss-to-bridge Boolean integration must be independently checked.",
            "The variant is not selected by the torque sensitivity screen and does not imply a material allowable, design torque, impact capacity or safety factor.",
        ]
        records["authorizations"]["variant_selected"] = False
        records["authorizations"]["variant_geometry_independently_validated"] = False
        records["authorizations"]["impact_load_capacity_verified"] = False
        records["authorizations"]["structural_design_approved"] = False
        records["authorizations"]["loaded_motion_authorized"] = False
        records["authorizations"]["vehicle_lifting_authorized"] = False
        records["authorizations"]["manufacturing_release_authorized"] = False
        records["outputs"] = {
            "builder": "simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_cad_variants_v1.py",
            "scene": str(scene_path.relative_to(ROOT)),
            "report": str(report_path.relative_to(ROOT)),
            "render": str(render_path.relative_to(ROOT)),
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        outputs.append({"variant": tag, "flag_width_mm": width_mm, "flag_thickness_mm": thickness_mm,
                        "stop_tangential_offset_mm": base.STOP_TANGENTIAL_OFFSET_MM,
                        "scene": str(scene_path), "scene_sha256": records["output_scene_sha256"],
                        "report": str(report_path), "render": str(render_path)})

    print(json.dumps({"status": "CAD_VARIANTS_BUILT_PENDING_INDEPENDENT_VALIDATION", "variants": outputs}, indent=2))


if __name__ == "__main__":
    main()
