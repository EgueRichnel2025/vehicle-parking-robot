# SPDX-License-Identifier: Apache-2.0
"""Packaging checks for the V2 rigid-offset schematic atlas."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / "cad/assemblies/test-benches/tr24x5_bench_rigid_offset_atlas_v2"
MANIFEST = ATLAS / "tr24x5_bench_rigid_offset_atlas_v2.json"


def test_manifest_declares_schematic_only_not_a_physical_joint():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert data["status"] == "KINEMATIC_RIGID_OFFSET_SCHEMATIC_NOT_PHYSICAL_JOINT"
    assert "Schematic view" in data["scope"]


def test_manifest_lists_all_rigid_offset_families_and_values():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    offsets = {item["name"]: item["r_mm"] for item in data["offset_families"]}
    assert offsets == {
        "base_x_floor": [30.0, 0.0, 30.0],
        "base_y_floor_front": [0.0, -25.0, 30.0],
        "base_y_floor_rear": [0.0, 25.0, 30.0],
        "base_to_column_contact": [0.0, 0.0, -25.0],
        "column_top": [0.0, 0.0, 40.0],
        "crosshead_overhang": [30.0, 0.0, 0.0],
    }


def test_blend_glb_and_png_exports_exist_and_are_nonempty():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for key in ("blend", "glb", "render"):
        path = ROOT / data["exports"][key]
        assert path.is_file(), f"Missing export {key}: {path}"
        assert path.stat().st_size > 10_000


def test_front_render_is_a_readable_landscape_png():
    path = ATLAS / "renders/tr24x5_bench_rigid_offset_atlas_v2_front.png"
    with Image.open(path) as image:
        assert image.format == "PNG"
        assert image.width >= 2000
        assert image.height >= 1000
        assert image.width > image.height


def test_atlas_does_not_define_any_fabricated_connection_hardware():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    excluded = " ".join(data["not_included"]).lower()
    for item in ("connector plates", "gussets", "welds", "bolts", "anchors", "holes"):
        assert item in excluded
