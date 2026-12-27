#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently validate the 6x3 mm, 1.5 mm deep-embed yaw-stop scene."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE_VALIDATOR_PATH = ROOT / "simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_positive_stops_study_v1.py"
TAG = "6x3_deep_root_1p5"
WIDTH_MM = 6.0
THICKNESS_MM = 3.0
BLOCK_HEIGHT_MM = 5.5
BLOCK_CENTRE_Z_MM = 1.75
STOP_TANGENTIAL_OFFSET_MM = 7.25
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1.json"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1_validation.json"


def load_validator():
    spec = importlib.util.spec_from_file_location("compact_v2_yaw_deep_root_base_validator", BASE_VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load independent base validator: {BASE_VALIDATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    base = load_validator()
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    arch = build["stop_architecture"]
    if arch["flag_width_mm"] != WIDTH_MM or arch["flag_thickness_mm"] != THICKNESS_MM:
        raise RuntimeError("Deep-root candidate stop-flag section metadata mismatch.")
    if arch["fixed_stop_boss_dimensions_mm"] != [6.0, 8.0, BLOCK_HEIGHT_MM]:
        raise RuntimeError("Deep-root fixed boss geometry metadata mismatch.")
    if arch["stop_block_lower_z_datum_mm"] != -1.0 or arch["nominal_boolean_embed_depth_mm"] != 1.5:
        raise RuntimeError("Deep-root datum/embed metadata mismatch.")

    base.SCENE = SCENE
    base.BUILD = BUILD
    base.OUTPUT = OUTPUT
    base.FLAG_WIDTH_MM = WIDTH_MM
    base.FLAG_THICKNESS_MM = THICKNESS_MM
    base.STOP_BLOCK_HEIGHT_MM = BLOCK_HEIGHT_MM
    base.STOP_BLOCK_CENTRE_Z_MM = BLOCK_CENTRE_Z_MM
    base.STOP_TANGENTIAL_OFFSET_MM = STOP_TANGENTIAL_OFFSET_MM
    base.main()

    result = json.loads(OUTPUT.read_text(encoding="utf-8"))
    result["study"] = "compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1_validation"
    result["deep_root_geometry"] = {
        "flag_section_mm": [WIDTH_MM, THICKNESS_MM],
        "fixed_boss_dimensions_mm": [6.0, 8.0, BLOCK_HEIGHT_MM],
        "boss_lower_contact_datum_mm": -1.0,
        "boss_upper_datum_mm": -1.0 + BLOCK_HEIGHT_MM,
        "vertical_embed_depth_into_bridge_mm": 1.5,
        "baseline_vertical_embed_depth_mm": 0.1,
        "embed_depth_increase_factor": 15.0,
        "stop_contact_face_lower_datum_preserved": True,
        "stop_tangential_offset_mm": STOP_TANGENTIAL_OFFSET_MM,
    }
    result["limitations"] = list(result["limitations"]) + [
        "The 1.5 mm boss/bridge overlap is an exact-Boolean geometry feature only. It is not a physical weld throat, press fit, material bond or capacity rating.",
        "The fixed boss block height increases to 5.5 mm while preserving its lower contact datum; the contact face extends farther into the support bridge than the 4.1 mm baseline.",
        "This validator samples the inherited 181 integer animation frames and AABB proxy envelopes; it does not prove sub-frame continuous clearance, physical tolerances or real structural load capacity.",
    ]
    result["authorizations"]["deep_root_variant_geometry_independently_validated"] = result["all_checks_passed"]
    result["authorizations"]["boss_bridge_joint_structurally_qualified"] = False
    result["authorizations"]["boss_root_capacity_verified"] = False
    result["authorizations"]["structural_design_approved"] = False
    result["authorizations"]["loaded_motion_authorized"] = False
    result["authorizations"]["vehicle_lifting_authorized"] = False
    result["authorizations"]["manufacturing_release_authorized"] = False
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    build["authorizations"]["variant_geometry_independently_validated"] = result["all_checks_passed"]
    build["authorizations"]["boss_bridge_joint_structurally_qualified"] = False
    build["independent_validation_report"] = str(OUTPUT.relative_to(ROOT))
    build["outputs"]["validation_report"] = str(OUTPUT.relative_to(ROOT))
    build["limitations"] = [item for item in build.get("limitations", []) if not item.startswith("The deeper boss must pass its own independent topology")]
    build["limitations"].append("This deep-embed geometry variant passed its independent saved-scene topology, motion, positive-stop engagement and selected proxy-clearance checks; this does not establish boss-root or bridge structural capacity.")
    BUILD.write_text(json.dumps(build, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "all_checks_passed": result["all_checks_passed"],
        "deep_root_geometry": result["deep_root_geometry"],
        "checks": result["checks"],
        "report": str(OUTPUT),
    }, indent=2))
    if not result["all_checks_passed"]:
        raise RuntimeError("Deep-root yaw-stop candidate did not independently validate.")


if __name__ == "__main__":
    main()
