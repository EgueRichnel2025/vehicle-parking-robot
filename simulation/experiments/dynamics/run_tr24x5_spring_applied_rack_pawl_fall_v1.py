#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Dynamic contact prototype of a spring-applied rack/pawl fall catch.

This is a simplified single-corner sensitivity model, not hardware qualification.
The 720 kg moving mass is an unverified historical load scenario.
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
CASE = "tr24x5_spring_applied_rack_pawl_fall_v1"
OUT = ROOT / "simulation/results" / CASE
MODEL_DIR = ROOT / "simulation/models/sensitivity" / CASE
DOC = ROOT / "docs/mechanical" / "tr24x5-spring-applied-rack-pawl-fall-v1.md"

MASS_KG = 720.0
PITCH = 0.003
BASE_Z = 0.100
STROKE = 0.040
SHELF = 0.001
PAD_HALF_Z = 0.0005
RETRACT = -0.012
SPRING_K = 8000.0
DT = 0.000025
RUN_S = 0.16
TEST_HEIGHTS_MM = (21.75, 22.75, 23.40)


def build_xml(dt: float) -> str:
    root = ET.Element("mujoco", {"model": CASE})
    ET.SubElement(root, "compiler", {"angle": "radian", "autolimits": "true"})
    ET.SubElement(root, "option", {
        "timestep": f"{dt:.7f}", "gravity": "0 0 -9.81",
        "integrator": "implicitfast", "solver": "Newton", "iterations": "120",
        "cone": "elliptic",
    })
    default = ET.SubElement(root, "default")
    ET.SubElement(default, "joint", {"damping": "0.05", "armature": "0.001"})
    ET.SubElement(default, "geom", {
        "friction": "0.6 0.01 0.001", "condim": "3",
        "solref": "0.002 1", "solimp": "0.99 0.999 0.0001",
        "margin": "0.00001",
    })
    world = ET.SubElement(root, "worldbody")
    ET.SubElement(world, "light", {"pos": "0.2 -0.4 0.5", "dir": "-0.2 0.3 -1"})
    ET.SubElement(world, "geom", {
        "name": "ground", "type": "plane", "size": "1 1 0.1",
        "rgba": "0.8 0.83 0.86 1",
    })

    # Fixed independent rack rails and explicit tooth shelves.
    for side, y in (("left", -0.050), ("right", 0.050)):
        ET.SubElement(world, "geom", {
            "name": f"rack_spine_{side}", "type": "box",
            "pos": f"0.064 {y:.6f} {BASE_Z + STROKE/2:.6f}",
            "size": f"0.004 0.004 {STROKE/2:.6f}",
            "rgba": "0.30 0.36 0.43 1",
        })
        for idx in range(math.floor(STROKE / PITCH) + 1):
            tooth_top = BASE_Z + idx * PITCH
            ET.SubElement(world, "geom", {
                "name": f"rack_tooth_{side}_{idx:02d}", "type": "box",
                "pos": f"0.049 {y:.6f} {tooth_top - SHELF/2:.6f}",
                "size": f"0.012 0.004 {SHELF/2:.6f}",
                "rgba": "0.76 0.59 0.22 1",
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

    # Pawl pad rests on the rack shelf after the spring advances its slider.
    for side, y in (("left", -0.050), ("right", 0.050)):
        pawl = ET.SubElement(carriage, "body", {
            "name": f"pawl_{side}", "pos": f"0.038 {y:.6f} 0",
        })
        ET.SubElement(pawl, "joint", {
            "name": f"pawl_slide_{side}", "type": "slide", "axis": "1 0 0",
            "range": f"{RETRACT:.6f} 0",
            "stiffness": f"{SPRING_K:.1f}", "springref": "0",
            "damping": "2.0", "armature": "0.0002",
            "solreflimit": "0.001 1", "solimplimit": "0.999 0.9999 0.0001",
        })
        ET.SubElement(pawl, "inertial", {
            "pos": "0 0 0", "mass": "0.12",
            "diaginertia": "0.00001 0.00001 0.00001",
        })
        ET.SubElement(pawl, "geom", {
            "name": f"pawl_pad_{side}", "type": "box",
            "size": "0.005 0.004 0.0005",
            "rgba": "0.20 0.58 0.40 1",
            "friction": "0.6 0.01 0.001", "condim": "3",
            "solref": "0.002 1", "solimp": "0.99 0.999 0.0001",
        })

    actuator = ET.SubElement(root, "actuator")
    ET.SubElement(actuator, "position", {
        "name": "lift_drive", "joint": "carriage_z",
        "kp": "1000000", "kv": "25000",
        "ctrlrange": f"0 {STROKE:.6f}", "forcerange": "0 30000",
    })
    for side in ("left", "right"):
        ET.SubElement(actuator, "position", {
            "name": f"pawl_retract_{side}", "joint": f"pawl_slide_{side}",
            "kp": "100000", "kv": "1000",
            "ctrlrange": f"{RETRACT:.6f} 0", "forcerange": "-500 500",
        })
    return ET.tostring(root, encoding="unicode")


def obj_id(model, obj, name: str) -> int:
    ident = mujoco.mj_name2id(model, obj, name)
    if ident < 0:
        raise RuntimeError(f"Missing model object: {name}")
    return int(ident)


def pad_force(model, data, side: str) -> float:
    pad = obj_id(model, mujoco.mjtObj.mjOBJ_GEOM, f"pawl_pad_{side}")
    total = 0.0
    for i in range(data.ncon):
        c = data.contact[i]
        if pad not in (int(c.geom1), int(c.geom2)):
            continue
        other = int(c.geom2 if int(c.geom1) == pad else c.geom1)
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, other) or ""
        if not name.startswith(f"rack_tooth_{side}_"):
            continue
        wrench = np.zeros(6)
        mujoco.mj_contactForce(model, data, i, wrench)
        total += max(0.0, float(wrench[0]))
    return total


def turn_off_actuator(model, name: str) -> None:
    aid = obj_id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
    model.actuator_gainprm[aid, :] = 0.0
    model.actuator_biasprm[aid, :] = 0.0


def simulate(height_mm: float, failed_side: str | None, dt: float = DT) -> dict:
    model = mujoco.MjModel.from_xml_string(build_xml(dt))
    data = mujoco.MjData(model)
    joints = {
        n: int(model.jnt_qposadr[obj_id(model, mujoco.mjtObj.mjOBJ_JOINT, n)])
        for n in ("carriage_z", "pawl_slide_left", "pawl_slide_right")
    }
    lift_dof = int(model.jnt_dofadr[obj_id(model, mujoco.mjtObj.mjOBJ_JOINT, "carriage_z")])
    lift_aid = obj_id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "lift_drive")

    data.qpos[joints["carriage_z"]] = height_mm / 1000.0
    data.qpos[joints["pawl_slide_left"]] = RETRACT
    data.qpos[joints["pawl_slide_right"]] = RETRACT
    # Pre-bias the position servo by P/Kp so it supports gravity at zero speed.
    # Without this, the model begins the fault test while already sagging.
    data.ctrl[lift_aid] = height_mm / 1000.0 + (MASS_KG * 9.81 / 1_000_000.0)
    for side in ("left", "right"):
        aid = obj_id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"pawl_retract_{side}")
        data.ctrl[aid] = RETRACT
    mujoco.mj_forward(model, data)

    # Settle the held state; then simultaneously cut lift power and pawl retraction.
    for _ in range(round(0.01 / dt)):
        mujoco.mj_step(model, data)
    q_before = float(data.qpos[joints["carriage_z"]])
    v_before = float(data.qvel[lift_dof])
    for name in ("lift_drive", "pawl_retract_left", "pawl_retract_right"):
        turn_off_actuator(model, name)

    if failed_side:
        pad = obj_id(model, mujoco.mjtObj.mjOBJ_GEOM, f"pawl_pad_{failed_side}")
        model.geom_contype[pad] = 0
        model.geom_conaffinity[pad] = 0

    first_contact = {s: None for s in ("left", "right")}
    peak_force = {s: 0.0 for s in ("left", "right")}
    impulse = {s: 0.0 for s in ("left", "right")}
    min_height = q_before
    final_speed = 0.0

    for step in range(round(RUN_S / dt)):
        mujoco.mj_step(model, data)
        t = (step + 1) * dt
        q = float(data.qpos[joints["carriage_z"]])
        min_height = min(min_height, q)
        final_speed = float(data.qvel[lift_dof])
        for side in ("left", "right"):
            force = pad_force(model, data, side)
            peak_force[side] = max(peak_force[side], force)
            impulse[side] += force * dt
            if force > 1.0 and first_contact[side] is None:
                first_contact[side] = t

    active = [s for s in ("left", "right") if s != failed_side]
    catches_contacted = all(first_contact[s] is not None for s in active)
    return {
        "scenario": "one_catch_disabled" if failed_side else "two_catches_available",
        "failed_side": failed_side or "none",
        "initial_height_mm": height_mm,
        "height_at_power_cut_mm": round(q_before * 1000, 6),
        "speed_at_power_cut_mm_s": round(v_before * 1000, 6),
        "first_contact_ms": {s: None if first_contact[s] is None else round(first_contact[s]*1000, 4) for s in ("left", "right")},
        "peak_contact_force_N": {s: round(peak_force[s], 3) for s in ("left", "right")},
        "contact_impulse_Ns": {s: round(impulse[s], 5) for s in ("left", "right")},
        "downward_travel_before_minimum_mm": round((q_before - min_height)*1000, 5),
        "minimum_height_mm": round(min_height*1000, 6),
        "final_height_mm": round(float(data.qpos[joints["carriage_z"]])*1000, 6),
        "final_vertical_speed_mm_s": round(final_speed*1000, 5),
        "active_catch_contact_detected": catches_contacted,
        "peak_force_on_active_catch_N": round(max(peak_force[s] for s in active), 3),
        "remained_inside_carriage_stroke": min_height >= -1e-8,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODEL_DIR / f"{CASE}.xml"
    model_path.write_text(build_xml(DT), encoding="utf-8")

    rows = []
    for height in TEST_HEIGHTS_MM:
        rows.append(simulate(height, None))
        rows.append(simulate(height, "left"))
        rows.append(simulate(height, "right"))

    # Convergence is checked on the worst-height single-catch fault case.
    coarse = simulate(TEST_HEIGHTS_MM[-1], "right", DT)
    fine = simulate(TEST_HEIGHTS_MM[-1], "right", DT/2)
    coarse_peak = max(coarse["peak_contact_force_N"].values())
    fine_peak = max(fine["peak_contact_force_N"].values())
    convergence = {
        "coarse_time_step_s": DT, "fine_time_step_s": DT/2,
        "coarse_peak_contact_force_N": coarse_peak,
        "fine_peak_contact_force_N": fine_peak,
        "relative_peak_difference": abs(fine_peak-coarse_peak)/max(fine_peak, 1.0),
    }

    summary = {
        "study": CASE,
        "status": "DYNAMIC_CONTACT_PROTOTYPE_NOT_HARDWARE_QUALIFICATION",
        "load_assumption": {
            "moving_mass_kg": MASS_KG, "gravity_m_s2": 9.81,
            "weight_N": round(MASS_KG*9.81, 3),
            "basis": "unverified 1600 kg vehicle, 60% front axle, 1.5 dynamic factor",
            "verified": False,
        },
        "model_parameters": {
            "stroke_mm": STROKE*1000, "rack_pitch_mm": PITCH*1000,
            "shelf_thickness_mm": SHELF*1000, "pawl_pad_thickness_mm": PAD_HALF_Z*2000,
            "pawl_retraction_mm": abs(RETRACT)*1000,
            "pawl_linear_spring_stiffness_N_m": SPRING_K,
            "integration_timestep_s": DT,
            "contact_is_explicit": True, "ideal_lock_equalities": 0,
            "power_loss": "lift servo and both pawl retract servos disabled; linear springs remain active",
            "single_failure": "one pawl pad collision disabled; opposite pawl remains active",
        },
        "cases": rows,
        "time_step_sensitivity": convergence,
        "limitations": [
            "The 720 kg mass is an unverified assumption, not a measured wheel load.",
            "Rack shelves and pawl pads are simplified rectangular rigid bodies; no inclined ratchet face or manufactured tooth profile is represented.",
            "Pawl springs are linearized joint springs; preload, fatigue, guides, pawl pivot and positive keeper are not designed.",
            "Carriage is constrained to vertical translation; roll, yaw, rack misalignment and unequal frame flexibility are excluded.",
            "Rack anchors are fixed to world; rail bending, fasteners, welds, frame failure and independent load-path strength are not assessed.",
            "Contact peak force is sensitive to solver, timestep, contact softness and simplified geometry; it is not an allowable or rated load.",
            "This run starts from a held intermediate height; complete powered lifting, upward ratcheting and controlled release are not validated.",
            "No FEA, tolerance, fatigue, wear, physical impact test or component selection has been performed.",
            "No vehicle lifting, fabrication or service authorization is granted.",
        ],
        "outputs": {
            "model": str(model_path.relative_to(ROOT)),
            "csv": str((OUT/f"{CASE}.csv").relative_to(ROOT)),
            "json": str((OUT/f"{CASE}.json").relative_to(ROOT)),
            "documentation": str(DOC.relative_to(ROOT)),
        },
    }

    csv_path = OUT / f"{CASE}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        fields = ["scenario", "failed_side", "initial_height_mm", "downward_travel_before_minimum_mm",
                  "peak_contact_force_N", "first_contact_ms", "contact_impulse_Ns",
                  "active_catch_contact_detected", "remained_inside_carriage_stroke"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            writer.writerow({
                "scenario": r["scenario"], "failed_side": r["failed_side"],
                "initial_height_mm": r["initial_height_mm"],
                "downward_travel_before_minimum_mm": r["downward_travel_before_minimum_mm"],
                "peak_contact_force_N": json.dumps(r["peak_contact_force_N"]),
                "first_contact_ms": json.dumps(r["first_contact_ms"]),
                "contact_impulse_Ns": json.dumps(r["contact_impulse_Ns"]),
                "active_catch_contact_detected": r["active_catch_contact_detected"],
                "remained_inside_carriage_stroke": r["remained_inside_carriage_stroke"],
            })
    (OUT/f"{CASE}.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(json.dumps({
        "study": CASE, "case_count": len(rows), "cases": [
            {k: r[k] for k in ("scenario", "failed_side", "initial_height_mm",
                "downward_travel_before_minimum_mm", "peak_force_on_active_catch_N",
                "active_catch_contact_detected", "remained_inside_carriage_stroke")}
            for r in rows
        ], "time_step_sensitivity": convergence, "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
