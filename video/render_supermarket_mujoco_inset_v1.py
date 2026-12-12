#!/usr/bin/env python3
"""Render a synchronized MuJoCo technical inset, independently from VTK."""
from __future__ import annotations
import json
from pathlib import Path
import cv2
import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "simulation/models/four_wheel_vehicle_lift_v1.xml"
STATES = ROOT / "simulation/results/four_wheel_vehicle_lift_states_v1.npz"
OUT = ROOT / "assets" / "videos" / "mechanical-validation"
OUT.mkdir(parents=True, exist_ok=True)
VIDEO = OUT / "supermarket_mujoco_mechanical_inset_v1_560x420.mp4"
REPORT = OUT / "supermarket_mujoco_mechanical_inset_v1_QA.json"

W, H, FPS = 560, 420, 24
DROP_APPROACH_S = 2.5

model = mujoco.MjModel.from_xml_path(str(MODEL))
data = mujoco.MjData(model)
states = np.load(STATES)
qframes, times = states["qpos"], states["times"]
if model.nq != qframes.shape[1]:
    raise RuntimeError(f"Model qpos mismatch: model={model.nq}, states={qframes.shape[1]}")

def make_camera(azimuth, elevation, distance, lookat):
    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultCamera(cam)
    cam.lookat[:] = np.asarray(lookat, dtype=float)
    cam.distance = float(distance)
    cam.azimuth = float(azimuth)
    cam.elevation = float(elevation)
    return cam

cam_front = make_camera(225, -22, 1.85, (1.36, 0.7965, 0.36))
cam_rear = make_camera(45, -22, 1.85, (-1.36, -0.8015, 0.36))
cam_top = make_camera(180, -88, 5.1, (0.0, 0.0, 0.50))

body_ids = {}
base_rgba = {}
for name in ("vehicle_exterior_body", "vehicle_cabin_shell", "vehicle_glazing"):
    gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)
    if gid >= 0:
        body_ids[name] = int(gid)
        base_rgba[name] = model.geom_rgba[gid].copy()

renderer = mujoco.Renderer(model, height=H, width=W)
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
writer = cv2.VideoWriter(str(VIDEO), fourcc, FPS, (W, H))
if not writer.isOpened():
    raise RuntimeError("OpenCV could not open the MuJoCo inset writer")

duration_s = DROP_APPROACH_S + float(times[-1])
frame_count = int(round(duration_s * FPS))
try:
    for frame_idx in range(frame_count):
        scene_t = frame_idx / FPS
        qtime = max(0.0, min(float(times[-1]), scene_t - DROP_APPROACH_S))
        state_idx = int(np.argmin(np.abs(times - qtime)))
        data.qpos[:] = qframes[state_idx]
        data.qvel[:] = 0.0
        data.act[:] = 0.0

        # A proper technical cutaway: preserve actual tyres and robot geometry,
        # while making body, cabin and glazing semi-transparent.
        for name, gid in body_ids.items():
            rgba = base_rgba[name].copy()
            rgba[3] = {
                "vehicle_exterior_body": 0.17,
                "vehicle_cabin_shell": 0.12,
                "vehicle_glazing": 0.045,
            }[name]
            model.geom_rgba[gid] = rgba

        mujoco.mj_forward(model, data)
        if scene_t < 7.5:
            camera = cam_front
        elif scene_t < 13.5:
            camera = cam_top
        else:
            camera = cam_rear
        renderer.update_scene(data, camera=camera)
        rgb = renderer.render()
        writer.write(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        if frame_idx % 96 == 0:
            print(f"INSET_RENDERED {frame_idx}/{frame_count} scene_t={scene_t:.2f}s qtime={qtime:.2f}s", flush=True)
finally:
    writer.release()
    renderer.close()

cap = cv2.VideoCapture(str(VIDEO))
actual_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps = float(cap.get(cv2.CAP_PROP_FPS))
cap.release()

report = {
    "video": str(VIDEO.relative_to(ROOT)),
    "frame_count_expected": frame_count,
    "frame_count_actual": actual_frames,
    "fps": fps,
    "resolution": [width, height],
    "duration_s": round(actual_frames / fps, 4) if fps else None,
    "source_model": str(MODEL.relative_to(ROOT)),
    "trajectory": str(STATES.relative_to(ROOT)),
    "camera_schedule": {"0-7.5s": "front module", "7.5-13.5s": "top view: both axle platforms / four modules", "13.5s-end": "rear module"},
    "body_opacity": {"exterior": 0.17, "cabin": 0.12, "glazing": 0.045},
    "all_video_checks_passed": actual_frames == frame_count and width == W and height == H and abs(fps - FPS) < 0.1,
}
REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=False))
if not report["all_video_checks_passed"]:
    raise SystemExit(2)
