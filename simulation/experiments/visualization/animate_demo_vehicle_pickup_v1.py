#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Animate the reference Elantra arriving at the east pickup zone.

A temporary derived MJCF adds four hinge-mounted, spoked wheel assemblies to
the main vehicle. The vehicle and wheel joint positions are prescribed from a
quintic kinematic path; MuJoCo renders and screens discrete contacts only.
The tracked parking scene and its mesh assets remain read-only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
from typing import Any

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

from src.simulation.parking_geometry import OrientedRectangle2D, separating_axis_margin_m
from src.simulation.slow_parking_path import SlowParkingLine, SlowParkingPath

SOURCE_SCENE = ROOT / "simulation/worlds/parking_surface_scene_v1.xml"
DEFAULT_OUTPUT = ROOT / "simulation/results/demo_vehicle_pickup_animation_v1"
VEHICLE_NAME = "main_vehicle_elantra_se_2025"
START_X_M = -5.80
PICKUP_X_M = 7.15
AISLE_Y_M = -1.80
VEHICLE_LENGTH_M = 4.676
VEHICLE_WIDTH_M = 1.826
WHEEL_RADIUS_M = 0.317
PICKUP_LENGTH_M = 4.90
PICKUP_WIDTH_M = 2.70
MAX_SPEED_M_S = 0.65
SAMPLE_PERIOD_S = 0.10
CAMERAS = ("CAM_SIDE", "CAM_TOP")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_vehicle_path() -> SlowParkingPath:
    return SlowParkingPath((SlowParkingLine(
        segment_id="aisle_arrival_to_pickup",
        start_x_m=START_X_M,
        start_y_m=AISLE_Y_M,
        end_x_m=PICKUP_X_M,
        end_y_m=AISLE_Y_M,
        yaw_rad=0.0,
        maximum_speed_m_s=MAX_SPEED_M_S,
    ),))


