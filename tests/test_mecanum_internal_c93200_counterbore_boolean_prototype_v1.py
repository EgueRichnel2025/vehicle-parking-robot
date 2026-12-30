import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.json"
BLEND = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.blend"


def data():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_source_scene_is_reconciled_and_unchanged():
    report = data()
    assert report["source_scene_unchanged"] is True
    assert report["source_scene_sha256_before"] == report["source_scene_sha256_after"]
    assert report["source_scene_sha256_before"] == "d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2"
    assert report["authorization"]["source_scene_modified"] is False
    assert report["authorization"]["original_72_roller_assembly_modified"] is False


def test_two_end_cut_parameters_are_the_hypothetical_catalog_envelope():
    params = data()["hypothetical_cut_parameters"]
    assert params["seat_count"] == 2
    assert params["boolean_solver"] == "EXACT"
    assert params["catalog_OD_max_mm"] == 12.076
    assert params["seat_radius_mm"] == 6.038
    assert params["seat_depth_each_end_mm"] == 8.12
    assert params["fit_selected"] is False


def test_resolution_sweep_converges_and_all_final_meshes_are_manifold():
    rows = data()["boolean_resolution_convergence"]
    assert [row["segments"] for row in rows] == [384, 512, 768]
    for row in rows:
        mesh = row["after_both_ends"]
        assert mesh["nonmanifold_edges"] == 0
        assert mesh["connected_components"] == 1
        assert row["volume_removed_mm3"] > 0
    first = rows[0]["volume_removed_mm3"]
    last = rows[-1]["volume_removed_mm3"]
    assert first < last
    assert (last - first) / last < 0.0001


def test_final_candidate_is_closed_single_component_and_has_both_shoulders():
    candidate = data()["final_candidate"]
    mesh = candidate["mesh"]
    assert candidate["candidate_is_single_closed_manifold"] is True
    assert candidate["shoulder_detected_at_both_ends"] is True
    assert (mesh["vertices"], mesh["edges"], mesh["faces"]) == (2447, 4086, 1639)
    assert mesh["nonmanifold_edges"] == 0
    assert mesh["connected_components"] == 1
    for side in ("negative", "positive"):
        shoulder = mesh["shoulder"][side]
        assert shoulder["face_count"] == 2
        assert math.isclose(shoulder["radial_max_mm"], 6.038, abs_tol=1e-6)
        assert 4.04 < shoulder["radial_min_mm"] < 4.05


def test_volume_removal_and_central_web_are_consistent():
    report = data()
    candidate = report["final_candidate"]
    assert math.isclose(candidate["volume_removed_mm3"], 1034.9704234257642, rel_tol=1e-9)
    assert candidate["mesh"]["volume_mm3"] < candidate["source_reference_mesh"]["volume_mm3"]
    remaining = report["source_object_properties"]["roller_axis_length_mm"] - 2 * report["hypothetical_cut_parameters"]["seat_depth_each_end_mm"]
    assert math.isclose(remaining, 9.753245276417486, abs_tol=1e-9)


def test_saved_blend_was_reopened_and_checked():
    verification = data()["saved_blend_reopen_verification"]
    assert BLEND.exists() and BLEND.stat().st_size > 100_000
    assert verification["candidate_mesh"]["nonmanifold_edges"] == 0
    assert verification["candidate_mesh"]["connected_components"] == 1
    assert verification["source_reference_mesh"]["nonmanifold_edges"] == 0
    assert verification["candidate_visible"] is True
    assert verification["source_reference_hidden"] is True
    assert verification["metric_unit_system"] == "METRIC"
    assert verification["length_unit"] == "MILLIMETERS"
    assert verification["candidate_study_only"] is True
    assert verification["fit_selected"] is False
    assert verification["bushing_selected"] is False


def test_prototype_is_not_a_physical_or_manufacturing_release():
    report = data()
    assert report["status"] == "ISOLATED_TWO_END_BOOLEAN_PROTOTYPE_GEOMETRY_ONLY_NOT_RELEASED"
    authorization = report["authorization"]
    for key in (
        "source_scene_modified",
        "original_72_roller_assembly_modified",
        "seat_fit_selected",
        "bushing_selected",
        "mechanical_strength_qualified",
        "manufacturing_release",
        "loaded_motion_release",
    ):
        assert authorization[key] is False
    assert authorization["isolated_blend_created"] is True
    assert authorization["boolean_geometry_created_on_copy_only"] is True
