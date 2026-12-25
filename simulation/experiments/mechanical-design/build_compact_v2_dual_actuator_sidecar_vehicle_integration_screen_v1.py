#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Insert one dual-actuator sidecar into the real front-left arm frame for clearance screening."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.blend'
BASE_REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json'
SIDECAR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.blend'
SIDECAR_REPORT=ROOT/'cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.json'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.json'
PREFIX='FRONT_LEFT_SIDECAR_'
IMPORT_NAMES=(
 'STAGE1_CARRIER','STAGE2_CARRIER',
 'STAGE1_LEADSCREW_SHAFT_D8_ROOT_FIXED','STAGE1_ROOT_MOTOR_ENVELOPE','STAGE1_ROOT_BEARING_A','STAGE1_ROOT_BEARING_B',
 'STAGE1_MOVING_NUT_BLOCK','STAGE1_NUT_BRIDGE','STAGE1_NUT_STANDOFF',
 'STAGE2_LEADSCREW_SHAFT_D8_STAGE1_CARRIED','STAGE2_MOTOR_ENVELOPE_CARRIED_BY_STAGE1',
 'STAGE2_STAGE1_BEARING_A','STAGE2_STAGE1_BEARING_B',
 'STAGE2_MOVING_NUT_BLOCK','STAGE2_NUT_BRIDGE','STAGE2_NUT_STANDOFF')
ROOT_FIXED=('STAGE1_LEADSCREW_SHAFT_D8_ROOT_FIXED','STAGE1_ROOT_MOTOR_ENVELOPE','STAGE1_ROOT_BEARING_A','STAGE1_ROOT_BEARING_B')
POSES={1:(0.0,0.0),61:(-96.0,-96.0),121:(-96.0,-288.0),181:(-96.0,-96.0),241:(0.0,0.0)}

def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def key_linear(obj,frame_values,group):
 for frame,value in frame_values:
  obj.location.x=value
  obj.keyframe_insert(data_path='location',frame=frame,group=group)
 action=obj.animation_data.action;slot=obj.animation_data.action_slot
 for layer in action.layers:
  for strip in layer.strips:
   bag=strip.channelbag(slot) if slot else None
   if bag:
    for fc in bag.fcurves:
     for point in fc.keyframe_points:point.interpolation='LINEAR'

def root_start_transform(beam):
 vertices=[v.co for v in beam.data.vertices]
 mins=[min(float(v[i]) for v in vertices) for i in range(3)]
 maxs=[max(float(v[i]) for v in vertices) for i in range(3)]
 center_y=(mins[1]+maxs[1])/2.0;center_z=(mins[2]+maxs[2])/2.0
 local_start=Vector((mins[0],center_y,center_z))
 world_start=beam.matrix_world@local_start
 basis=beam.matrix_world.to_3x3()
 axes=[(basis@Vector((1,0,0))).normalized(),(basis@Vector((0,1,0))).normalized(),(basis@Vector((0,0,1))).normalized()]
 transform=Matrix.Identity(4)
 for i,axis in enumerate(axes):transform.col[i].xyz=axis
 transform.translation=world_start
 return transform,{'mesh_local_min_mm':[x*1000 for x in mins],'mesh_local_max_mm':[x*1000 for x in maxs],
  'root_start_world_mm':[float(x)*1000 for x in world_start],'axis_x_world':list(axes[0]),'axis_y_world':list(axes[1]),'axis_z_world':list(axes[2])}

