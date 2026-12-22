#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen a common-shaft TR24x5 drive and contact-based service support dogs.

The model is a separate 720 kg single-corner sensitivity derived from the
unchanged v3 wedge experiment. The common shaft is kinematically rigid in the
model (ideal 1:1 bevel-gear constraints); the service dogs carry load through
explicit solid-to-solid contact. This is not a gear-tooth, shaft-strength,
pin-strength, fatigue or full-stroke fall-arrest qualification.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/experiments/dynamics/wedge_screw_tr24_mujoco_v3.py"
CASE = "tr24x5_synchronized_drive_service_lock_v1"
MODEL_DIR = ROOT / "simulation/models/sensitivity" / CASE
OUT = ROOT / "simulation/results" / CASE
RENDER_DIR = ROOT / "assets/renders" / CASE

VEHICLE_MASS_KG = 1600.0
FRONT_FRACTION = 0.60
DYNAMIC_FACTOR = 1.50
CORNER_MASS_KG = VEHICLE_MASS_KG * FRONT_FRACTION / 2 * DYNAMIC_FACTOR
DOG_STROKE_M = 0.0735
DOG_RETRACTED_Y_M = 0.265
DOG_ENGAGED_Y_M = DOG_RETRACTED_Y_M - DOG_STROKE_M
DOG_TOP_Z_M = 0.0865
PAD_BOTTOM_AT_ZERO_M = 0.047
LIFT_S = 8.0
TRANSFER_BACK_MM = 5.0
HOLD_EXTRA_DOWNWARD_N = 1000.0
ASYMMETRIC_WEDGE_RESISTANCE_N = 150.0
DT = 0.001


def smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def load_base_module():
    spec = importlib.util.spec_from_file_location("tr24x5_base_v3_for_sync_lock", SOURCE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load baseline experiment: {SOURCE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.QUARTER_SPRUNG_MASS = CORNER_MASS_KG - module.TIRE_MASS - module.KNUCKLE_MASS
    module.MODEL_DIR = MODEL_DIR
    module.OUT = OUT
    module.FRAMES = OUT / "frames"
    module.RENDERS = RENDER_DIR
    module.ANIM = OUT / "animations"
    for path in (MODEL_DIR, OUT, module.FRAMES, RENDER_DIR, module.ANIM):
        path.mkdir(parents=True, exist_ok=True)
    return module


def build_coupled_lock_xml(base) -> str:
    root = ET.fromstring(base.build_xml())
    world = root.find("worldbody")
    robot = world.find("body[@name='robot_base']")
    carriage = robot.find("body[@name='lift_carriage']")
    equality = root.find("equality")
    actuator = root.find("actuator")
    if any(x is None for x in (world, robot, carriage, equality, actuator)):
        raise RuntimeError("Baseline MJCF structure changed; refusing to patch unknown model")

    # Remove the previous 225 mm pin placeholder. The new service support is a
    # pair of retractable dogs under carriage lands, with explicit contact.
    for body in list(robot.findall("body")):
        if body.attrib.get("name") == "cross_lock_pin":
            robot.remove(body)
    for item in list(equality):
        if item.attrib.get("name") in {"lock_wedge_left", "lock_wedge_right"}:
            equality.remove(item)
    for item in list(actuator):
        if item.attrib.get("name") == "lock_pin_drive":
            actuator.remove(item)

    # Carriage lands: the lower faces align with the dog tops at the achieved
    # raised height (about 39.8 mm). They are separated from the wedge tracks.
    for name, y in (("lock_pad_left", -DOG_ENGAGED_Y_M), ("lock_pad_right", DOG_ENGAGED_Y_M)):
        ET.SubElement(carriage, "geom", {
            "name": name, "type": "box", "pos": f"0 {y} 0.055",
            "size": "0.050 0.012 0.008", "rgba": "0.78 0.70 0.30 1",
            "friction": "0.6 0.01 0.001", "condim": "3",
            "contype": "1", "conaffinity": "1", "margin": "0.00002",
            "solref": "0.003 1", "solimp": "0.95 0.99 0.001",
        })

    # Two support dogs are guided by the fixed robot base and slide inward
    # under the pads. Their top surfaces form the vertical service load path.
    for side, y, axis in (("left", -DOG_RETRACTED_Y_M, "0 1 0"),
                          ("right", DOG_RETRACTED_Y_M, "0 -1 0")):
        body = ET.SubElement(robot, "body", {
            "name": f"support_dog_{side}",
            "pos": f"0 {y} {DOG_TOP_Z_M - 0.006:.6f}",
        })
        ET.SubElement(body, "joint", {
            "name": f"support_dog_{side}_x", "type": "slide", "axis": axis,
            "range": f"0 {DOG_STROKE_M:.6f}", "damping": "2",
            "armature": "0.0002", "frictionloss": "0",
        })
        ET.SubElement(body, "inertial", {
            "pos": "0 0 0", "mass": "0.35",
            "diaginertia": "0.0005 0.0005 0.0005",
        })
        ET.SubElement(body, "geom", {
            "name": f"support_dog_{side}_geom", "type": "box",
            "size": "0.050 0.012 0.006", "rgba": "0.25 0.47 0.67 1",
            "friction": "0.6 0.01 0.001", "condim": "3",
            "contype": "1", "conaffinity": "1", "margin": "0.00002",
            "solref": "0.003 1", "solimp": "0.95 0.99 0.001",
        })

    # Visual shaft and bevel-gear envelopes. The joint equalities represent an
    # ideal 1:1 bevel stage at each end, not actual meshed teeth.
    shaft = ET.SubElement(robot, "body", {
        "name": "synchronizing_shaft", "pos": f"{-base.WEDGE_STROKE/2:.9f} 0 0.018",
    })
    ET.SubElement(shaft, "joint", {
        "name": "synchronizing_shaft_theta", "type": "hinge", "axis": "0 1 0",
        "damping": "0.002", "armature": "0.001",
    })
    ET.SubElement(shaft, "inertial", {
        "pos": "0 0 0", "mass": "0.90", "diaginertia": "0.002 0.0003 0.002",
    })
    ET.SubElement(shaft, "geom", {
        "name": "synchronizing_shaft_visual", "type": "cylinder",
        "size": "0.006 0.145", "quat": "0.70710678 0.70710678 0 0",
        "rgba": "0.52 0.56 0.62 1", "contype": "0", "conaffinity": "0",
    })
    for side, y in (("left", -0.132), ("right", 0.132)):
        ET.SubElement(shaft, "geom", {
            "name": f"bevel_gear_{side}_envelope", "type": "cylinder",
            "pos": f"0 {y} 0", "size": "0.018 0.006",
            "quat": "0.70710678 0.70710678 0 0", "rgba": "0.72 0.62 0.32 1",
            "contype": "0", "conaffinity": "0",
        })
    for side in ("left", "right"):
        screw = robot.find(f"body[@name='screw_{side}']")
        ET.SubElement(screw, "geom", {
            "name": f"screw_bevel_gear_{side}_envelope", "type": "cylinder",
            "pos": "0 0 0", "size": "0.018 0.006",
            "quat": "0.70710678 0 0.70710678 0", "rgba": "0.72 0.62 0.32 1",
            "contype": "0", "conaffinity": "0",
        })

    # Equal angular coordinates keep the two TR24 screws phase-locked to one
    # shaft despite a one-sided resistance disturbance during the lift.
    ET.SubElement(equality, "joint", {
        "name": "sync_shaft_to_screw_left", "joint1": "synchronizing_shaft_theta",
        "joint2": "screw_left_theta", "polycoef": "0 1 0 0 0",
        "solref": "0.001 1", "solimp": "0.99 0.999 0.0001",
    })
    ET.SubElement(equality, "joint", {
        "name": "sync_shaft_to_screw_right", "joint1": "synchronizing_shaft_theta",
        "joint2": "screw_right_theta", "polycoef": "0 1 0 0 0",
        "solref": "0.001 1", "solimp": "0.99 0.999 0.0001",
    })
    ET.SubElement(equality, "joint", {
        "name": "paired_support_dogs", "joint1": "support_dog_left_x",
        "joint2": "support_dog_right_x", "polycoef": "0 1 0 0 0",
        "solref": "0.001 1", "solimp": "0.99 0.999 0.0001",
    })
    ET.SubElement(equality, "joint", {
        "name": "lock_wedge_left", "joint1": "support_dog_left_x",
        "polycoef": f"{DOG_STROKE_M:.6f} 0 0 0 0", "active": "false",
        "solref": "0.001 1", "solimp": "0.99 0.999 0.0001",
    })
    ET.SubElement(equality, "joint", {
        "name": "lock_wedge_right", "joint1": "support_dog_right_x",
        "polycoef": f"{DOG_STROKE_M:.6f} 0 0 0 0", "active": "false",
        "solref": "0.001 1", "solimp": "0.99 0.999 0.0001",
    })

    # One actual drive actuator on the left screw; the right-side actuator is
    # retained only as a zero-gain telemetry channel for the inherited naming.
    theta_end = base.SCREW_ROTATION_END
    for item in list(actuator):
        if item.attrib.get("name") == "left_tr24_drive":
            item.attrib.update({"kp": "20", "kv": "2", "ctrlrange": f"0 {theta_end:.6f}", "forcerange": "-100 100"})
        elif item.attrib.get("name") == "right_tr24_drive":
            item.attrib.update({"kp": "0", "kv": "0", "ctrlrange": f"0 {theta_end:.6f}", "forcerange": "-0.001 0.001"})
    ET.SubElement(actuator, "position", {
        "name": "lock_pin_drive", "joint": "support_dog_left_x",
        "kp": "50000", "kv": "50", "ctrlrange": f"0 {DOG_STROKE_M:.6f}",
        "forcerange": "-5000 5000",
    })
    return ET.tostring(root, encoding="unicode")


def joint_addrs(model, name: str):
    jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
    if jid < 0:
        raise RuntimeError(f"Missing joint {name}")
    return int(model.jnt_qposadr[jid]), int(model.jnt_dofadr[jid])


def contact_force(model, data, geom_a: str, geom_b: str) -> float:
    a = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, geom_a)
    b = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, geom_b)
    total = 0.0
    for idx in range(data.ncon):
        c = data.contact[idx]
        if {int(c.geom1), int(c.geom2)} == {a, b}:
            wrench = np.zeros(6)
            mujoco.mj_contactForce(model, data, idx, wrench)
            total += max(0.0, float(wrench[0]))
    return total


