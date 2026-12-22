#!/usr/bin/env python3
"""Compare geometry-only ways to remove the V5 root/boss interference.

The four concepts preserve separate parts and do not imply fasteners, bearing
function, axial retention, load capacity, or a selected production design.
Run: blender -b --python <this file>
"""
from __future__ import annotations
import json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
BLEND=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v5_pivot_root_interface_family_v1.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1.json'
RENDER=ROOT/'assets/renders/front_arm_v5_pivot_root_interface_family_v1/attachment_family.png'
MM=.001
BOSS_D=34.0; BOSS_R=BOSS_D/2; BOSS_H=12.0
BOSS_X=-.17; CHANNEL_L=186.0; CHANNEL_W=54.0; CHANNEL_H=16.0; WALL=2.0
ROW_SPACING=92.0


def mat(name,color,metallic=.45):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs: bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Metallic'].default_value=metallic;bs.inputs['Roughness'].default_value=.36
 return m


def mesh_box(name,center_mm,size_mm,collection,material):
 cx,cy,cz=[x*MM for x in center_mm];sx,sy,sz=[x*.5*MM for x in size_mm]
 corners=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
 verts=[(cx+a*sx,cy+b*sy,cz+c*sz) for a,b,c in corners]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(verts,[],faces);me.materials.append(material);me.update()
 ob=bpy.data.objects.new(name,me);collection.objects.link(ob);ob['nominal_dimensions_mm']=list(size_mm);return ob


def cylinder(name,center_mm,radius_mm,depth_mm,collection,material,vertices=128):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius_mm*MM,depth=depth_mm*MM,location=tuple(x*MM for x in center_mm))
 ob=bpy.context.object;ob.name=name
 for c in list(ob.users_collection): c.objects.unlink(ob)
 collection.objects.link(ob);ob.data.materials.append(material)
 ob['diameter_mm_scenario']=radius_mm*2;ob['depth_mm_scenario']=depth_mm
 return ob


