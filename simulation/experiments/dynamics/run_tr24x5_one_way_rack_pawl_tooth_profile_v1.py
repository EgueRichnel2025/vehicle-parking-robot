#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""One-way rack tooth profile and spring-pawl contact study, TR24x5.

The rack tooth is an explicit convex trapezoidal prism with an inclined
approach flank and a horizontal retention shelf. Pawl contact is a sphere,
not an ideal equality constraint. This remains a simplified single-corner
sensitivity model, not a hardware qualification.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_one_way_rack_pawl_tooth_profile_v1"
OUT = ROOT / "simulation/results" / CASE
MODEL_DIR = ROOT / "simulation/models/sensitivity" / CASE

MASS_KG = 720.0
PITCH = 0.003
BASE_Z = 0.100
STROKE = 0.040
RACK_ROOT_X = 0.060
RACK_TIP_X = 0.056
RACK_HALF_WIDTH_Y = 0.004
PAWL_BASE_X = 0.0580
PAWL_RADIUS = 0.00075
PAWL_RETRACT = -0.008
SPRING_K = 10000.0
LIFT_SERVO_KP = 5_000_000.0
LIFT_RATE_M_S = 0.005
DT = 0.000025
RUN_S = 0.14
CUT_RETRACTION_LEVELS_MM = (0.5, 1.5, 2.5)
PREFAULT_LIFT_TARGET_MM = 35.0
PREFAULT_MAX_S = 2.70
UP_START_MM = 21.75
UP_TARGET_MM = 27.75
UP_RUN_S = 1.50


