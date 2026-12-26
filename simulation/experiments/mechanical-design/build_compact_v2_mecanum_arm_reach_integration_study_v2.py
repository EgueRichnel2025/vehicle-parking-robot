#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Integrate a deployed telescopic reach path with the existing V6 tyre shoes."""
from __future__ import annotations
import hashlib, importlib.util, json, sys, math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
MM=0.001
V5_SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v5.blend"
V5_REPORT=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.json"
V6_SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v6.blend"
V6_REPORT=ROOT/"cad/reports/robot/wheel_contact_shoes_prototype_v6.json"
V6_VALIDATION=ROOT/"cad/reports/robot/wheel_contact_shoes_prototype_v6_validation.json"
UNDERBODY=ROOT/"cad/reports/robot/underbody_component_collision_report_v1_1.json"
UNDERBODY=ROOT/"cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUTPUT=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend"
REPORT=ROOT/"cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json"
RENDER=ROOT/"assets/renders/compact_v2_mecanum_arm_reach_integration_study_v2/front_left_deployed_reach.png"
OVERLAP_MM=30.0
SLIDER_WIDTH_MM=30.0
SLIDER_HEIGHT_MM=6.0
CHANNEL_WIDTH_MM=40.0
CHANNEL_HEIGHT_MM=10.0
DISTAL_POST_WIDTH_MM=12.0
OFFSET_LINK_THICKNESS_MM=12.0
OFFSET_LINK_WIDTH_MM=22.0
OFFSET_LINK_Z_MM=-66.0

spec=importlib.util.spec_from_file_location("yaw_geometry",ROOT/"simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py")
geom=importlib.util.module_from_spec(spec);sys.modules[spec.name]=geom;spec.loader.exec_module(geom)

def sha256(path:Path)->str:
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def add_local_box(name,center,dims,collection,material,role):
 return geom.object_from_mesh(name,geom.mesh_box(name,center,dims),collection,material,role,
  nominal_dimensions_mm=list(dims),study_only=True,physical_part=False,dimensioned_for_fabrication=False)

def mesh_cylinder_between_mm(name,p0,p1,diameter_mm,segments=96):
 a=Vector(p0)*MM;b=Vector(p1)*MM;axis=b-a;length=axis.length
 if length<=1e-9:raise ValueError('Cylinder centreline segment has zero length')
 quat=axis.normalized().to_track_quat('Z','Y');radius=diameter_mm*MM/2.0;center=(a+b)/2.0;verts=[]
 for z in (-length/2.0,length/2.0):
  for i in range(segments):
   theta=2.0*math.pi*i/segments;local=Vector((radius*math.cos(theta),radius*math.sin(theta),z));verts.append(tuple(center+quat@local))
 faces=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]
 for i in range(segments):
  j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(verts,[],faces);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update();return mesh

def parent_local(obj,parent):
 geom.parent_local(obj,parent)

def parent_preserve_world(obj,parent):
 world=obj.matrix_world.copy()
 obj.parent=parent
 obj.matrix_parent_inverse=parent.matrix_world.inverted()
 obj.matrix_world=world

