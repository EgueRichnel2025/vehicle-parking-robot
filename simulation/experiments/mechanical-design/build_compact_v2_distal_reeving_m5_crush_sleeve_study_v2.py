#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add four internal crush-sleeve packaging proxies to the positive-stop scene."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[3]
INPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_positive_axial_stop_study_v1.blend'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_m5_crush_sleeve_study_v2.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v2.json'
RENDER=ROOT/'assets/renders/compact_v2_distal_reeving_m5_crush_sleeve_study_v2/m5_internal_crush_sleeves.png'
MM=0.001;OD=8.0;ID=5.8;X_CENTRES=(7.0,31.0);Y_CENTRES=(-15.0,15.0)
BOTTOM_INNER_Z=-8.0+0.96;TOP_INNER_Z=8.0-2.976;SLEEVE_Z=(BOTTOM_INNER_Z,TOP_INNER_Z)

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
 return h.hexdigest()

def annular_mesh(name,x,y,z0,z1,od,id_,n=64):
 ro=od/2;ri=id_/2;verts=[]
 for radius,z in ((ro,z0),(ro,z1),(ri,z0),(ri,z1)):
  for i in range(n):
   a=2*math.pi*i/n;verts.append((x+radius*math.cos(a),y+radius*math.sin(a),z))
 faces=[]
 for i in range(n):
  j=(i+1)%n
  faces.append((i,j,n+j,n+i))
  faces.append((2*n+i,3*n+i,3*n+j,2*n+j))
  faces.append((i,2*n+i,2*n+j,j))
  faces.append((n+i,n+j,3*n+j,3*n+i))
 return verts,faces

def make_sleeve(name,x,y,rotor,offset,collection,mat):
 verts,faces=annular_mesh(name,x,y,*SLEEVE_Z,OD,ID)
 mesh=bpy.data.meshes.new(name+'_MESH')
 mesh.from_pydata([tuple((p[i]+offset[i])*MM for i in range(3)) for p in verts],[],faces)
 mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()
 obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj);obj.data.materials.append(mat)
 obj.parent=rotor;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
 obj['topology_role']='M5_INTERNAL_CRUSH_SLEEVE_PACKAGING_PROXY'
 obj['study_status']='INTERNAL_CRUSH_SLEEVE_PACKAGING_STUDY_ONLY_NOT_RELEASED'
 obj['physical_component']=False;obj['dimensioned_for_fabrication']=False
 obj['structural_release']=False;obj['manufacturing_release_authorized']=False;obj['rotor_attached']=True
 obj['outer_diameter_mm']=OD;obj['inner_diameter_mm']=ID;obj['nominal_length_mm']=TOP_INNER_Z-BOTTOM_INNER_Z
 obj['axis']='Z';obj['root_local_centre_mm']=[x,y,(TOP_INNER_Z+BOTTOM_INNER_Z)/2]
 obj['end_contact_planes_root_z_mm']=[BOTTOM_INNER_Z,TOP_INNER_Z]
 return obj

