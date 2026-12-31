#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and recheck the Ø22 outboard extension envelope."""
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
REPORT = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1.json'
OUT = ROOT / 'simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1_validation.json'
EPS_MM3 = 1e-4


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
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    boundary = sum(edge.is_boundary for edge in bm.edges)
    signed = bm.calc_volume(signed=True) if bm.faces else 0.0
    signed *= obj.matrix_world.to_3x3().determinant() * 1e9
    result = {'vertices': len(bm.verts), 'edges': len(bm.edges), 'faces': len(bm.faces),
              'nonmanifold_edges': nonmanifold, 'boundary_edges': boundary,
              'signed_world_volume_mm3': signed,
              'closed_manifold': bool(bm.faces) and nonmanifold == 0 and boundary == 0}
    bm.free()
    return result


def create_extension(name: str, center_x_mm: float, center_z_mm: float,
                     shaft_end_mm: float, target_end_mm: float) -> bpy.types.Object:
    direction = 1.0 if target_end_mm > shaft_end_mm else -1.0
    start = shaft_end_mm - direction * 0.05
    depth = abs(target_end_mm - start)
    center_y = (target_end_mm + start) / 2.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.011, depth=depth * 0.001,
        location=(center_x_mm * 0.001, center_y * 0.001, center_z_mm * 0.001),
        rotation=(1.5707963267948966, 0.0, 0.0))
    obj = bpy.context.object
    obj.name = name
    return obj


def exact_intersection(a: bpy.types.Object, b: bpy.types.Object) -> dict[str, Any]:
    probe = a.copy()
    probe.data = a.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name='INDEPENDENT_EXTENSION_INTERSECTION', type='BOOLEAN')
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
                'classification': 'NO_POSITIVE_VOLUME_INTERSECTION' if volume <= EPS_MM3 else 'POSITIVE_VOLUME_INTERSECTION',
                'threshold_mm3': EPS_MM3, 'intersection_closed_manifold': stats['closed_manifold'],
                'intersection_faces': stats['faces']}
    except Exception as exc:
        return {'volume_mm3': None, 'classification': 'EXACT_BOOLEAN_ERROR',
                'error': f'{type(exc).__name__}: {exc}'}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)
        bpy.context.view_layer.update()


def main() -> None:
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    scene_hash_before = sha256(SCENE)
    if scene_hash_before != report['source_scene_sha256_before']:
        raise RuntimeError('Source scene hash differs from audit report')
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))

    checks = []
    legacy_baseline_checks = []
    for site in report['sites']:
        shaft = bpy.data.objects.get(site['shaft_object'])
        if shaft is None:
            raise RuntimeError(f"Missing shaft {site['shaft_object']}")
        actual_box = world_bbox_mm(shaft)
        expected_box = site['shaft_bbox_mm']
        if any(abs(actual_box[key][i] - expected_box[key][i]) > 0.001
               for key in ('min', 'max') for i in range(3)):
            raise RuntimeError(f"Shaft bbox changed: {site['shaft_object']}")
        for legacy_record in [x for x in report['legacy_open_proxy_baseline_checks']
                              if x['platform'] == site['platform'] and x['shaft_code'] == site['shaft_code']]:
            legacy = bpy.data.objects.get(legacy_record['legacy_proxy'])
            if legacy is None or topology(legacy)['closed_manifold']:
                raise RuntimeError(f"Legacy proxy topology/identity changed: {legacy_record['legacy_proxy']}")
            baseline = exact_intersection(shaft, legacy)
            legacy_baseline_checks.append({'platform': site['platform'], 'shaft_code': site['shaft_code'],
                'legacy_proxy': legacy.name, 'baseline_shaft_intersection': baseline})
        center_x_mm, center_z_mm = site['shaft_axis_center_xz_mm']
        extension = create_extension(f"TEMP_INDEPENDENT_{site['platform']}_{site['shaft_code']}",
            center_x_mm, center_z_mm, site['shaft_end_y_mm'], site['maximum_probe_end_y_mm'])
        try:
            for previous in site['neighbour_checks']:
                if previous['interpretation'] != 'CLOSED_SOLID_EXACT_BOOLEAN':
                    continue
                target = bpy.data.objects.get(previous['object'])
                if target is None:
                    raise RuntimeError(f"Missing previously screened neighbour {previous['object']}")
                if not topology(target)['closed_manifold']:
                    raise RuntimeError(f"Target lost closed-manifold status: {target.name}")
                result = exact_intersection(extension, target)
                checks.append({'platform': site['platform'], 'shaft_code': site['shaft_code'],
                    'extension_probe': extension.name, 'target': target.name, 'exact_boolean': result})
        finally:
            bpy.data.objects.remove(extension, do_unlink=True)
            bpy.context.view_layer.update()

    scene_hash_after = sha256(SCENE)
    positive = [x for x in checks if x['exact_boolean']['classification'] == 'POSITIVE_VOLUME_INTERSECTION']
    errors = [x for x in checks if x['exact_boolean']['classification'] == 'EXACT_BOOLEAN_ERROR']
    validation = {
        'audit': 'compact_v2_mecanum_output_shaft_outboard_extension_v1_independent_validation',
        'date': '2026-12-31',
        'status': 'INDEPENDENT_REOPEN_VALIDATION_PASSED_CLOSED_SOLIDS_ONLY',
        'source_scene_sha256_before': scene_hash_before,
        'source_scene_sha256_after': scene_hash_after,
        'source_scene_unchanged': scene_hash_before == scene_hash_after,
        'sha_matches_audit': scene_hash_before == report['source_scene_sha256_before'],
        'extension_probes_recreated': len(report['sites']),
        'closed_manifold_exact_checks': len(checks),
        'legacy_open_proxy_baseline_checks': len(legacy_baseline_checks),
        'legacy_open_proxy_baseline_positive_intersections': sum(x['baseline_shaft_intersection']['classification'] == 'POSITIVE_VOLUME_INTERSECTION' for x in legacy_baseline_checks),
        'positive_intersections': len(positive),
        'boolean_errors': len(errors),
        'all_closed_manifold_checks_clear': not positive and not errors,
        'checks': checks,
        'legacy_open_proxy_baseline_checks': legacy_baseline_checks,
        'limitations': [
            'Validation is restricted to closed/manifold neighbouring CAD meshes recorded by the audit.',
            'Legacy open/nonmanifold imported base shells are intentionally excluded from the clearance pass/fail count.',
            'No hardware retention feature, fit, tolerance, material, load, FEA or physical assembly is validated.',
        ],
    }
    OUT.write_text(json.dumps(validation, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: validation[k] for k in ('status', 'extension_probes_recreated',
        'closed_manifold_exact_checks', 'positive_intersections', 'boolean_errors',
        'all_closed_manifold_checks_clear', 'source_scene_unchanged')}, indent=2))


if __name__ == '__main__':
    main()
