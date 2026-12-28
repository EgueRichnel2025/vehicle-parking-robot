#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Animate two kinematic pedestrian placeholders along the protected sidewalks.

The approach MJCF is read-only. This experiment derives a temporary copy in
which the two static pedestrian bodies are MuJoCo mocap bodies, then captures
RGB and geometry-derived pseudo-semantic masks at selected times.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
from typing import Any
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.simulation.pedestrian_motion import (
    PedestrianRoute,
    pedestrian_gait_angles,
    pedestrian_motion_state,
    sample_pedestrian_route,
)
from simulation.experiments.perception.capture_parking_robot_rgb_depth_segmentation_v1 import (
    semantic_class_for_geom_name,
)

SOURCE_SCENE = ROOT / "simulation/worlds/parking_robot_approach_scene_v1.xml"
DEFAULT_OUTPUT = ROOT / "simulation/results/pedestrian_sidewalk_animation_v1"
IMAGE_WIDTH = 480
IMAGE_HEIGHT = 360
DURATION_S = 10.0
TRAJECTORY_SAMPLE_PERIOD_S = 0.1
SNAPSHOT_TIMES_S = (0.0, 1.6, 3.2, 4.2, 5.8, 6.8, 8.4, 10.0)
CAMERAS = ("CAM_TOP", "CAM_MAIN")
SIDEWALK_BOUNDS_Y_M = (6.73, 8.37)

ROUTES = (
    PedestrianRoute(
        pedestrian_id="pedestrian_north_west",
        x_start_m=-7.8,
        x_end_m=-6.8,
        y_center_m=7.15,
        yaw_rad=0.15,
        cycle_period_s=DURATION_S,
        body_clearance_radius_m=0.20,
    ),
    PedestrianRoute(
        pedestrian_id="pedestrian_north_east",
        x_start_m=7.9,
        x_end_m=6.8,
        y_center_m=7.15,
        yaw_rad=math.pi - 0.15,
        cycle_period_s=DURATION_S,
        body_clearance_radius_m=0.20,
    ),
)

# Static sidewalk objects represented by simple 2D footprint proxies.
# Planters are axis-aligned boxes; poles/bollards/sign supports are circles.
STATIC_SIDEWALK_RECTANGLES = (
    ("planter_0", -9.35, 8.05, 0.72, 0.46),
    ("planter_1", -5.90, 8.05, 0.72, 0.46),
    ("planter_2", 5.90, 8.05, 0.72, 0.46),
    ("planter_3", 9.35, 8.05, 0.72, 0.46),
)
STATIC_SIDEWALK_CIRCLES = (
    ("bollard_0", -9.70, 6.75, 0.065),
    ("bollard_1", -8.80, 6.75, 0.065),
    ("bollard_2", 8.80, 6.75, 0.065),
    ("bollard_3", 9.70, 6.75, 0.065),
    ("light_pole_0", -8.90, 6.95, 0.055),
    ("light_pole_1", 0.00, 6.95, 0.055),
    ("light_pole_2", 8.90, 6.95, 0.055),
    ("wayfinding_post", 9.20, 8.60, 0.045),
)


def _distance_to_rectangle(x: float, y: float,
                           cx: float, cy: float,
                           half_x: float, half_y: float) -> float:
    dx = max(abs(x - cx) - half_x, 0.0)
    dy = max(abs(y - cy) - half_y, 0.0)
    return math.hypot(dx, dy)


def _static_obstacle_clearance(x: float, y: float, body_radius: float) -> tuple[float, str]:
    candidates: list[tuple[float, str]] = []
    for name, cx, cy, half_x, half_y in STATIC_SIDEWALK_RECTANGLES:
        candidates.append((
            _distance_to_rectangle(x, y, cx, cy, half_x, half_y) - body_radius,
            name,
        ))
    for name, cx, cy, radius in STATIC_SIDEWALK_CIRCLES:
        candidates.append((math.hypot(x - cx, y - cy) - body_radius - radius, name))
    return min(candidates, default=(math.inf, "none"))


