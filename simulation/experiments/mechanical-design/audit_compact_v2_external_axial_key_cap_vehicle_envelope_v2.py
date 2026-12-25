#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Broad-phase vehicle proxy clearance audit for the V2 thickened upper cap."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v2.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v2.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_vehicle_envelope_v2.json'
ROTOR='YAW_ROTOR_ROOT | Front | sx-1 sy-1'
CANDIDATE_PREFIXES=('HOLLOW_SIDE_RAIL | Front |','RAIL_TOP_ACCESS_COVER | Front |',
 'KEEP_OUT_front_subframe_center_brace','KEEP_OUT_front_subframe_rear_crossmember',
 'KEEP_OUT_front_engine_sump_guard','KEEP_OUT_front_left_lower_arm_inner',
 'KEEP_OUT_front_left_lower_arm_outer','KEEP_OUT_front_under_cover_left',
 'KEEP_OUT_front_under_cover_right','SE2025_Lower_Body_With_Wheel_Arches',
 'SE2025_Front_Lower_Bumper_Lip','YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def root_bounds(obj,rotor):
 inv=rotor.matrix_world.inverted();pts=[inv@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
 return [[min(p[i] for p in pts)*1000,max(p[i] for p in pts)*1000] for i in range(3)]
def separation(a,b):
 gaps=[]
 for i in range(3):
  if a[i][1]<b[i][0]:gaps.append(b[i][0]-a[i][1])
  elif b[i][1]<a[i][0]:gaps.append(a[i][0]-b[i][1])
  else:gaps.append(0.0)
 return gaps,math.sqrt(sum(v*v for v in gaps))
def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
 rotor=bpy.data.objects[ROTOR];mon=bpy.data.objects['ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH']
 scene.frame_set(121);bpy.context.view_layer.update();mb=root_bounds(mon,rotor)
 candidates=sorted((o for o in bpy.data.objects if o.type=='MESH' and o!=mon and any(o.name.startswith(p) for p in CANDIDATE_PREFIXES)),key=lambda o:o.name)
 rows=[]
 for o in candidates:
  b=root_bounds(o,rotor);gaps,dist=separation(mb,b)
  rows.append({'object':o.name,'topology_role':o.get('topology_role'),'hidden_in_viewport':bool(o.hide_get()),
    'hidden_in_render':bool(o.hide_render),'bounds_root_local_mm':[[round(x,3) for x in a] for a in b],
    'separation_vector_mm':[round(x,3) for x in gaps],'minimum_AABB_distance_mm':round(dist,3),
    'AABB_overlap':all(x==0 for x in gaps)})
 overlap=[r for r in rows if r['AABB_overlap']]
 nearest=min(rows,key=lambda x:x['minimum_AABB_distance_mm']) if rows else None
 by_axis={axis:min((r['separation_vector_mm'][i] for r in rows if r['separation_vector_mm'][i]>0),default=None) for i,axis in enumerate(('x','y','z'))}
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_cap_vehicle_envelope_v2',
  'status':'V2_UPPER_CAP_CLEAR_OF_SELECTED_VEHICLE_PROXY_ENVELOPES' if not overlap else 'V2_UPPER_CAP_AABB_OVERLAP_WITH_SELECTED_VEHICLE_PROXY',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'build_report':str(BUILD.relative_to(ROOT)),
  'tested_cap':{'object':mon.name,'bounds_root_local_mm':[[round(x,3) for x in a] for a in mb],
    'upper_cap_top_z_mm':round(mb[2][1],3),'thickened_by_mm':2.0},
  'candidate_count':len(candidates),'overlap_count':len(overlap),'nearest_candidate':nearest,
  'minimum_positive_AABB_gap_by_axis_mm':by_axis,
  'minimum_AABB_distance_to_selected_vehicle_proxy_mm':nearest['minimum_AABB_distance_mm'] if nearest else None,'results':rows,
  'scope':{'included_prefixes':list(CANDIDATE_PREFIXES),'included_meshes':[o.name for o in candidates],
    'hidden_vehicle_keepout_proxies_are_included':True,
    'method':'Rotor-local axis-aligned bounding-box separation. Disjoint AABBs prove no mesh intersection for each tested candidate; no exact Boolean needed when broad-phase boxes are disjoint.',
    'not_included':'This is a selected set of front underbody/rail/body proxies, not a complete vehicle CAD certification.'},
  'authorizations':{'selected_proxy_vehicle_envelope_clearance_verified':not bool(overlap),
    'complete_vehicle_clearance_verified':False,'dynamic_yaw_clearance_verified':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['AABB checks use the current CAD proxy objects and their stored transforms; they are not metrology of a real vehicle.',
    'Only the selected front chassis/underbody/body proxies listed in this report are checked.',
    'AABB separation is conservative; it does not provide local distance to curved surfaces.',
    'Dynamic yaw rotation and loaded deflection are not modelled.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'tested':len(rows),'overlap_count':len(overlap),
  'cap_bounds':result['tested_cap']['bounds_root_local_mm'],'nearest':nearest,
  'minimum_positive_AABB_gap_by_axis_mm':by_axis,'report':str(REPORT)},indent=2))
 if overlap:raise RuntimeError(f'V2 upper cap AABB overlaps selected vehicle proxies: {[r["object"] for r in overlap]}')
if __name__=='__main__':main()
