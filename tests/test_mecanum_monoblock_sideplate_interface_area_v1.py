"""Regression tests for the monoblock/side-plate planar-area census."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_sideplate_interface_area_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_sixteen_monoblock_interfaces_are_paired():
    data = report()
    assert data["counts"] == {
        "monoblocks": 16,
        "side_plates": 16,
        "paired_interfaces": 16,
    }
    assert len(data["interfaces"]) == 16


def test_all_contact_planes_are_coincident():
    data = report()
    assert data["summary"]["maximum_contact_plane_deviation_mm"] <= data["tolerance_mm"]
    assert all(row["contact_plane_deviation_mm"] == 0.0 for row in data["interfaces"])


def test_monoblock_planar_face_area_is_consistent_across_sides():
    data = report()
    summary = data["summary"]
    assert summary["monoblock_planar_face_area_uniform_across_interfaces"]
    assert summary["maximum_monoblock_planar_face_area_mm2"] - summary["minimum_monoblock_planar_face_area_mm2"] <= 1e-3


def test_planar_area_measurements_are_positive():
    data = report()
    assert data["summary"]["minimum_monoblock_planar_face_area_mm2"] > 0
    assert data["summary"]["minimum_side_plate_planar_face_area_mm2"] > 0
    assert all(row["monoblock_planar_face_count"] > 0 for row in data["interfaces"])
    assert all(row["side_plate_planar_face_count"] > 0 for row in data["interfaces"])


def test_report_does_not_misrepresent_planar_area_as_overlap():
    data = report()
    assert "polygon areas" in data["method"]
    assert all("planar_area_ratio_not_overlap" in row for row in data["interfaces"])
    assert any("not Boolean intersections" in item for item in data["interpretation"])


def test_fastener_and_structural_authorizations_remain_false():
    data = report()
    assert data["authorizations"] == {
        "fastener_layout_selected": False,
        "joint_capacity_validated": False,
        "carrier_load_path_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_every_interface_has_matching_side_identity():
    data = report()
    for row in data["interfaces"]:
        assert row["face_side"] in {"LEFT", "RIGHT"}
        assert row["monoblock"].replace("MONOBLOCK", "SIDE_PLATE").split("|")[-1].strip() == row["side_plate"].split("|")[-1].strip()


def test_audit_status_is_geometry_only():
    assert report()["status"] == "INTERFACE_PLANAR_AREA_CENSUS_PASS_GEOMETRY_ONLY"
