"""Regression tests for projected monoblock/side-plate face overlap."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_sideplate_projected_overlap_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_sixteen_projected_interfaces_are_evaluated():
    data = report()
    assert data["counts"] == {"monoblocks": 16, "side_plates": 16, "paired_interfaces": 16}
    assert len(data["interfaces"]) == 16


def test_contact_planes_are_coincident():
    data = report()
    assert data["summary"]["maximum_contact_plane_deviation_mm"] <= data["plane_tolerance_mm"]


def test_projected_overlap_is_positive_for_every_interface():
    assert all(row["projected_overlap_area_mm2"] > 0 for row in report()["interfaces"])


def test_overlap_never_exceeds_either_projected_face_area():
    for row in report()["interfaces"]:
        assert row["projected_overlap_area_mm2"] <= row["monoblock_planar_area_mm2"] + 1e-6
        assert row["projected_overlap_area_mm2"] <= row["side_plate_planar_area_mm2"] + 1e-6


def test_plate_openings_reduce_overlap_below_monoblock_face_area():
    for row in report()["interfaces"]:
        assert row["projected_overlap_area_mm2"] < row["monoblock_planar_area_mm2"]
        assert row["overlap_fraction_of_monoblock_face"] < 1.0


def test_overlap_is_consistent_across_all_wheel_side_interfaces():
    values = [row["projected_overlap_area_mm2"] for row in report()["interfaces"]]
    assert max(values) - min(values) < 1e-3


def test_triangle_intersection_screen_has_candidates_and_intersections():
    for row in report()["interfaces"]:
        assert row["triangle_bbox_candidate_pairs"] > 0
        assert row["positive_triangle_intersection_pairs"] > 0


def test_authorizations_remain_false():
    assert report()["authorizations"] == {
        "fastener_layout_selected": False,
        "joint_capacity_validated": False,
        "carrier_load_path_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_status_is_geometry_only():
    assert report()["status"] == "PROJECTED_INTERFACE_OVERLAP_PASS_GEOMETRY_ONLY"


def test_each_monoblock_triangle_is_classified_by_plate_backing():
    for row in report()["interfaces"]:
        classified = (
            row["fully_backed_monoblock_triangles"]
            + row["partially_backed_monoblock_triangles"]
            + row["unbacked_monoblock_triangles"]
        )
        assert classified == row["monoblock_triangle_count"]


def test_unbacked_area_matches_face_area_minus_projected_overlap():
    for row in report()["interfaces"]:
        expected = row["monoblock_planar_area_mm2"] - row["projected_overlap_area_mm2"]
        assert abs(row["unbacked_monoblock_area_mm2"] - expected) < 1e-6
        assert row["unbacked_monoblock_area_mm2"] > 0


def test_unbacked_area_centroid_is_reported_in_local_xz():
    for row in report()["interfaces"]:
        centroid = row["unbacked_area_centroid_local_xz_mm"]
        assert centroid["x"] is not None and centroid["z"] is not None
        assert abs(centroid["x"]) < 1.0
        assert abs(centroid["z"]) < 1.0
