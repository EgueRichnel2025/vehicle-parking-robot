#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a one-arm external sidecar mockup for independently actuated telescope stages."""
from __future__ import annotations
import hashlib, json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
MM=0.001
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.json'
RENDER_DIR=ROOT/'assets/renders/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1'

ROOT_LENGTH=149.0
STAGE_LENGTH=261.0
STAGE1_STROKE=96.0
STAGE2_RELATIVE=192.0
ROOT_SECTION=(54.0,16.0)
ROOT_CHANNEL=(40.0,12.0)
STAGE1_SECTION=(38.0,10.0)
STAGE1_CHANNEL=(28.0,5.5)
STAGE2_SECTION=(26.0,4.5)
SCREW_D=8.0
SCREW_R=SCREW_D/2
SIDECAR_Y=36.0
SIDECAR_Z=11.0
MOTOR_DIMS=(32.0,18.0,18.0)
BEARING_DIMS=(12.0,18.0,16.0)
NUT_DIMS=(14.0,18.0,12.0)


def sha256(path:Path)->str:
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def material(name,rgba,metallic=0.0,roughness=0.4):
 m=bpy.data.materials.new(name);m.diffuse_color=rgba;m.use_nodes=True
 bsdf=m.node_tree.nodes.get('Principled BSDF')
 if bsdf:
  bsdf.inputs['Base Color'].default_value=rgba
  bsdf.inputs['Metallic'].default_value=metallic
  bsdf.inputs['Roughness'].default_value=roughness
 return m

def collection(name):
 c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c);return c

def recalc(mesh):
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()

def mesh_object(name,vertices,faces,col,mat,role,metadata=None):
 me=bpy.data.meshes.new(name+'_MESH');me.from_pydata([tuple(float(v)*MM for v in p) for p in vertices],[],faces);me.update();recalc(me)
 ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.data.materials.append(mat)
 ob['study_status']='PACKAGING_MOCKUP_ONLY_NOT_RELEASED';ob['physical_component']=False;ob['dimensioned_for_fabrication']=False;ob['structural_release']=False;ob['manufacturing_release_authorized']=False;ob['topology_role']=role
 for k,v in (metadata or {}).items():ob[k]=v
 return ob

def box(name,center,dims,col,mat,role,metadata=None):
 x,y,z=center;dx,dy,dz=(d/2 for d in dims)
 verts=[(x-dx,y-dy,z-dz),(x+dx,y-dy,z-dz),(x+dx,y+dy,z-dz),(x-dx,y+dy,z-dz),
        (x-dx,y-dy,z+dz),(x+dx,y-dy,z+dz),(x+dx,y+dy,z+dz),(x-dx,y+dy,z+dz)]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 return mesh_object(name,verts,faces,col,mat,role,metadata)

def rect_tube(name,x0,x1,outer,inner,col,mat,role):
 ow,oh=outer;iw,ih=inner
 if iw>=ow or ih>=oh:raise ValueError('Tube inner section must be smaller than outer section')
 # Outer and inner rectangular loops at both ends.
 outer_loop=[(-ow/2,-oh/2),(ow/2,-oh/2),(ow/2,oh/2),(-ow/2,oh/2)]
 inner_loop=[(-iw/2,-ih/2),(iw/2,-ih/2),(iw/2,ih/2),(-iw/2,ih/2)]
 verts=[]
 for x,loop in ((x0,outer_loop),(x0,inner_loop),(x1,outer_loop),(x1,inner_loop)):
  verts.extend((x,y,z) for y,z in loop)
 faces=[]
 for i in range(4):
  j=(i+1)%4
  faces.append((i,j,8+j,8+i))
  faces.append((4+j,4+i,12+i,12+j))
  faces.append((i,4+i,4+j,j))
  faces.append((8+j,12+j,12+i,8+i))
 return mesh_object(name,verts,faces,col,mat,role,{'outer_section_mm':list(outer),'inner_channel_mm':list(inner),'axial_bounds_mm':[x0,x1]})

