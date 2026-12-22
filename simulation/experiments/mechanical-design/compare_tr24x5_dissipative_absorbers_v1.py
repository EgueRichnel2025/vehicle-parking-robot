#!/usr/bin/env/env python3
"""Idealized force-stroke/energy comparison for dissipative catch concepts."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; CASE='tr24x5_dissipative_absorbers_v1'; OUT=ROOT/'simulation/results'/CASE
P=7063.2 # hypothetical, unverified wheel load N
DROPS=[6.25,8.25,12.25,20.5]; STROKES=[10,15,20,25,30]
HYD=[1.0,1.25,1.5,2.0]; CRUSH=[0.7,0.9,1.0,1.1]
rows=[]
for drop in DROPS:
 for s in STROKES:
  Etotal=P*((drop+s)/1000); Fmean=Etotal/(s/1000)
  for fac in HYD:
   plateau=2*Fmean/(fac+1); peak=fac*plateau; absorbed=(peak+plateau)/2*(s/1000)
   rows.append(dict(concept='hydraulic_damper_idealized',drop_mm=drop,stroke_mm=s,force_curve_parameter=fac,energy_required_J=Etotal,ideal_force_average_N=Fmean,peak_force_N=peak,absorbed_energy_J=absorbed,energy_margin_J=absorbed-Etotal,one_catch_load_N=P,verified_load=False,curve_is_real_component=False))
  for fac in CRUSH:
   plateau=fac*Fmean; absorbed=plateau*(s/1000); peak=plateau*1.25
   rows.append(dict(concept='controlled_crush_element_idealized',drop_mm=drop,stroke_mm=s,force_curve_parameter=fac,energy_required_J=Etotal,ideal_force_average_N=Fmean,peak_force_N=peak,absorbed_energy_J=absorbed,energy_margin_J=absorbed-Etotal,one_catch_load_N=P,verified_load=False,curve_is_real_component=False))
OUT.mkdir(parents=True,exist_ok=True)
with (OUT/f'{CASE}.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
example=[r for r in rows if r['drop_mm']==8.25 and r['stroke_mm']==20]
summary={'case_count':len(rows),'load_N':P,'load_verified':False,'drop_mm':DROPS,'stroke_mm':STROKES,'hydraulic_force_factors':HYD,'crush_plateau_factors':CRUSH,'example_8_25mm_drop_20mm_stroke':example,'method':['Required energy = load × (initial drop + absorber stroke).','Hydraulic concept uses an ideal linear force ramp from peak to plateau; peak/plateau ratio is swept and the trapezoidal force-stroke area matches required energy. No pressure-flow dynamics.','Crush concept uses ideal plateau force; illustrative initiation peak = 1.25× plateau, no buckling or progressive crush mechanics.'],'limitations':['All force curves are abstract idealizations, not selected or measured products.','No time-domain impact, fluid compressibility, valve response, temperature or velocity sensitivity.','Crush element has no geometry, material, fold sequence, instability or fragment analysis.','Load is hypothetical and not verified; one-catch path assumes entire load carried by that catch.','No structural design, FEA, fatigue, physical test, independent review or safety qualification.','No design is selected or authorized for vehicle lifting.']}
(OUT/f'{CASE}.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print('cases',len(rows),'example rows',len(example))
for r in example: print(r['concept'],r['force_curve_parameter'],'peak_kN',round(r['peak_force_N']/1000,2),'margin_J',round(r['energy_margin_J'],2))
