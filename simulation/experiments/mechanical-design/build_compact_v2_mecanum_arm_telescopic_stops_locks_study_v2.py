#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add captive hard stops, removable cross-pin locks and a 3:1 drive law concept."""
from __future__ import annotations
import hashlib, importlib.util, json, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[3]
MM=0.001
SOURCE_SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.blend'
SOURCE_REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.json'
SOURCE_VALIDATION=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1_validation.json'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json'
RENDER_DIR=ROOT/'assets/renders/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2'

STAGE_LENGTH_MM=261.0
STAGE1_STROKE_MM=96.0
STAGE2_RELATIVE_STROKE_MM=192.0
STAGE2_ABSOLUTE_STROKE_MM=STAGE1_STROKE_MM+STAGE2_RELATIVE_STROKE_MM
ROOT_COLLAR_CENTER_MM=59.0
ROOT_REAR_STOP_FACE_MM=56.0
ROOT_FRONT_STOP_FACE_MM=158.0
INNER_COLLAR_CENTER_MM=17.0
INNER_REAR_STOP_FACE_MM=15.0
INNER_FRONT_STOP_FACE_MM=213.0
OUTER_COLLAR_DIMS_MM=(6.0,38.0,10.0)
INNER_COLLAR_DIMS_MM=(6.0,26.0,4.5)
OUTER_STOP_APERTURE_MM=(36.0,8.0)
INNER_STOP_LUGS_MM=(2.0,3.0,3.0)
ROOT_LOCK_PIN_MM=4.0
INNER_LOCK_PIN_MM=3.0
FRAMES={'stowed':1,'stage1_extended':61,'fully_extended':121,'stage2_retracted':181,'fully_retracted':241}

spec=importlib.util.spec_from_file_location('telescopic_geometry',ROOT/'simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py')
geom=importlib.util.module_from_spec(spec);sys.modules[spec.name]=geom;spec.loader.exec_module(geom)

def sha256(path:Path)->str:
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def cylinder_y_mesh(name,length_mm,diameter_mm):
 return mesh_cylinder_between_mm(name,(0.0,-length_mm/2.0,0.0),(0.0,length_mm/2.0,0.0),diameter_mm)

def mesh_cylinder_between_mm(name,p0,p1,diameter_mm,segments=96):
 a=Vector(p0)*MM;b=Vector(p1)*MM;axis=b-a;length=axis.length
 if length<=1e-9:raise ValueError('Cylinder segment has zero length')
 quat=axis.normalized().to_track_quat('Z','Y');radius=diameter_mm*MM/2.0;center=(a+b)/2.0;verts=[]
 for z in (-length/2.0,length/2.0):
  for i in range(segments):
   theta=2.0*3.141592653589793*i/segments;local=Vector((radius*__import__('math').cos(theta),radius*__import__('math').sin(theta),z));verts.append(tuple(center+quat@local))
 faces=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]
 for i in range(segments):
  j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(verts,[],faces);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update();return mesh

def add_boolean(target,cutter_mesh,name,rotor,operation='DIFFERENCE'):
 geom.add_boolean(target,cutter_mesh,name,rotor.matrix_world,operation)

def union_box(target,name,center,dims,rotor):
 add_boolean(target,geom.mesh_box(name,center,dims),name,rotor,'UNION')

def extend_telescopic_member(obj,name,beam_y,center_z,rotor,collection,material,outer_dims,inner_dims=None):
 verts=[v.co for v in obj.data.vertices];end=max(v.x for v in verts)*1000.0
 segment_length=2.2;center_x=end+1.0
 ext=geom.object_from_mesh(name,geom.mesh_box(name,(center_x,beam_y,center_z),(segment_length,*outer_dims)),
  collection,material,'TELESCOPIC_MEMBER_EXTENSION_PROXY',nominal_dimensions_mm=[segment_length,*outer_dims],study_only=True,physical_part=False)
 ext.parent=rotor;ext.matrix_parent_inverse=Matrix.Identity(4);ext.location=(0,0,0)
 if inner_dims is not None:
  add_boolean(ext,geom.mesh_box(name+'_CHANNEL',(center_x,beam_y,center_z),(segment_length+0.2,*inner_dims)),name+'_CUT_CHANNEL',rotor,'DIFFERENCE')
 mesh=ext.data;geom.add_boolean(obj,mesh,name+'_FUSE_TO_MEMBER',rotor.matrix_world,'UNION')
 bpy.data.objects.remove(ext,do_unlink=True)
 if mesh.users==0:bpy.data.meshes.remove(mesh)

