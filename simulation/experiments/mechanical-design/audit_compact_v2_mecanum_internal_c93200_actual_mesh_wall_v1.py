#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read-only vertex-ring wall screen for hypothetical internal C93200 sleeve seats."""
from __future__ import annotations
import csv, hashlib, json, math
from collections import defaultdict
from pathlib import Path
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
SOURCE=ROOT/'simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.json'
OUT=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1.csv'
MM=1000.0
BUSHING_OD_MAX=12.076
BUSHING_LENGTH_MAX=8.12
SEAT_RADIUS=BUSHING_OD_MAX/2

def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
 return h.hexdigest()

def mesh_rings(obj):
 if obj.parent is None: raise ValueError(f'No parent for {obj.name}')
 inv=obj.parent.matrix_world.inverted_safe()
 pts=np.asarray([tuple(inv@(obj.matrix_world@v.co)) for v in obj.data.vertices],dtype=float)*MM
 centre=pts.mean(axis=0)
 covariance=np.cov((pts-centre).T)
 eigenvalues,eigenvectors=np.linalg.eigh(covariance)
 axes=eigenvectors[:,np.argsort(eigenvalues)[::-1]].T
 axis=axes[0]
 if axis[np.argmax(np.abs(axis))]<0: axis=-axis
 delta=pts-centre
 axial=delta@axis
 radial=np.linalg.norm(delta-np.outer(axial,axis),axis=1)
 buckets=defaultdict(list)
 for z,r in zip(axial,radial): buckets[round(float(z),2)].append(float(r))
 rings=[]
 for z,values in sorted(buckets.items()):
  if len(values)>=40:
   values=np.asarray(values,dtype=float)
   threshold=0.5*(float(values.min())+float(values.max()))
   inner_count=int(np.count_nonzero(values<threshold))
   rings.append({'axial_mm':float(z),'vertex_count':int(len(values)),
     'inner_loop_vertex_count':inner_count,'outer_loop_vertex_count':int(len(values)-inner_count),
     'inner_radius_mm':float(values.min()),'outer_radius_mm':float(values.max()),
     'radial_values_mm':values})
 if len(rings)<20: raise ValueError(f'Insufficient axial rings for {obj.name}: {len(rings)}')
 return rings, len(obj.data.vertices), len(obj.data.polygons)

