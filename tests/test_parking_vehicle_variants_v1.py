# SPDX-License-Identifier: Apache-2.0
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
import mujoco

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "simulation/worlds/parking_surface_scene_v1.xml"
CONFIG = ROOT / "simulation/scenarios/parking_layout_v1.json"
REPORT = ROOT / "simulation/results/parking_scene_validation_v1.json"
MESH_DIR = ROOT / "simulation/worlds/assets/parking_scene_v1"
EXPECTED_COUNTS = {"sedan": 5, "hatchback": 4, "crossover": 4}
EXPECTED_VARIANTS = {
    "sedan": {"length_m": 4.676, "width_m": 1.826, "height_m": 1.405},
    "hatchback": {"length_m": 4.350, "width_m": 1.780, "height_m": 1.320},
    "crossover": {"length_m": 4.550, "width_m": 1.900, "height_m": 1.640},
}


def _obj_vertices(path: Path) -> np.ndarray:
    vertices = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            vertices.append([float(value) for value in line.split()[1:4]])
    assert vertices, f"no vertices found in {path}"
    return np.asarray(vertices, dtype=float)


def _mesh_id_for_geom(model, geom_name: str) -> int:
    geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, geom_name)
    assert geom_id >= 0, geom_name
    return int(model.geom_dataid[geom_id])


def test_thirteen_neighbour_cars_use_three_dedicated_visual_mesh_variants():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    records = config["parked_vehicle_variants"]
    counts = Counter(record["variant"] for record in records)

    assert len(records) == 13
    assert dict(counts) == EXPECTED_COUNTS
    assert config["parked_vehicle_variant_counts"] == EXPECTED_COUNTS
    assert report["parked_vehicle_variants"]["counts"] == EXPECTED_COUNTS
    assert report["all_checks_passed"]
    assert all(report["checks"].values())

    model = mujoco.MjModel.from_xml_path(str(SCENE))
    assert model.nmesh == 9
    for variant, expected in EXPECTED_VARIANTS.items():
        body_mesh = f"{variant}_body"
        cabin_mesh = f"{variant}_cabin"
        glass_mesh = f"{variant}_glazing"
        for mesh_name in (body_mesh, cabin_mesh, glass_mesh):
            assert mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, mesh_name) >= 0

    for record in records:
        name = record["name"]
        variant = record["variant"]
        spec = EXPECTED_VARIANTS[variant]
        assert record["length_m"] == pytest.approx(spec["length_m"])
        assert record["width_m"] == pytest.approx(spec["width_m"])
        assert record["height_m"] == pytest.approx(spec["height_m"])
        assert record["length_m"] < config["parking"]["depth_m"]
        assert record["width_m"] < config["parking"]["clear_width_m"]
        assert record["body_mesh"] == f"{variant}_body"
        assert record["cabin_mesh"] == f"{variant}_cabin"
        assert record["glass_mesh"] == f"{variant}_glazing"
        assert _mesh_id_for_geom(model, f"{name}_lower_shell") == mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, record["body_mesh"])
        assert _mesh_id_for_geom(model, f"{name}_cabin_shell") == mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, record["cabin_mesh"])
        assert _mesh_id_for_geom(model, f"{name}_glass") == mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, record["glass_mesh"])

    # The moving reference Elantra remains on the sedan mesh set.
    assert _mesh_id_for_geom(model, "main_vehicle_elantra_se_2025_lower_shell") == mujoco.mj_name2id(
        model, mujoco.mjtObj.mjOBJ_MESH, "sedan_body"
    )


def test_variant_visual_mesh_bounds_match_declared_dimensions():
    for variant, expected in EXPECTED_VARIANTS.items():
        body = _obj_vertices(MESH_DIR / f"{variant}_body.obj")
        cabin = _obj_vertices(MESH_DIR / f"{variant}_cabin.obj")
        dimensions = body.max(axis=0) - body.min(axis=0)
        assert dimensions[0] == pytest.approx(expected["length_m"], abs=1e-6)
        assert dimensions[1] == pytest.approx(expected["width_m"], abs=1e-6)
        assert cabin[:, 2].max() == pytest.approx(expected["height_m"], abs=1e-6)
        assert body.shape[0] >= 100
        assert cabin.shape[0] >= 80
        for part in ("body", "cabin", "glazing"):
            mesh = MESH_DIR / f"{variant}_{part}.obj"
            assert mesh.is_file()
            assert sum(line.startswith("f ") for line in mesh.read_text(encoding="utf-8").splitlines()) > 10


def test_vehicle_visual_meshes_are_separate_from_simplified_collision_proxies():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    for record in config["parked_vehicle_variants"]:
        name = record["name"]
        for part in ("lower_shell", "cabin_shell", "glass"):
            geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"{name}_{part}")
            assert geom_id >= 0
            assert int(model.geom_contype[geom_id]) == 0
            assert int(model.geom_conaffinity[geom_id]) == 0
        for part in ("collision_lower", "collision_cabin"):
            geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"{name}_{part}")
            assert geom_id >= 0
            assert int(model.geom_contype[geom_id]) == 1
            assert int(model.geom_conaffinity[geom_id]) == 1
