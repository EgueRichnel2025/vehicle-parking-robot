#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sweep square support-boom sections against the complete vehicle proxy envelope."""
from __future__ import annotations
import csv,importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.blend'
OUT=ROOT/'simulation/results/compact_v2_distal_reeving_support_boom_section_sweep_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_support_boom_section_sweep_v1.csv'
SIZES=(8.0,10.0,12.0,14.0,16.0,18.0,20.0,22.0,24.0)
FRAMES=(1,13,25,37,49,61,73,85,97,109,121,133,145,157,169,181,193,205,217,229,241)
ROOT_RETURN=149.0;EXT=400.0;RET=600.0;YEXT=48.0;YRET=-48.0;Z=-12.0
ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
spec=importlib.util.spec_from_file_location('distal_reeving_validator',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.py')
val=importlib.util.module_from_spec(spec);spec.loader.exec_module(val);helpers=val.helpers

def root_transform(beam):
    vs=[v.co for v in beam.data.vertices]
    mins=[min(float(v[i]) for v in vs) for i in range(3)]
    maxs=[max(float(v[i]) for v in vs) for i in range(3)]
    local=Vector((mins[0],(mins[1]+maxs[1])/2.0,(mins[2]+maxs[2])/2.0))
    world=beam.matrix_world@local
    basis=beam.matrix_world.to_3x3()
    axes=[(basis@Vector(v)).normalized() for v in ((1,0,0),(0,1,0),(0,0,1))]
    M=Matrix.Identity(4)
    for i,a in enumerate(axes):M.col[i].xyz=a
    M.translation=world
    return M

def to_world(M,p):return M@Vector(tuple(float(v)*0.001 for v in p))

def box_mesh(name,center,dims,M):
    x,y,z=center;dx,dy,dz=(float(v)/2.0 for v in dims)
    local=[(x-dx,y-dy,z-dz),(x+dx,y-dy,z-dz),(x+dx,y+dy,z-dz),(x-dx,y+dy,z-dz),
           (x-dx,y-dy,z+dz),(x+dx,y-dy,z+dz),(x+dx,y+dy,z+dz),(x-dx,y+dy,z+dz)]
    verts=[tuple(to_world(M,p)) for p in local]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(verts,[],faces);mesh.update();return mesh

def add_temp(name,mesh):
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj);return obj

def clear_temp(objects):
    for obj in objects:
        mesh=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
        if mesh.users==0:bpy.data.meshes.remove(mesh)

def main():
 bpy.ops.wm.open_mainfile(filepath=str(BASE));scene=bpy.context.scene
 beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'];M=root_transform(beam)
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 under=helpers.underbody_models();drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 rows=[]
 for size in SIZES:
  booms=[add_temp(f'SWEEP_EXT_BOOM_{size}',box_mesh(f'SWEEP_EXT_BOOM_{size}',((ROOT_RETURN+EXT)/2.0,YEXT,Z),(EXT-ROOT_RETURN,size,size),M)),
         add_temp(f'SWEEP_RET_BOOM_{size}',box_mesh(f'SWEEP_RET_BOOM_{size}',((ROOT_RETURN+RET)/2.0,YRET,Z),(RET-ROOT_RETURN,size,size),M))]
  drive_coll=rail_coll=under_coll=0;min_drive=min_rail=min_under=float('inf');worst=None
  for frame in FRAMES:
   scene.frame_set(frame);bpy.context.view_layer.update()
   for obj in booms:
    ob=helpers.bounds(obj)
    for obstacle,box in drive_boxes:
     g=helpers.gap(ob,box);min_drive=min(min_drive,g)
     if helpers.overlap(ob,box):drive_coll+=1
    for obstacle,box in rail_boxes:
     g=helpers.gap(ob,box);min_rail=min(min_rail,g)
     if helpers.overlap(ob,box):rail_coll+=1
    for u in under:
     if u['shape']=='tube':g=helpers.tube_clearance(obj,u);method='SEGMENT_TO_ORIENTED_BOX';collision=g<=0.0
     elif u['shape']=='box':g=helpers.box_sat_gap(obj,u['bounds']);method='ORIENTED_BOX_SAT';collision=g<0.0
     else:g=helpers.gap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY';collision=helpers.overlap(ob,u['bounds'])
     min_under=min(min_under,g)
     if g==min_under:worst={'frame':frame,'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,5),'method':method}
     if collision:under_coll+=1
  rows.append({'square_section_side_mm':size,'boom_count':2,'drive_aabb_collision_pairs':drive_coll,'rail_aabb_collision_pairs':rail_coll,
    'underbody_collision_pairs':under_coll,'minimum_drive_aabb_gap_mm':round(min_drive,5),
    'minimum_rail_aabb_gap_mm':round(min_rail,5),'minimum_underbody_proxy_gap_mm':round(min_under,5),
    'worst_underbody_pair':worst,'passes_2p5mm_proxy_margin':drive_coll==0 and rail_coll==0 and under_coll==0 and min_under>=2.5})
  clear_temp(booms)
  print('SECTION',size,'collisions',drive_coll,rail_coll,under_coll,'gaps',round(min_drive,2),round(min_rail,2),round(min_under,2),'PASS',rows[-1]['passes_2p5mm_proxy_margin'])
 data={'schema_version':'1.0','study':'compact_v2_distal_reeving_support_boom_section_sweep_v1',
  'status':'SUPPORT_BOOM_SECTION_CLEARANCE_SWEEP_COMPLETED','source_scene':str(BASE.relative_to(ROOT)),
  'tested_square_sections_mm':list(SIZES),'sampled_frames':list(FRAMES),'results':rows,
  'largest_section_passing_2p5mm_proxy_margin':max((r['square_section_side_mm'] for r in rows if r['passes_2p5mm_proxy_margin']),default=None),
  'note':'Only the two long support booms change section. Root saddles, support plates, sheave blocks and ropes remain the V1 package envelopes. Proxy margin is not structural clearance approval.'}
 OUT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  fields=[k for k in rows[0] if k!='worst_underbody_pair'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows([{k:r[k] for k in fields} for r in rows])
 print('LARGEST_PASSING_SECTION',data['largest_section_passing_2p5mm_proxy_margin']);print('REPORT',OUT,'CSV',CSV)
if __name__=='__main__':main()
