# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageStat

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")
import mujoco

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "simulation/worlds/parking_surface_scene_v1.xml"
REPORT = ROOT / "simulation/results/parking_scene_validation_v1.json"
REVIEW_BOARD = ROOT / "simulation/results/parking_environment_dressing_v1/parking_environment_dressing_review_v1.png"

FURNITURE_GEOMS = {
    *(f"bench_{i}_{part}" for i in range(2) for part in ("seat", "backrest", "leg_0", "leg_1", "crossbar")),
    *(f"litter_bin_{i}_{part}" for i in range(2) for part in ("body", "lid")),
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_environment_materials_local_lights_and_furniture_are_compiled():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["environment_dressing"]["benches"] == 2
    assert report["environment_dressing"]["litter_bins"] == 2
    assert report["environment_dressing"]["decorative_furniture_collision_masks_enabled"] is False
    assert report["nlight"] == 5
    assert report["ntex"] == 3
    assert report["nmat"] == 6

    model = mujoco.MjModel.from_xml_path(str(SCENE))
    assert model.nlight == 5
    assert model.ntex == 3
    assert model.nmat == 6
    for material_name in ("asphalt_material", "walkway_material", "curb_material", "bench_seat_material", "bench_frame_material", "litter_bin_material"):
        assert mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MATERIAL, material_name) >= 0
    for i in range(3):
        assert mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_LIGHT, f"pole_light_source_{i}") >= 0
    assert int(np.asarray(model.geom("parking_asphalt").matid).reshape(-1)[0]) >= 0
    assert int(np.asarray(model.geom("north_walk").matid).reshape(-1)[0]) >= 0


def test_decorative_benches_and_bins_remain_visual_only():
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    root = ET.parse(SCENE).getroot()
    all_names = {geom.get("name") for geom in root.findall(".//geom")}
    assert FURNITURE_GEOMS <= all_names
    for name in FURNITURE_GEOMS:
        geom = root.find(f".//geom[@name='{name}']")
        assert geom is not None
        assert geom.get("contype") == "0"
        assert geom.get("conaffinity") == "0"
        compiled = model.geom(name)
        assert int(np.asarray(compiled.contype).reshape(-1)[0]) == 0
        assert int(np.asarray(compiled.conaffinity).reshape(-1)[0]) == 0


def test_environment_review_board_is_nonblank_and_matches_expected_layout():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert REVIEW_BOARD.is_file()
    with Image.open(REVIEW_BOARD) as image:
        assert image.size == (1840, 1260)
        assert image.mode == "RGB"
        stats = ImageStat.Stat(image)
        assert max(stats.stddev) > 15.0
        assert len(image.getcolors(maxcolors=1_000_000) or []) > 500
    assert report["environment_dressing"]["local_lights"] == [
        "pole_light_source_0", "pole_light_source_1", "pole_light_source_2"
    ]
    assert report["environment_dressing"]["surface_materials"] == [
        "asphalt_material", "walkway_material", "curb_material"
    ]
    assert _sha256(REVIEW_BOARD) == report["environment_dressing"]["review_board_sha256"]
    assert report["environment_dressing"]["review_board_path"] == str(REVIEW_BOARD.relative_to(ROOT))
