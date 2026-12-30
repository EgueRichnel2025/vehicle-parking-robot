#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen static normal-load sharing across the nine V3 Mecanum barrel rollers.

This MuJoCo model uses a collision mesh derived from the saved Blender roller
proxy. It is a contact-distribution sensitivity study, not a physical wheel or
material/contact calibration.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MESH = ROOT / "assets/meshes/mecanum/compact_v2_mecanum_roller_contact_v1.obj"
MESH_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_contact_mesh_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_roller_ground_contact_v1.json"
CSV_OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_roller_ground_contact_v1.csv"

GRAVITY = 9.81
ROLLER_COUNT = 9
ROLLER_CENTRELINE_RADIUS_M = 0.0352
ROLLER_SKEW_DEG = 45.0
ROLLER_MASS_KG = 0.05
ROLLER_INERTIA_DIAGONAL_KG_M2 = (4.0e-6, 4.0e-6, 2.43e-6)
CONTACT_FRICTION = (0.55, 0.005, 0.0001)
CONTACT_SOLREF = (0.01, 1.0)
CONTACT_SOLIMP = (0.95, 0.99, 0.001)
TIMESTEP_S = 0.001
SETTLE_STEPS = 1200
AVERAGE_STEPS = 200


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def rotation_quaternion(matrix: np.ndarray) -> tuple[float, float, float, float]:
    """Convert a 3x3 body-to-world rotation matrix to MuJoCo wxyz quaternion."""
    quat = np.zeros(4, dtype=np.float64)
    mujoco.mju_mat2Quat(quat, np.asarray(matrix, dtype=np.float64).reshape(9))
    return tuple(float(value) for value in quat)


def roller_frame(theta: float, phase: float, hand: int) -> tuple[np.ndarray, np.ndarray]:
    angle = theta + phase
    radial = np.array((math.cos(angle), 0.0, math.sin(angle)), dtype=np.float64)
    tangent = np.array((-math.sin(angle), 0.0, math.cos(angle)), dtype=np.float64)
    skew = math.radians(ROLLER_SKEW_DEG)
    axis = tangent * math.cos(skew) + np.array((0.0, hand * math.sin(skew), 0.0))
    axis /= np.linalg.norm(axis)
    local_y = np.cross(axis, radial)
    local_y /= np.linalg.norm(local_y)
    body_to_world = np.column_stack((radial, local_y, axis))
    position = ROLLER_CENTRELINE_RADIUS_M * radial
    return position, body_to_world


def model_xml(
    mesh_bytes: bytes,
    phase_rad: float,
    hand: int,
    load_n: float,
    wheel_centre_height_m: float,
) -> str:
    total_mass = load_n / GRAVITY
    root_mass = total_mass - ROLLER_COUNT * ROLLER_MASS_KG
    if root_mass <= 0.0:
        raise ValueError("requested wheel load is too small for the roller-mass model")
    roller_inertia = " ".join(f"{value:.8g}" for value in ROLLER_INERTIA_DIAGONAL_KG_M2)

    bodies: list[str] = []
    for index in range(ROLLER_COUNT):
        theta = 2.0 * math.pi * index / ROLLER_COUNT
        position, rotation = roller_frame(theta, phase_rad, hand)
        quaternion = rotation_quaternion(rotation)
        x, y, z = (float(value) for value in position)
        qw, qx, qy, qz = quaternion
        bodies.append(
            f'<body name="roller_body_{index:02d}" pos="{x:.12g} {y:.12g} {z:.12g}" '
            f'quat="{qw:.12g} {qx:.12g} {qy:.12g} {qz:.12g}">'
            f'<joint name="roller_spin_{index:02d}" type="hinge" axis="0 0 1" damping="0.002"/>'
            f'<inertial pos="0 0 0" mass="{ROLLER_MASS_KG:.8g}" diaginertia="{roller_inertia}"/>'
            f'<geom name="roller_geom_{index:02d}" type="mesh" mesh="roller_mesh" '
            f'contype="1" conaffinity="2" condim="3"/>'
            '</body>'
        )

    mu = " ".join(f"{value:.8g}" for value in CONTACT_FRICTION)
    solref = " ".join(f"{value:.8g}" for value in CONTACT_SOLREF)
    solimp = " ".join(f"{value:.8g}" for value in CONTACT_SOLIMP)
    return f"""
<mujoco model="compact_v2_mecanum_single_wheel_contact_screen">
  <compiler angle="radian" autolimits="true" />
  <option timestep="{TIMESTEP_S}" gravity="0 0 -{GRAVITY}" integrator="implicitfast"
          cone="elliptic" solver="Newton" iterations="100" tolerance="1e-9" />
  <size njmax="3000" nconmax="500" />
  <default>
    <geom condim="3" friction="{mu}" solref="{solref}" solimp="{solimp}" />
  </default>
  <asset>
    <mesh name="roller_mesh" file="roller.obj" scale="1 1 1" />
  </asset>
  <worldbody>
    <geom name="ground" type="plane" pos="0 0 0" size="1 1 0.1"
          contype="2" conaffinity="1" friction="{mu}" solref="{solref}" solimp="{solimp}" />
    <body name="wheel_support" pos="0 0 {wheel_centre_height_m:.12g}">
      <joint name="vertical_support" type="slide" axis="0 0 1" damping="250" />
      <inertial pos="0 0 0" mass="{root_mass:.12g}" diaginertia="0.25 0.25 0.25" />
      {''.join(bodies)}
    </body>
  </worldbody>
</mujoco>
"""


