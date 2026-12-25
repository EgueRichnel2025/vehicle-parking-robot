#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact moving-stage collision sweep of the rounded-root-flare clamp vs all robot telescopes."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend'
SOURCE_REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json'
OUTPUT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1.json'
FRAME_LIST = (1, 61, 121, 181, 241)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact_intersection(a, b) -> float:
    temp = bpy.data.objects.new('_TEMP_ALL_TELESCOPE_INTERSECTION', a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    modifier = temp.modifiers.new('_TEMP_ALL_TELESCOPE_BOOL', 'BOOLEAN')
    modifier.operation = 'INTERSECT'
    modifier.solver = 'EXACT'
    modifier.object = b
    bpy.context.view_layer.objects.active = temp
    temp.select_set(True)
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if 'FINISHED' not in result:
        raise RuntimeError(f'Exact intersection failed: {a.name} / {b.name}')
    bm = bmesh.new()
    bm.from_mesh(temp.data)
    volume = abs(bm.calc_volume(signed=True)) * abs(temp.matrix_world.to_3x3().determinant()) * 1e9
    bm.free()
    mesh = temp.data
    bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def world_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return [[min(point[axis] for point in points), max(point[axis] for point in points)] for axis in range(3)]


def aabb_separation(a, b):
    gaps = []
    for axis in range(3):
        if a[axis][1] < b[axis][0]:
            gaps.append(b[axis][0] - a[axis][1])
        elif b[axis][1] < a[axis][0]:
            gaps.append(a[axis][0] - b[axis][1])
        else:
            gaps.append(0.0)
    return gaps


def main():
    if not SCENE_PATH.is_file() or not SOURCE_REPORT.is_file():
        raise FileNotFoundError('Rounded-root-flare scene and its build report are required.')
    source = json.loads(SOURCE_REPORT.read_text(encoding='utf-8'))
    scene_hash = sha(SCENE_PATH)
    if scene_hash != source['output_scene_sha256']:
        raise RuntimeError('The rounded-root-flare scene has changed since its build report.')
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    scene = bpy.context.scene
    assembly = [
        bpy.data.objects['ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH'],
        bpy.data.objects['ROOT_CLAMP_BOTTOM_CAP'],
        bpy.data.objects['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'],
        bpy.data.objects['ROOT_CLAMP_POSITIVE_SIDE_CHEEK'],
    ]
    for index, suffix in ((1, 'N'), (1, 'P'), (2, 'N'), (2, 'P')):
        assembly.extend((
            bpy.data.objects[f'ROOT_CLAMP_M6_BOLT_SHAFT_{index}{suffix}'],
            bpy.data.objects[f'ROOT_CLAMP_M6_HEAD_{index}{suffix}'],
            bpy.data.objects[f'ROOT_CLAMP_M6_NUT_{index}{suffix}'],
        ))
    stages = sorted((obj for obj in bpy.data.objects if obj.type == 'MESH' and obj.name.startswith((
        'TELESCOPE_STAGE1_OUTER | ', 'TELESCOPE_STAGE2_INNER | ',
    ))), key=lambda obj: obj.name)
    if len(stages) != 16:
        raise RuntimeError(f'Expected 16 telescope stage proxies, found {len(stages)}.')

    frames = []
    all_collisions = []
    total_pairs = 0
    total_aabb_candidates = 0
    total_exact = 0
    for frame in FRAME_LIST:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        rows = []
        for component in assembly:
            component_bounds = world_bounds(component)
            for stage in stages:
                stage_bounds = world_bounds(stage)
                gaps = aabb_separation(component_bounds, stage_bounds)
                aabb_overlap = all(gap == 0.0 for gap in gaps)
                exact_volume = None
                collision = False
                if aabb_overlap:
                    total_aabb_candidates += 1
                    total_exact += 1
                    exact_volume = round(exact_intersection(component, stage), 6)
                    collision = exact_volume > 0.001
                rows.append({
                    'clamp_component': component.name,
                    'telescope_stage': stage.name,
                    'stage_parent': stage.parent.name if stage.parent else None,
                    'aabb_separation_world_mm': [round(value * 1000, 3) for value in gaps],
                    'aabb_disjoint': not aabb_overlap,
                    'exact_intersection_run': aabb_overlap,
                    'exact_intersection_volume_mm3': exact_volume,
                    'collision': collision,
                })
        collisions = [row for row in rows if row['collision']]
        all_collisions.extend({'frame': frame, **row} for row in collisions)
        total_pairs += len(rows)
        frames.append({
            'frame': frame,
            'clamp_stage_pairs_screened': len(rows),
            'aabb_candidate_pairs': sum(row['exact_intersection_run'] for row in rows),
            'exact_intersection_pairs': sum(row['exact_intersection_run'] for row in rows),
            'collision_count': len(collisions),
            'stage_pairs': rows,
        })

    checks = {
        'source_scene_hash_matches_build_report': scene_hash == source['output_scene_sha256'],
        'all_16_telescope_stages_found': len(stages) == 16,
        'all_16_clamp_components_screened': len(assembly) == 16,
        'all_5_frames_have_256_pairs_screened': all(f['clamp_stage_pairs_screened'] == 16 * len(assembly) for f in frames),
        'all_1280_pairs_have_aabb_screen': total_pairs == 1280,
        'all_aabb_candidates_received_exact_boolean_intersection': total_exact == total_aabb_candidates,
        'all_aabb_separated_pairs_excluded_by_disjoint_boxes': all(row['aabb_disjoint'] and not row['exact_intersection_run'] for frame in frames for row in frame['stage_pairs'] if not row['exact_intersection_run']),
        'all_exact_candidate_pairs_collision_free': not all_collisions,
    }
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_rounded_root_flare_all_telescope_envelope_v1',
        'status': 'ROUNDED_ROOT_FLARE_CLEAR_OF_ALL_SAVED_TELESCOPE_STAGE_PROXIES_AT_FIVE_FRAMES' if all(checks.values()) else 'ROUNDED_ROOT_FLARE_TELESCOPE_STAGE_COLLISION_FOUND',
        'scene': str(SCENE_PATH.relative_to(ROOT)),
        'scene_sha256': scene_hash,
        'source_builder_report': str(SOURCE_REPORT.relative_to(ROOT)),
        'frame_list': list(FRAME_LIST),
        'clamp_component_count': len(assembly),
        'telescope_stage_count': len(stages),
        'pairs_per_frame': len(assembly) * len(stages),
        'total_pairs_screened': total_pairs,
        'total_aabb_candidate_pairs': total_aabb_candidates,
        'total_exact_intersection_pairs': total_exact,
        'aabb_disjoint_pairs_excluded_from_exact_phase': total_pairs - total_aabb_candidates,
        'collision_count': len(all_collisions),
        'collisions': all_collisions,
        'frame_summary': [
            {'frame': f['frame'], 'pairs_screened': f['clamp_stage_pairs_screened'],
             'aabb_candidates': f['aabb_candidate_pairs'], 'exact_pairs': f['exact_intersection_pairs'],
             'collisions': f['collision_count']}
            for f in frames
        ],
        'frames': frames,
        'checks': checks,
        'all_checks_passed': all(checks.values()),
        'method': {
            'broad_phase': 'World-space axis-aligned bounding boxes for every clamp component/telescope stage pair. Disjoint AABBs prove the two mesh proxies cannot intersect.',
            'narrow_phase': 'Blender Exact Boolean INTERSECT on every pair whose world-space AABBs overlap or touch.',
            'collision_threshold_mm3': 0.001,
        },
        'authorizations': {
            'continuous_collision_detection_verified': False,
            'dynamic_yaw_envelope_verified': False,
            'loaded_deflection_clearance_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'All 16 saved telescope stage mesh proxies and all 16 clamp/fastener components are screened at five discrete frames only.',
            'AABB-disjoint pairs are excluded from exact Boolean tests because axis-aligned bounding-box separation is sufficient to rule out intersection for the tested proxy meshes.',
            'Pairs whose AABBs overlap are checked with Blender Exact Boolean INTERSECT.',
            'The clamp assembly is evaluated against all corners and front/rear stage objects; this does not certify all vehicle geometry.',
            'No continuous collision detection, dynamic yaw sweep, loaded deflection, tire motion or manufacturing tolerance is included.',
            'The telescope stage meshes are CAD proxies and do not establish physical metrology.',
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({
        'status': result['status'],
        'clamp_component_count': len(assembly),
        'telescope_stage_count': len(stages),
        'frame_summary': result['frame_summary'],
        'total_pairs_screened': total_pairs,
        'total_aabb_candidate_pairs': total_aabb_candidates,
        'total_exact_intersection_pairs': total_exact,
        'collision_count': result['collision_count'],
        'checks': checks,
        'report': str(OUTPUT),
    }, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f'All-telescope collision audit failed: {checks}; collisions={all_collisions[:20]}')


if __name__ == '__main__':
    main()
