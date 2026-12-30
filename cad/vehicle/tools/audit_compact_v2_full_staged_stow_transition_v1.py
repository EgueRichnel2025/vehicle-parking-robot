#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the combined pairwise stow transition against all seven other modules.

At frame 241, each opposing same-sy module pair follows its frame-241 pairwise
angle-grid route. Only one module changes at a time, at 0.5-degree samples.
For each sample, all 21 meshes of the moving module are checked against all
meshes of the other seven modules using AABB plus BVH triangle-surface tests.

This is a static pose sequence screen, not a timed continuous sweep, underbody
or mechanical release proof.
"""
from __future__ import annotations
import importlib.util,json,math
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[3]
CORE_PATH=ROOT/'cad/vehicle/tools/audit_compact_v2_intermodule_self_collision_v1.py'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend'
BUILDER=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json'
SAFE=ROOT/'cad/reports/robot/compact_v2_fold_bias_optimization_mixed_72_5_75_85_v1.json'
LOW=ROOT/'cad/reports/robot/compact_v2_low_angle_stow_pack_v1.json'
PAIR_PATHS=ROOT/'cad/reports/robot/compact_v2_pairwise_stow_angle_paths_v1.json'
ROUTE_CANDIDATE=ROOT/'cad/reports/robot/compact_v2_staged_stow_route_candidate_v2.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_full_staged_stow_transition_v1.json'
SAMPLE_STEP_DEG=.5

def load_core():
 spec=importlib.util.spec_from_file_location('full_staged_stow_core',CORE_PATH)
 mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

def load_map(path):
 d=json.loads(path.read_text())
 return {tuple([side,int(sx[2:]),int(sy[2:])]):float(v)
         for label,v in d['candidate']['bias_by_module'].items()
         for side,sx,sy in [label.split('/')]}

def label(k): return f'{k[0]}/sx{k[1]:+d}/sy{k[2]:+d}'

def main():
 core=load_core(); safe=load_map(SAFE); low=load_map(LOW)
 route_report=json.loads(ROUTE_CANDIDATE.read_text())
 pair_paths={r['pair']:r['path'] for r in route_report['pair_paths']}
 pair_spec=[
  ('Front sy-1',('Front',-1,-1),('Front',1,-1)),
  ('Front sy+1',('Front',-1,1),('Front',1,1)),
  ('Rear sy+1',('Rear',-1,1),('Rear',1,1)),
  ('Rear sy-1',('Rear',-1,-1),('Rear',1,-1)),
 ]
 for title,k_low,k_high in pair_spec:
  if title not in pair_paths or not pair_paths[title]: raise RuntimeError(f'missing path {title}')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE))
 scene=bpy.context.scene; scene.frame_set(241)
 rotors={}; yokes={}
 for ob in bpy.data.objects:
  k=core.module_key(ob.name,core.ROTOR_RE)
  if k: rotors[k]=ob
  k=core.module_key(ob.name,core.YOKE_RE)
  if k: yokes[k]=ob
 modules={k:{'rotor':r,'yoke':yokes[k],'initial':0.0 if k[1]>0 else math.pi} for k,r in rotors.items()}
 if len(modules)!=8 or set(modules)!=set(safe): raise RuntimeError('module inventory mismatch')
 grouped={k:[] for k in modules}
 for ob in bpy.data.objects:
  if ob.type!='MESH': continue
  rotor=core.ancestor_with_prefix(ob,'YAW_ROTOR_ROOT |')
  yoke=core.ancestor_with_prefix(ob,'PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE |')
  root=rotor or yoke
  if root is None: continue
  key=core.module_key(root.name,core.ROTOR_RE if rotor is not None else core.YOKE_RE)
  grouped[key].append(ob)
 if sum(map(len,grouped.values()))!=168: raise RuntimeError('moving mesh inventory mismatch')
 pad_names=sorted({n for row in json.loads(BUILDER.read_text())['system']['modules'] for n in row['contact_meshes_reparented_to_stage2']})
 if len(pad_names)!=32: raise RuntimeError('expected 32 contact meshes')
 scene_hash=core.sha256(SCENE)
 current=dict(safe)
 segment_summaries=[]; sample_rows=[]; global_index=0
 def set_pose():
  for k,m in modules.items():
   sx,sy=k[1],k[2]
   m['rotor'].location.z=.083
   m['rotor'].rotation_euler=(0.0,0.0,m['initial']+sx*sy*math.radians(current[k]))
   m['yoke'].location.z=.083
  bpy.context.view_layer.update()
  return bpy.context.evaluated_depsgraph_get()
 def screen_module(moving):
  dg=set_pose()
  moving_meshes=grouped[moving]
  other_meshes=[(ob,k) for k,items in grouped.items() if k!=moving for ob in items]
  bounds={ob.name:core.world_bounds_mm(ob,dg) for ob in moving_meshes+[ob for ob,_ in other_meshes]}
  cache={}; hits=[]; candidates=0
  for oa in moving_meshes:
   for ob,kb in other_meshes:
    if core.aabb_gap_mm(bounds[oa.name],bounds[ob.name])>1e-9: continue
    candidates+=1
    if oa.name not in cache: cache[oa.name]=core.world_bvh(oa,dg)
    if ob.name not in cache: cache[ob.name]=core.world_bvh(ob,dg)
    overlap=cache[oa.name].overlap(cache[ob.name])
    if overlap:
     hits.append({'part_a':oa.name,'part_b':ob.name,'module_a':label(moving),'module_b':label(kb),'triangle_pairs':len(overlap)})
  return candidates,hits
 all_clear=True
 for pair_index,(title,k_low,k_high) in enumerate(pair_spec,1):
  path=pair_paths[title]
  start=path[0]
  if abs(current[k_low]-start['low_sx_deg'])>1e-6 or abs(current[k_high]-start['high_sx_deg'])>1e-6:
   raise RuntimeError(f'{title} route starts at {start}, state is {current[k_low]}/{current[k_high]}')
  pair_bad=0; pair_max_hits=0; pair_samples=0
  for a,b in zip(path,path[1:]):
   dlow=round(b['low_sx_deg']-a['low_sx_deg'],6)
   dhigh=round(b['high_sx_deg']-a['high_sx_deg'],6)
   if abs(dlow)>1e-6 and abs(dhigh)>1e-6: raise RuntimeError('path edge changes two modules at once')
   moving=k_low if abs(dlow)>1e-6 else k_high
   target=b['low_sx_deg'] if moving==k_low else b['high_sx_deg']
   begin=current[moving]
   count=max(1,math.ceil(abs(target-begin)/SAMPLE_STEP_DEG))
   edge_bad=0
   for j in range(1,count+1):
    value=begin+(target-begin)*j/count
    current[moving]=value
    candidates,hits=screen_module(moving)
    global_index+=1; pair_samples+=1
    if hits:
     edge_bad+=1; pair_bad+=1; all_clear=False; pair_max_hits=max(pair_max_hits,len(hits))
    sample_rows.append({'global_sample':global_index,'pair_sequence_index':pair_index,'pair':title,
      'moving_module':label(moving),'start_bias_deg':round(begin,6),'target_bias_deg':round(target,6),
      'sample_index':j,'sample_count':count,'bias_deg':round(value,6),
      'aabb_candidate_pairs':candidates,'bvh_tests':candidates,'surface_intersection_pairs':len(hits),
      'intersections':hits})
   current[moving]=target
  segment_summaries.append({'pair_sequence_index':pair_index,'pair':title,'samples':pair_samples,
    'colliding_samples':pair_bad,'maximum_surface_intersection_pairs_in_sample':pair_max_hits,
    'end_low_bias_deg':current[k_low],'end_high_bias_deg':current[k_high]})
  print(json.dumps(segment_summaries[-1]),flush=True)
 final_map={label(k):round(current[k],6) for k in sorted(current)}
 zero_state=dict(current)
 for k in current: current[k]=0.0
 dg=set_pose()
 zero_origins={n:[float(v)*1000 for v in bpy.data.objects[n].evaluated_get(dg).matrix_world.translation] for n in pad_names}
 current.update(zero_state); dg=set_pose()
 shifts=[]
 for n in pad_names:
  p=bpy.data.objects[n].evaluated_get(dg).matrix_world.translation
  shifts.append(math.dist(zero_origins[n],[float(v)*1000 for v in p]))
 report={'schema_version':'1.0','status':'FULL_STAGED_STOW_STATIC_TRANSITION_SCREEN_COMPLETE',
  'engineering_release':'NOT_RELEASED',
  'scope':'At frame 241 after both telescope stages have retracted, four same-sy opposing module pairs follow the pairwise static route. One module changes at a time; each edge is sampled every 0.5 degrees and checked against all other seven modules.',
  'initial_bias_by_module':{label(k):safe[k] for k in sorted(safe)},
  'target_bias_by_module':{label(k):low[k] for k in sorted(low)},
  'final_bias_by_module':final_map,
  'pair_sequence':[{'pair':x['pair'],'samples':x['samples'],'colliding_samples':x['colliding_samples'],
    'maximum_surface_intersection_pairs_in_sample':x['maximum_surface_intersection_pairs_in_sample']} for x in segment_summaries],
  'segment_summaries':segment_summaries,'sample_step_max_deg':SAMPLE_STEP_DEG,
  'sample_count':len(sample_rows),'all_sampled_transitions_surface_clear':all_clear,
  'transition_samples':sample_rows,
  'final_pad_origin_shift_vs_zero_fold':{'count':len(shifts),'maximum_mm':round(max(shifts),6),'mean_mm':round(sum(shifts)/len(shifts),6)},
  'source_files':{'scene':{'path':str(SCENE.relative_to(ROOT)),'sha256':scene_hash},
    'builder_report':{'path':str(BUILDER.relative_to(ROOT)),'sha256':core.sha256(BUILDER)},
    'safe_report':{'path':str(SAFE.relative_to(ROOT)),'sha256':core.sha256(SAFE)},
    'low_report':{'path':str(LOW.relative_to(ROOT)),'sha256':core.sha256(LOW)},
    'staged_route_candidate':{'path':str(ROUTE_CANDIDATE.relative_to(ROOT)),'sha256':core.sha256(ROUTE_CANDIDATE)},
    'intermodule_core':{'path':str(CORE_PATH.relative_to(ROOT)),'sha256':core.sha256(CORE_PATH)},
    'auditor':{'path':str(Path(__file__).resolve().relative_to(ROOT)),'sha256':core.sha256(Path(__file__).resolve())}},
  'limitations':['This is a static frame-241 orientation transition screen, not a timed dynamic or continuous-time simulation.',
    'The 0.5-degree angular samples do not rule out intersections between samples.',
    'The check covers cross-module moving meshes, not static chassis, underbody proxies, same-module interfaces or wheel/tyre deformation.',
    'No load, actuator dynamics, structural strength, tolerances, vehicle lifting or manufacturing qualification is included.']}
 OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8')
 print(json.dumps({'output':str(OUTPUT.relative_to(ROOT)),'all_sampled_transitions_surface_clear':all_clear,
   'sample_count':len(sample_rows),'final_bias_by_module':final_map,
   'final_pad_origin_shift_vs_zero_fold':report['final_pad_origin_shift_vs_zero_fold']},indent=2),flush=True)

if __name__=='__main__': main()
