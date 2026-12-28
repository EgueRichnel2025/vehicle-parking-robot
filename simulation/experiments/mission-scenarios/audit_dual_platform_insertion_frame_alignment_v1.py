#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Replay the legacy underbody insertion path with legacy and CAD-candidate rear yaw.

The legacy scenario is dynamically imported and its WORLD output redirected to
short-lived XML files in the same directory, preserving relative asset paths.
No tracked source MJCF, scene, trajectory, or media output is modified.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import os
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SIM_SCRIPT = ROOT / "simulation/experiments/mission-scenarios/simulate_underbody_insertion_v1.py"
DEFAULT_SOURCE_WORLD = ROOT / "simulation/worlds/parking_robot_approach_scene_v1.xml"
DEFAULT_TRAJECTORY = ROOT / "simulation/results/robot_underbody_insertion_trajectory_v1.csv"
DEFAULT_BASE_FRAMES = ROOT / "cad/reports/vehicle/dual_platform_base_frames_v1.json"
DEFAULT_OUTPUT = ROOT / "simulation/results/dual_platform_insertion_frame_alignment_v1.json"


def read_trajectory(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as stream:
        for raw in csv.DictReader(stream):
            row: dict[str, Any] = {}
            for key, value in raw.items():
                if key in ("stage_code", "stage"):
                    row[key] = value
                elif key.endswith("_contacts"):
                    continue
                else:
                    row[key] = float(value)
            rows.append(row)
    if len(rows) != 361:
        raise ValueError(f"expected 361 legacy trajectory rows, found {len(rows)}")
    if rows[0]["time_s"] != 0.0 or abs(rows[-1]["time_s"] - 12.0) > 1e-9:
        raise ValueError("legacy trajectory time interval changed unexpectedly")
    return rows


def load_legacy_module(script_path: Path):
    # The rendering backend must be set before the scenario module imports MuJoCo.
    os.environ.setdefault("MUJOCO_GL", "egl")
    spec = importlib.util.spec_from_file_location("legacy_underbody_insertion", script_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load legacy insertion script {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def geom_name(mujoco_module, model, index: int) -> str:
    return mujoco_module.mj_id2name(model, mujoco_module.mjtObj.mjOBJ_GEOM, index) or ""


def make_temporary_world_path(source_world: Path) -> Path:
    fd, name = tempfile.mkstemp(
        prefix="_tmp_dual_platform_insertion_frame_",
        suffix=".xml",
        dir=source_world.parent,
    )
    os.close(fd)
    path = Path(name)
    path.unlink(missing_ok=True)
    return path


def replay(module, trajectory: list[dict[str, Any]], rear_yaw_rad: float,
           label: str, base_targets: dict[str, list[float]]) -> dict[str, Any]:
    temporary_world = make_temporary_world_path(module.SOURCE)
    original_world = module.WORLD
    module.WORLD = temporary_world
    sim = None
    try:
        sim = module.Sim()
        legacy_apply = sim.apply
        if abs(rear_yaw_rad) > 1e-9:
            def apply_candidate(self, row):
                legacy_apply(row)
                self.set_pose(self.robots["robot_R01"], row["rear_x_m"], module.CAR_Y, rear_yaw_rad)
                module.mujoco.mj_forward(self.model, self.data)
            sim.apply = apply_candidate.__get__(sim, type(sim))

        robot_geom_ids = []
        obstacle_geom_ids = []
        for index in range(sim.model.ngeom):
            name = geom_name(module.mujoco, sim.model, index)
            collision_enabled = bool(sim.model.geom_contype[index] or sim.model.geom_conaffinity[index])
            if not collision_enabled:
                continue
            if name.startswith(("robot_F01", "robot_R01")):
                robot_geom_ids.append(index)
            if name.startswith(("underbody_", "main_vehicle_")):
                obstacle_geom_ids.append(index)

        sample_rate_hz = 180.0
        distance_sample_stride = 18  # 180 Hz contact checks / 10 Hz distance checks.
        duration_s = float(trajectory[-1]["time_s"])
        sample_times = [index / sample_rate_hz for index in range(round(duration_s * sample_rate_hz) + 1)]
        source_frame_consistency_max_m = 0.0
        for source_row in trajectory:
            expected = sim.state(float(source_row["time_s"]))
            source_frame_consistency_max_m = max(
                source_frame_consistency_max_m,
                abs(float(source_row["front_x_m"]) - float(expected["front_x_m"])),
                abs(float(source_row["rear_x_m"]) - float(expected["rear_x_m"])),
            )

        bad_contact_sample_count = 0
        bad_contact_pair_samples: Counter[tuple[str, str]] = Counter()
        first_bad_contacts: list[dict[str, Any]] = []
        max_concurrent_contact_pairs = 0
        final_contacts: dict[str, int] = {}
        contact_samples = []
        first_contact_time_by_tyre: dict[str, float | None] = {
            key: None for key in ("front_left", "front_right", "rear_left", "rear_right")
        }
        first_six_contact_time_by_tyre: dict[str, float | None] = {
            key: None for key in ("front_left", "front_right", "rear_left", "rear_right")
        }
        minimum_by_station: dict[str, dict[str, Any]] = {
            "front": {"distance_m": float("inf")},
            "rear": {"distance_m": float("inf")},
        }
        minimum_overall: dict[str, Any] = {"distance_m": float("inf")}
        distance_sample_count = 0
        distance_pair_evaluation_count = 0
        distance_frames = []

        for sample_index, sample_time in enumerate(sample_times):
            row = sim.state(float(sample_time))
            sim.apply(row)
            max_concurrent_contact_pairs = max(max_concurrent_contact_pairs, int(sim.data.ncon))

            bad = sim.bad_contacts()
            if bad:
                bad_contact_sample_count += 1
                if len(first_bad_contacts) < 20:
                    first_bad_contacts.append({
                        "sample_index": sample_index,
                        "time_s": round(float(sample_time), 6),
                        "stage_code": row["stage_code"],
                        "contacts": bad[:10],
                    })
                for item in bad:
                    bad_contact_pair_samples[(item["robot_geom"], item["other_geom"])] += 1

            contacts = sim.contacts()
            contact_counts = {key: len(value) for key, value in contacts.items()}
            for tyre, count in contact_counts.items():
                if count >= 1 and first_contact_time_by_tyre[tyre] is None:
                    first_contact_time_by_tyre[tyre] = round(float(sample_time), 6)
                if count >= 6 and first_six_contact_time_by_tyre[tyre] is None:
                    first_six_contact_time_by_tyre[tyre] = round(float(sample_time), 6)

            if sample_index % int(sample_rate_hz) == 0 or sample_index == len(sample_times) - 1:
                contact_samples.append({
                    "sample_index": sample_index,
                    "time_s": round(float(sample_time), 6),
                    "stage_code": row["stage_code"],
                    "contacts_per_tyre": contact_counts,
                    "concurrent_contact_pairs": int(sim.data.ncon),
                })
            if sample_index == len(sample_times) - 1:
                final_contacts = contact_counts

            # Distances are queried at 10 Hz; contact manifolds are checked at 180 Hz.
            # Intended roller-to-tyre pairs are excluded from the unintended-clearance screen.
            if sample_index % distance_sample_stride == 0 or sample_index == len(sample_times) - 1:
                current_sample_min = {"distance_m": float("inf")}
                for robot_index in robot_geom_ids:
                    robot_name = geom_name(module.mujoco, sim.model, robot_index)
                    station = "front" if robot_name.startswith("robot_F01") else "rear"
                    for obstacle_index in obstacle_geom_ids:
                        obstacle_name = geom_name(module.mujoco, sim.model, obstacle_index)
                        if "_roller_" in robot_name and "_tire_" in obstacle_name:
                            continue
                        distance = float(module.mujoco.mj_geomDistance(
                            sim.model, sim.data, robot_index, obstacle_index, 10.0, None
                        ))
                        distance_pair_evaluation_count += 1
                        candidate = {
                            "distance_m": distance,
                            "robot_geom": robot_name,
                            "obstacle_geom": obstacle_name,
                            "sample_index": sample_index,
                            "time_s": round(float(sample_time), 6),
                            "stage_code": row["stage_code"],
                        }
                        if distance < current_sample_min["distance_m"]:
                            current_sample_min = candidate
                        if distance < minimum_by_station[station]["distance_m"]:
                            minimum_by_station[station] = candidate
                        if distance < minimum_overall["distance_m"]:
                            minimum_overall = candidate
                distance_sample_count += 1
                distance_frames.append({
                    "sample_index": sample_index,
                    "time_s": round(float(sample_time), 6),
                    "minimum_distance_mm": round(current_sample_min["distance_m"] * 1000.0, 5),
                })

        qpos_front = sim.data.qpos[sim.robots["robot_F01"]:sim.robots["robot_F01"] + 7]
        qpos_rear = sim.data.qpos[sim.robots["robot_R01"]:sim.robots["robot_R01"] + 7]
        pose_results = {}
        for station, qpos in (("front", qpos_front), ("rear", qpos_rear)):
            target = base_targets[station]
            pose_results[station] = {
                "final_position_m": [round(float(value), 9) for value in qpos[:3]],
                "candidate_target_position_m": target,
                "position_residual_mm": [round((float(qpos[i]) - target[i]) * 1000.0, 6) for i in range(3)],
                "final_quaternion_wxyz": [round(float(value), 9) for value in qpos[3:7]],
                "final_yaw_rad": round(float(2.0 * math.atan2(float(qpos[6]), float(qpos[3]))), 9),
            }

        min_all = {**minimum_overall, "distance_mm": round(minimum_overall["distance_m"] * 1000.0, 6)}
        min_station = {
            station: {**value, "distance_mm": round(value["distance_m"] * 1000.0, 6)}
            for station, value in minimum_by_station.items()
        }
        return {
            "configuration": label,
            "front_yaw_rad": math.pi,
            "rear_yaw_rad": rear_yaw_rad,
            "source_trajectory_frames": len(trajectory),
            "dense_sampled_configurations": len(sample_times),
            "dense_contact_sampling_hz": sample_rate_hz,
            "subdivisions_per_source_frame_interval": 6,
            "maximum_time_step_ms": round(1000.0 / sample_rate_hz, 6),
            "source_trajectory_30hz_frame_consistency_max_m": source_frame_consistency_max_m,
            "duration_s": duration_s,
            "unintended_robot_to_underbody_contact_sample_count": bad_contact_sample_count,
            "unintended_robot_to_underbody_contact_pairs": [
                {"robot_geom": key[0], "obstacle_geom": key[1], "sample_count": count}
                for key, count in sorted(bad_contact_pair_samples.items(), key=lambda item: -item[1])
            ],
            "first_unintended_contacts": first_bad_contacts,
            "final_roller_contacts_per_tyre": final_contacts,
            "all_four_tyres_have_six_final_roller_contacts": len(final_contacts) == 4 and all(value >= 6 for value in final_contacts.values()),
            "max_concurrent_contact_pairs": max_concurrent_contact_pairs,
            "contact_samples_1hz": contact_samples,
            "first_contact_time_by_tyre_s": first_contact_time_by_tyre,
            "first_six_contact_time_by_tyre_s": first_six_contact_time_by_tyre,
            "distance_query": {
                "sample_rate_hz": sample_rate_hz / distance_sample_stride,
                "sample_count": distance_sample_count,
                "robot_collision_geom_count": len(robot_geom_ids),
                "vehicle_and_underbody_collision_geom_count": len(obstacle_geom_ids),
                "distance_pair_evaluation_count_per_sample_average": distance_pair_evaluation_count / distance_sample_count if distance_sample_count else 0,
                "distance_pair_evaluation_count_total": distance_pair_evaluation_count,
                "minimum_signed_distance_overall": min_all,
                "minimum_signed_distance_by_platform": min_station,
                "samples": distance_frames,
                "limitations": "Discrete mj_geomDistance query at 10 Hz; contact manifold checked at 180 Hz. Neither is a continuous swept-volume guarantee.",
            },
            "final_platform_pose": pose_results,
        }
    finally:
        if sim is not None:
            sim.close()
        temporary_world.unlink(missing_ok=True)
        module.WORLD = original_world


def audit(
    simulation_script: Path = DEFAULT_SIM_SCRIPT,
    source_world: Path = DEFAULT_SOURCE_WORLD,
    trajectory_path: Path = DEFAULT_TRAJECTORY,
    base_frames_path: Path = DEFAULT_BASE_FRAMES,
) -> dict[str, Any]:
    base_frames = json.loads(base_frames_path.read_text(encoding="utf-8"))
    if not base_frames.get("all_checks_passed"):
        raise ValueError("candidate dual-platform base frames must pass first")
    source_rows = read_trajectory(trajectory_path)
    expected_target = {}
    for platform in base_frames["platforms"]:
        station = platform["station"]
        mapped = platform["candidate_vehicle_base_frame"]["origin_mm"]
        expected_target[station] = [
            7.15 + float(mapped[0]) / 1000.0,
            -1.8 + float(mapped[1]) / 1000.0,
            float(mapped[2]) / 1000.0,
        ]

    module = load_legacy_module(simulation_script)
    module.SOURCE = source_world
    baseline = replay(module, source_rows, 0.0, "legacy_rear_yaw_0", expected_target)
    candidate = replay(module, source_rows, math.pi, "cad_candidate_rear_yaw_pi", expected_target)

    trajectory_final = source_rows[-1]
    expected_final = {
        "front_x_m": expected_target["front"][0],
        "rear_x_m": expected_target["rear"][0],
        "platform_y_m": expected_target["front"][1],
    }
    checks = {
        "legacy_trajectory_has_361_states_over_12_seconds": len(source_rows) == 361 and abs(trajectory_final["time_s"] - 12.0) < 1e-9,
        "front_trajectory_endpoint_matches_candidate_base_frame_within_0_2mm": abs(trajectory_final["front_x_m"] - expected_final["front_x_m"]) <= 0.0002,
        "rear_trajectory_endpoint_matches_candidate_base_frame_within_0_2mm": abs(trajectory_final["rear_x_m"] - expected_final["rear_x_m"]) <= 0.0002,
        "both_legacy_and_candidate_replays_have_zero_unintended_underbody_contacts_at_180hz": (
            baseline["unintended_robot_to_underbody_contact_sample_count"] == 0
            and candidate["unintended_robot_to_underbody_contact_sample_count"] == 0
        ),
        "legacy_30hz_trajectory_matches_analytic_resampling_within_1e_9m": (
            baseline["source_trajectory_30hz_frame_consistency_max_m"] <= 1e-9
            and candidate["source_trajectory_30hz_frame_consistency_max_m"] <= 1e-9
        ),
        "candidate_rear_yaw_matches_recovered_base_frame_yaw": abs(candidate["rear_yaw_rad"] - math.pi) <= 1e-8,
        "candidate_replay_ends_with_six_rollers_on_each_tyre": candidate["all_four_tyres_have_six_final_roller_contacts"],
        "candidate_sampled_robot_to_vehicle_distances_remain_positive": (
            candidate["distance_query"]["minimum_signed_distance_overall"]["distance_m"] > 0.0
        ),
        "candidate_final_front_and_rear_positions_match_candidate_frames_within_0_2mm": all(
            max(abs(value) for value in candidate["final_platform_pose"][station]["position_residual_mm"]) <= 0.2
            for station in ("front", "rear")
        ),
    }
    return {
        "schema_version": "1.0",
        "status": "DISCRETE_KINEMATIC_INSERTION_REPLAY_PASSES_BOTH_REAR_YAW_CONVENTIONS_NOT_CONTINUOUS_INSERTION_VALIDATION" if all(checks.values()) else "INSERTION_FRAME_REPLAY_REQUIRES_REVIEW",
        "scope": "Replay of the archived 361-state plan 9-11 trajectory with the legacy rear yaw and with the candidate CAD rear yaw, while keeping all other trajectory states unchanged.",
        "source_files": {
            "simulation_script": str(simulation_script.resolve().relative_to(ROOT.resolve())),
            "source_world": str(source_world.resolve().relative_to(ROOT.resolve())),
            "trajectory_csv": str(trajectory_path.resolve().relative_to(ROOT.resolve())),
            "base_frame_report": str(base_frames_path.resolve().relative_to(ROOT.resolve())),
        },
        "candidate_base_frame_targets_m": expected_target,
        "trajectory": {
            "frame_count": len(source_rows),
            "duration_s": source_rows[-1]["time_s"],
            "front_start_x_m": source_rows[0]["front_x_m"],
            "rear_start_x_m": source_rows[0]["rear_x_m"],
            "front_final_x_m": trajectory_final["front_x_m"],
            "rear_final_x_m": trajectory_final["rear_x_m"],
            "front_final_insert_error_m": trajectory_final["front_insert_error_m"],
            "rear_final_insert_error_m": trajectory_final["rear_insert_error_m"],
        },
        "legacy_rear_yaw_replay": baseline,
        "cad_candidate_rear_yaw_replay": candidate,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "engineering_release": {
            "status": "NOT_RELEASED",
            "continuous_swept_volume": "NOT_VALIDATED",
            "underbody_oem_geometry": "PROVISIONAL_PROXY_MODELS",
            "collision_robot_geometry": "SIMPLIFIED_MUJOCO_BOX_CAPSULE_AND_CYLINDER_PROXIES",
            "base_cad_mesh_collision": "NOT_USED_AS_COLLISION_GEOMETRY",
            "force_controlled_actuation": "NOT_MODELLED",
            "vehicle_lifting_or_locking": "NOT_MODELLED",
        },
        "limitations": [
            "The comparison changes only the rear yaw. It replays the same archived x/y insertion and arm/extension progress values; it does not optimize a path.",
            "MuJoCo robot-to-underbody contact manifolds are checked at 180 Hz, six subdivisions per source frame; this remains a discrete collision screen, not a continuous swept-volume proof between samples.",
            "Signed geom distances are sampled at 10 Hz over the legacy model collision geoms; they use simplified car and robot proxies and exclude intended roller-to-tyre pairs.",
            "The detailed 508-mesh static screen remains a separate CAD proxy comparison; the legacy insertion world uses a simplified 620x384x90mm robot envelope and provisional underbody geoms.",
            "Six roller-to-tyre geom contacts per tire are kinematic/geometric contact markers, not proof of clamp force, tyre deformation, friction, structural strength, or lift capacity.",
            "No continuous actuator dynamics, perception, safety controller, physical robot survey, suspension travel, floor uncertainty or loaded test is included.",
        ],
        "engineering_status": {
            "P0-02": "PARTIAL",
            "ROB-01": "PARTIAL",
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
            "VEH-04": "BLOCKED",
            "INT-02": "PARTIAL",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulation-script", type=Path, default=DEFAULT_SIM_SCRIPT)
    parser.add_argument("--source-world", type=Path, default=DEFAULT_SOURCE_WORLD)
    parser.add_argument("--trajectory", type=Path, default=DEFAULT_TRAJECTORY)
    parser.add_argument("--base-frames", type=Path, default=DEFAULT_BASE_FRAMES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = audit(args.simulation_script, args.source_world, args.trajectory, args.base_frames)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output),
        "checks": report["checks"],
        "all_checks_passed": report["all_checks_passed"],
        "dense_contact_sample_rate_hz": report["cad_candidate_rear_yaw_replay"]["dense_contact_sampling_hz"],
        "dense_sampled_configurations": report["cad_candidate_rear_yaw_replay"]["dense_sampled_configurations"],
        "baseline_unintended_contact_samples": report["legacy_rear_yaw_replay"]["unintended_robot_to_underbody_contact_sample_count"],
        "candidate_unintended_contact_samples": report["cad_candidate_rear_yaw_replay"]["unintended_robot_to_underbody_contact_sample_count"],
        "candidate_final_contacts": report["cad_candidate_rear_yaw_replay"]["final_roller_contacts_per_tyre"],
        "candidate_minimum_sampled_distance_mm": report["cad_candidate_rear_yaw_replay"]["distance_query"]["minimum_signed_distance_overall"]["distance_mm"],
    }, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
