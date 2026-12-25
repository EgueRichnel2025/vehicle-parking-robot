#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact collision audit of root M5 bolt shafts against the telescoping stages."""
from __future__ import annotations
import hashlib,importlib.util,json,sys
from pathlib import Path
import bpy,bmesh
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_positive_axial_stop_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_root_m5_fastener_telescope_interference_v1.json'
FRAMES=(1,61,121,181,241)
spec=importlib.util.spec_from_file_location('telescopic_reopen_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py')
helpers=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helpers;spec.loader.exec_module(helpers)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
 module=next(m for m in build['system']['modules'] if m['robot']=='Front' and m['sx']==-1 and m['sy']==-1)
 s1=bpy.data.objects[module['stage1']];s2=bpy.data.objects[module['stage2']]
 role={'ROOT_M5_BOLT_SHAFT':'ROOT_STOP_M5_BOLT_SHAFT','ROOT_M5_HEAD':'ROOT_STOP_M5_LOW_PROFILE_HEAD','ROOT_M5_NUT':'ROOT_STOP_M5_NUT'}
 objects={k:sorted((o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(prefix)),key=lambda o:o.name) for k,prefix in role.items()}
 sleeves=sorted((o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role')=='M5_INTERNAL_CRUSH_SLEEVE_PACKAGING_PROXY'),key=lambda o:o.name)
 rows=[]
 for frame in FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for category,items in objects.items():
   for obj in items:
    for stage in (s1,s2):
     vol=helpers.exact_intersection(obj,stage)
     rows.append({'frame':frame,'category':category,'object':obj.name,'moving_stage':stage.name,'intersection_volume_mm3':round(vol,6),'collision':vol>0.001})
  for obj in sleeves:
   vol=helpers.exact_intersection(obj,s1)
   rows.append({'frame':frame,'category':'CRUSH_SLEEVE_V1','object':obj.name,'moving_stage':s1.name,'intersection_volume_mm3':round(vol,6),'collision':vol>0.001})
 bad=[r for r in rows if r['collision']]
 by={}
 for r in bad:by.setdefault((r['frame'],r['category'],r['moving_stage']),[]).append(r['object'])
 result={'schema_version':'1.0','study':'compact_v2_root_m5_fastener_telescope_interference_v1',
  'status':'ROOT_M5_FASTENERS_INTERFERE_WITH_TELESCOPE' if bad else 'ROOT_M5_FASTENERS_CLEAR_OF_TELESCOPE_AT_SAMPLED_STATES',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'sampled_frames':list(FRAMES),
  'inventory':{k:len(v) for k,v in objects.items()}|{'crush_sleeves':len(sleeves),'exact_boolean_pairs':len(rows),'collision_pairs':len(bad)},
  'moving_members':[s1.name,s2.name],'results':rows,
  'collision_summary':[{'frame':k[0],'category':k[1],'moving_stage':k[2],'objects':v} for k,v in sorted(by.items())],
  'interpretation':{'M5_shaft_axis':'Vertical through the top/bottom walls of the root-beam guide channel.',
   'M5_rows':'The 24 × 30 mm root-local pattern places both bolt rows inside the 40 × 12 mm sliding-guide cavity.',
   'consequence':'Any through-shaft or spacer in the sliding member cross-section blocks Stage 1 in the stowed states. The current M5 root bolt path and internal crush sleeves cannot be treated as telescope-compatible.',
   'not_checked':'No alternative external-only attachment is designed in this audit.'},
  'authorizations':{'current_root_m5_through_bolt_path_telescope_compatible':not bool(bad),
   'positive_axial_stop_selected':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['The five discrete frames are key states, not continuous collision detection.',
    'All root beam, fastener and sleeve objects are proxies.',
    'This is an exact Boolean intersection test against moving stage meshes; no structural capacity is inferred.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'inventory':result['inventory'],'collision_summary':result['collision_summary'],'report':str(REPORT)},indent=2))
if __name__=='__main__':main()
