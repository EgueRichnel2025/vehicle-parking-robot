#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and screen the dual-actuator telescope sidecar mockup."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_telescopic_dual_actuator_sidecar_mockup_v1_validation.json'
KEY_FRAMES=(1,61,121,181,241)
EXPECTED={'STAGE1_CARRIER':{1:0.0,61:-96.0,121:-96.0,181:-96.0,241:0.0},
          'STAGE2_CARRIER':{1:0.0,61:-96.0,121:-288.0,181:-96.0,241:0.0}}
REQUIRED=(
 'ROOT_BEAM_54x16_CHANNEL_40x12','STAGE1_OUTER_38x10_CHANNEL_28x5p5','STAGE2_INNER_26x4p5',
 'STAGE1_LEADSCREW_SHAFT_D8_ROOT_FIXED','STAGE1_ROOT_MOTOR_ENVELOPE','STAGE1_ROOT_BEARING_A','STAGE1_ROOT_BEARING_B',
 'STAGE1_MOVING_NUT_BLOCK','STAGE1_NUT_BRIDGE','STAGE1_NUT_STANDOFF',
 'STAGE2_LEADSCREW_SHAFT_D8_STAGE1_CARRIED','STAGE2_MOTOR_ENVELOPE_CARRIED_BY_STAGE1',
 'STAGE2_STAGE1_BEARING_A','STAGE2_STAGE1_BEARING_B','STAGE2_MOVING_NUT_BLOCK','STAGE2_NUT_BRIDGE','STAGE2_NUT_STANDOFF')

def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def bounds(obj):
 points=[obj.matrix_world@Vector(c) for c in obj.bound_box]
 return ([min(float(p[i])*1000.0 for p in points) for i in range(3)],
         [max(float(p[i])*1000.0 for p in points) for i in range(3)])

def overlap(a,b):return max(0.0,min(a[1],b[1])-max(a[0],b[0]))

def mesh_quality(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);bm.normal_update()
 boundary=sum(1 for e in bm.edges if len(e.link_faces)==1)
 loose=sum(1 for e in bm.edges if len(e.link_faces)==0)
 nonman=sum(1 for e in bm.edges if not e.is_manifold)
 seen=set();components=0
 for v in bm.verts:
  if v.index in seen:continue
  components+=1;seen.add(v.index);stack=[v]
  while stack:
   cur=stack.pop()
   for edge in cur.link_edges:
    nxt=edge.other_vert(cur)
    if nxt.index not in seen:seen.add(nxt.index);stack.append(nxt)
 vol=abs(float(bm.calc_volume(signed=True)))*abs(float(obj.matrix_world.to_3x3().determinant()))*1e9
 result={'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'boundary_edges':boundary,
         'loose_edges':loose,'non_manifold_edges':nonman,'connected_components':components,
         'volume_mm3':vol,'closed_manifold':boundary==0 and loose==0 and nonman==0,
         'single_component':components==1,'positive_volume':vol>0.0}
 bm.free();return result

