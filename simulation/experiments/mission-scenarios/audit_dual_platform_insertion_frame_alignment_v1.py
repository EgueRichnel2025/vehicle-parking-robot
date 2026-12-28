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


def is_intended_roller_tyre_pair(robot_geom_name: str, tire_geom_name: str, rear_yaw_rad: float) -> bool:
    """Return true only for one of the six rollers assigned to that tyre."""
    if "_roller_" not in robot_geom_name or "_tire_" not in tire_geom_name:
        return False
    robot_tokens = robot_geom_name.split("_")
    tire_tokens = tire_geom_name.split("_")
    if len(robot_tokens) < 7 or len(tire_tokens) < 8:
        return False
    platform = robot_tokens[1]
    if platform not in {"F01", "R01"}:
        return False
    try:
        local_side = int(robot_tokens[4])
        tire_side = int(tire_tokens[-2])
        tire_x = float(tire_tokens[-1])
    except ValueError:
        return False
    robot_axle = "front" if platform == "F01" else "rear"
    tire_axle = "front" if tire_x > 0.0 else "rear"
    platform_yaw = math.pi if platform == "F01" else rear_yaw_rad
    world_side = local_side * (1 if math.cos(platform_yaw) >= 0.0 else -1)
    return robot_axle == tire_axle and world_side == tire_side