def build_xml(dt: float) -> str:
    root = ET.Element("mujoco", {"model": CASE})
    ET.SubElement(root, "compiler", {"angle": "radian", "autolimits": "true"})
    ET.SubElement(root, "option", {
        "timestep": f"{dt:.8f}", "gravity": "0 0 -9.81",
        "integrator": "implicitfast", "solver": "Newton",
        "iterations": "160", "cone": "elliptic",
    })
    default = ET.SubElement(root, "default")
    ET.SubElement(default, "joint", {"damping": "0.05", "armature": "0.001"})
    ET.SubElement(default, "geom", {
        "friction": "0.25 0.005 0.0001", "condim": "3",
        "solref": "0.002 1", "solimp": "0.99 0.999 0.0001",
        "margin": "0.000005",
    })
    asset = ET.SubElement(root, "asset")

    # One convex trapezoidal prism. In x-z section, the lower flank is inclined
    # from the rack root to the nose. A short vertical nose and horizontal top
    # shelf provide the positive downward retention face.
    vertices = (
        f"{RACK_ROOT_X} {-RACK_HALF_WIDTH_Y} -0.0015 "
        f"{RACK_TIP_X} {-RACK_HALF_WIDTH_Y} 0.0005 "
        f"{RACK_TIP_X} {-RACK_HALF_WIDTH_Y} 0.0015 "
        f"{RACK_ROOT_X} {-RACK_HALF_WIDTH_Y} 0.0015 "
        f"{RACK_ROOT_X} {RACK_HALF_WIDTH_Y} -0.0015 "
        f"{RACK_TIP_X} {RACK_HALF_WIDTH_Y} 0.0005 "
        f"{RACK_TIP_X} {RACK_HALF_WIDTH_Y} 0.0015 "
        f"{RACK_ROOT_X} {RACK_HALF_WIDTH_Y} 0.0015"
    )
    faces = (
        "0 1 2 0 2 3 4 6 5 4 7 6 "
        "0 4 5 0 5 1 1 5 6 1 6 2 "
        "2 6 7 2 7 3 3 7 4 3 4 0"
    )
    ET.SubElement(asset, "mesh", {
        "name": "one_way_rack_tooth_profile",
        "vertex": vertices, "face": faces,
    })

    world = ET.SubElement(root, "worldbody")
    ET.SubElement(world, "light", {"pos": "0.2 -0.4 0.5", "dir": "-0.2 0.3 -1"})
    ET.SubElement(world, "geom", {
        "name": "ground", "type": "plane", "size": "1 1 0.1",
        "rgba": "0.8 0.83 0.86 1",
    })

    # Twin independent vertical rack spines and one-way tooth profiles.
    n_teeth = math.ceil(STROKE / PITCH) + 2
    for side, y in (("left", -0.050), ("right", 0.050)):
        ET.SubElement(world, "geom", {
            "name": f"rack_spine_{side}", "type": "box",
            "pos": f"0.064 {y:.6f} {BASE_Z + STROKE/2:.6f}",
            "size": f"0.004 0.004 {STROKE/2 + 0.004:.6f}",
            "rgba": "0.30 0.36 0.43 1",
        })
        for idx in range(n_teeth):
            z = BASE_Z + idx * PITCH - 0.0015
            ET.SubElement(world, "geom", {
                "name": f"rack_tooth_{side}_{idx:02d}",
                "type": "mesh", "mesh": "one_way_rack_tooth_profile",
                "pos": f"0 {y:.6f} {z:.8f}", "rgba": "0.76 0.59 0.22 1",
                "friction": "0.25 0.005 0.0001", "condim": "3",
                "solref": "0.002 1", "solimp": "0.99 0.999 0.0001",
                "margin": "0.000005",
            })

    carriage = ET.SubElement(world, "body", {"name": "loaded_carriage", "pos": f"0 0 {BASE_Z:.6f}"})
    ET.SubElement(carriage, "joint", {
        "name": "carriage_z", "type": "slide", "axis": "0 0 1",
        "range": f"0 {STROKE:.6f}", "damping": "0.05", "armature": "0.001",
        "solreflimit": "0.001 1", "solimplimit": "0.999 0.9999 0.0001",
    })
    ET.SubElement(carriage, "inertial", {
        "pos": "0 0 0", "mass": f"{MASS_KG:.6f}",
        "diaginertia": "0.35 0.35 0.35",
    })
    ET.SubElement(carriage, "geom", {
        "name": "carriage_visual", "type": "box", "pos": "0 0 0",
        "size": "0.028 0.075 0.004", "rgba": "0.20 0.38 0.55 1",
        "contype": "0", "conaffinity": "0",
    })

    # Each pawl uses a spring-loaded horizontal slide and a rounded contact tip.
    for side, y in (("left", -0.050), ("right", 0.050)):
        pawl = ET.SubElement(carriage, "body", {
            "name": f"pawl_{side}", "pos": f"{PAWL_BASE_X:.6f} {y:.6f} 0",
        })
        ET.SubElement(pawl, "joint", {
            "name": f"pawl_slide_{side}", "type": "slide", "axis": "1 0 0",
            "range": f"{PAWL_RETRACT:.6f} 0",
            "stiffness": f"{SPRING_K:.1f}", "springref": "0",
            "damping": "2.0", "armature": "0.0002",
            "solreflimit": "0.001 1", "solimplimit": "0.999 0.9999 0.0001",
        })
        ET.SubElement(pawl, "inertial", {
            "pos": "0 0 0", "mass": "0.12",
            "diaginertia": "0.00001 0.00001 0.00001",
        })
        ET.SubElement(pawl, "geom", {
            "name": f"pawl_tip_{side}", "type": "sphere",
            "size": f"{PAWL_RADIUS:.7f}",
            "rgba": "0.20 0.58 0.40 1",
            "friction": "0.25 0.005 0.0001", "condim": "3",
            "solref": "0.002 1", "solimp": "0.99 0.999 0.0001",
            "margin": "0.000005",
        })

    actuator = ET.SubElement(root, "actuator")
    ET.SubElement(actuator, "position", {
        "name": "lift_drive", "joint": "carriage_z",
        "kp": f"{LIFT_SERVO_KP:.1f}", "kv": "40000",
        "ctrlrange": f"0 {STROKE:.6f}", "forcerange": "0 30000",
    })
    for side in ("left", "right"):
        ET.SubElement(actuator, "position", {
            "name": f"pawl_retract_{side}", "joint": f"pawl_slide_{side}",
            "kp": "100000", "kv": "1000",
            "ctrlrange": f"{PAWL_RETRACT:.6f} 0", "forcerange": "-500 500",
        })
    return ET.tostring(root, encoding="unicode")


def obj_id(model, obj, name: str) -> int:
    ident = mujoco.mj_name2id(model, obj, name)
    if ident < 0:
        raise RuntimeError(f"Missing MuJoCo object: {name}")
    return int(ident)