def audit_route_clearance(routes: tuple[PedestrianRoute, ...] = ROUTES,
                           sample_period_s: float = 0.02) -> dict[str, Any]:
    """Check sampled body footprints against sidewalk limits and proxy furniture."""
    route_results = []
    global_min = math.inf
    for route in routes:
        states = sample_pedestrian_route(route, sample_period_s, DURATION_S)
        margins = []
        nearest_names = []
        max_speed = 0.0
        min_sidewalk_clearance = math.inf
        for state in states:
            furniture_gap, furniture_name = _static_obstacle_clearance(
                state.x_m, state.y_m, route.body_clearance_radius_m
            )
            sidewalk_gap = min(
                state.y_m - route.body_clearance_radius_m - route.sidewalk_y_min_m,
                route.sidewalk_y_max_m - state.y_m - route.body_clearance_radius_m,
            )
            margins.append(min(furniture_gap, sidewalk_gap))
            nearest_names.append(furniture_name if furniture_gap <= sidewalk_gap else "sidewalk_edge")
            max_speed = max(max_speed, state.speed_m_s)
            min_sidewalk_clearance = min(min_sidewalk_clearance, sidewalk_gap)
        min_gap = min(margins)
        global_min = min(global_min, min_gap)
        route_results.append({
            "pedestrian_id": route.pedestrian_id,
            "sample_count": len(states),
            "x_range_m": [min(s.x_m for s in states), max(s.x_m for s in states)],
            "y_range_m": [min(s.y_m for s in states), max(s.y_m for s in states)],
            "max_speed_m_s": max_speed,
            "minimum_sidewalk_edge_clearance_m": min_sidewalk_clearance,
            "minimum_proxy_obstacle_clearance_m": min_gap,
            "nearest_limiting_proxy": nearest_names[margins.index(min_gap)],
            "all_samples_within_sidewalk": all(
                route.sidewalk_y_min_m + route.body_clearance_radius_m - 1e-12 <= s.y_m <=
                route.sidewalk_y_max_m - route.body_clearance_radius_m + 1e-12
                for s in states
            ),
            "all_samples_clear_of_proxy_furniture": min_gap > 0.0,
        })
    return {
        "sample_period_s": sample_period_s,
        "duration_s": DURATION_S,
        "body_footprint_model": "horizontal_circle_proxy",
        "static_obstacle_model": "axis_aligned_planter_rectangles_and_circle_poles_bollards",
        "minimum_clearance_m": global_min,
        "routes": route_results,
        "all_clearance_checks_passed": all(
            route["all_samples_within_sidewalk"] and
            route["all_samples_clear_of_proxy_furniture"]
            for route in route_results
        ),
        "limitations": [
            "Clearance audit is 2D with a circular body-footprint proxy; it is not a full capsule/mesh collision test.",
            "The protected sidewalk bounds and obstacle dimensions are scene design inputs; they are not a code-compliance or safety certification.",
            "Pedestrians translate as mocap roots with simple one-axis arm/leg swing hinges; this visual gait proxy does not model foot placement, foot-ground contact, human biomechanics, intent or dynamic collision response.",
        ],
    }


def _derive_mocap_scene(mujoco: Any) -> tuple[Any, Any, Any, str]:
    """Build an ephemeral same-directory MJCF copy and load it without editing source."""
    source_bytes = SOURCE_SCENE.read_bytes()
    tree = ET.fromstring(source_bytes)
    for route in ROUTES:
        body = tree.find(f".//body[@name='{route.pedestrian_id}']")
        if body is None:
            raise ValueError(f"source scene is missing {route.pedestrian_id}")
        body.set("mocap", "true")
        body.set("pos", f"{route.x_start_m:.9f} {route.y_center_m:.9f} 0")
        body.set("quat", f"{math.cos(route.yaw_rad/2):.12f} 0 0 {math.sin(route.yaw_rad/2):.12f}")
        # Convert visual arm/leg geoms into hinged child bodies. The parent
        # remains mocap-controlled; the four limb joints are pose-driven only.
        for geom in list(body.findall("geom")):
            geom_name = geom.get("name", "")
            if "_leg_" not in geom_name and "_arm_" not in geom_name:
                continue
            limb_body = ET.Element("body", {
                "name": f"{geom_name}_articulated",
                "pos": geom.get("pos", "0 0 0"),
                "quat": geom.get("quat", "1 0 0 0"),
            })
            ET.SubElement(limb_body, "joint", {
                "name": f"{geom_name}_swing_hinge",
                "type": "hinge",
                "axis": "0 1 0",
                "range": "-0.65 0.65",
                "limited": "true",
                "damping": "0.05",
            })
            geom_attributes = {
                key: value for key, value in geom.attrib.items()
                if key not in ("pos", "quat")
            }
            ET.SubElement(limb_body, "geom", geom_attributes)
            body.remove(geom)
            body.append(limb_body)
    xml_bytes = ET.tostring(tree, encoding="utf-8", xml_declaration=True)
    with tempfile.NamedTemporaryFile(
        mode="wb", suffix=".xml", prefix=".pedestrian_motion_",
        dir=SOURCE_SCENE.parent, delete=False,
    ) as handle:
        handle.write(xml_bytes)
        temporary_path = Path(handle.name)
    try:
        model = mujoco.MjModel.from_xml_path(str(temporary_path))
        data = mujoco.MjData(model)
    finally:
        temporary_path.unlink(missing_ok=True)
    mocap_ids = {}
    limb_qpos_adrs = {}
    for route in ROUTES:
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, route.pedestrian_id)
        if body_id < 0:
            raise ValueError(f"derived scene is missing body {route.pedestrian_id}")
        mocap_id = int(model.body_mocapid[body_id])
        if mocap_id < 0:
            raise ValueError(f"{route.pedestrian_id} did not compile as a mocap body")
        mocap_ids[route.pedestrian_id] = mocap_id
        route_limb_addresses = {}
        for side in (-1, 1):
            for limb in ("leg", "arm"):
                geom_name = f"{route.pedestrian_id}_{limb}_{side}"
                joint_name = f"{geom_name}_swing_hinge"
                joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, joint_name)
                if joint_id < 0:
                    raise ValueError(f"derived scene is missing articulated joint {joint_name}")
                route_limb_addresses[f"{limb}_{side}"] = int(model.jnt_qposadr[joint_id])
        limb_qpos_adrs[route.pedestrian_id] = route_limb_addresses
    return model, data, mocap_ids, limb_qpos_adrs, hashlib.sha256(source_bytes).hexdigest()


