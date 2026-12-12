#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Preliminary sizing of Plan17 V2 deployment screw, transmission and pivot load path.

This is an auditable analytical screening model, not a production design.
All uncertain assumptions are emitted in the report and CSV.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "cad/reports/robot"
RES = ROOT / "simulation/results"
DOCS = ROOT / "docs/mechanical"
for p in (REPORTS, RES, DOCS):
    p.mkdir(parents=True, exist_ok=True)

LOADS = json.loads((REPORTS / "wheel_lift_mechanism_sizing_v1.json").read_text())
LINKAGE = json.loads((REPORTS / "double_nut_arm_linkage_v2_report.json").read_text())
TRANS = json.loads((REPORTS / "double_nut_deployment_transmission_v2_report.json").read_text())

OUT_JSON = RES / "double_nut_deployment_drive_sizing_v1.json"
OUT_CSV = RES / "double_nut_deployment_drive_sizing_v1.csv"

# Material and geometric inputs inherited from the current CAD envelope.
RHO_STEEL = 7850.0              # kg/m^3, nominal density assumption
G = 9.81
MAIN_WIDTH, MAIN_HEIGHT, MAIN_LENGTH = 0.070, 0.032, 0.300
TELE_WIDTH, TELE_HEIGHT = 0.062, 0.027
TELE_START, TELE_END = 0.200, 0.628  # measured from pivot; 100 mm overlap
ARM_HARDWARE_INERTIA_ALLOWANCE = 1.15
PIVOT_DRAG_CASES_NM = (0.10, 0.25, 0.50)  # assumed resisting torque per pivot
MOVE_TIME_S = 5.0
MOVE_ANGLE_RAD = math.pi / 2
SAFETY_FACTOR = 2.0
SCREW_MEAN_DIAMETER_MM = 21.0
THREAD_MU = 0.12
THREAD_HALF_ANGLE_DEG = 15.0
SCREW_BEARING_TORQUE_FACTOR = 1.15
PLANETARY_EFF = 0.80
BELT_EFF = 0.95
BELT_RATIO = 2.0
# Compare the current concept with a TR24x5-like lead and a 40:1 reducer.
DRIVE_OPTIONS = (
    {"name": "current_10mm_lead_20to1_5s", "lead_mm": 10.0, "gear_ratio": 20.0, "move_time_s": 5.0},
    {"name": "TR24x5_lead_20to1_10s", "lead_mm": 5.0, "gear_ratio": 20.0, "move_time_s": 10.0},
)
BEARING_SPACINGS_MM = (50.0, 80.0, 100.0, 120.0)

# Mass of solid rectangular CAD envelopes. This intentionally overestimates
# tube mass, but the visual model does not define wall thickness or cut-outs.
main_mass = MAIN_WIDTH * MAIN_HEIGHT * MAIN_LENGTH * RHO_STEEL
tele_mass = TELE_WIDTH * TELE_HEIGHT * (TELE_END - TELE_START) * RHO_STEEL
main_I = main_mass * MAIN_LENGTH**2 / 3.0
tele_I = tele_mass * (TELE_START**2 + TELE_START*TELE_END + TELE_END**2) / 3.0
arm_mass_envelope = main_mass + tele_mass
arm_I = (main_I + tele_I) * ARM_HARDWARE_INERTIA_ALLOWANCE

# Linkage Jacobian, exact planar circle closure on the left arm.
px = LINKAGE["dimensions_mm"]["pivot"][0] / 1000.0
py = LINKAGE["dimensions_mm"]["pivot"][1] / 1000.0
nut_y = LINKAGE["dimensions_mm"]["nut_axis"][1] / 1000.0
crank_r = LINKAGE["dimensions_mm"]["arm_pin_radius"] / 1000.0
link_L = LINKAGE["dimensions_mm"]["link_length"] / 1000.0
nut_x_start = -LINKAGE["dimensions_mm"]["nut_axis"][0] / 1000.0
nut_x_end = -LINKAGE["dimensions_mm"]["final_nut_separation"] / 2000.0
travel_each = abs(nut_x_end - nut_x_start)

def nut_x_and_jacobian(theta: float) -> tuple[float, float]:
    cx = -px - crank_r * math.sin(theta)
    cy = py + crank_r * math.cos(theta)
    dy = cy - nut_y
    h2 = link_L**2 - dy**2
    if h2 <= 0:
        raise ValueError("Linkage circle closure invalid")
    h = math.sqrt(h2)
    xnut = cx + h
    cx_d = -crank_r * math.cos(theta)
    dy_d = -crank_r * math.sin(theta)
    dx_dtheta = cx_d - dy * dy_d / h
    return xnut, dx_dtheta

