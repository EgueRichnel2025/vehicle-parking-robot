#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a schematic CAD scene for paired differential cable telescope reeving."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
MM=0.001
REPORT=ROOT/'simulation/results/compact_v2_telescopic_differential_cable_reeving_v1.json'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_differential_cable_reeving_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_telescopic_differential_cable_reeving_study_v1.json'
RENDER_DIR=ROOT/'assets/renders/compact_v2_telescopic_differential_cable_reeving_study_v1'
R=5.0;T=2.5;CABLE_D=1.0
L_ROOT=149.0;L_STAGE=261.0;X_REAR=-30.0;X_FRONT=149.0
Y_EXT=30.0;Y_RET=-30.0;Y_RET_RETURN=-36.0;Z=0.0
POSES=(('STOWED',0.0,0.0),('FULLY_EXTENDED',96.0,288.0))

def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def mat(name,rgba,metallic=0.0,roughness=0.4):
 m=bpy.data.materials.new(name);m.diffuse_color=rgba;m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 if b:b.inputs['Base Color'].default_value=rgba;b.inputs['Metallic'].default_value=metallic;b.inputs['Roughness'].default_value=roughness
 return m

def new_collection(name):
 c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c);return c

def add_mesh(name,verts,faces,col,material,role,metadata=None):
 me=bpy.data.meshes.new(name+'_MESH');me.from_pydata([tuple(float(v)*MM for v in p) for p in verts],[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
 ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.data.materials.append(material)
 ob['study_status']='REEVING_SCHEMATIC_ONLY_NOT_RELEASED';ob['physical_component']=False;ob['dimensioned_for_fabrication']=False;ob['structural_release']=False;ob['manufacturing_release_authorized']=False;ob['topology_role']=role
 for k,v in (metadata or {}).items():ob[k]=v
 return ob

def box(name,center,dims,col,material,role):
 x,y,z=center;dx,dy,dz=[d/2 for d in dims]
 v=[(x-dx,y-dy,z-dz),(x+dx,y-dy,z-dz),(x+dx,y+dy,z-dz),(x-dx,y+dy,z-dz),
    (x-dx,y-dy,z+dz),(x+dx,y-dy,z+dz),(x+dx,y+dy,z+dz),(x-dx,y+dy,z+dz)]
 f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 return add_mesh(name,v,f,col,material,role,{'center_mm':list(center),'dimensions_mm':list(dims)})

def rect_tube(name,x0,x1,ow,oh,iw,ih,col,material,role):
 ol=[(-ow/2,-oh/2),(ow/2,-oh/2),(ow/2,oh/2),(-ow/2,oh/2)]
 il=[(-iw/2,-ih/2),(iw/2,-ih/2),(iw/2,ih/2),(-iw/2,ih/2)]
 v=[]
 for x,loop in ((x0,ol),(x0,il),(x1,ol),(x1,il)):v.extend((x,y,z) for y,z in loop)
 f=[]
 for i in range(4):
  j=(i+1)%4;f.extend([(i,j,8+j,8+i),(4+j,4+i,12+i,12+j),(i,4+i,4+j,j),(8+j,12+j,12+i,8+i)])
 return add_mesh(name,v,f,col,material,role,{'outer_section_mm':[ow,oh],'inner_channel_mm':[iw,ih],'axial_interval_mm':[x0,x1]})

def cylinder_between(name,p0,p1,diam,col,material,role,segments=16):
 a=Vector(p0);b=Vector(p1);axis=b-a
 if axis.length<1e-8:raise ValueError('Cable segment has zero length')
 direction=axis.normalized();u=direction.cross(Vector((0,1,0)))
 if u.length<1e-6:u=direction.cross(Vector((1,0,0)))
 u.normalize();v=direction.cross(u).normalized();rad=diam/2
 verts=[];faces=[]
 for point in (a,b):
  for i in range(segments):
   theta=2*math.pi*i/segments;verts.append(tuple(point+rad*(u*math.cos(theta)+v*math.sin(theta))))
 faces.append(tuple(reversed(range(segments))));faces.append(tuple(range(segments,2*segments)))
 for i in range(segments):j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
 return add_mesh(name,verts,faces,col,material,role,{'cable_diameter_mm':diam,'segment_start_mm':list(p0),'segment_end_mm':list(p1)})

def pulley(name,center,col,material):
 x,y,z=center;verts=[];faces=[];seg=48
 # Axle along Y; wheel plane is X-Z.
 for yy in (y-T/2,y+T/2):
  for i in range(seg):
   a=2*math.pi*i/seg;verts.append((x+R*math.cos(a),yy,z+R*math.sin(a)))
 faces.append(tuple(reversed(range(seg))));faces.append(tuple(range(seg,2*seg)))
 for i in range(seg):j=(i+1)%seg;faces.append((i,j,seg+j,seg+i))
 return add_mesh(name,verts,faces,col,material,'CABLE_SHEAVE_PITCH_DIAMETER_PROXY',{'pitch_diameter_mm':2*R,'axial_thickness_mm':T,'center_mm':list(center),'axis':'Y'})

def arc_points(cx,cy,cz,r,a0,a1,steps=20):
 return [(cx+r*math.cos(a0+(a1-a0)*i/steps),cy,cz+r*math.sin(a0+(a1-a0)*i/steps)) for i in range(steps+1)]

def cable_polyline(name,points,col,material):
 obs=[]
 for i,(a,b) in enumerate(zip(points,points[1:])):
  obs.append(cylinder_between(f'{name}_SEG_{i:02d}',a,b,CABLE_D,col,material,'WIRE_ROPE_CENTERLINE_PROXY'))
 return obs

def pose_group(label,x1,x2,materials,root_col,studio):
 col=new_collection(f'{label} | {"fully nested" if x1==0 else "full extension"}')
 frame_z=0.0 if label=='STOWED' else 0.0
 # Fixed root reference and telescopic members.
 rect_tube(f'{label}_ROOT_BEAM',0.0,L_ROOT,54.0,16.0,40.0,12.0,col,materials['root'],'FIXED_ROOT_GUIDE')
 rect_tube(f'{label}_STAGE1',x1,x1+L_STAGE,38.0,10.0,28.0,5.5,col,materials['s1'],'MOVING_STAGE_1')
 box(f'{label}_STAGE2',(x2+L_STAGE/2,0.0,0.0),(L_STAGE,26.0,4.5),col,materials['s2'],'MOVING_STAGE_2')
 # Extension path: Stage-1 proximal anchor -> rear root sheave -> Stage-1 distal sheave -> Stage-2 proximal anchor.
 ext_root=(X_REAR,Y_EXT,0.0);ext_stage1=(x1+L_STAGE,Y_EXT,0.0)
 ext_points=[(x1,Y_EXT,R),(X_REAR,Y_EXT,R)]
 ext_points+=arc_points(X_REAR,Y_EXT,0.0,R,math.pi/2,3*math.pi/2,24)[1:]
 ext_points.append((x1+L_STAGE,Y_EXT,-R))
 ext_points+=arc_points(x1+L_STAGE,Y_EXT,0.0,R,3*math.pi/2,5*math.pi/2,24)[1:]
 ext_points.append((x2,Y_EXT,R))
 pulley(f'{label}_EXT_ROOT_REAR_SHEAVE',ext_root,col,materials['sheave'])
 pulley(f'{label}_EXT_STAGE1_DISTAL_SHEAVE',ext_stage1,col,materials['sheave'])
 cable_polyline(f'{label}_EXTENSION_CABLE',ext_points,col,materials['ext_cable'])
 box(f'{label}_EXT_STAGE1_ANCHOR',(x1,Y_EXT,R),(5.0,3.0,3.0),col,materials['anchor'],'EXTENSION_CABLE_ANCHOR_PROXY')
 box(f'{label}_EXT_STAGE2_ANCHOR',(x2,Y_EXT,R),(5.0,3.0,3.0),col,materials['anchor'],'EXTENSION_CABLE_ANCHOR_PROXY')
 # Retraction path: Stage-2 distal anchor -> Stage-1 proximal sheave -> root front sheave -> separated return lane.
 ret_stage1=(x1,Y_RET,0.0);ret_root=(X_FRONT,Y_RET,0.0)
 ret_points=[(x2+L_STAGE,Y_RET,-R),(x1,Y_RET,-R)]
 ret_points+=arc_points(x1,Y_RET,0.0,R,-math.pi/2,math.pi/2,24)[1:]
 ret_points.append((X_FRONT,Y_RET,R))
 ret_points+=arc_points(X_FRONT,Y_RET,0.0,R,math.pi/2,3*math.pi/2,24)[1:]
 ret_points.append((X_FRONT,Y_RET_RETURN,-R))
 ret_points.append((x1,Y_RET_RETURN,-R))
 pulley(f'{label}_RET_STAGE1_PROXIMAL_SHEAVE',ret_stage1,col,materials['sheave'])
 pulley(f'{label}_RET_ROOT_FRONT_SHEAVE',ret_root,col,materials['sheave'])
 cable_polyline(f'{label}_RETRACTION_CABLE',ret_points,col,materials['ret_cable'])
 box(f'{label}_RET_STAGE2_ANCHOR',(x2+L_STAGE,Y_RET,-R),(5.0,3.0,3.0),col,materials['anchor'],'RETRACTION_CABLE_ANCHOR_PROXY')
 box(f'{label}_RET_STAGE1_ANCHOR',(x1,Y_RET_RETURN,-R),(5.0,3.0,3.0),col,materials['anchor'],'RETRACTION_CABLE_ANCHOR_PROXY')
 # Root reversing transfer eye on the separate return lane.
 box(f'{label}_RET_ROOT_RETURN_GUIDE',(X_FRONT,Y_RET_RETURN,-R),(4.0,3.0,3.0),col,materials['anchor'],'RETRACTION_RETURN_LANE_GUIDE_PROXY')
 return col

def aim(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def camera_render(scene,name,loc,target,ortho,path):
 d=bpy.data.cameras.new(name+'_DATA');o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=Vector(loc)*MM;aim(o,Vector(target)*MM);d.type='ORTHO';d.ortho_scale=ortho*MM;scene.camera=o
 scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
 bpy.data.objects.remove(o,do_unlink=True);bpy.data.cameras.remove(d)

def main():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for c in list(bpy.data.collections):
  if c.name!='Collection':bpy.data.collections.remove(c)
 scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100
 if scene.world:
  scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.025,0.03,0.04,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.45
 mats={
  'root':mat('Root beam',(0.20,0.24,0.28,1),0.55,0.35),
  's1':mat('Stage 1',(0.20,0.42,0.62,1),0.45,0.3),
  's2':mat('Stage 2',(0.65,0.70,0.75,1),0.7,0.25),
  'sheave':mat('Sheaves',(0.85,0.55,0.16,1),0.65,0.25),
  'ext_cable':mat('Extension wire rope',(0.12,0.75,0.55,1),0.25,0.3),
  'ret_cable':mat('Retraction wire rope',(0.90,0.30,0.22,1),0.25,0.3),
  'anchor':mat('Cable anchors',(0.85,0.72,0.24,1),0.45,0.3),
 }
 pose_group('STOWED',0.0,0.0,mats,None,None)
 pose_group('FULLY_EXTENDED',96.0,288.0,mats,None,None)
 # The full-extension group is the default visible pose; stowed remains available for comparison.
 stowed=bpy.data.collections['STOWED | fully nested'];extended=bpy.data.collections['FULLY_EXTENDED | full extension']
 stowed.hide_render=True;extended.hide_render=False
 studio=new_collection('90 | Studio')
 floor=box('STUDIO_FLOOR',(260,0,-18),(780,220,2),studio,mat('Floor',(0.06,0.07,0.08,1),0.05,0.8),'STUDIO_ONLY')
 def light(name,loc,power,size):
  d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size*MM;o=bpy.data.objects.new(name,d);studio.objects.link(o);o.location=Vector(loc)*MM;aim(o,(250,0,0))
 light('Key',(150,-350,300),2400,280);light('Fill',(450,300,200),1700,260);light('Rim',(-100,40,240),1400,220)
 RENDER_DIR.mkdir(parents=True,exist_ok=True)
 camera_render(scene,'Camera_Full_Extension',(280,-650,480),(265,0,0),800,RENDER_DIR/'differential_cables_full_extension.png')
 extended.hide_render=True;stowed.hide_render=False
 camera_render(scene,'Camera_Stowed',(100,-540,360),(130,0,0),700,RENDER_DIR/'differential_cables_stowed.png')
 stowed.hide_render=True;extended.hide_render=False
 camera_render(scene,'Camera_Top_Layout',(280,-700,700),(265,0,0),820,RENDER_DIR/'differential_cables_top_layout.png')
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 data={
  'schema_version':'1.0','study':'compact_v2_telescopic_differential_cable_reeving_study_v1',
  'status':'TWO_OPPOSED_CABLE_PATHS_SCHEMATIC_BUILT_STUDY_ONLY',
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha256(OUTPUT),
  'source_kinematic_report':str(REPORT.relative_to(ROOT)),
  'pose_groups':{'stowed':{'stage1_mm':0.0,'stage2_absolute_mm':0.0,'stage2_relative_mm':0.0},
                 'fully_extended':{'stage1_mm':96.0,'stage2_absolute_mm':288.0,'stage2_relative_mm':192.0}},
  'hardware_proxy_inventory':{
   'wire_rope_paths':4,'sheave_discs':8,'wire_rope_diameter_mm':CABLE_D,
   'sheave_pitch_diameter_mm':2*R,'sheave_thickness_mm':T,
   'extension_root_rear_sheave_count_per_pose':1,'extension_stage1_distal_sheave_count_per_pose':1,
   'retraction_stage1_proximal_sheave_count_per_pose':1,'retraction_root_front_sheave_count_per_pose':1,
   'anchor_and_return_guide_blocks_per_pose':5,
  },
  'nominal_side_envelope_mm':{'max_positive_y_mm':Y_EXT+T/2,'max_negative_y_mm':Y_RET_RETURN-0.5,
                              'overall_width_mm':(Y_EXT+T/2)-(Y_RET_RETURN-0.5),
                              'root_beam_width_mm':54.0},
  'renders':[str((RENDER_DIR/n).relative_to(ROOT)) for n in ('differential_cables_full_extension.png','differential_cables_stowed.png','differential_cables_top_layout.png')],
  'authorizations':{'cable_architecture_selected':False,'wire_rope_selected':False,'sheaves_selected':False,
                    'anchors_and_tensioners_designed':False,'stage1_actuator_selected':False,
                    'full_vehicle_clearance_validated':False,'loaded_motion_authorized':False,
                    'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':[
   'The scene is a schematic packaging drawing; cable curves are segmented cylinders and sheaves are solid discs without grooves, flanges, shafts or bearings.',
   'The retracting cable uses a separate return lane and short root crossover guide; detailed groove-transfer and rope fleet-angle geometry is not resolved.',
   'The sheave discs and cable tracks have not been integrated into the full vehicle scene or checked against underbody, suspension, Mecanum wheels or yaw pivot.',
   'Both cables are tension-only. Preload, equalization, turnbuckles, tensioners and fail-safe retention are not designed.',
   'The simultaneous 3:1 stage motion differs from the previous sequential telescope profile.',
   'No Stage-1 actuator, cable tension, anchor strength, sheave bearing life, cable fatigue, FEA, loaded motion or manufacturing release is included.',
  ],
 }
 BUILD.parent.mkdir(parents=True,exist_ok=True);BUILD.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',data['status'],'SCENE',OUTPUT,'REPORT',BUILD,'ENVELOPE',data['nominal_side_envelope_mm'])
 print('RENDERS',data['renders'])
if __name__=='__main__':main()