def run_case(
    mesh_bytes: bytes,
    *,
    hand_name: str,
    hand: int,
    load_name: str,
    load_n: float,
    phase_deg: float,
    wheel_centre_height_m: float,
) -> dict[str, Any]:
    xml = model_xml(
        mesh_bytes,
        math.radians(phase_deg),
        hand,
        load_n,
        wheel_centre_height_m,
    )
    model = mujoco.MjModel.from_xml_string(xml, assets={"roller.obj": mesh_bytes})
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    roller_geom_ids = {
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"roller_geom_{index:02d}"): index
        for index in range(ROLLER_COUNT)
    }
    normal_sums = np.zeros(ROLLER_COUNT, dtype=np.float64)
    contact_samples = np.zeros(ROLLER_COUNT, dtype=np.int64)
    max_contacts = 0
    sampled = 0
    for step in range(SETTLE_STEPS):
        mujoco.mj_step(model, data)
        if step < SETTLE_STEPS - AVERAGE_STEPS:
            continue
        per_step = np.zeros(ROLLER_COUNT, dtype=np.float64)
        for contact_index in range(data.ncon):
            contact = data.contact[contact_index]
            roller_id = contact.geom1 if contact.geom1 in roller_geom_ids else contact.geom2
            if roller_id not in roller_geom_ids:
                continue
            force = np.zeros(6, dtype=np.float64)
            mujoco.mj_contactForce(model, data, contact_index, force)
            roller_index = roller_geom_ids[roller_id]
            per_step[roller_index] += max(0.0, float(force[0]))
        normal_sums += per_step
        contact_samples += (per_step > 0.01)
        max_contacts = max(max_contacts, int(np.count_nonzero(per_step > 0.01)))
        sampled += 1

    roller_loads = normal_sums / max(1, sampled)
    total_normal = float(np.sum(roller_loads))
    threshold = max(0.5, load_n * 0.001)
    active = [index for index, value in enumerate(roller_loads) if value >= threshold]
    max_roller_load = float(np.max(roller_loads))
    return {
        "handedness": hand_name,
        "load_case": load_name,
        "target_normal_load_n": load_n,
        "wheel_phase_deg": phase_deg,
        "measured_total_normal_load_n": total_normal,
        "normal_load_balance_error_percent": 100.0 * (total_normal - load_n) / load_n,
        "active_roller_count": len(active),
        "active_roller_indices": active,
        "maximum_simultaneous_contact_rollers": max_contacts,
        "maximum_roller_normal_load_n": max_roller_load,
        "maximum_roller_load_share_percent": 100.0 * max_roller_load / max(total_normal, 1e-12),
        "concentration_factor_vs_equal_nine_way": max_roller_load / max(load_n / ROLLER_COUNT, 1e-12),
        "roller_normal_loads_n": [float(value) for value in roller_loads],
        "roller_contact_sample_counts": [int(value) for value in contact_samples],
        "vertical_support_displacement_mm": 1000.0 * float(data.qpos[0]),
        "vertical_support_speed_mm_s": 1000.0 * float(data.qvel[0]),
        "simulation_samples_averaged": sampled,
        "equilibrium_screen_pass": abs(total_normal - load_n) / load_n <= 0.02
        and abs(float(data.qvel[0])) <= 0.005,
    }


