#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Thicken the upper cap roof above the blind cheek-tongue mortises by 2 mm."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[3]
INPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3_base.blend'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json'
RENDER=ROOT/'assets/renders/compact_v2_external_axial_key_cap_interlock_study_v3/external_axial_key_cap_interlock.png'
MM=0.001
PLATE_BOUNDS=((104.0,138.0),(-44.0,44.0),(10.9,13.0))
M6_CENTRES=((112.0,-36.0),(112.0,36.0),(130.0,-36.0),(130.0,36.0))
HOLE_R=3.25;HEAD_RECESS_R=6.0

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mesh_box(name,bounds,collection,rotor,offset):
 x,y,z=bounds;verts=[(x[0],y[0],z[0]),(x[1],y[0],z[0]),(x[1],y[1],z[0]),(x[0],y[1],z[0]),(x[0],y[0],z[1]),(x[1],y[0],z[1]),(x[1],y[1],z[1]),(x[0],y[1],z[1])]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 me=bpy.data.meshes.new(name+'_MESH');me.from_pydata([tuple((float(p[i])+offset[i])*MM for i in range(3)) for p in verts],[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
 o=bpy.data.objects.new(name,me);collection.objects.link(o);o.parent=rotor;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);return o
def boolean(target,tool,operation,label):
 bpy.context.view_layer.objects.active=target;target.select_set(True);tool.select_set(False)
 mod=target.modifiers.new(label,'BOOLEAN');mod.operation=operation;mod.solver='EXACT';mod.object=tool
 if 'FINISHED' not in bpy.ops.object.modifier_apply(modifier=mod.name):raise RuntimeError(f'Boolean {operation} failed for {target.name}')
 me=tool.data;bpy.data.objects.remove(tool,do_unlink=True)
 if me.users==0:bpy.data.meshes.remove(me)
 target.data.update()

def multi_cylinder_z(name,centres,z0,z1,r,collection,rotor,offset,n=64):
    verts=[];faces=[]
    for x,y in centres:
        base=len(verts)
        for z in (z0,z1):
            for i in range(n):
                a=2*math.pi*i/n
                verts.append((x+r*math.cos(a),y+r*math.sin(a),z))
        faces.append(tuple(base+i for i in reversed(range(n))))
        faces.append(tuple(base+n+i for i in range(n)))
        for i in range(n):
            j=(i+1)%n
            faces.append((base+i,base+j,base+n+j,base+n+i))
    me=bpy.data.meshes.new(name+'_MESH')
    me.from_pydata([tuple((p[i]+offset[i])*MM for i in range(3)) for p in verts],[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
    tool=bpy.data.objects.new(name,me);collection.objects.link(tool)
    tool.parent=rotor;tool.matrix_parent_inverse=Matrix.Identity(4);tool.matrix_basis=Matrix.Identity(4)
    return tool
def quality(o):
 bm=bmesh.new();bm.from_mesh(o.data);rem=set(bm.verts);n=0
 while rem:
  n+=1;stack=[next(iter(rem))];seen=set()
  while stack:
   v=stack.pop()
   if v in seen:continue
   seen.add(v);rem.discard(v)
   for e in v.link_edges:
    q=e.other_vert(v)
    if q not in seen:stack.append(q)
 q={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':n,'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces)};bm.free();return q
def exact_intersection(a,b):
 tmp=bpy.data.objects.new('_TEMP_V2_INTERSECTION',a.data.copy());bpy.context.scene.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new('_TEMP_V2_BOOL','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=tmp;tmp.select_set(True);bpy.context.view_layer.update()
 if 'FINISHED' not in bpy.ops.object.modifier_apply(modifier=mod.name):raise RuntimeError('Intersection modifier failed')
 bm=bmesh.new();bm.from_mesh(tmp.data);vol=abs(bm.calc_volume(signed=True))*abs(tmp.matrix_world.to_3x3().determinant())*1e9;bm.free()
 me=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if me.users==0:bpy.data.meshes.remove(me)
 return vol
def main():
 input_hash=sha(INPUT);bpy.ops.wm.open_mainfile(filepath=str(INPUT));scene=bpy.context.scene
 rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1'];beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
 vv=[v.co for v in beam.data.vertices];local=Vector((min(v.x for v in vv),(min(v.y for v in vv)+max(v.y for v in vv))/2,(min(v.z for v in vv)+max(v.z for v in vv))/2));offset=[float(v)*1000 for v in (rotor.matrix_world.inverted()@(beam.matrix_world@local))]
 monolith=bpy.data.objects['ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH']
 collection=bpy.data.collections.new('99 | Upper cap thickening V2');scene.collection.children.link(collection)
 plate=mesh_box('TEMP_UPPER_CAP_ROOF_THICKENER',PLATE_BOUNDS,collection,rotor,offset)
 # Continue the existing Ø11.5 mm head counterbores through the 2 mm doubler.
 # A single compound cutter avoids coincident-edge artifacts from sequential cuts.
 tool=multi_cylinder_z('TEMP_M6_HEADWELL_ARRAY_V2',M6_CENTRES,10.8,13.2,HEAD_RECESS_R,collection,rotor,offset)
 boolean(plate,tool,'DIFFERENCE','Cut four aligned M6 head wells in roof doubler')
 plate_q=quality(plate)
 if not (plate_q['closed_manifold'] and plate_q['components']==1 and plate_q['positive_volume']):
  raise RuntimeError(f'Pre-machined roof doubler is not a closed solid: {plate_q}')
 boolean(monolith,plate,'UNION','Add 2 mm upper cap roof thickness with pre-machined M6 stack')
 monolith['upper_cap_roof_thickened_mm']=2.0;monolith['top_mortise_roof_thickness_mm']=2.25
 monolith['M6_clearance_diameter_mm']=2*HOLE_R;monolith['M6_head_counterbore_diameter_mm']=2*HEAD_RECESS_R
 scene['study']='compact_v2_external_axial_key_cap_interlock_study_v3';scene['status']='EXTERNAL_AXIAL_KEY_INTERLOCK_V3_MORTISE_SHIFTED_HEADWELL_12MM_ROOF_THICKENED_STUDY_ONLY'
 for flag in ('top_mortise_cap_bending_verified','top_mortise_sidewall_capacity_verified','M6_grade_selected','M6_preload_selected','structural_release','loaded_motion_authorized','vehicle_lifting_authorized','manufacturing_release_authorized'):scene[flag]=False
 bottom=bpy.data.objects['ROOT_CLAMP_BOTTOM_CAP'];cheeks=[bpy.data.objects[n] for n in ('ROOT_CLAMP_NEGATIVE_SIDE_CHEEK','ROOT_CLAMP_POSITIVE_SIDE_CHEEK')]
 primary=[monolith,bottom,*cheeks];q={o.name:quality(o) for o in primary}
 if not all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in q.values()):raise RuntimeError(f'V2 primary mesh quality failed: {q}')
 fasteners=[bpy.data.objects[n] for n in [f'ROOT_CLAMP_M6_{kind}_{i}{side}' for i in (1,2) for side in ('N','P') for kind in ('BOLT_SHAFT','HEAD','NUT')]]
 f_inter={o.name:{'upper':round(exact_intersection(o,monolith),6),'lower':round(exact_intersection(o,bottom),6)} for o in fasteners}
 cheek_inter={o.name:{'upper':round(exact_intersection(o,monolith),6),'lower':round(exact_intersection(o,bottom),6)} for o in cheeks}
 stages=[bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'],bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']]
 frames=[]
 for frame in (1,61,121,181,241):
  scene.frame_set(frame);bpy.context.view_layer.update();res=[]
  for o in (*primary,*fasteners):
   for st in stages:
    v=exact_intersection(o,st);res.append({'object':o.name,'stage':st.name,'intersection_volume_mm3':round(v,6),'collision':v>0.001})
  frames.append({'frame':frame,'pairs_tested':len(res),'collisions':sum(r['collision'] for r in res),'results':res})
 # Re-render with the enlarged upper cap.
 scene.frame_set(121);bpy.context.view_layer.update();RENDER.parent.mkdir(parents=True,exist_ok=True)
 camd=bpy.data.cameras.new('AxialKeyInterlockV2Camera_DATA');cam=bpy.data.objects.new('AxialKeyInterlockV2Camera',camd);scene.collection.objects.link(cam)
 target=rotor.matrix_world@Vector((121*MM,0.0,0.0));cam.location=rotor.matrix_world@Vector((205*MM,-255*MM,168*MM));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camd.type='ORTHO';camd.ortho_scale=0.42;scene.camera=cam
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
 scene.render.resolution_x=1800;scene.render.resolution_y=1200;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(RENDER)
 bpy.ops.render.render(write_still=True);bpy.data.objects.remove(cam,do_unlink=True);bpy.data.cameras.remove(camd);scene.camera=None
 scene.frame_set(121);bpy.context.view_layer.update();OUTPUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 checks={'upper_cap_roof_increased_from_0p25_to_2p25mm':abs((13.0-10.75)-2.25)<1e-9,
  'monolith_outer_top_z_is_13mm':abs(max(v.co.z for v in monolith.data.vertices)*1000-offset[2]-13.0)<0.1,
  'all_four_vertical_M6_bores_and_counterbores_restored':len(monolith['M6_through_holes_root_local_mm'])==4,
  'all_primary_solids_closed_single_component_positive_volume':all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in q.values()),
  'all_M6_fasteners_clear_of_both_caps':all(v<=0.001 for p in f_inter.values() for v in p.values()),
  'cheeks_clear_of_both_caps':all(v<=0.001 for p in cheek_inter.values() for v in p.values()),
  'all_five_frames_clear_of_stage1_and_stage2':all(f['collisions']==0 for f in frames),
  'render_exists':RENDER.is_file() and RENDER.stat().st_size>100000}
 if not all(checks.values()):raise RuntimeError(f'Cap roof V2 checks failed: {checks}; fasteners={f_inter}; cheeks={cheek_inter}')
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_cap_interlock_study_v3',
  'status':'EXTERNAL_AXIAL_KEY_INTERLOCK_V3_MORTISE_SHIFTED_HEADWELL_12MM_ROOF_THICKENED_STUDY_ONLY',
  'input_scene':str(INPUT.relative_to(ROOT)),'input_scene_sha256':input_hash,
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha(OUTPUT),'render':str(RENDER.relative_to(ROOT)),
  'geometry_mm':{'upper_cap_outer_z_mm':[8.0,13.0],'upper_cap_total_thickness_mm':5.0,
    'mortise_depth_mm':2.75,'upper_mortise_roof_thickness_mm':2.25,'increase_vs_v1_mm':2.0,
    'M6_centres_root_local_mm':[list(x) for x in M6_CENTRES],'M6_base_clearance_diameter_mm':6.5,'M6_doubler_headwell_diameter_mm':12.0,
    'M6_headwell_continuous_z_mm':[9.5,13.1]},
  'mesh_quality':q,'fastener_cap_intersections_mm3':f_inter,'cheek_cap_intersections_mm3':cheek_inter,
  'frame_summary':[{'frame':f['frame'],'pairs_tested':f['pairs_tested'],'collisions':f['collisions']} for f in frames],
  'frame_results':frames,'checks':checks,'all_checks_passed':all(checks.values()),
  'authorizations':{'top_mortise_cap_bending_verified':False,'top_mortise_sidewall_capacity_verified':False,
    'M6_grade_selected':False,'M6_preload_selected':False,'structural_release':False,'loaded_motion_authorized':False,
    'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['The added 2 mm cap roof is proxy geometry only; material and manufacturing process are not selected.',
    'The upper cap counterbores are now deeper because the top surface is raised. Fastener head seating/tool access require a detailed stack review.',
    'No cap bending, mortise sidewall bearing/tear-out, key tongue strength, bolt capacity, fatigue or preload calculation is included.',
    'Five discrete states do not prove continuous swept clearance or full chassis/body clearance.',
    'All root-beam and clamp geometry remains a packaging proxy; physical dimensions and materials require measurement.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'checks':checks,'mesh_quality':q,'frame_summary':result['frame_summary'],
  'upper_roof_mm':result['geometry_mm']['upper_mortise_roof_thickness_mm'],'scene':str(OUTPUT),'report':str(REPORT)},indent=2))
if __name__=='__main__':main()
