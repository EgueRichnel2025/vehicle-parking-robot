"""Regression tests for the blocked vehicle-global Mecanum pin clearance gate."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_global_pin_base_clearance_v1.json"
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend"
SEAT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_coaxial_retainer_seat_carrier_screen_v1.json"
REJECTED_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_coaxial_retainer_seat_carrier_rejected_diagnostic_v1.blend"
BASES = {
    "Front_Compact_v2_Base_00", "Front_Compact_v2_Base_03",
    "Rear_Compact_v2_Base_00", "Rear_Compact_v2_Base_03",
}


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def test_report_identity_and_source_scene_preservation() -> None:
    data = load_report()
    assert data["audit"] == "compact_v2_mecanum_global_pin_base_clearance_v1"
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_sha256_before"] == data["source_scene_sha256_after"]
    assert data["source_scene_sha256_before"] == file_sha256(SOURCE_SCENE)
    assert len(data["pin_report_sha256"]) == 64
    assert len(data["seat_report_sha256"]) == 64


def test_four_base_proxy_meshes_are_not_closed_solids() -> None:
    data = load_report()["base_proxy_topology"]
    assert len(data["records"]) == 4
    assert data["all_base_meshes_closed_manifold"] is False
    for item in data["records"]:
        topology = item["topology"]
        assert item["object"] in BASES
        assert topology["vertices"] == 24
        assert topology["edges"] == 30
        assert topology["faces"] == 12
        assert topology["connected_components"] == 6
        assert topology["nonmanifold_edges"] == 24
        assert topology["boundary_edges"] == 24
        assert topology["closed_manifold"] is False


def test_all_72_through_pins_were_screened_vehicle_globally() -> None:
    data = load_report()["through_pin_vehicle_global_surface_screen"]
    assert data["shafts_total"] == 72
    assert data["shafts_with_surface_overlaps"] == 32
    assert data["total_triangle_pair_hits"] == 3928
    assert len(data["records"]) == 72
    for item in data["records"]:
        assert all(overlap["object"] in BASES for overlap in item["surface_overlaps"])
    assert set(data["obstacle_pair_totals"]) == BASES
    assert sum(data["obstacle_pair_totals"].values()) == 3928


def test_exact_boolean_outputs_are_diagnostic_only() -> None:
    data = load_report()["through_pin_base_exact_boolean_diagnostics"]
    assert data["positive_exact_outputs"] == 32
    assert data["empty_or_near_zero_outputs"] == 40
    assert data["errors"] == 0
    assert data["authoritative_solid_interference_proof"] is False
    assert len(data["records"]) == 72
    assert all(item["result"]["authoritative_solid_interference_proof"] is False for item in data["records"])


def test_coaxial_seat_candidate_is_rejected_by_global_base_surface_overlaps() -> None:
    data = load_report()["coaxial_retainer_seat_screen"]
    assert data["seat_pads_total"] == 144
    assert data["seat_pads_with_surface_overlaps"] == 40
    assert data["total_triangle_pair_hits"] == 4164
    assert data["seat_to_seat_overlap_count"] == 0
    assert data["all_overlapping_obstacles_are_base_proxies"] is True
    assert set(data["obstacle_pair_totals"]) == BASES
    assert data["carrier_topology"]["carrier_count"] == 16
    assert data["carrier_topology"]["carriers_single_closed_manifold"] == 16
    assert data["carrier_topology"]["carriers_with_nonmanifold_edges"] == 0
    assert data["carrier_topology"]["carriers_with_boundary_edges"] == 0


def test_no_retainer_or_structural_release_is_authorized() -> None:
    data = load_report()
    assert data["decision"]["vehicle_global_pin_clearance_proven"] is False
    assert data["decision"]["coaxial_retainer_seat_candidate_accepted"] is False
    assert data["decision"]["coaxial_retainer_seat_candidate_rejected"] is True
    assert data["decision"]["retainer_standard_selected"] is False
    assert all(value is False for value in data["authorizations"].values())
    assert "BLOCKED" in " ".join(data["limitations"])


def test_source_and_rejected_diagnostic_assets_exist() -> None:
    assert SOURCE_SCENE.exists()
    assert SEAT_REPORT.exists()
    assert REJECTED_SCENE.exists()


@pytest.mark.parametrize("task_id", ["ROB-02", "MOB-01"])
def test_mechanical_and_mobility_gates_remain_blocked(task_id: str) -> None:
    register = ROOT / "docs/project/project-task-register-v1.csv"
    text = register.read_text(encoding="utf-8-sig")
    matching = [line for line in text.splitlines() if line.startswith(task_id + ",")]
    assert len(matching) == 1
    assert matching[0].split(",", 4)[3] == "BLOCKED"
