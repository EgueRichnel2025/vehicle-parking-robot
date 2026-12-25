#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Insert one paired cable reeving set and simultaneous telescope motion into the full V2 vehicle scene."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.blend'
BASE_REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json'
CABLE_SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_differential_cable_reeving_study_v1.blend'
CABLE_REPORT=ROOT/'cad/reports/robot/compact_v2_telescopic_differential_cable_reeving_study_v1.json'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.json'
PREFIX='FRONT_LEFT_CABLE_REEVING_'
POSES={1:(0.0,0.0),61:(48.0,144.0),121:(96.0,288.0),181:(48.0,144.0),241:(0.0,0.0)}
SOURCE_COL='FULLY_EXTENDED | full extension'
CABLE_TRACK_VERTICAL_OFFSET_MM=-12.0


def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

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
 return transform,{'root_start_world_mm':[float(x)*1000 for x in world_start],
  'axis_x_world':list(axes[0]),'axis_y_world':list(axes[1]),'axis_z_world':list(axes[2]),
  'beam_local_mesh_min':mins,'beam_local_mesh_max':maxs}

def set_linear_keys(obj,values,group):
 obj.animation_data_clear()
 for frame,value in values:
  obj.location.x=float(value)*0.001
  obj.keyframe_insert(data_path='location',frame=frame,group=group)
 action=obj.animation_data.action;slot=obj.animation_data.action_slot
 for layer in action.layers:
  for strip in layer.strips:
   bag=strip.channelbag(slot) if slot else None
   if bag:
    for fc in bag.fcurves:
     for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def set_pin_cycle(pin, values):
 pin.animation_data_clear()
 for frame,y_mm in values:
  pin.location.y=float(y_mm)*0.001
  pin.keyframe_insert(data_path='location',frame=frame,group='Mechanical lock pin | cable-coupled stroke')
 action=pin.animation_data.action;slot=pin.animation_data.action_slot
 for layer in action.layers:
  for strip in layer.strips:
   bag=strip.channelbag(slot) if slot else None
   if bag:
    for fc in bag.fcurves:
     for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def main():
 for p in (BASE,BASE_REPORT,CABLE_SCENE,CABLE_REPORT):
  if not p.is_file():raise FileNotFoundError(p)
 base_report=json.loads(BASE_REPORT.read_text());cable_report=json.loads(CABLE_REPORT.read_text())
 if sha256(CABLE_SCENE)!=cable_report['output_scene_sha256']:raise RuntimeError('Cable study scene hash mismatch')
 bpy.ops.wm.open_mainfile(filepath=str(BASE))
 beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'];rotor=beam.parent
 if rotor is None:raise RuntimeError('Front-left yaw rotor parent missing')
 stage1=bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1']
 stage2=bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']
 transform,datum=root_start_transform(beam)
 # Replace only the selected front-left module motion with the simultaneous 3:1 cable law.
 set_linear_keys(stage1,[(f,x1) for f,(x1,x2) in POSES.items()],'Stage 1 | cable-coupled simultaneous motion')
 set_linear_keys(stage2,[(f,x2) for f,(x1,x2) in POSES.items()],'Stage 2 | cable-coupled simultaneous motion')
 # Re-time the existing mechanical cross-pins for the simultaneous cable cycle.
 # Pins engage only in the fully nested and fully extended end states.
 pin_schedule=[]
 beam_y=float(beam.location.y)*1000.0
 for pin in [o for o in bpy.data.objects if o.get('topology_role') in {'OUTER_STAGE_REMOVABLE_CROSS_PIN','INNER_STAGE_REMOVABLE_CROSS_PIN'} and 'Front | sx-1 sy-1' in o.name]:
  token=pin.name.split(' |')[0]
  sign=1.0 if token.rsplit('_',1)[-1]=='+1' else -1.0
  if 'OUTER_STAGE_STOWED' in token:
   nominal=beam_y+sign*27.0;withdraw=13.0;inserted_frames={1,241};station='OUTER_STAGE_STOWED'
  elif 'OUTER_STAGE_DEPLOYED' in token:
   nominal=beam_y+sign*27.0;withdraw=13.0;inserted_frames={121};station='OUTER_STAGE_DEPLOYED'
  elif 'INNER_STAGE_NESTED' in token:
   nominal=beam_y+sign*18.5;withdraw=10.0;inserted_frames={1,241};station='INNER_STAGE_NESTED'
  elif 'INNER_STAGE_EXTENDED' in token:
   nominal=beam_y+sign*18.5;withdraw=10.0;inserted_frames={121};station='INNER_STAGE_EXTENDED'
  else:
   raise RuntimeError(f'Unclassified front-left lock pin: {pin.name}')
  values=[]
  for frame in (1,61,121,181,241):
   inserted=frame in inserted_frames
   values.append((frame,nominal+(0.0 if inserted else sign*withdraw)))
  set_pin_cycle(pin,values)
  pin_schedule.append({'pin':pin.name,'station':station,'inserted_frames':sorted(inserted_frames),'positions_local_y_mm':[{'frame':f,'y_mm':y} for f,y in values]})
 if len(pin_schedule)!=8:raise RuntimeError(f'Expected eight front-left lock pin shafts, got {len(pin_schedule)}')
 # Import only the cable/sheave/anchor geometry from the standalone full-extension pose. The real vehicle arm members remain authoritative.
 with bpy.data.libraries.load(str(CABLE_SCENE),link=False) as (data_from,data_to):
  candidates=[n for n in data_from.objects if n.startswith('FULLY_EXTENDED_') and
              not n.startswith(('FULLY_EXTENDED_ROOT_BEAM','FULLY_EXTENDED_STAGE1','FULLY_EXTENDED_STAGE2'))]
  data_to.objects=candidates
 imported=[o for o in data_to.objects if o is not None]
 if len(imported)!=len(candidates):raise RuntimeError('Not all cable components imported')
 col=bpy.data.collections.new('95 | Front-left antagonistic differential cable reeving | full-extension display');bpy.context.scene.collection.children.link(col)
 for obj in imported:col.objects.link(obj)
 for obj in imported:
  old=obj.matrix_world.copy();obj.parent=rotor;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_world=transform@old
  obj.name=PREFIX+obj.name.replace('FULLY_EXTENDED_','')
  obj['integration_module']='Front_-1_-1';obj['geometry_pose']='FULL_EXTENSION_STATIC_DISPLAY_ONLY';obj['study_status']='VEHICLE_CLEARANCE_SCREEN_ONLY_NOT_RELEASED'
 scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=241;scene.frame_set(121);bpy.context.view_layer.update()
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 data={
  'schema_version':'1.0','study':'compact_v2_telescopic_cable_reeving_vehicle_integration_v1',
  'status':'FRONT_LEFT_PAIRED_CABLE_REEVING_INSERTED_SIMULTANEOUS_MOTION_PENDING_CLEARANCE_SCREEN',
  'base_scene':str(BASE.relative_to(ROOT)),'base_scene_sha256':sha256(BASE),
  'cable_study_scene':str(CABLE_SCENE.relative_to(ROOT)),'cable_study_scene_sha256':sha256(CABLE_SCENE),
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha256(OUTPUT),
  'module':'Front_-1_-1','rotor':rotor.name,'root_beam':beam.name,
  'root_beam_datum':datum,'imported_cable_component_count':len(imported),
  'imported_cable_components':[o.name for o in imported],'retimed_lock_pin_count':len(pin_schedule),'retimed_lock_pin_schedule':pin_schedule,
  'lock_pin_inserted_frames':{'stowed_and_nested':[1,241],'fully_deployed':[121],'withdrawn_during_motion':[61,181]},
  'simultaneous_stage_schedule':{str(f):{'stage1_mm':x1,'stage2_absolute_mm':x2,'stage2_relative_mm':x2-x1} for f,(x1,x2) in POSES.items()},
  'cable_geometry_display_pose':'FULLY_EXTENDED_ONLY_STATIC; validator will reconstruct dynamic cable paths at each sample',
  'default_scene_frame':121,
  'cable_track_vertical_offset_mm_in_root_rotor_frame':CABLE_TRACK_VERTICAL_OFFSET_MM,
  'authorizations':{'cable_kinematic_architecture_selected':False,'wire_rope_selected':False,'sheaves_selected':False,
    'anchors_and_tensioners_designed':False,'stage1_actuator_selected':False,'full_vehicle_clearance_passed':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':[
   'Only the front-left arm uses simultaneous 3:1 cable-coupled motion; seven other arms retain their original sequential reference animation.',
   'The imported cable meshes are static full-extension display geometry; continuous cable motion is reconstructed by the validator, not animated in the saved scene.',
   'The original front-left cross-pins are retained and re-timed to engage at the fully nested and fully deployed end poses; no independent pin actuator/interlock is modelled.',
   'The full vehicle scene still contains conceptual underbody/suspension proxies, not physical scan geometry.',
   'No Stage-1 actuator, wire-rope selection, sheave bearing, cable preload/tensioner, structural load or fault-safe retention design is included.',
   'No loaded motion, vehicle lifting or manufacturing release is authorized.',
  ],
  'outputs':{'builder':'simulation/experiments/mechanical-design/build_compact_v2_telescopic_cable_reeving_vehicle_integration_v1.py',
             'scene':str(OUTPUT.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT))}}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',data['status'],'IMPORTED',len(imported),'RETIMED_PINS',len(pin_schedule),'ROOT_DATUM',datum)
 print('SCENE',OUTPUT,'REPORT',REPORT)
if __name__=='__main__':main()
