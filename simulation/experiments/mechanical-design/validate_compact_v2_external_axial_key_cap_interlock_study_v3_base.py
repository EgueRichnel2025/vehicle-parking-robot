#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the cheek/cap interlock and unified bridge."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3_base.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json'
KEY_BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base_validation.json'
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
 out={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':components,
  'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces)}
 bm.free();return out
def exact_intersection(a,b):
 tmp=bpy.data.objects.new('_TEMP_REOPEN_INTERSECTION',a.data.copy());bpy.context.scene.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new('_TEMP_REOPEN_BOOLEAN','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=tmp;tmp.select_set(True);bpy.context.view_layer.update()
 result=bpy.ops.object.modifier_apply(modifier=mod.name)
 if 'FINISHED' not in result:raise RuntimeError(f'Exact Boolean failed: {a.name} / {b.name}')
 bm=bmesh.new();bm.from_mesh(tmp.data);vol=abs(bm.calc_volume(signed=True))*abs(tmp.matrix_world.to_3x3().determinant())*1e9;bm.free()
 me=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if me.users==0:bpy.data.meshes.remove(me)
 return vol
def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));key=json.loads(KEY_BUILD.read_text(encoding='utf-8'))
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;rotor=bpy.data.objects[ROTOR]
 objs={n:bpy.data.objects[n] for n in (*ASSEMBLY_NAMES,*FASTENERS)}
 missing=[n for n in (*ASSEMBLY_NAMES,*FASTENERS) if n not in bpy.data.objects]
 if missing:raise RuntimeError(f'Missing required objects: {missing}')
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
    v=exact_intersection(obj,stage)
    moving_rows.append({'frame':frame,'assembly_object':obj.name,'moving_stage':stage.name,
      'intersection_volume_mm3':round(v,6),'collision':v>0.001})
 # Independent dimensional reconstruction of the tongue/mortise fit from the build record.
 g=build['geometry_mm'];tabs=build['tongues'];mortises=build['mortises']
 tongue_clearance={'x_mm':(g['mortise_size'][0]-g['tongue_size'][0])/2,
  'y_mm':(g['mortise_size'][1]-g['tongue_size'][1])/2,
  'z_mm':(g['mortise_size'][2]-g['tongue_size'][2])/2}
 tongue_bolt=[]
 for t in tabs:
  x,y,z=t['centre_root_local_mm'];sx,sy,sz=t['size_mm']
  for bx,by in g['M6_centres_root_local_mm']:
   dx=max(abs(bx-x)-sx/2,0);dy=max(abs(by-y)-sy/2,0)
   tongue_bolt.append({'tongue':f"{t['side']}_{t['face']}_{x:g}",'bolt_xy_mm':[bx,by],
     'radial_clearance_to_M6_shank_mm':(dx*dx+dy*dy)**0.5-g['M6_clearance_hole_diameter_mm']/2})
 check_pairs=len(moving_rows);bad=[r for r in moving_rows if r['collision']]
 checks={'scene_hash_matches_build_report':sha(SCENE)==build['output_scene_sha256'],
  'exact_four_primary_structural_solids_present':len(q)==4,
  'all_primary_structural_solids_closed_single_component_positive_volume':all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in q.values()),
  'eight_integral_cheek_tongues_recorded':len(tabs)==8,
  'eight_matching_cap_mortises_recorded':len(mortises)==8,
  'tongues_have_positive_nominal_clearance_in_xyz':all(v>0 for v in tongue_clearance.values()),
  'tongues_clear_existing_vertical_M6_shanks':all(x['radial_clearance_to_M6_shank_mm']>0 for x in tongue_bolt),
  'cheeks_fit_caps_without_solid_interpenetration':all(v<=0.001 for c in cheek_cap.values() for v in c.values()),
  'all_twelve_existing_M6_fastener_envelopes_clear_cap_solids':all(v<=0.001 for f in fastener_body.values() for v in f.values()),
  'bridge_links_and_lateral_rails_absorbed_into_monolith':all(n not in bpy.data.objects for n in ('ROOT_CLAMP_NEGATIVE_BRIDGE_LINK','ROOT_CLAMP_POSITIVE_BRIDGE_LINK','ROOT_CLAMP_LATERAL_BRIDGE_NEGATIVE','ROOT_CLAMP_LATERAL_BRIDGE_POSITIVE')),
  'existing_M6_through_hole_pattern_preserved':g['M6_centres_root_local_mm']==[[112.0,-36.0],[112.0,36.0],[130.0,-36.0],[130.0,36.0]],
  'all_five_key_frames_clear_of_stage1_and_stage2':not bad,
  'complete_assembly_exact_boolean_pair_count':check_pairs==160}
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_cap_interlock_study_v3_base',
  'status':'EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_SCENE_REOPENED_AND_CLEARANCE_PASSED_STUDY_ONLY' if all(checks.values()) else 'EXTERNAL_AXIAL_KEY_CAP_INTERLOCK_VALIDATION_FAILED',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'checks':checks,'all_checks_passed':all(checks.values()),
  'primary_mesh_quality':q,'cheek_to_cap_intersection_mm3':cheek_cap,'M6_fastener_to_cap_intersection_mm3':fastener_body,
  'tongue_mortise_nominal_clearance_mm':tongue_clearance,'tongue_to_M6_radial_clearances':tongue_bolt,
  'inventory':{'primary_solids':len(q),'M6_fastener_meshes':len(FASTENERS),'exact_moving_stage_pairs':check_pairs,
    'collision_pairs':len(bad),'frames':list(FRAMES),'pairs_per_frame':check_pairs//len(FRAMES)},
  'frame_summary':[{'frame':f,'pairs_tested':sum(r['frame']==f for r in moving_rows),
    'collisions':sum(r['frame']==f and r['collision'] for r in moving_rows)} for f in FRAMES],
  'moving_stage_results':moving_rows,'authorizations':build['authorizations'],
  'limitations':['The saved scene is a proxy geometry study; no material/process or real tolerance is selected.',
    'Mortise/tab fit is nominal only; no contact pressure or backlash behavior is modelled.',
    'The monolithic bridge is Boolean-unified geometry, not a selected manufacturing process or qualified weldment.',
    'M6, tongue and mortise strength, fatigue, proof load and preload are not evaluated.',
    'Five sampled key frames do not establish continuous motion or yaw swept clearance.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'checks':checks,'inventory':result['inventory'],
  'mesh_quality':q,'cheek_to_cap':cheek_cap,'M6_intersections':fastener_body,
  'tongue_mortise_clearance':tongue_clearance,'frame_summary':result['frame_summary'],'report':str(REPORT)},indent=2))
 if not all(checks.values()):raise RuntimeError('Independent cap interlock validation failed')
if __name__=='__main__':main()