def _derive_wheel_joint_scene(
    source_xml: str, destination: Path, *, body_visual_stl: Path | None = None,
    body_visual_manifest: Path | None = None,
) -> dict[str, Any]:
    """Build temporary wheel hinges and optionally replace proxy visuals with a detailed body mesh."""
    root = ET.fromstring(source_xml)
    main = root.find(f".//body[@name='{VEHICLE_NAME}']")
    if main is None:
        raise ValueError(f"source scene is missing body {VEHICLE_NAME}")
    geom_by_name = {node.get("name"): node for node in main.findall("geom")}
    body_visual_assets: list[dict[str, Any]] = []
    if body_visual_stl is not None and body_visual_manifest is not None:
        raise ValueError("supply either body_visual_stl or body_visual_manifest, not both")
    if body_visual_manifest is not None:
        body_visual_manifest = body_visual_manifest.resolve()
        if not body_visual_manifest.is_file():
            raise FileNotFoundError(body_visual_manifest)
        manifest_data = json.loads(body_visual_manifest.read_text(encoding="utf-8"))
        if manifest_data.get("all_assets_visual_only") is not True or manifest_data.get("all_assets_collision_disabled") is not True:
            raise ValueError("body visual manifest must declare all assets visual-only and collision-disabled")
        for index, item in enumerate(manifest_data.get("assets", [])):
            mesh_path = (body_visual_manifest.parent / item["file"]).resolve()
            if not mesh_path.is_file():
                raise FileNotFoundError(mesh_path)
            if _sha256(mesh_path) != item.get("file_sha256"):
                raise ValueError(f"body visual mesh hash mismatch: {mesh_path}")
            rgba = [float(value) for value in item["rgba"]]
            if len(rgba) != 4 or any(not math.isfinite(value) or value < 0 or value > 1 for value in rgba):
                raise ValueError(f"invalid RGBA appearance group: {item.get('mesh_name')}")
            body_visual_assets.append({
                "mesh_name": f"demo_vehicle_detailed_body_mesh_{index:02d}",
                "geom_name": f"{VEHICLE_NAME}_detailed_body_visual_{index:02d}",
                "path": str(mesh_path),
                "sha256": item["file_sha256"],
                "rgba": rgba,
            })
        if not body_visual_assets:
            raise ValueError("body visual manifest has no mesh assets")
        body_visual_source = str(body_visual_manifest)
        body_visual_manifest_sha256 = _sha256(body_visual_manifest)
    elif body_visual_stl is not None:
        body_visual_stl = body_visual_stl.resolve()
        if not body_visual_stl.is_file():
            raise FileNotFoundError(body_visual_stl)
        body_visual_source = str(body_visual_stl)
        body_visual_manifest_sha256 = None
        body_visual_assets.append({
            "mesh_name": "demo_vehicle_detailed_body_mesh",
            "geom_name": f"{VEHICLE_NAME}_detailed_body_visual",
            "path": str(body_visual_stl),
            "sha256": _sha256(body_visual_stl),
            "rgba": [0.035, 0.16, 0.34, 1.0],
        })
    else:
        body_visual_source = None
        body_visual_manifest_sha256 = None
    body_visual_mesh_name = body_visual_assets[0]["mesh_name"] if body_visual_assets else None
    if body_visual_assets:
        asset = root.find("asset")
        if asset is None:
            raise ValueError("source scene has no asset section for the detailed body mesh")
        for visual_asset in body_visual_assets:
            ET.SubElement(asset, "mesh", {
                "name": visual_asset["mesh_name"],
                "file": visual_asset["path"],
                "scale": "1 1 1",
            })
        keep_prefixes = ("_collision_lower", "_collision_cabin")
        for geom_name, geom in list(geom_by_name.items()):
            if geom_name is None:
                continue
            keep_geom = (geom_name.endswith(keep_prefixes)
                         or "_tire_" in geom_name
                         or "_rim_" in geom_name
                         or "_hub_" in geom_name)
            if not keep_geom:
                main.remove(geom)
                del geom_by_name[geom_name]
        for visual_asset in body_visual_assets:
            ET.SubElement(main, "geom", {
                "name": visual_asset["geom_name"],
                "type": "mesh",
                "mesh": visual_asset["mesh_name"],
                "rgba": " ".join(f"{value:.6f}" for value in visual_asset["rgba"]),
                "contype": "0",
                "conaffinity": "0",
                "group": "1",
            })
    tyre_geoms = sorted(name for name in geom_by_name if name and "_tire_" in name)
    if len(tyre_geoms) != 4:
        raise ValueError(f"expected four main-vehicle tyres, found {len(tyre_geoms)}")

    joints: dict[str, str] = {}
    for tyre_name in tyre_geoms:
        tyre = geom_by_name[tyre_name]
        x, y, z = (float(value) for value in tyre.get("pos", "0 0 0").split())
        side_sign = 1 if y > 0 else -1
        axle = "front" if x > 0 else "rear"
        side = "left" if side_sign > 0 else "right"
        wheel_id = f"{axle}_{side}"
        wheel_body = ET.Element("body", {
            "name": f"main_vehicle_wheel_{wheel_id}",
            "pos": f"{x:.9f} {y:.9f} {z:.9f}",
        })
        joint_name = f"main_vehicle_wheel_{wheel_id}_joint"
        ET.SubElement(wheel_body, "joint", {
            "name": joint_name, "type": "hinge", "axis": "0 1 0",
            "damping": "0.01", "armature": "0.001",
        })
        tyre.set("pos", "0 0 0")
        wheel_body.append(tyre)
        joints[joint_name] = wheel_id

        for part in ("rim", "hub"):
            part_name = tyre_name.replace("_tire_", f"_{part}_")
            geom = geom_by_name.get(part_name)
            if geom is None:
                raise ValueError(f"missing {part} geom for {tyre_name}")
            _, part_y, _ = (float(value) for value in geom.get("pos", "0 0 0").split())
            geom.set("pos", f"0 {(part_y-y):.9f} 0")
            main.remove(geom)
            wheel_body.append(geom)

        # Six visible spokes make wheel rotation legible in the review animation.
        for spoke_index in range(6):
            angle = spoke_index * math.pi / 3.0
            ET.SubElement(wheel_body, "geom", {
                "name": f"main_vehicle_wheel_{wheel_id}_spoke_{spoke_index}",
                "type": "box",
                "pos": f"{0.13*math.cos(angle):.8f} {side_sign*0.086:.8f} {0.13*math.sin(angle):.8f}",
                "quat": f"{math.cos(angle/2):.9f} 0 {math.sin(angle/2):.9f} 0",
                "size": "0.065 0.012 0.014",
                "rgba": "0.70 0.73 0.76 1",
                "contype": "0", "conaffinity": "0",
            })
        main.append(wheel_body)
        main.remove(tyre)

    destination.write_text(ET.tostring(root, encoding="unicode") + "\n", encoding="utf-8")
    # The caller records the asset manifest in the output summary; only the
    # names and inclusion mode need to pass through the temporary-scene build.
    if body_visual_assets:
        joints["__body_visual_mesh_name__"] = body_visual_mesh_name or ""
        joints["__body_visual_source__"] = body_visual_source or ""
        joints["__body_visual_manifest_sha256__"] = body_visual_manifest_sha256 or ""
        joints["__body_visual_assets_json__"] = json.dumps(body_visual_assets, sort_keys=True)
    return joints