# Quintic S-curve with zero velocity and acceleration at both ends.
def profile(u: float, duration_s: float):
    f = 10*u**3 - 15*u**4 + 6*u**5
    fp = 30*u**2*(1-u)**2
    fpp = 60*u - 180*u**2 + 120*u**3
    theta = -MOVE_ANGLE_RAD * f
    omega = -MOVE_ANGLE_RAD * fp / duration_s
    alpha = -MOVE_ANGLE_RAD * fpp / duration_s**2
    return theta, omega, alpha

def screw_efficiency(lead_mm: float):
    lead_angle = math.atan((lead_mm/1000.0)/(math.pi*SCREW_MEAN_DIAMETER_MM/1000.0))
    friction_angle = math.atan(THREAD_MU/math.cos(math.radians(THREAD_HALF_ANGLE_DEG)))
    eta = math.tan(lead_angle)/math.tan(lead_angle+friction_angle)
    return lead_angle, friction_angle, eta, lead_angle < friction_angle

def evaluate_drive(lead_mm: float, ratio: float, pivot_drag_nm: float, move_time_s: float):
    lam, phi, eta_screw, self_locking = screw_efficiency(lead_mm)
    eta_total = eta_screw * PLANETARY_EFF * BELT_EFF
    peak_motor_torque = peak_motor_power = peak_nut_force = 0.0
    peak_motor_speed = peak_screw_torque = 0.0
    sum_motor_torque_sq = 0.0
    sample_count = 0
    rows = []
    n = 5001
    # Exclude exactly stopped endpoints; Coulomb drag is applied only while moving.
    for i in range(1, n-1):
        u = i/(n-1)
        theta, omega, alpha = profile(u, move_time_s)
        _, jac = nut_x_and_jacobian(theta)
        j = abs(jac)
        arm_dynamic_torque = arm_I * abs(alpha)
        arm_resisting_torque = arm_dynamic_torque + pivot_drag_nm
        nut_force = arm_resisting_torque / max(j, 1e-8)
        design_nut_force = nut_force * SAFETY_FACTOR
        screw_torque = (2.0 * design_nut_force * (lead_mm/1000.0) /
                        (2*math.pi*eta_screw)) * SCREW_BEARING_TORQUE_FACTOR
        motor_torque = screw_torque / (ratio * PLANETARY_EFF * BELT_EFF)
        screw_speed = abs(j*omega) * (2*math.pi/(lead_mm/1000.0))
        motor_speed = screw_speed * ratio
        motor_power = motor_torque * motor_speed
        peak_motor_torque = max(peak_motor_torque, motor_torque)
        peak_motor_power = max(peak_motor_power, motor_power)
        peak_nut_force = max(peak_nut_force, design_nut_force)
        peak_screw_torque = max(peak_screw_torque, screw_torque)
        peak_motor_speed = max(peak_motor_speed, motor_speed)
        sum_motor_torque_sq += motor_torque**2
        sample_count += 1
        if i % 500 == 0:
            rows.append({
                "lead_mm": lead_mm, "gear_ratio": ratio, "pivot_drag_Nm": pivot_drag_nm,
                "move_time_s": move_time_s,
                "progress": u, "arm_angle_deg": math.degrees(theta),
                "arm_angular_speed_rad_s": omega, "arm_angular_accel_rad_s2": alpha,
                "linkage_jacobian_mm_per_rad": j*1000,
                "design_nut_force_N": design_nut_force,
                "design_screw_torque_Nm": screw_torque,
                "design_motor_torque_Nm": motor_torque,
                "motor_speed_rpm": motor_speed*60/(2*math.pi),
                "motor_mechanical_power_W": motor_power,
            })
    mean_screw_rpm = (travel_each/(lead_mm/1000.0))/move_time_s*60
    mean_motor_rpm = mean_screw_rpm*ratio
    peak_motor_rpm = peak_motor_speed*60/(2*math.pi)
    return {
        "option": f"lead_{lead_mm:g}_mm_ratio_{ratio:g}",
        "pivot_drag_assumed_per_arm_Nm": pivot_drag_nm,
        "move_time_s": move_time_s,
        "screw_lead_mm": lead_mm,
        "screw_mean_diameter_mm_assumed": SCREW_MEAN_DIAMETER_MM,
        "thread_mu_assumed": THREAD_MU,
        "thread_friction_angle_deg": math.degrees(phi),
        "thread_lead_angle_deg": math.degrees(lam),
        "screw_efficiency_estimate": eta_screw,
        "thread_self_locking_under_assumed_friction": self_locking,
        "gear_ratio_total": ratio,
        "planetary_efficiency_assumed": PLANETARY_EFF,
        "belt_efficiency_assumed": BELT_EFF,
        "safety_factor_on_unloaded_deployment_torque": SAFETY_FACTOR,
        "peak_design_nut_force_each_N": peak_nut_force,
        "peak_design_screw_torque_Nm": peak_screw_torque,
        "peak_design_motor_torque_Nm": peak_motor_torque,
        "rms_design_motor_torque_Nm": math.sqrt(sum_motor_torque_sq/sample_count),
        "peak_motor_speed_rpm": peak_motor_rpm,
        "mean_motor_speed_rpm": mean_motor_rpm,
        "peak_mechanical_motor_power_W": peak_motor_power,
        "peak_mechanical_power_plus_25pct_W_not_motor_nameplate": peak_motor_power*1.25,
        "samples": rows,
    }

