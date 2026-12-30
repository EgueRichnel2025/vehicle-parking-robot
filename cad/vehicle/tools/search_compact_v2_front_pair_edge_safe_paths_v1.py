#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Search 2-D front-pair bias paths with every grid edge swept at 0.5 degrees.

Grid nodes are 2.5 degrees, but an edge is accepted only if all 0.5-degree
intermediate poses are free of triangle-surface overlap for the two 21-mesh
opposing modules. The other six modules remain at PR #21 safe biases.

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
SAFE=ROOT/'cad/reports/robot/compact_v2_fold_bias_optimization_mixed_72_5_75_85_v1.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_front_pair_edge_safe_paths_v1.json'
GRID=[i*2.5 for i in range(73)]
EDGE_STEP=.5
PAIRS=[
 {'pair':'Front sy-1','low':('Front',-1,-1),'high':('Front',1,-1),'start':(75.0,75.0),'target':(60.0,0.0)},
 {'pair':'Front sy+1','low':('Front',-1,1),'high':('Front',1,1),'start':(85.0,72.5),'target':(60.0,0.0)},
]

def load_core():
 spec=importlib.util.spec_from_file_location('front_edge_safe_core',CORE_PATH)
 mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

def load_safe():
 d=json.loads(SAFE.read_text())
 return {tuple([side,int(sx[2:]),int(sy[2:])]):float(v)
         for label,v in d['candidate']['bias_by_module'].items()
         for side,sx,sy in [label.split('/')]}

def label(k): return f'{k[0]}/sx{k[1]:+d}/sy{k[2]:+d}'

