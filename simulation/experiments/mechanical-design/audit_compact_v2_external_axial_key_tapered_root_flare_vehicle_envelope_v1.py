#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Vehicle-proxy envelope audit for the sharp-sided tapered-root-flare V1 assembly."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend'
BUILD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.json'
ROTOR_NAME = 'YAW_ROTOR_ROOT | Front | sx-1 sy-1'
CLAMP_NAMES = (
    'ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH',
    'ROOT_CLAMP_BOTTOM_CAP',
    'ROOT_CLAMP_NEGATIVE_SIDE_CHEEK',
    'ROOT_CLAMP_POSITIVE_SIDE_CHEEK',
)
PREFIXES = (
    'HOLLOW_SIDE_RAIL | Front |', 'RAIL_TOP_ACCESS_COVER | Front |',
    'KEEP_OUT_front_subframe_center_brace', 'KEEP_OUT_front_subframe_rear_crossmember',
    'KEEP_OUT_front_engine_sump_guard', 'KEEP_OUT_front_left_lower_arm_inner',
    'KEEP_OUT_front_left_lower_arm_outer', 'KEEP_OUT_front_under_cover_left',
    'KEEP_OUT_front_under_cover_right', 'SE2025_Lower_Body_With_Wheel_Arches',
    'SE2025_Front_Lower_Bumper_Lip', 'YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1',
)


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def bounds(obj, rotor):
    inverse = rotor.matrix_world.inverted()
    pts = [inverse @ (obj.matrix_world @ Vector(c)) for c in obj.bound_box]
    return [[min(p[i] for p in pts) * 1000.0, max(p[i] for p in pts) * 1000.0] for i in range(3)]


def separation(a, b):
    delta=[]
    for axis in range(3):
        if a[axis][1] < b[axis][0]: delta.append(b[axis][0]-a[axis][1])
        elif b[axis][1] < a[axis][0]: delta.append(a[axis][0]-b[axis][1])
        else: delta.append(0.0)
    return delta, math.sqrt(sum(x*x for x in delta))


def main():
    build=json.loads(BUILD.read_text(encoding='utf-8')); scene_hash=digest(SCENE)
    if build.get('output_scene_sha256') != scene_hash: raise RuntimeError('Sharp flare scene hash differs from builder report.')
    bpy.ops.wm.open_mainfile(filepath=str(SCENE)); scene=bpy.context.scene; scene.frame_set(121); bpy.context.view_layer.update()
    rotor=bpy.data.objects[ROTOR_NAME]
    clamps=[bpy.data.objects[name] for name in CLAMP_NAMES]
    candidates=sorted((o for o in bpy.data.objects if o.type=='MESH' and o not in clamps and any(o.name.startswith(p) for p in PREFIXES)),key=lambda o:o.name)
    if len(candidates)<10: raise RuntimeError(f'Only {len(candidates)} vehicle proxies found.')
    cb={o.name:bounds(o,rotor) for o in clamps}; vb={o.name:bounds(o,rotor) for o in candidates}
    rows=[]
    for clamp in clamps:
        for candidate in candidates:
            delta,distance=separation(cb[clamp.name],vb[candidate.name]); overlap=all(x==0.0 for x in delta)
            rows.append({
                'clamp_object':clamp.name,'vehicle_proxy':candidate.name,
                'topology_role':candidate.get('topology_role'),
                'hidden_in_viewport':bool(candidate.hide_get()),'hidden_in_render':bool(candidate.hide_render),
                'separation_vector_mm':[round(x,3) for x in delta],
                'minimum_AABB_distance_mm':round(distance,3),
                'AABB_overlap':overlap,
            })
    overlaps=[row for row in rows if row['AABB_overlap']]
    nearest=min(rows,key=lambda row:row['minimum_AABB_distance_mm'])
    axis_gap={axis:min((row['separation_vector_mm'][i] for row in rows if row['separation_vector_mm'][i]>0),default=None) for i,axis in enumerate(('x','y','z'))}
    checks={
        'scene_hash_matches_builder_report':scene_hash==build['output_scene_sha256'],
        'four_structural_clamp_solids_tested':len(clamps)==4,
        'fourteen_selected_vehicle_proxies_found':len(candidates)==14,
        'all_56_clamp_vehicle_pairs_screened':len(rows)==56,
        'no_AABB_overlap_with_selected_vehicle_proxies':not overlaps,
    }
    result={
        'schema_version':'1.0','study':'compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1',
        'status':'SHARP_TAPERED_FLARE_CLEAR_OF_SELECTED_VEHICLE_PROXIES' if all(checks.values()) else 'VEHICLE_PROXY_AABB_OVERLAP_FOUND',
        'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':scene_hash,'builder_report':str(BUILD.relative_to(ROOT)),
        'tested_frame':121,'clamp_objects':[o.name for o in clamps],'candidate_count':len(candidates),
        'pair_count':len(rows),'AABB_overlap_count':len(overlaps),'overlaps':overlaps,
        'nearest_candidate':nearest,'minimum_positive_AABB_gap_by_axis_mm':axis_gap,
        'candidate_prefixes':list(PREFIXES),'results':rows,'checks':checks,'all_checks_passed':all(checks.values()),
        'limitations':[
            'Four clamp solids are tested against fourteen selected front underbody, rail, body, keep-out and yaw-bearing proxies at frame 121.',
            'AABB disjointness only establishes separation from the selected proxies, not the complete vehicle CAD.',
            'No continuous yaw, dynamic suspension movement, loaded deflection or tolerance envelope is included.',
        ],
        'authorizations':{'selected_proxy_clearance_verified':not overlaps,'complete_vehicle_clearance_verified':False,'dynamic_yaw_verified':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
    }
    REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'candidate_count':len(candidates),'pair_count':len(rows),'overlaps':len(overlaps),'nearest_candidate':nearest,'axis_gaps':axis_gap,'checks':checks},indent=2))
    if not all(checks.values()): raise RuntimeError(f'Sharp flare vehicle envelope check failed: {checks}')

if __name__=='__main__': main()
