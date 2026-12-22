# SPDX-License-Identifier: Apache-2.0
"""Geometric and scope checks for the non-structural TR24x5 bench CAD concept."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v1"
MANIFEST = CASE_DIR / "tr24x5_dual_screw_bench_portal_concept_v1.json"


def load_manifest():
    assert MANIFEST.is_file(), f"Missing generated CAD manifest: {MANIFEST}"
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_cad_concept_is_explicitly_not_structurally_sized():
    data = load_manifest()
    assert data["status"] == "CONCEPT_GEOMETRY_NOT_STRUCTURAL_SIZING"
    assert data["frame"]["member_envelopes_are_structural_sections"] is False
    assert data["structural_rating"] is None
    assert data["safe_working_load"] is None
    assert data["proof_load"] is None
    assert data["test_permission"] is False
    forbidden = " ".join(data["not_included"]).lower()
    for phrase in ("structural member sizing", "anchor", "proof load", "safe working load"):
        assert phrase in forbidden


def test_support_stations_preserve_the_280_mm_reference_span():
    data = load_manifest()["geometry"]
    assert data["support_centres_mm"] == [-140.0, 140.0]
    assert data["support_span_mm"] == 280.0


def test_eccentric_carriage_covers_the_required_positioning_envelope():
    data = load_manifest()["geometry"]
    assert data["eccentricity_range_mm"] == [-120.0, 120.0]
    assert data["crosshead_carriage_nominal_e_mm"] == 0.0


def test_two_screw_axes_and_inline_torque_channels_are_paired():
    geometry = load_manifest()["geometry"]
    sensors = load_manifest()["sensors"]
    assert geometry["screw_axes_x_mm"] == [-140.0, 140.0]
    assert geometry["screw_axis_z_direction"] == "vertical"
    assert geometry["torque_transducer_axes"] == {
        "TC-L": "coaxial with screw L",
        "TC-R": "coaxial with screw R",
    }
    assert "TC-L" in sensors and "TC-R" in sensors
    assert sensors["TC-L"]["type"] == sensors["TC-R"]["type"] == "inline torque transducer envelope"


def test_all_sensor_interfaces_from_the_metrology_screen_are_represented():
    sensors = load_manifest()["sensors"]
    expected = {
        "LC-L", "LC-R", "LC-ACT", "TC-L", "TC-R",
        "ENC-L", "ENC-R", "POS-E", "POS-Z", "TEMP",
    }
    assert set(sensors) == expected
    assert sensors["POS-E"]["range_mm"] == [-120.0, 120.0]
    assert sensors["TEMP"]["minimum_channels"] == 4
    assert sensors["TEMP"]["operating_limit"] is False


def test_blend_glb_and_render_exports_exist_and_are_nonempty():
    data = load_manifest()
    for key in ("blend", "glb", "render"):
        artifact = ROOT / data["files"][key]
        assert artifact.is_file(), f"Missing {key} export: {artifact}"
        assert artifact.stat().st_size > 10_000, f"Suspiciously small {key} export"


def test_no_load_or_test_release_is_assigned():
    data = load_manifest()
    assert "safe working load" in " ".join(data["not_included"]).lower()
    assert "permission to test" in " ".join(data["not_included"]).lower()
