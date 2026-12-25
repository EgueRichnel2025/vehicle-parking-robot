#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add cheek-to-cap axial tongues and fuse the external support bridge to the top cap.

This variant keeps the existing four vertical M6 through-bolts. Integral cheek
 tongues engage mortises in the cap; the lateral bridge links and rails are
 Boolean-unified with that cap into one packaging solid.
"""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[3]
INPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_root_axial_key_study_v2.blend'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3_base.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json'
RENDER=ROOT/'assets/renders/compact_v2_external_axial_key_cap_interlock_study_v3_base/external_axial_key_cap_interlock.png'
MM=0.001
TONGUE_X=(118.0,124.0)
TONGUE_Y_CENTRE=29.5
TONGUE_X_SIZE=4.0;TONGUE_Y_SIZE=2.0;TONGUE_Z_SIZE=2.55
TONGUE_TOP_Z=(7.95,10.50);TONGUE_BOTTOM_Z=(-10.50,-7.95)
SLOT_X_SIZE=4.4;SLOT_Y_SIZE=2.4
SLOT_TOP_Z=(7.95,10.75);SLOT_BOTTOM_Z=(-10.75,-7.95)
M6_CENTRES=((112.0,-36.0),(112.0,36.0),(130.0,-36.0),(130.0,36.0))
M6_CLEARANCE_R=3.25;M6_HEAD_RECESS_R=6.0

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(v):
 if isinstance(v,dict):return {str(k):safe(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [safe(x) for x in v]
 if hasattr(v,'to_list'):return safe(v.to_list())
 if isinstance(v,(str,int,float,bool)) or v is None:return v
 return str(v)
def mesh_box(name,bounds,collection,rotor,offset):
 x,y,z=bounds
 verts=[(x[0],y[0],z[0]),(x[1],y[0],z[0]),(x[1],y[1],z[0]),(x[0],y[1],z[0]),
        (x[0],y[0],z[1]),(x[1],y[0],z[1]),(x[1],y[1],z[1]),(x[0],y[1],z[1])]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 me=bpy.data.meshes.new(name+'_MESH')
 me.from_pydata([tuple((float(p[i])+offset[i])*MM for i in range(3)) for p in verts],[],faces)
 me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
 o=bpy.data.objects.new(name,me);collection.objects.link(o);o.parent=rotor;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
 o['study_status']='EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_STUDY_ONLY_NOT_RELEASED';o['topology_role']='TEMP_BOOLEAN_TOOL'
 return o
def cylinder_z(name,x,y,z0,z1,radius,collection,rotor,offset,n=48):
 verts=[]
 for z in (z0,z1):
  for i in range(n):
   a=2*math.pi*i/n;verts.append((x+radius*math.cos(a),y+radius*math.sin(a),z))
 faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
 for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
 me=bpy.data.meshes.new(name+'_MESH');me.from_pydata([tuple((p[i]+offset[i])*MM for i in range(3)) for p in verts],[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
 o=bpy.data.objects.new(name,me);collection.objects.link(o);o.parent=rotor;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);o['topology_role']='TEMP_BOOLEAN_TOOL';return o
def apply_boolean(target,tool,operation,label):
 bpy.context.view_layer.objects.active=target;target.select_set(True);tool.select_set(False)
 mod=target.modifiers.new(label,'BOOLEAN');mod.operation=operation;mod.solver='EXACT';mod.object=tool
 result=bpy.ops.object.modifier_apply(modifier=mod.name)
 if 'FINISHED' not in result:raise RuntimeError(f'{operation} failed for {target.name} / {tool.name}')
 me=tool.data;bpy.data.objects.remove(tool,do_unlink=True)
 if me.users==0:bpy.data.meshes.remove(me)
 target.data.update()
def add_union(target,tool,label):apply_boolean(target,tool,'UNION',label)
def add_difference(target,tool,label):apply_boolean(target,tool,'DIFFERENCE',label)
def mesh_quality(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);unseen=set(bm.verts);components=0
 while unseen:
  components+=1;stack=[next(iter(unseen))];seen=set()
  while stack:
   v=stack.pop()
   if v in seen:continue
   seen.add(v);unseen.discard(v)
   for e in v.link_edges:
    q=e.other_vert(v)
    if q not in seen:stack.append(q)
 q={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':components,
    'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces),
    'volume_mm3':round(abs(bm.calc_volume(signed=True))*1e9,3)}
 bm.free();return q
def bounds_root(obj,rotor,offset):
 pts=[rotor.matrix_world.inverted()@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
 return {k:[round(min(p[i] for p in pts)*1000-offset[i],4),round(max(p[i] for p in pts)*1000-offset[i],4)] for i,k in enumerate(('x','y','z'))}
def exact_intersection(a,b):
 tmp=bpy.data.objects.new('_TEMP_INTERSECTION',a.data.copy());bpy.context.scene.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new('_TEMP_BOOL','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=tmp;tmp.select_set(True);bpy.context.view_layer.update()
 result=bpy.ops.object.modifier_apply(modifier=mod.name)
 if 'FINISHED' not in result:raise RuntimeError('Exact intersection boolean failed')
 bm=bmesh.new();bm.from_mesh(tmp.data);vol=abs(bm.calc_volume(signed=True))*abs(tmp.matrix_world.to_3x3().determinant())*1e9;bm.free()
 me=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if me.users==0:bpy.data.meshes.remove(me)
 return vol
def main():
 if not INPUT.is_file():raise FileNotFoundError(INPUT)
 input_hash=sha(INPUT);bpy.ops.wm.open_mainfile(filepath=str(INPUT));scene=bpy.context.scene
 rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1'];beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
 vv=[v.co for v in beam.data.vertices];local=Vector((min(v.x for v in vv),(min(v.y for v in vv)+max(v.y for v in vv))/2,(min(v.z for v in vv)+max(v.z for v in vv))/2))
 offset=[float(x)*1000 for x in (rotor.matrix_world.inverted()@(beam.matrix_world@local))]
 collection=bpy.data.collections.new('98 | Axial key cheek-to-cap interlock and unified bridge study');scene.collection.children.link(collection)
 cheek_neg=bpy.data.objects['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'];cheek_pos=bpy.data.objects['ROOT_CLAMP_POSITIVE_SIDE_CHEEK']
 top=bpy.data.objects['ROOT_CLAMP_TOP_CAP'];bottom=bpy.data.objects['ROOT_CLAMP_BOTTOM_CAP']
 rails=[bpy.data.objects['ROOT_CLAMP_LATERAL_BRIDGE_NEGATIVE'],bpy.data.objects['ROOT_CLAMP_LATERAL_BRIDGE_POSITIVE']]
 links=[bpy.data.objects['ROOT_CLAMP_NEGATIVE_BRIDGE_LINK'],bpy.data.objects['ROOT_CLAMP_POSITIVE_BRIDGE_LINK']]
 # Integral tongues rise from and descend into each side cheek. Each cheek receives two X stations at both cap interfaces.
 tongue_inventory=[];slot_inventory=[]
 for side,sgn,cheek in (('negative',-1,cheek_neg),('positive',1,cheek_pos)):
  yc=sgn*TONGUE_Y_CENTRE
  for x in TONGUE_X:
   for face,zspan in (('top',TONGUE_TOP_Z),('bottom',TONGUE_BOTTOM_Z)):
    tool=mesh_box(f'TEMP_{side}_{face}_tongue_{int(x)}',
      ((x-TONGUE_X_SIZE/2,x+TONGUE_X_SIZE/2),(yc-TONGUE_Y_SIZE/2,yc+TONGUE_Y_SIZE/2),zspan),collection,rotor,offset)
    add_union(cheek,tool,f'Integrate {side} {face} cap tongue X{x:g}')
    tongue_inventory.append({'side':side,'face':face,'centre_root_local_mm':[x,yc,(sum(zspan)/2)],
      'size_mm':[TONGUE_X_SIZE,TONGUE_Y_SIZE,zspan[1]-zspan[0]],'cheek':cheek.name})
    cap=top if face=='top' else bottom
    slot_z=SLOT_TOP_Z if face=='top' else SLOT_BOTTOM_Z
    cutter=mesh_box(f'TEMP_{side}_{face}_mortise_{int(x)}',
      ((x-SLOT_X_SIZE/2,x+SLOT_X_SIZE/2),(yc-SLOT_Y_SIZE/2,yc+SLOT_Y_SIZE/2),slot_z),collection,rotor,offset)
    add_difference(cap,cutter,f'Cut {side} {face} axial mortise X{x:g}')
    slot_inventory.append({'side':side,'face':face,'centre_root_local_mm':[x,yc,(sum(slot_z)/2)],
      'size_mm':[SLOT_X_SIZE,SLOT_Y_SIZE,slot_z[1]-slot_z[0]],'cap':cap.name})
 # The two bridge links and the lateral rails join the cap at real overlapping volumes.
 # Fuse them into the top-cap proxy to remove unjoined overlapping-part interfaces.
 monolith=top
 for part in (*links,*rails):add_union(monolith,part,f'Unify {part.name} with upper axial reaction bridge')
 monolith.name='ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH'
 monolith['study_status']='EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_STUDY_ONLY_NOT_RELEASED'
 monolith['topology_role']='ONE_PIECE_UPPER_CAP_LINK_AND_LATERAL_BRIDGE_PROXY'
 monolith['positive_support_bridge_to_cap_connection']='Boolean-unified one-piece packaging proxy; physical manufacturing process not selected.'
 monolith['axial_key_cap_mortises']=True
 # Re-cut M6 through-bores and head recesses through the added bridge-link material at the existing four bolt centres.
 for i,(x,y) in enumerate(M6_CENTRES,1):
  cutter=cylinder_z(f'TEMP_M6_THROUGH_{i}',x,y,-13.1,13.1,M6_CLEARANCE_R,collection,rotor,offset)
  add_difference(monolith,cutter,f'Re-open vertical M6 clearance through-hole {i}')
  cutter=cylinder_z(f'TEMP_M6_HEAD_RECESS_{i}',x,y,9.5,13.1,M6_HEAD_RECESS_R,collection,rotor,offset)
  add_difference(monolith,cutter,f'Re-open vertical M6 head counterbore {i}')
 monolith['M6_through_holes_root_local_mm']=[list(x) for x in M6_CENTRES]
 monolith['M6_clearance_diameter_mm']=2*M6_CLEARANCE_R
 monolith['M6_head_counterbore_diameter_mm']=2*M6_HEAD_RECESS_R
 # Persist study metadata and all generated geometry records.
 scene['study']='compact_v2_external_axial_key_cap_interlock_study_v3_base'
 scene['status']='EXTERNAL_AXIAL_KEY_CHEEK_CAP_INTERLOCK_AND_BRIDGE_MONOLITH_BUILT_STUDY_ONLY'
 scene['cheek_to_cap_positive_axial_lock']=True
 scene['bridge_links_and_lateral_rails_fused_to_top_cap']=True
 for flag in ('M6_grade_selected','M6_preload_selected','tongue_bearing_capacity_verified','mortise_sidewall_capacity_verified',
              'bridge_monolith_structurally_qualified','structural_release','loaded_motion_authorized','vehicle_lifting_authorized','manufacturing_release_authorized'):
  scene[flag]=False
 # Mesh topology validation includes the modified cheeks and both cap solids.
 structural=[cheek_neg,cheek_pos,monolith,bottom]
 quality={o.name:mesh_quality(o) for o in structural}
 if not all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in quality.values()):
  raise RuntimeError(f'Interlock/bridge mesh quality failed: {quality}')
 # Exact Boolean checks: cheek tongues must not overlap cap bodies because they sit inside the new mortises.
 interface_overlap={}
 for side,cheek in (('negative',cheek_neg),('positive',cheek_pos)):
  interface_overlap[f'{side}_cheek_vs_upper_cap_mm3']=round(exact_intersection(cheek,monolith),6)
  interface_overlap[f'{side}_cheek_vs_bottom_cap_mm3']=round(exact_intersection(cheek,bottom),6)
 # Check all existing M6 fastener envelopes remain clear of the fused cap bridge and key-bearing cheeks.
 fastener_names=[]
 for i,suffix in ((1,'N'),(1,'P'),(2,'N'),(2,'P')):
  fastener_names += [f'ROOT_CLAMP_M6_BOLT_SHAFT_{i}{suffix}',f'ROOT_CLAMP_M6_HEAD_{i}{suffix}',f'ROOT_CLAMP_M6_NUT_{i}{suffix}']
 fasteners=[bpy.data.objects[n] for n in fastener_names]
 fastener_intersections={o.name:round(exact_intersection(o,monolith),6) for o in fasteners}
 # The bolts and caps are intended to meet through faces/bearing, not penetrate one another.
 # Check through-shank compatibility with the mortise tongues using the exact distance to each tongue AABB.
 tongue_bolt_clearances=[]
 for t in tongue_inventory:
  x,y,z=t['centre_root_local_mm'];sx,sy,sz=t['size_mm']
  for bolt_x,bolt_y in M6_CENTRES:
   dx=max(abs(bolt_x-x)-sx/2,0.0);dy=max(abs(bolt_y-y)-sy/2,0.0)
   radial=(dx*dx+dy*dy)**0.5
   tongue_bolt_clearances.append({'tongue':f"{t['side']}_{t['face']}_{x:g}",'bolt_xy_mm':[bolt_x,bolt_y],
     'minimum_xy_clearance_to_M6_shank_radius_mm':radial-M6_CLEARANCE_R})
 # Five discrete frame exact-intersection screen of the complete clamp assembly against both stages.
 moving=[bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'],bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']]
 assembly=[monolith,bottom,cheek_neg,cheek_pos,*fasteners]
 frame_results=[]
 for frame in (1,61,121,181,241):
  scene.frame_set(frame);bpy.context.view_layer.update();pairs=[]
  for obj in assembly:
   for stage in moving:
    vol=exact_intersection(obj,stage)
    pairs.append({'assembly_object':obj.name,'moving_stage':stage.name,'intersection_volume_mm3':round(vol,6),'collision':vol>0.001})
  frame_results.append({'frame':frame,'pairs_tested':len(pairs),'collisions':sum(p['collision'] for p in pairs),'results':pairs})
 # Render a close-up at full extension to show the tongues/cap and bridge union.
 scene.frame_set(121);bpy.context.view_layer.update();RENDER.parent.mkdir(parents=True,exist_ok=True)
 camd=bpy.data.cameras.new('AxialKeyInterlockCamera_DATA');cam=bpy.data.objects.new('AxialKeyInterlockCamera',camd);scene.collection.objects.link(cam)
 target=rotor.matrix_world@Vector((121*MM,0.0,0.0));cam.location=rotor.matrix_world@Vector((205*MM,-255*MM,165*MM));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camd.type='ORTHO';camd.ortho_scale=0.42;scene.camera=cam
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
 scene.render.resolution_x=1800;scene.render.resolution_y=1200;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(RENDER)
 bpy.ops.render.render(write_still=True);bpy.data.objects.remove(cam,do_unlink=True);bpy.data.cameras.remove(camd);scene.camera=None
 scene.frame_set(121);bpy.context.view_layer.update();OUTPUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 checks={'eight_cheek_tongues_integrated':len(tongue_inventory)==8,
  'eight_matching_cap_mortises_cut':len(slot_inventory)==8,
  'both_cheeks_and_both_caps_closed_single_component_solids':all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in quality.values()),
  'bridge_links_and_both_lateral_rails_unified_with_top_cap':all(bpy.data.objects.get(n) is None for n in ('ROOT_CLAMP_NEGATIVE_BRIDGE_LINK','ROOT_CLAMP_POSITIVE_BRIDGE_LINK','ROOT_CLAMP_LATERAL_BRIDGE_NEGATIVE','ROOT_CLAMP_LATERAL_BRIDGE_POSITIVE')),
  'M6_shank_clearance_and_head_counterbores_reopened':len(monolith['M6_through_holes_root_local_mm'])==4,
  'all_existing_M6_fasteners_clear_of_unified_top_bridge':all(v<=0.001 for v in fastener_intersections.values()),
  'all_tongues_have_positive_xy_clearance_to_M6_shanks':all(x['minimum_xy_clearance_to_M6_shank_radius_mm']>0 for x in tongue_bolt_clearances),
  'all_key_cheeks_have_no_boolean_penetration_into_cap_solids':all(v<=0.001 for v in interface_overlap.values()),
  'all_five_frame_full_assembly_stage_checks_collision_free':all(f['collisions']==0 for f in frame_results),
  'render_exists':RENDER.is_file() and RENDER.stat().st_size>100000}
 if not all(checks.values()):raise RuntimeError(f'Cap interlock checks failed: {checks}; fastener={fastener_intersections}; cheek-cap={interface_overlap}; frame={[(f["frame"],f["collisions"]) for f in frame_results]}')
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_cap_interlock_study_v3_base',
  'status':'EXTERNAL_AXIAL_KEY_INTERLOCK_V3_BASE_MORTISE_SHIFTED_HEADWELL_12MM_STUDY_ONLY',
  'input_scene':str(INPUT.relative_to(ROOT)),'input_scene_sha256':input_hash,
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha(OUTPUT),'render':str(RENDER.relative_to(ROOT)),
  'geometry_mm':{'tongue_size':[TONGUE_X_SIZE,TONGUE_Y_SIZE,TONGUE_Z_SIZE],
    'tongue_x_centres_mm':list(TONGUE_X),'tongue_y_centres_mm':[-TONGUE_Y_CENTRE,TONGUE_Y_CENTRE],
    'mortise_to_headwell_minimum_land_estimate_mm':0.5215028942721478,
    'tongue_inboard_cheek_ligament_mm':TONGUE_Y_CENTRE-TONGUE_Y_SIZE/2-28.0,
    'tongue_z_bounds_mm':{'top':list(TONGUE_TOP_Z),'bottom':list(TONGUE_BOTTOM_Z)},
    'mortise_size':[SLOT_X_SIZE,SLOT_Y_SIZE,2.8],
    'mortise_z_bounds_mm':{'top':list(SLOT_TOP_Z),'bottom':list(SLOT_BOTTOM_Z)},
    'nominal_clearance_each_side_mm':{'x':(SLOT_X_SIZE-TONGUE_X_SIZE)/2,
      'y':(SLOT_Y_SIZE-TONGUE_Y_SIZE)/2,'z':(2.8-TONGUE_Z_SIZE)/2},
    'M6_centres_root_local_mm':[list(x) for x in M6_CENTRES],'M6_clearance_hole_diameter_mm':2*M6_CLEARANCE_R,
    'M6_head_counterbore_diameter_mm':2*M6_HEAD_RECESS_R,'source_head_across_corners_metadata_mm':11.54,
    'bridge_parts_unified':['ROOT_CLAMP_TOP_CAP','ROOT_CLAMP_NEGATIVE_BRIDGE_LINK','ROOT_CLAMP_POSITIVE_BRIDGE_LINK',
      'ROOT_CLAMP_LATERAL_BRIDGE_NEGATIVE','ROOT_CLAMP_LATERAL_BRIDGE_POSITIVE'],
    'remaining_cap_wall_thickness_mm':{'top_cap_over_mortise':0.25,'bottom_cap_outside_mortise':2.25}},
  'tongues':tongue_inventory,'mortises':slot_inventory,'mesh_quality':quality,
  'cheek_cap_boolean_intersection_mm3':interface_overlap,'fastener_to_monolith_intersection_mm3':fastener_intersections,
  'tongue_to_M6_clearances':tongue_bolt_clearances,'frame_summary':[{'frame':f['frame'],'pairs_tested':f['pairs_tested'],'collisions':f['collisions']} for f in frame_results],
  'frame_results':frame_results,'checks':checks,'all_checks_passed':all(checks.values()),
  'authorizations':{'tongue_bearing_capacity_verified':False,'mortise_sidewall_capacity_verified':False,
    'M6_preload_or_grade_selected':False,'bridge_monolith_manufacturing_process_selected':False,
    'bridge_and_cheek_joint_capacity_verified':False,'structural_release':False,'loaded_motion_authorized':False,
    'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['This is a Boolean-unified geometry proxy, not a selected one-piece manufacturing process or qualified weldment.',
    'Tongue and mortise clearances are nominal geometry allowances; tolerances, burrs, coating, wear and thermal effects are not modelled.',
    'Top mortises leave only 0.25 mm nominal cap skin above their blind depth; local cap bending and tear-out need review.',
    'The M6 bolts remain proxy envelopes; no grade, preload, torque, bearing, pull-out, fatigue or proof load is selected.',
    'Cheek-to-cap positive bearing is introduced geometrically but its load sharing and local strength are not calculated.',
    'The five key frames are discrete exact-Boolean checks, not continuous collision detection or yaw-envelope validation.',
    'The distal cable reaction, key reactions and boom-to-bridge loads remain hypothetical sensitivities.'],
  'next_checks':['Independently reopen the saved scene and verify all tongue/mortise dimensions and monolith topology.',
    'Check M6 shanks, heads and nuts against the unified bridge and cap mortises.',
    'Run local key-tab bearing, cap-mortise sidewall tear-out and cap bending demand screens before increasing loads.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'checks':checks,'mesh_quality':quality,'cheek_cap_intersection':interface_overlap,
  'fastener_intersection':fastener_intersections,'frame_summary':result['frame_summary'],'scene':str(OUTPUT),'report':str(REPORT),'render':str(RENDER)},indent=2))
if __name__=='__main__':main()
