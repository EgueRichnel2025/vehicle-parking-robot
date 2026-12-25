#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Broad-phase vehicle-proxy envelope audit for all rounded-root-flare clamp solids."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend'
BUILD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1.json'
ROTOR = 'YAW_ROTOR_ROOT | Front | sx-1 sy-1'
CANDIDATE_PREFIXES = (
    'HOLLOW_SIDE_RAIL | Front |', 'RAIL_TOP_ACCESS_COVER | Front |',
    'KEEP_OUT_front_subframe_center_brace', 'KEEP_OUT_front_subframe_rear_crossmember',
    'KEEP_OUT_front_engine_sump_guard', 'KEEP_OUT_front_left_lower_arm_inner',
    'KEEP_OUT_front_left_lower_arm_outer', 'KEEP_OUT_front_under_cover_left',
    'KEEP_OUT_front_under_cover_right', 'SE2025_Lower_Body_With_Wheel_Arches',
    'SE2025_Front_Lower_Bumper_Lip', 'YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1',
)
CLAMP_NAMES = (
    'ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH',
    'ROOT_CLAMP_BOTTOM_CAP',
    'ROOT_CLAMP_NEGATIVE_SIDE_CHEEK',
    'ROOT_CLAMP_POSITIVE_SIDE_CHEEK',
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def root_bounds(obj, rotor):
    inv = rotor.matrix_world.inverted()
    points = [inv @ (obj.matrix_world @ Vector(corner)) for corner in obj.bound_box]
    return [[min(point[i] for point in points) * 1000, max(point[i] for point in points) * 1000] for i in range(3)]


def separation(a, b):
    gaps = []
    for axis in range(3):
        if a[axis][1] < b[axis][0]:
            gaps.append(b[axis][0] - a[axis][1])
        elif b[axis][1] < a[axis][0]:
            gaps.append(a[axis][0] - b[axis][1])
        else:
            gaps.append(0.0)
    return gaps, math.sqrt(sum(value * value for value in gaps))


def exact_intersection(a, b):
    temp = bpy.data.objects.new('_TEMP_VEHICLE_ENVELOPE_INTERSECTION', a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    modifier = temp.modifiers.new('_TEMP_VEHICLE_ENVELOPE_BOOL', 'BOOLEAN')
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
    build = json.loads(BUILD.read_text(encoding='utf-8'))
    scene_hash = sha(SCENE)
    if scene_hash != build['output_scene_sha256']:
        raise RuntimeError('Rounded-root-flare scene hash does not match the builder report.')
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    scene.frame_set(121)
    bpy.context.view_layer.update()
    rotor = bpy.data.objects[ROTOR]
    clamps = [bpy.data.objects[name] for name in CLAMP_NAMES]
    candidates = sorted((obj for obj in bpy.data.objects if obj.type == 'MESH' and obj not in clamps
                         and any(obj.name.startswith(prefix) for prefix in CANDIDATE_PREFIXES)), key=lambda obj: obj.name)
    if len(candidates) < 10:
        raise RuntimeError(f'Expected a meaningful selected vehicle proxy set, found {len(candidates)}.')
    clamp_bounds = {obj.name: root_bounds(obj, rotor) for obj in clamps}
    candidate_bounds = {obj.name: root_bounds(obj, rotor) for obj in candidates}
    rows = []
    exact_count = 0
    for clamp in clamps:
        for candidate in candidates:
            gaps, distance = separation(clamp_bounds[clamp.name], candidate_bounds[candidate.name])
            aabb_overlap = all(gap == 0.0 for gap in gaps)
            volume = None
            if aabb_overlap:
                exact_count += 1
                volume = round(exact_intersection(clamp, candidate), 6)
            rows.append({
                'clamp_object': clamp.name,
                'vehicle_proxy': candidate.name,
                'topology_role': candidate.get('topology_role'),
                'hidden_in_viewport': bool(candidate.hide_get()),
                'hidden_in_render': bool(candidate.hide_render),
                'clamp_bounds_root_local_mm': [[round(x, 3) for x in interval] for interval in clamp_bounds[clamp.name]],
                'vehicle_bounds_root_local_mm': [[round(x, 3) for x in interval] for interval in candidate_bounds[candidate.name]],
                'separation_vector_mm': [round(x, 3) for x in gaps],
                'minimum_AABB_distance_mm': round(distance, 3),
                'AABB_overlap': aabb_overlap,
                'exact_intersection_run': aabb_overlap,
                'exact_intersection_volume_mm3': volume,
                'intersection': (volume > 0.001) if volume is not None else False,
            })

    overlaps = [row for row in rows if row['AABB_overlap']]
    intersections = [row for row in rows if row['intersection']]
    nearest = min(rows, key=lambda row: row['minimum_AABB_distance_mm']) if rows else None
    min_gap_by_axis = {
        axis: min((row['separation_vector_mm'][i] for row in rows if row['separation_vector_mm'][i] > 0), default=None)
        for i, axis in enumerate(('x', 'y', 'z'))
    }
    checks = {
        'scene_hash_matches_build_report': scene_hash == build['output_scene_sha256'],
        'four_structural_clamp_objects_tested': len(clamps) == 4,
        'selected_vehicle_proxy_set_nonempty': len(candidates) >= 10,
        'all_four_clamp_solids_have_rows_for_every_candidate': len(rows) == 4 * len(candidates),
        'every_aabb_overlap_resolved_by_exact_boolean': exact_count == len(overlaps),
        'no_exact_clamp_vehicle_proxy_intersection': not intersections,
    }
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1',
        'status': 'ROUNDED_ROOT_FLARE_CLAMP_CLEAR_OF_SELECTED_VEHICLE_PROXIES' if all(checks.values()) else 'ROUNDED_ROOT_FLARE_CLAMP_VEHICLE_PROXY_INTERSECTION_FOUND',
        'scene': str(SCENE.relative_to(ROOT)),
        'scene_sha256': scene_hash,
        'build_report': str(BUILD.relative_to(ROOT)),
        'tested_frame': 121,
        'tested_clamp_objects': [obj.name for obj in clamps],
        'candidate_count': len(candidates),
        'pair_count': len(rows),
        'AABB_overlap_count': len(overlaps),
        'exact_intersection_count': exact_count,
        'exact_intersection_count_above_threshold': len(intersections),
        'nearest_candidate': nearest,
        'minimum_positive_AABB_gap_by_axis_mm': min_gap_by_axis,
        'candidate_prefixes': list(CANDIDATE_PREFIXES),
        'results': rows,
        'checks': checks,
        'all_checks_passed': all(checks.values()),
        'scope': {
            'method': 'Rotor-local AABB screen for all four clamp solids against selected front vehicle/rail/underbody proxies; exact Boolean intersection is applied to AABB-overlap pairs.',
            'hidden_vehicle_keepout_proxies_included': True,
            'complete_vehicle_CAD_certification': False,
            'dynamic_yaw_and_loaded_deflection': False,
        },
        'authorizations': {
            'selected_proxy_vehicle_envelope_clearance_verified': not intersections,
            'complete_vehicle_clearance_verified': False,
            'dynamic_yaw_clearance_verified': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'Only the selected front underbody, rail, body and yaw-housing proxies listed in the report are screened.',
            'AABB separation is conservative and gives clearance only to the selected proxy boxes.',
            'Only frame 121 is evaluated; no dynamic yaw sweep, continuous collision detection or loaded deflection is included.',
            'The proxies are not metrology of the physical vehicle.',
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({
        'status': result['status'],
        'candidate_count': len(candidates),
        'pair_count': len(rows),
        'AABB_overlap_count': len(overlaps),
        'exact_intersection_count': exact_count,
        'intersection_count': len(intersections),
        'nearest_candidate': nearest,
        'minimum_positive_AABB_gap_by_axis_mm': min_gap_by_axis,
        'checks': checks,
        'report': str(REPORT),
    }, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f'Rounded-root-flare vehicle-envelope audit failed: {checks}; intersections={intersections}')


if __name__ == '__main__':
    main()
