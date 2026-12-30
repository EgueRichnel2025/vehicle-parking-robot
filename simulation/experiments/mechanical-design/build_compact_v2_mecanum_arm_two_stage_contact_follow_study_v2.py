#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a two-stage telescopic arm whose four-piece V6 tyre shoes follow stage 2.

The V6 shoe meshes are placed 286 mm behind their deployed rotor-local datum
when stowed, then return to that datum as the inner telescope reaches full
extension. This is a kinematic packaging study, not a load-bearing release.
"""
from __future__ import annotations
import hashlib, importlib.util, json, math, sys
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[3]
MM=0.001
SOURCE_SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend'
SOURCE_REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json'
SOURCE_VALIDATION=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2_validation.json'
UNDERBODY=ROOT/'cad/reports/robot/underbody_component_collision_report_v1_1.json'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json'
RENDER_DIR=ROOT/'assets/renders/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2'

STAGE_LENGTH_MM=259.0
STAGE1_STROKE_MM=96.0
STAGE2_RELATIVE_STROKE_MM=190.0
STAGE2_ABSOLUTE_STROKE_MM=STAGE1_STROKE_MM+STAGE2_RELATIVE_STROKE_MM
ROOT_MIN_OVERLAP_MM=50.0
INTERSTAGE_MIN_OVERLAP_MM=69.0
STAGE1_SECTION_MM=(34.0,7.0)
STAGE1_CHANNEL_MM=(28.0,5.5)
STAGE2_SECTION_MM=(22.0,3.0)
FRAMES={'stowed':1,'stage1_extended':61,'fully_extended':121,'stage2_retracted':181,'fully_retracted':241}

spec=importlib.util.spec_from_file_location('telescopic_geometry',ROOT/'simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py')
geom=importlib.util.module_from_spec(spec);sys.modules[spec.name]=geom;spec.loader.exec_module(geom)

def sha256(path:Path)->str:
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def mesh_cylinder_between_mm(name,p0,p1,diameter_mm,segments=96):
 a=Vector(p0)*MM;b=Vector(p1)*MM;axis=b-a;length=axis.length
 if length<=1e-9:raise ValueError('Tube segment has zero length')
 quat=axis.normalized().to_track_quat('Z','Y');radius=diameter_mm*MM/2.0;center=(a+b)/2.0;verts=[]
 for z in (-length/2.0,length/2.0):
  for i in range(segments):
   theta=2.0*math.pi*i/segments;local=Vector((radius*math.cos(theta),radius*math.sin(theta),z));verts.append(tuple(center+quat@local))
 faces=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]
 for i in range(segments):
  j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(verts,[],faces);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update();return mesh

def set_linear_keys(obj,keys):
 obj.animation_data_clear()
 for frame,translation_mm in keys:
  obj.location=(translation_mm*MM,0.0,0.0)
  obj.keyframe_insert(data_path='location',frame=frame,group='TELESCOPIC_TRANSLATION')
 action=obj.animation_data.action if obj.animation_data else None
 if not action:return
 curves=[]
 if hasattr(action,'fcurves'):curves=list(action.fcurves)
 else:
  for layer in action.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:curves.extend(list(bag.fcurves))
 for fc in curves:
  for point in fc.keyframe_points:point.interpolation='LINEAR'
  fc.update()

def parent_local(obj,parent):
 obj.parent=parent;obj.matrix_parent_inverse=Matrix.Identity(4)
 obj.location=(0.0,0.0,0.0);obj.rotation_euler=(0.0,0.0,0.0);obj.scale=(1.0,1.0,1.0)

def matrix_flat(matrix):
 return [float(matrix[row][column]) for row in range(4) for column in range(4)]

def reparent_contact_shoe_to_stage2(obj,rotor,stage2,module_key):
 if obj.get('contact_source')!='wheel_contact_shoes_prototype_v6':
  raise RuntimeError(f'{obj.name} is not a V6 contact-shoe mesh')
 if obj.get('paired_robot_module')!=module_key:
  raise RuntimeError(f'{obj.name} does not belong to {module_key}')
 if obj.parent!=rotor:
  raise RuntimeError(f'{obj.name} expected to be a direct child of {rotor.name}')
 world_before=obj.matrix_world.copy()
 rotor_local=rotor.matrix_world.inverted_safe()@world_before
 original_local=rotor_local.copy()
 rotor_local.translation.x-=STAGE2_ABSOLUTE_STROKE_MM*MM
 obj.parent=stage2
 obj.matrix_parent_inverse=Matrix.Identity(4)
 obj.matrix_basis=rotor_local
 obj['contact_shoe_following_stage2']=True
 obj['contact_shoe_stage2_retraction_offset_mm']=STAGE2_ABSOLUTE_STROKE_MM
 obj['contact_shoe_original_rotor_local_matrix']=matrix_flat(original_local)
 bpy.context.view_layer.update()
 final_local=rotor.matrix_world.inverted_safe()@obj.matrix_world
 residual=max(abs(final_local[r][c]-rotor_local[r][c]) for r in range(4) for c in range(4))
 if residual>1e-6:
  raise RuntimeError(f'{obj.name} did not preserve its retracted local transform: {residual}')
 return {'name':obj.name,'original_rotor_local_matrix':matrix_flat(original_local),
         'stowed_rotor_local_matrix':matrix_flat(rotor_local),
         'stage2_retraction_offset_mm':STAGE2_ABSOLUTE_STROKE_MM}

def bounds_local(obj,rotor):
 inv=rotor.matrix_world.inverted();pts=[inv@obj.matrix_world@Vector(c) for c in obj.bound_box]
 return [[min(p[i] for p in pts)*1000 for i in range(3)],[max(p[i] for p in pts)*1000 for i in range(3)]]

def add_stage(name,center,dims,collection,material,role,rotor,**props):
 obj=geom.object_from_mesh(name,geom.mesh_box(name,center,dims),collection,material,role,
  nominal_dimensions_mm=list(dims),study_only=True,physical_part=False,dimensioned_for_fabrication=False,**props)
 parent_local(obj,rotor)
 return obj

def main():
 for p in (SOURCE_SCENE,SOURCE_REPORT,SOURCE_VALIDATION,UNDERBODY):
  if not p.is_file():raise FileNotFoundError(p)
 base=json.loads(SOURCE_REPORT.read_text(encoding='utf-8'));base_validation=json.loads(SOURCE_VALIDATION.read_text(encoding='utf-8'))
 if base_validation['status']!='REOPENED_DEPLOYED_ARM_REACH_GEOMETRY_SCREEN_PASSED_STUDY_ONLY':raise RuntimeError('V2 deployed reach geometry is not validated')
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE));scene=bpy.context.scene;scene.frame_set(51);bpy.context.view_layer.update()
 under=json.loads(UNDERBODY.read_text(encoding='utf-8'))
 lower_arm=next(c for c in under['component_models'] if c['id']=='front_right_lower_arm_outer')
 coll=bpy.data.collections.new('12 | Sequential two-stage nested telescopic retraction')
 scene.collection.children.link(coll)
 outer_mat=geom.make_material('TELESCOPIC | Outer moving stage',(0.32,0.47,0.60,1.0),0.62)
 inner_mat=geom.make_material('TELESCOPIC | Inner moving stage',(0.76,0.51,0.22,1.0),0.62)
 modules=[];stages=[];old_sliders=[];contact_follow_records=[]
 for m in base['system']['modules']:
  axle=m['robot'];sx=int(m['sx']);sy=int(m['sy']);rotor=bpy.data.objects[m['rotor']]
  beam=bpy.data.objects[m['arm_beam']];bracket=bpy.data.objects[m['distal_bracket']]
  beam_y=float(m['beam_local_centre_mm'][1]);beam_z=float(m['beam_local_centre_mm'][2])
  beam_x=float(m['beam_local_centre_mm'][0]);beam_len=float(m['beam_length_mm'])
  root_channel=geom.mesh_box(f'ROOT_GUIDE_CHANNEL_40x12_{axle}_{sx}_{sy}',(beam_x,beam_y,beam_z-1.0),(beam_len+2.0,40.0,12.0))
  geom.add_boolean(beam,root_channel,f'OPEN_ROOT_GUIDE_CHANNEL_40x12_{axle}_{sx}_{sy}',rotor.matrix_world)
  base_start=float(m['beam_local_centre_mm'][0])-float(m['beam_length_mm'])/2.0
  base_end=base_start+float(m['beam_length_mm'])
  # Both moving members share the same initial nested axial envelope [13,272] mm.
  stage_start=base_start
  stage_end=stage_start+STAGE_LENGTH_MM
  stage_center=(stage_start+stage_end)/2.0
  old=bpy.data.objects[m['slider']];old_sliders.append(old.name)
  stage1=add_stage(f'TELESCOPE_STAGE1_OUTER | {axle} | sx{sx:+d} sy{sy:+d}',
   (stage_center,beam_y,beam_z-2.0),(STAGE_LENGTH_MM,*STAGE1_SECTION_MM),coll,outer_mat,'TELESCOPIC_OUTER_STAGE_PROXY',rotor,
   axial_stroke_mm=STAGE1_STROKE_MM,minimum_root_overlap_mm=ROOT_MIN_OVERLAP_MM,
   nested_inside_root_channel=True,channel_section_mm=list(STAGE1_CHANNEL_MM))
  cut=geom.mesh_box(f'STAGE1_LONGITUDINAL_CHANNEL_{axle}_{sx}_{sy}',
   (stage_center,beam_y,beam_z-2.0),(STAGE_LENGTH_MM+2.0,*STAGE1_CHANNEL_MM))
  geom.add_boolean(stage1,cut,f'CUT_STAGE1_INNER_CHANNEL_{axle}_{sx}_{sy}',rotor.matrix_world)
  relief=None
  if axle=='Front' and sx==-1 and sy==1:
   pts=[(-float(p[0])*MM,-float(p[1])*MM,float(p[2])*MM) for p in lower_arm['centerline']]
   local_pts=[tuple((rotor.matrix_world.inverted()@Vector(p))*1000.0) for p in pts]
   cutter_diameter=2.0*(float(lower_arm['radius_mm'])+8.0)
   for idx,(p0,p1) in enumerate(zip(local_pts,local_pts[1:])):
    cutter=mesh_cylinder_between_mm(f'STAGE1_LOWER_ARM_RELIEF_{idx}',p0,p1,cutter_diameter)
    geom.add_boolean(stage1,cutter,f'CUT_STAGE1_LOWER_ARM_RELIEF_{idx}',rotor.matrix_world)
   stage1['suspension_clearance_source']=lower_arm['id']
   stage1['suspension_relief_diameter_mm']=cutter_diameter
   relief={'obstacle':lower_arm['id'],'centerline_local_mm':[[round(v,3) for v in p] for p in local_pts],
    'cutter_diameter_mm':cutter_diameter,'radial_proxy_margin_mm':8.0,'segment_count':len(local_pts)-1}
  stage2=add_stage(f'TELESCOPE_STAGE2_INNER | {axle} | sx{sx:+d} sy{sy:+d}',
   (stage_center,beam_y,beam_z-2.5),(STAGE_LENGTH_MM,*STAGE2_SECTION_MM),coll,inner_mat,'TELESCOPIC_INNER_STAGE_PROXY',rotor,
   relative_stroke_mm=STAGE2_RELATIVE_STROKE_MM,minimum_interstage_overlap_mm=INTERSTAGE_MIN_OVERLAP_MM,
   nested_inside_stage1_channel=True)
  # The V6 rubber, backing, stem and spherical seat are one distal contact
  # assembly. Move all four with stage 2 so they retract with the bracket.
  bpy.context.view_layer.update()
  module_key=f'{axle}_sx{sx:+d}_sy{sy:+d}'
  contact_names=(m['contact_rubber'],m['contact_backing'],m['contact_stem'],m['contact_seat'])
  module_contact_records=[]
  for contact_name in contact_names:
   contact_obj=bpy.data.objects.get(contact_name)
   if contact_obj is None:raise KeyError(f'Missing V6 contact object: {contact_name}')
   record=reparent_contact_shoe_to_stage2(contact_obj,rotor,stage2,module_key)
   module_contact_records.append(record)
   contact_follow_records.append(record)
  if len(module_contact_records)!=4:raise RuntimeError(f'Expected four contact meshes for {module_key}')
  stage1['guide_clearance_to_root_channel_mm']=[(40.0-STAGE1_SECTION_MM[0])/2.0,1.0]
  stage2['guide_clearance_to_stage1_channel_mm']=[(STAGE1_CHANNEL_MM[0]-STAGE2_SECTION_MM[0])/2.0,0.5]
  stage2['contact_shoe_mesh_count']=len(module_contact_records)
  stage2['contact_shoe_retraction_offset_mm']=STAGE2_ABSOLUTE_STROKE_MM
  # The final bracket geometry is shifted back by the complete telescope stroke,
  # then made a child of stage 2 so it returns to the V2 wheel-side datum at frame 121.
  for vertex in bracket.data.vertices:vertex.co.x-=STAGE2_ABSOLUTE_STROKE_MM*MM
  parent_local(bracket,stage2)
  set_linear_keys(stage1,[(FRAMES['stowed'],0.0),(FRAMES['stage1_extended'],STAGE1_STROKE_MM),
   (FRAMES['fully_extended'],STAGE1_STROKE_MM),(FRAMES['stage2_retracted'],STAGE1_STROKE_MM),(FRAMES['fully_retracted'],0.0)])
  set_linear_keys(stage2,[(FRAMES['stowed'],0.0),(FRAMES['stage1_extended'],0.0),
   (FRAMES['fully_extended'],STAGE2_ABSOLUTE_STROKE_MM),(FRAMES['stage2_retracted'],0.0),(FRAMES['fully_retracted'],0.0)])
  old_sliders.append(old.name)
  module_report={
   'robot':axle,'sx':sx,'sy':sy,'wheel_side':m['wheel_side'],'rotor':rotor.name,'arm_beam':beam.name,
   'distal_bracket':bracket.name,'contact_stem':m['contact_stem'],'contact_seat':m['contact_seat'],
   'contact_rubber':m['contact_rubber'],'contact_backing':m['contact_backing'],
   'stage1':stage1.name,'stage2':stage2.name,
   'contact_meshes_reparented_to_stage2':[row['name'] for row in module_contact_records],
   'contact_shoe_stage2_retraction_offset_mm':STAGE2_ABSOLUTE_STROKE_MM,
   'base_root_interval_mm':[round(base_start,3),round(base_end,3)],
   'stage_stowed_interval_mm':[round(stage_start,3),round(stage_end,3)],
   'stage1_section_mm':list(STAGE1_SECTION_MM),'stage1_channel_mm':list(STAGE1_CHANNEL_MM),
   'stage2_section_mm':list(STAGE2_SECTION_MM),'stage_length_mm':STAGE_LENGTH_MM,
   'stage1_stroke_mm':STAGE1_STROKE_MM,'stage2_relative_stroke_mm':STAGE2_RELATIVE_STROKE_MM,
   'stage2_absolute_stroke_mm':STAGE2_ABSOLUTE_STROKE_MM,
   'root_minimum_overlap_mm':ROOT_MIN_OVERLAP_MM,'interstage_minimum_overlap_mm':INTERSTAGE_MIN_OVERLAP_MM,
   'stowed_bracket_max_x_mm':round(max(v.co.x for v in bracket.data.vertices)*1000.0,3),
   'extended_bracket_max_x_mm':round(max(v.co.x for v in bracket.data.vertices)*1000.0+STAGE2_ABSOLUTE_STROKE_MM,3),
   'suspension_relief':relief,
  }
  modules.append(module_report);stages.extend((stage1.name,stage2.name))
  old_mesh=old.data;bpy.data.objects.remove(old,do_unlink=True)
  if old_mesh.users==0:bpy.data.meshes.remove(old_mesh)
 # Staged movement timeline: stage 1 extends, then stage 2 extends; retraction reverses the sequence.
 scene.frame_start=FRAMES['stowed'];scene.frame_end=FRAMES['fully_retracted']
 scene.frame_set(FRAMES['stowed']);bpy.context.view_layer.update()
 scene['study']='compact_v2_mecanum_arm_two_stage_contact_follow_study_v2'
 scene['status']='TWO_STAGE_CONTACT_SHOE_FOLLOW_KINEMATIC_STUDY_ONLY'
 scene['timeline']='1 stowed; 61 stage1 extended; 121 fully extended; 181 stage2 retracted; 241 fully retracted'
 scene['stage1_stroke_mm']=STAGE1_STROKE_MM;scene['stage2_relative_stroke_mm']=STAGE2_RELATIVE_STROKE_MM
 scene['total_retraction_stroke_mm']=STAGE2_ABSOLUTE_STROKE_MM
 scene['contact_shoes_follow_stage2']=True;scene['contact_shoe_mesh_count']=len(contact_follow_records)
 scene['contact_shoe_retraction_offset_mm']=STAGE2_ABSOLUTE_STROKE_MM
 for flag in ('actuator_selected','drive_train_selected','positive_stage_retention_designed','mechanical_end_stops_designed',
  'anti_rotation_guides_designed','structural_design_approved','fea_authorized','loaded_motion_authorized',
  'vehicle_lifting_authorized','manufacturing_release_authorized'):scene[flag]=False
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);RENDER_DIR.mkdir(parents=True,exist_ok=True)
 # Keep only the front-right arm module visible for three consistent pose renders.
 selected=next(m for m in modules if m['robot']=='Front' and m['sx']==-1 and m['sy']==1)
 source_module=next(m for m in base['system']['modules'] if m['robot']=='Front' and m['sx']==-1 and m['sy']==1)
 visible={selected[k] for k in ('arm_beam','stage1','stage2','distal_bracket','contact_stem','contact_seat','rotor')}
 visible.add(source_module['yoke']);visible.add(source_module['root_pad'])
 # Include the associated tyre when this scene contains its reference mesh.
 tyre_name=f"Front_{selected['wheel_side']}_Tyre_195_65_R15"
 if bpy.data.objects.get(tyre_name):visible.add(tyre_name)
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=obj.name not in visible
 rotor=bpy.data.objects[selected['rotor']]
 target=rotor.matrix_world@Vector((300*MM,48*MM,17.5*MM))
 bpy.ops.object.camera_add(location=(target.x,target.y,target.z+1.65))
 camera=bpy.context.object;camera.name='TWO_STAGE_TELESCOPIC_TOP_VIEW_CAMERA';camera.data.type='ORTHO';camera.data.ortho_scale=0.92
 camera.rotation_euler=(Vector((target.x,target.y,target.z))-camera.location).to_track_quat('-Z','Y').to_euler();scene.camera=camera
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
 scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
 for label,frame in [('stowed',FRAMES['stowed']),('stage1_extended',FRAMES['stage1_extended']),('fully_extended',FRAMES['fully_extended'])]:
  scene.frame_set(frame);bpy.context.view_layer.update();scene.render.filepath=str(RENDER_DIR/f'{label}.png');bpy.ops.render.render(write_still=True)
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=False
 scene.frame_set(FRAMES['stowed']);bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 report={
  'schema_version':'2.0','study':'compact_v2_mecanum_arm_two_stage_contact_follow_study_v2',
  'status':'TWO_STAGE_CONTACT_SHOE_FOLLOW_KINEMATIC_STUDY_ONLY',
  'source_scene':str(SOURCE_SCENE.relative_to(ROOT)),'source_scene_sha256':sha256(SOURCE_SCENE),
  'source_report':str(SOURCE_REPORT.relative_to(ROOT)),'source_validation':str(SOURCE_VALIDATION.relative_to(ROOT)),
  'builder_source':{'path':str(Path(__file__).resolve().relative_to(ROOT)),'sha256':sha256(Path(__file__))},
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha256(OUTPUT),
  'timeline':{'frame_start':1,'frame_end':241,'poses':FRAMES,'interpolation':'LINEAR',
   'extension_order':['stage1 outer: 0 -> 96mm','stage2 inner: 0 -> 190mm relative to stage1'],
   'retraction_order':['stage2 inner: 190 -> 0mm','stage1 outer: 96 -> 0mm']},
  'design_scenario':{'architecture':'fixed root beam + stage 1 outer channel + stage 2 inner member',
   'stage_length_mm':STAGE_LENGTH_MM,'stage1_section_mm':list(STAGE1_SECTION_MM),'stage1_channel_mm':list(STAGE1_CHANNEL_MM),
   'stage2_section_mm':list(STAGE2_SECTION_MM),'stage1_stroke_mm':STAGE1_STROKE_MM,
   'stage2_relative_stroke_mm':STAGE2_RELATIVE_STROKE_MM,'total_tip_retraction_mm':STAGE2_ABSOLUTE_STROKE_MM,
   'root_minimum_overlap_mm':ROOT_MIN_OVERLAP_MM,'interstage_minimum_overlap_mm':INTERSTAGE_MIN_OVERLAP_MM,
   'root_stage1_clearance_mm':[3.0,1.0],'stage1_stage2_clearance_mm':[3.0,0.5],
   'root_channel_mm':[40.0,12.0],'vertical_root_channel_offset_below_beam_centre_mm':1.0},
  'system':{'robots':2,'arms':8,'moving_stage1_members':8,'moving_stage2_members':8,
   'distal_brackets_reparented_to_stage2':8,'contact_shoe_meshes_reparented_to_stage2':len(contact_follow_records),
   'contact_shoe_modules':len(modules),'modules':modules},
  'contact_shoe_follow':{'status':'KINEMATIC_FOLLOW_MODELED','mesh_count':len(contact_follow_records),
   'meshes_per_module':4,'module_count':len(modules),'retraction_offset_mm':STAGE2_ABSOLUTE_STROKE_MM,
   'frame_expectations':{'1':0,'61':0,'121':STAGE2_ABSOLUTE_STROKE_MM,'181':0,'241':0},
   'transform_records':contact_follow_records},
  'authorizations':{'actuator_selected':False,'drive_train_selected':False,'positive_stage_retention_designed':False,
   'mechanical_end_stops_designed':False,'anti_rotation_guides_designed':False,'structural_design_approved':False,
   'fea_authorized':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Animation is an imposed sequential kinematic law; no actuator, gearbox, belt, cable, chain or screw drive is selected.',
   'Moving members are geometry proxies. No bearing liners, wear strips, lubrication, anti-rotation features, positive retention or mechanical end stops are designed.',
   'The 32 V6 contact-shoe meshes now follow the stage-2 kinematic member through the 286 mm extension; this does not validate the mechanical attachment, load transfer, contact pressure or tyre deformation.',
   'Stage lengths and cross-sections are packaging assumptions, not strength or stiffness selections.',
   'The stowed pose retains a 259mm member envelope; the bracket tip retracts by 286mm relative to the fully extended configuration.',
   'Suspension and underbody geometries remain partly conceptual and are not physical scans.',
   'No load path, fatigue, deflection, tolerance stack, material or fastener qualification is provided.',
   'No FEA, loaded motion, vehicle lifting or manufacturing release is authorized.'],
  'outputs':{'builder':'simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.py',
   'scene':str(OUTPUT.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT)),
   'renders':[str((RENDER_DIR/f'{x}.png').relative_to(ROOT)) for x in ('stowed','stage1_extended','fully_extended')]}}
 REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status'],'MODULES',len(modules),'STAGE1',len([x for x in stages if 'STAGE1' in x]),'STAGE2',len([x for x in stages if 'STAGE2' in x]))
 for m in modules:print('MODULE',m['robot'],m['sx'],m['sy'],'base',m['base_root_interval_mm'],'stowed',m['stage_stowed_interval_mm'],'stowed_tip',m['stowed_bracket_max_x_mm'],'extended_tip',m['extended_bracket_max_x_mm'])
 print('SCENE',OUTPUT);print('REPORT',REPORT);print('RENDERS',RENDER_DIR)

if __name__=='__main__':main()