def main():
 core=load_core(); safe=load_safe()
 bpy.ops.wm.open_mainfile(filepath=str(SCENE)); bpy.context.scene.frame_set(241)
 rotors={};yokes={}
 for ob in bpy.data.objects:
  k=core.module_key(ob.name,core.ROTOR_RE)
  if k:rotors[k]=ob
  k=core.module_key(ob.name,core.YOKE_RE)
  if k:yokes[k]=ob
 modules={k:{'rotor':r,'yoke':yokes[k],'initial':0.0 if k[1]>0 else math.pi} for k,r in rotors.items()}
 grouped={k:[] for k in modules}
 for ob in bpy.data.objects:
  if ob.type!='MESH':continue
  rotor=core.ancestor_with_prefix(ob,'YAW_ROTOR_ROOT |')
  yoke=core.ancestor_with_prefix(ob,'PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE |')
  root=rotor or yoke
  if root is None:continue
  k=core.module_key(root.name,core.ROTOR_RE if rotor is not None else core.YOKE_RE)
  grouped[k].append(ob)
 results=[]
 for item in PAIRS:
  kl,kh=item['low'],item['high']; low_meshes=grouped[kl]; high_meshes=grouped[kh]
  cache={}
  eval_count=0
  def free_state(a,b):
   nonlocal eval_count
   key=(round(a*2),round(b*2))
   if key in cache:return cache[key]
   for k,v in ((kl,a),(kh,b)):
    m=modules[k];sx,sy=k[1],k[2]
    m['rotor'].location.z=.083
    m['rotor'].rotation_euler=(0,0,m['initial']+sx*sy*math.radians(v))
    m['yoke'].location.z=.083
   bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
   bounds={}
   for ob in low_meshes+high_meshes:bounds[ob.name]=core.world_bounds_mm(ob,dg)
   bvh_cache={};hits=[]
   for oa in low_meshes:
    for ob in high_meshes:
     if core.aabb_gap_mm(bounds[oa.name],bounds[ob.name])>1e-9:continue
     if oa.name not in bvh_cache:bvh_cache[oa.name]=core.world_bvh(oa,dg)
     if ob.name not in bvh_cache:bvh_cache[ob.name]=core.world_bvh(ob,dg)
     overlap=bvh_cache[oa.name].overlap(bvh_cache[ob.name])
     if overlap:hits.append((oa.name,ob.name,len(overlap)))
   eval_count+=1;cache[key]=(not hits,hits)
   return cache[key]
  start=item['start'];target=item['target']
  if not free_state(*start)[0] or not free_state(*target)[0]:
   raise RuntimeError(f'{item["pair"]}: start or target is not collision free')
  q=deque([start]);prev={start:None};edge_cache={}
  while q:
   cur=q.popleft()
   if cur==target:break
   for nxt in ((cur[0]-2.5,cur[1]),(cur[0]+2.5,cur[1]),(cur[0],cur[1]-2.5),(cur[0],cur[1]+2.5)):
    if nxt[0] not in GRID or nxt[1] not in GRID or nxt in prev:continue
    # Test the complete edge at half-degree increments, not only its endpoints.
    delta=max(abs(nxt[0]-cur[0]),abs(nxt[1]-cur[1]))
    n=max(1,math.ceil(delta/EDGE_STEP))
    edge_ok=True; edge_details=[]
    for j in range(1,n+1):
     a=cur[0]+(nxt[0]-cur[0])*j/n
     b=cur[1]+(nxt[1]-cur[1])*j/n
     ok,hits=free_state(a,b)
     if not ok:
      edge_ok=False;edge_details.append({'a':a,'b':b,'hits':hits[:5]})
      break
    edge_cache[(cur,nxt)]={'clear':edge_ok,'details':edge_details}
    if edge_ok:prev[nxt]=cur;q.append(nxt)
  path=[]
  if target in prev:
   cur=target
   while cur is not None:path.append(cur);cur=prev[cur]
   path.reverse()
  row={'pair':item['pair'],'low_module':label(kl),'high_module':label(kh),
       'start':{'low_sx_deg':start[0],'high_sx_deg':start[1]},
       'target':{'low_sx_deg':target[0],'high_sx_deg':target[1]},
       'grid_step_deg':2.5,'edge_validation_step_deg':EDGE_STEP,
       'evaluated_unique_pair_states':eval_count,'collision_free_state_cache':sum(x[0] for x in cache.values()),
       'path_found':bool(path),'path':[{'low_sx_deg':a,'high_sx_deg':b} for a,b in path],
       'failed_edge_count':sum(not x['clear'] for x in edge_cache.values())}
  results.append(row)
  print(json.dumps(row,ensure_ascii=False),flush=True)
 report={'schema_version':'1.0','status':'FRONT_PAIR_EDGE_SAFE_PATH_SEARCH_COMPLETE',
  'scope':'Frame 241, two front opposing module pairs, all other six modules held at PR #21 safe biases.',
  'grid_angles_deg':GRID,'edge_validation_step_deg':EDGE_STEP,'pairs':results,
  'method':'Breadth-first search on a 2.5-degree two-angle grid; each candidate edge is accepted only after checking every 0.5-degree interpolant using AABB and BVH surface overlap between all 21x21 cross-module mesh pairs.',
  'source_files':{'scene':{'path':str(SCENE.relative_to(ROOT)),'sha256':core.sha256(SCENE)},
   'safe_report':{'path':str(SAFE.relative_to(ROOT)),'sha256':core.sha256(SAFE)},
   'intermodule_core':{'path':str(CORE_PATH.relative_to(ROOT)),'sha256':core.sha256(CORE_PATH)},
   'auditor':{'path':str(Path(__file__).resolve().relative_to(ROOT)),'sha256':core.sha256(Path(__file__).resolve())}},
  'limitations':['Only same-side/same-sy module-pair collisions are checked during path search; other six modules remain at safe-map biases.',
   'Only 0.5-degree angular samples are checked; this is not a continuous exact swept-volume proof.',
   'Static chassis, underbody proxies, same-module interfaces and loads are excluded.']}
 OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8')
 print(json.dumps({'output':str(OUTPUT.relative_to(ROOT)),'all_paths_found':all(r['path_found'] for r in results),
  'paths':{r['pair']:len(r['path']) for r in results}},indent=2),flush=True)

if __name__=='__main__':main()
