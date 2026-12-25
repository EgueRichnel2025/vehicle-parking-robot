#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a front-left full-vehicle CAD variant for distal-anchor 3:1 cable reeving."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[3]
MM=0.001
BASE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.blend'
BASE_REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json'
SCREEN=ROOT/'simulation/results/compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.json'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.json'
RENDER_DIR=ROOT/'assets/renders/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1'
SAMPLE_FRAMES=(1,61,121,181,241)
POSES={1:(0.0,0.0),61:(48.0,144.0),121:(96.0,288.0),181:(48.0,144.0),241:(0.0,0.0)}
ROOT_RETURN=149.0;FIXED_EXT=400.0;FIXED_RET=600.0;STAGE_LEN=261.0
LANES_EXT=(28.0,32.0,36.0);LANES_RET=(-28.0,-32.0,-36.0)
SHEAVE_R=5.0;SHEAVE_T=2.5;ROPE_D=1.0;Z=-12.0


def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def root_transform(beam):
 vs=[v.co for v in beam.data.vertices];mins=[min(float(v[i]) for v in vs) for i in range(3)];maxs=[max(float(v[i]) for v in vs) for i in range(3)]
 local=Vector((mins[0],(mins[1]+maxs[1])/2,(mins[2]+maxs[2])/2));world=beam.matrix_world@local
 basis=beam.matrix_world.to_3x3();axes=[(basis@Vector(v)).normalized() for v in ((1,0,0),(0,1,0),(0,0,1))]
 M=Matrix.Identity(4)
 for i,a in enumerate(axes):M.col[i].xyz=a
 M.translation=world
 return M,{'root_start_world_mm':[float(x)*1000 for x in world],'axis_x_world':list(axes[0]),'axis_y_world':list(axes[1]),'axis_z_world':list(axes[2])}

def to_world(M,p):return M@Vector(tuple(float(v)*MM for v in p))

def mat(name,rgba,metallic=0.3,roughness=0.35):
 m=bpy.data.materials.new(name);m.diffuse_color=rgba;m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF')
 if b:b.inputs['Base Color'].default_value=rgba;b.inputs['Metallic'].default_value=metallic;b.inputs['Roughness'].default_value=roughness
 return m

def add_mesh(name,verts,faces,col,material,role,metadata=None):
 me=bpy.data.meshes.new(name+'_MESH');me.from_pydata(verts,[],faces);me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
 obj=bpy.data.objects.new(name,me);col.objects.link(obj);obj.data.materials.append(material);obj['study_status']='DISTAL_REEVING_PACKAGING_STUDY_ONLY_NOT_RELEASED';obj['physical_component']=False;obj['dimensioned_for_fabrication']=False;obj['structural_release']=False;obj['manufacturing_release_authorized']=False;obj['topology_role']=role
 for k,v in (metadata or {}).items():obj[k]=v
 return obj

def box_local(name,center,dims,M,col,material,role):
 x,y,z=center;dx,dy,dz=(v/2 for v in dims)
 local=[(x-dx,y-dy,z-dz),(x+dx,y-dy,z-dz),(x+dx,y+dy,z-dz),(x-dx,y+dy,z-dz),
        (x-dx,y-dy,z+dz),(x+dx,y-dy,z+dz),(x+dx,y+dy,z+dz),(x-dx,y+dy,z+dz)]
 verts=[tuple(to_world(M,p)) for p in local];faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 return add_mesh(name,verts,faces,col,material,role,{'center_root_local_mm':list(center),'dimensions_mm':list(dims)})

