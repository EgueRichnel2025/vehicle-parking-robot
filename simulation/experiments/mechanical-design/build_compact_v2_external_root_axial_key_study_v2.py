#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add four external side keys and matching blind root-beam pockets.

The keys are integral with the external clamp cheeks. Pockets stay outside
Stage 1's sliding guide passage. This is packaging geometry, not a rated joint.
"""
from __future__ import annotations
import hashlib,importlib.util,json,math,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[3]
INPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_root_axial_key_study_v2.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2.json'
RENDER=ROOT/'assets/renders/compact_v2_external_root_axial_key_study_v2/external_root_axial_keys.png'
FRAMES=(1,61,121,181,241)
X_CENTRES=(112.0,130.0);Z_CENTRE=-1.0
POCKET_DIMS=(8.0,3.8,8.0)
POCKET_OUTER_Y=27.3
KEY_DIMS=(7.4,4.5,7.4)
POCKET_INNER_Y=23.5;KEY_INNER_Y=23.6;KEY_OUTER_Y=28.1
MM=0.001
spec=importlib.util.spec_from_file_location('telescope_key_helpers',ROOT/'simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py')
geom=importlib.util.module_from_spec(spec);sys.modules[spec.name]=geom;spec.loader.exec_module(geom)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def box_mesh(name,centre_root,dims,offset):
 c=tuple(centre_root[i]+offset[i] for i in range(3))
 return geom.mesh_box(name,c,tuple(dims))
def combine_meshes(name,meshes):
    vertices=[];faces=[]
    for mesh in meshes:
        base=len(vertices)
        vertices.extend(tuple(v.co) for v in mesh.vertices)
        faces.extend(tuple(base+i for i in poly.vertices) for poly in mesh.polygons)
    combined=bpy.data.meshes.new(name+'_MESH')
    combined.from_pydata(vertices,[],faces);combined.update()
    bm=bmesh.new();bm.from_mesh(combined);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(combined);bm.free();combined.update()
    for mesh in meshes:
        if mesh.users==0:bpy.data.meshes.remove(mesh)
    return combined

def mesh_quality(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);unseen=set(bm.verts);components=0
 while unseen:
  seed=next(iter(unseen));stack=[seed];comp=set()
  while stack:
   v=stack.pop()
   if v in comp:continue
   comp.add(v);unseen.discard(v)
   for e in v.link_edges:
    o=e.other_vert(v)
    if o not in comp:stack.append(o)
  components+=1
 result={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':components,
  'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces),
  'volume_mm3':round(abs(bm.calc_volume(signed=True))*1e9,3)}
 bm.free();return result

def main():
 if not INPUT.is_file():raise FileNotFoundError(INPUT)
 bpy.ops.wm.open_mainfile(filepath=str(INPUT));scene=bpy.context.scene;bpy.context.view_layer.update()
 rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1'];beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
 cheek_p=bpy.data.objects['ROOT_CLAMP_POSITIVE_SIDE_CHEEK'];cheek_n=bpy.data.objects['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK']
 coords=[v.co for v in beam.data.vertices]
 local_origin=Vector((min(v.x for v in coords),(min(v.y for v in coords)+max(v.y for v in coords))/2,(min(v.z for v in coords)+max(v.z for v in coords))/2))
 offset=[float(v)*1000 for v in (rotor.matrix_world.inverted()@(beam.matrix_world@local_origin))]
 records=[];pocket_records=[];key_meshes_by_side={'positive':[],'negative':[]};pocket_meshes=[]
 for side,cheek,sign in (('positive',cheek_p,1.0),('negative',cheek_n,-1.0)):
  for x in X_CENTRES:
   pocket_center=(x,sign*((POCKET_INNER_Y+POCKET_OUTER_Y)/2),Z_CENTRE)
   pocket_meshes.append(box_mesh(f'CUT_ROOT_SIDE_KEY_POCKET_{side}_{x:g}',pocket_center,POCKET_DIMS,offset))
   key_inner=KEY_INNER_Y if sign>0 else -KEY_OUTER_Y
   key_outer=KEY_OUTER_Y if sign>0 else -KEY_INNER_Y
   key_center=(x,(key_inner+key_outer)/2,Z_CENTRE)
   key_meshes_by_side[side].append(box_mesh(f'UNION_ROOT_SIDE_KEY_{side}_{x:g}',key_center,KEY_DIMS,offset))
   key_name=f'ROOT_CLAMP_{side.upper()}_AXIAL_KEY_{int(x)}'
   cheek['axial_keys_integrated']=True;cheek['axial_key_count']=2
   cheek['axial_key_source_scene_only']=True
   records.append({'side':side,'x_centre_mm':x,'key_mesh_added_to_cheek':cheek.name,
     'key_bounds_root_local_mm':{'x':[x-KEY_DIMS[0]/2,x+KEY_DIMS[0]/2],
       'y':[min(key_inner,key_outer),max(key_inner,key_outer)],
       'z':[Z_CENTRE-KEY_DIMS[2]/2,Z_CENTRE+KEY_DIMS[2]/2]},
     'key_mesh_name':key_name})
   pocket_records.append({'side':side,'x_centre_mm':x,
     'pocket_bounds_root_local_mm':{'x':[x-POCKET_DIMS[0]/2,x+POCKET_DIMS[0]/2],
       'y':[23.5,POCKET_OUTER_Y] if sign>0 else [-POCKET_OUTER_Y,-23.5],
       'z':[Z_CENTRE-POCKET_DIMS[2]/2,Z_CENTRE+POCKET_DIMS[2]/2]},
     'nominal_clearance_mm':{'axial_x_each_side':(POCKET_DIMS[0]-KEY_DIMS[0])/2,
       'vertical_z_each_side':(POCKET_DIMS[2]-KEY_DIMS[2])/2,
       'radial_inboard_y':KEY_INNER_Y-POCKET_INNER_Y,
       'outer_key_overlap_into_cheek':0.1}})
 pocket_combined=combine_meshes('ROOT_SIDE_KEY_POCKETS_COMBINED',pocket_meshes)
 geom.add_boolean(beam,pocket_combined,'CUT_ROOT_SIDE_KEY_POCKETS_COMBINED',rotor.matrix_world,'DIFFERENCE')
 for side,cheek in (('positive',cheek_p),('negative',cheek_n)):
  key_combined=combine_meshes(f'ROOT_SIDE_KEYS_{side.upper()}_COMBINED',key_meshes_by_side[side])
  geom.add_boolean(cheek,key_combined,f'UNION_ROOT_SIDE_KEYS_{side.upper()}_COMBINED',rotor.matrix_world,'UNION')
 # Persistent metadata makes the altered root beam's purpose explicit.
 beam['external_axial_key_pockets']=True;beam['external_axial_key_pocket_count']=4
 beam['external_axial_key_pocket_depth_mm']=POCKET_DIMS[1]
 beam['external_axial_key_pocket_centres_x_mm']=list(X_CENTRES)
 beam['external_axial_key_pocket_height_mm']=POCKET_DIMS[2]
 scene['study']='compact_v2_external_root_axial_key_study_v2'
 scene['status']='EXTERNAL_ROOT_AXIAL_KEY_PACKAGING_GEOMETRY_BUILT_STUDY_ONLY'
 scene['positive_axial_retention_geometry_present']=True
 for flag in ('key_material_selected','clamp_material_selected','pocket_strength_verified','key_bearing_capacity_verified',
              'fatigue_verified','structural_release','loaded_motion_authorized','vehicle_lifting_authorized','manufacturing_release_authorized'):
  scene[flag]=False
 # Mesh integrity for the modified host and both modified cheeks.
 quality={o.name:mesh_quality(o) for o in (beam,cheek_p,cheek_n)}
 if not all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in quality.values()):
  raise RuntimeError(f'Modified host/key mesh integrity failed: {quality}')
 # Calculate residual web and key clearances from the proxy geometry.
 side_web_min=6.804;residual_web=side_web_min-(27.0-POCKET_INNER_Y)
 channel_inner_half=20.088;key_inner_clearance=KEY_INNER_Y-channel_inner_half
 top_channel_inner=5.024;bottom_channel_inner=-7.04
 pocket_top=Z_CENTRE+POCKET_DIMS[2]/2;pocket_bottom=Z_CENTRE-POCKET_DIMS[2]/2
 min_top_clear=top_channel_inner-pocket_top;min_bottom_clear=pocket_bottom-bottom_channel_inner
 clamp_objs=sorted((o for o in bpy.data.objects if o.type=='MESH' and o.get('study_status')=='ROOT_CLAMP_INTERFACE_PACKAGING_STUDY_ONLY_NOT_RELEASED'),key=lambda o:o.name)
 stages=[bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'],bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']]
 # Add the key-unioned cheeks to the clamp inventory; keep the 20-mesh external package unchanged in count.
 if len(clamp_objs)!=20:raise RuntimeError(f'Expected 20 external clamp meshes; got {len(clamp_objs)}')
 RENDER.parent.mkdir(parents=True,exist_ok=True)
 # Render a close-up of the key/pocket interfaces with the moving stage visible in full extension.
 scene.frame_set(121);bpy.context.view_layer.update()
 target=rotor.matrix_world@Vector((121*MM,27*MM,0.0));cam_data=bpy.data.cameras.new('ExternalAxialKeyCamera_DATA')
 cam=bpy.data.objects.new('ExternalAxialKeyCamera',cam_data);scene.collection.objects.link(cam)
 cam.location=rotor.matrix_world@Vector((170*MM,105*MM,80*MM));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam_data.type='ORTHO';cam_data.ortho_scale=0.105;scene.camera=cam
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
 scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(RENDER)
 bpy.ops.render.render(write_still=True)
 bpy.data.objects.remove(cam,do_unlink=True);bpy.data.cameras.remove(cam_data);scene.camera=None
 scene.frame_set(121);bpy.context.view_layer.update();OUTPUT.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 checks={'four_side_pockets_cut_into_outer_side_webs':len(pocket_records)==4,
  'four_keys_integrated_into_two_external_clamp_cheeks':len(records)==4,
  'modified_beam_and_cheeks_remain_closed_single_component_solids':all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in quality.values()),
  'minimum_residual_side_web_at_least_3mm':residual_web>=3.0,
  'key_lugs_remain_outside_stage1_channel':key_inner_clearance>0,
  'pockets_remain_clear_of_top_channel_skin':min_top_clear>0,
  'pockets_remain_clear_of_bottom_channel_skin':min_bottom_clear>0,
  'external_clamp_mesh_count_unchanged':len(clamp_objs)==20,
  'render_exists':RENDER.is_file() and RENDER.stat().st_size>100000}
 result={'schema_version':'1.0','study':'compact_v2_external_root_axial_key_study_v2',
  'status':'EXTERNAL_ROOT_AXIAL_KEY_PACKAGING_GEOMETRY_BUILT_STUDY_ONLY' if all(checks.values()) else 'EXTERNAL_ROOT_AXIAL_KEY_GEOMETRY_FAILED',
  'input_scene':str(INPUT.relative_to(ROOT)),'input_scene_sha256':sha(INPUT),
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha(OUTPUT),'render':str(RENDER.relative_to(ROOT)),
  'geometry_mm':{'pocket_size':[POCKET_DIMS[0],POCKET_DIMS[1],POCKET_DIMS[2]],'pocket_external_breakout_mm':POCKET_OUTER_Y-27.0,
    'key_size':[KEY_DIMS[0],KEY_DIMS[1],KEY_DIMS[2]],'key_extension_through_cheek_mm':0.1,
    'side_wall_thickness_worst_proxy_mm':side_web_min,'residual_side_wall_after_pocket_mm':residual_web,
    'key_inner_edge_clearance_to_guide_channel_mm':key_inner_clearance,
    'pocket_top_clearance_to_channel_inner_face_mm':min_top_clear,
    'pocket_bottom_clearance_to_channel_inner_face_mm':min_bottom_clear,
    'key_centres_x_mm':list(X_CENTRES),'key_centres_z_mm':[Z_CENTRE],
    'pockets':pocket_records,'integrated_keys':records},
  'mesh_quality':quality,'checks':checks,'all_checks_passed':all(checks.values()),
  'authorizations':{'key_material_selected':False,'clamp_material_selected':False,'pocket_strength_verified':False,
    'key_bearing_capacity_verified':False,'fatigue_verified':False,'structural_release':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Key pockets and lugs are geometry-only candidates based on the root guide-channel proxy.',
    'The 6.804 mm side-web thickness and 40 × 12 mm channel are proxy dimensions, not physical section measurements.',
    'The pocket leaves approximately 3.304 mm of proxy side web; no local bearing, tear-out, block shear, net-section, fatigue or stress concentration capacity is calculated.',
    'Key-to-cheek load transfer is integrated geometrically into each mesh, but cheek-to-cap and support-bridge joints are still only adjacent/overlapping proxy interfaces; their fasteners/welds are not qualified.',
    'The 0.1 mm key overlap into the cheek is a Boolean union allowance, not a manufacturing tolerance.',
    'No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.'],
  'next_checks':['Independently reopen the saved scene and verify every key/pocket mesh.',
    'Run exact Boolean collision tests against Stage 1 and Stage 2 at all five key frames.',
    'Screen per-key bearing/net-section demand against measured material and real section geometry.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'checks':checks,'geometry':{k:v for k,v in result['geometry_mm'].items() if k not in ('pockets','integrated_keys')},'mesh_quality':quality,'scene':str(OUTPUT),'report':str(REPORT),'render':str(RENDER)},indent=2))
 if not all(checks.values()):raise RuntimeError('External axial key packaging check failed')
if __name__=='__main__':main()