def cut_cyl_y(target,name,x,y0,y1,z,diameter,rotor):
 cutter=mesh_cylinder_between_mm(name,(x,y0,z),(x,y1,z),diameter)
 add_boolean(target,cutter,name,rotor,'DIFFERENCE')

def make_root_stop_ring(beam,rotor,collection,material,name,cx,beam_y,beam_z):
 center_z=beam_z-1.0
 ring=geom.object_from_mesh(name,geom.mesh_box(name,(cx,beam_y,center_z),(4.0,42.0,14.0)),collection,material,'TELESCOPIC_ROOT_HARD_STOP_RING',
  nominal_dimensions_mm=[4.0,42.0,14.0],opening_mm=list(OUTER_STOP_APERTURE_MM),study_only=True,physical_part=False)
 ring.parent=rotor;ring.matrix_parent_inverse=Matrix.Identity(4);ring.location=(0,0,0)
 aperture=geom.mesh_box(name+'_APERTURE',(cx,beam_y,beam_z-2.0),(4.2,*OUTER_STOP_APERTURE_MM))
 geom.add_boolean(ring,aperture,name+'_CUT_APERTURE',rotor.matrix_world,'DIFFERENCE')
 ring_mesh=ring.data
 geom.add_boolean(beam,ring_mesh,name+'_FUSE_TO_ROOT_BEAM',rotor.matrix_world,'UNION')
 bpy.data.objects.remove(ring,do_unlink=True)
 if ring_mesh.users==0:bpy.data.meshes.remove(ring_mesh)

def add_lock_pin(name,parent,collection,material,x,y,z,diameter,length,keys,role):
 mesh=cylinder_y_mesh(name,length,diameter)
 pin=geom.object_from_mesh(name,mesh,collection,material,role,
  nominal_diameter_mm=diameter,nominal_shaft_length_mm=length,retention_type='removable transverse lock pin',
  study_only=True,physical_part=False,dimensioned_for_fabrication=False)
 pin.parent=parent;pin.matrix_parent_inverse=Matrix.Identity(4)
 pin.location=(x*MM,y*MM,z*MM)
 # A larger captive head is a separate child and follows the shaft through the release motion.
 head_d=max(6.0,diameter*1.8)
 hmesh=cylinder_y_mesh(name+'_HEAD',2.0,head_d)
 head=geom.object_from_mesh(name+'_HEAD',hmesh,collection,material,'TELESCOPIC_LOCK_PIN_HEAD_PROXY',
  nominal_diameter_mm=head_d,nominal_thickness_mm=2.0,study_only=True,physical_part=False)
 head.parent=pin;head.matrix_parent_inverse=Matrix.Identity(4)
 sign=1.0 if y>=0 else -1.0
 head.location=(0.0,sign*(length/2.0+0.6)*MM,0.0)
 for frame,offset in keys:
  pin.location=(x*MM,(y+offset)*MM,z*MM)
  pin.keyframe_insert(data_path='location',frame=frame,group='REMOVABLE_LOCK_PIN')
 action=pin.animation_data.action if pin.animation_data else None
 if action:
  curves=list(action.fcurves) if hasattr(action,'fcurves') else []
  if not curves and hasattr(action,'layers'):
   for layer in action.layers:
    for strip in layer.strips:
     for bag in strip.channelbags:curves.extend(list(bag.fcurves))
  for fc in curves:
   for kp in fc.keyframe_points:kp.interpolation='CONSTANT'
   fc.update()
 return pin,head

