# SPDX-License-Identifier: Apache-2.0
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")
import mujoco

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "simulation/worlds/parking_surface_scene_v1.xml"
CONFIG = ROOT / "simulation/scenarios/parking_layout_v1.json"
EXPECTED_DESTINATION_GEOMS = {
    "destination_zone_pad",
    "destination_border_x_left",
    "destination_border_x_right",
    "destination_border_y_front",
    "destination_border_y_rear",
    "destination_center_marker_x",
    "destination_center_marker_y",
}


def _geom_by_name(root, name):
    matches = root.findall(f".//geom[@name='{name}']")
    assert len(matches) == 1, f"expected one geom named {name}"
    return matches[0]


def test_parking_destination_is_declared_at_the_unique_vacant_north_center_bay():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    destination = config["destination_zone"]
    assert destination["zone_id"] == "DESTINATION_NORTH_CENTER_01"
    assert destination["center_x_m"] == pytest.approx(0.0)
    assert destination["center_y_m"] == pytest.approx(3.70)
    assert destination["size_m"] == pytest.approx([2.36, 4.72])
    assert destination["vehicle_reference_yaw_rad"] == pytest.approx(1.5707963267948966)
    assert destination["marker_collision_enabled"] is False

    parking = config["parking"]
    assert parking["north_row_empty_slot_x_m"] == pytest.approx(destination["center_x_m"])
    assert parking["total_empty"] == 1
    assert parking["total_occupied"] == 13


def test_destination_visual_markers_are_inside_stall_and_noncollidable():
    root = ET.parse(SCENE).getroot()
    for name in EXPECTED_DESTINATION_GEOMS:
        geom = _geom_by_name(root, name)
        assert geom.get("type") == "box"
        assert geom.get("contype") == "0"
        assert geom.get("conaffinity") == "0"

    pad = _geom_by_name(root, "destination_zone_pad")
    px, py, pz = (float(v) for v in pad.get("pos").split())
    sx, sy, sz = (float(v) for v in pad.get("size").split())
    assert (px, py) == pytest.approx((0.0, 3.70))
    assert px - sx > -1.25 and px + sx < 1.25
    assert py - sy > 1.20 and py + sy < 6.20
    assert pz - sz >= 0.0

    border_left = _geom_by_name(root, "destination_border_x_left")
    border_right = _geom_by_name(root, "destination_border_x_right")
    assert float(border_left.get("pos").split()[0]) < 0.0
    assert float(border_right.get("pos").split()[0]) > 0.0


def test_pickup_and_destination_zones_are_both_present_and_scene_compiles():
    root = ET.parse(SCENE).getroot()
    assert len(root.findall(".//geom[@name='pickup_zone_pad']")) == 1
    assert len(root.findall(".//geom[@name='destination_zone_pad']")) == 1
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    assert model.ncam == 4
    assert model.geom("destination_zone_pad").contype == 0
    assert model.geom("destination_zone_pad").conaffinity == 0