def main():
 bpy.ops.wm.open_mainfile(filepath=str(SCENE))
 scene=bpy.context.scene
 build=json.loads(BUILD.read_text(encoding='utf-8'))
 digest=sha256(SCENE)
 inventory={name:(bpy.data.objects.get(name) is not None) for name in REQUIRED}
 if not all(inventory.values()):raise AssertionError(f'Missing mockup objects: {[n for n,v in inventory.items() if not v]}')
 carriers={name:bpy.data.objects[name] for name in EXPECTED}
 pose_rows=[];pose_pass=True
 for frame in KEY_FRAMES:
  scene.frame_set(frame);scene.view_layers.update()
  s1=float(carriers['STAGE1_CARRIER'].location.x)*1000.0
  s2=float(carriers['STAGE2_CARRIER'].location.x)*1000.0
  root=bounds(bpy.data.objects['ROOT_BEAM_54x16_CHANNEL_40x12'])
  outer=bounds(bpy.data.objects['STAGE1_OUTER_38x10_CHANNEL_28x5p5'])
  inner=bounds(bpy.data.objects['STAGE2_INNER_26x4p5'])
  root_outer_overlap=overlap((root[0][0],root[1][0]),(outer[0][0],outer[1][0]))
  outer_inner_overlap=overlap((outer[0][0],outer[1][0]),(inner[0][0],inner[1][0]))
  expected_s1=EXPECTED['STAGE1_CARRIER'][frame];expected_s2=EXPECTED['STAGE2_CARRIER'][frame]
  expected_root=(146.0 if frame in (1,241) else 50.0)
  expected_interstage=(261.0 if frame in (1,241,61,181) else 69.0)
  passed=(abs(s1-expected_s1)<0.02 and abs(s2-expected_s2)<0.02 and
          abs(root_outer_overlap-expected_root)<0.05 and abs(outer_inner_overlap-expected_interstage)<0.05)
  pose_pass &= passed
  pose_rows.append({'frame':frame,'stage1_carrier_x_mm':s1,'stage2_carrier_x_mm':s2,
                    'stage2_relative_to_stage1_mm':s2-s1,
                    'root_stage1_overlap_mm':root_outer_overlap,'stage1_stage2_overlap_mm':outer_inner_overlap,
                    'stage1_world_interval_mm':[round(outer[0][0],3),round(outer[1][0],3)],
                    'stage2_world_interval_mm':[round(inner[0][0],3),round(inner[1][0],3)],'passed':passed})
 # Check that each travelling nut remains axially over its own screw and shares its axis.
 shaft_nut_pairs=(('STAGE1_LEADSCREW_SHAFT_D8_ROOT_FIXED','STAGE1_MOVING_NUT_BLOCK'),
                  ('STAGE2_LEADSCREW_SHAFT_D8_STAGE1_CARRIED','STAGE2_MOVING_NUT_BLOCK'))
 nut_rows=[];nut_pass=True
 for frame in KEY_FRAMES:
  scene.frame_set(frame);scene.view_layers.update()
  for shaft_name,nut_name in shaft_nut_pairs:
   sb=bounds(bpy.data.objects[shaft_name]);nb=bounds(bpy.data.objects[nut_name])
   axial=overlap((sb[0][0],sb[1][0]),(nb[0][0],nb[1][0]))
   axis_error=max(abs((sb[0][i]+sb[1][i]-nb[0][i]-nb[1][i])/2.0) for i in (1,2))
   passed=axial>=13.9 and axis_error<0.02
   nut_pass &= passed
   nut_rows.append({'frame':frame,'shaft':shaft_name,'nut':nut_name,
                    'axial_overlap_mm':axial,'axis_center_error_mm':axis_error,'passed':passed})
 # Verify animation interpolation is linear using Blender 5.2 layered-action channel bags.
 interpolation_rows=[]
 for carrier_name in EXPECTED:
  carrier=carriers[carrier_name];action=carrier.animation_data.action if carrier.animation_data else None
  slot=carrier.animation_data.action_slot if carrier.animation_data else None
  vals=[]
  if action and slot:
   for layer in action.layers:
    for strip in layer.strips:
     bag=strip.channelbag(slot)
     if bag:
      for fc in bag.fcurves:
       for kp in fc.keyframe_points:vals.append(kp.interpolation)
  interpolation_rows.append({'carrier':carrier_name,'keyframe_interpolation':sorted(set(vals)),
                             'all_linear':bool(vals) and set(vals)=={'LINEAR'}})
 interpolation_pass=all(r['all_linear'] for r in interpolation_rows)
 expected_parents={
  'STAGE1_LEADSCREW_SHAFT_D8_ROOT_FIXED':None,
  'STAGE1_ROOT_MOTOR_ENVELOPE':None,
  'STAGE1_ROOT_BEARING_A':None,'STAGE1_ROOT_BEARING_B':None,
  'STAGE1_MOVING_NUT_BLOCK':'STAGE1_CARRIER','STAGE1_NUT_BRIDGE':'STAGE1_CARRIER','STAGE1_NUT_STANDOFF':'STAGE1_CARRIER',
  'STAGE2_LEADSCREW_SHAFT_D8_STAGE1_CARRIED':'STAGE1_CARRIER',
  'STAGE2_MOTOR_ENVELOPE_CARRIED_BY_STAGE1':'STAGE1_CARRIER',
  'STAGE2_STAGE1_BEARING_A':'STAGE1_CARRIER','STAGE2_STAGE1_BEARING_B':'STAGE1_CARRIER',
  'STAGE2_MOVING_NUT_BLOCK':'STAGE2_CARRIER','STAGE2_NUT_BRIDGE':'STAGE2_CARRIER','STAGE2_NUT_STANDOFF':'STAGE2_CARRIER',
 }
 parenting_rows=[]
 for name,parent_name in expected_parents.items():
  actual=bpy.data.objects[name].parent.name if bpy.data.objects[name].parent else None
  parenting_rows.append({'object':name,'expected_parent':parent_name,'actual_parent':actual,'passed':actual==parent_name})
 parenting_pass=all(row['passed'] for row in parenting_rows)
 meshes=[o for o in bpy.data.objects if o.type=='MESH']
 mesh_stats={o.name:mesh_quality(o) for o in meshes}
 mesh_pass=all(x['closed_manifold'] and x['single_component'] and x['positive_volume'] for x in mesh_stats.values())
 # The sidecar is intentionally external; report dimensions rather than claim vehicle clearance.
 geom=build['geometry_mm']
 envelope_pass=(geom['external_sidecar_total_width_mm']==90.0 and
                geom['additional_width_vs_root_beam_mm']==36.0 and
                geom['external_package_height_mm']==28.0)
 checks={
  'all_required_drive_and_support_envelopes_present':all(inventory.values()),
  'scene_hash_matches_build_report':digest==build['output_scene_sha256'],
  'all_18_meshes_closed_connected_positive':mesh_pass and len(mesh_stats)==18,
  'stage_translations_and_retained_overlaps_pass_at_all_five_key_poses':pose_pass,
  'both_nuts_remain_aligned_with_their_screw_envelopes_at_all_key_poses':nut_pass,
  'independent_stage_actuator_parenting_is_correct':parenting_pass,
  'stage_carrier_keyframes_use_linear_interpolation':interpolation_pass,
  'external_sidecar_width_and_height_are_reported':envelope_pass,
 }
 report={
  'schema_version':'1.0','study':'compact_v2_telescopic_dual_actuator_sidecar_mockup_v1_validation',
  'status':'REOPENED_DUAL_ACTUATOR_SIDECAR_GEOMETRY_AND_KEY_POSE_SCREEN_PASSED_STUDY_ONLY' if all(checks.values()) else 'DUAL_ACTUATOR_SIDECAR_SCREEN_FAILED',
  'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':digest,
  'build_report':str(BUILD.relative_to(ROOT)),
  'inventory':{'required_objects':len(REQUIRED),'mesh_objects':len(meshes),'mesh_quality':mesh_stats},
  'key_pose_checks':pose_rows,'nut_screw_alignment_checks':nut_rows,'actuator_parenting_checks':parenting_rows,
  'animation_interpolation':interpolation_rows,
  'external_package_envelope':{'width_mm':geom['external_sidecar_total_width_mm'],
                               'additional_width_vs_root_beam_mm':geom['additional_width_vs_root_beam_mm'],
                               'height_mm':geom['external_package_height_mm']},
  'checks':checks,'all_checks_passed':all(checks.values()),
  'authorizations':build['authorizations'],
  'limitations':[
   'This is one arm only; no complete eight-arm synchronization is modelled.',
   'Motor, shaft, bearing, nut and bracket geometry is schematic envelope proxy geometry only.',
   'Nut/screw alignment checks are centreline and axial-overlap checks, not helical thread engagement or bearing fit.',
   'No swept collision check against the complete vehicle, suspension, underbody, yaw pivot, Mecanum wheel, rails or access covers is performed.',
   'The external package is 90 mm wide versus a 54 mm root beam envelope (+36 mm); this sidecar enlargement remains an unresolved integration issue.',
   'No flexible service loop, cable bend radius, strain relief or electrical connector is modelled.',
   'No screw force, torque, buckling, motor, reducer, brake, bearing life, thermal duty, fatigue, loaded motion or manufacturing qualification is included.',
  ],
 }
 OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status']);print('CHECKS',checks);print('KEY_POSES',pose_rows);print('MINIMUM_MESH_STATS',len(meshes));print('VALIDATION',OUTPUT)
 if not report['all_checks_passed']:raise SystemExit(2)

if __name__=='__main__':main()