def _vehicle_rectangle(x: float, y: float, yaw: float = 0.0) -> OrientedRectangle2D:
    return OrientedRectangle2D(x, y, yaw, VEHICLE_LENGTH_M, VEHICLE_WIDTH_M,
                               "main_vehicle_reference_envelope")


def _parked_rectangles(model: Any, data: Any) -> tuple[OrientedRectangle2D, ...]:
    result = []
    # The largest reference sedan envelope is used conservatively for all 13 parked bodies.
    for body_id in range(model.nbody):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, body_id) or ""
        if not name.startswith(("north_parked_", "south_parked_")):
            continue
        rotation = data.xmat[body_id].reshape(3, 3)
        yaw = math.atan2(float(rotation[1, 0]), float(rotation[0, 0]))
        result.append(OrientedRectangle2D(
            float(data.xpos[body_id, 0]), float(data.xpos[body_id, 1]), yaw,
            VEHICLE_LENGTH_M, VEHICLE_WIDTH_M, name,
        ))
    return tuple(result)


def _contact_screen(model: Any, data: Any) -> tuple[int, int, list[list[str]]]:
    expected_ground = 0
    forbidden: set[tuple[str, str]] = set()
    for index in range(data.ncon):
        contact = data.contact[index]
        first = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(contact.geom1)) or ""
        second = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(contact.geom2)) or ""
        first_main = first.startswith(f"{VEHICLE_NAME}_")
        second_main = second.startswith(f"{VEHICLE_NAME}_")
        if not (first_main or second_main):
            continue
        vehicle_geom = first if first_main else second
        other_geom = second if first_main else first
        if other_geom == "parking_asphalt" and "_tire_" in vehicle_geom:
            expected_ground += 1
        else:
            forbidden.add(tuple(sorted((first, second))))
    pairs = [list(pair) for pair in sorted(forbidden)]
    return expected_ground, len(pairs), pairs


def _render_frame(renderer: Any, data: Any, camera: str, reference: Any,
                  width: int, height: int) -> Image.Image:
    renderer.update_scene(data, camera=camera)
    pixels = np.asarray(renderer.render(), dtype=np.uint8)
    image = Image.fromarray(pixels, mode="RGB")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
    except OSError:
        font = ImageFont.load_default()
    draw.rectangle((0, 0, width, 32), fill=(16, 29, 40))
    draw.text((12, 7),
              f"{camera}  |  t = {reference.time_s:05.2f} s  |  v = {reference.speed_m_s:.2f} m/s  |  PICKUP_EAST_01",
              fill=(245, 248, 250), font=font)
    return image


