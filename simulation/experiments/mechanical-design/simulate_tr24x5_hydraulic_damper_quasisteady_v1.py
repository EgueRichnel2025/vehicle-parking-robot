#!/usr/bin/env python3
"""Quasi-steady orifice/relief-valve hydraulic damper screening (not a component model)."""
import csv, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CASE="tr24x5_hydraulic_damper_quasisteady_v1"
OUT=ROOT/"simulation/results"/CASE
P,G,RHO,CD=7063.2,9.81,850.0,0.62
M=P/G
GAP_MM,STROKE_MM=8.25,20.0
PISTON_AREAS_MM2=[300.0,500.0,700.0]
ORIFICE_DIAMETERS_MM=[0.6,0.8,1.0]
P_CRACK_MPA=3.0
P_MAX_MPA=15.0
VALVE_AREA_SLOPE_MM2_PER_MPA=0.8
VALVE_AREA_MAX_MM2=6.0
DT=1e-5

def hydraulic_state(v, piston_area_m2, orifice_diameter_m):
    """Solve quasi-steady pressure/orifice flow with progressive relief opening."""
    if v<=0: return 0.0,0.0,0.0,False
    q=piston_area_m2*v
    base_area=math.pi*orifice_diameter_m**2/4
    def valve_area(dp):
        opened=min(VALVE_AREA_MAX_MM2*1e-6,
                   max(0.0,VALVE_AREA_SLOPE_MM2_PER_MPA*1e-6*(dp/1e6-P_CRACK_MPA)))
        return base_area+opened
    def residual(dp):
        area=valve_area(dp)
        return dp - 0.5*RHO*(q/(CD*area))**2
    lo,hi=0.0,P_MAX_MPA*1e6
    saturated=residual(hi)<0
    if saturated:
        dp=hi
    else:
        for _ in range(60):
            mid=(lo+hi)/2
            if residual(mid)>0: hi=mid
            else: lo=mid
        dp=(lo+hi)/2
    return dp, piston_area_m2*dp, q, saturated

def run_case(area_mm2, diameter_mm, dt=DT):
    area=area_mm2*1e-6
    dia=diameter_mm*1e-3
    gap=GAP_MM/1000
    stroke=STROKE_MM/1000
    v=math.sqrt(2*G*gap)
    x=t=0.0
    max_p=max_f=energy=0.0
    saturated_steps=0
    while x<stroke and t<2.0:
        dp,force,q,sat=hydraulic_state(v,area,dia)
        max_p=max(max_p,dp); max_f=max(max_f,force)
        saturated_steps += int(sat)
        # Semi-implicit Euler; hydraulic force opposes downward travel.
        a=G-force/M
        vn=max(0.0,v+a*dt)
        xn=x+0.5*(v+vn)*dt
        if xn>=stroke:
            frac=(stroke-x)/max(xn-x,1e-15)
            dx=stroke-x
            energy += force*dx
            t += dt*frac
            v += (vn-v)*frac
            x=stroke
            break
        energy += force*(xn-x)
        x,v,t=xn,vn,t+dt
    dp_end,f_end,q_end,sat_end=hydraulic_state(v,area,dia)
    kinetic=0.5*M*v*v
    gravity=P*(gap+x)
    return dict(piston_area_mm2=area_mm2,orifice_diameter_mm=diameter_mm,
        gap_mm=GAP_MM,stroke_limit_mm=STROKE_MM,impact_velocity_m_s=math.sqrt(2*G*gap),
        time_to_endstop_s=t,travel_mm=x*1000,residual_velocity_m_s=v,
        residual_kinetic_energy_J=kinetic,hydraulic_energy_dissipated_J=energy,
        gravity_energy_input_J=gravity,energy_balance_residual_J=energy+kinetic-gravity,
        peak_pressure_MPa=max_p/1e6,peak_damper_force_kN=max_f/1000,
        end_pressure_MPa=dp_end/1e6,end_force_kN=f_end/1000,
        relief_saturated_steps=saturated_steps,relief_saturated_at_end=sat_end,
        pressure_limit_MPa=P_MAX_MPA,load_N=P,load_verified=False,
        hydraulic_model="quasi-steady incompressible orifice + progressive relief valve")

rows=[]
for a in PISTON_AREAS_MM2:
    for d in ORIFICE_DIAMETERS_MM:
        rows.append(run_case(a,d))
OUT.mkdir(parents=True,exist_ok=True)
with (OUT/f"{CASE}.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
# Time-step sensitivity on the middle geometry.
coarse=run_case(500.0,0.8,1e-5)
fine=run_case(500.0,0.8,5e-6)
summary=dict(case_count=len(rows),load_N=P,load_verified=False,equivalent_mass_kg=M,
    gap_mm=GAP_MM,stroke_limit_mm=STROKE_MM,fluid_density_kg_m3=RHO,
    discharge_coefficient=CD,relief_crack_pressure_MPa=P_CRACK_MPA,
    pressure_limit_MPa=P_MAX_MPA,valve_area_slope_mm2_per_MPa=VALVE_AREA_SLOPE_MM2_PER_MPA,
    valve_area_max_mm2=VALVE_AREA_MAX_MM2,piston_areas_mm2=PISTON_AREAS_MM2,
    orifice_diameters_mm=ORIFICE_DIAMETERS_MM,dt_s=DT,results=rows,
    time_step_sensitivity=dict(dt_10us=coarse,dt_5us=fine),
    interpretation=["Hydraulic force is velocity-dependent through piston flow and orifice pressure drop.",
    "The relief valve progressively increases flow area above its crack pressure; pressure is capped at the assumed 15 MPa limit.",
    "The damper is purely dissipative and has no static holding function. The carriage reaches the mechanical end-stop with residual velocity in this model.",
    "Residual kinetic energy must be captured by a separately engineered mechanical latch/end-stop; this study does not size it."],
    limitations=["7,063.2 N is a hypothetical, unverified load and equivalent mass P/g is not a real vehicle dynamics model.",
    "Quasi-steady incompressible fluid: no pressure state, compressibility, cavitation, aeration, thermal effects, leakage, friction, seal dynamics or valve inertia.",
    "Orifice, valve area law, relief pressure, pressure cap, fluid density and discharge coefficient are illustrative assumptions, not product data.",
    "No physical component selection, structural analysis, FEA, fatigue, test, independent review or safety qualification.",
    "No component selected and no vehicle lifting authorized."])
(OUT/f"{CASE}.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print(f"cases={len(rows)}; load={P}N (unverified); dt={DT}s")
for r in rows:
    print(f"A={r['piston_area_mm2']:.0f}mm2 orifice={r['orifice_diameter_mm']:.1f}mm "
          f"Fpeak={r['peak_damper_force_kN']:.2f}kN ppeak={r['peak_pressure_MPa']:.2f}MPa "
          f"v_end={r['residual_velocity_m_s']:.3f}m/s E_latch={r['residual_kinetic_energy_J']:.2f}J")
print("dt sensitivity residual velocity",coarse["residual_velocity_m_s"],fine["residual_velocity_m_s"])
