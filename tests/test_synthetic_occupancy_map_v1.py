# SPDX-License-Identifier: Apache-2.0
import json

from simulation.experiments.navigation.build_synthetic_occupancy_map_v1 import (
    build_synthetic_occupancy_map,
    write_results,
)


def test_synthetic_occupancy_map_is_reproducible_and_has_observed_cells():
    first = build_synthetic_occupancy_map()
    second = build_synthetic_occupancy_map()
    assert first == second
    assert first["status"] == "SYNTHETIC_OCCUPANCY_MAP_NOT_A_NAVIGATION_OR_SAFETY_MAP"
    assert first["frame_id"] == "map"
    assert first["grid"]["resolution_m"] == 0.1
    assert first["input_scans"]["front_lidar"]["rays_integrated"] == 120
    assert first["input_scans"]["rear_lidar"]["rays_integrated"] == 119
    assert first["cell_state_counts"] == {
        "UNKNOWN": 55003, "FREE": 1408, "OCCUPIED": 147, "UNCERTAIN": 1042,
    }
    assert first["observed_cell_count"] == len(first["cells"]) == 2597
    assert first["input_scans"]["front_lidar"]["occupied_cell_updates"] == 120
    assert first["input_scans"]["rear_lidar"]["occupied_cell_updates"] == 119


def test_occupancy_map_exports_sparse_csv_and_json(tmp_path):
    paths = write_results(tmp_path)
    assert paths["json"].is_file() and paths["csv"].is_file()
    payload = json.loads(paths["json"].read_text())
    assert "cells" not in payload
    assert payload["observed_cell_count"] == payload["cell_state_counts"]["FREE"] + \
        payload["cell_state_counts"]["OCCUPIED"] + payload["cell_state_counts"]["UNCERTAIN"]
    rows = paths["csv"].read_text().splitlines()
    assert rows[0].startswith("x_index,y_index,center_x_m")
    assert len(rows) == payload["observed_cell_count"] + 1
