#!/usr/bin/env python3
"""Parametric first-pass screen for distal crossheads and positive travel-stop pins."""
from pathlib import Path
import csv, json, math
ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
OUT_JSON=ROOT/'simulation/results/crosshead_and_retention_pin_screen_v1.json'
OUT_CSV=ROOT/'simulation/results/crosshead_and_retention_pin_screen_v1.csv'
OUT_MD=ROOT/'docs/mechanical/crosshead-and-retention-pin-screen-v1.md'
E=210000.0
FY=355.0
FOS=2.0
SIGMA=FY/FOS
TAU=0.30*FY/FOS
SPAN=80.0
LOAD=6178.1895
DENSITY=7850e-9
sections=[(20,20,2),(25,24,3),(30,25,3),(35,30,3),(40,30,3),(40,35,3)]
crossheads=[]
for b,h,t in sections:
    bi=b-2*t; hi=h-2*t
    area=b*h-bi*hi
    I=(b*h**3-bi*hi**3)/12
    Z=I/(h/2)
    stress=(LOAD*SPAN/4)/Z
    defl=LOAD*SPAN**3/(48*E*I)
    crossheads.append({'section_mm':[b,h,t],'area_mm2':area,'Ixx_mm4':I,'Zxx_mm3':Z,
      'stress_MPa':stress,'utilization':stress/SIGMA,'deflection_mm':defl,
      'mass_kg_at_80mm':area*SPAN*DENSITY,'comparison_pass':stress<=SIGMA})
loads=[2000,5000,LOAD,10000,15000,20000]
diameters=[6,8,10,12,14,16]
wall=4.5
pins=[]
for force in loads:
  for d in diameters:
    tau=force/(2*(math.pi*d*d/4))
    bearing=force/(d*wall)
    pins.append({'retention_force_N':force,'pin_diameter_mm':d,'double_shear_MPa':tau,
      'one_wall_bearing_MPa':bearing,'shear_utilization':tau/TAU,
      'bearing_utilization':bearing/SIGMA,'shear_comparison_pass':tau<=TAU,
      'one_wall_bearing_comparison_pass':bearing<=SIGMA})
required=[]
for force in loads:
  d=math.sqrt(force/(2*(math.pi/4)*TAU))
  required.append({'retention_force_N':force,'required_diameter_mm_double_shear_only':d,
    'next_screened_diameter_mm':next((x for x in diameters if x>=d),None)})
report={'schema_version':'1.0','study':'crosshead_and_retention_pin_screen_v1',
 'load_basis':{'single_shoe_screening_load_N':LOAD,'crosshead_span_mm':SPAN,
 'pin_base_wall_thickness_mm':wall,'load_is_provisional_not_measured':True},
 'material_comparison':{'steel_assumption':'S355','E_MPa':E,'yield_MPa':FY,
 'FOS_comparison':FOS,'normal_stress_comparator_MPa':SIGMA,
 'pin_shear_comparator_MPa':TAU,'not_code_allowables':True},
 'crosshead_candidates':crossheads,'retention_pin_sensitivity':pins,
 'required_pin_diameter_shear_only':required,
 'decision':{'crosshead':'25x24x3 mm remains a candidate in the isolated beam screen only.',
 'retention':'No pin diameter selected: actuator stall thrust and impact/end-stop loads are unknown.',
 'next_gate':'Obtain actuator maximum thrust/stall force and define the positive stop load path.'},
 'caveats':['Crosshead is a simply-supported RHS beam with central point load.',
 'No weld, bolt, local crippling, torsion, fatigue, buckling or joint checks.',
 'Pin checks include ideal double shear and one-wall bearing only; bending and tear-out excluded.',
 'Actual actuator stall force, end-stop energy and engaged wall count are unknown.',
 'No fabrication or vehicle lifting is authorised.']}
