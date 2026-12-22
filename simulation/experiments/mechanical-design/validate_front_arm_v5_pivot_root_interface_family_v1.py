#!/usr/bin/env python3
"""Independent topology and boss-clearance recheck for the V5 root family."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
BLEND=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v5_pivot_root_interface_family_v1.blend'
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend'
CAD_REPORT=ROOT/'cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1.json'
OUT=ROOT/'cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1_validation.json'
MM=1000.0

def mesh_topology(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);bm.normal_update()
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
 volume=abs(bm.calc_volume(signed=True))*MM**3
 result={'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'boundary_edges':boundary,'non_manifold_edges':nonman,'loose_edges':loose,'connected_components':components,'volume_mm3':volume,'closed_manifold':boundary==0 and nonman==0 and loose==0,'positive_volume':volume>1e-8}
 bm.free();return result

def boolean_intersection_mm3(a,b):
 def copy_world(src,name):
  me=src.data.copy();me.transform(src.matrix_world);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob
 aa=copy_world(a,'_validation_a');bb=copy_world(b,'_validation_b')
 mod=aa.modifiers.new('_validation_boolean','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=bb
 bpy.context.view_layer.objects.active=aa;aa.select_set(True);bpy.ops.object.modifier_apply(modifier=mod.name)
 bm=bmesh.new();bm.from_mesh(aa.data);vol=abs(bm.calc_volume(signed=True))*MM**3;bm.free()
 bpy.data.objects.remove(aa,do_unlink=True);bpy.data.objects.remove(bb,do_unlink=True)
 return vol

def main():
 bpy.ops.wm.open_mainfile(filepath=str(BLEND));cad=json.loads(CAD_REPORT.read_text())
 expected={x['id'] for x in cad['variants']};rows=[];all_topo=True;all_clear=True
 for vid in sorted(expected):
  boss=bpy.data.objects.get(vid+'_ExistingPivotBoss');plate=bpy.data.objects.get(vid+'_V5U_Bottom_Plate')
  sides=[bpy.data.objects.get(vid+'_V5U_Left_Cheek'),bpy.data.objects.get(vid+'_V5U_Right_Cheek')]
  if not boss or not plate or not all(sides):raise RuntimeError(f'missing expected geometry for {vid}')
  solids=[boss,plate,*sides];top={o.name:mesh_topology(o) for o in solids}
  intersection=boolean_intersection_mm3(boss,plate)
  all_topo &= all(x['closed_manifold'] and x['positive_volume'] and x['connected_components']==1 for x in top.values())
  all_clear &= intersection <= 1e-5
  row=next(x for x in cad['variants'] if x['id']==vid)
  rows.append({'variant':vid,'solid_count':len(solids),'topology':top,'all_solids_closed_manifold_single_component_positive':all(x['closed_manifold'] and x['positive_volume'] and x['connected_components']==1 for x in top.values()),'independent_exact_boss_bottom_plate_intersection_mm3':round(intersection,9),'boss_bottom_plate_clearance_screen_pass':intersection<=1e-5,'reported_geometry':{'root_z_offset_mm':row['root_z_offset_mm'],'notch_diameter_mm':row['notch_diameter_mm'],'cutback_clearance_x_mm':row['cutback_clearance_x_mm'],'vertical_gap_mm':row['vertical_gap_mm'],'nominal_top_face_contact_area_mm2_geometry_only':row['nominal_top_face_contact_area_mm2_geometry_only']}})
 source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
 result={'schema_version':'1.0','study':'front_arm_v5_pivot_root_interface_family_v1_validation','status':'passed_independent_topology_and_exact_boss_clearance_recheck' if all_topo and all_clear else 'validation_failed','scene':str(BLEND.relative_to(ROOT)),'source_v5_scene_sha256':source_hash,'variant_count':len(rows),'solid_mesh_count':sum(x['solid_count'] for x in rows),'all_solids_closed_manifold_single_component_positive':all_topo,'all_variant_boss_bottom_plate_intersections_at_or_below_1e-5_mm3':all_clear,'variants':rows,'limitations':['Exact Boolean intersection verifies only solid overlap at the modeled nominal pose.','The +6 mm contact area remains a geometric coplanar face estimate, not a measured contact patch or bearing pressure result.','No clearance/tolerance/stiffness/strength/fatigue or 6DOF assembly/inspection validation.','The source V5 scene is read-only and was not overwritten.'],'authorization':{k:False for k in ['variant_selected','fit_accepted','bearing_function_approved','axial_retention_approved','load_path_approved','structural_design_approved','fea_authorized','manufacturing_release_authorized','loaded_motion_authorized','vehicle_lifting_authorized']}}
 OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
 print('STATUS',result['status'],'VARIANTS',len(rows),'SOLIDS',result['solid_mesh_count'],'ALL_TOPOLOGY',all_topo,'ALL_CLEAR',all_clear)
 for row in rows: print(row['variant'],'solids',row['solid_count'],'intersection',row['independent_exact_boss_bottom_plate_intersection_mm3'],'topology',row['all_solids_closed_manifold_single_component_positive'])
 print('SOURCE_V5_SHA256',source_hash);print('REPORT',OUT)
 if not all_topo or not all_clear:raise RuntimeError('independent validation failed')
if __name__=='__main__':main()
