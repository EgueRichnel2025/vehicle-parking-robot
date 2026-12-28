# SPDX-License-Identifier: Apache-2.0
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")

from simulation.experiments.scenes.audit_parking_site_plan_scale_v1 import (
    PAGE_HEIGHT_MM,
    PAGE_WIDTH_MM,
    SCALE_DENOMINATOR,
    SCALE_MM_PER_M,
    SVG_PATH,
    REPORT_PATH,
    build_plan,
    sx,
    sy,
)

ROOT = Path(__file__).resolve().parents[1]


def test_a3_site_plan_declares_real_physical_size_and_one_to_one_hundred_scale():
    report = build_plan()
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["drawing"]["paper_format"] == "A3 landscape"
    assert report["drawing"]["physical_page_width_mm"] == PAGE_WIDTH_MM == 420.0
    assert report["drawing"]["physical_page_height_mm"] == PAGE_HEIGHT_MM == 297.0
    assert report["drawing"]["scale_denominator"] == SCALE_DENOMINATOR == 100
    assert report["drawing"]["drawing_mm_per_scene_m"] == SCALE_MM_PER_M == 10.0
    assert report["drawing"]["scale_bar_scene_length_m"] == 10.0
    assert report["drawing"]["scale_bar_print_length_mm"] == 100.0
    assert sx(1.0) - sx(0.0) == pytest.approx(10.0)
    assert sy(0.0) - sy(1.0) == pytest.approx(10.0)

    root = ET.parse(SVG_PATH).getroot()
    assert root.attrib["width"] == "420mm"
    assert root.attrib["height"] == "297mm"
    assert root.attrib["viewBox"] == "0 0 420 297"
    assert (ROOT / report["drawing"]["path"]).is_file()
    assert REPORT_PATH.is_file()


def test_plan_covers_the_14_bay_parking_geometry_and_both_service_zones():
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    svg = SVG_PATH.read_text(encoding="utf-8")
    assert report["parking"]["total_stalls"] == 14
    assert report["parking"]["total_occupied"] == 13
    assert report["parking"]["total_empty"] == 1
    assert report["parked_vehicle_variants"] == {"sedan": 5, "hatchback": 4, "crossover": 4}
    assert report["site_extents_scene_m"]["width_m"] == pytest.approx(21.2)
    assert report["site_extents_scene_m"]["height_m"] == pytest.approx(21.5)
    assert report["pickup_zone"]["zone_id"] == "PICKUP_EAST_01"
    assert report["destination_zone"]["zone_id"] == "DESTINATION_NORTH_CENTER_01"
    for label in ("DESTINATION", "PRISE EN CHARGE", "TROTTOIR NORD", "TROTTOIR SUD", "0", "5 m", "10 m"):
        assert label in svg
    assert "Print at 100% / actual size" in report["drawing"]["print_instruction"]
    assert any("field survey" in item.lower() for item in report["limitations"])
