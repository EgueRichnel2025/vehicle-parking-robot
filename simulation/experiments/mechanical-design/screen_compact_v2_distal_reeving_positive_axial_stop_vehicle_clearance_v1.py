#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen the positive axial-stop assembly and modified root interfaces against vehicle keepout proxies."""
from __future__ import annotations
import importlib.util,json,math
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_positive_axial_stop_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_vehicle_clearance_v1.json'
COLLECTIONS=('96 | Root clamp and lateral bridge interface candidate','97 | Positive axial stop and root reaction bracket candidate')
FRAMES=list(range(1,242,12))
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
HELPER_PATH=ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py'
spec=importlib.util.spec_from_file_location('compact_v2_clearance_helpers',HELPER_PATH)
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
    build=json.loads(BUILD.read_text())
    parts=[]
    for cname in COLLECTIONS:
        col=bpy.data.collections.get(cname)
        if col is None:raise RuntimeError(f'Missing collection: {cname}')
        parts.extend(o for o in col.objects if o.type=='MESH')
    pad=bpy.data.objects['YAW_ARM_ROOT_ADAPTER_PAD | Front | sx-1 sy-1']
    if pad not in parts:parts.append(pad)
    drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
    rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
    under=helpers.underbody_models()
    drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
    minima={'drive':float('inf'),'rails':float('inf'),'underbody':float('inf')}
    collisions={'drive':[],'rails':[],'underbody':[]};worst={'drive':None,'rails':None,'underbody':None}
    rows=[]
    for frame in FRAMES:
        scene.frame_set(frame);bpy.context.view_layer.update();frame_min={k:float('inf') for k in minima}
        for part in parts:
            pb=helpers.bounds(part)
            for obstacle,ob in drive_boxes:
                g=helpers.gap(pb,ob);minima['drive']=min(minima['drive'],g);frame_min['drive']=min(frame_min['drive'],g)
                if helpers.overlap(pb,ob):collisions['drive'].append({'frame':frame,'part':part.name,'obstacle':obstacle.name,'gap_mm':round(g,5)})
                if g==minima['drive']:worst['drive']={'frame':frame,'part':part.name,'obstacle':obstacle.name,'gap_mm':round(g,5)}
            for obstacle,ob in rail_boxes:
                g=helpers.gap(pb,ob);minima['rails']=min(minima['rails'],g);frame_min['rails']=min(frame_min['rails'],g)
                if helpers.overlap(pb,ob):collisions['rails'].append({'frame':frame,'part':part.name,'obstacle':obstacle.name,'gap_mm':round(g,5)})
                if g==minima['rails']:worst['rails']={'frame':frame,'part':part.name,'obstacle':obstacle.name,'gap_mm':round(g,5)}
            for obstacle in under:
                if obstacle['shape']=='tube':g=helpers.tube_clearance(part,obstacle);method='SEGMENT_TO_ORIENTED_BOX';collision=g<=0
                elif obstacle['shape']=='box':g=helpers.box_sat_gap(part,obstacle['bounds']);method='ORIENTED_BOX_SAT';collision=g<0
                else:g=helpers.gap(pb,obstacle['bounds']);method='ELLIPSOID_AABB_PROXY';collision=helpers.overlap(pb,obstacle['bounds'])
                minima['underbody']=min(minima['underbody'],g);frame_min['underbody']=min(frame_min['underbody'],g)
                if collision:collisions['underbody'].append({'frame':frame,'part':part.name,'obstacle':obstacle['id'],'gap_mm':round(g,5),'method':method})
                if g==minima['underbody']:worst['underbody']={'frame':frame,'part':part.name,'obstacle':obstacle['id'],'gap_mm':round(g,5),'method':method}
        rows.append({'frame':frame,**{f'minimum_{k}_gap_mm':None if math.isinf(v) else round(v,5) for k,v in frame_min.items()}})
    result={
      'schema_version':'1.0','study':'compact_v2_distal_reeving_positive_axial_stop_vehicle_clearance_v1',
      'status':'POSITIVE_AXIAL_STOP_VEHICLE_PROXY_CLEARANCE_SCREEN_PASSED_STUDY_ONLY' if not any(collisions.values()) else 'POSITIVE_AXIAL_STOP_VEHICLE_PROXY_COLLISION_FOUND',
      'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':build['output_scene_sha256'],
      'inventory':{'root_clamp_meshes':sum(1 for o in bpy.data.collections[COLLECTIONS[0]].objects if o.type=='MESH'),
        'positive_stop_meshes':sum(1 for o in bpy.data.collections[COLLECTIONS[1]].objects if o.type=='MESH'),
        'pad_meshes_included':1,'total_screened_meshes':len(parts),'sampled_frames':len(FRAMES),
        'drive_proxy_meshes':len(drive),'rail_access_proxy_meshes':len(rails),'underbody_proxy_models':len(under)},
      'clearance_results':{'drive_collision_pairs':len(collisions['drive']),'rail_collision_pairs':len(collisions['rails']),'underbody_collision_pairs':len(collisions['underbody']),
        'minimum_drive_aabb_gap_mm':None if math.isinf(minima['drive']) else round(minima['drive'],5),
        'minimum_rail_aabb_gap_mm':None if math.isinf(minima['rails']) else round(minima['rails'],5),
        'minimum_underbody_proxy_gap_mm':None if math.isinf(minima['underbody']) else round(minima['underbody'],5),
        'worst_pairs':worst},
      'collisions':collisions,'pose_sweep':rows,
      'limitations':['The new backing plate, tie straps, risers, side screws, root through-bolts and root adapter-pad counterbores are screened against the current Mecanum, rail/access and underbody proxy families.',
        'Drive/rail screens use AABB proxies; underbody box/tube/ellipsoid checks reuse the existing study helper methods.',
        'The root adapter pad and arm beam are study proxies, not measured OEM parts; clearance results do not establish true vehicle fit.',
        'The screen covers 21 sampled positions; no continuous yaw-angle sweep, loaded flex, cable sag or dynamic motion is represented.',
        'No structural capacity, fastener capacity, fatigue or manufacturing release is included.'],
      'authorizations':{'full_vehicle_fit_certified':False,'dynamic_yaw_clearance_validated':False,
        'structural_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
    }
    OUTPUT.parent.mkdir(parents=True,exist_ok=True);OUTPUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'inventory':result['inventory'],'clearance_results':result['clearance_results'],'report':str(OUTPUT)},indent=2))
    if any(collisions.values()):raise RuntimeError('Positive axial-stop vehicle proxy collision found')

if __name__=='__main__':main()
