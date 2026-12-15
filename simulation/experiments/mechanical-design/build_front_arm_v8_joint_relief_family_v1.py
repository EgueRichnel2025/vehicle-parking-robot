#!/usr/bin/env python3
"""Compare saddle corner-relief seats that conform to continuous V8 weld beads.

This is a parametric geometry feasibility study. Reliefs are carved by the
same bead solids they receive; this creates coincident interfaces only and
must not be mistaken for a weld procedure or a released mechanical design.
"""
from __future__ import annotations
import argparse
import json
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCRIPT_DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPT_DIR))
from front_arm_v8_rounded_joint_geometry_v1 import build_variant
from front_arm_v8_c_weld_sweep_v1 import build_swept_bead

ROOT=Path(__file__).resolve().parents[3]
DEFAULT_BLEND=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_relief_family_v1.blend"
DEFAULT_REPORT=ROOT/"cad/reports/robot/front_arm_v8_joint_relief_family_v1.json"
DEFAULT_RENDER=ROOT/"assets/renders/front_arm_v8_joint_relief_family_v1/joint_relief_family.png"
MM=0.001

def parse_args():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--radii-mm',default='1,2,3')
 p.add_argument('--rhs-radius-mm',type=float,default=4.5)
 p.add_argument('--gap-mm',type=float,default=0.0)
 p.add_argument('--leg-mm',type=float,default=3.0)
 p.add_argument('--runout-mm',type=float,default=3.0)
 p.add_argument('--spacing-mm',type=float,default=0.35)
 p.add_argument('--row-spacing-mm',type=float,default=90.0)
 p.add_argument('--blend',type=Path,default=DEFAULT_BLEND)
 p.add_argument('--report',type=Path,default=DEFAULT_REPORT)
 p.add_argument('--render',type=Path,default=DEFAULT_RENDER)
 p.add_argument('--skip-render',action='store_true')
 argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 return p.parse_args(argv)

def mat(name,color,metallic):
 m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs: bs.inputs['Base Color'].default_value=color;bs.inputs['Metallic'].default_value=metallic;bs.inputs['Roughness'].default_value=.38
 return m

def make_mesh(name,verts_mm,faces,collection,material,props):
 me=bpy.data.meshes.new(name+'_Mesh')
 me.from_pydata([(x*MM,y*MM,z*MM) for x,y,z in verts_mm],[],faces)
 me.materials.append(material)
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();me.update()
 ob=bpy.data.objects.new(name,me);collection.objects.link(ob)
 for k,v in props.items(): ob[k]=v
 return ob

def resample_loop(points,count):
 loop=list(points)+[points[0]]; lens=[math.dist(loop[i],loop[i+1]) for i in range(len(points))]; total=sum(lens);out=[]
 for i in range(count):
  tlen=total*i/count;cur=0
  for j,L in enumerate(lens):
   if tlen<=cur+L or j==len(lens)-1:
    q=0 if L==0 else (tlen-cur)/L;a,b=loop[j],loop[j+1];out.append((a[0]+q*(b[0]-a[0]),a[1]+q*(b[1]-a[1])));break
   cur+=L
 return out

def make_rhs(variant,collection,material,row_y):
 profiles=variant['profiles_yz_mm'];outer=resample_loop(profiles['rhs_outer'],128);inner=resample_loop(profiles['rhs_inner_proxy'],128);n=len(outer)
 verts=[]
 for x,loop in ((-50,outer),(50,outer),(-50,inner),(50,inner)): verts.extend((x,y+row_y,z) for y,z in loop)
 faces=[]
 for i in range(n):
  j=(i+1)%n;faces.extend(((i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)))
 return make_mesh('RHS_R4p5_SCENARIO',verts,faces,collection,material,{'component':'RHS_hollow_scenario','measured':False,'outer_radius_mm_scenario':variant['parameters']['rhs_outer_corner_radius_mm']})

