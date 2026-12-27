"""Regression tests for outboard access to the existing Mecanum retention nuts."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_retention_tool_access_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_retention_sites_are_included_in_the_access_screen():
    data = report()
    assert data["counts"]["retention_envelopes"] == 144
    assert data["counts"]["fastener_shank_envelopes"] == 144
    assert data["counts"]["interfaces"] == 16
    assert data["counts"]["retention_envelopes_per_interface"] == 9


def test_socket_envelope_is_large_enough_to_clear_the_existing_hex_nut():
    dims = report()["dimensions"]
    assert dims["existing_nut_circumscribed_diameter_mm"] == 7.0
    assert dims["hypothetical_socket_bore_diameter_mm"] == 7.2
    assert dims["hypothetical_socket_outer_diameter_mm"] == 9.2
    assert abs(dims["hypothetical_socket_radial_wall_mm"] - 1.0) < 1e-9


def test_all_10368_socket_shell_samples_are_recorded():
    data = report()
    assert data["counts"]["socket_shell_ray_samples"] == 10368
    assert data["method"]["rays_per_site"] == 72


def test_every_interface_has_at_least_one_blocked_socket_shell_sample():
    data = report()
    assert data["counts"]["interfaces_with_clear_all_samples"] == 0
    assert data["counts"]["interfaces_with_any_blocked_samples"] == 16
    assert all(not row["all_samples_clear"] for row in data["interfaces"])
    assert all(row["rays"] == 648 and row["hits"] > 0 for row in data["interfaces"])


def test_total_socket_shell_blocked_ray_count_matches_the_audit():
    assert report()["counts"]["socket_shell_ray_hits"] == 6052


def test_closest_blocker_is_within_the_sampled_socket_wall_corridor():
    data = report()
    minimum = min(
        hit["distance_from_nut_face_mm"]
        for row in data["retention_sites"]
        for hit in row["failures"]
        if hit["distance_from_nut_face_mm"] is not None
    )
    assert 2.0 < minimum < 2.2


def test_sideplates_monoblocks_and_rollers_are_identified_as_blockers():
    blockers = {row["object"] for row in report()["blockers"]}
    assert any(name.startswith("MECANUM_SIDE_PLATE |") for name in blockers)
    assert any(name.startswith("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |") for name in blockers)
    assert any(name.startswith("MECANUM_ROLLER |") for name in blockers)


def test_report_preserves_geometry_only_non_authorization():
    assert report()["authorizations"] == {
        "socket_standard_selected": False,
        "retention_hardware_selected": False,
        "fastener_standard_selected": False,
        "thread_defined": False,
        "material_selected": False,
        "preload_defined": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_access_status_does_not_overstate_a_partial_or_blocked_screen():
    data = report()
    assert data["status"] == "OUTBOARD_RETENTION_SOCKET_SHELL_CORRIDORS_BLOCKED_GEOMETRY_ONLY"
    assert data["counts"]["interfaces_with_clear_all_samples"] == 0
