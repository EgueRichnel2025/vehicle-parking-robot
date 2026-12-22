#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sensitivity study for unqualified screw losses and lift duty cycle."""
from pathlib import Path
import json, math, csv
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
src=ROOT/"simulation/results/motor_gearbox_sizing_v1.json"
d=json.loads(src.read_text())
k=d["kinematics"]; load=d["load_only_case"]
rpm_mean=k["screw_mean_speed_rpm"]; rpm_peak=k["screw_peak_speed_rpm"]
wmean=rpm_mean*2*math.pi/60; wpeak=rpm_peak*2*math.pi/60
c_values=[0.0,0.002,0.005,0.01,0.02]
cycles_values=[1,2,4,6,10,20,40]
n_screws=2; ratio=2.0; eta=0.85; sf=2.0
t_lift=8.0; t_lower=8.0; t_cycle=23.0
base_mean=load["mean_thread_load_torque_Nm_each"]
base_peak=load["peak_thread_load_torque_Nm_each"]
inertia_peak=k["screw_inertia_torque_peak_Nm_each"]
# Smoothstep profile: integrate omega^2 over one 8-second movement.
u=np.linspace(0,1,10001)
shape=6*u*(1-u)
mean_omega_sq_factor=float(np.trapezoid(shape**2,u))
rows=[]
for c in c_values:
    mean_each=base_mean+c*wmean
    peak_each=base_peak+inertia_peak+c*wpeak
    design_pair=sf*n_screws*peak_each
    motor_peak=design_pair/(ratio*eta)
    # Motor torque follows screw load torque through the 2:1 reducer.
    motor_mean= n_screws*mean_each/(ratio*eta)
    # RMS torque during a smoothstep lift and an equivalent lowering interval.
    # Use mean-square speed factor for viscous part and constant load torque as conservative approximation.
    active_fraction_per_cycle=(t_lift+t_lower)/t_cycle
    torque_rms_active=math.sqrt((n_screws/(ratio*eta))**2 *
        (base_mean**2 + 2*base_mean*c*wmean*1.0 + (c*wmean)**2*mean_omega_sq_factor))
    for cycles in cycles_values:
        total_active_fraction=min(1.0,cycles*(t_lift+t_lower)/3600.0)
        rms_hour=torque_rms_active*math.sqrt(total_active_fraction)
        avg_loss_power_pair=n_screws*c*(wmean**2)*mean_omega_sq_factor
        avg_energy_wh_per_hour=(62.5+avg_loss_power_pair)*(t_lift+t_lower)*cycles/3600.0
        rows.append({
            "screw_damping_Nm_s_rad":c,
            "cycles_per_hour":cycles,
            "mean_screw_torque_each_Nm_in_lift":round(mean_each,4),
            "peak_screw_torque_each_Nm_conservative":round(peak_each,4),
            "pair_design_output_torque_Nm_SF2":round(design_pair,4),
            "motor_peak_torque_Nm_ratio2_eta85":round(motor_peak,4),
            "motor_RMS_torque_Nm_estimated_per_hour":round(rms_hour,4),
            "active_fraction_per_hour":round(total_active_fraction,5),
            "estimated_energy_Wh_per_hour":round(avg_energy_wh_per_hour,4)
        })
summary={
 "purpose":"Sensitivity only; not measured friction or certified thermal model.",
 "inputs":{"base_mean_thread_torque_each_Nm":base_mean,"base_peak_thread_torque_each_Nm":base_peak,
 "screw_inertia_peak_Nm_each":inertia_peak,"screw_mean_speed_rpm":rpm_mean,"screw_peak_speed_rpm":rpm_peak,
 "reduction_ratio":ratio,"transmission_efficiency":eta,"service_factor":sf,
 "lift_s":t_lift,"lower_s":t_lower,"cycle_elapsed_s":t_cycle,
 "screw_damping_sweep_Nm_s_rad":c_values,"cycles_per_hour_sweep":cycles_values},
 "results":rows,
 "interpretation":[
 "The 0.02 N.m.s/rad value is an uncalibrated MJCF parameter, not measured bearing loss.",
 "The RMS estimate assumes motor de-energized while the mechanical lock holds; if motor must hold torque, thermal duty rises.",
 "The lowering torque and regenerative braking are approximated, not separately simulated.",
 "Motor/gearbox/belt inertias, breakaway friction, bearing preload, lubrication and temperature remain unknown.",
 "Use supplier continuous/peak torque curves and motor thermal time constants before selecting a motor."
 ],
 "status":"parameter sensitivity complete; physical loss qualification and duty specification still open"
}
out=ROOT/"simulation/results"; out.mkdir(exist_ok=True)
(out/"mechanical_loss_duty_sweep_v1.json").write_text(json.dumps(summary,indent=2)+"\n")
with (out/"mechanical_loss_duty_sweep_v1.csv").open("w",newline="") as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(json.dumps({"baseline_c0": [r for r in rows if r["screw_damping_Nm_s_rad"]==0 and r["cycles_per_hour"] in (1,10,40)],
 "c002": [r for r in rows if r["screw_damping_Nm_s_rad"]==0.02 and r["cycles_per_hour"] in (1,10,40)],
 "output_rows":len(rows),"complete":True},indent=2))