def contact_components(model, data, side: str) -> dict[str, float]:
    """Return contact-normal magnitude and its world-vertical component."""
    pad_id = obj_id(model, mujoco.mjtObj.mjOBJ_GEOM, f"pawl_tip_{side}")
    totals = {"normal": 0.0, "vertical": 0.0, "retention_vertical": 0.0}
    for idx in range(data.ncon):
        c = data.contact[idx]
        if pad_id not in (int(c.geom1), int(c.geom2)):
            continue
        other = int(c.geom2 if int(c.geom1) == pad_id else c.geom1)
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, other) or ""
        if not name.startswith(f"rack_tooth_{side}_"):
            continue
        wrench = np.zeros(6)
        mujoco.mj_contactForce(model, data, idx, wrench)
        normal_force = max(0.0, float(wrench[0]))
        normal_z = abs(float(c.frame[2]))
        vertical_force = normal_force * normal_z
        totals["normal"] += normal_force
        totals["vertical"] += vertical_force
        # A near-horizontal bearing face has a near-vertical contact normal.
        if normal_z >= 0.95:
            totals["retention_vertical"] += vertical_force
    return totals


def turn_off(model, name: str) -> None:
    aid = obj_id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
    model.actuator_gainprm[aid, :] = 0.0
    model.actuator_biasprm[aid, :] = 0.0


