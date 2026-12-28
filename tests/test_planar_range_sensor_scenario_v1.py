# SPDX-License-Identifier: Apache-2.0
from simulation.experiments.perception.simulate_parking_planar_range_sensors_v1 import (
    simulate_synthetic_parking_scene,
    write_results,
)


def test_synthetic_parking_range_sensor_scenario_is_reproducible():
    first = simulate_synthetic_parking_scene()
    second = simulate_synthetic_parking_scene()
    assert first == second
    assert first["schema_version"] == 1
    assert first["status"] == "GEOMETRY_PROXY_DEMONSTRATION_NOT_HARDWARE_VALIDATION"
    assert first["lidar"]["front_lidar"]["ray_count"] == 121
    assert first["lidar"]["rear_lidar"]["ray_count"] == 121
    assert first["lidar"]["front_lidar"]["hit_count"] == 120
    assert first["lidar"]["rear_lidar"]["hit_count"] == 119
    assert first["lidar"]["front_lidar"]["config"]["ray_count"] == 121
    assert first["lidar"]["rear_lidar"]["config"]["max_range_m"] == 8.0
    assert first["obstacles"][0]["start_x_m"] == -3.5
    assert first["proximity"]["front_underbody"]["detected"]
    assert first["proximity"]["rear_underbody"]["detected"]
    assert len(first["ray_rows"]) == 242


def test_synthetic_parking_scenario_exports_json_and_csv(tmp_path):
    paths = write_results(tmp_path)
    assert paths["json"].is_file()
    assert paths["csv"].is_file()
    assert paths["json"].read_text().startswith("{")
    lines = paths["csv"].read_text().splitlines()
    assert "sensor,beam_index" in lines[0]
    assert len(lines) == 243