def quality(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);unseen=set(bm.verts);components=0
 while unseen:
  seed=next(iter(unseen));stack=[seed];comp=set()
  while stack:
   v=stack.pop()
   if v in comp:continue
   comp.add(v);unseen.discard(v)
   for e in v.link_edges:
    other=e.other_vert(v)
    if other not in comp:stack.append(other)
  components+=1
 result={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':components,'signed_volume_local_units3':bm.calc_volume(signed=True),'vertices':len(bm.verts),'faces':len(bm.faces)}
 bm.free();return result

def root_bounds(obj,rotor,offset):
 inv=rotor.matrix_world.inverted();pts=[inv@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
 return {axis:[min(p[i] for p in pts)*1000-offset[i],max(p[i] for p in pts)*1000-offset[i]] for i,axis in enumerate(('x','y','z'))}

def main():
 if not INPUT.is_file():raise FileNotFoundError(INPUT)
 input_hash=sha(INPUT);bpy.ops.wm.open_mainfile(filepath=str(INPUT));scene=bpy.context.scene;bpy.context.view_layer.update()
 rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1'];beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
 verts=[v.co for v in beam.data.vertices]
 origin_local=Vector((min(v.x for v in verts),(min(v.y for v in verts)+max(v.y for v in verts))/2,(min(v.z for v in verts)+max(v.z for v in verts))/2))
 offset=[float(v)*1000 for v in (rotor.matrix_world.inverted()@(beam.matrix_world@origin_local))]
 col=bpy.data.collections.new('98 | M5 internal crush sleeve packaging candidate');scene.collection.children.link(col)
 mat=bpy.data.materials.new('M5 crush sleeve | brushed steel');mat.diffuse_color=(0.75,0.48,0.18,1);mat.use_nodes=True
 bsdf=mat.node_tree.nodes.get('Principled BSDF')
 if bsdf:bsdf.inputs['Base Color'].default_value=(0.75,0.48,0.18,1);bsdf.inputs['Metallic'].default_value=0.8;bsdf.inputs['Roughness'].default_value=0.24
 objects=[]
 for x in X_CENTRES:
  for y in Y_CENTRES:objects.append(make_sleeve(f'ROOT_STOP_M5_CRUSH_SLEEVE_X{x:g}_Y{y:+g}',x,y,rotor,offset,col,mat))
 qualities={o.name:quality(o) for o in objects};bounds={o.name:root_bounds(o,rotor,offset) for o in objects}
 if not all(q['closed_manifold'] and q['components']==1 and q['signed_volume_local_units3']>0 for q in qualities.values()):raise RuntimeError('Crush sleeve mesh quality failed')
 scene['study']='compact_v2_distal_reeving_m5_crush_sleeve_study_v2';scene['m5_internal_crush_sleeves_present']=True
 scene['m5_crush_sleeve_count']=4;scene['crush_sleeve_dimensions_mm']=[OD,ID,TOP_INNER_Z-BOTTOM_INNER_Z]
 scene['structural_release']=False;scene['loaded_motion_authorized']=False;scene['vehicle_lifting_authorized']=False;scene['manufacturing_release_authorized']=False
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);RENDER.parent.mkdir(parents=True,exist_ok=True)
 # A dedicated view of the sleeve interfaces; hide only the surrounding beam for visibility.
 beam.hide_render=True
 for name in ('ROOT_STOP_BACKING_PLATE','ROOT_STOP_TWIN_SIDE_STRAP_REACTION_BRACKET'):
  if bpy.data.objects.get(name):bpy.data.objects[name].hide_render=True
 camdata=bpy.data.cameras.new('M5CrushSleeveCamera_DATA');cam=bpy.data.objects.new('M5CrushSleeveCamera',camdata);scene.collection.objects.link(cam)
 target=rotor.matrix_world@Vector((19*MM,0.0,-1.0*MM));cam.location=rotor.matrix_world@Vector((65*MM,-100*MM,60*MM));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camdata.type='ORTHO';camdata.ortho_scale=0.10;scene.camera=cam
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
 scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(RENDER)
 bpy.ops.render.render(write_still=True)
 # Restore render visibility before saving the design scene.
 beam.hide_render=False
 for name in ('ROOT_STOP_BACKING_PLATE','ROOT_STOP_TWIN_SIDE_STRAP_REACTION_BRACKET'):
  if bpy.data.objects.get(name):bpy.data.objects[name].hide_render=False
 bpy.data.objects.remove(cam,do_unlink=True);bpy.data.cameras.remove(camdata)
 bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 # Cavity clearance: the inner side-web faces are at ±20.034 mm from section centre.
 cavity_half_width=54.0/2.0-6.912;centre_abs=max(abs(v) for v in Y_CENTRES);side_clear=cavity_half_width-centre_abs-OD/2
 hole_shaft_radial=(ID-5.0)/2
 annulus_area=math.pi/4*(OD**2-ID**2)
 result={'schema_version':'1.0','study':'compact_v2_distal_reeving_m5_crush_sleeve_study_v2',
  'status':'FOUR_M5_CRUSH_SLEEVE_PACKAGING_GEOMETRY_BUILT_STUDY_ONLY',
  'input_scene':str(INPUT.relative_to(ROOT)),'input_scene_sha256':input_hash,
  'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':sha(OUTPUT),
  'render':str(RENDER.relative_to(ROOT)),
  'geometry_mm':{'outer_diameter':OD,'inner_diameter':ID,'radial_wall_thickness':(OD-ID)/2,
    'bottom_inner_contact_z':BOTTOM_INNER_Z,'top_inner_contact_z':TOP_INNER_Z,
    'sleeve_length':TOP_INNER_Z-BOTTOM_INNER_Z,'inner_gap':TOP_INNER_Z-BOTTOM_INNER_Z,
    'centres_root_local_mm':[[x,y,(TOP_INNER_Z+BOTTOM_INNER_Z)/2] for x in X_CENTRES for y in Y_CENTRES],
    'm5_shank_diameter_mm':5.0,'m5_hole_diameter_mm':5.5,
    'minimum_radial_clearance_to_inner_side_web_mm':side_clear,
    'radial_clearance_between_sleeve_id_and_m5_shank_mm':hole_shaft_radial,
    'annular_end_contact_area_mm2':annulus_area},
  'mesh_quality':qualities,'root_bounds_mm':bounds,
  'checks':{'four_sleeves_created':len(objects)==4,
    'all_sleeves_closed_single_component_positive_volume':all(q['closed_manifold'] and q['components']==1 and q['signed_volume_local_units3']>0 for q in qualities.values()),
    'all_sleeves_have_8mm_od':all(abs((b['x'][1]-b['x'][0])-OD)<0.03 and abs((b['y'][1]-b['y'][0])-OD)<0.03 for b in bounds.values()),
    'all_sleeves_span_measured_inner_skin_gap':all(abs((b['z'][1]-b['z'][0])-(TOP_INNER_Z-BOTTOM_INNER_Z))<0.03 for b in bounds.values()),
    'sleeve_id_clears_5mm_m5_shank':hole_shaft_radial>0,
    'sleeves_clear_inner_side_webs':side_clear>0,
    'sleeve_starts_clear_of_root_beam_end':min(x-OD/2 for x in X_CENTRES)>0,
    'all_sleeves_parented_to_front_left_yaw_rotor':all(o.parent==rotor and o.get('rotor_attached') is True for o in objects),
    'scene_render_exists':RENDER.is_file() and RENDER.stat().st_size>10000},
  'limitations':['Sleeves are packaging proxies only; OD, ID, material, finish and tolerance are not selected for fabrication.',
    'The skin gauges and internal gap are read from the Blender proxy, not verified physical hardware.',
    'Sleeve end contact is nominally coincident with the two inner skin surfaces; contact flatness and interference are not analysed.',
    'No preload, compression strength, local skin bearing, tube crushing, bolt bending, fatigue or corrosion check is included.',
    'No load is assigned to the sleeve and no structural or manufacturing release is authorized.'],
  'authorizations':{'sleeve_material_selected':False,'sleeve_dimensions_released':False,'bolt_preload_selected':False,
    'tube_crushing_capacity_verified':False,'M5_joint_capacity_verified':False,'structural_release':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False}}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'checks':result['checks'],'geometry':result['geometry_mm'],'scene':str(OUTPUT),'report':str(REPORT),'render':str(RENDER)},indent=2))
 if not all(result['checks'].values()):raise RuntimeError('Crush sleeve geometry check failed')
if __name__=='__main__':main()
