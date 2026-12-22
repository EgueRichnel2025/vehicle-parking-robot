# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the top-joint hollow-section fit-up atlas."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_top_joint_section_fitup_study_v1/tr24x5_top_joint_section_fitup_study_v1.json"


def manifest():
    assert MANIFEST.is_file(), "Run the Blender fit-up atlas builder before these tests"
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_atlas_contains_all_candidate_pairs_and_orientation_variants():
    data = manifest()
    assert data["status"] == "UNTRIMMED_SECTION_FITUP_STUDY_NO_CONNECTOR_DESIGN"
    assert len(data["candidate_catalogues"]["crosshead"]) == 3
    assert len(data["candidate_catalogues"]["column"]) == 3
    assert len(data["crosshead_orientation_variants"]) == 5
    assert data["configuration_count"] == 15
    assert len(data["configurations"]) == 15
    pairs = {
        (item["crosshead"]["name"], item["crosshead"]["orientation_code"], item["column"]["name"])
        for item in data["configurations"]
    }
    assert len(pairs) == 15


def test_all_candidates_remain_unselected_and_no_connector_is_fabricated():
    data = manifest()
    assert all(item["selection_status"] == "UNSELECTED_CANDIDATE" for item in data["configurations"])
    assert all(item["connection_parts_included"] is False for item in data["configurations"])
    assert "connection plates" in " ".join(data["not_included"])
    assert "welds" in " ".join(data["not_included"])
    assert "bolts" in " ".join(data["not_included"])


def test_existing_fem_to_physical_end_offsets_are_preserved():
    data = manifest()
    reference = data["reference_convention"]
    assert reference["FEM_top_joint_node_local_xyz_mm"] == [0.0, 0.0, 0.0]
    assert reference["column_top_physical_end_local_xyz_mm"] == [0.0, 0.0, 40.0]
    assert reference["crosshead_physical_end_local_xyz_mm"] == [-30.0, 0.0, 0.0]
    for item in data["configurations"]:
        geometry = item["reference_geometry"]
        assert geometry["column_physical_top_end_offset_xyz_mm"] == [0.0, 0.0, 40.0]
        assert geometry["crosshead_physical_end_offset_xyz_mm"] == [-30.0, 0.0, 0.0]


def test_column_section_width_controls_crosshead_end_intrusion():
    data = manifest()
    for column_name, expected in (("SHS_60x60x4", 0.0), ("SHS_80x80x5", 10.0), ("SHS_100x100x6", 20.0)):
        cases = [item for item in data["configurations"] if item["column"]["name"] == column_name]
        assert len(cases) == 5
        for item in cases:
            fit = item["fitup_screen"]
            assert fit["crosshead_end_intrusion_inside_column_outer_X_envelope_mm"] == expected
            assert fit["crosshead_end_plane_vs_column_outboard_face_signed_gap_mm"] == -expected


def test_crosshead_orientation_exposes_top_end_protrusion_or_recess():
    data = manifest()
    by_key = {
        (item["crosshead"]["name"], item["crosshead"]["orientation_code"]): item
        for item in data["configurations"]
        if item["column"]["name"] == "SHS_60x60x4"
    }
    default_8060 = by_key[("RHS_80x60x4", "BREADTH_ALONG_GLOBAL_Y_DEPTH_ALONG_GLOBAL_Z")]["fitup_screen"]
    rotated_8060 = by_key[("RHS_80x60x4", "ROTATED_90_DEG_BREADTH_ALONG_GLOBAL_Z")]["fitup_screen"]
    default_10080 = by_key[("RHS_100x80x5", "BREADTH_ALONG_GLOBAL_Y_DEPTH_ALONG_GLOBAL_Z")]["fitup_screen"]
    rotated_10080 = by_key[("RHS_100x80x5", "ROTATED_90_DEG_BREADTH_ALONG_GLOBAL_Z")]["fitup_screen"]
    assert default_8060["column_end_protrusion_above_crosshead_top_face_mm"] == 10.0
    assert rotated_8060["column_end_protrusion_above_crosshead_top_face_mm"] == 0.0
    assert default_10080["column_end_protrusion_above_crosshead_top_face_mm"] == 0.0
    assert rotated_10080["column_end_recess_below_crosshead_top_face_mm"] == 10.0


def test_envelope_overlap_is_positive_and_explicitly_not_a_capacity_check():
    data = manifest()
    assert "outer-envelope intersection only" in data["screening_method"]
    for item in data["configurations"]:
        fit = item["fitup_screen"]
        dims = fit["gross_envelope_overlap_box_global_XYZ_mm"]
        assert len(dims) == 3 and all(value > 0 for value in dims)
        assert fit["gross_envelope_overlap_volume_mm3"] == dims[0] * dims[1] * dims[2]
        assert fit["interpretation"] == "GROSS_ALIGNED_ENVELOPE_INTERSECTION_ONLY_TRIM_AND_CONNECTION_UNRESOLVED"
