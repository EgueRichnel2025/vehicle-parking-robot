# SPDX-License-Identifier: Apache-2.0
"""Regression tests for base-column and floor-foot fit-up studies."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_base_column_fitup_study_v1/tr24x5_base_column_fitup_study_v1.json"
FOOT_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_floor_foot_interface_fitup_study_v1/tr24x5_floor_foot_interface_fitup_study_v1.json"


def read(path: Path):
    assert path.is_file(), "Run the lower-interface Blender builder before these tests"
    return json.loads(path.read_text(encoding="utf-8"))


def test_base_column_atlas_covers_all_nine_unselected_section_pairs():
    data = read(BASE_MANIFEST)
    assert data["status"] == "BASE_COLUMN_SECTION_FITUP_ONLY_NO_CONNECTION_DESIGN"
    assert data["configuration_count"] == 9
    assert len(data["configurations"]) == 9
    pairs = {(x["base_member"]["name"], x["column"]["name"]) for x in data["configurations"]}
    assert len(pairs) == 9
    assert all(x["selection_status"] == "UNSELECTED_CANDIDATE" for x in data["configurations"])
    assert all(x["connection_parts_included"] is False for x in data["configurations"])


def test_base_column_vertical_interference_tracks_base_section_height():
    data = read(BASE_MANIFEST)
    for base_name, expected_top, expected_interference in (
        ("SHS_50x50x4", 60.0, 0.0),
        ("SHS_60x60x4", 65.0, 5.0),
        ("SHS_80x80x5", 75.0, 15.0),
    ):
        cases = [x for x in data["configurations"] if x["base_member"]["name"] == base_name]
        assert len(cases) == 3
        for item in cases:
            fit = item["fitup_screen"]
            assert fit["base_member_outer_top_z_mm"] == expected_top
            assert fit["vertical_outer_envelope_interference_mm"] == expected_interference
            assert fit["base_top_to_column_bottom_signed_gap_mm"] == -expected_interference


def test_base_column_overhang_is_reported_without_claiming_bearing_capacity():
    data = read(BASE_MANIFEST)
    by_pair = {(x["base_member"]["name"], x["column"]["name"]): x for x in data["configurations"]}
    assert by_pair[("SHS_50x50x4", "SHS_60x60x4")]["fitup_screen"]["column_overhang_each_side_x_mm"] == 5.0
    assert by_pair[("SHS_50x50x4", "SHS_100x100x6")]["fitup_screen"]["column_overhang_each_side_x_mm"] == 25.0
    assert by_pair[("SHS_80x80x5", "SHS_60x60x4")]["fitup_screen"]["base_ledge_each_side_x_mm"] == 10.0
    assert all("NOT_BEARING_OR_CONNECTION_CAPACITY" in x["fitup_screen"]["interpretation"] for x in data["configurations"])


def test_base_column_rigid_offset_matches_existing_space_frame_reference():
    data = read(BASE_MANIFEST)
    for item in data["configurations"]:
        reference = item["reference_geometry"]
        assert reference["column_base_reference_node_xyz_mm"] == [0.0, 0.0, 60.0]
        assert reference["base_member_centerline_z_mm"] == 35.0
        assert reference["base_member_end_rigid_offset_xyz_mm"] == [0.0, 0.0, -25.0]


def test_foot_atlas_preserves_three_base_candidates_and_existing_plate_envelope():
    data = read(FOOT_MANIFEST)
    assert data["status"] == "FLOOR_FOOT_INTERFACE_FITUP_ONLY_NO_ANCHOR_DESIGN"
    assert data["configuration_count"] == 3
    assert data["inherited_visual_foot_envelope"]["dimensions_xyz_mm"] == [160.0, 650.0, 20.0]
    assert data["inherited_visual_foot_envelope"]["centre_z_mm"] == 15.0
    assert all(x["selection_status"] == "UNSELECTED_CANDIDATE" for x in data["configurations"])


def test_floor_and_plate_envelope_clashes_are_reported_per_base_section():
    data = read(FOOT_MANIFEST)
    expected = {
        "SHS_50x50x4": (10.0, 5.0, 15.0, 0.0),
        "SHS_60x60x4": (5.0, 0.0, 20.0, 0.0),
        "SHS_80x80x5": (-5.0, -10.0, 30.0, 10.0),
    }
    for item in data["configurations"]:
        name = item["base_section"]["name"]
        bottom, floor_gap, plate_interference, floor_intrusion = expected[name]
        fit = item["fitup_screen"]
        assert fit["base_member_outer_bottom_z_mm"] == bottom
        assert fit["member_bottom_to_floor_signed_gap_mm"] == floor_gap
        assert fit["plate_to_member_outer_envelope_interference_mm"] == plate_interference
        assert fit["member_intrusion_below_floor_reference_mm"] == floor_intrusion


def test_visual_anchor_axes_are_flagged_inside_both_member_envelopes():
    data = read(FOOT_MANIFEST)
    for item in data["configurations"]:
        fit = item["fitup_screen"]
        assert fit["anchor_marker_local_positions_xy_mm"] == [[0.0, -275.0], [0.0, 275.0]]
        assert fit["anchor_marker_to_transverse_member_centerline_x_mm"] == 0.0
        assert fit["anchor_marker_to_longitudinal_rail_centerline_y_mm"] == 5.0
        assert fit["anchor_marker_inside_longitudinal_member_outer_envelope"] is True
        assert fit["anchor_marker_requires_undefined_member_wall_penetrations"] is True
        assert item["anchor_and_plate_design_status"] == "UNDEFINED_NO_HOLES_OR_ANCHORS"


def test_base_member_crossings_are_screened_as_outer_envelope_intersections_only():
    data = read(FOOT_MANIFEST)
    expected = {"SHS_50x50x4": 125000.0, "SHS_60x60x4": 216000.0, "SHS_80x80x5": 512000.0}
    for item in data["configurations"]:
        fit = item["fitup_screen"]
        assert fit["base_member_crossing_count"] == 2
        assert fit["base_member_crossing_outer_envelope_overlap_volume_mm3"] == expected[item["base_section"]["name"]]
        assert "INTERSECTIONS_ONLY" in fit["interpretation"]
        assert len(fit["base_member_crossing_outer_envelope_overlap_box_mm"]) == 3
