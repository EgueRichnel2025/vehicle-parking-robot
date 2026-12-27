import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "simulation/results"
BUILD_REPORT = RESULTS / "compact_v2_mecanum_external_spider_monoblock_candidate_v1.json"
VALIDATION_REPORT = RESULTS / "compact_v2_mecanum_external_spider_monoblock_candidate_v1_validation.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_builder_report_records_sixteen_fused_monoblocks() -> None:
    report = load(BUILD_REPORT)
    assert report["status"] == "EXTERNAL_SPIDER_MONOBLOCK_TOPOLOGY_AND_PACKAGING_PASS_GEOMETRY_ONLY"
    assert report["counts"] == {
        "monoblocks": 16,
        "original_proxy_components": 304,
        "wheel_assemblies": 8,
        "rollers": 72,
        "replacement_pins": 72,
        "cartridges": 144,
        "axial_standoffs": 144,
    }


def test_builder_report_records_single_closed_component_per_monoblock() -> None:
    topology = load(BUILD_REPORT)["topology"]
    assert topology["all_monoblocks_watertight"] is True
    assert topology["all_monoblocks_single_connected_component"] is True
    assert len(topology["parts"]) == 16
    assert all(part["watertight"] for part in topology["parts"])
    assert all(part["connected_components"] == 1 for part in topology["parts"])
    assert all(part["volume_mm3"] > 0 for part in topology["parts"])


def test_builder_report_preserves_tread_and_axial_margins() -> None:
    geometry = load(BUILD_REPORT)["geometry"]
    assert geometry["maximum_outer_diameter_mm"] < geometry["nominal_tread_envelope_diameter_mm"]
    assert 0.30 < geometry["minimum_radial_clearance_to_tread_envelope_mm"] < 0.34
    assert geometry["maximum_axial_width_mm"] < geometry["axial_packaging_limit_mm"]
    assert 3.0 < geometry["remaining_axial_margin_mm"] < 3.5


def test_builder_report_records_zero_obstacle_intersections() -> None:
    collisions = load(BUILD_REPORT)["collision_screen"]["reinforcement_to_rollers_pins_hubs_cartridges_and_standoffs"]
    assert collisions["surface_intersection_object_pairs"] == 0
    assert collisions["collisions"] == []


def test_independent_reopen_validation_passes_all_sixteen_monoblocks() -> None:
    report = load(VALIDATION_REPORT)
    assert report["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_MONOBLOCK_TOPOLOGY_AND_PACKAGING_GEOMETRY_ONLY"
    assert report["counts"]["monoblocks"] == 16
    assert report["counts"]["leftover_external_spider_proxies"] == 0
    assert len(report["topology"]["parts"]) == 16
    assert all(part["watertight"] for part in report["topology"]["parts"])
    assert all(part["connected_components"] == 1 for part in report["topology"]["parts"])
    assert all(part["boundary_edges"] == 0 for part in report["topology"]["parts"])
    assert all(part["wire_edges"] == 0 for part in report["topology"]["parts"])
    assert all(part["overconnected_edges"] == 0 for part in report["topology"]["parts"])
    assert all(part["signed_volume_mm3"] > 0 for part in report["topology"]["parts"])


def test_independent_reopen_validation_checks_all_sideplate_contact_planes() -> None:
    interfaces = load(VALIDATION_REPORT)["interfaces"]
    assert interfaces["matched_contact_interfaces"] == 16
    assert interfaces["maximum_contact_plane_deviation_mm"] <= interfaces["side_plate_contact_plane_tolerance_mm"]
    assert all(row["contact_plane_deviation_mm"] <= 1e-5 for row in interfaces["contacts"])


def test_independent_reopen_validation_finds_no_obstacle_collisions() -> None:
    collisions = load(VALIDATION_REPORT)["collision_screen"]["monoblock_to_rollers_pins_hubs_cartridges_and_standoffs"]
    assert collisions["surface_intersection_object_pairs"] == 0
    assert collisions["collisions"] == []


def test_independent_reopen_validation_reports_tight_radial_overhang() -> None:
    geometry = load(VALIDATION_REPORT)["geometry"]
    assert geometry["tread_envelope_passes"] is True
    assert geometry["axial_package_passes"] is True
    assert 0.30 < geometry["minimum_radial_clearance_to_tread_envelope_mm"] < 0.34
    assert 0.17 < geometry["maximum_radial_overhang_beyond_sideplate_mm"] < 0.19


def test_monoblock_remains_geometry_only_and_not_released() -> None:
    report = load(VALIDATION_REPORT)
    assert all(value is False for value in report["authorizations"].values())
    assert report["property_failures"] == []
    assert "Pin axial retention" in " ".join(report["engineering_flags"])
