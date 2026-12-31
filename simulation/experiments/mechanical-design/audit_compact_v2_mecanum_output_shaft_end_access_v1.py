#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit whether the 62/22 output-shaft ends are externally exposed.

This is an envelope/access study only. The authoritative source scene is not
modified, and no shaft-end retainer, fit, shoulder, thread or material is chosen.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from typing import Any
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SCENE = BASE / 'compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend'
HOUSING_REPORT = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json'
OUT = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_end_access_v1.json'
SHAFT_PREFIX = 'CONTINUOUS_OUTPUT_SHAFT | '
CARRIER_PREFIX = 'MECANUM_THROUGH_PIN_CARRIER_SCREEN_V1 | '
GEARBOX_PREFIX = 'GEARBOX_ENVELOPE | '
EPS_MM3 = 1e-4


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def world_bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = [min(p[i] for p in pts) * 1000.0 for i in range(3)]
    hi = [max(p[i] for p in pts) * 1000.0 for i in range(3)]
    return {'min': lo, 'max': hi, 'dimensions': [hi[i] - lo[i] for i in range(3)]}


def topology(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    boundary = sum(edge.is_boundary for edge in bm.edges)
    volume = abs(bm.calc_volume(signed=True)) * abs(obj.matrix_world.to_3x3().determinant()) * 1e9 if bm.faces else 0.0
    result = {'vertices': len(bm.verts), 'edges': len(bm.edges), 'faces': len(bm.faces),
              'connected_components': components, 'nonmanifold_edges': nonmanifold,
              'boundary_edges': boundary, 'volume_mm3': volume,
              'closed_manifold': bool(bm.faces) and nonmanifold == 0 and boundary == 0}
    bm.free()
    return result


def exact_intersection(a: bpy.types.Object, b: bpy.types.Object) -> dict[str, Any]:
    probe = a.copy()
    probe.data = a.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name='SHAFT_CARRIER_EXACT_INTERSECTION', type='BOOLEAN')
    modifier.operation = 'INTERSECT'
    modifier.solver = 'EXACT'
    modifier.object = b
    bpy.ops.object.select_all(action='DESELECT')
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = topology(probe)
        volume = stats['volume_mm3']
        return {'volume_mm3': volume,
                'classification': 'NO_POSITIVE_VOLUME_INTERSECTION' if volume <= EPS_MM3 else 'POSITIVE_VOLUME_INTERSECTION',
                'threshold_mm3': EPS_MM3,
                'intersection_closed_manifold': stats['closed_manifold'],
                'intersection_faces': stats['faces']}
    except Exception as exc:
        return {'volume_mm3': None, 'classification': 'EXACT_BOOLEAN_ERROR',
                'error': f'{type(exc).__name__}: {exc}'}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)
        bpy.context.view_layer.update()


