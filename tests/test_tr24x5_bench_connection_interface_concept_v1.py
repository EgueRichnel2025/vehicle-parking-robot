# SPDX-License-Identifier: Apache-2.0
"""Packaging and scope checks for the connection-interface concept atlas."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "cad/assemblies/test-benches/tr24x5_bench_connection_interface_concept_v1"
MANIFEST = ATLAS / "tr24x5_bench_connection_interface_concept_v1.json"


def load_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_manifest_declares_interface_only_and_no_fabrication_release():
    data = load_manifest()
    assert data["status"] == "CONNECTION_INTERFACE_CONCEPT_ENVELOPES_ONLY_NO_FABRICATION_RELEASE"
    assert data["physical_component_geometry_created"] is False
    assert data["structural_release"] is False
    assert data["decision"] == "INTERFACE_ATLAS_ONLY_DO_NOT_FABRICATE_OR_LOAD"


def test_three_interface_families_cover_two_top_two_base_and_four_floor_points():
    families = {item["id"]: item for item in load_manifest()["interface_families"]}
    assert families["TOP_LEFT_AND_RIGHT"]["count"] == 2
    assert families["BASE_COLUMN_LEFT_AND_RIGHT"]["count"] == 2
    assert families["FOUR_FLOOR_SUPPORTS"]["count"] == 4


def test_base_column_envelopes_report_the_five_mm_each_side_mismatch():
    family = next(item for item in load_manifest()["interface_families"] if item["id"] == "BASE_COLUMN_LEFT_AND_RIGHT")
    assert family["reference_candidate_envelopes_mm"] == {"column": [60.0, 60.0], "base_member": [50.0, 50.0]}
    assert family["nominal_overhang_each_side_mm"] == 5.0


def test_foot_markers_are_flagged_as_blocked_not_valid_anchor_locations():
    data = load_manifest()
    family = next(item for item in data["interface_families"] if item["id"] == "FOUR_FLOOR_SUPPORTS")
    assert family["blocked_marker_coordinates_local_mm"] == [[0.0, -275.0], [0.0, 275.0]]
    assert "inside the 50 mm transverse base-member envelope" in data["critical_geometry_observation"]


def test_manifest_keeps_unselected_connection_parameters_undefined():
    undefined = " ".join(load_manifest()["not_defined"]).lower()
    for term in ("plate thicknesses", "gusset", "weld", "bolt diameter", "anchor", "concrete", "local shell/solid fea"):
        assert term in undefined


def test_blend_glb_and_renders_exist_and_are_nonempty():
    exports = load_manifest()["exports"]
    for key in ("blend", "glb", "elevations_render", "foot_plan_render"):
        path = ROOT / exports[key]
        assert path.is_file(), f"Missing export {key}: {path}"
        assert path.stat().st_size > 10_000, f"Export too small: {path}"


def test_renders_are_landscape_elevations_and_square_foot_plan():
    exports = load_manifest()["exports"]
    with Image.open(ROOT / exports["elevations_render"]) as image:
        assert image.format == "PNG"
        assert image.width >= 2000 and image.width > image.height
    with Image.open(ROOT / exports["foot_plan_render"]) as image:
        assert image.format == "PNG"
        assert image.width >= 1200 and image.height >= 1200
