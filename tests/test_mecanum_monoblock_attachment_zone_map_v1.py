"""Tests for the geometric attachment-zone map of the fused Mecanum monoblocks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_map_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def scenario(interface, diameter, margin):
    return next(
        row for row in interface["scenarios"]
        if row["illustrative_clearance_diameter_mm"] == diameter
        and row["minimum_planar_edge_margin_mm"] == margin
    )


def test_all_monoblock_plate_pairs_and_internal_obstacles_are_counted():
    data = report()
    assert data["counts"] == {
        "monoblocks": 16,
        "side_plates": 16,
        "paired_interfaces": 16,
        "inboard_standoffs": 144,
    }
    for interface in data["interfaces"]:
        assert interface["full_internal_obstacle_counts"] == {
            "standoffs": 18,
            "cartridges": 18,
            "rollers": 9,
            "pins": 9,
            "hubs": 1,
        }


def test_grid_resolution_and_conservative_buffer_are_explicit():
    data = report()
    assert data["grid"]["step_mm"] == 0.5
    assert 0.35 < data["grid"]["conservative_half_cell_diagonal_buffer_mm"] < 0.36
    assert len(data["scenario_inputs"]["illustrative_clearance_diameters_mm"]) == 5
    assert len(data["scenario_inputs"]["planar_edge_margins_mm"]) == 3


def test_every_interface_has_face_candidates_for_all_scenarios():
    data = report()
    assert all(len(interface["scenarios"]) == 15 for interface in data["interfaces"])
    assert all(
        scenario(interface, diameter, margin)["face_only"]["valid_center_grid_cells"] > 0
        for interface in data["interfaces"]
        for diameter in data["scenario_inputs"]["illustrative_clearance_diameters_mm"]
        for margin in data["scenario_inputs"]["planar_edge_margins_mm"]
    )


def test_reference_small_clearance_case_has_nine_full_depth_candidate_regions_per_face():
    data = report()
    for interface in data["interfaces"]:
        result = scenario(interface, 3.2, 0.5)["complete_internal_path_clearance"]
        assert result["candidate_regions"] == 9
        assert result["valid_center_grid_cells"] > 0
        assert result["pattern_metrics"]["candidate_site_count"] == 9


def test_reference_candidate_sites_form_a_regular_radial_distribution():
    data = report()
    for interface in data["interfaces"]:
        metrics = scenario(interface, 3.2, 0.5)["complete_internal_path_clearance"]["pattern_metrics"]
        assert 24.0 <= metrics["minimum_radius_mm"] <= 25.5
        assert 24.0 <= metrics["maximum_radius_mm"] <= 25.5
        assert metrics["minimum_center_pitch_mm"] >= 15.0
        assert 37.0 <= metrics["minimum_angular_gap_deg"] <= 42.0
        assert 38.0 <= metrics["maximum_angular_gap_deg"] <= 43.0


def test_one_millimetre_edge_margin_eliminates_the_reference_through_candidates():
    data = report()
    for interface in data["interfaces"]:
        assert scenario(interface, 3.2, 1.0)["complete_internal_path_clearance"]["valid_center_grid_cells"] == 0


def test_larger_clearance_scenarios_have_no_complete_internal_corridor():
    data = report()
    for interface in data["interfaces"]:
        for diameter, margin in ((4.0, 0.5), (4.0, 1.0), (5.0, 0.5), (5.0, 1.0)):
            assert scenario(interface, diameter, margin)["complete_internal_path_clearance"]["valid_center_grid_cells"] == 0


def test_complete_internal_path_is_never_less_restrictive_than_face_or_standoff_screen():
    data = report()
    for interface in data["interfaces"]:
        for item in interface["scenarios"]:
            face = item["face_only"]["valid_center_grid_cells"]
            standoff = item["standoff_clearance_only"]["valid_center_grid_cells"]
            full = item["complete_internal_path_clearance"]["valid_center_grid_cells"]
            assert full <= standoff <= face


def test_strict_corridor_screen_excludes_all_wheel_internal_component_families():
    data = report()
    interpretation = " ".join(data["interpretation"])
    for family in ("18 standoffs", "18 cartridges", "nine rollers", "nine pins", "one hub sleeve"):
        assert family in interpretation


def test_no_fastener_or_structural_authorization_is_granted():
    assert report()["authorizations"] == {
        "fastener_pattern_selected": False,
        "blind_thread_feasibility_validated": False,
        "through_fastener_path_validated": False,
        "full_depth_projection_corridor_validated": False,
        "joint_capacity_validated": False,
        "carrier_load_path_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_status_remains_a_geometry_map_not_a_hardware_selection():
    data = report()
    assert data["status"] == "ATTACHMENT_ZONE_GEOMETRY_MAP_COMPLETED_NO_HARDWARE_SELECTED"
    assert "not an approved fastener pattern" in " ".join(data["interpretation"])


def test_reference_candidate_coordinates_are_exported_for_every_interface():
    import csv
    csv_path = ROOT / report()["reference_candidate_centres_csv"]
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 144
    assert len({(row["robot_end"], row["wheel_position"], row["face_side"]) for row in rows}) == 16
    assert all(row["illustrative_clearance_diameter_mm"] == "3.2" for row in rows)
    assert all(row["minimum_planar_edge_margin_mm"] == "0.5" for row in rows)


def test_reference_candidate_csv_has_nine_sites_per_interface():
    import csv
    from collections import Counter
    csv_path = ROOT / report()["reference_candidate_centres_csv"]
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    counts = Counter((row["robot_end"], row["wheel_position"], row["face_side"]) for row in rows)
    assert set(counts.values()) == {9}