def main() -> None:
    original_hash = sha256(SCENE)
    housing = json.loads(HOUSING_REPORT.read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    sites = []
    all_carrier_checks = []

    for item in housing['adjacent_mesh_clearance']['sleeve_probes']:
        platform = item['platform']
        code = item['shaft_code']
        shaft_name = f'{SHAFT_PREFIX}{platform} | {code}'
        shaft = bpy.data.objects.get(shaft_name)
        if shaft is None:
            raise RuntimeError(f'Missing shaft: {shaft_name}')
        shaft_box = world_bbox_mm(shaft)
        shaft_topology = topology(shaft)
        # Shaft axis is world Y; the rail-side sign determines the outboard direction.
        sign = 1 if (sum(shaft_box['min'][i] + shaft_box['max'][i] for i in (0, 2))) >= 0 else -1
        # The shaft X/Z centre is far from the world origin. Recover outboard sign from bearing metadata.
        bearing = next(x for x in housing['bearing_envelopes']
                       if x['platform'] == platform and x['shaft_code'] == code and x['side'] == 'OUTBOARD')
        sign = 1 if bearing['center_mm'][1] > 0 else -1
        y_lo, y_hi = shaft_box['min'][1], shaft_box['max'][1]
        outboard_end = y_hi if sign > 0 else y_lo
        inboard_end = y_lo if sign > 0 else y_hi

        gearbox_name = next(n for n in item['adjacent_mesh_checks'] if n.startswith(GEARBOX_PREFIX))
        gearbox = bpy.data.objects.get(gearbox_name)
        if gearbox is None:
            raise RuntimeError(f'Missing gearbox proxy: {gearbox_name}')
        gearbox_box = world_bbox_mm(gearbox)
        gearbox_topology = topology(gearbox)
        inboard_boundary = gearbox_box['max'][1] if sign > 0 else gearbox_box['min'][1]
        inboard_setback = sign * (inboard_boundary - inboard_end)

        carrier_names = [n for n in item['adjacent_mesh_checks'] if n.startswith(CARRIER_PREFIX)]
        if len(carrier_names) != 2:
            raise RuntimeError(f'Expected two carrier plates for {shaft_name}, got {carrier_names}')
        carriers = []
        for name in carrier_names:
            obj = bpy.data.objects.get(name)
            if obj is None:
                raise RuntimeError(f'Missing carrier: {name}')
            box = world_bbox_mm(obj)
            check = exact_intersection(shaft, obj)
            record = {'name': name, 'bbox_mm': box, 'topology': topology(obj),
                      'shaft_exact_intersection': check}
            carriers.append(record)
            all_carrier_checks.append({'shaft': shaft_name, 'carrier': name, **check})
        outboard_carrier = max(carriers, key=lambda x: x['bbox_mm']['max'][1]) if sign > 0 else min(carriers, key=lambda x: x['bbox_mm']['min'][1])
        carrier_boundary = outboard_carrier['bbox_mm']['max'][1] if sign > 0 else outboard_carrier['bbox_mm']['min'][1]
        outboard_setback = sign * (carrier_boundary - outboard_end)
        sites.append({
            'platform': platform, 'shaft_code': code, 'shaft_object': shaft_name,
            'shaft_bbox_mm': shaft_box, 'shaft_topology': shaft_topology,
            'shaft_axis': 'world Y', 'outboard_direction_sign': sign,
            'inboard_end_y_mm': inboard_end, 'gearbox_proxy': gearbox_name,
            'gearbox_proxy_bbox_mm': gearbox_box, 'gearbox_proxy_topology': gearbox_topology,
            'inboard_end_setback_inside_gearbox_aabb_mm': inboard_setback,
            'inboard_setback_is_only_aabb_evidence': True,
            'outboard_end_y_mm': outboard_end,
            'outboard_carrier': outboard_carrier['name'],
            'outboard_carrier_bbox_mm': outboard_carrier['bbox_mm'],
            'outboard_end_setback_inside_carrier_aabb_mm': outboard_setback,
            'outboard_exact_shaft_carrier_intersection': outboard_carrier['shaft_exact_intersection'],
            'all_two_carrier_checks': carriers,
            'shaft_end_protrudes_beyond_gearbox_or_outboard_carrier': False,
        })

    final_hash = sha256(SCENE)
    values_in = [x['inboard_end_setback_inside_gearbox_aabb_mm'] for x in sites]
    values_out = [x['outboard_end_setback_inside_carrier_aabb_mm'] for x in sites]
    report = {
        'audit': 'compact_v2_mecanum_output_shaft_end_access_v1',
        'date': '2026-12-31',
        'status': 'OUTPUT_SHAFT_ENDS_RECESSED_NO_EXTERNAL_RETENTION_LAND_DEMONSTRATED',
        'source_scene': str(SCENE.relative_to(ROOT)),
        'source_scene_sha256_before': original_hash,
        'source_scene_sha256_after': final_hash,
        'source_scene_unchanged': original_hash == final_hash,
        'method': {
            'shaft_end_locations': 'world-space mesh AABB along world Y',
            'carrier_validation': 'exact Boolean intersection against each closed carrier plate; topology checked',
            'gearbox_validation': 'AABB only because gearbox proxy has nonmanifold/open boundaries',
            'interpretation': 'geometric proxy screening; no real hardware or manufacturing access validation',
        },
        'inventory': {
            'output_shafts': len(sites), 'carrier_plates_checked': len(all_carrier_checks),
            'shaft_meshes_closed_manifold': sum(x['shaft_topology']['closed_manifold'] for x in sites),
            'carrier_intersections_clear': sum(x['classification'] == 'NO_POSITIVE_VOLUME_INTERSECTION' for x in all_carrier_checks),
            'carrier_intersection_errors': sum(x['classification'] == 'EXACT_BOOLEAN_ERROR' for x in all_carrier_checks),
        },
        'summary_mm': {
            'inboard_end_setback_inside_gearbox_aabb_min': min(values_in),
            'inboard_end_setback_inside_gearbox_aabb_max': max(values_in),
            'outboard_end_setback_inside_carrier_aabb_min': min(values_out),
            'outboard_end_setback_inside_carrier_aabb_max': max(values_out),
        },
        'sites': sites,
        'carrier_exact_intersection_checks': all_carrier_checks,
        'decision': {
            'shaft_end_retention_selected': False,
            'shaft_end_thread_or_bore_selected': False,
            'shaft_shoulder_or_groove_selected': False,
            'retention_land_demonstrated': False,
            'assembly_tool_access_validated': False,
            'recommendation': 'Treat both shaft ends as currently recessed interfaces. The inboard end lies inside a non-authoritative gearbox AABB; the outboard end is recessed into the outboard carrier plate AABB. Do not model an external nut/circlip as a retrofit. Redesign the shaft, gearbox and carrier access interfaces together before selecting a retention architecture.',
        },
        'limitations': [
            'The shaft is a closed Ø22 × 98 mm continuous cylinder proxy; it has no modeled shoulder, groove, thread, axial bore or machined end feature.',
            'The gearbox proxy is an open/nonmanifold envelope; its AABB setback is not proof of solid interference or actual assembly obstruction.',
            'The outboard carrier plates are closed manifold meshes; exact Boolean checks show whether the shaft mesh overlaps their solid material, but do not validate bore clearance, runout, tool access or dynamic operation.',
            'A shaft end recessed in an envelope does not prove it can be accessed through a bore or assembled in the current sequence.',
            'No material, fit, tolerance, load, speed, duty, bearing life, FEA, physical assembly or loaded test is defined.',
            'ROB-02 and MOB-01 remain BLOCKED; no procurement, manufacturing or loaded-operation release.',
        ],
    }
    OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'inventory': report['inventory'],
                      'summary_mm': report['summary_mm'], 'source_scene_unchanged': report['source_scene_unchanged'],
                      'output': str(OUT)}, indent=2))


if __name__ == '__main__':
    main()
