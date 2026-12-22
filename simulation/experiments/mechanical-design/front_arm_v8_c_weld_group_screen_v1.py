#!/usr/bin/env python3
"""First-order line-weld-group sensitivity for the V8 three-sided C weld layout.

Not an AWS/EN weld-code design; no allowables or pass/fail are assigned.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
import numpy as np

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
CAD=ROOT/'cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json'
ACT=ROOT/'simulation/results/twin_rail_v2_actuator_force_screen_v1.json'
OUT=ROOT/'simulation/results/front_arm_v8_c_weld_group_screen_v1.json'
CSV=ROOT/'simulation/results/front_arm_v8_c_weld_group_screen_v1.csv'
report_cad=json.loads(CAD.read_text(encoding='utf-8'))
act=json.loads(ACT.read_text(encoding='utf-8'))

F_BASE=1228.831542077611
F_HIGH=float(act['scenarios']['interface_summary']['I1']['conservative_screen']['candidate_rated_thrust_with_service_factor_2_N'])
LOADS=[
 ('legacy_base_1p229kN',F_BASE,'Legacy V2/V6 drag-screen basis; not recalibrated to the final V8 mechanism.'),
 ('legacy_high_2p176kN',F_HIGH,'Legacy I1 sensitivity with mu=0.30, slope 5 deg, hypothetical 500 N lateral tip load, 2 s and factor 2; not verified rated/stall/stop force.'),
]
WELD_LEGS=(2.5,3.0,3.5)
E_Y_CASES=(12.0,16.75)
Z_LOAD=44.5
X0,X1=3.0,25.0
Z0,Z1=18.0,39.5

# C-shaped path on each side: lower toe + front and rear end returns.
def path_points(n=400):
    segs=[]
    x=np.linspace(X0,X1,n,endpoint=False)+0.5*(X1-X0)/n
    segs.append((x,np.full_like(x,Z0),np.full_like(x,(X1-X0)/n)))
    z=np.linspace(Z0,Z1,n,endpoint=False)+0.5*(Z1-Z0)/n
    segs.append((np.full_like(z,X0),z,np.full_like(z,(Z1-Z0)/n)))
    segs.append((np.full_like(z,X1),z,np.full_like(z,(Z1-Z0)/n)))
    xx=np.concatenate([q[0] for q in segs]); zz=np.concatenate([q[1] for q in segs]); dl=np.concatenate([q[2] for q in segs])
    return xx,zz,dl

X,Z,DL=path_points()
L=float(DL.sum())
XBAR=float(np.sum(X*DL)/L)
ZBAR=float(np.sum(Z*DL)/L)
DX=X-XBAR; DZ=Z-ZBAR
J_LINE=float(np.sum((DX*DX+DZ*DZ)*DL))
I_Z_LINE=float(np.sum(DX*DX*DL))

rows=[]
for load_id,F,basis in LOADS:
  for distribution,share in [('one_side_full',1.0),('symmetric_half_each',0.5)]:
    F_SIDE=F*share
    ez=Z_LOAD-ZBAR
    my=F_SIDE*ez
    for ey in E_Y_CASES:
      mz=F_SIDE*ey
      # Elastic line-weld group distribution: direct shear + in-plane torsion
      # and out-of-plane normal line force. Sample every line segment at equal ds.
      q_direct=F_SIDE/L
      qtx=-my*DZ/J_LINE
      qtz=my*DX/J_LINE
      qx=q_direct+qtx
      qz=qtz
      q_shear=np.sqrt(qx*qx+qz*qz)
      q_normal=mz*DX/I_Z_LINE
      for leg in WELD_LEGS:
        throat=leg/math.sqrt(2.0)
        tau=q_shear/throat
        sigma=q_normal/throat
        vm=np.sqrt(sigma*sigma+3.0*tau*tau)
        imax=int(np.argmax(vm))
        rows.append({
          'load_case':load_id,'load_N_total':round(F,6),'distribution':distribution,
          'load_per_side_N':round(F_SIDE,6),'out_of_plane_eccentricity_mm':ey,
          'weld_leg_mm_assumed_not_selected':leg,'effective_throat_mm_geometric':round(throat,6),
          'path':'C-shaped: lower toe 22 mm + two flat-wall end returns 21.5 mm each',
          'weld_length_per_side_mm':L,'weld_length_both_sides_mm':2*L,
          'weld_group_centroid_X_mm':XBAR,'weld_group_centroid_Z_mm':ZBAR,
          'load_line_Z_mm':Z_LOAD,'in_plane_eccentricity_Z_mm':ez,
          'line_group_J_mm3':J_LINE,'line_group_Iz_mm3':I_Z_LINE,
          'max_shear_line_force_N_per_mm':float(q_shear[imax]),
          'max_normal_line_force_N_per_mm':float(abs(q_normal[imax])),
          'max_shear_indicator_MPa':float(tau[imax]),
          'max_normal_indicator_MPa':float(abs(sigma[imax])),
          'max_VM_indicator_MPa':float(vm[imax]),
          'hotspot_XZ_mm':[float(X[imax]),float(Z[imax])],
          'allowable_MPa':None,'screen_pass':None,
          'notes':basis+' Line-weld-group elastic distribution only. No local RHS wall flexibility, weld toe concentration, HAZ, weld defect, plasticity, fatigue or code factors.'
        })

report={
 'schema_version':'1.0','study':'front_arm_v8_c_weld_group_screen_v1',
 'status':'parametric_line_weld_group_sensitivity_no_code_pass_fail',
 'source_layout_cad':str(CAD),'source_actuator_screen':str(ACT),
 'layout':{
  'type':'two independent three-sided C-shaped weld groups, one per side leg',
  'segments_per_side_mm':{'lower_toe_X':X1-X0,'front_return_Z':Z1-Z0,'rear_return_Z':Z1-Z0},
  'weld_length_per_side_mm':L,'weld_length_total_mm':2*L,
  'flat_RHS_wall_height_used_mm':Z1-Z0,
  'upper_edge_excluded':'No weld credit at saddle crown/roof corner because actual RHS radius and torch access are not established.',
  'load_line_Z_mm':Z_LOAD,
  'weld_group_centroid_XZ_mm':[XBAR,ZBAR],
  'line_group_J_mm3':J_LINE,'line_group_Iz_mm3':I_Z_LINE,
 },
 'sensitivity_axes':{
  'equal_leg_sizes_mm':list(WELD_LEGS),
  'effective_throat_definition':'equal-leg geometric throat = leg / sqrt(2)',
  'out_of_plane_eccentricities_mm':list(E_Y_CASES),
  'load_scenarios':[{'id':n,'load_N':F,'basis':b} for n,F,b in LOADS],
  'distribution':['one_side_full','symmetric_half_each']
 },
 'rows':rows,
 'limitations':[
  'The 3 mm leg in the explicit-solid FEA is only a scenario; neither the analytical sweep nor CAD has selected a fabrication weld size.',
  'The line group assumes the three specified seams are fully continuous and equally effective over their entire lengths.',
  'The actual RHS side-wall flat height depends on external corner radius; the model currently uses the sharp nominal 39.5 mm transition.',
  'No upper seam or roof weld is counted; access is not confirmed.',
  'No AWS/EN code check, electrode/filler strength, base-metal limit, resistance factor, safety factor, weld termination detail or inspection acceptance is applied.',
  'Local RHS wall bending, bearing, tear-out, local buckling, crippling, HAZ, residual stress, fatigue and impact are not included.',
  'The 2.176 kN case remains an old action sensitivity, not an actual actuator maximum, stall or stop-impact load.'
 ],
 'decision':'Use only to compare assumed C-weld path sensitivities. Explicit-weld solid FEM is separately required for load-path stiffness/hotspots; no fabrication or vehicle lifting release.'
}
OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
with CSV.open('w',newline='',encoding='utf-8') as stream:
 writer=csv.DictWriter(stream,fieldnames=list(rows[0].keys()));writer.writeheader();writer.writerows(rows)
print('STATUS',report['status'])
print('PER_SIDE_LENGTH_MM',round(L,3),'TOTAL_MM',round(2*L,3))
print('GROUP_CENTROID_XZ_MM',[round(XBAR,3),round(ZBAR,3)])
print('LOAD_CASES',len(rows))
for leg in WELD_LEGS:
 subset=[r for r in rows if r['load_case']=='legacy_high_2p176kN' and r['distribution']=='one_side_full' and r['out_of_plane_eccentricity_mm']==12.0 and r['weld_leg_mm_assumed_not_selected']==leg]
 print('HIGH_ONE_SIDE_EY12_LEG',leg,'VM_MAX_MPA',round(subset[0]['max_VM_indicator_MPa'],3))
print('REPORT',OUT)
print('CSV',CSV)
