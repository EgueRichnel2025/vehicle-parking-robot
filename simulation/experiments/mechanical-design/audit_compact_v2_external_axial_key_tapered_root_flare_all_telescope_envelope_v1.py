#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact/AABB moving-stage envelope audit for the sharp-sided tapered-root-flare study V1."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend'
BUILD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.json'
FRAMES = (1, 61, 121, 181, 241)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bounds(obj):
    points = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return [[min(p[i] for p in points), max(p[i] for p in points)] for i in range(3)]


def gaps(a, b):
    result = []
    for i in range(3):
        if a[i][1] < b[i][0]: result.append(b[i][0] - a[i][1])
        elif b[i][1] < a[i][0]: result.append(a[i][0] - b[i][1])
        else: result.append(0.0)
    return result


def exact_intersection(a, b):
    temp = bpy.data.objects.new('_TEMP_SHARP_FLARE_STAGE_INTERSECTION', a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    mod = temp.modifiers.new('_TEMP_EXACT_INTERSECTION', 'BOOLEAN')
    mod.operation = 'INTERSECT'; mod.solver = 'EXACT'; mod.object = b
    bpy.context.view_layer.objects.active = temp; temp.select_set(True)
    bpy.context.view_layer.update()
    if 'FINISHED' not in bpy.ops.object.modifier_apply(modifier=mod.name):
        raise RuntimeError(f'Exact intersection failed: {a.name} / {b.name}')
    bm = bmesh.new(); bm.from_mesh(temp.data)
    volume = abs(bm.calc_volume(signed=True)) * abs(temp.matrix_world.to_3x3().determinant()) * 1e9
    bm.free(); mesh = temp.data; bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0: bpy.data.meshes.remove(mesh)
    return volume


def main():
    build = json.loads(BUILD.read_text(encoding='utf-8'))
    scene_hash = digest(SCENE)
    if build.get('output_scene_sha256') != scene_hash:
        raise RuntimeError('Sharp flare scene hash does not match its builder report.')
    bpy.ops.wm.open_mainfile(filepath=str(SCENE)); scene = bpy.context.scene
    assembly = [
        bpy.data.objects['ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH'],
        bpy.data.objects['ROOT_CLAMP_BOTTOM_CAP'],
        bpy.data.objects['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'],
        bpy.data.objects['ROOT_CLAMP_POSITIVE_SIDE_CHEEK'],
    ]
    for i, suffix in ((1,'N'),(1,'P'),(2,'N'),(2,'P')):
        for stem in ('ROOT_CLAMP_M6_BOLT_SHAFT','ROOT_CLAMP_M6_HEAD','ROOT_CLAMP_M6_NUT'):
            assembly.append(bpy.data.objects[f'{stem}_{i}{suffix}'])
    stages = sorted((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith((
        'TELESCOPE_STAGE1_OUTER | ', 'TELESCOPE_STAGE2_INNER | '
    ))), key=lambda o:o.name)
    if len(stages) != 16: raise RuntimeError(f'Expected 16 stage proxies, found {len(stages)}.')
    frame_results=[]; collisions=[]; total_aabb=total_exact=0
    for frame in FRAMES:
        scene.frame_set(frame); bpy.context.view_layer.update(); rows=[]
        stage_bounds = {o.name: bounds(o) for o in stages}
        for component in assembly:
            cb = bounds(component)
            for stage in stages:
                delta = gaps(cb, stage_bounds[stage.name]); candidate = all(x == 0.0 for x in delta)
                volume = None; hit = False
                if candidate:
                    total_aabb += 1; total_exact += 1
                    volume = round(exact_intersection(component, stage), 6)
                    hit = volume > 0.001
                row={
                    'clamp_component':component.name,'telescope_stage':stage.name,
                    'aabb_separation_world_m':delta,'aabb_disjoint':not candidate,
                    'exact_intersection_run':candidate,'exact_intersection_volume_mm3':volume,
                    'collision':hit,
                }
                rows.append(row)
                if hit: collisions.append({'frame':frame,**row})
        frame_results.append({'frame':frame,'pairs_screened':len(rows),
                              'aabb_candidates':sum(r['exact_intersection_run'] for r in rows),
                              'exact_tests':sum(r['exact_intersection_run'] for r in rows),
                              'collisions':sum(r['collision'] for r in rows),'pairs':rows})
    total_pairs=sum(f['pairs_screened'] for f in frame_results)
    checks={
        'scene_hash_matches_builder_report':scene_hash==build['output_scene_sha256'],
        'sixteen_stage_proxies_found':len(stages)==16,
        'sixteen_clamp_components_screened':len(assembly)==16,
        'all_five_frames_screen_256_pairs':all(f['pairs_screened']==256 for f in frame_results),
        'all_1280_pairs_aabb_screened':total_pairs==1280,
        'every_aabb_candidate_exactly_tested':total_exact==total_aabb,
        'no_exact_collision_above_threshold':not collisions,
    }
    result={
        'schema_version':'1.0','study':'compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1',
        'status':'SHARP_TAPERED_FLARE_CLEAR_OF_ALL_SAVED_TELESCOPE_STAGE_PROXIES_AT_FIVE_FRAMES' if all(checks.values()) else 'STAGE_COLLISION_FOUND',
        'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':scene_hash,'builder_report':str(BUILD.relative_to(ROOT)),
        'frames':list(FRAMES),'clamp_component_count':len(assembly),'telescope_stage_count':len(stages),
        'total_pairs_screened':total_pairs,'total_aabb_candidates':total_aabb,'total_exact_tests':total_exact,
        'aabb_disjoint_pairs':total_pairs-total_aabb,'collision_count':len(collisions),'collisions':collisions,
        'frame_summary':[{'frame':f['frame'],'pairs_screened':f['pairs_screened'],'aabb_candidates':f['aabb_candidates'],'exact_tests':f['exact_tests'],'collisions':f['collisions']} for f in frame_results],
        'frame_results':frame_results,'checks':checks,'all_checks_passed':all(checks.values()),
        'limitations':[
            'All 16 saved telescope stage mesh proxies are screened against all 16 clamp/fastener components at five discrete frames.',
            'AABB-disjoint pairs cannot intersect; overlapping AABBs receive Blender Exact Boolean INTERSECT.',
            'This is not continuous collision detection, dynamic yaw, loaded deflection or full vehicle envelope certification.',
            'All objects are CAD proxies, not physical metrology.',
        ],
        'authorizations':{'continuous_collision_detection_verified':False,'dynamic_yaw_verified':False,'loaded_deflection_verified':False,'structural_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
    }
    REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'frame_summary':result['frame_summary'],'total_pairs':total_pairs,'AABB_candidates':total_aabb,'exact_tests':total_exact,'collisions':len(collisions),'checks':checks},indent=2))
    if not all(checks.values()): raise RuntimeError(f'Sharp-flare telescope envelope failed: {checks}')

if __name__=='__main__': main()