def cylinder_x(name,x0,x1,y,z,r,col,mat,role,segments=64):
 verts=[]
 for x in (x0,x1):
  for i in range(segments):
   a=2*math.pi*i/segments;verts.append((x,y+r*math.cos(a),z+r*math.sin(a)))
 faces=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]
 for i in range(segments):
  j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
 return mesh_object(name,verts,faces,col,mat,role,{'diameter_mm':2*r,'axial_bounds_mm':[x0,x1]})

def parent_to(obj,carrier):
 obj.parent=carrier;obj.matrix_parent_inverse=carrier.matrix_world.inverted()

def empty(name,col):
 ob=bpy.data.objects.new(name,None);col.objects.link(ob);ob.empty_display_type='PLAIN_AXES';ob.empty_display_size=0.012;return ob

def key_carriers(scene,s1,s2):
 poses=[(1,0.0,0.0),(61,-96.0,-96.0),(121,-96.0,-288.0),(181,-96.0,-96.0),(241,0.0,0.0)]
 for frame,a,b in poses:
  scene.frame_set(frame);s1.location.x=a*MM;s1.keyframe_insert(data_path='location',frame=frame,group='Stage 1 travel')
  s2.location.x=b*MM;s2.keyframe_insert(data_path='location',frame=frame,group='Stage 2 absolute travel')
 for ob in (s1,s2):
  if ob.animation_data and ob.animation_data.action:
   action=ob.animation_data.action;slot=ob.animation_data.action_slot
   for layer in action.layers:
    for strip in layer.strips:
     bag=strip.channelbag(slot) if slot else None
     if bag:
      for fc in bag.fcurves:
       for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def aim(ob,target):
 ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()

def render_camera(scene,name,location,target,ortho,path,res=(1500,950)):
 camdata=bpy.data.cameras.new(name+'_DATA');cam=bpy.data.objects.new(name,camdata);scene.collection.objects.link(cam);cam.location=Vector(location)*MM;aim(cam,Vector(target)*MM);camdata.type='ORTHO';camdata.ortho_scale=ortho*MM;scene.camera=cam
 scene.render.resolution_x=res[0];scene.render.resolution_y=res[1];scene.render.resolution_percentage=100
 scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
 bpy.data.objects.remove(cam,do_unlink=True);bpy.data.cameras.remove(camdata)

