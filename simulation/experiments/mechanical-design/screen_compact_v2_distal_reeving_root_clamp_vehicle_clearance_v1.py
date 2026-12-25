#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen the revised root-clamp meshes against vehicle keepout proxies."""
from __future__ import annotations
import importlib.util,json,math
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_root_clamp_vehicle_clearance_v1.json'
COLLECTION='96 | Root clamp and lateral bridge interface candidate'
FRAMES=list(range(1,242,12))
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
HELPER_PATH=ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py'
spec=importlib.util.spec_from_file_location('compact_v2_clearance_helpers',HELPER_PATH)
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
    build=json.loads(BUILD.read_text())
    collection=bpy.data.collections.get(COLLECTION)
    if collection is None:raise RuntimeError('Root clamp collection missing')
    parts=[o for o in collection.objects if o.type=='MESH']
    drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
    rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
    under=helpers.underbody_models()
    drive_boxes=[(o,helpers.bounds(o)) for o in drive]
    rail_boxes=[(o,helpers.bounds(o)) for o in rails]
    min_drive=min_rail=min_under=float('inf')
    collisions={'drive':[],'rails':[],'underbody':[]}
    worst={'drive':None,'rails':None,'underbody':None}
    rows=[]
    for frame in FRAMES:
        scene.frame_set(frame);bpy.context.view_layer.update()
        frame_min={'drive':float('inf'),'rails':float('inf'),'underbody':float('inf')}
        for part in parts:
            pb=helpers.bounds(part)
            for obstacle,ob in drive_boxes:
                gap=helpers.gap(pb,ob);min_drive=min(min_drive,gap);frame_min['drive']=min(frame_min['drive'],gap)
                if helpers.overlap(pb,ob):collisions['drive'].append({'frame':frame,'part':part.name,'obstacle':obstacle.name,'gap_mm':round(gap,5)})
                if gap==min_drive:worst['drive']={'frame':frame,'part':part.name,'obstacle':obstacle.name,'gap_mm':round(gap,5)}
            for obstacle,ob in rail_boxes:
                gap=helpers.gap(pb,ob);min_rail=min(min_rail,gap);frame_min['rails']=min(frame_min['rails'],gap)
                if helpers.overlap(pb,ob):collisions['rails'].append({'frame':frame,'part':part.name,'obstacle':obstacle.name,'gap_mm':round(gap,5)})
                if gap==min_rail:worst['rails']={'frame':frame,'part':part.name,'obstacle':obstacle.name,'gap_mm':round(gap,5)}
            for obstacle in under:
                if obstacle['shape']=='tube':gap=helpers.tube_clearance(part,obstacle);method='SEGMENT_TO_ORIENTED_BOX';collision=gap<=0
                elif obstacle['shape']=='box':gap=helpers.box_sat_gap(part,obstacle['bounds']);method='ORIENTED_BOX_SAT';collision=gap<0
                else:gap=helpers.gap(pb,obstacle['bounds']);method='ELLIPSOID_AABB_PROXY';collision=helpers.overlap(pb,obstacle['bounds'])
                min_under=min(min_under,gap);frame_min['underbody']=min(frame_min['underbody'],gap)
                if collision:collisions['underbody'].append({'frame':frame,'part':part.name,'obstacle':obstacle['id'],'gap_mm':round(gap,5),'method':method})
                if gap==min_under:worst['underbody']={'frame':frame,'part':part.name,'obstacle':obstacle['id'],'gap_mm':round(gap,5),'method':method}
        rows.append({'frame':frame,'minimum_drive_gap_mm':None if math.isinf(frame_min['drive']) else round(frame_min['drive'],5),
                     'minimum_rail_gap_mm':None if math.isinf(frame_min['rails']) else round(frame_min['rails'],5),
                     'minimum_underbody_gap_mm':None if math.isinf(frame_min['underbody']) else round(frame_min['underbody'],5)})
    result={
      'schema_version':'1.0','study':'compact_v2_distal_reeving_root_clamp_vehicle_clearance_v1',
      'status':'ROOT_CLAMP_VEHICLE_PROXY_CLEARANCE_SCREEN_PASSED_STUDY_ONLY' if not any(collisions.values()) else 'ROOT_CLAMP_VEHICLE_PROXY_CLEARANCE_SCREEN_COLLISION_FOUND',
      'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':build['output_scene_sha256'],
      'inventory':{'generated_root_clamp_meshes':len(parts),'sampled_frames':len(FRAMES),'drive_proxy_meshes':len(drive),'rail_access_proxy_meshes':len(rails),'underbody_proxy_models':len(under)},
      'clearance_results':{'drive_collision_pairs':len(collisions['drive']),'rail_collision_pairs':len(collisions['rails']),'underbody_collision_pairs':len(collisions['underbody']),
        'minimum_drive_aabb_gap_mm':None if math.isinf(min_drive) else round(min_drive,5),
        'minimum_rail_aabb_gap_mm':None if math.isinf(min_rail) else round(min_rail,5),
        'minimum_underbody_proxy_gap_mm':None if math.isinf(min_under) else round(min_under,5),
        'worst_pairs':worst},
      'collisions':collisions,'pose_sweep':rows,
      'limitations':['Only the 20 new root-clamp meshes are tested against the current Mecanum, rail/access and underbody proxy families.',
        'Drive and rail screening uses AABB proxies; underbody box/tube/ellipsoid checks use the existing study helper methods.',
        'The existing moving stages and cable path are not re-simulated here; this screen only checks the root-clamp hardware whose pose is fixed to the front-left rotor.',
        'The result is based on proxy vehicle geometry, not an OEM scan or a physical vehicle measurement.',
        'No dynamic yaw-angle sweep, structural strength, loaded motion or manufacturing release is included.'],
      'authorizations':{'full_vehicle_clearance_validated':False,'dynamic_yaw_clearance_validated':False,
        'structural_release':False,'manufacturing_release_authorized':False,'vehicle_lifting_authorized':False},
    }
    OUTPUT.parent.mkdir(parents=True,exist_ok=True);OUTPUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'clearance_results':result['clearance_results'],'report':str(OUTPUT)},indent=2))
    if any(collisions.values()):raise RuntimeError('Root-clamp vehicle proxy collision found')

if __name__=='__main__':main()
