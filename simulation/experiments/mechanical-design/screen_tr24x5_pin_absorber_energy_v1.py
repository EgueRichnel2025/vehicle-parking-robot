#!/usr/bin/env python3
"""Exploratory energy balance for a pin catch plus stroke-limited absorber."""
import csv, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CASE='tr24x5_pin_absorber_energy_v1'
OUT=ROOT/'simulation/results'/CASE
P=34234.805 # prior one-pawl MuJoCo peak, context only; not rating
W=7063.2 # hypothetical wheel load, unverified
DROPS=[6.25,8.25,12.25,20.5]
STROKES=[2,5,10,15,20,25,30]
rows=[]
for load_name,load in [('hypothetical_wheel_load',W),('prior_mujoco_peak_context_only',P)]:
 for drop in DROPS:
  for stroke in STROKES:
   energy=load*(drop+stroke)/1000 # N*mm to J
   avg=energy/(stroke/1000)
   linear_peak=2*energy/(stroke/1000) # ideal linear elastic energy storage; not dissipative
   k=linear_peak/(stroke/1000) # N/m, since Fpeak=k*x
   rows.append(dict(load_basis=load_name,load_N=load,initial_drop_mm=drop,absorber_stroke_mm=stroke,energy_to_manage_J=energy,constant_force_absorber_average_N=avg,ideal_linear_spring_peak_N=linear_peak,ideal_linear_spring_rate_N_per_m=k,peak_to_load_ratio=linear_peak/load,damper_required=True,verified_load=False))
OUT.mkdir(parents=True,exist_ok=True)
with (OUT/f'{CASE}.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary={'case_count':len(rows),'load_basis':{'hypothetical_wheel_load_N':W,'verified':False,'prior_mujoco_peak_context_only_N':P,'peak_is_not_a_rated_load':True},'method':{'energy_J':'P*(initial_drop+absorber_stroke), using N and mm converted to SI','constant_force_average_N':'energy/absorber stroke','linear_spring_peak_N':'2*energy/stroke for ideal spring from zero deflection','spring_caveat':'spring stores energy; it does not dissipate it and may rebound; a damper or controlled dissipation path is required'},'ranges':{'drop_mm':DROPS,'stroke_mm':STROKES},'limitations':['Energy balance only; no dynamic transient or peak impact simulation.','Load basis unverified; prior MuJoCo peak is context only and must not be used as a rated force.','Absorber force curves, damping, temperature, fatigue, packaging and release mechanism are not selected.','No force sharing between catch sides assumed.','No material, structural allowable, FEA, physical test or safety qualification.','This is not a design standard and no component is authorized for lifting a vehicle.'],'example_8_25mm_drop_10mm_stroke_at_hypothetical_load':next(r for r in rows if r['load_basis']=='hypothetical_wheel_load' and r['initial_drop_mm']==8.25 and r['absorber_stroke_mm']==10)}
(OUT/f'{CASE}.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(f'Wrote {len(rows)} cases to {OUT}')
print(json.dumps(summary['example_8_25mm_drop_10mm_stroke_at_hypothetical_load'],indent=2))