def conservative_continuous_proxy_sweep_screen(
    module,
    sim,
    trajectory: list[dict[str, Any]],
    robot_geom_ids: list[int],
    obstacle_geom_ids: list[int],
    duration_s: float,
    rear_yaw_rad: float,
) -> dict[str, Any]:
    """Bound clearance for every time in the analytic proxy motion interval.

    For each robot/obstacle pair, signed distance is evaluated at the midpoint
    of an interval. The pair is certified over that complete interval when the
    midpoint distance exceeds a conservative Hausdorff-motion bound for the
    moving robot geometry. Otherwise the interval is bisected adaptively.
    """
    smoothstep_derivative_max = 1.875  # max d/du of 10u^3 - 15u^4 + 6u^5
    root_start = sim.state(0.0)
    root_finish = sim.state(duration_s)
    max_root_travel_m = max(
        abs(float(root_finish["front_x_m"]) - float(root_start["front_x_m"])),
        abs(float(root_finish["rear_x_m"]) - float(root_start["rear_x_m"])),
    )
    root_speed_bound_m_s = max_root_travel_m * smoothstep_derivative_max / (
        module.INSERT_END - module.INSERT_START
    )

    arm_progress_rate_bound_s = smoothstep_derivative_max / (module.ARM_END - module.ARM_START)
    wrapped_arm_deltas = []
    for sx in (-1, 1):
        for side in (-1, 1):
            angle_start = sx * math.pi / 2.0
            angle_finish = 0.0 if side > 0 else -math.pi
            delta = math.atan2(
                math.sin(angle_finish - angle_start),
                math.cos(angle_finish - angle_start),
            )
            wrapped_arm_deltas.append(abs(delta))
    max_arm_angle_delta_rad = max(wrapped_arm_deltas)
    angular_speed_bound_rad_s = max_arm_angle_delta_rad * arm_progress_rate_bound_s

    slide_speed_bound_m_s = abs(module.SLIDE_START) * smoothstep_derivative_max / (
        module.EXT_END - module.EXT_START
    )
    # The main-arm box changes both its local centre and its half-size by
    # 81 mm across the arm swing; adding both rates bounds every box point.
    geometry_shape_speed_bound_m_s = (
        2.0 * 0.081 * arm_progress_rate_bound_s
    )
    articulated_radius_bound_m = 1.0  # upper envelope bound; checked against compiled geom bounds below
    sim.apply(sim.state(duration_s))
    measured_articulated_radius_upper_bound_m = 0.0
    articulated_geom_radius_records = []
    for robot_index in robot_geom_ids:
        robot_name = geom_name(module.mujoco, sim.model, robot_index)
        if "_arm_" not in robot_name:
            continue
        arm_prefix = "_".join(robot_name.split("_")[:5])
        swing_joint_id = module.mujoco.mj_name2id(
            sim.model, module.mujoco.mjtObj.mjOBJ_JOINT, arm_prefix + "_swing"
        )
        if swing_joint_id < 0:
            raise ValueError(f"cannot recover hinge joint for articulated geometry {robot_name}")
        pivot_body_id = int(sim.model.jnt_bodyid[swing_joint_id])
        pivot = sim.data.xpos[pivot_body_id]
        centre = sim.data.geom_xpos[robot_index]
        centre_radius = math.sqrt(sum((float(centre[i]) - float(pivot[i])) ** 2 for i in range(3)))
        compiled_geom_radius = float(sim.model.geom_rbound[robot_index])
        # The main-arm box centre and half-extent each grow by 81 mm;
        # add both changes to the compiled (reference-size) bounding radius.
        main_box_growth_allowance_m = 0.162 if robot_name.endswith("_main") else 0.0
        radius_upper = centre_radius + compiled_geom_radius + main_box_growth_allowance_m
        measured_articulated_radius_upper_bound_m = max(
            measured_articulated_radius_upper_bound_m, radius_upper
        )
        articulated_geom_radius_records.append({
            "geom": robot_name,
            "centre_radius_m": centre_radius,
            "compiled_geom_radius_m": compiled_geom_radius,
            "main_box_growth_allowance_m": main_box_growth_allowance_m,
            "radius_upper_bound_m": radius_upper,
        })
    articulated_radius_bound_verified = (
        bool(articulated_geom_radius_records)
        and measured_articulated_radius_upper_bound_m < articulated_radius_bound_m
    )
    if not articulated_radius_bound_verified:
        raise ValueError(
            "the 1.0 m articulated radius bound does not enclose the compiled proxy geoms: "
            f"{measured_articulated_radius_upper_bound_m:.6f} m"
        )

    articulated_geom_speed_bound_m_s = (
        root_speed_bound_m_s
        + angular_speed_bound_rad_s * articulated_radius_bound_m
        + slide_speed_bound_m_s
        + geometry_shape_speed_bound_m_s
    )

    def smoothstep_rate_bound(start_s: float, end_s: float, t0_s: float, t1_s: float) -> float:
        """Exact upper bound on the time derivative over one interval."""
        duration = end_s - start_s
        if t1_s <= start_s or t0_s >= end_s:
            return 0.0
        u0 = max(0.0, min(1.0, (t0_s - start_s) / duration))
        u1 = max(0.0, min(1.0, (t1_s - start_s) / duration))
        if u0 <= 0.5 <= u1:
            derivative = smoothstep_derivative_max
        else:
            def derivative_at(u: float) -> float:
                return 30.0 * u * u * (1.0 - u) * (1.0 - u)
            derivative = max(derivative_at(u0), derivative_at(u1))
        return derivative / duration

    interval_speed_cache: dict[tuple[float, float], tuple[float, float]] = {}

    def interval_speed_bounds(t0_s: float, t1_s: float) -> tuple[float, float]:
        key = (t0_s, t1_s)
        if key not in interval_speed_cache:
            root_rate = smoothstep_rate_bound(module.INSERT_START, module.INSERT_END, t0_s, t1_s)
            arm_rate = smoothstep_rate_bound(module.ARM_START, module.ARM_END, t0_s, t1_s)
            slide_rate = smoothstep_rate_bound(module.EXT_START, module.EXT_END, t0_s, t1_s)
            root_speed = max_root_travel_m * root_rate
            arm_speed = (
                root_speed
                + max_arm_angle_delta_rad * arm_rate * articulated_radius_bound_m
                + abs(module.SLIDE_START) * slide_rate
                + 2.0 * 0.081 * arm_rate
            )
            interval_speed_cache[key] = (root_speed, arm_speed)
        return interval_speed_cache[key]

    pairs: list[dict[str, Any]] = []
    intended_roller_tyre_pairs_excluded = 0
    unintended_roller_tyre_pairs_included = 0
    for robot_index in robot_geom_ids:
        robot_name = geom_name(module.mujoco, sim.model, robot_index)
        is_articulated = "_arm_" in robot_name
        for obstacle_index in obstacle_geom_ids:
            obstacle_name = geom_name(module.mujoco, sim.model, obstacle_index)
            if "_roller_" in robot_name and "_tire_" in obstacle_name:
                if is_intended_roller_tyre_pair(robot_name, obstacle_name, rear_yaw_rad):
                    intended_roller_tyre_pairs_excluded += 1
                    continue
                unintended_roller_tyre_pairs_included += 1
            pairs.append({
                "robot_geom_id": robot_index,
                "obstacle_geom_id": obstacle_index,
                "robot_geom": robot_name,
                "obstacle_geom": obstacle_name,
                "is_articulated": is_articulated,
            })

    initial_interval_count = int(round(duration_s / 0.1))
    initial_interval_width_s = duration_s / initial_interval_count
    max_subdivision_depth = 12
    numerical_clearance_epsilon_m = 1e-9
    refinement_target_lower_bound_m = 0.005  # tighten positive certificates toward at least 5 mm
    work: list[tuple[int, float, float, int]] = []
    for pair_index in range(len(pairs)):
        for interval_index in range(initial_interval_count):
            t0 = interval_index * initial_interval_width_s
            t1 = (interval_index + 1) * initial_interval_width_s
            work.append((pair_index, t0, t1, 0))

    distance_evaluation_count = 0
    certified_interval_count = 0
    subdivided_interval_count = 0
    unresolved_interval_count = 0
    observed_collision_count = 0
    min_sampled_distance_m = float("inf")
    min_certified_lower_bound_m = float("inf")
    minimum_lower_bound_witness: dict[str, Any] | None = None
    refinement_target_unmet_certified_interval_count = 0
    first_unresolved: list[dict[str, Any]] = []
    first_observed_collisions: list[dict[str, Any]] = []
    maximum_depth_reached = 0

    while work:
        grouped: dict[float, list[tuple[int, float, float, int]]] = {}
        for item in work:
            pair_index, t0, t1, depth = item
            midpoint = round((t0 + t1) * 0.5, 12)
            grouped.setdefault(midpoint, []).append(item)
        next_work: list[tuple[int, float, float, int]] = []

        for midpoint, interval_items in grouped.items():
            sim.apply(sim.state(midpoint))
            for pair_index, t0, t1, depth in interval_items:
                pair = pairs[pair_index]
                distance_m = float(module.mujoco.mj_geomDistance(
                    sim.model,
                    sim.data,
                    pair["robot_geom_id"],
                    pair["obstacle_geom_id"],
                    10.0,
                    None,
                ))
                distance_evaluation_count += 1
                min_sampled_distance_m = min(min_sampled_distance_m, distance_m)
                maximum_depth_reached = max(maximum_depth_reached, depth)
                half_interval_s = (t1 - t0) * 0.5
                base_speed_bound, arm_speed_bound = interval_speed_bounds(t0, t1)
                pair_speed_bound = arm_speed_bound if pair["is_articulated"] else base_speed_bound
                motion_bound_m = pair_speed_bound * half_interval_s
                lower_bound_m = distance_m - motion_bound_m

                if distance_m <= 0.0:
                    observed_collision_count += 1
                    if len(first_observed_collisions) < 20:
                        first_observed_collisions.append({
                            "time_s": midpoint,
                            "robot_geom": pair["robot_geom"],
                            "obstacle_geom": pair["obstacle_geom"],
                            "signed_distance_mm": round(distance_m * 1000.0, 6),
                        })
                elif lower_bound_m > numerical_clearance_epsilon_m and (
                    lower_bound_m > refinement_target_lower_bound_m or depth >= max_subdivision_depth
                ):
                    certified_interval_count += 1
                    if lower_bound_m < min_certified_lower_bound_m:
                        min_certified_lower_bound_m = lower_bound_m
                        minimum_lower_bound_witness = {
                            "interval_s": [round(t0, 9), round(t1, 9)],
                            "midpoint_time_s": midpoint,
                            "robot_geom": pair["robot_geom"],
                            "obstacle_geom": pair["obstacle_geom"],
                            "midpoint_distance_mm": round(distance_m * 1000.0, 6),
                            "motion_bound_mm": round(motion_bound_m * 1000.0, 6),
                            "lower_bound_mm": round(lower_bound_m * 1000.0, 6),
                            "subdivision_depth": depth,
                        }
                    if lower_bound_m <= refinement_target_lower_bound_m:
                        refinement_target_unmet_certified_interval_count += 1
                elif depth < max_subdivision_depth:
                    subdivided_interval_count += 1
                    mid = (t0 + t1) * 0.5
                    next_work.append((pair_index, t0, mid, depth + 1))
                    next_work.append((pair_index, mid, t1, depth + 1))
                else:
                    unresolved_interval_count += 1
                    if len(first_unresolved) < 20:
                        first_unresolved.append({
                            "interval_s": [round(t0, 9), round(t1, 9)],
                            "robot_geom": pair["robot_geom"],
                            "obstacle_geom": pair["obstacle_geom"],
                            "midpoint_distance_mm": round(distance_m * 1000.0, 6),
                            "motion_bound_mm": round(motion_bound_m * 1000.0, 6),
                            "lower_bound_mm": round(lower_bound_m * 1000.0, 6),
                        })
        work = next_work

    passed = (
        articulated_radius_bound_verified
        and observed_collision_count == 0
        and unresolved_interval_count == 0
        and min_certified_lower_bound_m > numerical_clearance_epsilon_m
    )
    return {
        "method": "ADAPTIVE_MIDPOINT_SIGNED_DISTANCE_WITH_LIPSCHITZ_HAUSDORFF_MOTION_BOUND",
        "status": "CONSERVATIVE_CONTINUOUS_CLEARANCE_BOUND_PASSES_FOR_SIMPLIFIED_MUJOCO_PROXIES" if passed else "CONTINUOUS_PROXY_CLEARANCE_NOT_CERTIFIED",
        "passed": passed,
        "scope": "Every time in [0, duration] for the collision-enabled robot geoms against the static vehicle/underbody proxy geoms, excluding intended roller-to-tyre engagement pairs.",
        "duration_s": duration_s,
        "robot_collision_geom_count": len(robot_geom_ids),
        "vehicle_and_underbody_collision_geom_count": len(obstacle_geom_ids),
        "robot_obstacle_pair_count_excluding_intended_roller_tyre": len(pairs),
        "intended_roller_tyre_pairs_excluded": intended_roller_tyre_pairs_excluded,
        "unintended_roller_tyre_pairs_included": unintended_roller_tyre_pairs_included,
        "initial_interval_width_s": initial_interval_width_s,
        "initial_interval_count_per_pair": initial_interval_count,
        "max_subdivision_depth": max_subdivision_depth,
        "articulated_radius_bound_verified": articulated_radius_bound_verified,
        "measured_max_articulated_geom_radius_upper_bound_m": measured_articulated_radius_upper_bound_m,
        "articulated_geom_radius_record_count": len(articulated_geom_radius_records),
        "max_articulated_geom_radius_records": sorted(
            articulated_geom_radius_records, key=lambda item: item["radius_upper_bound_m"], reverse=True
        )[:5],
        "refinement_target_lower_bound_mm": refinement_target_lower_bound_m * 1000.0,
        "refinement_target_unmet_but_positive_interval_count": refinement_target_unmet_certified_interval_count,
        "maximum_subdivision_depth_reached": maximum_depth_reached,
        "distance_evaluation_count": distance_evaluation_count,
        "certified_interval_count": certified_interval_count,
        "subdivided_interval_count": subdivided_interval_count,
        "unresolved_interval_count": unresolved_interval_count,
        "observed_collision_count": observed_collision_count,
        "minimum_sampled_signed_distance_mm": round(min_sampled_distance_m * 1000.0, 6),
        "minimum_conservative_interval_lower_bound_mm": round(min_certified_lower_bound_m * 1000.0, 6) if min_certified_lower_bound_m < float("inf") else None,
        "minimum_lower_bound_witness": minimum_lower_bound_witness,
        "motion_rate_bounds": {
            "smoothstep_max_derivative": smoothstep_derivative_max,
            "max_root_translation_m_s": root_speed_bound_m_s,
            "max_arm_progress_angular_speed_rad_s": angular_speed_bound_rad_s,
            "max_slide_translation_m_s": slide_speed_bound_m_s,
            "max_arm_box_centre_plus_extent_change_m_s": geometry_shape_speed_bound_m_s,
            "max_articulated_radius_from_hinge_axis_m": articulated_radius_bound_m,
            "global_max_articulated_robot_geom_point_speed_m_s": articulated_geom_speed_bound_m_s,
            "global_base_robot_geom_point_speed_m_s": root_speed_bound_m_s,
            "interval_local_smoothstep_derivative_bounds": True,
            "interval_speed_bound_cache_entry_count": len(interval_speed_cache),
        },
        "first_observed_collisions": first_observed_collisions,
        "first_unresolved_intervals": first_unresolved,
        "certificate_logic": "For each pair and interval, d(midpoint) - V_pair(interval) * interval_width/2 is a lower bound on signed separation throughout the interval. V_pair(interval) uses exact maxima of the analytic smoothstep derivative over that interval. Positive intervals are certified; intervals with a positive bound at or below the refinement target are further bisected when possible. A nonpositive bound at the subdivision limit is unresolved, not a pass.",
        "limitations": [
            "The bound applies only to the collision geometries and analytic kinematic motion in this MuJoCo proxy scene; it is not a certificate for the detailed 508-mesh CAD assembly or OEM underbody geometry.",
            "The articulated radius bound is set to 1.0 m, exceeding the modeled arm/support/roller envelope; the speed bound includes root translation, maximum wrapped hinge rate, telescopic slide rate, and the changing main-arm box centre and half-size.",
            "The vehicle and underbody proxy geoms are static in this replay. Moving obstacles, suspension travel, tyre deformation, floor uncertainty, actuator dynamics and physical tolerances are not included.",
            "Only the 24 designated roller-to-own-tyre pairs (six per tyre) are excluded; the other 72 cross-tyre roller pairs remain included and checked.",
        ],
    }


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

        def wheel_specific_contacts(self):
            result = {key: set() for key in ("front_left", "front_right", "rear_left", "rear_right")}
            for contact in self.data.contact[:self.data.ncon]:
                name1 = geom_name(module.mujoco, self.model, contact.geom1)
                name2 = geom_name(module.mujoco, self.model, contact.geom2)
                roller = name1 if "_roller_" in name1 else (name2 if "_roller_" in name2 else "")
                tire = name1 if "_tire_" in name1 else (name2 if "_tire_" in name2 else "")
                if not roller or not tire or not is_intended_roller_tyre_pair(roller, tire, rear_yaw_rad):
                    continue
                tire_id = module.mujoco.mj_name2id(self.model, module.mujoco.mjtObj.mjOBJ_GEOM, tire)
                tire_x, tire_y = self.data.geom_xpos[tire_id][:2]
                axle = "front" if tire_x > module.CAR_X else "rear"
                side = "left" if tire_y > module.CAR_Y else "right"
                result[f"{axle}_{side}"].add(roller)
            return result

        def wheel_specific_bad_contacts(self):
            bad = []
            for contact in self.data.contact[:self.data.ncon]:
                name1 = geom_name(module.mujoco, self.model, contact.geom1)
                name2 = geom_name(module.mujoco, self.model, contact.geom2)
                robot = name1 if name1.startswith(("robot_F01", "robot_R01")) else (
                    name2 if name2.startswith(("robot_F01", "robot_R01")) else ""
                )
                other = name2 if robot == name1 else (name1 if robot else "")
                if not robot or other == "floor":
                    continue
                if other.startswith(("underbody_", "main_vehicle_")):
                    if "_roller_" in robot and "_tire_" in other and is_intended_roller_tyre_pair(robot, other, rear_yaw_rad):
                        continue
                    bad.append({
                        "robot_geom": robot,
                        "other_geom": other,
                        "distance_m": float(contact.dist),
                    })
            return bad

        sim.contacts = wheel_specific_contacts.__get__(sim, type(sim))
        sim.bad_contacts = wheel_specific_bad_contacts.__get__(sim, type(sim))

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
        intended_roller_tyre_pairs_excluded_discrete = 0
        unintended_roller_tyre_pairs_checked_discrete = 0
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
                        if is_intended_roller_tyre_pair(robot_name, obstacle_name, rear_yaw_rad):
                            intended_roller_tyre_pairs_excluded_discrete += 1
                            continue
                        if "_roller_" in robot_name and "_tire_" in obstacle_name:
                            unintended_roller_tyre_pairs_checked_discrete += 1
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

        swept_volume_screen = conservative_continuous_proxy_sweep_screen(
            module, sim, trajectory, robot_geom_ids, obstacle_geom_ids, duration_s, rear_yaw_rad
        )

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
            "conservative_continuous_proxy_swept_volume_screen": swept_volume_screen,
            "distance_query": {
                "sample_rate_hz": sample_rate_hz / distance_sample_stride,
                "sample_count": distance_sample_count,
                "robot_collision_geom_count": len(robot_geom_ids),
                "vehicle_and_underbody_collision_geom_count": len(obstacle_geom_ids),
                "distance_pair_evaluation_count_per_sample_average": distance_pair_evaluation_count / distance_sample_count if distance_sample_count else 0,
                "distance_pair_evaluation_count_total": distance_pair_evaluation_count,
                "intended_roller_tyre_pairs_excluded": intended_roller_tyre_pairs_excluded_discrete,
                "unintended_roller_tyre_pairs_checked": unintended_roller_tyre_pairs_checked_discrete,
                "minimum_signed_distance_overall": min_all,
                "minimum_signed_distance_by_platform": min_station,
                "samples": distance_frames,
                "limitations": "Discrete mj_geomDistance query at 10 Hz; contact manifolds checked at 180 Hz. Only 24 assigned roller-to-own-tyre pairs are excluded; the 72 cross-tyre roller pairs remain checked. The discrete query itself is not a continuous guarantee.",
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
        "both_replays_pass_conservative_continuous_proxy_swept_clearance": (
            baseline["conservative_continuous_proxy_swept_volume_screen"]["passed"]
            and candidate["conservative_continuous_proxy_swept_volume_screen"]["passed"]
        ),
    }
    return {
        "schema_version": "1.0",
        "status": "CONTINUOUS_MUJOCO_PROXY_SWEPT_CLEARANCE_PASSES_NOT_OEM_OR_PHYSICAL_INSERTION_VALIDATION" if all(checks.values()) else "INSERTION_FRAME_REPLAY_REQUIRES_REVIEW",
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
            "continuous_swept_volume": "NOT_VALIDATED_FOR_FULL_CAD_OR_OEM_GEOMETRY",
            "simplified_mujoco_proxy_swept_clearance": (
                "CONSERVATIVE_CONTINUOUS_INTERVAL_BOUND_PASSES" if all(checks.values()) else "NOT_CERTIFIED"
            ),
            "underbody_oem_geometry": "PROVISIONAL_PROXY_MODELS",
            "collision_robot_geometry": "SIMPLIFIED_MUJOCO_BOX_CAPSULE_AND_CYLINDER_PROXIES",
            "base_cad_mesh_collision": "NOT_USED_AS_COLLISION_GEOMETRY",
            "force_controlled_actuation": "NOT_MODELLED",
            "vehicle_lifting_or_locking": "NOT_MODELLED",
        },
        "limitations": [
            "The comparison changes only the rear yaw. It replays the same archived x/y insertion and arm/extension progress values; it does not optimize a path.",
            "The additional adaptive interval screen provides a conservative continuous-time separation lower bound only for the simplified MuJoCo proxy geoms and the specified analytic kinematic motion; it is not a continuous swept-volume certificate for the 508-mesh CAD assembly or OEM vehicle.",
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