def run_audit(phase_step_deg: float = 2.5) -> dict[str, Any]:
    if not MESH.is_file() or not MESH_REPORT.is_file():
        raise FileNotFoundError("Export the Blender roller mesh before running the contact screen")
    mesh_report = json.loads(MESH_REPORT.read_text(encoding="utf-8"))
    if sha256(MESH) != mesh_report["obj_sha256"]:
        raise RuntimeError("Derived roller OBJ hash does not match its export report")
    mesh_bytes = MESH.read_bytes()
    radius = 44.2 / 1000.0
    phase_values = []
    value = 0.0
    while value <= 40.0 + 1e-9:
        phase_values.append(round(value, 8))
        value += phase_step_deg

    load_cases = (
        ("front_provisional", 1865.96),
        ("rear_provisional", 1243.97),
    )
    handedness_cases = (("RIGHT", 1), ("LEFT", -1))
    rows = []
    for hand_name, hand in handedness_cases:
        for load_name, load_n in load_cases:
            for phase_deg in phase_values:
                rows.append(run_case(
                    mesh_bytes,
                    hand_name=hand_name,
                    hand=hand,
                    load_name=load_name,
                    load_n=load_n,
                    phase_deg=phase_deg,
                    wheel_centre_height_m=radius,
                ))

    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault(f"{row['handedness']}:{row['load_case']}", []).append(row)
    group_summaries = {}
    for name, group in groups.items():
        group_summaries[name] = {
            "phase_count": len(group),
            "minimum_active_roller_count": min(row["active_roller_count"] for row in group),
            "maximum_active_roller_count": max(row["active_roller_count"] for row in group),
            "maximum_simultaneous_contact_rollers": max(row["maximum_simultaneous_contact_rollers"] for row in group),
            "maximum_roller_load_n": max(row["maximum_roller_normal_load_n"] for row in group),
            "maximum_roller_load_share_percent": max(row["maximum_roller_load_share_percent"] for row in group),
            "maximum_concentration_factor_vs_equal_nine_way": max(row["concentration_factor_vs_equal_nine_way"] for row in group),
            "maximum_absolute_equilibrium_error_percent": max(abs(row["normal_load_balance_error_percent"]) for row in group),
            "maximum_absolute_vertical_speed_mm_s": max(abs(row["vertical_support_speed_mm_s"]) for row in group),
            "minimum_vertical_support_displacement_mm": min(row["vertical_support_displacement_mm"] for row in group),
            "maximum_vertical_support_displacement_mm": max(row["vertical_support_displacement_mm"] for row in group),
            "all_equilibrium_screens_pass": all(row["equilibrium_screen_pass"] for row in group),
        }

    return {
        "audit": "compact_v2_mecanum_roller_ground_contact_v1",
        "status": "MUJOCO_STATIC_ROLLER_CONTACT_DISTRIBUTION_SCREEN_NOT_PHYSICAL_VALIDATION",
        "source": {
            "scene": mesh_report["source_scene"],
            "scene_sha256": mesh_report["source_scene_sha256"],
            "roller_mesh": str(MESH.relative_to(ROOT)),
            "roller_mesh_sha256": mesh_report["obj_sha256"],
            "roller_object": mesh_report["source_object"],
        },
        "model": {
            "engine": f"MuJoCo {mujoco.__version__}",
            "wheel_roller_count": ROLLER_COUNT,
            "roller_axis_length_mm": mesh_report["roller_axis_length_mm"],
            "roller_radius_centre_mm": mesh_report["barrel_radius_centre_mm"],
            "roller_radius_end_mm": mesh_report["barrel_radius_end_mm"],
            "roller_skew_angle_deg": ROLLER_SKEW_DEG,
            "roller_centreline_radius_mm": 35.2,
            "wheel_centre_height_assumption_mm": 44.2,
            "roller_mass_each_kg": ROLLER_MASS_KG,
            "roller_inertia_diagonal_kg_m2": list(ROLLER_INERTIA_DIAGONAL_KG_M2),
            "load_cases_n": {name: load for name, load in load_cases},
            "phase_interval_deg": [0.0, 40.0],
            "phase_step_deg": phase_step_deg,
            "phase_periodicity_basis": "nine identical rollers at 40-degree circumferential pitch",
            "contact_friction_sensitivity": list(CONTACT_FRICTION),
            "contact_solref": list(CONTACT_SOLREF),
            "contact_solimp": list(CONTACT_SOLIMP),
            "timestep_s": TIMESTEP_S,
            "settle_steps": SETTLE_STEPS,
            "averaging_steps": AVERAGE_STEPS,
        },
        "scenario_count": len(rows),
        "all_equilibrium_screens_pass": all(row["equilibrium_screen_pass"] for row in rows),
        "group_summaries": group_summaries,
        "cases": rows,
        "limitations": [
            "The Blender barrel roller is a derived geometric proxy, not a manufactured roller or a validated material/contact surface.",
            "MuJoCo uses a convex collision representation of the roller mesh; the hollow bore and bearing interfaces do not participate in ground contact.",
            "The wheel support is constrained to vertical translation; wheel-centre X/Y motion, wheel spin, chassis compliance and full robot dynamics are not modeled.",
            "The roller bodies are allowed to spin freely about their axle; bearing drag, pin bending, cartridge compliance and axial retention are omitted.",
            "The support-body mass is chosen to reproduce the target normal load under gravity; it is not a calibrated vehicle or robot mass distribution.",
            "The prescribed normal loads (1865.96 N front and 1243.97 N rear) are provisional reactions from the current vehicle support scenario, not measured loads.",
            "The 44.2 mm wheel-centre height is a kinematic tread-envelope assumption; geometry, solver penetration and a physical loaded rolling radius are not calibrated.",
            "Contact friction, solver stiffness/damping, roller mass and time step are numerical sensitivity inputs, not measured material properties.",
            "The analysis reports only normal force per roller; it does not resolve local contact pressure, traction, wear, fatigue or structural strength.",
            "The 40-degree phase interval assumes identical, equally spaced rollers and is a periodic representative sector; no complete vehicle mission or dynamic rolling test is performed.",
        ],
        "authorizations": {
            "roller_contact_capacity_validated": False,
            "pin_strength_validated": False,
            "mecanum_traction_validated": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }


def write_csv(report: dict[str, Any]) -> None:
    fields = [
        "handedness", "load_case", "target_normal_load_n", "wheel_phase_deg",
        "measured_total_normal_load_n", "normal_load_balance_error_percent",
        "active_roller_count", "maximum_simultaneous_contact_rollers",
        "maximum_roller_normal_load_n", "maximum_roller_load_share_percent",
        "concentration_factor_vs_equal_nine_way", "vertical_support_displacement_mm",
        "vertical_support_speed_mm_s", "equilibrium_screen_pass",
    ] + [f"roller_{index:02d}_normal_load_n" for index in range(ROLLER_COUNT)]
    with CSV_OUTPUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in report["cases"]:
            record = {key: row[key] for key in fields if key in row}
            for index, value in enumerate(row["roller_normal_loads_n"]):
                record[f"roller_{index:02d}_normal_load_n"] = value
            writer.writerow(record)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase-step-deg", type=float, default=0.5)
    args = parser.parse_args()
    if not math.isfinite(args.phase_step_deg) or args.phase_step_deg <= 0.0 or args.phase_step_deg > 10.0:
        raise SystemExit("--phase-step-deg must be in (0, 10]")
    report = run_audit(args.phase_step_deg)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_csv(report)
    print(json.dumps({
        "status": report["status"],
        "scenario_count": report["scenario_count"],
        "all_equilibrium_screens_pass": report["all_equilibrium_screens_pass"],
        "group_summaries": report["group_summaries"],
        "output": str(OUTPUT.relative_to(ROOT)),
        "csv": str(CSV_OUTPUT.relative_to(ROOT)),
    }, indent=2))
    if not report["all_equilibrium_screens_pass"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