def main():
 for p in (V5_SCENE,V5_REPORT,V6_SCENE,V6_REPORT,V6_VALIDATION,UNDERBODY):
  if not p.is_file():raise FileNotFoundError(p)
 v5=json.loads(V5_REPORT.read_text(encoding='utf-8'))
 v6=json.loads(V6_REPORT.read_text(encoding='utf-8'))
 v6v=json.loads(V6_VALIDATION.read_text(encoding='utf-8'))
 if v6v.get('underbody_aabb_screen',{}).get('aabb_intersection_3d_pairs')!=0:raise RuntimeError('V6 contact shoe source is not independently clear of its source underbody proxies')
 bpy.ops.wm.open_mainfile(filepath=str(V5_SCENE));scene=bpy.context.scene;scene.frame_set(51);bpy.context.view_layer.update()
 # Freeze the V5 lift/yaw modules in their independently screened deployed pose.
 frozen=[]
 for module in v5['system']['modules']:
  for name in (module['rotor'],module['yoke']):
   obj=bpy.data.objects[name];world=obj.matrix_world.copy();obj.animation_data_clear();obj.matrix_world=world;frozen.append(name)
 bpy.context.view_layer.update()
 collection=bpy.data.collections.new('11 | Deployed telescopic arm reach and V6 tyre contact integration')
 scene.collection.children.link(collection)
 mat_slider=geom.make_material('ARM REACH | Inner telescopic member',(0.36,0.48,0.58,1.0),0.62)
 mat_bracket=geom.make_material('ARM REACH | Distal drop and offset bracket',(0.72,0.42,0.16,1.0),0.55)
 imported_names=[]
 for module in v5['system']['modules']:
  axle=module['robot'];side='Left' if int(module['sy'])<0 else 'Right';shoe_sx=-int(module['sx'])
  tag=f'{axle}_{side}_sx{shoe_sx:+d}'
  imported_names.extend([tag+'_Contact_Rubber',tag+'_Contact_Backing',tag+'_Lift_Stem',tag+'_Spherical_Seat'])
 with bpy.data.libraries.load(str(V6_SCENE),link=False) as (data_from,data_to):
  available=set(data_from.objects);missing=[n for n in imported_names if n not in available]
  if missing:raise KeyError(f'Missing V6 contact objects: {missing}')
  data_to.objects=imported_names
 imported={}
 for obj in data_to.objects:
  if obj is None:continue
  for old_collection in list(obj.users_collection):old_collection.objects.unlink(obj)
  collection.objects.link(obj);imported[obj.name]=obj
 bpy.context.view_layer.update()
 modules=[]
 for module in v5['system']['modules']:
  axle=module['robot'];sx=int(module['sx']);sy=int(module['sy']);side='Left' if sy<0 else 'Right';shoe_sx=-sx
  tag=f'{axle}_{side}_sx{shoe_sx:+d}'
  rotor=bpy.data.objects[module['rotor']];beam=bpy.data.objects[module['arm_beam']]
  rubber=imported[tag+'_Contact_Rubber'];backing=imported[tag+'_Contact_Backing'];stem=imported[tag+'_Lift_Stem'];seat=imported[tag+'_Spherical_Seat']
  # Preserve the exact V6 tyre-derived contact geometry in the V5 deployed frame.
  for obj in (rubber,backing,stem,seat):
   parent_preserve_world(obj,rotor)
   obj['contact_source']='wheel_contact_shoes_prototype_v6'
   obj['paired_robot_module']=f'{axle}_sx{sx:+d}_sy{sy:+d}'
  inv=rotor.matrix_world.inverted()
  seat_world=seat.matrix_world.translation.copy()
  target_local=(inv@seat_world)*1000.0
  beam_x=float(beam.location.x)*1000.0;beam_y=float(beam.location.y)*1000.0;beam_z=float(beam.location.z)*1000.0
  beam_length=float(beam.dimensions.x)*1000.0;beam_tip_x=beam_x+beam_length/2.0
  slider_start_x=beam_tip_x-OVERLAP_MM
  post_start_x=float(target_local.x)-32.0
  slider_length=post_start_x-slider_start_x
  if slider_length<=0:raise RuntimeError(f'No positive telescope length for {tag}: {slider_length}')
  beam_dims=[float(v)*1000.0 for v in beam.dimensions]
  # Cut a true longitudinal guide channel through the 146x54x16 root beam.
  channel=geom.mesh_box('ARM_REACH_GUIDE_CHANNEL_CUT',
   (beam_x,beam_y,beam_z),(beam_dims[0]+2.0,CHANNEL_WIDTH_MM,CHANNEL_HEIGHT_MM))
  geom.add_boolean(beam,channel,f'CUT_ARM_REACH_GUIDE_CHANNEL_{axle}_{sx:+d}_{sy:+d}',rotor.matrix_world)
  beam['telescopic_guide_channel_mm']=[beam_dims[0]+2.0,CHANNEL_WIDTH_MM,CHANNEL_HEIGHT_MM]
  beam['telescopic_slider_radial_clearance_mm']=[(CHANNEL_WIDTH_MM-SLIDER_WIDTH_MM)/2.0,(CHANNEL_HEIGHT_MM-SLIDER_HEIGHT_MM)/2.0]
  slider_center=((slider_start_x+post_start_x)/2.0,beam_y,beam_z-1.0)
  slider=add_local_box(f'ARM_REACH_TELESCOPIC_SLIDER | {axle} | sx{sx:+d} sy{sy:+d}',
   slider_center,(slider_length,SLIDER_WIDTH_MM,SLIDER_HEIGHT_MM),collection,mat_slider,'TELESCOPIC_INNER_MEMBER_PROXY')
  parent_local(slider,rotor)
  slider['nominal_overlap_into_root_beam_mm']=OVERLAP_MM
  slider['nominal_guide_clearance_mm']=[5.0,1.0,3.0]
  slider['deployed_only_geometry']=True
  # The RH lower-control-arm proxy skims the top corner of the Front/sx-1/sy+1
  # slider. Cut a local 2mm radial-clearance saddle along that tube centreline.
  relief_record=None
  if axle=='Front' and sx==-1 and sy==1:
   under=json.loads(UNDERBODY.read_text(encoding='utf-8'))
   arm=next(c for c in under['component_models'] if c['id']=='front_right_lower_arm_outer')
   world_pts=[(-float(p[0])*MM,-float(p[1])*MM,float(p[2])*MM) for p in arm['centerline']]
   local_pts=[tuple((inv@Vector(p)*1000.0)) for p in world_pts]
   for segment_index,(p0,p1) in enumerate(zip(local_pts,local_pts[1:])):
    cutter=mesh_cylinder_between_mm(f'FRONT_RH_LOWER_ARM_CLEARANCE_D72_SEG{segment_index}',p0,p1,2.0*(float(arm['radius_mm'])+4.0))
    geom.add_boolean(slider,cutter,f'CUT_FRONT_RH_LOWER_ARM_CLEARANCE_SADDLE_D72_SEG{segment_index}',rotor.matrix_world)
   slider['suspension_clearance_source']='front_right_lower_arm_outer conceptual tube envelope'
   slider['suspension_clearance_diameter_mm']=2.0*(float(arm['radius_mm'])+4.0)
   slider['suspension_clearance_radial_margin_mm']=4.0
   relief_record={'obstacle':arm['id'],'radius_mm':float(arm['radius_mm']),'cutter_diameter_mm':2.0*(float(arm['radius_mm'])+4.0),'local_centerline_mm':[[round(v,3) for v in p] for p in local_pts],'segment_count':len(local_pts)-1,'radial_clearance_margin_mm':4.0}
  # The distal bracket drops from the raised beam to the V6 offset-link / stem plane.
  drop_height=beam_z-OFFSET_LINK_Z_MM
  # Distal drop post overlaps the transverse bridge and the offset link to form
  # one connected geometry proxy (not a qualified structural joint).
  post=add_local_box(f'ARM_REACH_DISTAL_DROP_AND_OFFSET_BRACKET | {axle} | sx{sx:+d} sy{sy:+d}',
   (post_start_x+6.0,beam_y,(beam_z+OFFSET_LINK_Z_MM)/2.0),
   (12.0,12.0,drop_height),collection,mat_bracket,'DISTAL_DROP_AND_OFFSET_BRACKET_PROXY')
  bridge=geom.mesh_box('DISTAL_POST_TO_OFFSET_BRIDGE',
   (post_start_x+18.0,beam_y,OFFSET_LINK_Z_MM),(20.0,12.0,12.0))
  offset_delta=float(target_local.y)-beam_y
  offset_length=max(abs(offset_delta),8.0)
  offset=geom.mesh_box('DISTAL_OFFSET_LINK',
   (float(target_local.x),(beam_y+float(target_local.y))/2.0,OFFSET_LINK_Z_MM),
   (OFFSET_LINK_WIDTH_MM,offset_length,OFFSET_LINK_THICKNESS_MM))
  geom.add_boolean(post,bridge,'UNION_DISTAL_BRIDGE',operation='UNION')
  geom.add_boolean(post,offset,'UNION_DISTAL_OFFSET_LINK',operation='UNION')
  post['nominal_vertical_drop_mm']=round(drop_height,3)
  post['offset_link_length_mm']=round(offset_length,3)
  post['offset_delta_local_y_mm']=round(offset_delta,3)
  post['paired_contact_stem']=stem.name
  parent_local(post,rotor)
  # Record the combined V5 root -> V6 contact path.
  modules.append({
   'robot':axle,'sx':sx,'sy':sy,'wheel_side':side,'shoe_sx':shoe_sx,'shoe_tag':tag,
   'rotor':rotor.name,'yoke':module['yoke'],'arm_beam':beam.name,'root_pad':module['root_pad'],
   'contact_rubber':rubber.name,'contact_backing':backing.name,'contact_stem':stem.name,'contact_seat':seat.name,
   'slider':slider.name,'distal_bracket':post.name,
   'beam_section_mm':[round(beam_dims[1],3),round(beam_dims[2],3)],'beam_length_mm':round(beam_length,3),
   'beam_local_centre_mm':[round(beam_x,3),round(beam_y,3),round(beam_z,3)],'beam_tip_local_x_mm':round(beam_tip_x,3),
   'target_seat_local_mm':[round(float(target_local[i]),3) for i in range(3)],
   'slider_start_local_x_mm':round(slider_start_x,3),'slider_end_local_x_mm':round(post_start_x,3),
   'slider_length_mm':round(slider_length,3),'slider_overlap_mm':OVERLAP_MM,
   'extension_beyond_beam_tip_mm':round(float(target_local.x)-beam_tip_x,3),
   'target_offset_local_y_mm':round(float(target_local.y),3),
   'offset_link_delta_mm':round(offset_delta,3),'offset_link_length_mm':round(offset_length,3),
   'distal_drop_mm':round(drop_height,3),
   'world_seat_centre_mm':[round(v*1000,3) for v in seat_world],
   'module_relocation_world_x_mm':module.get('module_relocation_world_x_mm',0.0),
   'suspension_clearance_relief':relief_record,
   'distal_post_start_local_x_mm':round(post_start_x,3),
   'distal_bridge_length_mm':20.0,'channel_clearance_y_mm':5.0,'channel_clearance_z_mm':1.0,
   'contact_reference_clearance_mm':v6['wheels'][next(i for i,w in enumerate(v6['wheels']) if w['pad']==tag)]['tyre_surface_to_pad_face_vertex_distance_mm'],
   'support_source_outer_arm_length_mm':v6['wheels'][next(i for i,w in enumerate(v6['wheels']) if w['pad']==tag)]['updated_outer_arm_length_mm'],
   'support_source_telescope_length_mm':v6['wheels'][next(i for i,w in enumerate(v6['wheels']) if w['pad']==tag)]['updated_telescope_length_mm'],
  })

 # Keep a static deployed-pose study: the parent mechanisms are frozen at the 90-degree deployed yaw pose.
 scene.frame_set(51);bpy.context.view_layer.update()
 scene.frame_start=51;scene.frame_end=51
 scene['study']='compact_v2_mecanum_arm_reach_integration_study_v2'
 scene['status']='DEPLOYED_ARM_REACH_GEOMETRY_STUDY_ONLY'
 scene['pose']='frame_51_deployed_yaw_and_lift'
 scene['contact_shoe_source']='wheel_contact_shoes_prototype_v6'
 scene['telescopic_reach_only']='static deployed pose; no deployment/retraction kinematic sequence is integrated'
 for flag in ('beam_section_selected','slider_section_selected','structural_design_approved','fea_authorized','loaded_motion_authorized','vehicle_lifting_authorized','manufacturing_release_authorized'):
  scene[flag]=False
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);RENDER.parent.mkdir(parents=True,exist_ok=True)
 # Isolated front-left deployment view, keeping the wheel and the entire arm in frame.
 selected=next(x for x in modules if x['robot']=='Front' and x['sx']==1 and x['sy']==-1)
 visible={selected[k] for k in ('arm_beam','root_pad','contact_rubber','contact_backing','contact_stem','contact_seat','slider','distal_bracket')}
 visible.add(selected['rotor']);visible.add(selected['yoke'])
 visible.update(o.name for o in collection.objects if o.name.startswith(selected['robot']+'_'+selected['wheel_side']+'_sx'))
 tire_name=f"Front_{selected['wheel_side']}_Tyre_195_65_R15";visible.add(tire_name)
 # A contextual pair of nearby mecanum wheel parts is retained for scale.
 for o in bpy.data.objects:
  if o.type=='MESH' and o.get('topology_role') in {'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}:
   if 'Front' in o.name and ('front_left' in o.name or 'front_right' in o.name):visible.add(o.name)
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=obj.name not in visible
 target=Vector((-1.45,-0.40,0.115))
 bpy.ops.object.camera_add(location=(target.x-0.72,target.y,target.z+0.34))
 camera=bpy.context.object;camera.name='ARM_REACH_INTEGRATION_FRONT_LEFT_CAMERA';camera.data.type='ORTHO';camera.data.ortho_scale=0.78
 camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();scene.camera=camera
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
 scene.render.resolution_x=1500;scene.render.resolution_y=1100;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(RENDER)
 bpy.ops.render.render(write_still=True)
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=False
 scene.frame_set(51);bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 report={
  'schema_version':'1.0','study':'compact_v2_mecanum_arm_reach_integration_study_v2','status':'DEPLOYED_ARM_REACH_GEOMETRY_STUDY_ONLY',
  'pose':'static deployed configuration at V5 frame 51; full extension/retraction sequence not represented',
  'source_scenes':{'yaw_root_scene':str(V5_SCENE.relative_to(ROOT)),'yaw_root_scene_sha256':sha256(V5_SCENE),
   'contact_shoe_scene':str(V6_SCENE.relative_to(ROOT)),'contact_shoe_scene_sha256':sha256(V6_SCENE)},
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha256(OUTPUT),'output_render':str(RENDER.relative_to(ROOT)),
  'design_scenario':{'root_beam_nominal_section_mm':[54.0,16.0],'root_beam_length_mm':146.0,
   'slider_section_mm':[SLIDER_WIDTH_MM,SLIDER_HEIGHT_MM],'guide_channel_mm':[CHANNEL_WIDTH_MM,CHANNEL_HEIGHT_MM],
   'slider_overlap_mm':OVERLAP_MM,'guide_clearance_mm':[5.0,1.0,3.0],
   'front_right_lower_arm_relief_radial_margin_mm':4.0,'distal_drop_plane_local_z_mm':OFFSET_LINK_Z_MM,
   'contact_shoe_source':'V6 axle-specific 70x50mm conformal pads with 2mm nominal central stand-off'},
  'system':{'robots':2,'arms':8,'tyre_contact_shoes':8,'telescopic_sliders':8,'distal_brackets':8,
   'modules':modules,'frozen_pivot_roots':frozen},
  'limitations':['Deployed-pose packaging only; slider deployment/retraction, stowage and the complete 181-frame mechanism cycle are not integrated.',
   'The 146x54x16mm root beam is a solid proxy converted to an internally guided channel; wall thicknesses and section choice are not load-sized.',
   'The 30x8mm slider, 40x10mm channel and 12mm distal support are geometry-only assumptions; bearing pads, positive stops and anti-rotation features are not designed.',
   'Contact shoes reuse idealized 195/65 R15 tyre meshes and V6 geometric clearances; no measured tyre scan, pressure distribution or sidewall deformation is represented.',
   'The 100mm front pivot relocation is a packaging candidate only; vehicle dimensions and underbody envelopes remain partially schematic.',
   'No material, fastener, fatigue, beam bending, joint strength, stability or complete vehicle load path is qualified.',
   'No FEA, loaded motion, vehicle lifting or manufacturing release is authorized.'],
  'authorizations':{'beam_section_selected':False,'slider_section_selected':False,'fasteners_selected':False,'structural_design_approved':False,
   'fea_authorized':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'outputs':{'builder':'simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_reach_integration_study_v2.py',
   'scene':str(OUTPUT.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT)),'render':str(RENDER.relative_to(ROOT))}}
 REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status'],'MODULES',len(modules),'SLIDERS',len([m for m in modules if m['slider']]),'BRACKETS',len([m for m in modules if m['distal_bracket']]))
 print('SCENE',OUTPUT);print('REPORT',REPORT);print('RENDER',RENDER)
 for m in modules:print('REACH',m['robot'],m['sx'],m['sy'],'extension_mm',m['extension_beyond_beam_tip_mm'],'slider_mm',m['slider_length_mm'],'offset_mm',m['offset_link_delta_mm'],'drop_mm',m['distal_drop_mm'])

if __name__=='__main__':main()
