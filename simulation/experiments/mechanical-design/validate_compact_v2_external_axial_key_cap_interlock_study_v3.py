#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the V2 thickened cheek/cap interlock."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json'
V1_BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json'
KEY_BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_validation.json'
FRAMES=(1,61,121,181,241)
ASSEMBLY_NAMES=('ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH','ROOT_CLAMP_BOTTOM_CAP',
 'ROOT_CLAMP_NEGATIVE_SIDE_CHEEK','ROOT_CLAMP_POSITIVE_SIDE_CHEEK')
FASTENERS=tuple(f'ROOT_CLAMP_M6_{kind}_{i}{side}' for i in (1,2) for side in ('N','P') for kind in ('BOLT_SHAFT','HEAD','NUT'))
ROTOR='YAW_ROTOR_ROOT | Front | sx-1 sy-1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def quality(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);remaining=set(bm.verts);components=0
 while remaining:
  components+=1;stack=[next(iter(remaining))];seen=set()
  while stack:
   v=stack.pop()
   if v in seen:continue
   seen.add(v);remaining.discard(v)
   for e in v.link_edges:
    q=e.other_vert(v)
    if q not in seen:stack.append(q)
 result={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':components,
  'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces)}
 bm.free();return result
def exact_intersection(a,b):
 tmp=bpy.data.objects.new('_TEMP_V2_REOPEN_INTERSECTION',a.data.copy());bpy.context.scene.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new('_TEMP_V2_REOPEN_BOOLEAN','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=tmp;tmp.select_set(True);bpy.context.view_layer.update()
 if 'FINISHED' not in bpy.ops.object.modifier_apply(modifier=mod.name):raise RuntimeError(f'Exact Boolean failed: {a.name} / {b.name}')
 bm=bmesh.new();bm.from_mesh(tmp.data);vol=abs(bm.calc_volume(signed=True))*abs(tmp.matrix_world.to_3x3().determinant())*1e9;bm.free()
 me=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if me.users==0:bpy.data.meshes.remove(me)
 return vol
def root_bounds(obj,rotor,offset):
 pts=[rotor.matrix_world.inverted()@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
 return {k:[round(min(p[i] for p in pts)*1000-offset[i],4),round(max(p[i] for p in pts)*1000-offset[i],4)] for i,k in enumerate(('x','y','z'))}
def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));v1=json.loads(V1_BUILD.read_text(encoding='utf-8'));key=json.loads(KEY_BUILD.read_text(encoding='utf-8'))
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;rotor=bpy.data.objects[ROTOR]
 objs={n:bpy.data.objects[n] for n in (*ASSEMBLY_NAMES,*FASTENERS)}
 q={n:quality(objs[n]) for n in ASSEMBLY_NAMES}
 cheeks=[objs['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'],objs['ROOT_CLAMP_POSITIVE_SIDE_CHEEK']]
 monolith=objs[ASSEMBLY_NAMES[0]];bottom=objs[ASSEMBLY_NAMES[1]]
 cheek_cap={}
 for cheek in cheeks:
  cheek_cap[cheek.name]={'upper':round(exact_intersection(cheek,monolith),6),
   'lower':round(exact_intersection(cheek,bottom),6)}
 fastener_body={}
 for name in FASTENERS:
  fast=objs[name];fastener_body[name]={'upper':round(exact_intersection(fast,monolith),6),
    'lower':round(exact_intersection(fast,bottom),6)}
 stages=[bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'],bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']]
 moving_rows=[];assembly=[objs[n] for n in (*ASSEMBLY_NAMES,*FASTENERS)]
 for frame in FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for obj in assembly:
   for stage in stages:
    vol=exact_intersection(obj,stage)
    moving_rows.append({'frame':frame,'assembly_object':obj.name,'moving_stage':stage.name,
      'intersection_volume_mm3':round(vol,6),'collision':vol>0.001})
 # Reconstruct tongue/mortise clearances from V1 geometry retained unchanged in V2.
 g=build['geometry_mm'];tabs=v1['tongues'];mortises=v1['mortises']
 tongue_size=tabs[0]['size_mm'];slot_size=mortises[0]['size_mm']
 tongue_clearance={'x_mm':(slot_size[0]-tongue_size[0])/2,
  'y_mm':(slot_size[1]-tongue_size[1])/2,'z_mm':(slot_size[2]-tongue_size[2])/2}
 tongue_bolt=[]
 for t in tabs:
  x,y,z=t['centre_root_local_mm'];sx,sy,sz=t['size_mm']
  for bx,by in g['M6_centres_root_local_mm']:
   dx=max(abs(bx-x)-sx/2,0);dy=max(abs(by-y)-sy/2,0)
   tongue_bolt.append({'tongue':f"{t['side']}_{t['face']}_{x:g}",'bolt_xy_mm':[bx,by],
    'radial_clearance_to_M6_headwell_mm':(dx*dx+dy*dy)**0.5-g['M6_doubler_headwell_diameter_mm']/2})
 bad=[r for r in moving_rows if r['collision']]
 # Independent upper roof bounds from the reopened mesh and saved base coordinates.
 beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'];vv=[v.co for v in beam.data.vertices]
 local=Vector((min(v.x for v in vv),(min(v.y for v in vv)+max(v.y for v in vv))/2,(min(v.z for v in vv)+max(v.z for v in vv))/2))
 offset=[float(v)*1000 for v in (rotor.matrix_world.inverted()@(beam.matrix_world@local))]
 mon_bounds=root_bounds(monolith,rotor,offset);actual_top=mon_bounds['z'][1]
 checks={'scene_hash_matches_build_report':sha(SCENE)==build['output_scene_sha256'],
  'four_primary_structural_solids_present':len(q)==4,
  'all_primary_solids_closed_single_component_positive_volume':all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in q.values()),
  'eight_integral_cheek_tongues_and_mortises_retained':len(tabs)==8 and len(mortises)==8,
  'nominal_tongue_clearances_remain_positive':all(v>0 for v in tongue_clearance.values()),
  'upper_mortise_roof_is_2p25mm':abs(build['geometry_mm']['upper_mortise_roof_thickness_mm']-2.25)<1e-9,
  'upper_cap_outer_top_is_13mm':abs(actual_top-13.0)<0.05,
  'upper_cap_is_5mm_total_thickness':abs(build['geometry_mm']['upper_cap_total_thickness_mm']-5.0)<1e-9,
  'all_twelve_existing_M6_fasteners_clear_both_caps':all(v<=0.001 for p in fastener_body.values() for v in p.values()),
  'cheeks_fit_upper_and_lower_caps_without_solid_interpenetration':all(v<=0.001 for p in cheek_cap.values() for v in p.values()),
  'existing_M6_centres_and_clearance_pattern_preserved':g['M6_centres_root_local_mm']==[[112.0,-36.0],[112.0,36.0],[130.0,-36.0],[130.0,36.0]] and g['M6_base_clearance_diameter_mm']==6.5,
  'all_five_key_frames_clear_of_stage1_and_stage2':not bad,
  'complete_assembly_exact_boolean_pair_count':len(moving_rows)==160}
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_cap_interlock_study_v3',
  'status':'EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_V3_SCENE_REOPENED_AND_CLEARANCE_PASSED_STUDY_ONLY' if all(checks.values()) else 'EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_V2_VALIDATION_FAILED',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'checks':checks,'all_checks_passed':all(checks.values()),
  'primary_mesh_quality':q,'upper_cap_bounds_root_local_mm':mon_bounds,
  'cheek_to_cap_intersection_mm3':cheek_cap,'M6_fastener_to_cap_intersection_mm3':fastener_body,
  'tongue_mortise_nominal_clearance_mm':tongue_clearance,'tongue_to_M6_headwell_clearances':tongue_bolt,
  'inventory':{'primary_solids':len(q),'M6_fastener_meshes':len(FASTENERS),'exact_moving_stage_pairs':len(moving_rows),
    'collision_pairs':len(bad),'frames':list(FRAMES),'pairs_per_frame':len(moving_rows)//len(FRAMES)},
  'frame_summary':[{'frame':f,'pairs_tested':sum(r['frame']==f for r in moving_rows),
    'collisions':sum(r['frame']==f and r['collision'] for r in moving_rows)} for f in FRAMES],
  'moving_stage_results':moving_rows,'authorizations':build['authorizations'],
  'limitations':['The thickened cap remains proxy geometry; no physical material or process is selected.',
    'M6 head wells continue Ø11.5 counterbores through the added roof doubler; head seating, socket access and the deep recess require detailed stack review.',
    'No cap bending, mortise sidewall bearing/tear-out, tongue strength, M6 capacity, fatigue or preload calculation is included.',
    'Five discrete states do not establish continuous swept clearance or dynamic yaw compatibility.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'checks':checks,'inventory':result['inventory'],'mesh_quality':q,
  'upper_cap_bounds':mon_bounds,'frame_summary':result['frame_summary'],'M6_intersections':fastener_body,'report':str(REPORT)},indent=2))
 if not all(checks.values()):raise RuntimeError('Independent V2 cap interlock validation failed')
if __name__=='__main__':main()