def make_saddle(variant,collection,material,row_y):
 p=variant['parameters'];poly=variant['profiles_yz_mm']['saddle_polygon'];n=len(poly);x0=p['saddle_x_start_mm'];x1=p['saddle_x_end_mm']
 verts=[(x,y+row_y,z) for x in (x0,x1) for y,z in poly]
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 for i in range(n):j=(i+1)%n;faces.append((i,j,j+n,i+n))
 return make_mesh('SADDLE_BASE_R12_SCENARIO',verts,faces,collection,material,{'component':'machined_U_saddle_with_local_corner_reliefs','plate_mm_nominal':12.0,'interface_gap_mm_scenario':p['saddle_interface_gap_scenario_mm'],'measured':False})

def volume_mm3(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);v=abs(bm.calc_volume(signed=True))/(MM**3);bm.free();return v

def mesh_topology(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);bm.normal_update();verts=len(bm.verts);edges=len(bm.edges);faces=len(bm.faces)
 boundary=sum(1 for e in bm.edges if len(e.link_faces)==1);loose=sum(1 for e in bm.edges if len(e.link_faces)==0);nonmanifold=sum(1 for e in bm.edges if not e.is_manifold)
 adj={v.index:{e.other_vert(v).index for e in v.link_edges} for v in bm.verts};seen=set();components=0
 for i in range(verts):
  if i in seen:continue
  components+=1;stack=[i];seen.add(i)
  while stack:
   for j in adj[stack.pop()]:
    if j not in seen:seen.add(j);stack.append(j)
 bvh=BVHTree.FromBMesh(bm,epsilon=1e-7);overlap=bvh.overlap(bvh);fsets=[{v.index for v in f.verts} for f in bm.faces]
 hits=sum(1 for a,b in overlap if a<b and fsets[a].isdisjoint(fsets[b]))
 res={'vertices':verts,'edges':edges,'faces':faces,'boundary_edges':boundary,'loose_edges':loose,'non_manifold_edges':nonmanifold,'connected_components':components,'euler_characteristic':verts-edges+faces,'signed_volume_mm3':bm.calc_volume(signed=True)/(MM**3),'self_bvh_nonadjacent_overlap_pairs':hits}
 res['closed_manifold']=boundary==0 and loose==0 and nonmanifold==0
 res['one_connected_component']=components==1
 res['positive_volume']=res['signed_volume_mm3']>0
 bm.free();return res