def main():
 for p in (SOURCE_SCENE,SOURCE_REPORT,SOURCE_VALIDATION):
  if not p.is_file():raise FileNotFoundError(p)
 src=json.loads(SOURCE_REPORT.read_text(encoding='utf-8'));srcval=json.loads(SOURCE_VALIDATION.read_text(encoding='utf-8'))
 if not srcval['all_checks_passed']:raise RuntimeError('Source telescopic sweep validation does not pass')
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE));scene=bpy.context.scene
 collection=bpy.data.collections.new('13 | Mechanical stops, captive collars and cross-pin locks')
 scene.collection.children.link(collection)
 stopmat=geom.make_material('TELESCOPIC | Stop and keeper steel',(0.22,0.28,0.34,1.0),0.7)
 pinmat=geom.make_material('TELESCOPIC | Lock pin bright steel',(0.72,0.76,0.80,1.0),0.78)
 records=[];all_pins=[];all_heads=[];root_ring_count=0;inner_stop_lug_count=0
 for m in src['system']['modules']:
  robot=m['robot'];sx=int(m['sx']);sy=int(m['sy']);rotor=bpy.data.objects[m['rotor']]
  beam=bpy.data.objects[m['arm_beam']];stage1=bpy.data.objects[m['stage1']];stage2=bpy.data.objects[m['stage2']]
  # The source beam mesh is a scaled unit box; its local object transform carries
  # the actual centre in rotor coordinates. Read its object location, not raw vertices.
  beam_y=float(beam.location.y)*1000.0
  beam_z=float(beam.location.z)*1000.0
  stage1_z=beam_z-2.0;stage2_z=beam_z-2.5
  extend_telescopic_member(stage1,f'STAGE1_2MM_LENGTH_EXTENSION | {robot} | sx{sx:+d} sy{sy:+d}',beam_y,stage1_z,rotor,collection,stopmat,(34.0,7.0),(28.0,5.5))
  extend_telescopic_member(stage2,f'STAGE2_2MM_LENGTH_EXTENSION | {robot} | sx{sx:+d} sy{sy:+d}',beam_y,stage2_z,rotor,collection,stopmat,(22.0,3.0),None)

  # The root has two captured stop rings. The 34x7 moving section passes through
  # 36x8 apertures; the 38x10 collar is physically too large to pass either ring.
  for name,cx in [('REAR',54.0),('FRONT',160.0)]:
   make_root_stop_ring(beam,rotor,collection,stopmat,
    f'ROOT_CAPTURED_STOP_RING_{name} | {robot} | sx{sx:+d} sy{sy:+d}',cx,beam_y,beam_z)
   root_ring_count+=1
  outer_collar_center=ROOT_COLLAR_CENTER_MM
  union_box(stage1,f'OUTER_STAGE_CAPTURE_COLLAR | {robot} | sx{sx:+d} sy{sy:+d}',
   (outer_collar_center,beam_y,beam_z-1.0),OUTER_COLLAR_DIMS_MM,rotor)
  # Preserve the inner-stage guide passage through the enlarged capture collar.
  cut_collar_channel=geom.mesh_box(f'OUTER_COLLAR_INNER_STAGE_PASSAGE | {robot} | sx{sx:+d} sy{sy:+d}',
   (outer_collar_center,beam_y,stage1_z),(OUTER_COLLAR_DIMS_MM[0]+0.2,28.0,5.5))
  add_boolean(stage1,cut_collar_channel,f'CUT_OUTER_COLLAR_INNER_STAGE_PASSAGE | {robot} | sx{sx:+d} sy{sy:+d}',rotor,'DIFFERENCE')
  # Root-side transverse bores and the matching bore in the moving collar.
  cut_cyl_y(beam,f'ROOT_LOCK_BORE_STOWED | {robot} | sx{sx:+d} sy{sy:+d}',
   ROOT_COLLAR_CENTER_MM,beam_y-35.0,beam_y+35.0,stage1_z,4.5,rotor)
  cut_cyl_y(beam,f'ROOT_LOCK_BORE_DEPLOYED | {robot} | sx{sx:+d} sy{sy:+d}',
   ROOT_COLLAR_CENTER_MM+STAGE1_STROKE_MM,beam_y-35.0,beam_y+35.0,stage1_z,4.5,rotor)
  cut_cyl_y(stage1,f'OUTER_COLLAR_LOCK_BORE | {robot} | sx{sx:+d} sy{sy:+d}',
   outer_collar_center,beam_y-35.0,beam_y+35.0,stage1_z,4.5,rotor)

  # Two pairs of internal shoulders retain the stage-2 collar at both travel ends.
  # They leave the 22x3 moving member a 1mm lateral clearance in the 28x5.5 channel.
  for label,cx in [('REAR',13.0),('FRONT',213.0)]:
   for sign in (-1,1):
    y=beam_y+sign*13.5
    union_box(stage1,f'INNER_STAGE_HARD_STOP_{label}_{sign:+d} | {robot} | sx{sx:+d} sy{sy:+d}',
     (cx,y,stage2_z),INNER_STOP_LUGS_MM,rotor)
    inner_stop_lug_count+=1
  inner_collar_center=INNER_COLLAR_CENTER_MM
  union_box(stage2,f'INNER_STAGE_CAPTURE_COLLAR | {robot} | sx{sx:+d} sy{sy:+d}',
   (inner_collar_center,beam_y,stage2_z),INNER_COLLAR_DIMS_MM,rotor)
  # Stage-1 guide walls and the inner collar share two lock-bore stations:
  # 17mm for fully nested; 209mm for the 192mm relative extension.
  for label,x in [('STOWED',18.0),('DEPLOYED',18.0+STAGE2_RELATIVE_STROKE_MM)]:
   cut_cyl_y(stage1,f'INNER_STAGE_LOCK_BORE_{label} | {robot} | sx{sx:+d} sy{sy:+d}',
    x,beam_y-25.0,beam_y+25.0,stage2_z,3.5,rotor)
  cut_cyl_y(stage2,f'INNER_COLLAR_LOCK_BORE | {robot} | sx{sx:+d} sy{sy:+d}',
   inner_collar_center,beam_y-25.0,beam_y+25.0,stage2_z,3.5,rotor)

  # Stage-1 locking pins: stowed station x=59; extended station x=155.
  module_pins=[]
  for station,x,keys in (
   ('STOWED',ROOT_COLLAR_CENTER_MM,[(1,0),(2,13),(240,13),(241,0)]),
   ('DEPLOYED',ROOT_COLLAR_CENTER_MM+STAGE1_STROKE_MM,[(1,13),(60,13),(61,0),(181,0),(182,13),(241,13)]),
  ):
   for sign in (-1,1):
    pin,head=add_lock_pin(f'OUTER_STAGE_{station}_LOCK_PIN_{sign:+d} | {robot} | sx{sx:+d} sy{sy:+d}',
     rotor,collection,pinmat,x,beam_y+sign*27.0,stage1_z,ROOT_LOCK_PIN_MM,22.0,
     [(f,sign*offset) for f,offset in keys],'OUTER_STAGE_REMOVABLE_CROSS_PIN')
    all_pins.append(pin.name);all_heads.append(head.name);module_pins.append(pin.name)
  # Stage-2 locking pins are carried by stage 1, so they remain aligned as the
  # complete outer member moves relative to the vehicle.
  for station,x,keys in (
   ('NESTED',INNER_COLLAR_CENTER_MM,[(1,0),(62,0),(63,10),(180,10),(181,0),(241,0)]),
   ('EXTENDED',INNER_COLLAR_CENTER_MM+STAGE2_RELATIVE_STROKE_MM,[(1,10),(120,10),(121,0),(122,10),(241,10)]),
  ):
   for sign in (-1,1):
    pin,head=add_lock_pin(f'INNER_STAGE_{station}_LOCK_PIN_{sign:+d} | {robot} | sx{sx:+d} sy{sy:+d}',
     stage1,collection,pinmat,x,beam_y+sign*18.5,stage2_z,INNER_LOCK_PIN_MM,17.0,
     [(f,sign*offset) for f,offset in keys],'INNER_STAGE_REMOVABLE_CROSS_PIN')
    all_pins.append(pin.name);all_heads.append(head.name);module_pins.append(pin.name)

  records.append({'robot':robot,'sx':sx,'sy':sy,'wheel_side':m.get('wheel_side','Right' if sy==1 else 'Left'),'arm_beam':beam.name,'stage1':stage1.name,'stage2':stage2.name,'distal_bracket':bpy.data.objects[m['distal_bracket']].name,
   'root_stop_rings':2,'root_stop_ring_outer_mm':[4.0,42.0,14.0],
   'root_stop_ring_aperture_mm':list(OUTER_STOP_APERTURE_MM),
   'outer_capture_collar':{'center_x_mm':ROOT_COLLAR_CENTER_MM,'dimensions_mm':list(OUTER_COLLAR_DIMS_MM),
    'stowed_interval_mm':[ROOT_COLLAR_CENTER_MM-2.0,ROOT_COLLAR_CENTER_MM+2.0],
    'extended_interval_mm':[ROOT_COLLAR_CENTER_MM+STAGE1_STROKE_MM-2.0,ROOT_COLLAR_CENTER_MM+STAGE1_STROKE_MM+2.0],
    'stop_planes_mm':[ROOT_REAR_STOP_FACE_MM,ROOT_FRONT_STOP_FACE_MM]},
   'inner_stop_lug_pairs':2,'inner_stop_lug_dimensions_mm':list(INNER_STOP_LUGS_MM),
   'inner_capture_collar':{'center_x_mm':INNER_COLLAR_CENTER_MM,'dimensions_mm':list(INNER_COLLAR_DIMS_MM),
    'stowed_interval_mm':[INNER_COLLAR_CENTER_MM-2.0,INNER_COLLAR_CENTER_MM+2.0],
    'extended_interval_mm':[INNER_COLLAR_CENTER_MM+STAGE2_RELATIVE_STROKE_MM-2.0,INNER_COLLAR_CENTER_MM+STAGE2_RELATIVE_STROKE_MM+2.0],
    'stop_planes_mm':[INNER_REAR_STOP_FACE_MM,INNER_FRONT_STOP_FACE_MM]},
   'outer_lock_bore_stations_mm':[ROOT_COLLAR_CENTER_MM,ROOT_COLLAR_CENTER_MM+STAGE1_STROKE_MM],
   'inner_lock_bore_stations_mm':[INNER_COLLAR_CENTER_MM,INNER_COLLAR_CENTER_MM+STAGE2_RELATIVE_STROKE_MM],
   'lock_pins':module_pins})

 # Restore a 288mm tip stroke: 96mm at 4mm/rev, plus 192mm at 8mm/rev.
 # The inner screw is a candidate driven from the same input through a sliding spline.
 # Its shaft path and bearings are not yet packaged in this geometry study.
 scene.frame_end=FRAMES['fully_retracted'];scene.frame_start=FRAMES['stowed']
 for m in src['system']['modules']:
  stage1=bpy.data.objects[m['stage1']];stage2=bpy.data.objects[m['stage2']]
  # Add an early release key and keep stage 1's original 96mm stroke law.
  stage1.animation_data_clear();stage2.animation_data_clear()
  stage1_keys=[(1,0.0),(3,0.0),(61,96.0),(121,96.0),(181,96.0),(183,96.0),(241,0.0)]
  stage2_keys=[(1,0.0),(3,0.0),(61,96.0),(63,96.0),(121,288.0),(181,96.0),(183,96.0),(241,0.0)]
  for frame,x in stage1_keys:
   stage1.location.x=x*MM;stage1.keyframe_insert(data_path='location',frame=frame,group='TELESCOPIC_TRANSLATION')
  for frame,x in stage2_keys:
   stage2.location.x=x*MM;stage2.keyframe_insert(data_path='location',frame=frame,group='TELESCOPIC_TRANSLATION')
  for obj in (stage1,stage2):
   action=obj.animation_data.action if obj.animation_data else None
   if action:
    curves=list(action.fcurves) if hasattr(action,'fcurves') else []
    if not curves and hasattr(action,'layers'):
     for layer in action.layers:
      for strip in layer.strips:
       for bag in strip.channelbags:curves.extend(list(bag.fcurves))
    for fc in curves:
     for kp in fc.keyframe_points:kp.interpolation='LINEAR'
     fc.update()
 scene['study']='compact_v2_mecanum_arm_telescopic_stops_locks_study_v2'
 scene['status']='CAPTURED_HARD_STOPS_AND_REMOVABLE_LOCK_PINS_GEOMETRY_STUDY_ONLY'
 scene['total_tip_stroke_mm']=STAGE2_ABSOLUTE_STROKE_MM
 scene['stage1_stroke_mm']=STAGE1_STROKE_MM;scene['stage2_relative_stroke_mm']=STAGE2_RELATIVE_STROKE_MM
 scene['drive_synchronization_candidate']='common_input; outer screw lead 4mm/rev; inner screw lead 8mm/rev; 24 revolutions'
 for flag in ('mechanical_stop_geometry_modelled','anti_extraction_collar_geometry_modelled','removable_lock_pin_geometry_modelled',
  'drive_train_selected','spline_torque_path_modelled','bearing_supports_selected','structural_design_approved',
  'fea_authorized','loaded_motion_authorized','vehicle_lifting_authorized','manufacturing_release_authorized'):
  scene[flag]=flag in ('mechanical_stop_geometry_modelled','anti_extraction_collar_geometry_modelled','removable_lock_pin_geometry_modelled')
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);RENDER_DIR.mkdir(parents=True,exist_ok=True)
 # Render the front-right module only, including its fixed rings, capture collars and pins.
 chosen=next(m for m in records if m['robot']=='Front' and m['sx']==-1 and m['sy']==1)
 base_module=next(m for m in src['system']['modules'] if m['robot']=='Front' and m['sx']==-1 and m['sy']==1)
 visible={chosen[k] for k in ('arm_beam','stage1','stage2','distal_bracket')}
 # yoke and root pad are omitted from this close-up lock render.
 for name in all_pins+all_heads:
  if f'Front | sx-1 sy+1' in name:visible.add(name)
 tyre_name=f"Front_{chosen['wheel_side']}_Tyre_195_65_R15"
 if bpy.data.objects.get(tyre_name):visible.add(tyre_name)
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=obj.name not in visible
 rotor=bpy.data.objects[chosen['arm_beam']].parent
 target=rotor.matrix_world@Vector((270*MM,48*MM,17.5*MM))
 bpy.ops.object.camera_add(location=(target.x,target.y,target.z+1.45))
 camera=bpy.context.object;camera.name='TELESCOPIC_STOPS_LOCKS_TOP_VIEW_CAMERA';camera.data.type='ORTHO';camera.data.ortho_scale=0.82
 camera.rotation_euler=(Vector((target.x,target.y,target.z))-camera.location).to_track_quat('-Z','Y').to_euler();scene.camera=camera
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
 scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
 for label,frame in [('stowed_locked',1),('outer_stage_locked',61),('fully_extended_locked',121)]:
  scene.frame_set(frame);bpy.context.view_layer.update();scene.render.filepath=str(RENDER_DIR/f'{label}.png');bpy.ops.render.render(write_still=True)
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=False
 scene.frame_set(1);bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 synchronization={
  'candidate_architecture':'single motor input; two lead screws on a shared telescopic torque path',
  'outer_stage_screw_lead_mm_per_revolution':4.0,
  'inner_stage_screw_lead_mm_per_revolution':8.0,
  'common_input_revolutions':24.0,
  'outer_stage_translation_mm':96.0,
  'inner_stage_translation_relative_to_outer_mm':192.0,
  'total_tip_translation_mm':288.0,
  'kinematic_ratio_outer_to_inner_relative':2.0,
  'drive_train_selected':False,'motor_selected':False,'screw_diameters_selected':False,
  'nut_design_selected':False,'bearing_supports_selected':False,'sliding_spline_shaft_modelled':False,
  'torque_path_verified':False,'critical_speed_or_buckling_verified':False,
  'note':'This is a lead/revolution coordination proposal only. The two screws, shared telescopic spline, bearings, motor, nuts and anti-rotation support have not been packaged or load-qualified.'}
 report={
  'schema_version':'1.0','study':'compact_v2_mecanum_arm_telescopic_stops_locks_study_v2',
  'status':'CAPTURED_HARD_STOPS_AND_REMOVABLE_LOCK_PINS_GEOMETRY_STUDY_ONLY',
  'source_scene':str(SOURCE_SCENE.relative_to(ROOT)),'source_scene_sha256':sha256(SOURCE_SCENE),
  'source_report':str(SOURCE_REPORT.relative_to(ROOT)),'source_validation':str(SOURCE_VALIDATION.relative_to(ROOT)),
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha256(OUTPUT),
  'timeline':{'frame_start':1,'frame_end':241,'poses':FRAMES,'interpolation':'LINEAR_STAGE_TRANSLATION_CONSTANT_PIN_STATE',
   'stage1_stroke_mm':STAGE1_STROKE_MM,'stage2_relative_stroke_mm':STAGE2_RELATIVE_STROKE_MM,
   'total_tip_stroke_mm':STAGE2_ABSOLUTE_STROKE_MM},
  'design_scenario':{'stage_length_mm':STAGE_LENGTH_MM,'stage1_section_mm':[34.0,7.0],
   'stage1_channel_mm':[28.0,5.5],'stage2_section_mm':[22.0,3.0],
   'root_channel_mm':[40.0,12.0],'stage1_stroke_mm':STAGE1_STROKE_MM,
   'stage2_relative_stroke_mm':STAGE2_RELATIVE_STROKE_MM,'total_tip_stroke_mm':STAGE2_ABSOLUTE_STROKE_MM,
   'root_minimum_overlap_mm':50.0,'interstage_minimum_overlap_mm':69.0,
   'outer_capture_collar_mm':list(OUTER_COLLAR_DIMS_MM),'inner_capture_collar_mm':list(INNER_COLLAR_DIMS_MM),
   'root_stop_aperture_mm':list(OUTER_STOP_APERTURE_MM),'inner_stop_lugs_mm':list(INNER_STOP_LUGS_MM),
   'root_lock_pin_diameter_mm':ROOT_LOCK_PIN_MM,'inner_lock_pin_diameter_mm':INNER_LOCK_PIN_MM},
  'system':{'robots':2,'arms':8,'root_hard_stop_rings_fused':root_ring_count,
   'inner_stage_hard_stop_lugs_fused':inner_stop_lug_count,'removable_lock_pin_shafts':len(all_pins),
   'lock_pin_heads':len(all_heads),'modules':records},
  'drive_synchronization_candidate':synchronization,
  'authorizations':{'mechanical_stop_geometry_modelled':True,'anti_extraction_collar_geometry_modelled':True,
   'removable_lock_pin_geometry_modelled':True,'drive_train_selected':False,'spline_torque_path_modelled':False,
   'bearing_supports_selected':False,'structural_design_approved':False,'fea_authorized':False,
   'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Stop rings and shoulders are idealized geometric hard stops; their material, fastening and impact load capacity are not designed.',
   'Lock pins are manually removable cross-pin proxies. Spring detents, secondary retainers, handles, insertion-force limits and pin shear/bearing strength are not qualified.',
   'Pin insertion/removal is a discrete animation state, not an actuated or interlocked safety system.',
   'The 4mm/rev and 8mm/rev common-input lead proposal is a kinematic calculation only; no screw shafts, nuts, motor, bearings or sliding spline are packaged in this scene.',
   'No torque sharing, screw buckling, critical speed, backlash, efficiency, motor sizing, duty cycle or synchronization fault response has been evaluated.',
   'Stage sections, stop collars, guide clearances and pin sizes are packaging assumptions rather than manufacturing specifications.',
   'No FEA, loaded motion, vehicle lifting or manufacturing release is authorized.'],
  'outputs':{'builder':'simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py',
   'scene':str(OUTPUT.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT)),
   'renders':[str((RENDER_DIR/f'{x}.png').relative_to(ROOT)) for x in ('stowed_locked','outer_stage_locked','fully_extended_locked')]}}
 REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status'],'MODULES',len(records),'ROOT_RINGS',root_ring_count,'INNER_STOP_LUGS',inner_stop_lug_count,'LOCK_PINS',len(all_pins))
 print('DRIVE',synchronization)
 print('SCENE',OUTPUT);print('REPORT',REPORT);print('RENDERS',RENDER_DIR)

if __name__=='__main__':main()