OUT_JSON.parent.mkdir(parents=True,exist_ok=True)
OUT_JSON.write_text(json.dumps(report,indent=2),encoding='utf-8')
with OUT_CSV.open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(pins[0])); w.writeheader(); w.writerows(pins)
lines=['# Dépistage traverse distale et broche de retenue — V1','',
'Date : 14 décembre 2026','',
'## Base de calcul','',
f'Charge de comparaison : {LOAD/1000:.3f} kN, portée transversale {SPAN:.0f} mm. Acier S355, E=210 GPa, Fy=355 MPa, FOS comparatif 2 : repère normal {SIGMA:.1f} MPa. Repère indicatif cisaillement broche 0,30 Fy/FOS = {TAU:.2f} MPa. Ces valeurs ne sont pas des admissibles normatifs.',
'','## Traverse RHS — poutre simplement appuyée','','| Section (mm) | Contrainte (MPa) | Utilisation | Flèche (mm) | Masse 80 mm (kg) |','|---|---:|---:|---:|---:|']
for x in crossheads:
 b,h,t=x['section_mm']; lines.append(f"| {b}x{h}x{t} | {x['stress_MPa']:.1f} | {100*x['utilization']:.1f}% | {x['deflection_mm']:.4f} | {x['mass_kg_at_80mm']:.3f} |")
lines += ['','Le 25x24x3 mm reste candidat au niveau de la poutre isolée uniquement. Les raccords, charges locales, soudures et torsion ne sont pas vérifiés.','',
'## Sensibilité de la broche de retenue','','La poussée maximale de l’actionneur est inconnue. Les efforts ci-dessous sont un balayage paramétrique, pas des charges choisies. Le calcul suppose un double cisaillement idéal et montre aussi le matage sur une seule paroi de 4,5 mm.','',
'| Effort (kN) | Ø (mm) | Cisaillement double (MPa) | Matage 1 paroi (MPa) |','|---:|---:|---:|---:|']
for x in pins:
 if x['pin_diameter_mm'] in (8,10,12):
  lines.append(f"| {x['retention_force_N']/1000:.3f} | {x['pin_diameter_mm']} | {x['double_shear_MPa']:.1f} | {x['one_wall_bearing_MPa']:.1f} |")
lines += ['','## Décision et prochaine porte','',
'Aucun diamètre de broche n’est retenu. Il faut relever la poussée maximale/stall de l’actionneur et définir si la broche traverse deux joues porteuses. L’étude suivante devra intégrer flexion de broche, matage, arrachement au bord, section nette, jeu, choc et énergie cinétique de fin de course.',
'',
'La traverse 25x24x3 mm reste un candidat, mais ses raccords aux rails et le transfert local des efforts ne sont pas dimensionnés. Pas de fabrication ni de levage de véhicule.',
'','## Fichiers','',
'- Script : simulation/experiments/mechanical-design/crosshead_and_retention_pin_screen_v1.py',
'- JSON : simulation/results/crosshead_and_retention_pin_screen_v1.json',
'- CSV : simulation/results/crosshead_and_retention_pin_screen_v1.csv']
OUT_MD.write_text('\n'.join(lines)+'\n',encoding='utf-8')
assert len(crossheads)==6 and len(pins)==36 and len(required)==6
assert crossheads[1]['section_mm']==[25,24,3]
assert all(x['stress_MPa']>0 and x['deflection_mm']>0 for x in crossheads)
print('CROSSHEADS',len(crossheads),'PIN_CASES',len(pins))
for x in crossheads: print('RHS',x['section_mm'],'stress',round(x['stress_MPa'],2),'MPa','defl',round(x['deflection_mm'],4),'mm','mass',round(x['mass_kg_at_80mm'],3),'kg')
for x in required: print('PIN_REQUIRED',x['retention_force_N'],round(x['required_diameter_mm_double_shear_only'],2),'mm','next',x['next_screened_diameter_mm'])
print('OUTPUTS',OUT_JSON,OUT_CSV,OUT_MD)
