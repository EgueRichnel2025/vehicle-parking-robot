#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric preliminary sizing of one motor driving two TR24x5 screws."""
from pathlib import Path
import csv, json, math, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
SUMMARY = ROOT / "simulation/results/tr24x5_wedge_lift_physics_summary_v3.json"
XML = ROOT / "simulation/models/tr24x5_wedge_lift_mujoco_v3.xml"
OUT = ROOT / "simulation/results"
RENDERS = ROOT / "assets/renders"
OUT.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)

summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
res = summary["results"]
n_screws = 2
ratios = [2, 3, 4, 5]
service_factor = 2.0
transmission_efficiency = 0.85
motor_target_power_W = 500.0
motor_target_rated_speed_rpm = 1500.0

rpm_mean = float(summary["mechanism"]["average_screw_speed_rpm"])
rpm_peak = rpm_mean * 1.5  # smoothstep trajectory: peak speed is 1.5 x average
omega_mean = rpm_mean * 2 * math.pi / 60
omega_peak = rpm_peak * 2 * math.pi / 60
mean_thread_load = float(res["mean_thread_friction_corrected_load_torque_each_Nm"])
peak_thread_load = float(res["peak_thread_friction_corrected_load_torque_each_Nm"])
if peak_thread_load <= 0:
    peak_thread_load = float(res["peak_ideal_thread_load_reaction_torque_each_Nm"]) * float(res["thread_friction_torque_multiplier"])
ideal_reaction_peak = float(res["peak_ideal_thread_load_reaction_torque_each_Nm"])

# The screw hinge inertia and viscous damping are taken from the generated MJCF.
root = ET.parse(XML).getroot()
joint = root.find(".//body[@name='screw_left']/joint[@name='screw_left_theta']")
if joint is None:
    raise RuntimeError("Could not locate screw_left_theta in v3 MJCF")
screw_viscous_damping = float(joint.attrib.get("damping", "0"))
screw_joint_inertia = 0.006  # diaginertia in screw_left body, kg.m^2
for attr in ["diaginertia"]:
    inertial = root.find(".//body[@name='screw_left']/inertial")
    if inertial is None:
        raise RuntimeError("Could not locate screw inertial")
    screw_joint_inertia = float(inertial.attrib[attr].split()[0])

# Smoothstep θ(t)=θf(3u²-2u³): alpha_max=6*θf/T².
travel_m = float(summary["mechanism"]["wedge_horizontal_stroke_mm"]) / 1000
lead_m_rev = float(summary["mechanism"]["lead_mm_per_revolution"]) / 1000
turns = travel_m / lead_m_rev
theta_total = turns * 2 * math.pi
lift_time_s = float(summary["simulation"]["lift_time_s"])
alpha_max = 6 * theta_total / (lift_time_s ** 2)
screw_inertia_torque = screw_joint_inertia * alpha_max

# Load torque is thread-friction-corrected. Add the screw's own inertia as a
# conservative independent peak component; gearbox/motor/belt inertias remain unknown.
peak_each_load_plus_screw_inertia = peak_thread_load + screw_inertia_torque
base_peak_pair = n_screws * peak_each_load_plus_screw_inertia
base_design_pair = base_peak_pair * service_factor

# The model contains an uncalibrated hinge damping coefficient. Show it as a
# sensitivity case, not as an accepted physical bearing-loss measurement.
damping_mean_each = screw_viscous_damping * omega_mean
damping_peak_each = screw_viscous_damping * omega_peak
damping_peak_pair = n_screws * (peak_thread_load + damping_peak_each)
damping_design_pair = damping_peak_pair * service_factor

