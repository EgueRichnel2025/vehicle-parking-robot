#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an isolated, read-only-source Blender boolean prototype for one Mecanum roller."""
from __future__ import annotations
import hashlib, json, math
from pathlib import Path
import bpy
import bmesh
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
SOURCE_SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
OUT_BLEND=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.blend'
OUT_JSON=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.json'
EXPECTED_SHA='d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2'
SEAT_OD_MAX=12.076
SEAT_RADIUS=SEAT_OD_MAX/2
SEAT_DEPTH=8.12
CUTTER_EXTENSION=0.30
FINAL_SEGMENTS=384
CONVERGENCE_SEGMENTS=[384,512,768]
REPRESENTATIVE='MECANUM_ROLLER | Front | front_left | 00'
MM=1000.0

def sha256(path:Path)->str:
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def mesh_stats(mesh,axis=None,shoulder_station=None):
 bm=bmesh.new();bm.from_mesh(mesh);bm.normal_update()
 volume=float(bm.calc_volume(signed=True))
 bad=sum(not e.is_manifold for e in bm.edges)
 components=[];unseen=set(bm.faces)
 while unseen:
  f=unseen.pop();stack=[f];n=0
  while stack:
   q=stack.pop();n+=1
   for e in q.edges:
    for other in e.link_faces:
     if other in unseen:unseen.remove(other);stack.append(other)
  components.append(n)
 shoulder_sides={-1:[],1:[]}
 if axis is not None and shoulder_station is not None:
  a=VectorLike(axis)
  for face in bm.faces:
   n=np.asarray(face.normal[:],dtype=float)
   if abs(float(np.dot(n,a)))>0.99999:
    c=np.asarray(face.calc_center_median()[:],dtype=float)
    signed_z=float(np.dot(c,a))
    if abs(abs(signed_z)-shoulder_station)<1e-4:
     shoulder_sides[1 if signed_z>0 else -1].append(face)
 def side_data(faces):
  if not faces:return None
  verts={v for f in faces for v in f.verts};radial=[]
  for vert in verts:
   p=np.asarray(vert.co[:],dtype=float)
   radial.append(float(np.linalg.norm(p-np.dot(p,np.asarray(axis))*np.asarray(axis))))
  return {'face_count':len(faces),'vertex_count':len(verts),'radial_min_mm':min(radial),'radial_max_mm':max(radial),'area_mm2':sum(float(f.calc_area()) for f in faces)}
 shoulder_data={'negative':side_data(shoulder_sides[-1]),'positive':side_data(shoulder_sides[1])} if axis is not None and shoulder_station is not None else None
 result={'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'nonmanifold_edges':bad,'connected_components':len(components),'component_face_counts':sorted(components),'volume_mm3':volume,'shoulder':shoulder_data}
 bm.free();return result

def VectorLike(v): return np.asarray(v,dtype=float)/np.linalg.norm(v)

def recalc_normals(mesh):
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(mesh);bm.free();mesh.update()

def make_cutter(name,centre,axis,u,v,half_length,side,segments):
 z0=side*(half_length-SEAT_DEPTH)
 z1=side*(half_length+CUTTER_EXTENSION)
 vertices=[]
 for z in (z0,z1):
  for i in range(segments):
   theta=2*math.pi*i/segments
   point=centre+axis*z+SEAT_RADIUS*(u*math.cos(theta)+v*math.sin(theta))
   vertices.append(point.tolist())
 faces=[]
 for i in range(segments):
  j=(i+1)%segments;faces.append([i,j,segments+j,segments+i])
 faces.extend([list(range(segments-1,-1,-1)),list(range(segments,2*segments))])
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(vertices,[],faces);mesh.update();recalc_normals(mesh)
 return mesh

def make_target_mesh(name,coords,faces):
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(coords.tolist(),[],faces);mesh.update();recalc_normals(mesh);return mesh

def boolean_pair_trial(coords,faces,centre,axis,u,v,half,segments,solver='EXACT'):
 mesh=make_target_mesh('TRIAL_ROLLER',coords,faces)
 target=bpy.data.objects.new('TRIAL_ROLLER',mesh);bpy.context.collection.objects.link(target)
 before=mesh_stats(mesh)
 after_each=[]
 for side in (-1,1):
  cutter_mesh=make_cutter('TRIAL_CUTTER',centre,axis,u,v,half,side,segments)
  cutter=bpy.data.objects.new('TRIAL_CUTTER',cutter_mesh);bpy.context.collection.objects.link(cutter)
  mod=target.modifiers.new('INTERNAL_SLEEVE_SEAT_BOOLEAN','BOOLEAN');mod.operation='DIFFERENCE';mod.solver=solver;mod.object=cutter
  bpy.context.view_layer.objects.active=target;target.select_set(True);cutter.select_set(False)
  bpy.ops.object.modifier_apply(modifier=mod.name)
  after_each.append(mesh_stats(target.data))
  bpy.data.objects.remove(cutter,do_unlink=True);bpy.data.meshes.remove(cutter_mesh)
 after=mesh_stats(target.data,axis,half-SEAT_DEPTH)
 bpy.data.objects.remove(target,do_unlink=True);bpy.data.meshes.remove(mesh)
 return {'segments':segments,'solver':solver,'before':before,'after_each_end':after_each,'after_both_ends':after,'volume_removed_mm3':before['volume_mm3']-after['volume_mm3']}

def main():
 source_hash_before=sha256(SOURCE_SCENE)
 if source_hash_before!=EXPECTED_SHA:raise RuntimeError(f'Source scene hash mismatch: {source_hash_before}')
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE));bpy.context.view_layer.update()
 src=bpy.data.objects.get(REPRESENTATIVE)
 if src is None or src.type!='MESH':raise RuntimeError(f'Missing representative mesh {REPRESENTATIVE}')
 if src.get('physical_component',True) is not False:raise RuntimeError('Representative roller is not explicitly marked as a study proxy')
 parent=src.parent
 if parent is None:raise RuntimeError('Representative roller has no wheel-root parent')
 inv=parent.matrix_world.inverted_safe()
 source_object_properties={k:src.get(k) for k in ['physical_component','dimensioned_for_fabrication','structural_release','bearing_design_approved','roller_axis_length_mm','through_bore_diameter_mm','barrel_radius_end_mm','barrel_radius_centre_mm']}
 source_coords=np.asarray([tuple(inv@(src.matrix_world@vert.co)) for vert in src.data.vertices],dtype=float)*MM
 centre=source_coords.mean(axis=0)
 coords=source_coords-centre
 covariance=np.cov(coords.T);eigenvalues,eigenvectors=np.linalg.eigh(covariance);axis=eigenvectors[:,np.argmax(eigenvalues)];axis/=np.linalg.norm(axis)
 if axis[np.argmax(np.abs(axis))]<0:axis=-axis
 half=float(np.ptp(coords@axis)/2)
 ref=np.array([1.,0,0]) if abs(axis[0])<0.8 else np.array([0.,1,0])
 u=np.cross(axis,ref);u/=np.linalg.norm(u);v=np.cross(axis,u)
 faces=[list(poly.vertices) for poly in src.data.polygons]
 baseline_mesh=make_target_mesh('SOURCE_REFERENCE',coords,faces)
 baseline=mesh_stats(baseline_mesh)
 bpy.data.meshes.remove(baseline_mesh)
 convergence=[]
 for segments in CONVERGENCE_SEGMENTS:
  convergence.append(boolean_pair_trial(coords,faces,np.zeros(3),axis,u,v,half,segments,'EXACT'))
 final=convergence[-1]
 if final['after_both_ends']['nonmanifold_edges']!=0 or final['after_both_ends']['connected_components']!=1:
  raise RuntimeError('Final boolean prototype is not a single closed manifold mesh')
 if final['after_both_ends']['shoulder'] is None or final['after_both_ends']['shoulder']['negative'] is None or final['after_both_ends']['shoulder']['positive'] is None:
  raise RuntimeError('Expected internal shoulder faces on both ends were not detected')
 # Create a clean, stand-alone comparison scene. All geometry is in millimetres.
 scene=bpy.context.scene
 for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
 for coll in list(scene.collection.children):scene.collection.children.unlink(coll)
 col_source=bpy.data.collections.new('00_SOURCE_REFERENCE_HIDDEN');scene.collection.children.link(col_source)
 col_candidate=bpy.data.collections.new('01_BOOLEAN_SEAT_CANDIDATE');scene.collection.children.link(col_candidate)
 source_mesh=make_target_mesh('UNMODIFIED_SOURCE_PROXY_MESH',coords,faces)
 source_obj=bpy.data.objects.new('SOURCE_REFERENCE__UNMODIFIED_PROXY',source_mesh);col_source.objects.link(source_obj)
 candidate_mesh=make_target_mesh('BOOLEAN_SEAT_CANDIDATE_MESH',coords,faces)
 candidate_obj=bpy.data.objects.new('ROLLER_WITH_TWO_INTERNAL_SEAT_POCKETS__STUDY_ONLY',candidate_mesh);col_candidate.objects.link(candidate_obj)
 end_stats=[]
 for side in (-1,1):
  cm=make_cutter('FINAL_SEAT_CUTTER',np.zeros(3),axis,u,v,half,side,FINAL_SEGMENTS)
  cutter=bpy.data.objects.new('TEMP_FINAL_CUTTER',cm);bpy.context.collection.objects.link(cutter)
  mod=candidate_obj.modifiers.new('C93200_SEAT_POCKET_BOOLEAN','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
  bpy.context.view_layer.objects.active=candidate_obj;candidate_obj.select_set(True);cutter.select_set(False)
  bpy.ops.object.modifier_apply(modifier=mod.name)
  end_stats.append(mesh_stats(candidate_obj.data,axis,half-SEAT_DEPTH))
  bpy.data.objects.remove(cutter,do_unlink=True);bpy.data.meshes.remove(cm)
 candidate_stats=mesh_stats(candidate_obj.data,axis,half-SEAT_DEPTH)
 source_stats=mesh_stats(source_obj.data)
 source_obj.hide_set(True);source_obj.hide_render=True
 # Provenance and study-only metadata are embedded in the isolated file.
 for obj in (source_obj,candidate_obj):
  obj['study_status']='BOOLEAN_PACKAGING_PROTOTYPE_ONLY_NOT_RELEASED'
  obj['physical_component']=False;obj['dimensioned_for_fabrication']=False
  obj['structural_release']=False;obj['manufacturing_release_authorized']=False
  obj['source_scene_sha256']=source_hash_before;obj['source_object_name']=REPRESENTATIVE
 candidate_obj['boolean_solver']='EXACT';candidate_obj['cutter_segments']=FINAL_SEGMENTS
 candidate_obj['hypothetical_seat_OD_mm']=SEAT_OD_MAX;candidate_obj['hypothetical_seat_radius_mm']=SEAT_RADIUS
 candidate_obj['hypothetical_seat_depth_each_end_mm']=SEAT_DEPTH
 candidate_obj['bushing_selected']=False;candidate_obj['fit_selected']=False
 scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=0.001;scene.unit_settings.length_unit='MILLIMETERS'
 scene['document_status']='ISOLATED_BOOLEAN_GEOMETRY_STUDY_ONLY_NOT_PHYSICAL_DESIGN'
 scene['source_scene_sha256']=source_hash_before
 # Select visible candidate for convenient inspection.
 bpy.ops.object.select_all(action='DESELECT');candidate_obj.hide_set(False);candidate_obj.select_set(True);bpy.context.view_layer.objects.active=candidate_obj
 source_hash_after=sha256(SOURCE_SCENE)
 if source_hash_after!=source_hash_before:raise RuntimeError('Source V3 scene changed during isolated boolean operation')
 blend_saved=bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
 # Reopen the saved stand-alone file and independently recheck its two mesh objects.
 bpy.ops.wm.open_mainfile(filepath=str(OUT_BLEND));bpy.context.view_layer.update()
 saved_candidate=bpy.data.objects.get('ROLLER_WITH_TWO_INTERNAL_SEAT_POCKETS__STUDY_ONLY')
 saved_source=bpy.data.objects.get('SOURCE_REFERENCE__UNMODIFIED_PROXY')
 if saved_candidate is None or saved_source is None:raise RuntimeError('Saved isolated .blend is missing source/candidate objects')
 saved_candidate_stats=mesh_stats(saved_candidate.data)
 saved_source_stats=mesh_stats(saved_source.data)
 saved_blend_verification={'candidate_mesh':saved_candidate_stats,'source_reference_mesh':saved_source_stats,
   'candidate_visible':not saved_candidate.hide_get(),'source_reference_hidden':saved_source.hide_get(),
   'metric_unit_system':bpy.context.scene.unit_settings.system,
   'length_unit':bpy.context.scene.unit_settings.length_unit,
   'scale_length':float(bpy.context.scene.unit_settings.scale_length),
   'candidate_study_only':saved_candidate.get('physical_component') is False,
   'fit_selected':saved_candidate.get('fit_selected'),'bushing_selected':saved_candidate.get('bushing_selected')}
 if saved_candidate_stats['nonmanifold_edges']!=0 or saved_candidate_stats['connected_components']!=1:
  raise RuntimeError('Saved .blend candidate failed the reopened topology check')
 if saved_source_stats['faces']!=baseline['faces'] or saved_source_stats['nonmanifold_edges']!=0:
  raise RuntimeError('Saved .blend source reference does not match the original mesh topology')
 data={'audit':'compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1','date':'2026-12-30',
  'status':'ISOLATED_TWO_END_BOOLEAN_PROTOTYPE_GEOMETRY_ONLY_NOT_RELEASED',
  'source_scene':str(SOURCE_SCENE.relative_to(ROOT)),'source_scene_sha256_before':source_hash_before,'source_scene_sha256_after':source_hash_after,'source_scene_unchanged':source_hash_before==source_hash_after,
  'representative_source_object':REPRESENTATIVE,'source_object_properties':source_object_properties,
  'hypothetical_cut_parameters':{'bushing_catalog_model':'Bunting CBM008012008 C93200','catalog_OD_max_mm':SEAT_OD_MAX,'seat_radius_mm':SEAT_RADIUS,'catalog_length_max_mm':SEAT_DEPTH,'seat_depth_each_end_mm':SEAT_DEPTH,'seat_count':2,'boolean_solver':'EXACT','cutter_segments_final':FINAL_SEGMENTS,'cutter_extension_beyond_open_end_mm':CUTTER_EXTENSION,'fit_selected':False},
  'input_mesh':baseline,'boolean_resolution_convergence':convergence,
  'final_candidate':{'mesh':candidate_stats,'mesh_after_negative_end':end_stats[0],'mesh_after_positive_end':end_stats[1],
    'volume_removed_mm3':baseline['volume_mm3']-candidate_stats['volume_mm3'],
    'source_reference_mesh':source_stats,'candidate_is_single_closed_manifold':candidate_stats['nonmanifold_edges']==0 and candidate_stats['connected_components']==1,
    'shoulder_detected_after_negative_cut':end_stats[0]['shoulder'] is not None and end_stats[0]['shoulder']['negative'] is not None,
    'shoulder_detected_at_both_ends':candidate_stats['shoulder'] is not None and candidate_stats['shoulder']['negative'] is not None and candidate_stats['shoulder']['positive'] is not None},
  'isolated_blend_file':str(OUT_BLEND.relative_to(ROOT)),'saved_blend_reopen_verification':saved_blend_verification,
  'interpretation':['Only one representative study-proxy roller was copied into a new stand-alone Blender scene.','Both end-seat pockets are generated with temporary cylindrical cutters and exact Boolean Difference on the copied mesh only.','The original V3 scene file is hash-identical before and after this operation.','The chosen 384-segment cutter is a numerical geometry prototype; the resolution sweep quantifies volume sensitivity.','The isolated result is a closed single-component manifold according to Blender mesh topology checks, but this is not a continuous CAD-kernel verification or mechanical validation.','The hypothetical pocket radius equals half the catalog maximum OD; it is not a specified fit, clearance or interference.','No seat tolerance, bushing retention, axial thrust, lubrication, load capacity, material strength, fatigue, FEA, manufacturing release or loaded operation is established.'],
  'authorization':{'source_scene_modified':False,'original_72_roller_assembly_modified':False,'isolated_blend_created':True,'boolean_geometry_created_on_copy_only':True,'seat_fit_selected':False,'bushing_selected':False,'mechanical_strength_qualified':False,'manufacturing_release':False,'loaded_motion_release':False}}
 OUT_JSON.write_text(json.dumps(data,indent=2)+'\n')
 print(json.dumps({'blend':str(OUT_BLEND),'report':str(OUT_JSON),'source_unchanged':source_hash_before==source_hash_after,'convergence':[{k:r[k] for k in ['segments','volume_removed_mm3']}|{'nonmanifold_edges':r['after_both_ends']['nonmanifold_edges'],'faces':r['after_both_ends']['faces']} for r in convergence], 'final':data['final_candidate']},indent=2))

if __name__=='__main__':main()
