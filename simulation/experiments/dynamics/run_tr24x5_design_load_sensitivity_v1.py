#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the existing TR24x5 single-corner model at the front design wheel load.

This is a separate sensitivity case. It imports the unchanged v3 experiment,
raises its rigid corner payload to 720 kg (the provisional 1,600 kg / 60% /
1.5-factor front-wheel scenario), and routes every generated file to a dedicated
folder so the historical v3 baseline is preserved.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/experiments/dynamics/wedge_screw_tr24_mujoco_v3.py"
CASE_MASS_KG = 720.0  # 700 kg sprung equivalent + 18 kg tyre + 2 kg knuckle
VEHICLE_MASS_KG = 1600.0
FRONT_STATIC_FRACTION = 0.60
DYNAMIC_FACTOR = 1.50
EXPECTED_FRONT_DESIGN_WHEEL_LOAD_N = (
    VEHICLE_MASS_KG * 9.81 * FRONT_STATIC_FRACTION / 2 * DYNAMIC_FACTOR
)

CASE = "tr24x5_front_design_load_720kg_v1"
MODEL_DIR = ROOT / "simulation/models/sensitivity" / CASE
OUT = ROOT / "simulation/results" / CASE
RENDERS = ROOT / "assets/renders" / CASE
ANIM = ROOT / "assets/animations" / CASE
FRAMES = OUT / "frames"


def main() -> None:
    spec = importlib.util.spec_from_file_location("tr24x5_wedge_v3_sensitivity", SOURCE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load source experiment: {SOURCE}")
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)

    # Reuse the established contact/state-machine model without changing v3.
    model.QUARTER_SPRUNG_MASS = CASE_MASS_KG - model.TIRE_MASS - model.KNUCKLE_MASS
    model.MODEL_DIR = MODEL_DIR
    model.OUT = OUT
    model.FRAMES = FRAMES
    model.RENDERS = RENDERS
    model.ANIM = ANIM
    for directory in (MODEL_DIR, OUT, FRAMES, RENDERS, ANIM):
        directory.mkdir(parents=True, exist_ok=True)

    model.main()

    summary_path = OUT / "tr24x5_wedge_lift_physics_summary_v3.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["model"] = (
        "rigid loaded tyre assembly (720 kg total corner payload) plus dual "
        "inclined-box wedge sliders, two rotating TR24x5 lead screws, six tyre "
        "rollers, two ramp followers and a pin-activated mechanical lock constraint"
    )
    summary["simulation"]["load_case_name"] = "front_wheel_dynamic_design_scenario"
    summary["simulation"]["reference_vehicle_mass_kg"] = VEHICLE_MASS_KG
    summary["simulation"]["reference_front_static_fraction"] = FRONT_STATIC_FRACTION
    summary["simulation"]["reference_dynamic_factor"] = DYNAMIC_FACTOR
    summary["simulation"]["reference_front_design_wheel_load_N"] = round(
        EXPECTED_FRONT_DESIGN_WHEEL_LOAD_N, 3
    )
    summary["simulation"]["corner_payload_matches_reference_design_load"] = abs(
        summary["simulation"]["corner_load_N"] - EXPECTED_FRONT_DESIGN_WHEEL_LOAD_N
    ) < 1e-6
    summary["limitations"] = [
        item.replace("420 kg", "720 kg") for item in summary["limitations"]
    ]
    summary["limitations"].append(
        "This is a single-corner rigid-load sensitivity run using the historical "
        "1,600 kg / 60% front / 1.5 dynamic-factor scenario; it does not validate "
        "the vehicle mass, four-corner load sharing, full robot, suspension, "
        "common-shaft synchronization, real pin geometry or structural strength."
    )
    summary["outputs"] = {
        "xml": str((MODEL_DIR / "tr24x5_wedge_lift_mujoco_v3.xml").relative_to(ROOT)),
        "wedge_obj": str((MODEL_DIR / "assets/mechanical/wedge_8deg_prism_v1.obj").relative_to(ROOT)),
        "csv": str((OUT / "tr24x5_wedge_lift_physics_v3.csv").relative_to(ROOT)),
        "summary": str(summary_path.relative_to(ROOT)),
        "render_frames": [str(p.relative_to(ROOT)) for p in sorted(FRAMES.glob("*.png"))],
        "plots": [str(p.relative_to(ROOT)) for p in sorted(RENDERS.glob("*.png"))],
        "animation": str((ANIM / "tr24x5_wedge_lift_physics_mujoco_v3.gif").relative_to(ROOT)),
    }
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("DESIGN_LOAD_SENSITIVITY_COMPLETE")
    print(json.dumps({
        "case_mass_kg": summary["simulation"]["rigid_supported_corner_mass_kg"],
        "corner_load_N": summary["simulation"]["corner_load_N"],
        "reference_front_design_wheel_load_N": summary["simulation"]["reference_front_design_wheel_load_N"],
        "max_carriage_lift_mm": summary["results"]["max_carriage_lift_mm"],
        "mean_thread_torque_each_Nm": summary["results"]["mean_thread_friction_corrected_load_torque_each_Nm"],
        "peak_thread_torque_each_Nm": summary["results"]["peak_thread_friction_corrected_load_torque_each_Nm"],
        "max_lock_drift_mm": summary["results"]["max_lock_drift_mm"],
        "all_checks_passed": summary["all_checks_passed"],
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