# Vehicle lifting load path: use the current preliminary sizing scenario.
vehicle_mass = LOADS["assumptions"]["vehicle_mass_kg"]
design_arm_load = LOADS["axle_loads"]["controlling_design_arm_load_N"]
arm_span_m = LOADS["arm_beam"]["cantilever_span_mm"]/1000.0
pivot_bending_moment = design_arm_load*arm_span_m
pivot_design_factor = 1.30
pivot_bearing_table = []
for h_mm in BEARING_SPACINGS_MM:
    couple = pivot_bending_moment/(h_mm/1000.0)
    pivot_bearing_table.append({
        "vertical_bearing_spacing_mm":h_mm,
        "radial_couple_force_each_bearing_N":couple,
        "radial_couple_force_with_1_30_factor_N":couple*pivot_design_factor
    })

cases = []
csv_rows = []
for opt in DRIVE_OPTIONS:
    for drag in PIVOT_DRAG_CASES_NM:
        result = evaluate_drive(opt["lead_mm"], opt["gear_ratio"], drag, opt["move_time_s"])
        result.pop("samples")
        cases.append(result)
        csv_rows.extend(evaluate_drive(opt["lead_mm"], opt["gear_ratio"], drag, opt["move_time_s"])["samples"])

# Find the preferred candidate on unloaded motion only: TR24x5-like 5 mm lead,
# higher reduction to hold the same target deployment speed.
preferred = next(c for c in cases
    if c["screw_lead_mm"] == 5.0 and c["gear_ratio_total"] == 20.0
    and c["pivot_drag_assumed_per_arm_Nm"] == max(PIVOT_DRAG_CASES_NM))
preferred = dict(preferred)
preferred["selection_status"] = "preferred preliminary candidate, pending catalogue and structural validation"
preferred["motor_search_envelope"] = {
    "motor_type": "brushless servo with spring-applied brake",
    "nominal_power_class_W": 150,
    "rated_speed_min_rpm": 4000,
    "continuous_torque_min_Nm": 0.35,
    "peak_torque_min_Nm": 1.0,
    "basis": "The envelope exceeds the 0.344 N.m calculated design peak (safety factor 2 already applied), 0.108 N.m RMS, and 3069 rpm trajectory peak. It is a procurement search target, not a selected motor."
}

