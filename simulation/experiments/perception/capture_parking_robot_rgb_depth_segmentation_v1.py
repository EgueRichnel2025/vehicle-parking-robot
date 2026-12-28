#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Capture RGB, metric depth and geom-ID segmentation from existing robot cameras.

The source MJCF is read-only. The capture applies three explicit kinematic
snapshots to a fresh MjData instance; no dynamics or control validation occurs.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import sys
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SOURCE_SCENE = ROOT / "simulation/worlds/parking_robot_approach_scene_v1.xml"
WIDTH = 320
HEIGHT = 240
MAX_DEPTH_M = 8.0
VEHICLE_POSE = (7.15, -1.80, 0.0)
CAMERAS = (
    ("front", "CAM_ROBOT_FRONT_SENSOR"),
    ("rear", "CAM_ROBOT_REAR_SENSOR"),
)
SNAPSHOTS = (
    {
        "name": "waiting",
        "time_s": 0.0,
        "front_pose": (10.25, -1.95, math.pi + math.radians(1.5)),
        "rear_pose": (3.70, -1.65, -math.radians(1.5)),
    },
    {
        "name": "coarse_alignment",
        "time_s": 5.6,
        "front_pose": (9.92, -1.82, math.pi + math.radians(0.2)),
        "rear_pose": (4.38, -1.78, -math.radians(0.2)),
    },
    {
        "name": "prealigned",
        "time_s": 7.3,
        "front_pose": (9.90, -1.80, math.pi),
        "rear_pose": (4.40, -1.80, 0.0),
    },
)


def _repo_root() -> Path:
    return ROOT


def _joint_qpos_address(mujoco: Any, model: Any, name: str) -> int:
    jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
    if jid < 0:
        raise ValueError(f"scene is missing required free joint {name!r}")
    return int(model.jnt_qposadr[jid])


def _camera_id(mujoco: Any, model: Any, name: str) -> int:
    cid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, name)
    if cid < 0:
        raise ValueError(f"scene is missing required camera {name!r}")
    return int(cid)


def _set_free_pose(mujoco: Any, model: Any, data: Any, joint_name: str,
                   pose: tuple[float, float, float]) -> None:
    address = _joint_qpos_address(mujoco, model, joint_name)
    x_m, y_m, yaw_rad = pose
    if not all(math.isfinite(value) for value in pose):
        raise ValueError(f"non-finite pose for {joint_name}")
    data.qpos[address:address + 7] = (
        x_m, y_m, 0.0,
        math.cos(yaw_rad / 2.0), 0.0, 0.0, math.sin(yaw_rad / 2.0),
    )


def _camera_intrinsics(width: int, height: int, fovy_deg: float) -> dict[str, float]:
    fovy = math.radians(float(fovy_deg))
    focal = (height / 2.0) / math.tan(fovy / 2.0)
    return {
        "fx_px": focal,
        "fy_px": focal,
        "cx_px": (width - 1) / 2.0,
        "cy_px": (height - 1) / 2.0,
        "width_px": float(width),
        "height_px": float(height),
        "fovy_deg": float(fovy_deg),
    }


def _segmentation_legend(mujoco: Any, model: Any) -> dict[str, str]:
    legend: dict[str, str] = {"-1": "background_or_no_geometry"}
    for geom_id in range(model.ngeom):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, geom_id)
        legend[str(geom_id)] = name or f"geom_{geom_id}"
    return legend