def run_animation(
    output_dir: Path,
    *,
    sample_period_s: float = SAMPLE_PERIOD_S,
    frame_count: int = 12,
    width: int = 960,
    height: int = 540,
    body_visual_stl: Path | None = None,
    body_visual_manifest: Path | None = None,
) -> dict[str, Any]:
    for value, name in ((sample_period_s, "sample_period_s"), (width, "width"), (height, "height"), (frame_count, "frame_count")):
        if not math.isfinite(float(value)):
            raise ValueError(f"{name} must be finite")
    if sample_period_s <= 0 or width < 256 or height < 160 or frame_count < 2:
        raise ValueError("sample_period_s must be positive, frame_count >= 2, and render size >= 256x160")
    if not SOURCE_SCENE.is_file():
        raise FileNotFoundError(SOURCE_SCENE)

    source_hash_before = _sha256(SOURCE_SCENE)
    if body_visual_stl is not None and body_visual_manifest is not None:
        raise ValueError("supply either body_visual_stl or body_visual_manifest, not both")
    body_visual_stl = body_visual_stl.resolve() if body_visual_stl is not None else None
    body_visual_manifest = body_visual_manifest.resolve() if body_visual_manifest is not None else None
    body_visual_hash_before = _sha256(body_visual_stl) if body_visual_stl is not None else None
    body_visual_manifest_hash_before = _sha256(body_visual_manifest) if body_visual_manifest is not None else None
    source_xml = SOURCE_SCENE.read_text(encoding="utf-8")
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_scene = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".xml", prefix="parking_surface_scene_vehicle_animation_",
            dir=SOURCE_SCENE.parent, encoding="utf-8", delete=False,
        ) as handle:
            temp_scene = Path(handle.name)
        joint_map = _derive_wheel_joint_scene(
            source_xml, temp_scene, body_visual_stl=body_visual_stl,
            body_visual_manifest=body_visual_manifest)
        model = mujoco.MjModel.from_xml_path(str(temp_scene))
    finally:
        if temp_scene is not None:
            temp_scene.unlink(missing_ok=True)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    main_joint = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "main_vehicle_free")
    if main_joint < 0:
        raise ValueError("temporary scene does not contain main_vehicle_free")
    main_qpos = int(model.jnt_qposadr[main_joint])
    body_visual_mesh_name = joint_map.pop("__body_visual_mesh_name__", None) or None
    body_visual_source = joint_map.pop("__body_visual_source__", None) or None
    body_visual_manifest_sha256 = joint_map.pop("__body_visual_manifest_sha256__", None) or None
    body_visual_assets = json.loads(joint_map.pop("__body_visual_assets_json__", "[]"))
    wheel_qpos = {}
    for joint_name, wheel_id in joint_map.items():
        joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, joint_name)
        if joint_id < 0:
            raise ValueError(f"temporary scene is missing wheel joint {joint_name}")
        wheel_qpos[wheel_id] = int(model.jnt_qposadr[joint_id])
    if len(wheel_qpos) != 4:
        raise ValueError(f"expected four wheel joints, found {len(wheel_qpos)}")
    body_visual_geom_ids = []
    for visual_asset in body_visual_assets:
        geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, visual_asset["geom_name"])
        mesh_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, visual_asset["mesh_name"])
        if geom_id < 0 or mesh_id < 0:
            raise ValueError(f"detailed body visual asset was not compiled: {visual_asset['mesh_name']}")
        body_visual_geom_ids.append(geom_id)

    collision_proxy_names = []
    collision_proxy_masks = {}
    required_collision_proxy_names = {
        f"{VEHICLE_NAME}_collision_lower",
        f"{VEHICLE_NAME}_collision_cabin",
    }
    for geom_id in range(model.ngeom):
        geom_name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, geom_id) or ""
        if geom_name.startswith(f"{VEHICLE_NAME}_") and (
            geom_name.endswith("_collision_lower") or geom_name.endswith("_collision_cabin")
            or "_tire_" in geom_name
        ):
            collision_proxy_names.append(geom_name)
            collision_proxy_masks[geom_name] = {
                "contype": int(model.geom_contype[geom_id]),
                "conaffinity": int(model.geom_conaffinity[geom_id]),
            }
            if "_tire_" in geom_name:
                required_collision_proxy_names.add(geom_name)
    collision_proxies_enabled = (
        set(collision_proxy_names) == required_collision_proxy_names
        and len(collision_proxy_names) == 6
        and all(mask["contype"] == 1 and mask["conaffinity"] == 1
                for mask in collision_proxy_masks.values())
    )

    parked = _parked_rectangles(model, data)
    if len(parked) != 13:
        raise ValueError(f"expected 13 parked vehicles, found {len(parked)}")
    path = build_vehicle_path()
    references = path.sample(sample_period_s)
    frame_refs = [path.evaluate(path.duration_s * index / (frame_count - 1))
                  for index in range(frame_count)]
    frame_indices = [min(range(len(references)), key=lambda idx: abs(references[idx].time_s-ref.time_s))
                     for ref in frame_refs]
    frame_indices[-1] = len(references)-1

    rows = []
    forbidden_pairs: set[tuple[str, str]] = set()
    max_forbidden_contacts = 0
    total_ground_contacts = 0
    min_ground_contacts = math.inf
    min_parked_margin = math.inf
    max_speed = 0.0
    first_wheel_angle = None
    last_wheel_angle = None
    for reference in references:
        distance = reference.x_m - START_X_M
        data.qpos[main_qpos:main_qpos+7] = (
            reference.x_m, reference.y_m, 0.0,
            math.cos(reference.yaw_rad/2), 0.0, 0.0,
            math.sin(reference.yaw_rad/2),
        )
        for wheel_id, qpos_address in wheel_qpos.items():
            data.qpos[qpos_address] = -distance / WHEEL_RADIUS_M
        data.qvel[:] = 0.0
        mujoco.mj_forward(model, data)

        ground_contacts, forbidden_count, pairs = _contact_screen(model, data)
        total_ground_contacts += ground_contacts
        min_ground_contacts = min(min_ground_contacts, ground_contacts)
        max_forbidden_contacts = max(max_forbidden_contacts, forbidden_count)
        forbidden_pairs.update(tuple(pair) for pair in pairs)
        current_rectangle = _vehicle_rectangle(reference.x_m, reference.y_m, reference.yaw_rad)
        margins = [separating_axis_margin_m(current_rectangle, item) for item in parked]
        nearest_index = min(range(len(margins)), key=margins.__getitem__)
        nearest_margin = margins[nearest_index]
        min_parked_margin = min(min_parked_margin, nearest_margin)
        max_speed = max(max_speed, reference.speed_m_s)
        current_angles = {wheel_id: float(data.qpos[address]) for wheel_id, address in wheel_qpos.items()}
        if first_wheel_angle is None:
            first_wheel_angle = current_angles
        last_wheel_angle = current_angles
        rows.append({
            "time_s": reference.time_s,
            "segment_id": reference.segment_id,
            "x_m": reference.x_m,
            "y_m": reference.y_m,
            "yaw_rad": reference.yaw_rad,
            "speed_m_s": reference.speed_m_s,
            "distance_from_start_m": distance,
            "wheel_front_left_angle_rad": current_angles["front_left"],
            "wheel_front_right_angle_rad": current_angles["front_right"],
            "wheel_rear_left_angle_rad": current_angles["rear_left"],
            "wheel_rear_right_angle_rad": current_angles["rear_right"],
            "nearest_parked_vehicle_id": parked[nearest_index].object_id,
            "nearest_parked_sat_margin_m": nearest_margin,
            "expected_tire_asphalt_contacts": ground_contacts,
            "forbidden_main_vehicle_contacts": forbidden_count,
        })

    pickup_x_margin = (PICKUP_LENGTH_M - VEHICLE_LENGTH_M) / 2.0
    pickup_y_margin = (PICKUP_WIDTH_M - VEHICLE_WIDTH_M) / 2.0
    final_wheel_angles = last_wheel_angle or {}
    checks = {
        "source_scene_hash_unchanged": _sha256(SOURCE_SCENE) == source_hash_before,
        "main_vehicle_free_joint_retained": main_joint >= 0,
        "four_animated_wheel_hinges_compiled": len(wheel_qpos) == 4,
        "thirteen_parked_vehicle_bodies_preserved": len(parked) == 13,
        "path_starts_at_existing_vehicle_pose": math.isclose(path.start_pose[0], START_X_M, abs_tol=1e-9)
            and math.isclose(path.start_pose[1], AISLE_Y_M, abs_tol=1e-9),
        "path_finishes_at_pickup_zone_center": math.isclose(path.end_pose[0], PICKUP_X_M, abs_tol=1e-9)
            and math.isclose(path.end_pose[1], AISLE_Y_M, abs_tol=1e-9),
        "vehicle_fits_pickup_zone_with_positive_reference_margin": pickup_x_margin > 0 and pickup_y_margin > 0,
        "all_path_samples_clear_of_parked_envelopes": min_parked_margin > 0,
        "no_forbidden_main_vehicle_contacts": max_forbidden_contacts == 0,
        "expected_tire_ground_contacts_observed": total_ground_contacts > 0,
        "quintic_path_starts_and_stops_at_rest": references[0].speed_m_s == 0.0 and references[-1].speed_m_s == 0.0,
        "path_speed_within_declared_limit": max_speed <= MAX_SPEED_M_S + 1e-9,
        "all_four_wheels_rotate_forward_consistently": all(
            final_wheel_angles.get(wheel_id, 0.0) < -1.0 for wheel_id in wheel_qpos
        ),
        "wheel_rotation_matches_rolling_distance": all(
            math.isclose(final_wheel_angles[wheel_id],
                         -(PICKUP_X_M-START_X_M)/WHEEL_RADIUS_M, rel_tol=0, abs_tol=1e-8)
            for wheel_id in wheel_qpos
        ),
        "detailed_body_visual_compiled": (not body_visual_assets) or (
            len(body_visual_geom_ids) == len(body_visual_assets)
            and all(model.nmesh >= len(body_visual_assets) for _ in (0,))
        ),
        "detailed_body_visual_collision_disabled": (not body_visual_assets) or all(
            int(model.geom_contype[geom_id]) == 0 and int(model.geom_conaffinity[geom_id]) == 0
            for geom_id in body_visual_geom_ids
        ),
        "body_visual_source_unchanged": (
            (body_visual_stl is None or _sha256(body_visual_stl) == body_visual_hash_before)
            and (body_visual_manifest is None or _sha256(body_visual_manifest) == body_visual_manifest_hash_before)
            and all(_sha256(Path(item["path"])) == item["sha256"] for item in body_visual_assets)
        ),
        "six_vehicle_collision_proxies_preserved_and_enabled": collision_proxies_enabled,
    }

    # Render a compact storyboard at evenly spaced instants from the same replay.
    frames_by_camera: dict[str, list[Image.Image]] = {name: [] for name in CAMERAS}
    renderer = mujoco.Renderer(model, height=height, width=width)
    try:
        for camera in CAMERAS:
            (output_dir / "frames" / camera).mkdir(parents=True, exist_ok=True)
        for frame_number, (reference, sample_index) in enumerate(zip(frame_refs, frame_indices, strict=True)):
            sample = references[sample_index]
            distance = sample.x_m - START_X_M
            data.qpos[main_qpos:main_qpos+7] = (
                sample.x_m, sample.y_m, 0.0,
                math.cos(sample.yaw_rad/2), 0.0, 0.0, math.sin(sample.yaw_rad/2),
            )
            for wheel_id, address in wheel_qpos.items():
                data.qpos[address] = -distance / WHEEL_RADIUS_M
            data.qvel[:] = 0.0
            mujoco.mj_forward(model, data)
            for camera in CAMERAS:
                frame = _render_frame(renderer, data, camera, sample, width, height)
                frame_path = output_dir / "frames" / camera / f"vehicle_pickup_{camera.lower()}_{frame_number:02d}.png"
                frame.save(frame_path)
                frames_by_camera[camera].append(frame)
    finally:
        renderer.close()

    gif_paths = {}
    for camera, images in frames_by_camera.items():
        gif_path = output_dir / f"vehicle_pickup_{camera.lower()}_v1.gif"
        images[0].save(gif_path, save_all=True, append_images=images[1:], duration=280,
                       loop=0, disposal=2, optimize=False)
        gif_paths[camera] = gif_path.name

    # Two review strips: one per camera, each containing all storyboard instants.
    thumb_w, thumb_h = 320, 180
    board = Image.new("RGB", (thumb_w * 3, (thumb_h * 4 + 54) * len(CAMERAS)), (235, 240, 243))
    board_draw = ImageDraw.Draw(board)
    try:
        board_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    except OSError:
        board_font = ImageFont.load_default()
    for camera_index, camera in enumerate(CAMERAS):
        section_y = camera_index * (thumb_h * 4 + 54)
        board_draw.rectangle((0, section_y, board.width, section_y + 38), fill=(19, 35, 49))
        board_draw.text((14, section_y + 8), f"VUE {camera} — ARRIVÉE VÉHICULE", fill=(247, 249, 250), font=board_font)
        for frame_index, frame in enumerate(frames_by_camera[camera]):
            column = frame_index % 3
            row = frame_index // 3
            thumb = frame.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            x = column * thumb_w
            y = section_y + 42 + row * thumb_h
            board.paste(thumb, (x, y))
    storyboard_path = output_dir / "demo_vehicle_pickup_storyboard_v1.png"
    board.save(storyboard_path)

    csv_path = output_dir / "demo_vehicle_pickup_trajectory_v1.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    frame_manifest = {
        camera: [str((Path("frames") / camera / f"vehicle_pickup_{camera.lower()}_{index:02d}.png").as_posix())
                 for index in range(frame_count)]
        for camera in CAMERAS
    }
    summary = {
        "schema_version": 1,
        "scenario": "demo_vehicle_arrival_to_east_pickup_zone_v1",
        "status": "KINEMATIC_CINEMATIC_REPLAY_NOT_DYNAMIC_DRIVING_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": _sha256(SOURCE_SCENE),
        "mujoco_version": mujoco.__version__,
        "vehicle_reference": {"length_m": VEHICLE_LENGTH_M, "width_m": VEHICLE_WIDTH_M,
                               "wheel_radius_m": WHEEL_RADIUS_M,
                               "geometry_status": "provisional envelope; not full OEM exterior or loaded tire measurement"},
        "vehicle_visual": {
            "mode": ("DETAILED_ALIGNED_BODY_MULTI_APPEARANCE_VISUAL_WITH_EXISTING_COLLISION_PROXIES"
                     if body_visual_manifest is not None else
                     "DETAILED_ALIGNED_BODY_VISUAL_WITH_EXISTING_COLLISION_PROXIES"
                     if body_visual_stl is not None else "ORIGINAL_PARAMETRIC_VISUAL"),
            "body_visual_mesh_name": body_visual_mesh_name,
            "body_visual_source": body_visual_source,
            "body_visual_stl_sha256_before": body_visual_hash_before,
            "body_visual_stl_sha256_after": _sha256(body_visual_stl) if body_visual_stl is not None else None,
            "body_visual_manifest_sha256_before": body_visual_manifest_hash_before,
            "body_visual_manifest_sha256_after": _sha256(body_visual_manifest) if body_visual_manifest is not None else None,
            "body_visual_asset_count": len(body_visual_assets),
            "body_visual_appearances": [{"rgba": item["rgba"], "sha256": item["sha256"]}
                                         for item in body_visual_assets],
            "body_visual_collision_enabled": False if body_visual_assets else None,
            "collision_proxy_geometries_preserved": sorted(collision_proxy_names),
            "collision_proxy_masks": collision_proxy_masks,
            "collision_proxy_count": len(collision_proxy_names),
        },
        "pickup_zone": {"zone_id": "PICKUP_EAST_01", "center_x_m": PICKUP_X_M,
                        "center_y_m": AISLE_Y_M, "length_m": PICKUP_LENGTH_M,
                        "width_m": PICKUP_WIDTH_M,
                        "longitudinal_reference_margin_m": pickup_x_margin,
                        "lateral_reference_margin_m": pickup_y_margin},
        "path": {"type": "single_quintic_line", "duration_s": path.duration_s,
                 "sample_period_s": sample_period_s, "sample_count": len(rows),
                 "start_pose": list(path.start_pose), "end_pose": list(path.end_pose),
                 "maximum_speed_m_s": max_speed, "declared_speed_limit_m_s": MAX_SPEED_M_S},
        "wheel_animation": {"wheel_ids": sorted(wheel_qpos), "hinge_count": len(wheel_qpos),
                            "rotation_model": "theta = -distance / nominal_radius",
                            "wheel_radius_m": WHEEL_RADIUS_M,
                            "final_angle_rad": final_wheel_angles},
        "clearance_screen": {"parked_vehicle_count": len(parked),
                              "parked_vehicle_envelope_assumption": "common largest sedan envelope for a conservative 2D SAT screen",
                              "minimum_sat_margin_m": min_parked_margin,
                              "metric": "oriented-rectangle SAT projection margin, not exact Euclidean distance"},
        "contact_screen": {"sampled_states": len(rows), "total_expected_tire_asphalt_contacts": total_ground_contacts,
                           "minimum_expected_contacts_in_one_state": 0 if math.isinf(min_ground_contacts) else min_ground_contacts,
                           "maximum_forbidden_contacts_in_one_state": max_forbidden_contacts,
                           "forbidden_contact_pairs": [list(pair) for pair in sorted(forbidden_pairs)]},
        "render": {"width_px": width, "height_px": height, "camera_names": list(CAMERAS),
                   "frame_count_per_camera": frame_count, "frames": frame_manifest,
                   "gifs": gif_paths, "storyboard": storyboard_path.name,
                   "artifact_sha256": {
                       "trajectory_csv": _sha256(csv_path),
                       "storyboard_png": _sha256(storyboard_path),
                       **{f"{camera}_gif": _sha256(output_dir / filename)
                          for camera, filename in gif_paths.items()},
                       **{f"{camera}_frame_{index:02d}": _sha256(output_dir / frame_manifest[camera][index])
                          for camera in CAMERAS for index in range(frame_count)},
                   }},
        "trajectory_csv": csv_path.name,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "Vehicle root and four wheel angles are prescribed kinematically; no force-driven vehicle dynamics, steering model or closed-loop controller is used.",
            "Wheel spin uses nominal unloaded 195/65 R15 theoretical radius 0.317 m; tyre deformation, slip and suspension are not represented.",
            "The temporary MJCF adds simplified spoked wheel visuals; the tracked source scene and vehicle assets are unchanged.",
            "When supplied, the detailed GLB-derived body mesh or appearance-group meshes are visual-only; the original lower/cabin collision boxes and separate tyre collision cylinders remain the only vehicle collision proxies.",
            "An appearance-group manifest preserves actor base colours as separate visual geoms but does not preserve PBR textures, normal maps or material physics.",
            "Collision checks are discrete 0.10 s MuJoCo forward states; no continuous collision detection or real-world safety proof is claimed.",
            "Parked vehicles and the main vehicle are parametric envelopes/proxies; this is not an OEM-accurate Elantra exterior or measured parking trial.",
            "The pickup pad is a scene reference marker; no human handoff, loading or robot interaction is simulated.",
        ],
    }
    (output_dir / "demo_vehicle_pickup_summary_v1.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--sample-period-s", type=float, default=SAMPLE_PERIOD_S)
    parser.add_argument("--frame-count", type=int, default=12)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--body-visual-stl", type=Path)
    parser.add_argument("--body-visual-manifest", type=Path)
    args = parser.parse_args()
    summary = run_animation(args.output_dir, sample_period_s=args.sample_period_s,
                            frame_count=args.frame_count, width=args.width, height=args.height,
                            body_visual_stl=args.body_visual_stl,
                            body_visual_manifest=args.body_visual_manifest)
    print(json.dumps({"output_dir": str(args.output_dir), "path": summary["path"],
                      "clearance_screen": summary["clearance_screen"],
                      "contact_screen": summary["contact_screen"], "checks": summary["checks"],
                      "all_checks_passed": summary["all_checks_passed"]}, indent=2))
    if not summary["all_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