def simulate_fall(cut_retraction_mm: float, failed_side: str | None, dt: float = DT) -> dict:
    model = mujoco.MjModel.from_xml_string(build_xml(dt))
    data = mujoco.MjData(model)
    qids = {
        n: int(model.jnt_qposadr[obj_id(model, mujoco.mjtObj.mjOBJ_JOINT, n)])
        for n in ("carriage_z", "pawl_slide_left", "pawl_slide_right")
    }
    lift_dof = int(model.jnt_dofadr[obj_id(model, mujoco.mjtObj.mjOBJ_JOINT, "carriage_z")])
    lift_aid = obj_id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "lift_drive")

    # Start a powered ascent with both passive pawls engaged. Inject the fault
    # while the leading pawl is being pushed back by an approach ramp.
    prefault_start_m = UP_START_MM/1000
    data.qpos[qids["carriage_z"]] = prefault_start_m
    data.qpos[qids["pawl_slide_left"]] = 0.0
    data.qpos[qids["pawl_slide_right"]] = 0.0
    data.ctrl[lift_aid] = prefault_start_m + MASS_KG*9.81/LIFT_SERVO_KP
    for side in ("left", "right"):
        turn_off(model, f"pawl_retract_{side}")
    mujoco.mj_forward(model, data)

    trigger_time = None
    max_trigger_retraction = 0.0
    trigger_steps = round(PREFAULT_MAX_S/dt)
    for step in range(trigger_steps):
        commanded_height = min(
            PREFAULT_LIFT_TARGET_MM/1000,
            prefault_start_m + LIFT_RATE_M_S*(step+1)*dt,
        )
        data.ctrl[lift_aid] = commanded_height + MASS_KG*9.81/LIFT_SERVO_KP
        mujoco.mj_step(model, data)
        current = max(
            -float(data.qpos[qids["pawl_slide_left"]])*1000,
            -float(data.qpos[qids["pawl_slide_right"]])*1000,
        )
        max_trigger_retraction = max(max_trigger_retraction, current)
        if current >= cut_retraction_mm:
            trigger_time = (step+1)*dt
            break
    if trigger_time is None:
        raise RuntimeError(
            f"Pawl did not reach {cut_retraction_mm:.3f} mm retraction before fault injection; "
            f"maximum observed {max_trigger_retraction:.3f} mm"
        )

    q_before = float(data.qpos[qids["carriage_z"]])
    v_before = float(data.qvel[lift_dof])
    pawl_before = {
        s: float(data.qpos[qids[f"pawl_slide_{s}"]])*1000 for s in ("left", "right")
    }

    # Power loss removes only the primary lift drive. The pawl springs remain
    # active. The selected single-catch fault disables one pawl contact path.
    turn_off(model, "lift_drive")
    if failed_side:
        gid = obj_id(model, mujoco.mjtObj.mjOBJ_GEOM, f"pawl_tip_{failed_side}")
        model.geom_contype[gid] = 0
        model.geom_conaffinity[gid] = 0

    first_contact = {s: None for s in ("left", "right")}
    first_retention = {s: None for s in ("left", "right")}
    peak_normal = {s: 0.0 for s in ("left", "right")}
    peak_vertical = {s: 0.0 for s in ("left", "right")}
    peak_retention = {s: 0.0 for s in ("left", "right")}
    vertical_impulse = {s: 0.0 for s in ("left", "right")}
    retention_impulse = {s: 0.0 for s in ("left", "right")}
    min_height = q_before
    max_height = q_before
    max_pawl_retraction = {s: 0.0 for s in ("left", "right")}
    steps = round(RUN_S / dt)
    for step in range(steps):
        mujoco.mj_step(model, data)
        t = (step+1)*dt
        q_now = float(data.qpos[qids["carriage_z"]])
        min_height = min(min_height, q_now)
        max_height = max(max_height, q_now)
        for side in ("left", "right"):
            pq = float(data.qpos[qids[f"pawl_slide_{side}"]])
            max_pawl_retraction[side] = max(max_pawl_retraction[side], -pq*1000)
            components = contact_components(model, data, side)
            peak_normal[side] = max(peak_normal[side], components["normal"])
            peak_vertical[side] = max(peak_vertical[side], components["vertical"])
            peak_retention[side] = max(peak_retention[side], components["retention_vertical"])
            vertical_impulse[side] += components["vertical"]*dt
            retention_impulse[side] += components["retention_vertical"]*dt
            if components["normal"] > 1.0 and first_contact[side] is None:
                first_contact[side] = t
            if components["retention_vertical"] > 100.0 and first_retention[side] is None:
                first_retention[side] = t

    active = [s for s in ("left", "right") if s != failed_side]
    final_height = float(data.qpos[qids["carriage_z"]])*1000
    final_speed = float(data.qvel[lift_dof])*1000
    final_retention = {
        s: contact_components(model, data, s)["retention_vertical"]
        for s in ("left", "right")
    }
    final_active_support = sum(final_retention[s] for s in active)
    return {
        "scenario": "single_pawl_fault" if failed_side else "both_pawls",
        "failed_side": failed_side or "none",
        "cut_retraction_threshold_mm": cut_retraction_mm,
        "fault_trigger_time_ms": round(trigger_time*1000, 4),
        "height_at_power_cut_mm": round(q_before*1000, 6),
        "speed_at_power_cut_mm_s": round(v_before*1000, 5),
        "pawl_slide_at_power_cut_mm": {s: round(pawl_before[s], 4) for s in ("left", "right")},
        "first_rack_contact_ms": {s: None if first_contact[s] is None else round(first_contact[s]*1000, 4) for s in ("left", "right")},
        "first_retention_face_contact_ms": {s: None if first_retention[s] is None else round(first_retention[s]*1000, 4) for s in ("left", "right")},
        "max_pawl_retraction_after_cut_mm": {s: round(max_pawl_retraction[s], 4) for s in ("left", "right")},
        "peak_normal_contact_force_N": {s: round(peak_normal[s], 3) for s in ("left", "right")},
        "peak_vertical_contact_force_N": {s: round(peak_vertical[s], 3) for s in ("left", "right")},
        "peak_retention_face_force_N": {s: round(peak_retention[s], 3) for s in ("left", "right")},
        "vertical_contact_impulse_Ns": {s: round(vertical_impulse[s], 5) for s in ("left", "right")},
        "retention_contact_impulse_Ns": {s: round(retention_impulse[s], 5) for s in ("left", "right")},
        "upward_coast_mm": round((max_height-q_before)*1000, 5),
        "post_cut_peak_to_trough_mm": round((max_height-min_height)*1000, 5),
        "net_drop_from_cut_mm": round((q_before-min_height)*1000, 5),
        "minimum_height_mm": round(min_height*1000, 6),
        "final_height_mm": round(final_height, 6),
        "final_vertical_speed_mm_s": round(final_speed, 5),
        "final_retention_face_force_N": {s: round(final_retention[s], 3) for s in ("left", "right")},
        "final_active_support_force_N": round(final_active_support, 3),
        "final_load_support_ratio": round(final_active_support/(MASS_KG*9.81), 5),
        "active_pawl_contact_detected": all(first_retention[s] is not None for s in active),
        "peak_active_vertical_force_N": round(max(peak_vertical[s] for s in active), 3),
        "peak_active_retention_force_N": round(max(peak_retention[s] for s in active), 3),
        "active_pawl_holds_load_at_end": final_active_support >= 0.90*(MASS_KG*9.81),
        "stayed_in_stroke": min_height >= -1e-8,
    }


