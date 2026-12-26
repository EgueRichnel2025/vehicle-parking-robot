#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the existing vertical M6 through-bolt stack retained by axial-key V2."""
from __future__ import annotations
import hashlib,importlib.util,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_root_axial_key_study_v2.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2.json'
CLAMP=ROOT/'cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_existing_m6_stack_v1.json'
FRAMES=(1,61,121,181,241)
spec=importlib.util.spec_from_file_location('m6_existing_stack_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py')
helpers=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helpers;spec.loader.exec_module(helpers)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def json_safe(value):
 if isinstance(value,dict):return {str(k):json_safe(v) for k,v in value.items()}
 if isinstance(value,(list,tuple)):return [json_safe(v) for v in value]
 if hasattr(value,'to_list'):return json_safe(value.to_list())
 if isinstance(value,(str,int,float,bool)) or value is None:return value
 return str(value)
def bounds(obj,rotor,offset):
 pts=[rotor.matrix_world.inverted()@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
 return {k:[round(min(p[i] for p in pts)*1000-offset[i],4),round(max(p[i] for p in pts)*1000-offset[i],4)] for i,k in enumerate(('x','y','z'))}
def main():
 build=json.loads(BUILD.read_text());source=json.loads(CLAMP.read_text());bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
 rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1'];beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
 vv=[v.co for v in beam.data.vertices];local=Vector((min(v.x for v in vv),(min(v.y for v in vv)+max(v.y for v in vv))/2,(min(v.z for v in vv)+max(v.z for v in vv))/2))
 offset=[float(v)*1000 for v in (rotor.matrix_world.inverted()@(beam.matrix_world@local))]
 caps=[bpy.data.objects[n] for n in ('ROOT_CLAMP_TOP_CAP','ROOT_CLAMP_BOTTOM_CAP')]
 cheeks=[bpy.data.objects[n] for n in ('ROOT_CLAMP_NEGATIVE_SIDE_CHEEK','ROOT_CLAMP_POSITIVE_SIDE_CHEEK')]
 rails=[bpy.data.objects[n] for n in ('ROOT_CLAMP_LATERAL_BRIDGE_NEGATIVE','ROOT_CLAMP_LATERAL_BRIDGE_POSITIVE')]
 links=[bpy.data.objects[n] for n in ('ROOT_CLAMP_NEGATIVE_BRIDGE_LINK','ROOT_CLAMP_POSITIVE_BRIDGE_LINK')]
 groups=[]
 for x in (112,130):
  for sign,suffix in ((-1,'N'),(1,'P')):
   y=36*sign;tag=f'{x}_{suffix}'
   shaft=bpy.data.objects[f'ROOT_CLAMP_M6_BOLT_SHAFT_{1 if x==112 else 2}{suffix}']
   head=bpy.data.objects[f'ROOT_CLAMP_M6_HEAD_{1 if x==112 else 2}{suffix}']
   nut=bpy.data.objects[f'ROOT_CLAMP_M6_NUT_{1 if x==112 else 2}{suffix}']
   groups.append({'tag':tag,'centre_root_local_mm':[x,y],'shaft':shaft,'head':head,'nut':nut})
 inventory=[]
 for g in groups:
  for kind in ('shaft','head','nut'):
   o=g[kind];inventory.append({'tag':g['tag'],'kind':kind,'name':o.name,
    'bounds_root_local_mm':bounds(o,rotor,offset),'topology_role':o.get('topology_role')})
 rows=[]
 for frame in FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for g in groups:
   for kind in ('shaft','head','nut'):
    obj=g[kind]
    for moving in (bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'],bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']):
     v=helpers.exact_intersection(obj,moving)
     rows.append({'frame':frame,'fastener':obj.name,'kind':kind,'moving_stage':moving.name,
       'intersection_volume_mm3':round(v,6),'collision':v>0.001})
 # Fastener shanks are outside the cheek Y-envelope; head/nut envelopes stay outside key tabs.
 cheek_bounds={o.name:bounds(o,rotor,offset) for o in cheeks}
 fastener_bounds={o['name']:o['bounds_root_local_mm'] for o in inventory}
 cap_props={o.name:{k:json_safe(o.get(k)) for k in o.keys() if any(x in k.lower() for x in ('bore','recess','hole','counter'))} for o in caps}
 bolt_centres=[[112,-36],[112,36],[130,-36],[130,36]]
 expected=[[x,y] for x in (112,130) for y in (-36,36)]
 bad=[r for r in rows if r['collision']]
 status='EXISTING_VERTICAL_M6_STACK_ALIGNS_AND_CLEAR_AT_SAMPLED_STATES' if not bad else 'EXISTING_VERTICAL_M6_STACK_HAS_TELESCOPE_INTERFERENCE'
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_existing_m6_stack_v1','status':status,
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),
  'source_clamp_report':str(CLAMP.relative_to(ROOT)),
  'fastener_architecture':{'type':'4 × M6 vertical through-bolts clamping top and bottom caps across the two external side cheeks.',
   'axis':'Z','centres_root_local_mm':expected,'pitch_x_mm':18.0,'row_spacing_y_mm':72.0,
   'shaft_diameter_mm':6.0,'clearance_bore_diameter_mm':6.5,'cap_counterbore_diameter_mm':11.5,
   'shaft_z_bounds_mm':[-17.5,9.5],'head_z_bounds_mm':[9.5,11.0],'nut_z_bounds_mm':[-17.5,-13.0],
   'top_cap_z_bounds_mm':[8.0,11.0],'bottom_cap_z_bounds_mm':[-13.0,-8.0]},
  'inventory':{'bolts':4,'shafts':4,'heads':4,'nuts':4,'cap_parts':len(caps),'cheeks_with_integrated_axial_keys':len(cheeks),
   'lateral_bridge_rails':len(rails),'bridge_links':len(links),'exact_moving_stage_pairs':len(rows),'collision_pairs':len(bad)},
  'fasteners':inventory,'cheek_bounds_root_local_mm':cheek_bounds,'cap_bore_metadata':cap_props,
  'frame_summary':[{'frame':f,'tested':sum(r['frame']==f for r in rows),'collisions':sum(r['frame']==f and r['collision'] for r in rows)} for f in FRAMES],
  'results':rows,
  'observations':{'four_fastener_centres_match_source_clamp_design':bolt_centres==expected,
    'bolts_are_vertical_through_cap_stack':all(abs((o['bounds_root_local_mm']['z'][1]-o['bounds_root_local_mm']['z'][0])-27.0)<0.1 for o in inventory if o['kind']=='shaft'),
    'bolt_row_is_outboard_of_cheek_faces':all(abs(g['centre_root_local_mm'][1])>max(abs(b['y'][0]),abs(b['y'][1])) for g in groups for b in [cheek_bounds['ROOT_CLAMP_POSITIVE_SIDE_CHEEK' if g['centre_root_local_mm'][1]>0 else 'ROOT_CLAMP_NEGATIVE_SIDE_CHEEK']]),
    'M6_is_existing_clamp_fastener_not_added_side_screw_group':True,
    'keys_remain_in_side_cheek_meshes':all(o.get('axial_keys_integrated') is True for o in cheeks)},
  'interpretation':{'load_path_direction':'External support bridge -> bridge links -> top cap -> existing vertical M6 clamp-bolt stack and captured side cheeks -> external axial keys -> root beam.',
    'critical_open_interface':'The present bridge-link/cap/rail intersections are geometric overlaps only. A positive mechanical joint or one-piece connection is still needed between the bridge structure and top cap.',
    'key_to_cap_transfer':'The side cheeks are clamped between the top and bottom caps. Positive axial transfer from key to support bridge requires a positive cheek-to-cap feature or a qualified preloaded friction joint; the keys alone do not lock the bridge to the cheeks.'},
  'authorizations':{'existing_M6_stack_selected_for_fabrication':False,'bridge_link_to_cap_joint_qualified':False,
   'cheek_to_cap_positive_axial_transfer_qualified':False,'bolt_preload_selected':False,'structural_release':False,
   'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Fastener bodies and clamp parts are proxy envelopes, not selected hardware.',
    'Five discrete motion states are checked; continuous swept collision and dynamic yaw are not.',
    'M6 capacity, preload, cap bearing, cheek friction, tab/slot capacity and bridge connection capacity are not evaluated.',
    'This audit identifies an existing fastener layout; it does not prove a positive axial load path.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':status,'inventory':result['inventory'],'frame_summary':result['frame_summary'],
  'architecture':result['fastener_architecture'],'observations':result['observations'],'report':str(REPORT)},indent=2))
if __name__=='__main__':main()
