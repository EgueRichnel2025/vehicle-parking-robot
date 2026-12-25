#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact collision screen for the external root clamp against Stage 1/2 travel."""
from __future__ import annotations
import hashlib,importlib.util,json,sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_root_clamp_telescope_clearance_v1.json'
FRAMES=(1,61,121,181,241)
spec=importlib.util.spec_from_file_location('telescope_clamp_collision_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py')
helpers=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helpers;spec.loader.exec_module(helpers)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
 stage1=bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1']
 stage2=bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']
 clamp_objs=sorted((o for o in bpy.data.objects if o.type=='MESH' and o.get('study_status')=='ROOT_CLAMP_INTERFACE_PACKAGING_STUDY_ONLY_NOT_RELEASED'),key=lambda o:o.name)
 # Exclude temporary cutters if any; only saved named clamp components count.
 clamp_objs=[o for o in clamp_objs if not o.name.startswith('TEMP')]
 rows=[]
 for frame in FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for obj in clamp_objs:
   for stage in (stage1,stage2):
    volume=helpers.exact_intersection(obj,stage)
    rows.append({'frame':frame,'clamp_object':obj.name,'topology_role':obj.get('topology_role'),
      'moving_stage':stage.name,'intersection_volume_mm3':round(volume,6),'collision':volume>0.001})
 bad=[r for r in rows if r['collision']]
 worst=max(rows,key=lambda r:r['intersection_volume_mm3']) if rows else None
 summary=[]
 for frame in FRAMES:
  at=[r for r in bad if r['frame']==frame]
  summary.append({'frame':frame,'collision_pair_count':len(at),'objects':[r['clamp_object'] for r in at]})
 result={'schema_version':'1.0','study':'compact_v2_external_root_clamp_telescope_clearance_v1',
  'status':'EXTERNAL_ROOT_CLAMP_CLEAR_OF_MOVING_TELESCOPE_AT_SAMPLED_STATES' if not bad else 'EXTERNAL_ROOT_CLAMP_INTERFERES_WITH_MOVING_TELESCOPE',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'sampled_frames':list(FRAMES),
  'inventory':{'external_root_clamp_meshes':len(clamp_objs),'moving_members':2,'exact_boolean_pairs':len(rows),'collision_pairs':len(bad)},
  'frame_summary':summary,'worst_pair':worst,'results':rows,
  'interpretation':{'architecture':'Clamp caps/cheeks remain outside the telescoping member guide channel; its four M6 bolts are in outboard rows.',
    'implication':'If every exact Boolean pair has zero intersection, the external clamp envelope is a feasible packaging direction for further positive axial-stop design.',
    'scope':'Five key animation states checked. The clamp supports and cables, actual yaw path and continuous motion between samples are not included.'},
  'authorizations':{'external_clamp_packaging_compatible_at_sampled_states':not bool(bad),
    'positive_axial_retention_designed':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Source clamp and moving stages are study-only geometry proxies.',
    'No dynamic yaw, continuous collision, loads, fastener strength, clamp capacity or structural release are assessed.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'inventory':result['inventory'],'frame_summary':summary,
  'worst_pair':worst,'report':str(REPORT)},indent=2))
if __name__=='__main__':main()