def apply_notch(plate,center_x_mm,center_y_mm,radius_mm):
 cutter=cylinder('_NOTCH_TOOL',(center_x_mm,center_y_mm,1.0),radius_mm,6.0,plate.users_collection[0],None)
 mod=plate.modifiers.new('Boss_clearance_notch_EXACT','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
 bpy.context.view_layer.objects.active=plate;plate.select_set(True);bpy.ops.object.modifier_apply(modifier=mod.name);plate.select_set(False)
 bpy.data.objects.remove(cutter,do_unlink=True)
 plate['relief']='open circular end notch';plate['notch_radius_mm']=radius_mm


def add_channel(label,row_y,z_offset,bottom_x_end=0.0,notch_radius=None,collection=None,materials=None):
 steel=materials['steel'];side_mat=materials['side']
 # Geometry expressed in root-local X/Z; channel opens toward +X at its pivot end.
 x0=-CHANNEL_L; x1=bottom_x_end; plate_len=x1-x0
 bottom=mesh_box(label+'_Bottom_Plate',((x0+x1)/2,row_y,z_offset+WALL/2),(plate_len,CHANNEL_W,WALL),collection,steel)
 if notch_radius is not None: apply_notch(bottom,BOSS_X,row_y,notch_radius)
 side_h=CHANNEL_H-WALL; side_z=z_offset+WALL+side_h/2
 yside=CHANNEL_W/2-WALL/2
 left=mesh_box(label+'_Left_Cheek',( -CHANNEL_L/2,row_y-yside,side_z),(CHANNEL_L,WALL,side_h),collection,side_mat)
 right=mesh_box(label+'_Right_Cheek',(-CHANNEL_L/2,row_y+yside,side_z),(CHANNEL_L,WALL,side_h),collection,side_mat)
 for o in (bottom,left,right):
  o['component']='V5 U-channel geometry proxy';o['source_dimensions_mm']=[CHANNEL_L,CHANNEL_W,CHANNEL_H,WALL];o['physical_measurement']=False
 return [bottom,left,right]


def topology(obj):
 bm=bmesh.new();bm.from_mesh(obj.data)
 boundary=sum(len(e.link_faces)==1 for e in bm.edges);nonman=sum(not e.is_manifold for e in bm.edges);loose=sum(not e.link_faces for e in bm.edges)
 seen=set();components=0
 for v in bm.verts:
  if v.index in seen:continue
  components+=1;seen.add(v.index);stack=[v]
  while stack:
   q=stack.pop()
   for e in q.link_edges:
    w=e.other_vert(q)
    if w.index not in seen:seen.add(w.index);stack.append(w)
 vol=abs(bm.calc_volume(signed=True))/(MM**3)
 result={'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'boundary_edges':boundary,'non_manifold_edges':nonman,'loose_edges':loose,'components':components,'volume_mm3':vol,'closed_manifold':boundary==0 and nonman==0 and loose==0,'positive_volume':vol>1e-9}
 bm.free();return result


def exact_intersection_volume(a,b):
 # Operate on transformed copies so row offsets are included.
 def copy_world(src,name):
  me=src.data.copy();me.transform(src.matrix_world);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob
 ac=copy_world(a,'_boss_boolean_a');bc=copy_world(b,'_boss_boolean_b')
 mod=ac.modifiers.new('_exact_boolean_intersection','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=bc
 bpy.context.view_layer.objects.active=ac;ac.select_set(True);bpy.ops.object.modifier_apply(modifier=mod.name)
 bm=bmesh.new();bm.from_mesh(ac.data);vol=abs(bm.calc_volume(signed=True))/(MM**3);bm.free()
 bpy.data.objects.remove(ac,do_unlink=True);bpy.data.objects.remove(bc,do_unlink=True)
 return vol


def add_text(body,location,material,size=7):
 cu=bpy.data.curves.new('LABEL_'+body,'FONT');cu.body=body;cu.size=size*MM;cu.extrude=.03*MM
 ob=bpy.data.objects.new('LABEL_'+body,cu);bpy.context.scene.collection.objects.link(ob);ob.location=tuple(v*MM for v in location);cu.materials.append(material);return ob


def main():
 BLEND.parent.mkdir(parents=True,exist_ok=True);REPORT.parent.mkdir(parents=True,exist_ok=True);RENDER.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for group in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
  for x in list(group):
   if x.users==0:group.remove(x)
 scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE'
 scene.world.color=(.045,.055,.07)
 materials={'steel':mat('V5 channel | steel proxy',(.17,.34,.49),.72),'side':mat('V5 channel cheeks | lighter steel',(.38,.53,.66),.68),'boss':mat('Pivot boss | existing CAD proxy',(.9,.53,.12),.65),'red':mat('Notch edge reference',(.85,.22,.1),.2),'text':mat('Labels',(.08,.1,.12),.1)}
 variants=[
  {'id':'A_OPEN_RELIEF_NOTCH','label':'A  Ø36 NOTCH / SAME ROOT DATUM','row':-138.0,'z':0.0,'end':0.0,'notch':18.0,'description':'Circular open notch in the 2 mm bottom plate; nominal radial clearance 1 mm to the Ø34 boss. Removes the current volume interference without shifting the root.'},
  {'id':'B_SHORTENED_BOTTOM_PLATE','label':'B  BOTTOM PLATE CUTBACK','row':-46.0,'z':0.0,'end':-18.5,'notch':None,'description':'Bottom plate ends at local X=-18.5 mm. The boss left-most tangent is at X=-17.17 mm, giving about 1.33 mm axial clearance; side cheeks remain full length.'},
  {'id':'C_ROOT_RAISE_6MM_FACE_TOUCH','label':'C  ROOT +6.0 / BOSS TOP CONTACT','row':46.0,'z':6.0,'end':0.0,'notch':None,'description':'Raise the complete U-channel by 6 mm so its bottom face is coplanar with the boss top. Only a partial top-face region is geometrically covered because the boss is near the open root end; no retention is represented.'},
  {'id':'D_ROOT_RAISE_6P5MM_CLEARANCE','label':'D  ROOT +6.5 / 0.5 GAP','row':138.0,'z':6.5,'end':0.0,'notch':None,'description':'Raise the complete U-channel by 6.5 mm, producing 0.5 mm nominal vertical clearance above the boss. No contact or load transfer is credited.'},
 ]
 report_variants=[];all_objects=[]
 for v in variants:
  coll=bpy.data.collections.new(v['id']);scene.collection.children.link(coll)
  boss=cylinder(v['id']+'_ExistingPivotBoss',(BOSS_X,v['row'],0),BOSS_R,BOSS_H,coll,materials['boss'])
  boss['source_object']='Front_Compact_v2_deployed_35';boss['measured_from_physical_part']=False
  channel=add_channel(v['id']+'_V5U',v['row'],v['z'],v['end'],v['notch'],coll,materials)
  all_objects.extend([boss,*channel])
  intersection=exact_intersection_volume(boss,channel[0])
  tops={'boss_top_z_mm':6.0,'channel_bottom_z_mm':v['z']}
  if v['id']=='C_ROOT_RAISE_6MM_FACE_TOUCH':
   # Circle clipped by the plate edge x<=0; width in Y fully covers the Ø34 disc.
   a=-BOSS_X; r=BOSS_R
   contact_area=r*r*(math.asin(a/r)+math.pi/2)+a*math.sqrt(r*r-a*a)
  else: contact_area=0.0
  bbox=topology(channel[0]);
  for o in channel: o['variant']=v['id']
  report_variants.append({
   'id':v['id'],'description':v['description'],'root_z_offset_mm':v['z'],
   'bottom_plate_local_x_range_mm':[round(-CHANNEL_L,3),round(v['end'],3)],
   'notch_diameter_mm':None if v['notch'] is None else v['notch']*2,
   'nominal_notch_radial_clearance_to_boss_mm':None if v['notch'] is None else round(v['notch']-BOSS_R,6),
   'bottom_plate_length_mm':round(v['end']+CHANNEL_L,6),
   'boss_leftmost_x_mm':round(BOSS_X-BOSS_R,6),
   'cutback_clearance_x_mm':None if v['end']==0 else round((BOSS_X-BOSS_R)-v['end'],6),
   'boss_top_z_mm':6.0,'channel_bottom_z_mm':v['z'],
   'vertical_gap_mm':round(v['z']-6.0,6),
   'exact_boss_bottom_plate_intersection_volume_mm3':round(intersection,9),
   'nominal_top_face_contact_area_mm2_geometry_only':round(contact_area,6),
   'bottom_plate_topology':bbox,
   'retention_defined':False,'bearing_function_defined':False,'load_capacity_assessed':False,
  })
  add_text(v['label'],(-85,v['row']-36,-18),materials['text'],6.4)
 # camera looking along X from front with rows separated along Y; slight oblique elevation.
 bpy.ops.object.camera_add(location=(260*MM,-540*MM,350*MM));cam=bpy.context.object;cam.name='CAMERA_V5_ROOT_INTERFACE_FAMILY';cam.data.type='ORTHO';cam.data.ortho_scale=.52
 target=Vector((-80,0,7))*MM;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam
 bpy.ops.object.light_add(type='AREA',location=(220*MM,-260*MM,360*MM));light=bpy.context.object;light.data.energy=1500;light.data.shape='DISK';light.data.size=.55
 scene.render.resolution_x=1800;scene.render.resolution_y=1500;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='PNG';scene.render.filepath=str(RENDER);scene.view_settings.view_transform='AgX'
 scene['study']='front_arm_v5_pivot_root_interface_family_v1';scene['status']='geometry_comparison_only_no_interface_or_structure_selected'
 bpy.ops.wm.save_as_mainfile(filepath=str(BLEND));bpy.ops.render.render(write_still=True)
 report={'schema_version':'1.0','study':'front_arm_v5_pivot_root_interface_family_v1','status':'geometry_alternatives_generated_pending_independent_validation',
  'source_scene':'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend',
  'source_objects':{'pivot_boss':'Front_Compact_v2_deployed_35','base_channel':'Front_Left_Telescopic_Base_*'},
  'nominal_geometry':{'pivot_boss_diameter_mm':BOSS_D,'pivot_boss_height_mm':BOSS_H,'pivot_boss_centre_x_relative_to_root_mm':BOSS_X,'channel_length_mm':CHANNEL_L,'channel_width_mm':CHANNEL_W,'channel_height_mm':CHANNEL_H,'wall_mm':WALL,'channel_bottom_local_z_mm':[0,2],'channel_sidewall_local_z_mm':[2,16],'physical_metrology':False},
  'variants':report_variants,
  'system_implications':{'existing_lift_stroke_mm':36.0,'root_offsets_to_check_globally_mm':[0,6.0,6.5],'positive_root_offsets_shift_whole_arm_and_change_vehicle_clearance':True,'baseline_scene_modified':False},
  'limitations':['The pivot boss is a mesh proxy with no known bore, keyway, bearing race, material, bolt pattern or axial retention.','No fastener or bearing placeholders are interpreted as actual hardware.','The notch and cutback options remove bottom-plate material and do not define an alternate load path.','The +6 mm option creates a geometric top-face touch only; the covered region is partial because the boss is adjacent to the open end of the U-channel.','The +6.5 mm option has an intentional 0.5 mm gap and therefore no contact path.','Exact Boolean intersection volume checks only solid overlap, not fit, contact pressure, tolerance, stiffness, strength or fatigue.','Global collision screens are discrete pose checks and retain their proxy/model limitations.','No physical metrology, bearing selection, axial retention design, structural approval, FEA, manufacturing release or loaded motion authorization.'],
  'authorization':{'variant_selected':False,'fit_accepted':False,'bearing_function_approved':False,'axial_retention_approved':False,'load_path_approved':False,'structural_design_approved':False,'fea_authorized':False,'manufacturing_release_authorized':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False},
  'outputs':{'builder':'simulation/experiments/mechanical-design/build_front_arm_v5_pivot_root_interface_family_v1.py','scene':str(BLEND.relative_to(ROOT)),'render':str(RENDER.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT))}}
 REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('VARIANTS',len(report_variants),'MAX_INTERSECTION_MM3',max(x['exact_boss_bottom_plate_intersection_volume_mm3'] for x in report_variants))
 for x in report_variants: print(x['id'],'z',x['root_z_offset_mm'],'intersection_mm3',x['exact_boss_bottom_plate_intersection_volume_mm3'],'gap_mm',x['vertical_gap_mm'],'contact_mm2',x['nominal_top_face_contact_area_mm2_geometry_only'])
 print('SCENE',BLEND);print('REPORT',REPORT);print('RENDER',RENDER)
 if any(x['exact_boss_bottom_plate_intersection_volume_mm3']>1e-5 for x in report_variants): raise RuntimeError('one or more alternatives still intersect the pivot boss')
 if not all(x['bottom_plate_topology']['closed_manifold'] and x['bottom_plate_topology']['positive_volume'] and x['bottom_plate_topology']['components']==1 for x in report_variants): raise RuntimeError('notch/cutback topology validation failed')

if __name__=='__main__': main()
