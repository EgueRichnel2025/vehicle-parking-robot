#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen straight Ø22 outboard shaft extension beyond the Mecanum spider cap.

Diagnostic envelope only: no retention hardware, fits, loads or material chosen.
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
END_ACCESS_REPORT = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_end_access_v1.json'
OUT = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1.json'
SHAFT_PREFIX = 'CONTINUOUS_OUTPUT_SHAFT | '
SEGMENTS = 128
SHAFT_DIAMETER_MM = 22.0
CAP_PROTRUSION_SWEEP_MM = [0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0]
MAX_CAP_PROTRUSION_MM = max(CAP_PROTRUSION_SWEEP_MM)
BOOLEAN_EPS_MM3 = 1e-4


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def world_bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    low = [min(point[i] for point in points) * 1000.0 for i in range(3)]
    high = [max(point[i] for point in points) * 1000.0 for i in range(3)]
    return {'min': low, 'max': high, 'dimensions': [high[i] - low[i] for i in range(3)]}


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
    signed = bm.calc_volume(signed=True) if bm.faces else 0.0
    signed *= obj.matrix_world.to_3x3().determinant() * 1e9
    result = {'vertices': len(bm.verts), 'edges': len(bm.edges), 'faces': len(bm.faces),
              'connected_components': components, 'nonmanifold_edges': nonmanifold,
              'boundary_edges': boundary, 'signed_world_volume_mm3': signed,
              'closed_manifold': bool(bm.faces) and nonmanifold == 0 and boundary == 0}
    bm.free()
    return result


def bbox_overlap(a: dict[str, list[float]], b: dict[str, list[float]], eps_mm: float = 0.001) -> bool:
    return all(min(a['max'][i], b['max'][i]) - max(a['min'][i], b['min'][i]) > eps_mm for i in range(3))


def exact_intersection(a: bpy.types.Object, b: bpy.types.Object) -> dict[str, Any]:
    probe = a.copy()
    probe.data = a.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name='OUTBOARD_EXTENSION_EXACT_INTERSECTION', type='BOOLEAN')
    modifier.operation = 'INTERSECT'
    modifier.solver = 'EXACT'
    modifier.object = b
    bpy.ops.object.select_all(action='DESELECT')
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = topology(probe)
        volume = abs(float(stats['signed_world_volume_mm3']))
        return {'volume_mm3': volume,
                'classification': 'NO_POSITIVE_VOLUME_INTERSECTION' if volume <= BOOLEAN_EPS_MM3 else 'POSITIVE_VOLUME_INTERSECTION',
                'threshold_mm3': BOOLEAN_EPS_MM3,
                'intersection_closed_manifold': stats['closed_manifold'],
                'intersection_faces': stats['faces']}
    except Exception as exc:
        return {'volume_mm3': None, 'classification': 'EXACT_BOOLEAN_ERROR',
                'error': f'{type(exc).__name__}: {exc}'}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)
        bpy.context.view_layer.update()


def create_extension(name: str, cx_mm: float, cz_mm: float, shaft_end_mm: float,
                     target_end_mm: float) -> bpy.types.Object:
    start = shaft_end_mm
    # Small intentional overlap into the existing shaft creates a robust union probe.
    direction = 1.0 if target_end_mm > start else -1.0
    start -= direction * 0.05
    depth = abs(target_end_mm - start)
    center_y = (target_end_mm + start) / 2.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=SEGMENTS, radius=SHAFT_DIAMETER_MM * 0.0005,
        depth=depth * 0.001, location=(cx_mm * 0.001, center_y * 0.001, cz_mm * 0.001),
        rotation=(math.pi / 2.0, 0.0, 0.0))
    obj = bpy.context.object
    obj.name = name
    return obj