def boolean_apply_difference(target,cutter,name):
 cutter_copy=cutter.copy();cutter_copy.data=cutter.data.copy();bpy.context.collection.objects.link(cutter_copy);cutter_copy.name=name+'_CUTTER'
 mod=target.modifiers.new(name+'_DIFFERENCE','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter_copy
 bpy.context.view_layer.objects.active=target;target.select_set(True)
 bpy.ops.object.modifier_apply(modifier=mod.name)
 target.select_set(False);bpy.data.objects.remove(cutter_copy,do_unlink=True)

def boolean_intersection_volume(a,b):
 tmp=bpy.data.objects.new('TEMP_INTERSECTION',a.data.copy());bpy.context.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new('TEMP_INTERSECT','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.update();ev=tmp.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();bm=bmesh.new();bm.from_mesh(me)
 vol=abs(bm.calc_volume(signed=True))/(MM**3);nf=len(bm.faces);bm.free();ev.to_mesh_clear();mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if mesh.users==0:bpy.data.meshes.remove(mesh)
 return {'intersection_volume_mm3':vol,'intersection_faces':nf,'below_numeric_resolution':vol<1e-6}

def pair_bvh_overlaps(a,b):
 ba=bmesh.new();ba.from_mesh(a.data);bb=bmesh.new();bb.from_mesh(b.data)
 va=BVHTree.FromBMesh(ba,epsilon=1e-7);vb=BVHTree.FromBMesh(bb,epsilon=1e-7);n=len(va.overlap(vb));ba.free();bb.free();return n

def look(obj,target):obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()

def main():
 a=parse_args();radii=[float(x) for x in a.radii_mm.split(',')]
 if not radii or len(set(radii))!=len(radii):raise ValueError('radii must be unique')
 for p in (a.blend,a.report,a.render):p.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for group in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
  for d in list(group):
   if d.users==0:group.remove(d)
 steel=mat('RHS | steel proxy',(0.22,.34,.46,1),.65);saddle_mat=mat('Saddle | machined proxy',(.58,.64,.69,1),.7);left_mat=mat('Weld | left',(.9,.28,.07,1),.3);right_mat=mat('Weld | right',(.1,.42,.78,1),.3)
 rows=[]
 for idx,r in enumerate(radii):
  row_y=idx*a.row_spacing_mm;v=build_variant(outer_radius_mm=a.rhs_radius_mm,interface_gap_mm=a.gap_mm)
  coll=bpy.data.collections.new(f'RELIEF_SCENARIO_JUNCTION_R{r:g}MM');bpy.context.scene.collection.children.link(coll)
  rhs=make_rhs(v,coll,steel,row_y);saddle=make_saddle(v,coll,saddle_mat,row_y)
  welds=[]
  for side,m in (('LEFT',left_mat),('RIGHT',right_mat)):
   data=build_swept_bead(side=side,junction_radius_mm=r,weld_leg_mm=a.leg_mm,runout_mm=a.runout_mm,max_station_spacing_mm=a.spacing_mm)
   data['vertices_mm']=[(x,y+row_y,z) for x,y,z in data['vertices_mm']]
   weld=make_mesh(f'WELD_{side}_R{r:g}MM',data['vertices_mm'],data['faces'],coll,m,{'component':'continuous_C_weld_proxy','junction_radius_mm_scenario':r,'weld_leg_mm_assumed_not_selected':a.leg_mm,'runout_mm_scenario':a.runout_mm,'measured':False})
   welds.append(weld)
  original_saddle_volume=volume_mm3(saddle)
  # Remove only the volume occupied by each nominal continuous bead; the weld
  # solid is retained as a separate coincident body for future conformal meshing.
  for side,weld in zip(('LEFT','RIGHT'),welds):boolean_apply_difference(saddle,weld,f'R{r:g}_{side}_WELD_SEAT')
  relieved_volume=volume_mm3(saddle);removed=original_saddle_volume-relieved_volume
  saddle_checks=mesh_topology(saddle);weld_checks=[mesh_topology(w) for w in welds]
  weld_saddle=[boolean_intersection_volume(saddle,w) for w in welds]
  bead_pair=pair_bvh_overlaps(welds[0],welds[1])
  rows.append({'junction_radius_mm_scenario':r,'display_row_y_mm':row_y,
   'rhs_object':rhs.name,'saddle_object':saddle.name,'weld_objects':[w.name for w in welds],
   'saddle_volume_before_relief_mm3':original_saddle_volume,'saddle_volume_after_relief_mm3':relieved_volume,
   'saddle_volume_removed_mm3':removed,'saddle_mesh_checks':saddle_checks,'weld_mesh_checks':weld_checks,
   'weld_saddle_intersections_after_relief':weld_saddle,'left_right_bvh_overlap_pairs':bead_pair,
   'rhs_saddle_nominal_gap_mm':a.gap_mm,
   'interpretation':'Relief is cut by the idealized weld proxy itself. The resulting coincident interface is a meshing concept only; no weld process, accessibility or structural adequacy is implied.'})
 # Camera and render: isometric rows, each option shown as a distinct assembly.
 scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=1900;scene.render.resolution_y=1100;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(a.render);scene.view_settings.view_transform='AgX';scene.world.color=(.035,.045,.06)
 target=Vector((.014,(len(radii)-1)*a.row_spacing_mm*MM/2,.02));bpy.ops.object.camera_add(location=(.17,-.26,(len(radii)*a.row_spacing_mm+100)*MM/2));cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=max(.35,(len(radii)*a.row_spacing_mm+100)*MM);look(cam,target);scene.camera=cam
 for name,loc,energy,size in (('KEY',(.05,-.10,.20),900,.18),('FILL',(-.15,.18,.10),500,.16),('RIM',(.10,.25,.16),650,.14)):
  bpy.ops.object.light_add(type='AREA',location=loc);lamp=bpy.context.object;lamp.name='LIGHT_'+name;lamp.data.energy=energy;lamp.data.shape='DISK';lamp.data.size=size;look(lamp,target)
 scene['study']='front_arm_v8_joint_relief_family_v1';scene['measured_dimensions']=False;scene['structural_validation']=False
 validation={
  'scenario_count':len(rows),
  'all_saddles_closed_manifold':all(x['saddle_mesh_checks']['closed_manifold'] for x in rows),
  'all_saddles_single_component':all(x['saddle_mesh_checks']['one_connected_component'] for x in rows),
  'all_saddles_positive_volume':all(x['saddle_mesh_checks']['positive_volume'] for x in rows),
  'all_welds_closed_manifold':all(w['closed_manifold'] for x in rows for w in x['weld_mesh_checks']),
  'all_weld_saddle_boolean_intersections_below_resolution':all(i['below_numeric_resolution'] for x in rows for i in x['weld_saddle_intersections_after_relief']),
  'no_left_right_weld_bvh_overlap':all(x['left_right_bvh_overlap_pairs']==0 for x in rows),
  'all_saddle_self_bvh_nonadjacent_overlaps_zero':all(x['saddle_mesh_checks']['self_bvh_nonadjacent_overlap_pairs']==0 for x in rows),
 }
 report={'title':'V8 saddle lower-corner relief family for continuous C-weld seats','status':'parametric_relief_geometry_study_pending_review','scenario_assumptions':{'rhs_dimensions_mm':[76,88,4.5],'rhs_outer_radius_mm_scenario':a.rhs_radius_mm,'saddle_nominal_plate_mm':12,'interface_gap_mm_scenario':a.gap_mm,'weld_leg_mm_assumed_not_selected':a.leg_mm,'weld_runout_mm_scenario':a.runout_mm,'junction_radii_mm':radii,'centerline_station_spacing_mm_max':a.spacing_mm,'physical_measurement':False},'scenarios':rows,'validation':validation,'engineering_interpretation':['The full-wrap saddle baseline intersects the bead at the lower rounded transitions. This family carves the bead envelope from the saddle so the two numerical solids occupy complementary volumes.','The Boolean subtraction volume measures the material removed from the saddle in this exact geometric scenario; it is not a structural penalty calculation.','The post-cut Boolean check screens for remaining weld/saddle volume overlap. A near-zero result is a coincident-interface candidate, not proof of shared-node mesh conformity.','The cavity may affect manufacturing sequence, torch access, inspectability and strength; those aspects are not assessed.'],'not_performed':['No RHS/weld Boolean contact proof at the coplanar interface','No structural cross-section/ligament optimization','No manufacturability, tool access, weld procedure or inspection evaluation','No conforming volumetric mesh, FEA, fatigue or proof test'],'authorization':{'fit_accepted':False,'weld_size_selected':False,'weld_code_checked':False,'structural_design_approved':False,'fea_authorized':False,'manufacturing_release_authorized':False,'vehicle_lifting_authorized':False}}
 a.report.write_text(json.dumps(report,indent=2)+'\n')
 bpy.ops.wm.save_as_mainfile(filepath=str(a.blend))
 if not a.skip_render:bpy.ops.render.render(write_still=True)
 print('VALIDATION',json.dumps(validation,sort_keys=True))
 for row in rows:print('SCENARIO',row['junction_radius_mm_scenario'],'removed',round(row['saddle_volume_removed_mm3'],6),'saddleV',round(row['saddle_volume_after_relief_mm3'],3),'intersections',[round(i['intersection_volume_mm3'],9) for i in row['weld_saddle_intersections_after_relief']],'saddleTopo',row['saddle_mesh_checks'])
 print('BLEND',a.blend);print('REPORT',a.report);print('RENDER',a.render)
 if not all(validation.values()):raise RuntimeError('one or more relief geometry checks failed')

if __name__=='__main__':main()