def _set_pedestrian_states(
    data: Any,
    mocap_ids: dict[str, int],
    limb_qpos_adrs: dict[str, dict[str, int]],
    time_s: float,
) -> dict[str, Any]:
    states = {}
    for route in ROUTES:
        state = pedestrian_motion_state(route, time_s)
        direction_sign = 1 if state.vx_m_s >= 0.0 else -1
        gait = pedestrian_gait_angles(time_s, state.speed_m_s, direction_sign)
        mocap_id = mocap_ids[route.pedestrian_id]
        data.mocap_pos[mocap_id] = [state.x_m, state.y_m, state.z_m]
        data.mocap_quat[mocap_id] = [
            math.cos(state.yaw_rad / 2.0), 0.0, 0.0, math.sin(state.yaw_rad / 2.0)
        ]
        for limb_name, qpos_address in limb_qpos_adrs[route.pedestrian_id].items():
            data.qpos[qpos_address] = gait[limb_name]
        states[route.pedestrian_id] = {
            "motion": asdict(state),
            "gait_joint_angles_rad": gait,
        }
    return states


def _semantic_mask(mujoco: Any, model: Any, segmentation: np.ndarray) -> np.ndarray:
    geom_ids = segmentation[:, :, 0]
    mask = np.zeros(geom_ids.shape, dtype=np.uint8)
    for geom_id in np.unique(geom_ids):
        if geom_id < 0:
            continue
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(geom_id)) or ""
        mask[geom_ids == geom_id] = semantic_class_for_geom_name(name)
    return mask


def _pedestrian_instance_mask(mujoco: Any, model: Any,
                              segmentation: np.ndarray) -> np.ndarray:
    """Encode north-west pedestrian as 1, north-east as 2, other pixels as 0."""
    geom_ids = segmentation[:, :, 0]
    mask = np.zeros(geom_ids.shape, dtype=np.uint8)
    prefixes = {
        "pedestrian_north_west_": 1,
        "pedestrian_north_east_": 2,
    }
    for geom_id in np.unique(geom_ids):
        if geom_id < 0:
            continue
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(geom_id)) or ""
        for prefix, instance_id in prefixes.items():
            if name.startswith(prefix):
                mask[geom_ids == geom_id] = instance_id
                break
    return mask


def _clear_previous_exports(output_dir: Path) -> None:
    """Remove only files generated by this dataset, preserving unrelated files."""
    generated_names = {
        "pedestrian_trajectory_v1.csv",
        "pedestrian_animation_manifest_v1.json",
        "pedestrians_cam_top_v1.gif",
        "pedestrians_cam_main_v1.gif",
    }
    for name in generated_names:
        (output_dir / name).unlink(missing_ok=True)
    for camera_name in CAMERAS:
        prefix = camera_name.lower()
        for suffix in ("rgb.png", "semantic.png", "pedestrian_instances.png"):
            for path in output_dir.glob(f"{prefix}_*_{suffix}"):
                path.unlink(missing_ok=True)