def simulate_upward_ratchet(dt: float = DT) -> dict:
    model = mujoco.MjModel.from_xml_string(build_xml(dt))
    data = mujoco.MjData(model)
    q_lift = int(model.jnt_qposadr[obj_id(model, mujoco.mjtObj.mjOBJ_JOINT, "carriage_z")])
    dof_lift = int(model.jnt_dofadr[obj_id(model, mujoco.mjtObj.mjOBJ_JOINT, "carriage_z")])
    pawl_q = {
        s: int(model.jnt_qposadr[obj_id(model, mujoco.mjtObj.mjOBJ_JOINT, f"pawl_slide_{s}")])
        for s in ("left", "right")
    }
    lift_aid = obj_id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "lift_drive")
    data.qpos[q_lift] = UP_START_MM/1000
    data.ctrl[lift_aid] = UP_START_MM/1000 + MASS_KG*9.81/LIFT_SERVO_KP
    for side in ("left", "right"):
        data.qpos[pawl_q[side]] = 0.0
        turn_off(model, f"pawl_retract_{side}")
    mujoco.mj_forward(model, data)
    max_retract = {s: 0.0 for s in ("left", "right")}
    peak_normal = {s: 0.0 for s in ("left", "right")}
    peak_vertical = {s: 0.0 for s in ("left", "right")}
    peak_retention = {s: 0.0 for s in ("left", "right")}
    for step in range(round(UP_RUN_S/dt)):
        commanded_height = min(
            UP_TARGET_MM/1000,
            UP_START_MM/1000 + LIFT_RATE_M_S*(step+1)*dt,
        )
        data.ctrl[lift_aid] = commanded_height + MASS_KG*9.81/LIFT_SERVO_KP
        mujoco.mj_step(model, data)
        for side in ("left", "right"):
            max_retract[side] = max(max_retract[side], -float(data.qpos[pawl_q[side]])*1000)
            components = contact_components(model, data, side)
            peak_normal[side] = max(peak_normal[side], components["normal"])
            peak_vertical[side] = max(peak_vertical[side], components["vertical"])
            peak_retention[side] = max(peak_retention[side], components["retention_vertical"])
    height_before_loss = float(data.qpos[q_lift])*1000
    speed_before_loss = float(data.qvel[dof_lift])*1000
    pawl_before_loss = {s: float(data.qpos[pawl_q[s]])*1000 for s in ("left", "right")}

    # Verify the catch after losing drive torque at the raised position.
    turn_off(model, "lift_drive")
    loss_steps = round(0.15/dt)
    min_after_loss = height_before_loss
    max_after_loss = height_before_loss
    first_retention_after_loss = {s: None for s in ("left", "right")}
    peak_retention_after_loss = {s: 0.0 for s in ("left", "right")}
    for step in range(loss_steps):
        mujoco.mj_step(model, data)
        t = (step+1)*dt
        current_height = float(data.qpos[q_lift])*1000
        min_after_loss = min(min_after_loss, current_height)
        max_after_loss = max(max_after_loss, current_height)
        for side in ("left", "right"):
            force = contact_components(model, data, side)["retention_vertical"]
            peak_retention_after_loss[side] = max(peak_retention_after_loss[side], force)
            if force > 100.0 and first_retention_after_loss[side] is None:
                first_retention_after_loss[side] = t*1000

    final_height = float(data.qpos[q_lift])*1000
    final_speed = float(data.qvel[dof_lift])*1000
    final_retract = {s: float(data.qpos[pawl_q[s]])*1000 for s in ("left", "right")}
    final_contact = {s: contact_components(model, data, s) for s in ("left", "right")}
    return {
        "start_height_mm": UP_START_MM,
        "target_height_mm": UP_TARGET_MM,
        "height_before_drive_loss_mm": round(height_before_loss, 5),
        "speed_before_drive_loss_mm_s": round(speed_before_loss, 5),
        "pawl_slide_before_drive_loss_mm": {s: round(pawl_before_loss[s], 5) for s in ("left", "right")},
        "height_after_drive_loss_mm": round(final_height, 5),
        "speed_after_drive_loss_mm_s": round(final_speed, 5),
        "drop_after_drive_loss_mm": round(height_before_loss-min_after_loss, 5),
        "peak_to_trough_after_drive_loss_mm": round(max_after_loss-min_after_loss, 5),
        "first_retention_contact_after_drive_loss_ms": first_retention_after_loss,
        "peak_retention_force_after_drive_loss_N": {s: round(peak_retention_after_loss[s], 3) for s in ("left", "right")},
        "final_retention_face_force_N": {s: round(final_contact[s]["retention_vertical"], 3) for s in ("left", "right")},
        "maximum_pawl_retraction_during_ascent_mm": {s: round(max_retract[s], 5) for s in ("left", "right")},
        "final_pawl_slide_mm": {s: round(final_retract[s], 5) for s in ("left", "right")},
        "peak_pawl_normal_contact_force_during_ascent_N": {s: round(peak_normal[s], 3) for s in ("left", "right")},
        "peak_pawl_vertical_contact_force_during_ascent_N": {s: round(peak_vertical[s], 3) for s in ("left", "right")},
        "peak_pawl_retention_face_force_during_ascent_N": {s: round(peak_retention[s], 3) for s in ("left", "right")},
        "advanced_at_least_4mm": height_before_loss >= UP_START_MM+4.0,
        "both_pawls_carry_after_drive_loss": all(
            final_contact[s]["retention_vertical"] > 1000.0 for s in ("left", "right")
        ),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODEL_DIR / f"{CASE}.xml"
    model_path.write_text(build_xml(DT), encoding="utf-8")

    rows = []
    for retraction in CUT_RETRACTION_LEVELS_MM:
        rows.append(simulate_fall(retraction, None))
        rows.append(simulate_fall(retraction, "left"))
        rows.append(simulate_fall(retraction, "right"))

    ratchet = simulate_upward_ratchet(DT)
    worst = simulate_fall(CUT_RETRACTION_LEVELS_MM[-1], "right", DT)
    fine = simulate_fall(CUT_RETRACTION_LEVELS_MM[-1], "right", DT/2)
    coarse_peak = worst["peak_active_retention_force_N"]
    fine_peak = fine["peak_active_retention_force_N"]
    convergence = {
        "coarse_dt_s": DT, "fine_dt_s": DT/2,
        "coarse_peak_N": coarse_peak, "fine_peak_N": fine_peak,
        "relative_difference": abs(fine_peak-coarse_peak)/max(fine_peak, 1.0),
    }

    summary = {
        "study": CASE,
        "status": "ONE_WAY_TOOTH_CONTACT_PROTOTYPE_NOT_HARDWARE_QUALIFICATION",
        "load_assumption": {
            "moving_mass_kg": MASS_KG, "weight_N": round(MASS_KG*9.81, 3),
            "basis": "unverified 1600 kg vehicle / 60% front axle / 1.5 dynamic factor",
            "verified": False,
        },
        "fault_injection": {
            "trigger": "cut primary lift drive when max passive pawl retraction reaches the specified ramp-phase threshold",
            "retraction_thresholds_mm": list(CUT_RETRACTION_LEVELS_MM),
            "powered_ascent_start_mm": UP_START_MM,
            "powered_ascent_servo_target_mm": PREFAULT_LIFT_TARGET_MM,
            "powered_ascent_rate_mm_s": LIFT_RATE_M_S*1000,
        },
        "geometry": {
            "rack_pitch_mm": PITCH*1000,
            "profile": "convex trapezoidal tooth prism; inclined lower approach flank, short vertical nose, horizontal retention shelf",
            "pawl_tip": "rounded spherical contact tip on spring-loaded horizontal slide",
            "pawl_tip_radius_mm": PAWL_RADIUS*1000,
            "pawl_engaged_x_mm": PAWL_BASE_X*1000,
            "pawl_retraction_mm": abs(PAWL_RETRACT)*1000,
            "spring_stiffness_N_per_m": SPRING_K,
            "ideal_lock_equalities": 0,
            "contact_mesh": True,
        },
        "fall_cases": rows,
        "upward_ratchet": ratchet,
        "time_step_sensitivity": convergence,
        "limitations": [
            "720 kg is an unverified equivalent mass; actual vehicle corner load is not confirmed.",
            "The rack tooth profile is a simplified convex trapezoid; it is not a final involute, sawtooth or standards-based tooth form.",
            "The pawl is a spring-loaded linear slider, not a pinned rotating pawl; pivot, keeper and positive retention details are absent.",
            "The spring is a linearized joint spring; no physical spring, preload, fatigue, tolerance or temperature behavior is represented.",
            "The carriage has only vertical translation; roll, yaw, guide clearances and asymmetry in the support frame are excluded.",
            "Rack rails are rigidly fixed to world; tooth-root bending, rail bending, fasteners, welds, anchor failure and frame compliance are not assessed.",
            "Peak contact loads depend on idealized stiffness, solver and contact mesh; they are not rated loads or allowable stresses.",
            "The powered-upward pass is a limited kinematic ratchet check, not a complete lift/control or emergency-release validation.",
            "No FEA, fatigue, wear, manufacturing tolerance analysis or physical impact testing has been performed.",
            "No manufacture, vehicle lifting or service authorization is granted.",
        ],
        "outputs": {
            "script": f"simulation/experiments/dynamics/run_{CASE}.py",
            "model": str(model_path.relative_to(ROOT)),
            "csv": str((OUT/f"{CASE}.csv").relative_to(ROOT)),
            "json": str((OUT/f"{CASE}.json").relative_to(ROOT)),
        },
    }

    csv_path = OUT / f"{CASE}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        fields = [
            "scenario", "failed_side", "cut_retraction_threshold_mm",
            "fault_trigger_time_ms", "height_at_power_cut_mm",
            "speed_at_power_cut_mm_s", "pawl_slide_at_power_cut_mm",
            "net_drop_from_cut_mm", "upward_coast_mm",
            "post_cut_peak_to_trough_mm", "peak_active_retention_force_N",
            "final_active_support_force_N", "final_load_support_ratio",
            "active_pawl_holds_load_at_end", "final_height_mm",
            "final_vertical_speed_mm_s", "first_retention_face_contact_ms",
            "active_pawl_contact_detected", "stayed_in_stroke",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "scenario": row["scenario"],
                "failed_side": row["failed_side"],
                "cut_retraction_threshold_mm": row["cut_retraction_threshold_mm"],
                "fault_trigger_time_ms": row["fault_trigger_time_ms"],
                "height_at_power_cut_mm": row["height_at_power_cut_mm"],
                "speed_at_power_cut_mm_s": row["speed_at_power_cut_mm_s"],
                "pawl_slide_at_power_cut_mm": json.dumps(row["pawl_slide_at_power_cut_mm"]),
                "net_drop_from_cut_mm": row["net_drop_from_cut_mm"],
                "upward_coast_mm": row["upward_coast_mm"],
                "post_cut_peak_to_trough_mm": row["post_cut_peak_to_trough_mm"],
                "peak_active_retention_force_N": row["peak_active_retention_force_N"],
                "final_active_support_force_N": row["final_active_support_force_N"],
                "final_load_support_ratio": row["final_load_support_ratio"],
                "active_pawl_holds_load_at_end": row["active_pawl_holds_load_at_end"],
                "final_height_mm": row["final_height_mm"],
                "final_vertical_speed_mm_s": row["final_vertical_speed_mm_s"],
                "first_retention_face_contact_ms": json.dumps(row["first_retention_face_contact_ms"]),
                "active_pawl_contact_detected": row["active_pawl_contact_detected"],
                "stayed_in_stroke": row["stayed_in_stroke"],
            })
    (OUT/f"{CASE}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(json.dumps({
        "study": CASE,
        "fall_case_count": len(rows),
        "fall_cases": [{
            "cut_retraction_mm": r["cut_retraction_threshold_mm"],
            "scenario": r["scenario"],
            "failed_side": r["failed_side"],
            "cut_height_mm": r["height_at_power_cut_mm"],
            "net_drop_mm": r["net_drop_from_cut_mm"],
            "post_cut_peak_to_trough_mm": r["post_cut_peak_to_trough_mm"],
            "peak_active_retention_force_N": r["peak_active_retention_force_N"],
            "final_support_N": r["final_active_support_force_N"],
            "load_support_ratio": r["final_load_support_ratio"],
            "holds_load_at_end": r["active_pawl_holds_load_at_end"],
            "retention_contact": r["active_pawl_contact_detected"],
            "in_stroke": r["stayed_in_stroke"],
        } for r in rows],
        "upward_ratchet": ratchet,
        "time_step_sensitivity": convergence,
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