def cylinder_between(name,a,b,diam,M,col,material,role,segments=12):
 p0=to_world(M,a);p1=to_world(M,b);axis=p1-p0
 if axis.length<1e-9:raise ValueError('zero length tube')
 d=axis.normalized();u=d.cross(Vector((0,1,0)))
 if u.length<1e-8:u=d.cross(Vector((0,0,1)))
 u.normalize();v=d.cross(u).normalized();r=diam*0.0005;verts=[];faces=[]
 for p in (p0,p1):
  for i in range(segments):
   t=2*math.pi*i/segments;verts.append(tuple(p+r*(u*math.cos(t)+v*math.sin(t))))
 faces.append(tuple(reversed(range(segments))));faces.append(tuple(range(segments,2*segments)))
 for i in range(segments):j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
 return add_mesh(name,verts,faces,col,material,role,{'rope_diameter_mm':diam,'centerline_root_local_mm':[list(a),list(b)]})

def sheave(name,center,M,col,material):
 x,y,z=center;verts=[];faces=[];n=48
 for yy in (y-SHEAVE_T/2,y+SHEAVE_T/2):
  for i in range(n):
   a=2*math.pi*i/n;verts.append(tuple(to_world(M,(x+SHEAVE_R*math.cos(a),yy,z+SHEAVE_R*math.sin(a)))))
 faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
 for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
 return add_mesh(name,verts,faces,col,material,'DISTAL_REEVING_SHEAVE_PROXY',{'pitch_diameter_mm':2*SHEAVE_R,'thickness_mm':SHEAVE_T,'center_root_local_mm':list(center),'axis':'Y'})

def polyline_rope(name,points,M,col,material):
 return [cylinder_between(f'{name}_SEG_{i:02d}',a,b,ROPE_D,M,col,material,'WIRE_ROPE_CENTERLINE_PROXY') for i,(a,b) in enumerate(zip(points,points[1:]))]

def set_linear_keys(obj,values,group):
 obj.animation_data_clear()
 for frame,value in values:
  obj.location.x=float(value)*MM;obj.keyframe_insert(data_path='location',frame=frame,group=group)
 action=obj.animation_data.action;slot=obj.animation_data.action_slot
 for layer in action.layers:
  for strip in layer.strips:
   bag=strip.channelbag(slot) if slot else None
   if bag:
    for fc in bag.fcurves:
     for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def set_pin_cycle(pin,values):
 pin.animation_data_clear()
 for frame,y_mm in values:
  pin.location.y=float(y_mm)*MM;pin.keyframe_insert(data_path='location',frame=frame,group='Mechanical lock pin | distal cable cycle')
 action=pin.animation_data.action;slot=pin.animation_data.action_slot
 for layer in action.layers:
  for strip in layer.strips:
   bag=strip.channelbag(slot) if slot else None
   if bag:
    for fc in bag.fcurves:
     for kp in fc.keyframe_points:kp.interpolation='LINEAR'

def aim(obj,target):obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def render(scene,name,loc,target,scale,path,size=(1600,1000)):
 data=bpy.data.cameras.new(name+'_DATA');cam=bpy.data.objects.new(name,data);scene.collection.objects.link(cam);cam.location=Vector(loc)*MM;aim(cam,Vector(target)*MM);data.type='ORTHO';data.ortho_scale=scale*MM;scene.camera=cam
 scene.render.resolution_x=size[0];scene.render.resolution_y=size[1];scene.render.resolution_percentage=100;scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
 bpy.data.objects.remove(cam,do_unlink=True);bpy.data.cameras.remove(data)