def capture_animation(output_dir: Path, *, width: int = IMAGE_WIDTH,
                      height: int = IMAGE_HEIGHT) -> dict[str, Any]:
    if width < 32 or height < 32:
        raise ValueError("image dimensions must be at least 32 pixels")
    if not SOURCE_SCENE.is_file():
        raise FileNotFoundError(SOURCE_SCENE)
    try:
        import mujoco
    except ImportError as exc:  # pragma: no cover - depends on optional profile
        raise RuntimeError("MuJoCo is required; activate the optional physics profile") from exc

    model, data, mocap_ids, limb_qpos_adrs, source_hash = _derive_mocap_scene(mujoco)
    output_dir.mkdir(parents=True, exist_ok=True)
    _clear_previous_exports(output_dir)
    clearance_audit = audit_route_clearance()
    samples = []
    trajectory_rows = []
    for route in ROUTES:
        for state in sample_pedestrian_route(route, TRAJECTORY_SAMPLE_PERIOD_S, DURATION_S):
            clearance, obstacle = _static_obstacle_clearance(
                state.x_m, state.y_m, route.body_clearance_radius_m
            )
            direction_sign = 1 if state.vx_m_s >= 0.0 else -1
            gait = pedestrian_gait_angles(state.time_s, state.speed_m_s, direction_sign)
            trajectory_rows.append({
                **asdict(state),
                **{f"gait_{name}_angle_rad": value for name, value in gait.items()},
                "nearest_static_proxy": obstacle,
                "static_proxy_clearance_m": clearance,
                "sidewalk_min_y_m": route.sidewalk_y_min_m,
                "sidewalk_max_y_m": route.sidewalk_y_max_m,
            })

    renderer = mujoco.Renderer(model, height=height, width=width)
    try:
        for time_s in SNAPSHOT_TIMES_S:
            state_map = _set_pedestrian_states(data, mocap_ids, limb_qpos_adrs, time_s)
            mujoco.mj_forward(model, data)
            for camera_name in CAMERAS:
                stem = f"{camera_name.lower()}_{time_s:04.1f}s".replace(".", "p")
                renderer.update_scene(data, camera=camera_name)
                rgb = np.asarray(renderer.render(), dtype=np.uint8)
                if rgb.shape != (height, width, 3):
                    raise RuntimeError(f"unexpected RGB shape for {camera_name}: {rgb.shape}")
                rgb_path = output_dir / f"{stem}_rgb.png"
                Image.fromarray(rgb).save(rgb_path)

                renderer.enable_segmentation_rendering()
                renderer.update_scene(data, camera=camera_name)
                segmentation = np.asarray(renderer.render(), dtype=np.int32)
                renderer.disable_segmentation_rendering()
                semantic = _semantic_mask(mujoco, model, segmentation)
                semantic_path = output_dir / f"{stem}_semantic.png"
                Image.fromarray(semantic).save(semantic_path)
                instance_mask = _pedestrian_instance_mask(mujoco, model, segmentation)
                instance_path = output_dir / f"{stem}_pedestrian_instances.png"
                Image.fromarray(instance_mask).save(instance_path)
                counts = {
                    str(int(class_id)): int((semantic == class_id).sum())
                    for class_id in np.unique(semantic)
                }
                instance_counts = {
                    route.pedestrian_id: int((instance_mask == index).sum())
                    for index, route in enumerate(ROUTES, start=1)
                }
                pedestrian_pixels = int((semantic == 4).sum())
                samples.append({
                    "sample_id": stem,
                    "time_s": time_s,
                    "camera_name": camera_name,
                    "rgb_file": rgb_path.name,
                    "semantic_mask_file": semantic_path.name,
                    "pedestrian_instance_mask_file": instance_path.name,
                    "image_shape": [height, width],
                    "pedestrian_semantic_pixels": pedestrian_pixels,
                    "pedestrian_instance_pixel_counts": instance_counts,
                    "semantic_class_pixel_counts": counts,
                    "pedestrian_states": state_map,
                    "visible_pedestrian_labels": pedestrian_pixels > 0,
                    "both_pedestrians_visible": all(count > 0 for count in instance_counts.values()),
                })
    finally:
        renderer.close()

    animation_files = {}
    for camera_name in CAMERAS:
        camera_samples = [sample for sample in samples if sample["camera_name"] == camera_name]
        camera_samples.sort(key=lambda sample: sample["time_s"])
        frames = [Image.open(output_dir / sample["rgb_file"]).convert("RGB")
                  for sample in camera_samples]
        durations_ms = []
        for index, sample in enumerate(camera_samples):
            if index + 1 < len(camera_samples):
                interval_s = camera_samples[index + 1]["time_s"] - sample["time_s"]
            else:
                interval_s = camera_samples[-1]["time_s"] - camera_samples[-2]["time_s"]
            durations_ms.append(max(250, int(round(interval_s * 300.0))))
        gif_name = f"pedestrians_{camera_name.lower()}_v1.gif"
        frames[0].save(
            output_dir / gif_name,
            save_all=True,
            append_images=frames[1:],
            duration=durations_ms,
            loop=0,
            disposal=2,
            optimize=True,
        )
        for frame in frames:
            frame.close()
        animation_files[camera_name] = gif_name

    csv_path = output_dir / "pedestrian_trajectory_v1.csv"
    if not trajectory_rows:
        raise RuntimeError("no pedestrian trajectory rows were generated")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(trajectory_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(trajectory_rows)

    manifest = {
        "schema_version": 1,
        "dataset": "protected_sidewalk_pedestrian_kinematic_animation_v1",
        "status": "KINEMATIC_MOCAP_PLACEHOLDERS_NOT_HUMAN_GAIT_OR_COLLISION_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "mujoco_version": mujoco.__version__,
        "duration_s": DURATION_S,
        "trajectory_sample_period_s": TRAJECTORY_SAMPLE_PERIOD_S,
        "snapshot_times_s": list(SNAPSHOT_TIMES_S),
        "cameras": list(CAMERAS),
        "image_width_px": width,
        "image_height_px": height,
        "routes": [asdict(route) for route in ROUTES],
        "articulated_limb_joint_count": sum(len(v) for v in limb_qpos_adrs.values()),
        "limb_motion_model": {
            "cadence_hz": 1.6,
            "maximum_leg_swing_rad": 0.35,
            "maximum_arm_swing_rad": 0.20,
            "amplitude_scales_with_speed": True,
            "direction_reverses_gait_phase": True,
            "description": "alternating 1-DOF hinge swing for left/right arms and legs; kinematic pose only",
        },
        "clearance_audit": clearance_audit,
        "semantic_classes": {
            "4": "pedestrian_or_driver",
            "8": "visualization_overlay_ignore",
            "annotation_method": "MuJoCo geometry ID to known MJCF geometry-name mapping",
        },
        "pedestrian_instance_ids": {
            "0": "background_or_other_geometry",
            "1": "pedestrian_north_west",
            "2": "pedestrian_north_east",
            "annotation_method": "exact pedestrian geometry-name prefix mapping",
        },
        "sample_count": len(samples),
        "samples": samples,
        "trajectory_csv": csv_path.name,
        "animations": animation_files,
        "limitations": [
            "Pedestrians are moved as whole-body mocap placeholders; their limbs do not articulate and no gait/foot-ground contact is modelled.",
            "Mocap snapshots call mj_forward without advancing physical time or collision response.",
            "The clearance audit uses a circular 2D body proxy and approximate static furniture footprints, not full 3D collision geometry.",
            "The pedestrian semantic mask is derived from known geometry IDs and names; it is not a visual detector prediction or independent ground truth.",
            "All route and sidewalk dimensions are simulation design inputs and are not evidence of pedestrian safety compliance.",
        ],
    }
    manifest_path = output_dir / "pedestrian_animation_manifest_v1.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--width", type=int, default=IMAGE_WIDTH)
    parser.add_argument("--height", type=int, default=IMAGE_HEIGHT)
    args = parser.parse_args()
    result = capture_animation(args.output_dir, width=args.width, height=args.height)
    print(json.dumps({
        "output_dir": str(args.output_dir),
        "samples": result["sample_count"],
        "source_sha256": result["source_scene_sha256"],
        "minimum_proxy_clearance_m": result["clearance_audit"]["minimum_clearance_m"],
        "all_clearance_checks_passed": result["clearance_audit"]["all_clearance_checks_passed"],
        "all_samples_show_pedestrians": all(s["visible_pedestrian_labels"] for s in result["samples"]),
        "both_pedestrians_visible_all_samples": all(s["both_pedestrians_visible"] for s in result["samples"]),
    }, indent=2))


if __name__ == "__main__":
    main()