def main():
 for p in (BASE,BASE_REPORT,SIDECAR,SIDECAR_REPORT):
  if not p.is_file():raise FileNotFoundError(p)
 base_report=json.loads(BASE_REPORT.read_text());sidecar_report=json.loads(SIDECAR_REPORT.read_text())
 if sha256(BASE)!=base_report['source_scene_sha256'] and sha256(BASE)!=base_report.get('output_scene_sha256'):
  # The base V2 scene report has its own direct hash; this branch protects accidental source drift.
  if sha256(BASE)!=base_report.get('source_scene_sha256'):raise RuntimeError('Base telescope scene hash mismatch')
 if sha256(SIDECAR)!=sidecar_report['output_scene_sha256']:raise RuntimeError('Sidecar source scene hash mismatch')
 bpy.ops.wm.open_mainfile(filepath=str(BASE))
 beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'];rotor=beam.parent
 if rotor is None:raise RuntimeError('Front-left yaw rotor parent was not found')
 transform,datum=root_start_transform(beam)
 # Load only actuators and carriers; retain the original vehicle and its actual telescopic members.
 with bpy.data.libraries.load(str(SIDECAR),link=False) as (data_from,data_to):
  available=set(data_from.objects)
  missing=[name for name in IMPORT_NAMES if name not in available]
  if missing:raise RuntimeError(f'Missing sidecar source objects: {missing}')
  data_to.objects=list(IMPORT_NAMES)
 imported=[obj for obj in data_to.objects if obj is not None]
 if len(imported)!=len(IMPORT_NAMES):raise RuntimeError('Not all sidecar objects loaded')
 col=bpy.data.collections.new('95 | Front-left independent dual actuator sidecar integration screen');bpy.context.scene.collection.children.link(col)
 for obj in imported:col.objects.link(obj)
 # Preserve source hierarchy and transform only its two carriers and root-fixed pieces into the arm datum.
 objects={obj.name:obj for obj in imported}
 for name in IMPORT_NAMES:
  obj=objects[name]
  if obj.parent is not None:continue
  old_world=obj.matrix_world.copy()
  obj.parent=rotor;obj.matrix_parent_inverse=Matrix.Identity(4)
  obj.matrix_world=transform@old_world
 for obj in imported:obj.name=PREFIX+obj.name;obj['integration_module']='Front_left';obj['study_status']='VEHICLE_CLEARANCE_SCREEN_ONLY_NOT_RELEASED'
 s1=objects['STAGE1_CARRIER'];s2=objects['STAGE2_CARRIER']
 bpy.context.view_layer.update()
 base_s1=float(s1.location.x);base_s2=float(s2.location.x)
 key_linear(s1,[(f,base_s1+a*0.001) for f,(a,b) in POSES.items()],'Stage 1 sidecar carriage')
 key_linear(s2,[(f,base_s2+b*0.001) for f,(a,b) in POSES.items()],'Stage 2 sidecar carriage')
 scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=241;scene.frame_set(1);bpy.context.view_layer.update()
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 data={
  'schema_version':'1.0','study':'compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1',
  'status':'FRONT_LEFT_DUAL_ACTUATOR_SIDECAR_INSERTED_PENDING_FULL_SWEEP_CLEARANCE_SCREEN',
  'base_scene':str(BASE.relative_to(ROOT)),'base_scene_sha256':sha256(BASE),
  'sidecar_source_scene':str(SIDECAR.relative_to(ROOT)),'sidecar_source_scene_sha256':sha256(SIDECAR),
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha256(OUTPUT),
  'module':'Front_-1_-1','wheel_side':'Left','rotor':rotor.name,'root_beam':beam.name,
  'imported_object_count':len(imported),'imported_objects':[obj.name for obj in imported],
  'root_beam_datum':datum,'sidecar_root_start_translation_in_rotor_frame_mm':[base_s1*1000, float(s1.location.y)*1000,float(s1.location.z)*1000],
  'stage_pose_schedule':{str(f):{'stage1_mm':a,'stage2_absolute_mm':b,'stage2_relative_mm':b-a} for f,(a,b) in POSES.items()},
  'expected_external_envelope_from_sidecar_report':sidecar_report['geometry_mm'],
  'authorizations':{'full_vehicle_clearance_passed':False,'actuator_design_selected':False,'loaded_motion_authorized':False,
                    'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Only the front-left arm receives sidecar actuators; the other seven modules remain the V2 reference design.',
   'The original root beam, Stage 1 and Stage 2 geometry are retained from the complete V2 scene; actuator hardware is overlaid as study proxies.',
   'Screw shafts are smooth Ø8 mm envelope cylinders; motors, bearings, nuts and brackets are boxes.',
   'No screw torque, buckling, bearings, motor sizing, flexible harness, electrical architecture or synchronization is designed.',
   'This variant is an integration screen only, not a new vehicle assembly or a manufacturing design.'],
  'outputs':{'builder':'simulation/experiments/mechanical-design/build_compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.py','scene':str(OUTPUT.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT))}}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',data['status'],'OBJECTS',len(imported),'ROOT_DATUM',datum)
 print('CARRIERS',base_s1,base_s2,'POSES',data['stage_pose_schedule'])
 print('SCENE',OUTPUT,'REPORT',REPORT)
if __name__=='__main__':main()