def main():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for c in list(bpy.data.collections):
  if c.name!='Collection':bpy.data.collections.remove(c)
 scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=241;scene.render.engine='BLENDER_EEVEE';scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
 scene.render.image_settings.color_mode='RGBA'
 try:scene.view_settings.view_transform='AgX'
 except Exception:pass
 scene.render.resolution_x=1500;scene.render.resolution_y=950
 if scene.world:scene.world.color=(0.025,0.03,0.04)
 col_ref=collection('00 | Telescope reference envelopes')
 col_s1=collection('10 | Stage 1 moving member and carriage')
 col_s2=collection('11 | Stage 2 moving member and carriage')
 col_drive1=collection('20 | Root-fixed Stage 1 actuator')
 col_drive2=collection('21 | Stage 1-carried Stage 2 actuator')
 col_studio=collection('90 | Studio')
 m_root=material('Root beam | dark grey',(0.22,0.25,0.29,1),0.65,0.32)
 m_s1=material('Stage 1 | blue grey',(0.18,0.38,0.56,1),0.55,0.3)
 m_s2=material('Stage 2 | light aluminium',(0.62,0.67,0.72,1),0.75,0.25)
 m_screw=material('Screw shafts | copper orange',(0.82,0.35,0.12,1),0.7,0.27)
 m_nut=material('Nut blocks | yellow',(0.92,0.68,0.14,1),0.25,0.32)
 m_motor1=material('Stage 1 motor | blue',(0.12,0.34,0.70,1),0.45,0.3)
 m_motor2=material('Stage 2 motor | green',(0.18,0.55,0.34,1),0.45,0.3)
 m_bearing=material('Bearing housings | steel',(0.40,0.45,0.50,1),0.7,0.3)
 m_bracket=material('Sidecar brackets | graphite',(0.14,0.16,0.19,1),0.5,0.35)

 # Root and nested telescope. All geometry is in millimetres in the local model frame.
 root=rect_tube('ROOT_BEAM_54x16_CHANNEL_40x12',0.0,ROOT_LENGTH,ROOT_SECTION,ROOT_CHANNEL,col_ref,m_root,'FIXED_ROOT_GUIDE')
 s1=empty('STAGE1_CARRIER',col_s1);s2=empty('STAGE2_CARRIER',col_s2)
 stage1=rect_tube('STAGE1_OUTER_38x10_CHANNEL_28x5p5',-115.0,146.0,STAGE1_SECTION,STAGE1_CHANNEL,col_s1,m_s1,'MOVING_STAGE_1')
 stage2=box('STAGE2_INNER_26x4p5', (15.5,0,0), (STAGE_LENGTH,STAGE2_SECTION[0],STAGE2_SECTION[1]),col_s2,m_s2,'MOVING_STAGE_2')
 # Stage 2's stowed axial interval is -115..146; the box helper is centered at +15.5.
 parent_to(stage1,s1);parent_to(stage2,s2)
 # Stage 1 actuator: fixed Ø8 shaft with the translating nut on Stage 1.
 screw1=cylinder_x('STAGE1_LEADSCREW_SHAFT_D8_ROOT_FIXED',0.0,ROOT_LENGTH,SIDECAR_Y,SIDECAR_Z,SCREW_R,col_drive1,m_screw,'STAGE1_SCREW_SHAFT_PROXY')
 motor1=box('STAGE1_ROOT_MOTOR_ENVELOPE', (165.0,SIDECAR_Y,SIDECAR_Z), MOTOR_DIMS,col_drive1,m_motor1,'STAGE1_MOTOR_ENVELOPE')
 b1a=box('STAGE1_ROOT_BEARING_A', (6.0,SIDECAR_Y,SIDECAR_Z),BEARING_DIMS,col_drive1,m_bearing,'STAGE1_BEARING_ENVELOPE')
 b1b=box('STAGE1_ROOT_BEARING_B', (143.0,SIDECAR_Y,SIDECAR_Z),BEARING_DIMS,col_drive1,m_bearing,'STAGE1_BEARING_ENVELOPE')
 nut1=box('STAGE1_MOVING_NUT_BLOCK',(139.0,SIDECAR_Y,SIDECAR_Z),NUT_DIMS,col_s1,m_nut,'STAGE1_NUT_ENVELOPE')
 bridge1=box('STAGE1_NUT_BRIDGE',(139.0,27.5,SIDECAR_Z),(14.0,17.0,2.0),col_s1,m_bracket,'STAGE1_NUT_BRACKET_PROXY')
 riser1=box('STAGE1_NUT_STANDOFF',(139.0,19.0,8.0),(14.0,4.0,6.0),col_s1,m_bracket,'STAGE1_NUT_BRACKET_PROXY')
 for ob in (nut1,bridge1,riser1):parent_to(ob,s1)
 # Stage 2 actuator: the motor, shaft and bearings ride on Stage 1; the nut rides on Stage 2.
 screw2=cylinder_x('STAGE2_LEADSCREW_SHAFT_D8_STAGE1_CARRIED',-115.0,146.0,-SIDECAR_Y,SIDECAR_Z,SCREW_R,col_drive2,m_screw,'STAGE2_SCREW_SHAFT_PROXY')
 motor2=box('STAGE2_MOTOR_ENVELOPE_CARRIED_BY_STAGE1',(161.0,-SIDECAR_Y,SIDECAR_Z),MOTOR_DIMS,col_drive2,m_motor2,'STAGE2_MOTOR_ENVELOPE')
 b2a=box('STAGE2_STAGE1_BEARING_A',(-109.0,-SIDECAR_Y,SIDECAR_Z),BEARING_DIMS,col_drive2,m_bearing,'STAGE2_BEARING_ENVELOPE')
 b2b=box('STAGE2_STAGE1_BEARING_B',(140.0,-SIDECAR_Y,SIDECAR_Z),BEARING_DIMS,col_drive2,m_bearing,'STAGE2_BEARING_ENVELOPE')
 nut2=box('STAGE2_MOVING_NUT_BLOCK',(139.0,-SIDECAR_Y,SIDECAR_Z),NUT_DIMS,col_s2,m_nut,'STAGE2_NUT_ENVELOPE')
 bridge2=box('STAGE2_NUT_BRIDGE',(139.0,-27.0,SIDECAR_Z),(14.0,18.0,2.0),col_s2,m_bracket,'STAGE2_NUT_BRACKET_PROXY')
 riser2=box('STAGE2_NUT_STANDOFF',(139.0,-13.0,7.0),(14.0,6.0,8.0),col_s2,m_bracket,'STAGE2_NUT_BRACKET_PROXY')
 for ob in (screw2,motor2,b2a,b2b):parent_to(ob,s1)
 for ob in (nut2,bridge2,riser2):parent_to(ob,s2)

 key_carriers(scene,s1,s2)
 scene.frame_set(1)
 # Floor, camera lights and render settings.
 floor=box('STUDIO_FLOOR',(-110,0,-20),(760,260,2),col_studio,material('Floor',(0.055,0.065,0.08,1),0.05,0.75),'STUDIO_ONLY')
 floor.location.z=-21*MM
 world=scene.world
 if world:
  world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.025,0.03,0.04,1);world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.35
 def area_light(name,loc,power,size):
  data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size*MM
  ob=bpy.data.objects.new(name,data);col_studio.objects.link(ob);ob.location=Vector(loc)*MM;aim(ob,(-110,0,0));return ob
 area_light('Key_Light',(40,-220,320),2200,240);area_light('Fill_Light',(-360,-80,150),1500,220);area_light('Rim_Light',(-40,250,220),1800,200)
 RENDER_DIR.mkdir(parents=True,exist_ok=True)
 render_camera(scene,'Camera_Stowed_ISO',(130,-390,265),(-100,0,0),690,RENDER_DIR/'dual_actuator_stowed_iso.png')
 scene.frame_set(121)
 render_camera(scene,'Camera_Extended_ISO',(40,-410,255),(-220,0,0),780,RENDER_DIR/'dual_actuator_fully_extended_iso.png')
 scene.frame_set(1)
 render_camera(scene,'Camera_Cross_Section',(620,0,80),(0,0,5),150,RENDER_DIR/'dual_actuator_cross_section.png',(1100,900))
 # Restore a useful viewport pose and save.
 scene.frame_set(1);scene.render.resolution_x=1500;scene.render.resolution_y=950;scene.render.resolution_percentage=100
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 report={
  'schema_version':'1.0','study':'compact_v2_telescopic_dual_actuator_sidecar_mockup_v1',
  'status':'EXTERNAL_DUAL_ACTUATOR_SIDECAR_PACKAGING_MOCKUP_ONLY',
  'source_geometry':'compact_v2_mecanum_arm_telescopic_stops_locks_study_v2',
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha256(OUTPUT),
  'drive_layout':{
   'arm_modules_modelled':1,'stage1_actuator':'root-fixed screw shaft and motor; translating Stage-1 nut',
   'stage2_actuator':'motor and screw shaft carried by Stage 1; translating Stage-2 nut',
   'stage1_stroke_mm':STAGE1_STROKE,'stage2_relative_stroke_mm':STAGE2_RELATIVE,
   'total_tip_stroke_mm':STAGE1_STROKE+STAGE2_RELATIVE,
   'stage1_lead_candidate_mm_per_rev':4.0,'stage2_lead_candidate_mm_per_rev':8.0,
   'stage1_screw_revolutions':STAGE1_STROKE/4.0,'stage2_screw_revolutions':STAGE2_RELATIVE/8.0,
   'stage1_and_stage2_motor_envelopes_per_arm':2,'equivalent_motor_envelopes_for_8_arms':16,
   'stage2_motor_translation_with_stage1_mm':STAGE1_STROKE,
   'required_flexible_service_loop_translation_mm':STAGE1_STROKE,
  },
  'geometry_mm':{
   'root_interval_stowed':[0.0,ROOT_LENGTH],'stage1_interval_stowed':[-115.0,146.0],
   'stage1_interval_full_extension':[-211.0,50.0],
   'stage2_interval_stowed':[-115.0,146.0],'stage2_interval_full_extension':[-403.0,-142.0],
   'root_section_outer_mm':list(ROOT_SECTION),'root_channel_mm':list(ROOT_CHANNEL),
   'stage1_outer_mm':list(STAGE1_SECTION),'stage1_channel_mm':list(STAGE1_CHANNEL),
   'stage2_outer_mm':list(STAGE2_SECTION),'screw_shaft_diameter_mm':SCREW_D,
   'stage1_screw_axis_yz_mm':[SIDECAR_Y,SIDECAR_Z],
   'stage2_screw_axis_yz_mm':[-SIDECAR_Y,SIDECAR_Z],
   'motor_envelope_mm':list(MOTOR_DIMS),'bearing_block_mm':list(BEARING_DIMS),'nut_block_mm':list(NUT_DIMS),
   'external_sidecar_total_width_mm':2*(SIDECAR_Y+max(MOTOR_DIMS[1],NUT_DIMS[1])/2),
   'base_root_beam_width_mm':ROOT_SECTION[0],
   'additional_width_vs_root_beam_mm':2*(SIDECAR_Y+max(MOTOR_DIMS[1],NUT_DIMS[1])/2)-ROOT_SECTION[0],
   'external_package_height_mm':max(ROOT_SECTION[1],SIDECAR_Z+max(MOTOR_DIMS[2],BEARING_DIMS[2],NUT_DIMS[2])/2)+8.0,
  },
  'renders':[str((RENDER_DIR/n).relative_to(ROOT)) for n in ('dual_actuator_stowed_iso.png','dual_actuator_fully_extended_iso.png','dual_actuator_cross_section.png')],
  'authorizations':{
   'actuator_topology_selected':False,'motor_selected':False,'screw_selected':False,
   'bearing_supports_selected':False,'external_sidecar_package_validated_in_vehicle':False,
   'flexible_service_harness_designed':False,'loaded_motion_authorized':False,
   'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False,
  },
  'limitations':[
   'Screw shafts are smooth Ø8 mm envelope proxies; no thread form, root diameter, nut, lubrication or lead profile is modelled.',
   'Motor, bearing, nut and bracket blocks are packaging boxes, not selected components or validated support designs.',
   'The external sidecar increases the nominal cross-section envelope and has not been checked against the complete vehicle, suspension, underbody, yaw bearings or wheel modules.',
   'No 96 mm flexible service harness, bend radius, strain relief, pinch protection or connector arrangement is modelled.',
   'No screw force, torque, buckling, shaft torsion, bearing life, braking, thermal duty, fatigue, loaded motion or manufacturing qualification is included.',
   'The scene is a one-arm packaging mockup, not a complete eight-arm robot drivetrain.',
  ],
 }
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status']);print('SCENE',OUTPUT);print('REPORT',REPORT);print('RENDERS',report['renders']);print('ENVELOPE',report['geometry_mm'])

if __name__=='__main__':main()
