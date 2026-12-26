#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact Boolean intersection audit of internal M5 sleeves against moving Stage 1."""
from __future__ import annotations
import hashlib,json,importlib.util,sys
from pathlib import Path
import bpy,bmesh
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_m5_crush_sleeve_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_telescope_interference_v1.json'
FRAMES=(1,61,121,181,241)
spec=importlib.util.spec_from_file_location('telescopic_reopen_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py')
helpers=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helpers;spec.loader.exec_module(helpers)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exact_intersection_mm3(a,b):
 tmp=bpy.data.objects.new('_TEMP_M5_SLEEVE_STAGE_INTERSECTION',a.data.copy());bpy.context.scene.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new('_TEMP_M5_SLEEVE_STAGE_BOOLEAN','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=tmp;tmp.select_set(True);bpy.context.view_layer.update();res=bpy.ops.object.modifier_apply(modifier=mod.name);tmp.select_set(False)
 if 'FINISHED' not in res:
  mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
  if mesh.users==0:bpy.data.meshes.remove(mesh)
  raise RuntimeError(f'Boolean failed: {a.name} / {b.name}')
 bm=bmesh.new();bm.from_mesh(tmp.data);vol=abs(float(bm.calc_volume(signed=True)))*abs(float(tmp.matrix_world.to_3x3().determinant()))*1e9;bm.free()
 mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if mesh.users==0:bpy.data.meshes.remove(mesh)
 return vol

def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
 module=next(m for m in build['system']['modules'] if m['robot']=='Front' and m['sx']==-1 and m['sy']==-1)
 stage1=bpy.data.objects[module['stage1']];stage2=bpy.data.objects[module['stage2']]
 sleeves=sorted((o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role')=='M5_INTERNAL_CRUSH_SLEEVE_PACKAGING_PROXY'),key=lambda o:o.name)
 rows=[]
 for frame in FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for sleeve in sleeves:
   for moving in (stage1,stage2):
    v=exact_intersection_mm3(sleeve,moving)
    rows.append({'frame':frame,'sleeve':sleeve.name,'moving_member':moving.name,
      'intersection_volume_mm3':round(v,6),'collision':v>0.001})
 collision_rows=[r for r in rows if r['collision']]
 grouped={}
 for r in collision_rows:
  key=(r['moving_member'],r['frame']);grouped.setdefault(key,[]).append(r['sleeve'])
 result={'schema_version':'1.0','study':'compact_v2_distal_reeving_m5_crush_sleeve_telescope_interference_v1',
  'status':'M5_CRUSH_SLEEVES_INTERFERE_WITH_MOVING_TELESCOPE' if collision_rows else 'M5_CRUSH_SLEEVES_CLEAR_OF_MOVING_TELESCOPE_AT_SAMPLED_STATES',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'sampled_frames':list(FRAMES),
  'inventory':{'sleeves':len(sleeves),'moving_members_checked':[stage1.name,stage2.name],
    'exact_boolean_pairs':len(rows),'collision_pairs':len(collision_rows)},
  'results':rows,'collision_summary':[{'moving_member':k[0],'frame':k[1],'sleeves':v} for k,v in sorted(grouped.items())],
  'interpretation':{'sleeves_are_fixed_to_yaw_rotor':True,
    'stage1_slides_through_the_40x12mm_root_guide_channel':True,
    'collision_implication':'Any positive exact Boolean intersection means the sleeve bridges the cavity but intrudes into the telescoping member envelope; this package cannot be used without relocating or locally relieving the moving stage.',
    'sample_scope':'Five key states only. This is a discrete exact-geometry screen, not continuous collision detection.'},
  'authorizations':{'sleeve_variant_compatible_with_telescope':False if collision_rows else True,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['The source sleeve and telescope remain proxies, not measured hardware.',
    'Only five key frames are tested; continuous collision between frames is not screened.',
    'No structural or tolerance qualification is included.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'inventory':result['inventory'],'collision_summary':result['collision_summary'],
  'max_intersection_mm3':max((r['intersection_volume_mm3'] for r in rows),default=0),'report':str(REPORT)},indent=2))
if __name__=='__main__':main()
