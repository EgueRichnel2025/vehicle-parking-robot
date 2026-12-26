#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the V3-derived tapered root-flare scene."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend'
SOURCE_REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json'
OUTPUT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2_validation.json'
FRAME_LIST = (1, 61, 121, 181, 241)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mesh_quality(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [next(iter(unseen))]
        visited = set()
        while stack:
            v = stack.pop()
            if v in visited:
                continue
            visited.add(v)
            unseen.discard(v)
            for edge in v.link_edges:
                other = edge.other_vert(v)
                if other not in visited:
                    stack.append(other)
    volume = bm.calc_volume(signed=True)
    result = {
        'closed_manifold': all(edge.is_manifold for edge in bm.edges),
        'components': components,
        'positive_volume': volume > 0,
        'volume_mm3': round(abs(volume) * 1e9, 3),
    }
    bm.free()
    return result


def exact_intersection(a, b):
    temp = bpy.data.objects.new('_TEMP_VALIDATION_INTERSECTION', a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    modifier = temp.modifiers.new('_TEMP_VALIDATION_BOOL', 'BOOLEAN')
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


def main():
    if not SCENE_PATH.is_file() or not SOURCE_REPORT.is_file():
        raise FileNotFoundError('The built rounded-root-flare scene and its source report are required.')
    source = json.loads(SOURCE_REPORT.read_text(encoding='utf-8'))
    scene_hash = sha(SCENE_PATH)
    if scene_hash != source['output_scene_sha256']:
        raise RuntimeError('Saved scene hash no longer matches the builder report.')
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    scene = bpy.context.scene
    if scene.get('study') != 'compact_v2_external_axial_key_cap_rounded_root_flare_study_v2':
        raise RuntimeError('Unexpected study scene marker.')

    cheeks = [bpy.data.objects['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'], bpy.data.objects['ROOT_CLAMP_POSITIVE_SIDE_CHEEK']]
    upper = bpy.data.objects['ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH']
    lower = bpy.data.objects['ROOT_CLAMP_BOTTOM_CAP']
    structural = [*cheeks, upper, lower]
    topology = {obj.name: mesh_quality(obj) for obj in structural}
    cheek_cap_volumes = {}
    for side, cheek in zip(('negative', 'positive'), cheeks):
        cheek_cap_volumes[f'{side}_upper_mm3'] = round(exact_intersection(cheek, upper), 6)
        cheek_cap_volumes[f'{side}_lower_mm3'] = round(exact_intersection(cheek, lower), 6)

    fasteners = []
    for index, suffix in ((1, 'N'), (1, 'P'), (2, 'N'), (2, 'P')):
        fasteners += [bpy.data.objects[f'ROOT_CLAMP_M6_BOLT_SHAFT_{index}{suffix}'],
                      bpy.data.objects[f'ROOT_CLAMP_M6_HEAD_{index}{suffix}'],
                      bpy.data.objects[f'ROOT_CLAMP_M6_NUT_{index}{suffix}']]
    fastener_volumes = {obj.name: round(exact_intersection(obj, upper), 6) for obj in fasteners}

    moving = [bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'],
              bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']]
    assembly = [upper, lower, *cheeks, *fasteners]
    frame_results = []
    for frame in FRAME_LIST:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        pairs = []
        for obj in assembly:
            for stage in moving:
                volume = exact_intersection(obj, stage)
                pairs.append({
                    'assembly_object': obj.name,
                    'moving_stage': stage.name,
                    'intersection_volume_mm3': round(volume, 6),
                    'collision': volume > 0.001,
                })
        frame_results.append({
            'frame': frame,
            'pairs_tested': len(pairs),
            'collisions': sum(pair['collision'] for pair in pairs),
            'results': pairs,
        })

    geometry = source['geometry_mm']
    checks = {
        'rounded_flare_corner_radii_match_builder': geometry['root_flare_base_corner_radius_mm'] == 0.4 and geometry['root_flare_body_corner_radius_mm'] == 0.2 and geometry['entry_relief_corner_radius_mm'] == 0.6,
        'saved_scene_hash_matches_source_report': scene_hash == source['output_scene_sha256'],
        'scene_study_marker_matches': scene.get('study') == source['study'],
        'both_cheeks_and_both_caps_closed_single_positive_solids': all(
            q['closed_manifold'] and q['components'] == 1 and q['positive_volume'] for q in topology.values()
        ),
        'all_four_cheek_cap_intersections_zero': all(v <= 0.001 for v in cheek_cap_volumes.values()),
        'eight_tapered_root_flares_and_eight_rounded_reliefs_recorded': len(source['root_flare_inventory']) == 8 and len(source['mortise_entry_relief_inventory']) == 8,
        'all_twelve_m6_fastener_envelopes_clear': len(fastener_volumes) == 12 and all(v <= 0.001 for v in fastener_volumes.values()),
        'cap_web_between_entry_reliefs_positive': geometry['remaining_cap_web_between_entry_reliefs_mm'] > 0,
        'entry_relief_separated_from_headwell_in_z': geometry['vertical_separation_to_headwell_start_mm'] > 0,
        'all_five_frames_collision_free': all(frame['collisions'] == 0 for frame in frame_results),
        'all_frame_checks_have_32_pairs': all(frame['pairs_tested'] == 32 for frame in frame_results),
    }
    if not all(checks.values()):
        raise RuntimeError(f'Independent rounded-root-flare validation failed: {checks}')

    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_cap_rounded_root_flare_study_v2_validation',
        'status': 'INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_STUDY_ONLY',
        'scene': str(SCENE_PATH.relative_to(ROOT)),
        'scene_sha256': scene_hash,
        'source_builder_report': str(SOURCE_REPORT.relative_to(ROOT)),
        'source_builder_report_sha256': sha(SOURCE_REPORT),
        'mesh_quality': topology,
        'cheek_cap_exact_intersection_mm3': cheek_cap_volumes,
        'M6_fastener_to_upper_cap_exact_intersection_mm3': fastener_volumes,
        'frame_summary': [
            {'frame': frame['frame'], 'pairs_tested': frame['pairs_tested'], 'collisions': frame['collisions']}
            for frame in frame_results
        ],
        'frame_results': frame_results,
        'checks': checks,
        'all_checks_passed': all(checks.values()),
        'authorizations': {
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'This re-open validation verifies the saved Blender proxy geometry and discrete exact intersections only.',
            'It does not verify strength, root stress, unilateral contact, actual hardware fit or manufacturing feasibility.',
            'No continuous collision detection or full yaw-envelope validation is performed.',
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({
        'status': result['status'],
        'checks': checks,
        'mesh_quality': topology,
        'cheek_cap_exact_intersection_mm3': cheek_cap_volumes,
        'frame_summary': result['frame_summary'],
        'report': str(OUTPUT),
    }, indent=2))


if __name__ == '__main__':
    main()
