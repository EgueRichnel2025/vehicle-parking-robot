#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Subset-engagement rank and load redistribution screen for cheek/cap tongues."""
from __future__ import annotations
import csv,itertools,json,math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.json'
CSV=OUT/'compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.csv'
SF=2.0

def cross(a,b):return np.cross(np.asarray(a,dtype=float),np.asarray(b,dtype=float))
def matrix_for(points,centre):
 cols=[]
 for p in points:
  r=np.asarray(p,dtype=float)-np.asarray(centre,dtype=float)
  for e in np.eye(3):cols.append(np.concatenate((e,cross(r,e))))
 return np.column_stack(cols)
def solve_subset(group,ids):
 tmap={t['tongue_id']:t for t in group['tongues']}
 active=[tmap[i] for i in ids]
 centre=np.array([121.0,active[0]['y_mm'],0.0])
 points=[[t['x_mm'],t['y_mm'],t['z_mm']] for t in active]
 A=matrix_for(points,centre)
 F=np.asarray(group['resultant_force_n'],dtype=float);M=np.asarray(group['moment_at_tongue_centroid_nmm'],dtype=float)
 b=np.concatenate((F,M));x,resid,rank,singular=np.linalg.lstsq(A,b,rcond=None)
 predicted=A@x;err=predicted-b
 ferr=float(np.linalg.norm(err[:3]));merr=float(np.linalg.norm(err[3:]))
 fscale=max(float(np.linalg.norm(F)),1.0);mscale=max(float(np.linalg.norm(M)),1.0)
 relative=max(ferr/fscale,merr/mscale)
 cond=float(singular[0]/singular[-1]) if len(singular) and singular[-1]>1e-12 else None
 reactions=[]
 for i,t in enumerate(active):
  f=x[3*i:3*i+3];fx,fy,fz=(float(v) for v in f)
  areas={'x':5.1,'y':10.2,'z':8.0}
  pressures={'x':abs(fx)/areas['x'],'y':abs(fy)/areas['y'],'z':abs(fz)/areas['z']}
  reactions.append({'tongue_id':t['tongue_id'],'force_n':[fx,fy,fz],
    'resultant_n':float(np.linalg.norm(f)),'face_bearing_mpa':pressures,
    'max_face_bearing_mpa':max(pressures.values())})
 feasible=relative<1e-8
 return {'active_tongue_ids':list(ids),'active_count':len(ids),'rank':int(rank),
  'condition_number_nonzero_subspace':cond,'force_residual_n':ferr,'moment_residual_nmm':merr,
  'relative_wrench_residual':relative,'wrench_compatible':feasible,
  'max_reaction_n':max(r['resultant_n'] for r in reactions),
  'max_face_bearing_mpa':max(r['max_face_bearing_mpa'] for r in reactions),
  'required_max_face_bearing_strength_sf2_mpa':max(r['max_face_bearing_mpa'] for r in reactions)*SF,
  'reactions':reactions}

