#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""3D elastic reaction and face-bearing demand screen for the 4 cheek/cap tongues."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/results/compact_v2_external_root_axial_key_m6_transfer_v1.json'
GEOMETRY=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
CSV=OUT/'compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.csv'
X_CENTRES=(118.0,124.0);TONGUE_Y_ABS=29.5;TONGUE_Z_ABS=9.225
TONGUE_SIZE=(4.0,2.0,2.55)
BEARING_AREAS={'axial_x_mm2':TONGUE_SIZE[1]*TONGUE_SIZE[2],
 'lateral_y_mm2':TONGUE_SIZE[0]*TONGUE_SIZE[2],
 'vertical_z_mm2':TONGUE_SIZE[0]*TONGUE_SIZE[1]}
SFS=(1.5,2.0,3.0)

def vadd(a,b):return tuple(x+y for x,y in zip(a,b))
def vsub(a,b):return tuple(x-y for x,y in zip(a,b))
def vscale(a,s):return tuple(x*s for x in a)
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def reactions(force,moment,side):
 sign=1.0 if side=='positive' else -1.0
 old=(120.0,sign*32.0,3.5);new=(121.0,sign*TONGUE_Y_ABS,0.0)
 delta=vsub(new,old)
 # Shift the key/cheek resultant wrench from the old M6 group centroid to the tongue-group centroid.
 moment_at_tongue=vsub(moment,cross(delta,force))
 points=[(x,sign*TONGUE_Y_ABS,z) for x in X_CENTRES for z in (TONGUE_Z_ABS,-TONGUE_Z_ABS)]
 centre=(sum(p[0] for p in points)/4,sum(p[1] for p in points)/4,sum(p[2] for p in points)/4)
 rel=[vsub(p,centre) for p in points]
 # For this symmetric four-point rectangle the elastic group's S tensor is diagonal.
 sxx=sum(r[1]**2+r[2]**2 for r in rel)
 syy=sum(r[0]**2+r[2]**2 for r in rel)
 szz=sum(r[0]**2+r[1]**2 for r in rel)
 omega=(moment_at_tongue[0]/sxx,moment_at_tongue[1]/syy,moment_at_tongue[2]/szz)
 out=[]
 for i,(point,r) in enumerate(zip(points,rel),1):
  torsion_reaction=cross(omega,r)
  f=vadd(vscale(force,0.25),torsion_reaction)
  out.append({'tongue_id':i,'x_mm':point[0],'y_mm':point[1],'z_mm':point[2],
    'relative_position_mm':list(r),'force_x_n':f[0],'force_y_n':f[1],'force_z_n':f[2],
    'resultant_n':math.sqrt(dot(f,f)),
    'axial_face_bearing_mpa':abs(f[0])/BEARING_AREAS['axial_x_mm2'],
    'lateral_face_bearing_mpa':abs(f[1])/BEARING_AREAS['lateral_y_mm2'],
    'vertical_face_bearing_mpa':abs(f[2])/BEARING_AREAS['vertical_z_mm2'],
    'maximum_nominal_face_bearing_mpa':max(abs(f[0])/BEARING_AREAS['axial_x_mm2'],abs(f[1])/BEARING_AREAS['lateral_y_mm2'],abs(f[2])/BEARING_AREAS['vertical_z_mm2'])})
 sum_force=tuple(sum(t[k] for t in out) for k in ('force_x_n','force_y_n','force_z_n'))
 sum_moment=(0.0,0.0,0.0)
 for t,r in zip(out,rel):sum_moment=vadd(sum_moment,cross(r,(t['force_x_n'],t['force_y_n'],t['force_z_n'])))
 force_error=vsub(sum_force,force);moment_error=vsub(sum_moment,moment_at_tongue)
 return {'side':side,'resultant_force_n':list(force),'resultant_moment_about_M6_group_nmm':list(moment),
  'old_reference_point_root_local_mm':list(old),'new_reference_point_tongue_centroid_mm':list(new),
  'moment_at_tongue_centroid_nmm':list(moment_at_tongue),
  'polar_group_tensor_diagonal_mm2':[sxx,syy,szz],'omega_radial_parameter_per_mm':[round(v,9) for v in omega],
  'tongues':out,'equilibrium_errors':{'force_n':list(force_error),'moment_nmm':list(moment_error)}}