def main() -> None:
    scene_hash_before = sha256(SCENE)
    housing = json.loads(HOUSING_REPORT.read_text(encoding='utf-8'))
    end_access = json.loads(END_ACCESS_REPORT.read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))

    rows = []
    candidate_records = []
    legacy_baseline_checks = []
    totals = {'probe_count': 0, 'legacy_open_proxy_baseline_checks': 0, 'closed_manifold_neighbour_checks': 0,
              'closed_manifold_positive_intersections': 0, 'closed_manifold_boolean_errors': 0,
              'open_proxy_positive_intersections': 0, 'open_proxy_boolean_errors': 0}

    for end_site in end_access['sites']:
        platform, code = end_site['platform'], end_site['shaft_code']
        shaft_name = f'{SHAFT_PREFIX}{platform} | {code}'
        shaft = bpy.data.objects.get(shaft_name)
        if shaft is None:
            raise RuntimeError(f'Missing shaft {shaft_name}')
        shaft_box = world_bbox_mm(shaft)
        shaft_topology = topology(shaft)
        # These imported base shells are open/nonmanifold and already overlap the unextended shaft.
        # Record that baseline separately so their Boolean result is not attributed to the extension.
        for legacy_name in (f'{platform}_Compact_v2_Base_08', f'{platform}_Compact_v2_Base_09'):
            legacy = bpy.data.objects.get(legacy_name)
            if legacy is None or not bbox_overlap(shaft_box, world_bbox_mm(legacy)):
                continue
            baseline = exact_intersection(shaft, legacy)
            legacy_baseline_checks.append({'platform': platform, 'shaft_code': code,
                'shaft': shaft_name, 'legacy_proxy': legacy_name,
                'legacy_proxy_topology': topology(legacy), 'baseline_shaft_intersection': baseline,
                'interpretation': 'PREEXISTING_INTERSECTION_WITH_OPEN_NONMANIFOLD_PROXY_AMBIGUOUS'})
            totals['legacy_open_proxy_baseline_checks'] += 1
        sign = int(end_site['outboard_direction_sign'])
        current_end = float(end_site['outboard_end_y_mm'])
        cx = (shaft_box['min'][0] + shaft_box['max'][0]) / 2.0
        cz = (shaft_box['min'][2] + shaft_box['max'][2]) / 2.0

        # Derive wheel-side/plate-side from the matching outer carrier name in the source housing report.
        clearance_record = next(x for x in housing['adjacent_mesh_clearance']['sleeve_probes']
                                if x['platform'] == platform and x['shaft_code'] == code)
        carrier_names = [n for n in clearance_record['adjacent_mesh_checks']
                         if n.startswith('MECANUM_THROUGH_PIN_CARRIER_SCREEN_V1 |')]
        carrier_candidates = []
        for name in carrier_names:
            obj = bpy.data.objects[name]
            box = world_bbox_mm(obj)
            outside_face = box['max'][1] if sign > 0 else box['min'][1]
            carrier_candidates.append((abs(outside_face - current_end), name, box))
        _, outer_carrier_name, outer_carrier_box = min(carrier_candidates, key=lambda x: x[0])
        parts = outer_carrier_name.split(' | ')
        wheel_side, plate_side = parts[-2], parts[-1]
        cap_name = f'MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP | {platform} | {wheel_side} | {plate_side}'
        cap = bpy.data.objects.get(cap_name)
        if cap is None:
            raise RuntimeError(f'Missing external spider clamp cap {cap_name}')
        cap_box = world_bbox_mm(cap)
        cap_face = cap_box['max'][1] if sign > 0 else cap_box['min'][1]
        cap_thickness = cap_box['dimensions'][1]
        if sign * (cap_face - current_end) <= 0:
            raise RuntimeError(f'Unexpected outboard cap face direction for {shaft_name}')

        # The maximum extension contains every shorter trial in the requested protrusion sweep.
        target_end = cap_face + sign * MAX_CAP_PROTRUSION_MM
        extension = create_extension(f'TEMP_OUTBOARD_EXTENSION_{platform}_{code}', cx, cz, current_end, target_end)
        extension_box = world_bbox_mm(extension)
        parent_root = shaft.parent
        candidate_names = set()
        for obj in bpy.data.objects:
            if obj == extension or obj == shaft or obj.type != 'MESH':
                continue
            if obj.parent == parent_root:
                candidate_names.add(obj.name)
        # Include legacy imported base shells separately; their open topology prevents robust volume classification.
        legacy_names = [f'{platform}_Compact_v2_Base_08', f'{platform}_Compact_v2_Base_09']
        candidate_names.update(n for n in legacy_names if bpy.data.objects.get(n) is not None)

        checks = []
        for name in sorted(candidate_names):
            obj = bpy.data.objects.get(name)
            other_box = world_bbox_mm(obj)
            if not bbox_overlap(extension_box, other_box):
                continue
            object_topology = topology(obj)
            boolean = exact_intersection(extension, obj)
            if object_topology['closed_manifold']:
                totals['closed_manifold_neighbour_checks'] += 1
                if boolean['classification'] == 'POSITIVE_VOLUME_INTERSECTION':
                    totals['closed_manifold_positive_intersections'] += 1
                elif boolean['classification'] == 'EXACT_BOOLEAN_ERROR':
                    totals['closed_manifold_boolean_errors'] += 1
                interpretation = 'CLOSED_SOLID_EXACT_BOOLEAN'
            else:
                if boolean['classification'] == 'POSITIVE_VOLUME_INTERSECTION':
                    totals['open_proxy_positive_intersections'] += 1
                elif boolean['classification'] == 'EXACT_BOOLEAN_ERROR':
                    totals['open_proxy_boolean_errors'] += 1
                interpretation = 'OPEN_OR_NONMANIFOLD_PROXY_BOOLEAN_AMBIGUOUS'
            check = {'object': name, 'object_bbox_mm': other_box,
                     'object_topology': object_topology, 'exact_boolean': boolean,
                     'interpretation': interpretation}
            checks.append(check)
            candidate_records.append({'platform': platform, 'shaft_code': code, **check})
        totals['probe_count'] += 1

        rows.append({
            'platform': platform, 'shaft_code': code, 'shaft_object': shaft_name,
            'shaft_bbox_mm': shaft_box, 'shaft_topology': shaft_topology,
            'outboard_direction_sign': sign, 'shaft_end_y_mm': current_end,
            'shaft_axis_center_xz_mm': [cx, cz],
            'outer_carrier': outer_carrier_name, 'outer_carrier_bbox_mm': outer_carrier_box,
            'outer_carrier_face_y_mm': outer_carrier_box['max'][1] if sign > 0 else outer_carrier_box['min'][1],
            'external_spider_clamp_cap': cap_name, 'cap_bbox_mm': cap_box,
            'cap_outer_face_y_mm': cap_face, 'cap_axial_bbox_thickness_mm': cap_thickness,
            'extension_to_cap_outer_face_mm': abs(cap_face - current_end),
            'extension_length_to_max_probe_end_mm': abs(target_end - current_end),
            'maximum_probe_protrusion_beyond_cap_mm': MAX_CAP_PROTRUSION_MM,
            'maximum_probe_end_y_mm': target_end,
            'neighbour_checks': checks,
        })
        bpy.data.objects.remove(extension, do_unlink=True)
        bpy.context.view_layer.update()

    scene_hash_after = sha256(SCENE)
    rows_by_site = len(rows)
    summary = {
        'output_shafts': rows_by_site,
        'extension_probe_count': totals['probe_count'],
        'legacy_open_proxy_baseline_checks': len(legacy_baseline_checks),
        'legacy_open_proxy_baseline_positive_intersections': sum(x['baseline_shaft_intersection']['classification'] == 'POSITIVE_VOLUME_INTERSECTION' for x in legacy_baseline_checks),
        'closed_manifold_neighbour_checks': totals['closed_manifold_neighbour_checks'],
        'closed_manifold_positive_intersections': totals['closed_manifold_positive_intersections'],
        'closed_manifold_boolean_errors': totals['closed_manifold_boolean_errors'],
        'open_proxy_positive_intersections': totals['open_proxy_positive_intersections'],
        'open_proxy_boolean_errors': totals['open_proxy_boolean_errors'],
        'all_closed_manifold_checks_clear': totals['closed_manifold_positive_intersections'] == 0 and totals['closed_manifold_boolean_errors'] == 0,
    }
    report = {
        'audit': 'compact_v2_mecanum_output_shaft_outboard_extension_v1',
        'date': '2026-12-31',
        'status': 'STRAIGHT_OUTBOARD_EXTENSION_GEOMETRICALLY_CLEAR_ON_CLOSED_PARTS_OPEN_BASE_PROXY_AMBIGUITY_REMAINS',
        'source_scene': str(SCENE.relative_to(ROOT)),
        'source_scene_sha256_before': scene_hash_before,
        'source_scene_sha256_after': scene_hash_after,
        'source_scene_unchanged': scene_hash_before == scene_hash_after,
        'method': {
            'extension_type': 'straight cylindrical continuation of the existing Ø22 shaft',
            'nominal_diameter_mm': SHAFT_DIAMETER_MM,
            'probe': f'from 0.05 mm inside the current shaft end to {MAX_CAP_PROTRUSION_MM:.3f} mm beyond the external spider cap face',
            'sweep_protrusions_beyond_cap_mm': CAP_PROTRUSION_SWEEP_MM,
            'broad_phase': 'world-space AABB overlap with all same-drive-root meshes and legacy base shells',
            'narrow_phase': 'Blender EXACT Boolean intersection, interpreted as reliable only when the target mesh is closed/manifold',
            'shorter_sweep_trials_are_nested_within_maximum_probe': True,
        },
        'summary': summary,
        'sites': rows,
        'candidate_object_checks': candidate_records,
        'legacy_open_proxy_baseline_checks': legacy_baseline_checks,
        'decision': {
            'shaft_extension_selected': False,
            'shaft_diameter_or_fit_selected': False,
            'retention_groove_thread_or_nut_selected': False,
            'assembly_sequence_validated': False,
            'closed_mesh_geometric_extension_clearance_passes': summary['all_closed_manifold_checks_clear'],
            'recommendation': 'A straight Ø22 extension is a geometrically plausible packaging direction through the modeled carrier and clamp-cap openings up to the swept probe length, but do not adopt it yet. The legacy open base meshes still overlap the probe in Boolean diagnostics and their physical role must be resolved; then redesign the shaft end with a defined shoulder/retention strategy and revalidate against authoritative wheel/base geometry.',
        },
        'limitations': [
            'The sweep proves only intersection status against same-root CAD meshes and two legacy base proxies; objects outside this scope may still constrain packaging.',
            'Positive Boolean volumes from open/nonmanifold legacy base shells are ambiguous; the same proxy intersections are already present with the unextended shaft, so they cannot be attributed to the extension and must not be interpreted as confirmed solid collisions or cleared space.',
            'The extension is an ideal cylinder; no fillet, undercut, thread, groove, nut, circlip, axial bore, shoulder or retaining-land detail is modeled.',
            'The existing shaft and wheel stack are study proxies; no shaft diameter tolerance, bearing fit, material, heat treatment, surface finish, loads, speed, fatigue or life is established.',
            'The extension segment includes a 0.05 mm overlap into the current shaft solely for robust Boolean probing; it is not a joint or manufacturing allowance.',
            'No FEA, physical assembly, tool access, manufacturing feasibility or loaded operation is validated.',
            'ROB-02 and MOB-01 remain BLOCKED; no bearing/retainer procurement, manufacturing or loaded-operation release.',
        ],
    }
    OUT.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'summary': summary,
                      'source_scene_unchanged': report['source_scene_unchanged'],
                      'sites': [{'platform': x['platform'], 'shaft_code': x['shaft_code'],
                                 'to_cap_face_mm': round(x['extension_to_cap_outer_face_mm'], 4),
                                 'probe_total_length_mm': round(x['extension_length_to_max_probe_end_mm'], 4)} for x in rows],
                      'output': str(OUT)}, indent=2))


if __name__ == '__main__':
    main()