def main():
 for p in (BASE,BASE_REPORT,SCREEN):
  if not p.is_file():raise FileNotFoundError(p)
 base=json.loads(BASE_REPORT.read_text());screen=json.loads(SCREEN.read_text())
 bpy.ops.wm.open_mainfile(filepath=str(BASE));scene=bpy.context.scene
 module=next(m for m in base['system']['modules'] if m['robot']=='Front' and m['sx']==-1 and m['sy']==-1)
 beam=bpy.data.objects[module['arm_beam']];rotor=beam.parent;M,datum=root_transform(beam)
 stage1=bpy.data.objects[module['stage1']];stage2=bpy.data.objects[module['stage2']]
 set_linear_keys(stage1,[(f,p[0]) for f,p in POSES.items()],'Stage 1 | simultaneous distal reeving motion')
 set_linear_keys(stage2,[(f,p[1]) for f,p in POSES.items()],'Stage 2 | simultaneous distal reeving motion')
 # Keep and retime all front-left cross pins for the two safe end states.
 pin_sched=[];beam_y=float(beam.location.y)*1000.0
 for pin in [o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in {'OUTER_STAGE_REMOVABLE_CROSS_PIN','INNER_STAGE_REMOVABLE_CROSS_PIN'} and 'Front | sx-1 sy-1' in o.name]:
  token=pin.name.split(' |')[0];sgn=1.0 if token.rsplit('_',1)[-1]=='+1' else -1.0
  if 'OUTER_STAGE_STOWED' in token:nom=beam_y+sgn*27.0;wd=13.0;ins={1,241};station='OUTER_STAGE_STOWED'
  elif 'OUTER_STAGE_DEPLOYED' in token:nom=beam_y+sgn*27.0;wd=13.0;ins={121};station='OUTER_STAGE_DEPLOYED'
  elif 'INNER_STAGE_NESTED' in token:nom=beam_y+sgn*18.5;wd=10.0;ins={1,241};station='INNER_STAGE_NESTED'
  elif 'INNER_STAGE_EXTENDED' in token:nom=beam_y+sgn*18.5;wd=10.0;ins={121};station='INNER_STAGE_EXTENDED'
  else:raise RuntimeError(pin.name)
  values=[(f,nom+(0.0 if f in ins else sgn*wd)) for f in SAMPLE_FRAMES]
  set_pin_cycle(pin,values);pin_sched.append({'pin':pin.name,'station':station,'inserted_frames':sorted(ins)})
 if len(pin_sched)!=8:raise RuntimeError('Expected eight front-left lock pins')
 # Create a dedicated hardware collection, all modeled in root-beam local coordinates.
 col=bpy.data.collections.new('95 | Distal-anchor differential cable reeving | front-left');scene.collection.children.link(col)
 m_support=mat('Distal reeving supports | graphite',(0.17,0.19,0.22,1),0.55,0.32)
 m_plate=mat('Support plates | dark steel',(0.30,0.34,0.38,1),0.65,0.3)
 m_sheave=mat('Cable sheaves | bronze',(0.78,0.48,0.16,1),0.7,0.25)
 m_ext=mat('Extension rope | teal',(0.10,0.70,0.50,1),0.15,0.28)
 m_ret=mat('Retraction rope | red orange',(0.85,0.24,0.16,1),0.15,0.28)
 m_anchor=mat('Distal anchors | gold',(0.90,0.68,0.16,1),0.35,0.28)
 # Stationary support booms/plates, reflecting the proxy envelope screen (8x8mm boom sections).
 for name,x0,x1,y in (('EXTENSION',ROOT_RETURN,FIXED_EXT,48.0),('RETRACTION',ROOT_RETURN,FIXED_RET,-48.0)):
  box_local(f'{name}_FIXED_SUPPORT_BOOM',( (x0+x1)/2.0,y,Z),(x1-x0,14.0,14.0),M,col,m_support,'STATIONARY_REEVING_SUPPORT_BOOM_PROXY')
  root_plate_y=42.0 if y>0 else -42.0
  box_local(f'{name}_ROOT_MOUNT_PLATE',(ROOT_RETURN,root_plate_y,Z),(18.0,18.0,18.0),M,col,m_plate,'ROOT_REEVING_SUPPORT_PLATE_PROXY')
  tie_y=34.0 if y>0 else -34.0
  box_local(f'{name}_ROOT_SADDLE_TIE',(ROOT_RETURN-10.0,tie_y,Z),(28.0,22.0,20.0),M,col,m_support,'ROOT_BEAM_TO_REEVING_BOOM_SADDLE_PROXY')
  distal_y=45.0 if y>0 else -45.0
  box_local(f'{name}_DISTAL_MOUNT_PLATE',(x1,distal_y,Z),(20.0,20.0,20.0),M,col,m_plate,'DISTAL_FIXED_REEVING_SUPPORT_PLATE_PROXY')
 # Fixed multi-groove block housings and sheaves; dimensions match the vehicle-envelope screen.
 box_local('EXTENSION_FIXED_MULTIGROOVE_BLOCK_HOUSING',(FIXED_EXT,32.0,Z),(24.0,18.0,18.0),M,col,m_anchor,'FIXED_EXTENSION_REEVING_BLOCK_PROXY')
 box_local('RETRACTION_FIXED_MULTIGROOVE_BLOCK_HOUSING',(FIXED_RET,-32.0,Z),(24.0,18.0,18.0),M,col,m_anchor,'FIXED_RETRACTION_REEVING_BLOCK_PROXY')
 # Root return block housings remain inside the same supported root station.
 box_local('EXTENSION_ROOT_RETURN_BLOCK_HOUSING',(ROOT_RETURN,32.0,Z),(14.0,18.0,18.0),M,col,m_anchor,'ROOT_EXTENSION_RETURN_BLOCK_PROXY')
 box_local('RETRACTION_ROOT_RETURN_BLOCK_HOUSING',(ROOT_RETURN,-32.0,Z),(14.0,18.0,18.0),M,col,m_anchor,'ROOT_RETRACTION_RETURN_BLOCK_PROXY')
 # Fixed block and sheave lanes.
 for lane in LANES_EXT:
  sheave(f'EXT_ROOT_RETURN_SHEAVE_Y{lane:g}',(ROOT_RETURN,lane,Z),M,col,m_sheave)
  sheave(f'EXT_FIXED_BLOCK_SHEAVE_Y{lane:g}',(FIXED_EXT,lane,Z),M,col,m_sheave)
  sheave(f'EXT_STAGE1_MOVING_SHEAVE_Y{lane:g}',(POSES[121][0]+STAGE_LEN,lane,Z),M,col,m_sheave)
 for lane in LANES_RET:
  sheave(f'RET_ROOT_RETURN_SHEAVE_Y{lane:g}',(ROOT_RETURN,lane,Z),M,col,m_sheave)
  sheave(f'RET_FIXED_BLOCK_SHEAVE_Y{lane:g}',(FIXED_RET,lane,Z),M,col,m_sheave)
  sheave(f'RET_STAGE1_MOVING_SHEAVE_Y{lane:g}',(POSES[121][0]+STAGE_LEN,lane,Z),M,col,m_sheave)
 # Distal end-cap/anchor brackets for Stage 1 and Stage 2, shown at full extension.
 p1=POSES[121][0]+STAGE_LEN;p2=POSES[121][1]+STAGE_LEN
 box_local('STAGE1_DISTAL_REEVING_CROSSHEAD',(p1,0.0,Z),(22.0,84.0,18.0),M,col,m_anchor,'STAGE1_DISTAL_MOVING_BLOCK_PROXY')
 box_local('STAGE2_DISTAL_ROPE_ANCHOR_CROSSHEAD',(p2,0.0,Z),(18.0,80.0,16.0),M,col,m_anchor,'STAGE2_DISTAL_ANCHOR_BLOCK_PROXY')
 # Ropes are a static full-extension display. Their dynamic path is validated separately at each sample.
 # Flatten extension strands while keeping each routed span identifiable.
 ext_segments=[((p2,LANES_EXT[0],Z),(ROOT_RETURN,LANES_EXT[0],Z)),((ROOT_RETURN,LANES_EXT[0],Z),(FIXED_EXT,LANES_EXT[0],Z))]
 ext_segments.extend(((FIXED_EXT,y,Z),(p1,y,Z)) for y in LANES_EXT)
 for i,(a,b) in enumerate(ext_segments):cylinder_between(f'EXTENSION_ROPE_SPAN_{i:02d}',a,b,ROPE_D,M,col,m_ext,'WIRE_ROPE_CENTERLINE_PROXY')
 ret_segments=[((p2,LANES_RET[0],Z),(FIXED_RET,LANES_RET[0],Z)),((FIXED_RET,LANES_RET[0],Z),(ROOT_RETURN,LANES_RET[0],Z))]
 ret_segments.extend(((ROOT_RETURN,y,Z),(p1,y,Z)) for y in LANES_RET)
 for i,(a,b) in enumerate(ret_segments):cylinder_between(f'RETRACTION_ROPE_SPAN_{i:02d}',a,b,ROPE_D,M,col,m_ret,'WIRE_ROPE_CENTERLINE_PROXY')
 # End clamps / anchor plates at the distal Stage-2 station.
 box_local('STAGE2_EXTENSION_DEAD_END_CLAMP',(p2,LANES_EXT[0],Z),(10.0,8.0,8.0),M,col,m_anchor,'STAGE2_DISTAL_EXTENSION_CABLE_TERMINATION_PROXY')
 box_local('STAGE2_RETRACTION_DEAD_END_CLAMP',(p2,LANES_RET[0],Z),(10.0,8.0,8.0),M,col,m_anchor,'STAGE2_DISTAL_RETRACTION_CABLE_TERMINATION_PROXY')
 # Make the full cable/support assembly follow the arm's yaw rotor while preserving its current world pose.
 for obj in list(col.objects):
  world=obj.matrix_world.copy()
  obj.parent=rotor
  obj.matrix_parent_inverse=rotor.matrix_world.inverted()
  obj.matrix_world=world
  obj['rotor_attached']=True

 # Studio lights and render views of the full vehicle integrated arm.
 studio=bpy.data.collections.new('96 | Distal reeving studio');scene.collection.children.link(studio)
 if scene.world:
  scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.025,0.03,0.04,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.45
 def light(name,loc,power,size):
  d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size*MM;o=bpy.data.objects.new(name,d);studio.objects.link(o);o.location=to_world(M,loc);aim(o,to_world(M,(330,0,0)))
 light('Key',(350,-320,240),2000,260);light('Fill',(500,260,160),1500,240);light('Rim',(50,40,260),1200,200)
 RENDER_DIR.mkdir(parents=True,exist_ok=True)
 scene.frame_start=1;scene.frame_end=241;scene.frame_set(121);bpy.context.view_layer.update()
 # Camera in world space using root local target transformed through M.
 def camera(name,loc,target,scale,path,size=(1600,1000)):
  d=bpy.data.cameras.new(name+'_DATA');o=bpy.data.objects.new(name,d);studio.objects.link(o);o.location=to_world(M,loc);aim(o,to_world(M,target));d.type='ORTHO';d.ortho_scale=scale*MM
  scene.camera=o;scene.render.resolution_x=size[0];scene.render.resolution_y=size[1];scene.render.resolution_percentage=100;scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);bpy.data.objects.remove(o,do_unlink=True);bpy.data.cameras.remove(d)
 camera('Camera_Distal_Extended',(520,-750,600),(390,0,0),900,RENDER_DIR/'distal_reeving_integrated_full_extension.png')
 camera('Camera_Fixed_Supports',(520,-1000,180),(440,0,-10),900,RENDER_DIR/'distal_reeving_fixed_support_booms.png')
 camera('Camera_Top_Layout',(450,-1100,750),(410,0,-10),950,RENDER_DIR/'distal_reeving_top_layout.png')
 scene.frame_set(121);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 report={
  'schema_version':'1.0','study':'compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1',
  'status':'DISTAL_ANCHOR_REEVING_VEHICLE_SCENE_BUILT_STUDY_ONLY_SUPPORTS_UNQUALIFIED',
  'source_vehicle_scene':str(BASE.relative_to(ROOT)),'source_vehicle_scene_sha256':sha256(BASE),
  'source_proxy_screen':str(SCREEN.relative_to(ROOT)),
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha256(OUTPUT),
  'integrated_module':'Front_-1_-1','root_beam':beam.name,'rotor':rotor.name,'root_datum':datum,
  'motion_schedule':{str(f):{'stage1_mm':a,'stage2_absolute_mm':b,'stage2_relative_mm':b-a} for f,(a,b) in POSES.items()},
  'hardware_inventory':{
   'stationary_support_booms':2,'root_mount_plates':2,'distal_fixed_mount_plates':2,
   'fixed_extension_sheaves':3,'fixed_retraction_sheaves':3,
   'fixed_multigroove_block_housings':2,'root_return_block_housings':2,'root_beam_saddle_ties':2,
   'root_extension_return_sheaves':3,'root_retraction_return_sheaves':3,
   'stage1_extension_moving_sheaves':3,'stage1_retraction_moving_sheaves':3,
   'stage1_distal_crosshead':1,'stage2_distal_crosshead':1,
   'rope_spans':len(ext_segments)+len(ret_segments),'stage2_distal_termination_clamps':2,
   'stage1_and_stage2_lock_pin_shafts_retimed':len(pin_sched),
   'yaw_rotor_parented_hardware_meshes':len([o for o in col.objects if o.parent==rotor]),
  },
  'fixed_support_geometry_mm':{'extension_block_x':FIXED_EXT,'retraction_block_x':FIXED_RET,
   'extension_boom_length_mm':FIXED_EXT-ROOT_RETURN,'retraction_boom_length_mm':FIXED_RET-ROOT_RETURN,
   'boom_section_mm':[14.0,14.0],'root_mount_plate_mm':[18.0,18.0,18.0],'root_saddle_tie_mm':[28.0,22.0,20.0],'distal_mount_plate_mm':[20.0,20.0,20.0]},
  'vehicle_proxy_screen':screen['clearance_results'],
  'renders':[str((RENDER_DIR/n).relative_to(ROOT)) for n in ('distal_reeving_integrated_full_extension.png','distal_reeving_fixed_support_booms.png','distal_reeving_top_layout.png')],
  'lock_pin_schedule':pin_sched,
  'authorizations':{'distal_reeving_selected':False,'fixed_chassis_supports_designed':False,'rope_selected':False,
   'sheaves_selected':False,'tensioning_and_equalization_designed':False,'stage1_actuator_selected':False,
   'full_vehicle_clearance_validated':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':[
   'The cable/support assembly is parented to the front-left yaw rotor, but dynamic yaw-angle motion is not animated or collision-checked.',
   'This scene shows a front-left only full-vehicle distal reeving mock-up; other seven arms are still the original sequential reference geometry.',
   'Stationary 8x8mm support booms and 14/16mm support plates are envelope proxies only; no weld/bolt/fitting or chassis datum has been measured.',
   'Fixed pulley blocks at400 and600mm are schematic; no actual multi-groove reeving block or continuous rope crossover is designed.',
   'Ropes are straight spans with schematic sheave discs; no wrap arcs, grooves, fleet angle, cable sag, tension or preload is represented.',
   'Moving distal crossheads and anchors are envelope boxes without designed end-cap attachment, fastening, local reinforcement or structural verification.',
   'The full-vehicle screen uses 21-position proxy obstacles and is not an OEM surface scan or dynamic clearance proof.',
   'No wire-rope selection, fatigue, sheave bearing design, tensioner, root actuator, force sizing, FEA, loaded motion or manufacturing release is included.',
  ],
  'outputs':{'builder':'simulation/experiments/mechanical-design/build_compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.py','scene':str(OUTPUT.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT))}}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status'],'INVENTORY',report['hardware_inventory']);print('SCENE',OUTPUT,'REPORT',REPORT);print('RENDERS',report['renders'])
if __name__=='__main__':main()
