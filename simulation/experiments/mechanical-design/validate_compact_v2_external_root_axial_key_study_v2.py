#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent reopen, key fit and moving-stage clearance validation."""
from __future__ import annotations
import hashlib,importlib.util,json,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_root_axial_key_study_v2.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2_validation.json'
FRAMES=(1,61,121,181,241)
ROTOR='YAW_ROTOR_ROOT | Front | sx-1 sy-1'
spec=importlib.util.spec_from_file_location('axial_key_validation_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py')
helpers=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helpers;spec.loader.exec_module(helpers)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def quality(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);rem=set(bm.verts);components=0
 while rem:
  components+=1;stack=[next(iter(rem))];seen=set()
  while stack:
   v=stack.pop()
   if v in seen:continue
   seen.add(v);rem.discard(v)
   for e in v.link_edges:
    o=e.other_vert(v)
    if o not in seen:stack.append(o)
 result={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':components,
  'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces)}
 bm.free();return result

def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;bpy.context.view_layer.update()
 rotor=bpy.data.objects[ROTOR];beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
 pos=bpy.data.objects['ROOT_CLAMP_POSITIVE_SIDE_CHEEK'];neg=bpy.data.objects['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK']
 stages=[bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'],bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']]
 clamp=sorted((o for o in bpy.data.objects if o.type=='MESH' and o.get('study_status')=='ROOT_CLAMP_INTERFACE_PACKAGING_STUDY_ONLY_NOT_RELEASED'),key=lambda o:o.name)
 q={o.name:quality(o) for o in (beam,pos,neg)}
 # Verify the key/cheek solids do not intrude into the parent side-wall material.
 cheek_beam_intersections={o.name:helpers.exact_intersection(o,beam) for o in (pos,neg)}
 rows=[]
 for frame in FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for obj in clamp:
   for stage in stages:
    v=helpers.exact_intersection(obj,stage)
    rows.append({'frame':frame,'clamp_object':obj.name,'moving_stage':stage.name,
      'intersection_volume_mm3':round(v,6),'collision':v>0.001})
  for stage in stages:
   v=helpers.exact_intersection(beam,stage)
   rows.append({'frame':frame,'clamp_object':beam.name,'moving_stage':stage.name,
      'intersection_volume_mm3':round(v,6),'collision':v>0.001})
 bad=[r for r in rows if r['collision']]
 per_frame=[{'frame':f,'collision_pairs':sum(r['collision'] for r in rows if r['frame']==f),
  'pairs_tested':sum(r['frame']==f for r in rows)} for f in FRAMES]
 expected_pockets=build['geometry_mm']['pockets'];expected_keys=build['geometry_mm']['integrated_keys']
 checks={'scene_hash_matches_build_report':sha(SCENE)==build['output_scene_sha256'],
  'four_external_axial_keys_present_in_report':len(expected_keys)==4,
  'four_matching_blind_pockets_present_in_report':len(expected_pockets)==4,
  'beam_and_both_cheeks_closed_single_component_positive_volume':all(x['closed_manifold'] and x['components']==1 and x['positive_volume'] for x in q.values()),
  'keys_clear_of_beam_parent_material':all(v<=0.001 for v in cheek_beam_intersections.values()),
  'external_clamp_inventory_retained':len(clamp)==20,
  'all_5_frame_clamp_and_beam_checks_collision_free':not bad,
  'all_key_lugs_remain_outside_sliding_channel':build['geometry_mm']['key_inner_edge_clearance_to_guide_channel_mm']>0,
  'min_residual_side_web_over_3mm':build['geometry_mm']['residual_side_wall_after_pocket_mm']>3.0,
  'no_vertical_root_m5_through_bolts_added':not any(o.type=='MESH' and o.name.startswith('ROOT_STOP_M5') for o in bpy.data.objects)}
 result={'schema_version':'1.0','study':'compact_v2_external_root_axial_key_study_v2',
  'status':'EXTERNAL_AXIAL_KEY_SCENE_REOPENED_AND_TELESCOPE_CLEARANCE_PASSED_STUDY_ONLY' if all(checks.values()) else 'EXTERNAL_AXIAL_KEY_VALIDATION_FAILED',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'checks':checks,'all_checks_passed':all(checks.values()),
  'mesh_quality':q,'key_cheek_vs_beam_intersection_mm3':cheek_beam_intersections,
  'inventory':{'external_clamp_meshes':len(clamp),'moving_stages':len(stages),'sampled_frames':list(FRAMES),
    'exact_boolean_pairs':len(rows),'collision_pairs':len(bad)},'frame_summary':per_frame,
  'worst_nonzero_pair':max(rows,key=lambda x:x['intersection_volume_mm3']) if rows else None,
  'results':rows,'authorizations':build['authorizations'],
  'limitations':['Five discrete key states do not replace continuous collision detection.',
    'All beams, keys and clamp members are proxy geometry; physical dimensions and material remain unverified.',
    'No key bearing, shear-out, beam net-section, fatigue, fastener or weld capacity is calculated.',
    'The clamp-to-bridge joints are not qualified; this remains a packaging concept.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'checks':checks,'inventory':result['inventory'],
  'frame_summary':per_frame,'key_cheek_vs_beam_intersection_mm3':cheek_beam_intersections,'report':str(REPORT)},indent=2))
 if not all(checks.values()):raise RuntimeError('External axial-key independent validation failed')
if __name__=='__main__':main()