def main():
 source=json.loads(SOURCE.read_text(encoding='utf-8'));rows=[];critical_rows=[]
 subsets=[ids for n in range(1,5) for ids in itertools.combinations((1,2,3,4),n)]
 for group in source['groups']:
  for ids in subsets:
   result=solve_subset(group,ids)
   case=group['source_case']
   row={'rope_tension_per_strand_n':case['rope_tension_per_strand_n'],
    'block_reaction_factor':case['block_reaction_factor'],'load_imbalance_fraction':case['load_imbalance_fraction'],
    'imbalance_direction':case['imbalance_direction'],'side':group['side'],
    'active_tongue_ids':'-'.join(str(x) for x in ids),'active_count':result['active_count'],
    'equilibrium_rank':result['rank'],'condition_number':result['condition_number_nonzero_subspace'],
    'force_residual_n':result['force_residual_n'],'moment_residual_nmm':result['moment_residual_nmm'],
    'relative_wrench_residual':result['relative_wrench_residual'],'wrench_compatible':result['wrench_compatible'],
    'max_active_tongue_reaction_n':result['max_reaction_n'],
    'max_face_bearing_mpa':result['max_face_bearing_mpa'],
    'required_max_face_bearing_strength_sf2_mpa':result['required_max_face_bearing_strength_sf2_mpa']}
   rows.append(row)
   if case['rope_tension_per_strand_n']==250 and case['block_reaction_factor']==6 and case['load_imbalance_fraction']==1.0 and case['imbalance_direction']=='retraction_heavy':
    critical_rows.append({'side':group['side'],**result})
 by_size={}
 for n in range(1,5):
  subset_rows=[r for r in rows if r['active_count']==n]
  by_size[str(n)]={'subset_count':len([s for s in subsets if len(s)==n]),
   'case_rows':len(subset_rows),'compatible_rows':sum(r['wrench_compatible'] for r in subset_rows),
   'incompatible_rows':sum(not r['wrench_compatible'] for r in subset_rows),
   'rank_set':sorted(set(r['equilibrium_rank'] for r in subset_rows)),
   'worst_relative_wrench_residual':max(r['relative_wrench_residual'] for r in subset_rows),
   'max_reaction_among_compatible_rows':max((r['max_active_tongue_reaction_n'] for r in subset_rows if r['wrench_compatible']),default=None)}
 # For each full source cheek wrench, exactly the full four-tongue group is compared to the baseline model.
 full=[r for r in rows if r['active_count']==4 and r['wrench_compatible']]
 # Three-of-four subsets are rank-six in this rectangular geometry; two-point subsets lose at least one rotational DOF.
 high=max((r for r in rows if r['wrench_compatible']),key=lambda r:r['max_active_tongue_reaction_n'])
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_v3_tongue_contact_sequence_v1',
  'status':'TONGUE_SUBSET_ENGAGEMENT_RANK_AND_REACTION_SENSITIVITY_ONLY',
  'source_tongue_group_report':str(SOURCE.relative_to(ROOT)),
  'model':{'support_model':'Each engaged tongue is treated as a 3D point support with equal isotropic stiffness.',
    'equilibrium':'For each active subset, the 6×3N force/moment matrix is solved by minimum-norm least squares. Rank and wrench residual identify under-constrained subsets.',
    'contact_sequence':'The active set represents tongues that have made contact; unengaged tongues contribute no reaction.',
    'bearing':'Per-tongue component reactions are divided by the same nominal X/Y/Z projected face areas used in the full-group screen.',
    'scope':'This tests support-set sufficiency and load redistribution. It does not model unilateral contact, stiffness variation, actual gaps, preload or nonlinear mortise compliance.'},
  'geometry':{'tongue_ids':list((1,2,3,4)),'tongue_positions':'X=118/124 mm, Z=±9.225 mm; Y fixed at ±29.5 mm per cheek.',
    'nominal_tongue_to_mortise_clearance_mm':{'X':0.20,'Y':0.20,'Z':0.125},
    'screening_factor_for_required_face_strength':SF},
  'sweeps':{'source_group_count':len(source['groups']),'subsets_per_group':len(subsets),
    'all_nonempty_contact_subsets':[['-'.join(str(x) for x in ids)] for ids in subsets],
    'case_rows':len(rows)},
  'summary_by_active_count':by_size,
  'critical_case_retraction_heavy':{'source_case':{'rope_tension_per_strand_n':250.0,
    'block_reaction_factor':6.0,'load_imbalance_fraction':1.0,'imbalance_direction':'retraction_heavy'},
    'side_results':critical_rows},
  'worst_compatible_subset_case':high,
  'all_four_tongues_baseline':{'compatible_rows':len(full),'max_reaction_n':max(r['max_active_tongue_reaction_n'] for r in full),
    'max_face_bearing_mpa':max(r['max_face_bearing_mpa'] for r in full)},
  'rows':rows,'case_count':len(rows),
  'authorizations':{'real_contact_sequence_verified':False,'unilateral_contact_model_verified':False,
    'tongue_clearance_tolerance_stack_verified':False,'tongue_load_sharing_verified':False,
    'mortise_face_capacity_verified':False,'cap_flexibility_verified':False,
    'structural_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,
    'manufacturing_release_authorized':False},
  'limitations':['Every tongue subset is a hypothetical contact state, not a predicted assembly sequence.',
    'Point supports are isotropic and can react in tension/compression; real mortise interfaces are unilateral and direction-dependent.',
    'The model neglects cap and cheek flexibility, friction, preload, clearance take-up and nonlinear contact.',
    'A rank-deficient subset may still balance a special wrench; it is not robust to general force/moment directions.',
    'Loads are inherited hypothetical cable-reaction sensitivities; no real material or capacity is checked.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'rows':len(rows),'summary_by_active_count':by_size,
  'critical_case':critical_rows,'worst_compatible':{k:v for k,v in high.items() if k not in ('reactions',)},
  'all_four_baseline':result['all_four_tongues_baseline'],'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