def ratio_rows(design_pair_torque):
    rows = []
    for ratio in ratios:
        motor_peak_rpm = ratio * rpm_peak
        motor_mean_rpm = ratio * rpm_mean
        motor_required_torque = design_pair_torque / (ratio * transmission_efficiency)
        motor_required_peak_power = design_pair_torque * omega_peak / transmission_efficiency
        motor_nominal_torque = motor_target_power_W / (motor_target_rated_speed_rpm * 2 * math.pi / 60)
        speed_within_nominal = motor_peak_rpm <= motor_target_rated_speed_rpm
        rows.append({
            "reduction_ratio": ratio,
            "screw_mean_speed_rpm": round(rpm_mean, 2),
            "screw_peak_speed_rpm": round(rpm_peak, 2),
            "motor_mean_speed_rpm": round(motor_mean_rpm, 2),
            "motor_peak_speed_rpm": round(motor_peak_rpm, 2),
            "gearbox_design_output_torque_pair_Nm": round(design_pair_torque, 3),
            "motor_required_peak_torque_Nm": round(motor_required_torque, 3),
            "motor_required_conservative_peak_power_W": round(motor_required_peak_power, 1),
            "reference_motor_nominal_speed_rpm": motor_target_rated_speed_rpm,
            "reference_500W_motor_nominal_torque_Nm": round(motor_nominal_torque, 3),
            "motor_peak_speed_within_reference_nominal_speed": speed_within_nominal,
            "500W_nominal_torque_margin_percent": round((motor_nominal_torque / motor_required_torque - 1) * 100, 1) if speed_within_nominal else None,
        })
    return rows

baseline_rows = ratio_rows(base_design_pair)
damping_rows = ratio_rows(damping_design_pair)
selected = next(r for r in baseline_rows if r["reduction_ratio"] == 2)
motor_nominal_torque = motor_target_power_W / (motor_target_rated_speed_rpm * 2 * math.pi / 60)