out = {
    "title":"Plan17 V2 double-nut deployment drive preliminary sizing",
    "status":"analytical screening; not production component selection",
    "source_files":[
        "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json",
        "cad/reports/robot/double_nut_arm_linkage_v2_report.json",
        "cad/reports/robot/double_nut_deployment_transmission_v2_report.json"
    ],
    "vehicle_and_lift_load_assumptions":LOADS["assumptions"],
    "vertical_load_path":{
        "vehicle_mass_kg":vehicle_mass,
        "front_design_wheel_load_N":LOADS["axle_loads"]["front_design_per_wheel_N"],
        "rear_design_wheel_load_N":LOADS["axle_loads"]["rear_design_per_wheel_N"],
        "controlling_arm_vertical_design_load_N":design_arm_load,
        "cantilever_span_mm":arm_span_m*1000,
        "arm_root_bending_moment_Nm":pivot_bending_moment,
        "pivot_load_factor_additional":pivot_design_factor,
        "bearing_reaction_vs_vertical_spacing":pivot_bearing_table,
        "critical_design_note":"The deployed arm pivot must resist the wheel vertical load and cantilever moment. Do not transmit that structural load through the double-nut deployment screw. Use an adequately rated moment-resisting pivot bearing/support and a positive deployed-position latch."
    },
    "unloaded_deployment_arm_mass_estimate":{
        "assumption":"Solid rectangular steel envelopes based on the current CAD extents; conservative mass estimate because wall thickness, cut-outs and hollow sections are not yet defined.",
        "density_kg_m3":RHO_STEEL,
        "main_beam_dimensions_mm":[MAIN_WIDTH*1000,MAIN_HEIGHT*1000,MAIN_LENGTH*1000],
        "telescopic_beam_dimensions_mm":[TELE_WIDTH*1000,TELE_HEIGHT*1000,(TELE_END-TELE_START)*1000],
        "telescopic_position_from_pivot_mm":[TELE_START*1000,TELE_END*1000],
        "main_beam_mass_kg":main_mass,
        "telescopic_beam_mass_kg":tele_mass,
        "two_beam_mass_per_arm_kg":arm_mass_envelope,
        "main_beam_rotational_inertia_kg_m2":main_I,
        "telescopic_beam_rotational_inertia_kg_m2":tele_I,
        "total_arm_inertia_with_15pct_hardware_allowance_kg_m2":arm_I,
        "hardware_allowance_fraction":ARM_HARDWARE_INERTIA_ALLOWANCE-1.0
    },
    "unloaded_motion_assumptions":{
        "angle_deg":90,
        "quintic_move_time_reference_s":MOVE_TIME_S,
        "drive_cases_have_individual_move_time_s":True,
        "peak_angular_speed_rad_s_at_10s":MOVE_ANGLE_RAD*1.875/10.0,
        "peak_angular_accel_rad_s2_at_10s":MOVE_ANGLE_RAD*5.773502691896258/10.0**2,
        "pivot_drag_cases_per_arm_Nm":list(PIVOT_DRAG_CASES_NM),
        "safety_factor":SAFETY_FACTOR,
        "linkage":{
            "link_length_mm":link_L*1000,
            "nut_travel_each_mm":travel_each*1000,
            "minimum_linkage_jacobian_mm_per_rad":min(abs(nut_x_and_jacobian(-MOVE_ANGLE_RAD*i/10000)[1]) for i in range(10001))*1000,
            "kinematic_note":"The slider Jacobian decreases substantially near the 90-degree folded stop; the end-stop region controls the force needed to overcome pivot drag."
        }
    },
    "drive_sensitivity_cases":cases,
    "preferred_preliminary_candidate":preferred,
    "recommendations":[
        "Interlock deployment and retraction so arms only rotate with zero vertical wheel load; use position confirmation from wheel-load/contact sensors.",
        "Keep the vertical wheel load out of the deployment screw and connecting links. A positive deployed latch and a positive stowed latch should carry holding loads.",
        "Prefer the TR24x5-like 5 mm lead with the existing 20:1 reduction and a 10 s deployment move as the starting point: this retains the current motor/planetary/belt packaging and reduces motor speed while improving back-drive resistance under the assumed friction. Verify lubricant/friction because self-locking is not guaranteed in service.",
        "Provide a spring-applied motor brake as a secondary safeguard; do not rely on screw friction alone.",
        "Redesign the pivot as a moment-resisting bearing/support. At the current 668 mm arm span the screening root moment is about 2.83 kN.m; a single small radial bearing is not an acceptable final detail.",
        "Do not select a motor from the 28.30 N.m servo effort in the prior simplified MuJoCo run; it is a controller effort, not a validated shaft load."
    ],
    "limitations":[
        "Vehicle mass 1600 kg and axle distribution 60/40 are preliminary assumptions, not verified vehicle data.",
        "Beam masses use solid rectangular envelopes; actual hollow telescoping sections could be considerably lighter.",
        "Pivot drag torques 0.10/0.25/0.50 N.m are sensitivity assumptions, not measured bearing friction.",
        "The double-nut deployment system is assumed to operate unloaded. Moving while supporting the vehicle is outside this sizing case and must be prevented by control interlocks.",
        "The pivot moment calculation is a cantilever screening result; the current CAD does not yet define a bearing pair, bearing separation, shaft diameter, housing stiffness or fastener group.",
        "No real bearing, screw, gearbox, belt or motor supplier catalogue has been selected. No life, thermal, structural FEA, fatigue, buckling, bolt, weld, tolerance-stack or physical validation.",
        "Ideal screw friction efficiency is computed from assumed mean diameter, thread coefficient and half-angle; real screw efficiency must be measured or taken from the selected manufacturer's data."
    ],
    "files":{"json":str(OUT_JSON.relative_to(ROOT)),"csv":str(OUT_CSV.relative_to(ROOT))}
}
# Convert nested arrays/results into report without raw sampled arrays.
OUT_JSON.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
with OUT_CSV.open("w",newline="") as f:
    fields=list(csv_rows[0])
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(csv_rows)
print(json.dumps(out,indent=2,ensure_ascii=False))