def main():
 scene_hash_before=sha256(SCENE)
 source=json.loads(SOURCE.read_text())
 if scene_hash_before!=source['scene_geometry_audit']['source_scene_sha256']:
  raise ValueError('Source scene SHA-256 does not match the merged PR #29 report')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE)); bpy.context.view_layer.update()
 rollers=sorted([o for o in bpy.data.objects if o.name.startswith('MECANUM_ROLLER | ')],key=lambda o:o.name)
 if len(rollers)!=72: raise ValueError(f'Expected 72 roller meshes, found {len(rollers)}')
 rows=[]; ring_counts=[]; vertex_counts=[]; polygon_counts=[]; bore_radii=[]; min_wall=[]; max_axis_step=[]; loop_patterns=set(); study_proxy_count=0
 for obj in rollers:
  if obj.get('physical_component', True) is not False:
   raise ValueError(f'Roller is not marked as a non-physical study proxy: {obj.name}')
  study_proxy_count+=1
  rings,nverts,npolys=mesh_rings(obj)
  loop_patterns.update((r['inner_loop_vertex_count'],r['outer_loop_vertex_count']) for r in rings)
  ring_counts.append(len(rings)); vertex_counts.append(nverts); polygon_counts.append(npolys)
  ring_z=[r['axial_mm'] for r in rings]
  steps=np.diff(ring_z)
  max_axis_step.append(float(np.max(steps)))
  for side,end_z,reverse in [('NEG',rings[0]['axial_mm'],False),('POS',rings[-1]['axial_mm'],True)]:
   selected=[]
   for r in rings:
    distance=(r['axial_mm']-end_z) if not reverse else (end_z-r['axial_mm'])
    if -1e-6<=distance<=BUSHING_LENGTH_MAX+1e-6:
     selected.append((distance,r))
   if not selected: raise ValueError(f'No sampled ring in seat envelope: {obj.name}/{side}')
   selected.sort(key=lambda x:x[0])
   end_ring=selected[0][1]
   radial_wall=[item['outer_radius_mm']-SEAT_RADIUS for _,item in selected]
   minimum=min(radial_wall); maxwall=max(radial_wall)
   local_bores=[item['inner_radius_mm'] for item in rings]
   bore_radii.extend(local_bores)
   min_wall.append(minimum)
   rows.append({'roller_name':obj.name,'end':side,'vertex_count':nverts,'polygon_count':npolys,
      'axial_ring_count':len(rings),'ring_vertices_min':min(r['vertex_count'] for r in rings),
      'ring_vertices_max':max(r['vertex_count'] for r in rings),
      'inner_loop_vertices_min':min(r['inner_loop_vertex_count'] for r in rings),
      'inner_loop_vertices_max':max(r['inner_loop_vertex_count'] for r in rings),
      'outer_loop_vertices_min':min(r['outer_loop_vertex_count'] for r in rings),
      'outer_loop_vertices_max':max(r['outer_loop_vertex_count'] for r in rings),
      'sampled_seat_depth_mm':BUSHING_LENGTH_MAX,'sampled_ring_count_within_depth':len(selected),
      'first_ring_distance_mm':selected[0][0],'last_ring_distance_within_depth_mm':selected[-1][0],
      'open_end_outer_radius_mm':end_ring['outer_radius_mm'],
      'outer_radius_min_within_seat_depth_mm':min(item['outer_radius_mm'] for _,item in selected),
      'hypothetical_remaining_radial_wall_min_mm':minimum,
      'hypothetical_remaining_radial_wall_max_mm':maxwall,
      'through_bore_radius_min_mm':min(local_bores),'through_bore_radius_max_mm':max(local_bores),
      'status':'DISCRETE_VERTEX_RING_ENVELOPE_ONLY_NOT_BOOLEAN_OR_STRENGTH'})
 scene_hash_after=sha256(SCENE)
 if scene_hash_after!=scene_hash_before: raise ValueError('Source scene hash changed during read-only audit')
 walls=[r['hypothetical_remaining_radial_wall_min_mm'] for r in rows]
 ring_v=sorted({(r['ring_vertices_min'],r['ring_vertices_max']) for r in rows})
 data={'audit':'compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1','date':'2026-12-30',
  'status':'READ_ONLY_DISCRETE_MESH_WALL_SCREEN_NOT_CAD_DESIGN_RELEASE',
  'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256_before':scene_hash_before,
  'source_scene_sha256_after':scene_hash_after,'source_scene_unchanged':scene_hash_before==scene_hash_after,
  'source_kinematics_report':'simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.json',
  'roller_count':len(rollers),'roller_end_count':len(rows),'study_proxy_count':study_proxy_count,
  'input_assumption':{'bushing_catalog_model':'Bunting CBM008012008 C93200','catalog_OD_max_mm':BUSHING_OD_MAX,
    'catalog_length_max_mm':BUSHING_LENGTH_MAX,'hypothetical_seat_radius_mm':SEAT_RADIUS,
    'no_fit_selected':True,'no_geometry_cut_or_boolean_performed':True},
  'mesh_sampling':{'method':'PCA axis in wheel-root coordinates; axial vertex rings clustered to 0.01 mm; per-ring radial min/max.',
    'total_mesh_vertices':sum(vertex_counts),'mesh_vertex_count_min':min(vertex_counts),'mesh_vertex_count_max':max(vertex_counts),
    'mesh_polygon_count_min':min(polygon_counts),'mesh_polygon_count_max':max(polygon_counts),
    'axial_ring_count_min':min(ring_counts),'axial_ring_count_max':max(ring_counts),
    'ring_vertex_count_patterns':[list(x) for x in ring_v],
    'inner_outer_loop_vertex_count_patterns':[list(x) for x in sorted(loop_patterns)],
    'maximum_axial_sampling_interval_mm':max(max_axis_step),
    'through_bore_radius_min_mm':min(bore_radii),'through_bore_radius_max_mm':max(bore_radii)},
  'summary':{'hypothetical_remaining_radial_wall_min_mm':min(walls),
    'hypothetical_remaining_radial_wall_max_mm':max(walls),
    'sampled_end_count_below_1_9mm':sum(w<1.9 for w in walls),
    'sampled_end_count_below_2_0mm':sum(w<2.0 for w in walls),
    'sampled_end_count':len(walls)},
  'interpretation':['The hypothetical remaining wall is sampled mesh outer radius minus the hypothetical counterbore radius (catalog maximum sleeve OD / 2).',
    'This samples existing roller shell material after an idealized concentric seat cut; no boolean or actual CAD counterbore has been made.',
    'The source roller meshes are study proxies and their axial/radial vertex sampling is discrete; a local ring minimum is not a continuous surface minimum.',
    'No stress, fatigue, seat retention, interference fit, concentricity tolerance, contact, axial thrust, thermal or lubrication qualification is implied.',
    'No bearing/bushing, seat fit, dimension, or architecture is selected. ROB-02 and MOB-01 remain BLOCKED.'],
  'authorization':{'source_scene_modified':False,'counterbore_boolean_performed':False,'fit_selected':False,
    'bearing_selected':False,'structural_strength_qualified':False,'manufacturing_release':False,'loaded_motion_release':False},
  'ends':rows}
 OUT.write_text(json.dumps(data,indent=2)+'\n')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
 print(json.dumps({'json':str(OUT),'csv':str(CSV),'rollers':len(rollers),'ends':len(rows),'min_wall_mm':min(walls),'max_wall_mm':max(walls),'source_scene_unchanged':scene_hash_before==scene_hash_after,'ring_vertex_patterns':[list(x) for x in ring_v]},indent=2))

if __name__=='__main__': main()
