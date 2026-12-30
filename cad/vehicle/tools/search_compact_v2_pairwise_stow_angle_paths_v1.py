#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Find frame-241 collision-free paths in two-module fold-bias angle space.

The search is static and pair-specific. It uses a 5-degree grid and tests
triangle-surface overlap between the 21 moving meshes of one module and the
21 moving meshes of its same-side/same-sy opposing module. Other modules remain
at the PR #21 safe map. It is a path shortlist, not a swept-motion proof.

Run:
  blender -b -t 2 --python <this-file>
"""
from __future__ import annotations
import importlib.util,json,math
from collections import deque
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[3]
CORE_PATH=ROOT/'cad/vehicle/tools/audit_compact_v2_intermodule_self_collision_v1.py'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend'
BUILDER=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json'
SAFE=ROOT/'cad/reports/robot/compact_v2_fold_bias_optimization_mixed_72_5_75_85_v1.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_pairwise_stow_angle_paths_v1.json'
ANGLES=[i*2.5 for i in range(41)]
PAIRS=[
 ('Front',-1,1,85.0,60.0,72.5,0.0,'Front sy+1'),
 ('Front',-1,-1,75.0,60.0,75.0,0.0,'Front sy-1'),
 ('Rear',-1,1,72.5,10.0,85.0,40.0,'Rear sy+1'),
 ('Rear',-1,-1,72.5,10.0,85.0,40.0,'Rear sy-1'),
]

def load_core():
 spec=importlib.util.spec_from_file_location('pairwise_stow_core',CORE_PATH)
 mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

def load_safe():
 d=json.loads(SAFE.read_text())
 return {tuple([side,int(sx[2:]),int(sy[2:])]):float(v)
         for label,v in d['candidate']['bias_by_module'].items()
         for side,sx,sy in [label.split('/')]}

def label(k): return f'{k[0]}/sx{k[1]:+d}/sy{k[2]:+d}'

def main():
 core=load_core(); safe=load_safe()
 bpy.ops.wm.open_mainfile(filepath=str(SCENE))
 scene=bpy.context.scene; scene.frame_set(241)
 rotors={}; yokes={}
 for ob in bpy.data.objects:
  k=core.module_key(ob.name,core.ROTOR_RE)
  if k: rotors[k]=ob
  k=core.module_key(ob.name,core.YOKE_RE)
  if k: yokes[k]=ob
 modules={k:{'rotor':r,'yoke':yokes[k],'initial':0.0 if k[1]>0 else math.pi} for k,r in rotors.items()}
 grouped={k:[] for k in modules}
 for ob in bpy.data.objects:
  if ob.type!='MESH': continue
  rotor=core.ancestor_with_prefix(ob,'YAW_ROTOR_ROOT |')
  yoke=core.ancestor_with_prefix(ob,'PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE |')
  root=rotor or yoke
  if root is None: continue
  key=core.module_key(root.name,core.ROTOR_RE if rotor is not None else core.YOKE_RE)
  grouped[key].append(ob)
 results=[]
 for side,low_sx,sy,start_low,target_low,start_high,target_high,title in PAIRS:
  k_low=(side,low_sx,sy); k_high=(side,-low_sx,sy)
  meshes_low=grouped[k_low]; meshes_high=grouped[k_high]
  if len(meshes_low)!=21 or len(meshes_high)!=21: raise RuntimeError('module mesh inventory mismatch')
  free={}; hits_summary={}
  for a_low in ANGLES:
   for a_high in ANGLES:
    biases=dict(safe); biases[k_low]=float(a_low); biases[k_high]=float(a_high)
    for k in (k_low,k_high):
     m=modules[k]; sx,ssy=k[1],k[2]
     m['rotor'].location.z=.083
     m['rotor'].rotation_euler=(0,0,m['initial']+sx*ssy*math.radians(biases[k]))
     m['yoke'].location.z=.083
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    all_objs=meshes_low+meshes_high
    bounds={ob.name:core.world_bounds_mm(ob,dg) for ob in all_objs}
    cache={}; hits=[]
    for oa in meshes_low:
     for ob in meshes_high:
      if core.aabb_gap_mm(bounds[oa.name],bounds[ob.name])>1e-9: continue
      if oa.name not in cache: cache[oa.name]=core.world_bvh(oa,dg)
      if ob.name not in cache: cache[ob.name]=core.world_bvh(ob,dg)
      overlap=cache[oa.name].overlap(cache[ob.name])
      if overlap: hits.append((oa.name,ob.name,len(overlap)))
    free[(a_low,a_high)]=not hits
    if hits: hits_summary[(a_low,a_high)]=hits[:6]
  start=(start_low,start_high); target=(target_low,target_high)
  if start not in free or target not in free: raise RuntimeError('start/target must lie on grid')
  if not free[start] or not free[target]: raise RuntimeError(f'{title}: start or target is not statically clear')
  q=deque([start]); prev={start:None}
  while q:
   cur=q.popleft()
   if cur==target: break
   for dl,dh in ((-2.5,0),(2.5,0),(0,-2.5),(0,2.5)):
    nxt=(cur[0]+dl,cur[1]+dh)
    if nxt in free and free[nxt] and nxt not in prev:
     prev[nxt]=cur; q.append(nxt)
  path=[]
  if target in prev:
   cur=target
   while cur is not None:
    path.append(cur); cur=prev[cur]
   path.reverse()
  row={'pair':title,'module_low_sx':label(k_low),'module_high_sx':label(k_high),
       'start_angles_deg':{'low_sx':start_low,'high_sx':start_high},
       'target_angles_deg':{'low_sx':target_low,'high_sx':target_high},
       'grid_angle_step_deg':2.5,'grid_states':len(free),'collision_free_states':sum(free.values()),
       'path_found':bool(path),'path': [{'low_sx_deg':x,'high_sx_deg':y} for x,y in path],
       'blocked_state_count':sum(not v for v in free.values()),
       'sample_blocked_states':[
         {'low_sx_deg':x,'high_sx_deg':y,'examples':hits_summary.get((x,y),[])}
         for (x,y),ok in free.items() if not ok][:20]}
  results.append(row)
  print(json.dumps({'pair':title,'collision_free_states':row['collision_free_states'],
    'grid_states':row['grid_states'],'path_found':row['path_found'],'path':row['path']},ensure_ascii=False),flush=True)
 report={'schema_version':'1.0','status':'PAIRWISE_STATIC_ANGLE_PATH_SEARCH_COMPLETE',
  'scope':'Frame 241 only; each same-side/same-sy opposing module pair is searched in a two-dimensional 5-degree fold-bias grid while the other six modules remain at PR #21 safe biases.',
  'angle_grid_deg':ANGLES,'pairs':results,
  'method':'At each grid state, 21x21 cross-module moving mesh pairs are checked with world-space AABB and BVH triangle-surface overlap. BFS explores axis-aligned 5-degree changes between collision-free states.',
  'source_files':{'scene':{'path':str(SCENE.relative_to(ROOT)),'sha256':core.sha256(SCENE)},
    'builder_report':{'path':str(BUILDER.relative_to(ROOT)),'sha256':core.sha256(BUILDER)},
    'safe_report':{'path':str(SAFE.relative_to(ROOT)),'sha256':core.sha256(SAFE)},
    'intermodule_core':{'path':str(CORE_PATH.relative_to(ROOT)),'sha256':core.sha256(CORE_PATH)},
    'auditor':{'path':str(Path(__file__).resolve().relative_to(ROOT)),'sha256':core.sha256(Path(__file__).resolve())}},
  'limitations':['Frame-241 static pairwise screen only; it does not test the complete robot at each path state.',
    'Other six modules are fixed at the safe PR #21 map, not at all possible already-transitioned combinations.',
    'The 5-degree grid does not prove collision-free continuous interpolation between neighboring states.',
    'No underbody, static chassis, same-module interface, loaded geometry or mechanical release is evaluated.']}
 OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8')
 print(json.dumps({'output':str(OUTPUT.relative_to(ROOT)),'all_pair_paths_found':all(r['path_found'] for r in results)},indent=2),flush=True)

if __name__=='__main__': main()