data = {
    "purpose": "Preliminary motor and transmission envelope for one wheel cassette with two TR24x5 screws.",
    "source_model": "tr24x5_wedge_lift_mujoco_v3",
    "assumptions": {
        "screws_per_wheel_cassette": n_screws,
        "service_factor": service_factor,
        "combined_gearbox_and_distribution_efficiency": transmission_efficiency,
        "candidate_reduction_ratios": ratios,
        "trajectory": "8 s smoothstep lift; peak screw speed is 1.5 times mean speed.",
        "screw_joint_damping_Nm_s_rad_from_MJCF": screw_viscous_damping,
        "screw_rotational_inertia_kg_m2_from_MJCF": screw_joint_inertia,
        "gearbox_motor_and_distribution_inertia": "not yet included; supplier data required",
        "screw_thread_friction": "analytical correction using the assumptions already documented in v3",
    },
    "kinematics": {
        "screw_mean_speed_rpm": round(rpm_mean, 2),
        "screw_peak_speed_rpm": round(rpm_peak, 2),
        "motor_mean_speed_at_2_to_1_rpm": round(2 * rpm_mean, 2),
        "motor_peak_speed_at_2_to_1_rpm": round(2 * rpm_peak, 2),
        "screw_max_acceleration_rad_s2": round(alpha_max, 3),
        "screw_inertia_torque_peak_Nm_each": round(screw_inertia_torque, 3),
    },
    "load_only_case": {
        "mean_thread_load_torque_Nm_each": round(mean_thread_load, 3),
        "peak_thread_load_torque_Nm_each": round(peak_thread_load, 3),
        "conservative_peak_including_screw_inertia_Nm_each": round(peak_each_load_plus_screw_inertia, 3),
        "design_output_torque_Nm_pair_after_service_factor": round(base_design_pair, 3),
        "estimated_mean_screw_output_power_W_pair": round(float(res["estimated_thread_input_power_pair_W"]), 1),
        "conservative_motor_peak_power_requirement_W": round(base_design_pair * omega_peak / transmission_efficiency, 1),
        "ratio_sweep": baseline_rows,
    },
    "uncalibrated_damping_sensitivity": {
        "warning": "The 0.02 N.m.s/rad screw hinge damping in the MJCF is an uncalibrated simulation parameter, not measured bearing friction. Do not size the motor from this case unless the value is physically justified.",
        "mean_damping_torque_Nm_each": round(damping_mean_each, 3),
        "peak_damping_torque_Nm_each": round(damping_peak_each, 3),
        "mean_thread_load_plus_damping_Nm_each": round(mean_thread_load + damping_mean_each, 3),
        "peak_thread_load_plus_damping_Nm_each": round(peak_thread_load + damping_peak_each, 3),
        "design_output_torque_Nm_pair_after_service_factor": round(damping_design_pair, 3),
        "conservative_motor_peak_power_requirement_W": round(damping_design_pair * omega_peak / transmission_efficiency, 1),
        "ratio_sweep": damping_rows,
    },
    "provisional_architecture": {
        "motor_per_wheel_cassette": 1,
        "screws_per_motor": 2,
        "mechanical_synchronization": "One motor with a common synchronous timing-belt or shaft distribution to both screws; final layout and tooth/pulley sizing pending CAD.",
        "candidate_reduction_ratio": "2:1",
        "candidate_motor_class": "48 V BLDC/PMSM servo with encoder, approximately 500 W at 1500 rpm, rated torque at least 3.2 N.m; supply voltage remains unconfirmed.",
        "candidate_reducer_output": "At least 5 N.m rated output torque and at least 650 rpm output speed, efficiency target at least 85%.",
        "baseline_design_pair_output_torque_Nm": round(base_design_pair, 3),
        "baseline_required_motor_torque_at_2_to_1_Nm": selected["motor_required_peak_torque_Nm"],
        "motor_nominal_torque_for_500W_1500rpm_Nm": round(motor_nominal_torque, 3),
        "status": "provisional sizing target only; not a selected or validated commercial motor/gearbox",
    },
    "limitations": [
        "Service factor 2.0 and transmission efficiency 85% are preliminary assumptions, not qualified design values.",
        "The v3 screw joint damping coefficient is not calibrated and can dominate the controller effort; it is isolated as a sensitivity case.",
        "Motor rotor, gearbox, belt, pulley, and coupling inertias are unknown.",
        "Breakaway friction, guide friction, bearing losses, lubrication, temperature, and wear are not measured.",
        "The duty cycle and number of lift cycles per hour are not yet defined, so thermal sizing is open.",
        "The model sizes one wheel cassette with two screws; the number of motors for the complete vehicle depends on the final four-cassette architecture.",
        "No supplier torque-speed curves, peak-current limits, braking-resistor sizing, or bus-voltage validation are included.",
    ],
}
json_path = OUT / "motor_gearbox_sizing_v1.json"
json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
csv_path = OUT / "motor_gearbox_ratio_sweep_v1.csv"
with csv_path.open("w", newline="", encoding="utf-8") as f:
    fields = list(baseline_rows[0])
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(baseline_rows)

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 5.2))
    x = [r["reduction_ratio"] for r in baseline_rows]
    y1 = [r["motor_required_peak_torque_Nm"] for r in baseline_rows]
    y2 = [r["motor_peak_speed_rpm"] for r in baseline_rows]
    ax.plot(x, y1, marker="o", label="Couple moteur requis (N·m)")
    ax.set_xlabel("Rapport de réduction")
    ax.set_ylabel("Couple moteur requis (N·m)")
    ax.grid(True)
    ax.legend(loc="upper right")
    ax2 = ax.twinx()
    ax2.plot(x, y2, marker="s", label="Vitesse moteur de pointe (tr/min)")
    ax2.set_ylabel("Vitesse moteur de pointe (tr/min)")
    ax2.legend(loc="upper center")
    fig.suptitle("Balayage des rapports — cas charge + inertie de vis")
    fig.tight_layout()
    fig.savefig(RENDERS / "motor_gearbox_sizing_v1.png", dpi=170)
    plt.close(fig)
except Exception as exc:
    print("PLOT_WARNING", repr(exc))

print(json.dumps(data, indent=2, ensure_ascii=False))
print("MOTOR_GEARBOX_SIZING_COMPLETE")