def capture_dataset(output_dir: Path, *, width: int = WIDTH, height: int = HEIGHT,
                    max_depth_m: float = MAX_DEPTH_M) -> dict[str, Any]:
    if width < 32 or height < 32:
        raise ValueError("image dimensions must be at least 32 pixels")
    if not math.isfinite(max_depth_m) or max_depth_m <= 0.0:
        raise ValueError("max_depth_m must be finite and positive")
    if not SOURCE_SCENE.is_file():
        raise FileNotFoundError(SOURCE_SCENE)

    # Import the optional physics renderer only when this capture is requested.
    os.environ.setdefault("MUJOCO_GL", "egl")
    try:
        import mujoco
    except ImportError as exc:  # pragma: no cover - depends on optional profile
        raise RuntimeError(
            "MuJoCo is required; activate the vehicle-parking-robot-mujoco environment"
        ) from exc

    model = mujoco.MjModel.from_xml_path(str(SOURCE_SCENE))
    data = mujoco.MjData(model)
    front_camera_id = _camera_id(mujoco, model, "CAM_ROBOT_FRONT_SENSOR")
    rear_camera_id = _camera_id(mujoco, model, "CAM_ROBOT_REAR_SENSOR")
    _joint_qpos_address(mujoco, model, "main_vehicle_free")
    _joint_qpos_address(mujoco, model, "robot_F01_free")
    _joint_qpos_address(mujoco, model, "robot_R01_free")

    output_dir.mkdir(parents=True, exist_ok=True)
    legend = _segmentation_legend(mujoco, model)
    samples: list[dict[str, Any]] = []
    renderer = mujoco.Renderer(model, height=height, width=width)
    try:
        for snapshot in SNAPSHOTS:
            _set_free_pose(mujoco, model, data, "main_vehicle_free", VEHICLE_POSE)
            _set_free_pose(mujoco, model, data, "robot_F01_free", snapshot["front_pose"])
            _set_free_pose(mujoco, model, data, "robot_R01_free", snapshot["rear_pose"])
            data.qvel[:] = 0.0
            if data.act.size:
                data.act[:] = 0.0
            mujoco.mj_forward(model, data)

            for camera_side, camera_name in CAMERAS:
                camera_id = front_camera_id if camera_side == "front" else rear_camera_id
                stem = f"{camera_side}_{snapshot['name']}"
                renderer.update_scene(data, camera=camera_name)
                rgb = np.asarray(renderer.render(), dtype=np.uint8)
                if rgb.shape != (height, width, 3):
                    raise RuntimeError(f"unexpected RGB shape from {camera_name}: {rgb.shape}")
                rgb_path = output_dir / f"{stem}_rgb.png"
                Image.fromarray(rgb, mode="RGB").save(rgb_path)

                renderer.enable_depth_rendering()
                renderer.update_scene(data, camera=camera_name)
                depth_raw = np.asarray(renderer.render(), dtype=np.float32)
                renderer.disable_depth_rendering()
                if depth_raw.shape != (height, width):
                    raise RuntimeError(f"unexpected depth shape from {camera_name}: {depth_raw.shape}")
                valid_depth = np.isfinite(depth_raw) & (depth_raw > 0.0) & (depth_raw <= max_depth_m)
                depth_m = np.where(valid_depth, depth_raw, np.nan).astype(np.float32)
                depth_preview_mm = np.zeros((height, width), dtype=np.uint16)
                depth_preview_mm[valid_depth] = np.clip(
                    np.rint(depth_raw[valid_depth] * 1000.0), 1, 65535
                ).astype(np.uint16)
                depth_preview_path = output_dir / f"{stem}_depth_mm.png"
                Image.fromarray(depth_preview_mm).save(depth_preview_path)

                renderer.enable_segmentation_rendering()
                renderer.update_scene(data, camera=camera_name)
                segmentation = np.asarray(renderer.render(), dtype=np.int32)
                renderer.disable_segmentation_rendering()
                if segmentation.shape != (height, width, 2):
                    raise RuntimeError(
                        f"unexpected segmentation shape from {camera_name}: {segmentation.shape}"
                    )
                geom_ids = segmentation[:, :, 0]
                encoded_geom_ids = np.where(geom_ids >= 0, geom_ids + 1, 0).astype(np.uint16)
                segmentation_path = output_dir / f"{stem}_geom_ids.png"
                Image.fromarray(encoded_geom_ids).save(segmentation_path)

                arrays_path = output_dir / f"{stem}_arrays.npz"
                np.savez_compressed(
                    arrays_path,
                    depth_m=depth_m,
                    depth_valid_mask=valid_depth,
                    segmentation_object_id=segmentation[:, :, 0],
                    segmentation_object_type=segmentation[:, :, 1],
                    # Renderer has no direct per-camera extrinsics output here;
                    # MuJoCo updates these world transforms in mj_forward.
                    camera_world_position_m=data.cam_xpos[camera_id].copy(),
                    camera_world_rotation_matrix=data.cam_xmat[camera_id].reshape(3, 3).copy(),
                )
                fovy = float(model.cam_fovy[camera_id])
                valid_values = depth_raw[valid_depth]
                samples.append({
                    "sample_id": stem,
                    "snapshot": snapshot["name"],
                    "time_s": snapshot["time_s"],
                    "camera_side": camera_side,
                    "camera_name": camera_name,
                    "camera_frame_id": f"{camera_name.lower()}_link",
                    "intrinsics": _camera_intrinsics(width, height, fovy),
                    "camera_world_position_m": data.cam_xpos[camera_id].tolist(),
                    "camera_world_rotation_matrix": data.cam_xmat[camera_id].reshape(3, 3).tolist(),
                    "files": {
                        "rgb": rgb_path.name,
                        "depth_metric_preview_mm": depth_preview_path.name,
                        "segmentation_geom_ids_preview": segmentation_path.name,
                        "arrays_npz": arrays_path.name,
                    },
                    "quality": {
                        "rgb_shape": list(rgb.shape),
                        "depth_shape": list(depth_raw.shape),
                        "segmentation_shape": list(segmentation.shape),
                        "depth_valid_pixels": int(valid_depth.sum()),
                        "depth_total_pixels": int(valid_depth.size),
                        "depth_valid_fraction": float(valid_depth.mean()),
                        "depth_min_m": float(valid_values.min()) if valid_values.size else None,
                        "depth_median_m": float(np.median(valid_values)) if valid_values.size else None,
                        "depth_max_m": float(valid_values.max()) if valid_values.size else None,
                        "segmentation_geom_id_count": int(np.unique(geom_ids[geom_ids >= 0]).size),
                        "rgb_mean_per_channel": [float(v) for v in rgb.mean(axis=(0, 1))],
                    },
                })
    finally:
        renderer.close()

    manifest = {
        "schema_version": 1,
        "dataset": "parking_robot_sensor_camera_rgb_depth_segmentation_v1",
        "status": "RENDERED_MUJOCO_SENSOR_VIEWS_NOT_REAL_CAMERA_CALIBRATION_OR_VISION_MODEL",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": __import__("hashlib").sha256(SOURCE_SCENE.read_bytes()).hexdigest(),
        "mujoco_version": mujoco.__version__,
        "image_width_px": width,
        "image_height_px": height,
        "max_valid_depth_m": max_depth_m,
        "depth_representation": {
            "arrays_npz": "float32 metres; NaN where invalid or farther than configured maximum",
            "preview_png": "uint16 millimetres; zero means invalid/out of range",
        },
        "segmentation_representation": {
            "arrays_npz": "int32 renderer channels: geometry id and MuJoCo object type; -1 is background",
            "preview_png": "uint16 geometry id + 1; zero means background",
            "legend": legend,
        },
        "snapshots": [
            {
                "name": item["name"],
                "time_s": item["time_s"],
                "vehicle_pose": list(VEHICLE_POSE),
                "front_robot_pose": list(item["front_pose"]),
                "rear_robot_pose": list(item["rear_pose"]),
            }
            for item in SNAPSHOTS
        ],
        "sample_count": len(samples),
        "samples": samples,
        "limitations": [
            "Frames are rendered from an existing MuJoCo scene and kinematic snapshots; the scene is not stepped through physical dynamics for this dataset.",
            "RGB values are renderer output, not camera response calibration; no exposure, rolling shutter, lens distortion, auto white balance, blur, sensor noise or compression model is applied.",
            "Depth is renderer z-buffer distance in metres, clipped to the configured valid range; no ToF/stereo noise, multipath, missing-surface model or depth calibration is applied.",
            "Segmentation stores MuJoCo geometry IDs and object types, not semantic class labels; it must not be interpreted as a trained detector annotation ontology.",
            "The camera mounting, field of view and scene dimensions are existing simulation proxies and are not validated against selected hardware.",
            "The source MJCF is read-only; this script only changes MjData state and writes new dataset artifacts.",
        ],
    }
    manifest_path = output_dir / "camera_dataset_manifest_v1.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "simulation/results/parking_robot_camera_dataset_v1")
    parser.add_argument("--width", type=int, default=WIDTH)
    parser.add_argument("--height", type=int, default=HEIGHT)
    parser.add_argument("--max-depth-m", type=float, default=MAX_DEPTH_M)
    args = parser.parse_args()
    result = capture_dataset(args.output_dir, width=args.width, height=args.height,
                             max_depth_m=args.max_depth_m)
    print(json.dumps({
        "output_dir": str(args.output_dir),
        "samples": result["sample_count"],
        "mujoco_version": result["mujoco_version"],
        "valid_depth_fractions": {
            item["sample_id"]: item["quality"]["depth_valid_fraction"]
            for item in result["samples"]
        },
    }, indent=2))


if __name__ == "__main__":
    main()