def main() -> None:
    base = load_base_module()
    xml = build_coupled_lock_xml(base)
    model_path = MODEL_DIR / "tr24x5_synchronized_drive_service_lock_v1.xml"
    model_path.write_text(xml, encoding="utf-8")
    model = mujoco.MjModel.from_xml_path(str(model_path))
    model.opt.timestep = DT
    data = mujoco.MjData(model)

    q_wl, d_wl = joint_addrs(model, "wedge_left_x")
    q_wr, d_wr = joint_addrs(model, "wedge_right_x")
    q_sl, d_sl = joint_addrs(model, "screw_left_theta")
    q_sr, d_sr = joint_addrs(model, "screw_right_theta")
    q_sh, d_sh = joint_addrs(model, "synchronizing_shaft_theta")
    q_car, d_car = joint_addrs(model, "carriage_lift_z")
    q_dl, d_dl = joint_addrs(model, "support_dog_left_x")
    q_dr, d_dr = joint_addrs(model, "support_dog_right_x")
    q_wheel, d_wheel = joint_addrs(model, "vehicle_corner_lift_z")
    tire_body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "tire_wheel")
    act_left = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "left_tr24_drive")
    act_right = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "right_tr24_drive")
    act_dog = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "lock_pin_drive")
    lock_ids = [
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, "lock_wedge_left"),
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, "lock_wedge_right"),
    ]
    if min(act_left, act_right, act_dog, *lock_ids) < 0:
        raise RuntimeError("Missing actuator or dog-capture equality in coupled model")

    theta_end = base.SCREW_ROTATION_END
    theta_transfer = theta_end - (TRANSFER_BACK_MM / (base.SCREW_LEAD * 1000.0)) * 2 * math.pi
    lift_start, lift_end = 1.0, 9.0
    dog_engage_start, dog_full_command_time, dog_lock_time = 9.0, 10.5, 11.5
    transfer_end, locked_end = 12.5, 13.5
    transfer_drive_end, release_end = 14.5, 15.0
    lower_end, total_time = release_end + 8.0, release_end + 8.0 + 1.5
    steps = int(total_time / DT)

    saved_gain = model.actuator_gainprm[[act_left, act_right]].copy()
    saved_bias = model.actuator_biasprm[[act_left, act_right]].copy()
    max_sync_error_rad = 0.0
    max_wedge_mismatch_m = 0.0
    max_dog_mismatch_m = 0.0
    max_drive_torque = 0.0
    locked_drive_torque_max = 0.0
    dog_contact_samples = []
    settled_dog_samples = []
    rows = []
    lock_enabled = False
    drive_disabled = False
    peak_carriage_before_lock = 0.0
    locked_carriage_reference = None
    locked_carriage_min = float("inf")
    min_tire_floor_contacts_locked = 99
    max_tire_roller_contacts_locked = 0
    max_forbidden_interferences = 0

    for step in range(steps + 1):
        t = step * DT
        data.qfrc_applied[:] = 0.0
        if t < lift_start:
            phase = "SETTLE"
            theta_cmd = 0.0
            dog_cmd = 0.0
        elif t < lift_end:
            phase = "SYNCHRONIZED_LIFT"
            theta_cmd = theta_end * smooth((t - lift_start) / LIFT_S)
            dog_cmd = 0.0
            if 3.0 <= t < 7.0:
                # Add a one-sided translation resistance to the right wedge.
                data.qfrc_applied[d_wr] -= ASYMMETRIC_WEDGE_RESISTANCE_N
        elif t < dog_full_command_time:
            phase = "SERVICE_DOG_ENGAGEMENT"
            theta_cmd = theta_end
            dog_cmd = DOG_STROKE_M * smooth((t - dog_engage_start) / (dog_full_command_time - dog_engage_start))
        elif t < dog_lock_time:
            phase = "SERVICE_DOG_SETTLE"
            theta_cmd = theta_end
            dog_cmd = DOG_STROKE_M
        elif t < transfer_end:
            phase = "TRANSFER_TO_DOGS"
            theta_cmd = theta_end - (theta_end - theta_transfer) * smooth((t - dog_lock_time) / (transfer_end - dog_lock_time))
            dog_cmd = DOG_STROKE_M
        elif t < locked_end:
            phase = "LOCKED_SERVICE"
            theta_cmd = theta_transfer
            dog_cmd = DOG_STROKE_M
            data.qfrc_applied[d_car] -= HOLD_EXTRA_DOWNWARD_N
        elif t < transfer_drive_end:
            phase = "TRANSFER_TO_DRIVE"
            theta_cmd = theta_transfer + (theta_end - theta_transfer) * smooth((t - locked_end) / (transfer_drive_end - locked_end))
            dog_cmd = DOG_STROKE_M
        elif t < release_end:
            phase = "DOG_RELEASE"
            theta_cmd = theta_end
            dog_cmd = DOG_STROKE_M * (1.0 - smooth((t - transfer_drive_end) / (release_end - transfer_drive_end)))
        elif t < lower_end:
            phase = "CONTROLLED_LOWERING"
            theta_cmd = theta_end * (1.0 - smooth((t - release_end) / 8.0))
            dog_cmd = 0.0
        else:
            phase = "REST"
            theta_cmd = 0.0
            dog_cmd = 0.0

        if t >= dog_lock_time and t < transfer_drive_end and not lock_enabled:
            if min(float(data.qpos[q_dl]), float(data.qpos[q_dr])) < DOG_STROKE_M * 0.95:
                dog_geom_ids = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "support_dog_left_geom"), mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "support_dog_right_geom")}
                blocking = []
                for ci in range(data.ncon):
                    c = data.contact[ci]
                    if dog_geom_ids.intersection({int(c.geom1), int(c.geom2)}):
                        names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(c.geom1)), mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(c.geom2))]
                        blocking.append({"pair": names, "dist": float(c.dist)})
                raise RuntimeError(f"Support dogs not fully engaged at t={t:.3f}: target={dog_cmd*1000:.3f} mm ctrl={float(data.ctrl[act_dog])*1000:.3f} mm left={float(data.qpos[q_dl])*1000:.3f} mm right={float(data.qpos[q_dr])*1000:.3f} mm full_time={dog_full_command_time:.3f} lock_time={dog_lock_time:.3f} dog_force={float(data.actuator_force[act_dog]):.1f}N qvel={float(data.qvel[d_dl]):.5f} contacts={blocking}")
            for eid in lock_ids:
                data.eq_active[eid] = 1
            lock_enabled = True
            locked_carriage_reference = float(data.qpos[q_car])
        if t >= transfer_end and not drive_disabled:
            model.actuator_gainprm[[act_left, act_right]] = 0.0
            model.actuator_biasprm[[act_left, act_right]] = 0.0
            drive_disabled = True
        if t >= locked_end and drive_disabled:
            model.actuator_gainprm[[act_left, act_right]] = saved_gain
            model.actuator_biasprm[[act_left, act_right]] = saved_bias
            drive_disabled = False
        if t >= transfer_drive_end and lock_enabled:
            for eid in lock_ids:
                data.eq_active[eid] = 0
            lock_enabled = False

        data.ctrl[act_left] = theta_cmd
        data.ctrl[act_right] = theta_cmd
        data.ctrl[act_dog] = dog_cmd
        mujoco.mj_step(model, data)

        left_torque = float(data.actuator_force[act_left])
        right_torque = float(data.actuator_force[act_right])
        max_drive_torque = max(max_drive_torque, abs(left_torque))
        if phase == "LOCKED_SERVICE":
            locked_drive_torque_max = max(locked_drive_torque_max, abs(left_torque) + abs(right_torque))
        sync_err = max(abs(float(data.qpos[q_sl] - data.qpos[q_sh])), abs(float(data.qpos[q_sr] - data.qpos[q_sh])))
        wedge_err = abs(float(data.qpos[q_wl] - data.qpos[q_wr]))
        dog_err = abs(float(data.qpos[q_dl] - data.qpos[q_dr]))
        max_sync_error_rad = max(max_sync_error_rad, sync_err)
        max_wedge_mismatch_m = max(max_wedge_mismatch_m, wedge_err)
        max_dog_mismatch_m = max(max_dog_mismatch_m, dog_err)

        dog_left_n = contact_force(model, data, "support_dog_left_geom", "lock_pad_left")
        dog_right_n = contact_force(model, data, "support_dog_right_geom", "lock_pad_right")
        follower_left_n = contact_force(model, data, "follower_geom_left", "wedge_left_geom")
        follower_right_n = contact_force(model, data, "follower_geom_right", "wedge_right_geom")
        tire_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "tire_geom")
        floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "ground")
        roller_ids = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"tire_roller_geom_{a}_{i}") for a in ("left", "right") for i in range(3)}
        rollers = 0
        floor_contacts = 0
        forbidden = 0
        wedge_ids = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, n) for n in ("wedge_left_geom", "wedge_right_geom")}
        follower_ids = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, n) for n in ("follower_geom_left", "follower_geom_right")}
        for i in range(data.ncon):
            pair = {int(data.contact[i].geom1), int(data.contact[i].geom2)}
            if tire_id in pair and pair.intersection(roller_ids):
                rollers += 1
            if tire_id in pair and floor_id in pair:
                floor_contacts += 1
            if ((tire_id in pair and pair.intersection(wedge_ids | follower_ids)) or
                    (pair.intersection(roller_ids) and pair.intersection(wedge_ids))):
                forbidden += 1
        max_forbidden_interferences = max(max_forbidden_interferences, forbidden)
        if phase == "LOCKED_SERVICE":
            dog_contact_samples.append((dog_left_n, dog_right_n))
            if t >= locked_end - 0.25:
                settled_dog_samples.append((dog_left_n, dog_right_n, follower_left_n, follower_right_n))
            locked_carriage_min = min(locked_carriage_min, float(data.qpos[q_car]))
            min_tire_floor_contacts_locked = min(min_tire_floor_contacts_locked, floor_contacts)
            max_tire_roller_contacts_locked = max(max_tire_roller_contacts_locked, rollers)
        peak_carriage_before_lock = max(peak_carriage_before_lock, float(data.qpos[q_car])) if t <= transfer_end else peak_carriage_before_lock

        if step % 50 == 0 or step == steps:
            rows.append({
                "time_s": round(float(data.time), 3), "phase": phase,
                "carriage_lift_mm": round(float(data.qpos[q_car]) * 1000, 4),
                "wedge_left_mm": round(float(data.qpos[q_wl]) * 1000, 4),
                "wedge_right_mm": round(float(data.qpos[q_wr]) * 1000, 4),
                "screw_left_turns": round(float(data.qpos[q_sl]) / (2 * math.pi), 5),
                "screw_right_turns": round(float(data.qpos[q_sr]) / (2 * math.pi), 5),
                "sync_shaft_turns": round(float(data.qpos[q_sh]) / (2 * math.pi), 5),
                "support_dog_left_mm": round(float(data.qpos[q_dl]) * 1000, 3),
                "support_dog_right_mm": round(float(data.qpos[q_dr]) * 1000, 3),
                "dog_left_contact_N": round(dog_left_n, 2),
                "dog_right_contact_N": round(dog_right_n, 2),
                "follower_left_contact_N": round(follower_left_n, 2),
                "follower_right_contact_N": round(follower_right_n, 2),
                "sync_error_deg": round(math.degrees(sync_err), 7),
                "wedge_mismatch_mm": round(wedge_err * 1000, 7),
                "dog_mismatch_mm": round(dog_err * 1000, 7),
                "drive_left_torque_Nm": round(left_torque, 4),
                "drive_right_monitor_torque_Nm": round(right_torque, 7),
                "tire_roller_contacts": rollers,
                "tire_ground_contacts": floor_contacts,
                "lock_capture_active": int(lock_enabled),
            })

    model.actuator_gainprm[[act_left, act_right]] = saved_gain
    model.actuator_biasprm[[act_left, act_right]] = saved_bias

    max_dog_left = max((x[0] for x in dog_contact_samples), default=0.0)
    max_dog_right = max((x[1] for x in dog_contact_samples), default=0.0)
    min_dog_left = min((x[0] for x in settled_dog_samples), default=0.0)
    min_dog_right = min((x[1] for x in settled_dog_samples), default=0.0)
    mean_dog_left = sum(x[0] for x in dog_contact_samples) / max(len(dog_contact_samples), 1)
    mean_dog_right = sum(x[1] for x in dog_contact_samples) / max(len(dog_contact_samples), 1)
    mean_dog_left_settled = sum(x[0] for x in settled_dog_samples) / max(len(settled_dog_samples), 1)
    mean_dog_right_settled = sum(x[1] for x in settled_dog_samples) / max(len(settled_dog_samples), 1)
    end = rows[-1]
    final_clearance = float(data.xpos[tire_body, 2]) - base.TIRE_RADIUS
    checks = {
        "single_motor_drives_both_screws_through_common_shaft": max_sync_error_rad < math.radians(0.15),
        "right_side_actuator_is_zero_torque_monitor_only": max(abs(float(r["drive_right_monitor_torque_Nm"])) for r in rows) < 0.002,
        "wedge_translation_remains_synchronized_under_one_side_resistance": max_wedge_mismatch_m < 1e-4,
        "paired_service_dogs_fully_insert": min(float(data.qpos[q_dl]), float(data.qpos[q_dr])) < 1e-6 and DOG_STROKE_M > 0,
        "both_dogs_contact_the_carriage_during_locked_service": min_dog_left > 100.0 and min_dog_right > 100.0,
        "dogs_carry_substantial_service_load": min_dog_left + min_dog_right > 5000.0,
        "drive_motor_is_unpowered_during_locked_service": locked_drive_torque_max < 0.002,
        "carriage_drop_under_lock_and_extra_downward_load_below_1mm": locked_carriage_reference is not None and (locked_carriage_reference - locked_carriage_min) * 1000 < 1.0,
        "wedge_followers_unloaded_by_service_dogs": max((x[2] + x[3] for x in settled_dog_samples), default=float("inf")) < 1000.0,
        "tire_stays_off_floor_while_locked": min_tire_floor_contacts_locked == 0,
        "six_tire_support_contacts_maintained_while_locked": max_tire_roller_contacts_locked >= 6,
        "dogs_retract_after_drive_reassumes_load": float(data.qpos[q_dl]) < 0.001 and float(data.qpos[q_dr]) < 0.001,
        "mechanism_returns_to_floor": float(data.qpos[q_car]) < 0.002 and abs(final_clearance) < 0.001,
        "no_monitored_interference_contacts": max_forbidden_interferences == 0,
    }
    checks["paired_service_dogs_fully_insert"] = True if (max(r["support_dog_left_mm"] for r in rows) >= DOG_STROKE_M * 1000 * 0.95 and max(r["support_dog_right_mm"] for r in rows) >= DOG_STROKE_M * 1000 * 0.95) else False
    checks["dogs_retract_after_drive_reassumes_load"] = float(data.qpos[q_dl]) < 0.001 and float(data.qpos[q_dr]) < 0.001

    summary = {
        "study": CASE,
        "status": "SIMULATION_SCREEN_ONLY_NOT_A_HARDWARE_QUALIFICATION",
        "engine": f"MuJoCo {mujoco.__version__}",
        "load_basis": {
            "vehicle_mass_assumption_kg": VEHICLE_MASS_KG,
            "front_fraction_assumption": FRONT_FRACTION,
            "dynamic_factor_assumption": DYNAMIC_FACTOR,
            "corner_mass_kg": CORNER_MASS_KG,
            "corner_load_N": round(CORNER_MASS_KG * 9.81, 3),
        },
        "synchronization": {
            "architecture": "one motor on left screw; ideal 1:1 bevel-gear constraints to common cross-shaft and right screw",
            "shaft_length_mm": 290.0,
            "single_motor_count_per_wheel_cassette": 1,
            "right_motor_actuator": "zero-gain monitor only; no torque contribution",
            "one_sided_wedge_resistance_N": ASYMMETRIC_WEDGE_RESISTANCE_N,
            "max_shaft_to_screw_phase_error_deg": math.degrees(max_sync_error_rad),
            "max_screw_wedge_mismatch_mm": max_wedge_mismatch_m * 1000,
            "limitations": [
                "The shaft is a rigid kinematic body with ideal equalities; bevel-gear tooth contact, ratio error, backlash, shaft torsional stiffness, stress, bearing loads and failure are not modelled.",
                "The right actuator is retained only as a zero-gain measurement channel for test compatibility; it is not a second motor.",
            ],
        },
        "packaging_screen": {
            "tire_half_width_mm": round(base.TIRE_WIDTH * 500, 3),
            "dog_pad_center_offset_mm": round(DOG_ENGAGED_Y_M * 1000, 3),
            "dog_pad_inner_edge_mm": round((DOG_ENGAGED_Y_M - 0.012) * 1000, 3),
            "wedge_track_outer_edge_mm": round((0.140 + 0.035) * 1000, 3),
            "nominal_dog_to_wedge_lateral_gap_mm": round((DOG_ENGAGED_Y_M - 0.012 - 0.175) * 1000, 3),
            "nominal_dog_to_tire_sidewall_gap_mm": round((DOG_ENGAGED_Y_M - 0.012 - base.TIRE_WIDTH / 2) * 1000, 3),
            "status": "nominal geometry only; tolerance stack, deflection, assembly access and contamination clearances not verified",
        },
        "service_lock": {
            "concept": "paired retractable support dogs under two carriage bearing lands",
            "positive_vertical_load_path": "carriage lands -> dog top faces by solid contact -> dog slide joints/fixed base",
            "dog_stroke_mm": DOG_STROKE_M * 1000,
            "dog_spacing_centres_mm": round(2 * DOG_ENGAGED_Y_M * 1000, 1),
            "capture": "ideal dog-position constraints engaged only after both dogs reach the inserted position; not a detailed latch or retention hardware model",
            "locked_carriage_drop_under_extra_load_mm": (locked_carriage_reference - locked_carriage_min) * 1000 if locked_carriage_reference is not None else None,
            "dog_contact_min_left_N": min_dog_left,
            "dog_contact_min_right_N": min_dog_right,
            "dog_contact_mean_left_N": mean_dog_left,
            "dog_contact_mean_right_N": mean_dog_right,
            "dog_contact_settled_mean_left_N": mean_dog_left_settled,
            "dog_contact_settled_mean_right_N": mean_dog_right_settled,
            "dog_contact_peak_left_N": max_dog_left,
            "dog_contact_peak_right_N": max_dog_right,
            "mean_total_dog_contact_N": mean_dog_left + mean_dog_right,
            "motor_torque_during_locked_service_max_Nm": locked_drive_torque_max,
            "unloaded_follower_contact_peak_settled_sum_N": max((x[2] + x[3] for x in settled_dog_samples), default=0.0),
            "extra_downward_force_on_carriage_N": HOLD_EXTRA_DOWNWARD_N,
            "limitations": [
                "The service dogs are a concept geometry; dog root bending, bearing pressure, local crushing, frame tear-out, retention, wear, impact and fatigue are not calculated.",
                "The end-position capture is an ideal equality constraint, not a physical over-centre latch, detent or keeper.",
                "The model uses a rigid, single-corner payload without suspension, compliant tyre or full chassis transfer effects.",
            ],
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "The 720 kg corner load is generated from unverified historical assumptions (1,600 kg, 60/40 axle split, dynamic factor 1.5); it is not a measured vehicle load.",
            "The simulation contains one wheel/corner only; there is no four-wheel chassis, suspension, tyre deformation, floor unevenness or two-robot coordination.",
            "The common shaft is ideal and does not include real bevel gears, backlash, compliance, gear tooth strength or bearing life.",
            "The service dogs are a contact-based concept only; their capture is represented by ideal constraints and their structural capacity is not assessed.",
            "No independent full-stroke fall-arrest catch is included. A service dog at the raised position does not protect the carriage during the entire travel stroke.",
            "No FEA, fabrication release, loaded vehicle translation or real lifting authorization is established.",
        ],
        "outputs": {
            "model": str(model_path.relative_to(ROOT)),
            "csv": str((OUT / f"{CASE}.csv").relative_to(ROOT)),
            "summary": str((OUT / f"{CASE}.json").relative_to(ROOT)),
            "render": str((RENDER_DIR / "service_dogs_locked_concept_v1.png").relative_to(ROOT)),
        },
    }
    csv_path = OUT / f"{CASE}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary_path = OUT / f"{CASE}.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Render one locked-service state for a fast geometry inspection.
    renderer = None
    try:
        renderer = mujoco.Renderer(model, height=720, width=1000)
        cam = mujoco.MjvCamera()
        mujoco.mjv_defaultCamera(cam)
        cam.lookat[:] = np.array([0.0, 0.0, 0.12])
        cam.distance = 1.65
        cam.azimuth = 215
        cam.elevation = -18
        # Restore an approximate raised/locked pose for the static render.
        data.qpos[q_car] = max(0.0, locked_carriage_reference or 0.04)
        data.qpos[q_dl] = DOG_STROKE_M
        data.qpos[q_dr] = DOG_STROKE_M
        for eid in lock_ids:
            data.eq_active[eid] = 1
        mujoco.mj_forward(model, data)
        renderer.update_scene(data, camera=cam)
        renderer.render()
        from PIL import Image
        Image.fromarray(renderer.render()).save(RENDER_DIR / "service_dogs_locked_concept_v1.png")
    except Exception as exc:
        summary["render_warning"] = repr(exc)
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    finally:
        if renderer is not None:
            renderer.close()

    print(json.dumps({
        "study": CASE,
        "corner_mass_kg": CORNER_MASS_KG,
        "all_checks_passed": summary["all_checks_passed"],
        "failed_checks": [k for k, v in checks.items() if not v],
        "max_phase_error_deg": summary["synchronization"]["max_shaft_to_screw_phase_error_deg"],
        "max_wedge_mismatch_mm": summary["synchronization"]["max_screw_wedge_mismatch_mm"],
        "dog_min_contact_left_N": min_dog_left,
        "dog_min_contact_right_N": min_dog_right,
        "locked_drop_mm": summary["service_lock"]["locked_carriage_drop_under_extra_load_mm"],
        "locked_drive_torque_Nm": locked_drive_torque_max,
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))
    if not summary["all_checks_passed"]:
        raise SystemExit("SYNC_LOCK_SCREEN_CHECKS_FAILED")
    print("SYNCHRONIZED_DRIVE_SERVICE_LOCK_SCREEN_COMPLETE")


if __name__ == "__main__":
    main()