def main():
 source=json.loads(SOURCE.read_text(encoding='utf-8'));geom=json.loads(GEOMETRY.read_text(encoding='utf-8'))
 rows=[];groups=[]
 for case in source['case_summaries']:
  for side_group in case['side_groups']:
   side=side_group['side'];F=(side_group['key_force_x_n'],side_group['key_force_y_n'],0.0)
   m=side_group['key_moment_about_bolt_group_nmm'];M=(m['Mx'],m['My'],m['Mz'])
   group=reactions(F,M,side)
   group['source_case']=case['source_case'];groups.append(group)
   for tongue in group['tongues']:
    for sf in SFS:
     rows.append({'rope_tension_per_strand_n':case['source_case']['rope_tension_per_strand_n'],
      'block_reaction_factor':case['source_case']['block_reaction_factor'],
      'load_imbalance_fraction':case['source_case']['load_imbalance_fraction'],
      'imbalance_direction':case['source_case']['imbalance_direction'],
      'side':side,'tongue_id':tongue['tongue_id'],'tongue_x_mm':tongue['x_mm'],
      'tongue_y_mm':tongue['y_mm'],'tongue_z_mm':tongue['z_mm'],
      'tongue_force_x_n':tongue['force_x_n'],'tongue_force_y_n':tongue['force_y_n'],
      'tongue_force_z_n':tongue['force_z_n'],'tongue_resultant_n':tongue['resultant_n'],
      'axial_face_bearing_mpa':tongue['axial_face_bearing_mpa'],
      'lateral_face_bearing_mpa':tongue['lateral_face_bearing_mpa'],
      'vertical_face_bearing_mpa':tongue['vertical_face_bearing_mpa'],
      'maximum_nominal_face_bearing_mpa':tongue['maximum_nominal_face_bearing_mpa'],
      'required_axial_face_bearing_strength_mpa':tongue['axial_face_bearing_mpa']*sf,
      'required_lateral_face_bearing_strength_mpa':tongue['lateral_face_bearing_mpa']*sf,
      'required_vertical_face_bearing_strength_mpa':tongue['vertical_face_bearing_mpa']*sf,
      'required_maximum_face_bearing_strength_mpa':tongue['maximum_nominal_face_bearing_mpa']*sf,
      'screening_factor':sf})
 critical=[]
 for g in groups:
  c=g['source_case']
  if c['rope_tension_per_strand_n']==250 and c['block_reaction_factor']==6 and c['load_imbalance_fraction']==1.0 and c['imbalance_direction']=='retraction_heavy':critical.append(g)
 max_bearing=max(rows,key=lambda r:r['maximum_nominal_face_bearing_mpa'])
 max_resultant=max(rows,key=lambda r:r['tongue_resultant_n'])
 max_force_error=max(abs(v) for g in groups for v in g['equilibrium_errors']['force_n'])
 max_moment_error=max(abs(v) for g in groups for v in g['equilibrium_errors']['moment_nmm'])
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1',
  'status':'CHEEK_CAP_TONGUE_3D_ELASTIC_REACTION_AND_BEARING_DEMAND_SCREEN_ONLY',
  'source_M6_transfer_report':str(SOURCE.relative_to(ROOT)),
  'source_interlock_geometry_report':str(GEOMETRY.relative_to(ROOT)),
  'geometry':{'tongue_centres_x_mm':list(X_CENTRES),'tongue_y_abs_mm':TONGUE_Y_ABS,
    'tongue_z_abs_mm':TONGUE_Z_ABS,'tongue_size_mm':list(TONGUE_SIZE),
    'tongues_per_cheek':4,'total_tongues':8,'bearing_areas_mm2':BEARING_AREAS,
    'M6_group_centroid_positive_side_mm':[120.0,32.0,3.5],
    'M6_group_centroid_negative_side_mm':[120.0,-32.0,3.5]},
  'model':{'wrench_transfer':'The key/cheek force and moment at the M6 group centroid are shifted to the centroid of the four cheek/cap tongues before distribution.',
    'reference_shift':'M_C = M_O − (C−O) × F.',
    'elastic_group':'Four 3D equal-stiffness point supports; f_i = F/4 + ω × r_i, with Sω = M and S = Σ(|r|²I − rrᵀ).',
    'contact_assumption':'All four cheek/cap tongues are assumed engaged with equal isotropic stiffness and no clearance/backlash. Actual mortise face compliance is anisotropic and non-linear.',
    'bearing_faces':'X face area = 2.0 × 2.55 mm²; Y face area = 4.0 × 2.55 mm²; Z face area = 4.0 × 2.0 mm².',
    'screening':'Nominal force component divided by projected bearing area, then multiplied by a demand factor. This does not calculate local contact peaks or capacity.',
    'safety_factors':'1.5/2/3 are only demand multipliers for back-calculating required face strengths.'},
  'sweeps':{'source_case_count':len(source['case_summaries']),'side_groups_per_case':2,
    'tongues_per_side':4,'screening_factors':list(SFS)},
  'critical_case':{'source_case':critical[0]['source_case'] if critical else None,
    'side_group_results':critical,
    'maximum_tongue_face_bearing_demand_in_all_90_cases':max_bearing,
    'maximum_tongue_resultant_in_all_90_cases':max_resultant},
  'summary':{'group_count':len(groups),'per_tongue_case_count':len(rows),'max_force_equilibrium_error_n':max_force_error,
    'max_moment_equilibrium_error_nmm':max_moment_error,
    'max_nominal_face_bearing_demand_mpa':max(r['maximum_nominal_face_bearing_mpa'] for r in rows),
    'max_required_face_bearing_strength_at_SF2_mpa':max(r['required_maximum_face_bearing_strength_mpa'] for r in rows if r['screening_factor']==2.0)},
  'groups':groups,'rows':rows,'case_count':len(rows),
  'authorizations':{'equal_tongue_stiffness_verified':False,'all_tongues_simultaneously_in_contact_verified':False,
    'mortise_face_load_sharing_verified':False,'tongue_bearing_capacity_verified':False,
    'mortise_wall_tearout_capacity_verified':False,'cap_bending_capacity_verified':False,
    'material_allowables_selected':False,'fatigue_verified':False,'structural_release':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Cable reactions and M6 group loads come from hypothetical sensitivity inputs.',
    'The elastic group assumes equal stiffness and all four tongues in simultaneous contact; real clearance/backlash may cause one tongue to engage first.',
    'The point-support model treats tongues as isotropic 3D supports, while the actual mortise contact stiffness is directional and nonlinear.',
    'Bearing areas are nominal projected faces from the current proxy dimensions; no actual contact patch, edge pressure, crushing or plasticity is calculated.',
    'Mortise top/bottom cap wall bending and sidewall tear-out/block shear are not included.',
    'No material, allowable stress, manufacturing tolerance, fatigue life or design code check is selected.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'groups':len(groups),'rows':len(rows),
  'critical_case_side_groups':critical,'summary':result['summary'],
  'worst_face_bearing':max_bearing,'worst_resultant':max_resultant,
  'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
