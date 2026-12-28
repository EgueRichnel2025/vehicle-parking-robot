import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "simulation/results"


def load_report(name: str) -> dict:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def test_builder_report_accounts_for_all_eight_wheels_and_144_positions() -> None:
    report = load_report("compact_v2_mecanum_inboard_cartridge_envelope_v1.json")
    assert report["assembly_counts"] == {
        "wheel_assemblies": 8,
        "rollers": 72,
        "cartridge_envelopes": 144,
        "existing_mecanum_mesh_components": 168,
    }


def test_builder_report_records_no_existing_component_surface_intersections() -> None:
    report = load_report("compact_v2_mecanum_inboard_cartridge_envelope_v1.json")
    screen = report["collision_screen"]
    assert screen["aabb_candidate_pairs"] > 0
    assert screen["exact_surface_intersection_pairs"] == 0
    assert screen["collision_object_pairs"] == 0
    assert screen["collisions"] == []


def test_builder_report_preserves_carrier_and_bearing_limitations() -> None:
    report = load_report("compact_v2_mecanum_inboard_cartridge_envelope_v1.json")
    geometry = report["geometry"]
    assert geometry["total_cartridge_positions"] == 144
    assert geometry["bearing_selected"] is False
    assert geometry["carrier_load_path_validated"] is False
    assert report["authorizations"]["structural_release"] is False
    assert report["authorizations"]["manufacturing_release_authorized"] is False


def test_independent_reopen_validation_covers_all_unique_positions() -> None:
    report = load_report("compact_v2_mecanum_inboard_cartridge_envelope_v1_validation.json")
    assert report["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_ENVELOPE_ONLY"
    assert report["coverage"]["expected_positions"] == 144
    assert report["coverage"]["actual_unique_positions"] == 144
    assert report["coverage"]["all_robot_wheel_roller_side_combinations_present"] is True
    assert report["property_failures"] == []


def test_independent_reopen_validation_finds_no_assembly_or_cartridge_collisions() -> None:
    report = load_report("compact_v2_mecanum_inboard_cartridge_envelope_v1_validation.json")
    assert report["assembly_collision_screen"]["surface_intersection_object_pairs"] == 0
    assert report["cartridge_to_cartridge_collision_screen"]["surface_intersection_object_pairs"] == 0


def test_independent_reopen_validation_never_authorizes_a_spider_or_bearing() -> None:
    report = load_report("compact_v2_mecanum_inboard_cartridge_envelope_v1_validation.json")
    release = report["release_checks"]
    assert release["bearing_selected"] is False
    assert release["carrier_load_path_validated"] is False
    assert release["loaded_motion_authorized"] is False
    assert release["structural_release"] is False
    assert release["manufacturing_release_authorized"] is False
