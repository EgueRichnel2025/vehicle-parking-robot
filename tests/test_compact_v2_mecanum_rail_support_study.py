import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_packaging_study_v1.blend"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_rail_support_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_rail_support_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_rail_support_study_v1_validation.json"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_rail_support_study_v1/rail_and_wheel_interface.png"


def build_report():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_hollow_rail_variant_is_separate_and_preserves_original_source():
    data = build_report()
    assert data["status"] == "HOLLOW_RAIL_AND_GUIDE_SLEEVE_VARIANT_BUILT_PENDING_INDEPENDENT_VALIDATION"
    assert data["system"]["hollow_rails"] == 4
    assert data["system"]["guide_sleeves"] == 16
    assert SCENE.is_file() and SOURCE.is_file()
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == data["source_scene_sha256"]
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == data["output_scene_sha256"]


def test_rail_section_and_power_module_cavity_are_explicitly_proxy_sized():
    design = build_report()["design_scenario"]
    assert design["rail_shift_inboard_mm"] == 4.0
    assert design["rail_outer_section_mm"] == [560.0, 40.0, 53.0]
    assert design["rail_wall_mm"] == 3.0
    assert design["rail_cavity_section_mm"] == [34.0, 47.0]
    assert design["axle_bore_diameter_mm"] == 30.0
    assert design["guide_sleeve_od_mm"] == 29.8
    assert design["guide_sleeve_id_mm"] == 22.5
    assert design["shaft_diameter_mm"] == 22.0


def test_reopened_static_rail_meshes_and_all_guide_sleeves_are_validated():
    data = validation_report()
    assert data["status"] == "STATIC_FRAME_PACKAGING_SCREEN_PASSED_DYNAMIC_ARM_INTEGRATION_REMAINS_OPEN"
    assert data["all_checks_passed"] is True
    assert len(data["rail_quality"]) == 4
    assert len(data["guide_sleeve_quality"]) == 16
    for quality in list(data["rail_quality"].values()) + list(data["guide_sleeve_quality"].values()):
        assert quality["closed_manifold"] is True
        assert quality["single_component"] is True
        assert quality["positive_volume"] is True


def test_every_shaft_passage_pin_flange_and_sleeve_is_checked_after_reopen():
    targeted = validation_report()["targeted_interfaces"]
    assert len(targeted["shaft_to_rail"]) == 8
    assert len(targeted["shaft_to_guide_sleeve"]) == 16
    assert len(targeted["guide_sleeve_to_rail"]) == 16
    assert len(targeted["roller_pin_to_rail"]) == 72
    assert len(targeted["side_plate_to_rail"]) == 16
    for key in ("shaft_to_rail", "shaft_to_guide_sleeve", "guide_sleeve_to_rail", "roller_pin_to_rail", "side_plate_to_rail"):
        assert all(item["intersection_mm3"] < 1e-6 for item in targeted[key])
    assert all(item["inside_cavity"] for item in targeted["power_module_to_cavity"])


def test_static_clearance_margins_and_power_modules_pass_the_proxy_screen():
    data = validation_report()
    pins = data["targeted_interfaces"]["roller_pin_to_rail"]
    flanges = data["targeted_interfaces"]["side_plate_to_rail"]
    assert min(item["surface_gap_mm"] for item in pins) >= 0.8
    assert min(item["surface_gap_mm"] for item in flanges) > 1.3
    assert all(item["inside_cavity"] for item in data["targeted_interfaces"]["power_module_to_cavity"])
    assert data["static_pair_audit"]["unintended_interference_count"] == 0
    assert data["static_pair_audit"]["intended_gearbox_engagement_count"] == 8


def test_static_screen_does_not_authorize_bearings_load_or_manufacture():
    data = validation_report()
    assert all(value is False for value in data["authorizations"].values())
    assert "arm proxies are excluded" in " ".join(data["limitations"]).lower()
    assert RENDER.is_file() and RENDER.stat().st_size > 10000
