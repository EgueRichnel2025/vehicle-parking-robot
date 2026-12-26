#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Load-sharing sensitivity to independent tongue section-size variation on the sharp V1 flare."""
from __future__ import annotations
import csv
import itertools
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
CAD_REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.csv'
ROOT_PLANE_Z_MM = 8.0
LOAD_CENTROID_Z_MM = 9.225
POISSON_RATIO = 0.30
SHEAR_CORRECTION = 5.0 / 6.0
INTEGRATION_STEPS = 200
GEOMETRY_SCALE_LEVELS = (0.95, 1.0, 1.05)


def section(z, z0, z1, root_dims, body_dims):
    if z <= z1:
        f = min(1.0, max(0.0, (z - z0) / (z1 - z0)))
        wx = root_dims[0] + f * (body_dims[0] - root_dims[0])
        wy = root_dims[1] + f * (body_dims[1] - root_dims[1])
    else:
        wx, wy = body_dims
    area = wx * wy
    ixx = wx * wy**3 / 12.0
    iyy = wy * wx**3 / 12.0
    return {
        'width_x_mm': wx, 'width_y_mm': wy, 'area_mm2': area,
        'Ixx_mm4': ixx, 'Iyy_mm4': iyy,
        'Sx_mm3': ixx / (wy / 2.0), 'Sy_mm3': iyy / (wx / 2.0),
    }


def beam_stiffness(root_dims, body_dims, z0, z1):
    g_over_e = 1.0 / (2.0 * (1.0 + POISSON_RATIO))
    z_start = ROOT_PLANE_Z_MM
    z_end = min(z1, LOAD_CENTROID_Z_MM)
    dz = (z_end - z_start) / INTEGRATION_STEPS
    c_axial = c_shear = c_bend_x = c_bend_y = 0.0
    for i in range(INTEGRATION_STEPS):
        z = z_start + (i + 0.5) * dz
        s = section(z, z0, z1, root_dims, body_dims)
        lever = LOAD_CENTROID_Z_MM - z
        c_axial += dz / s['area_mm2']
        c_shear += dz / (SHEAR_CORRECTION * g_over_e * s['area_mm2'])
        c_bend_x += dz * lever**2 / s['Iyy_mm4']
        c_bend_y += dz * lever**2 / s['Ixx_mm4']
    if LOAD_CENTROID_Z_MM > z1:
        body = section(z1 + 1e-9, z0, z1, root_dims, body_dims)
        length = LOAD_CENTROID_Z_MM - z1
        c_axial += length / body['area_mm2']
        c_shear += length / (SHEAR_CORRECTION * g_over_e * body['area_mm2'])
        c_bend_x += (length**3 / 3.0) / body['Iyy_mm4']
        c_bend_y += (length**3 / 3.0) / body['Ixx_mm4']
    return np.array([1.0 / (c_bend_x + c_shear),
                     1.0 / (c_bend_y + c_shear),
                     1.0 / c_axial], dtype=float)


def skew(r):
    x, y, z = (float(v) for v in r)
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]], dtype=float)


def solve_group(group, scales, root_dims, body_dims, z0, z1):
    centre = np.asarray(group['new_reference_point_tongue_centroid_mm'], dtype=float)
    supports = []
    global_k = np.zeros((6, 6), dtype=float)
    for tongue, scale in zip(group['tongues'], scales):
        point = np.array([tongue['x_mm'], tongue['y_mm'], tongue['z_mm']], dtype=float)
        b = np.column_stack((np.eye(3), -skew(point - centre)))
        k = beam_stiffness((root_dims[0] * scale, root_dims[1] * scale),
                           (body_dims[0] * scale, body_dims[1] * scale), z0, z1)
        global_k += b.T @ np.diag(k) @ b
        supports.append((tongue, point, b, k, scale))
    wrench = np.concatenate((np.asarray(group['resultant_force_n'], dtype=float),
                             np.asarray(group['moment_at_tongue_centroid_nmm'], dtype=float)))
    q = np.linalg.solve(global_k, wrench)
    total_force = np.zeros(3)
    total_moment = np.zeros(3)
    reactions = []
    lever = LOAD_CENTROID_Z_MM - ROOT_PLANE_Z_MM
    for tongue, point, b, k, scale in supports:
        force = np.diag(k) @ (b @ q)
        total_force += force
        total_moment += np.cross(point - centre, force)
        root = section(ROOT_PLANE_Z_MM, z0, z1,
                       (root_dims[0] * scale, root_dims[1] * scale),
                       (body_dims[0] * scale, body_dims[1] * scale))
        fx, fy, fz = force
        demand = abs(fz) / root['area_mm2'] + abs(fy * lever) / root['Sx_mm3'] + abs(fx * lever) / root['Sy_mm3']
        reactions.append({
            'tongue_id': int(tongue['tongue_id']),
            'geometry_scale': float(scale),
            'reaction_force_n': [float(v) for v in force],
            'reaction_resultant_n': float(np.linalg.norm(force)),
            'root_normal_stress_proxy_mpa': float(demand),
        })
    target_f = np.asarray(group['resultant_force_n'], dtype=float)
    target_m = np.asarray(group['moment_at_tongue_centroid_nmm'], dtype=float)
    worst = max(reactions, key=lambda row: row['root_normal_stress_proxy_mpa'])
    return {
        'reactions': reactions,
        'max_reaction_n': max(row['reaction_resultant_n'] for row in reactions),
        'max_root_normal_stress_proxy_mpa': worst['root_normal_stress_proxy_mpa'],
        'worst_tongue_id': worst['tongue_id'],
        'force_residual_n': float(np.linalg.norm(total_force - target_f)),
        'moment_residual_nmm': float(np.linalg.norm(total_moment - target_m)),
    }


def main():
    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    cad = json.loads(CAD_REPORT.read_text(encoding='utf-8'))
    flare_list = cad.get('root_flare_inventory') or cad.get('flare_inventory') or []
    flare = flare_list[0] if flare_list else {}
    z0, z1 = (float(v) for v in (flare.get('z_bounds_mm') or [7.95, 8.55]))
    root_dims = tuple(float(v) for v in (flare.get('root_footprint_mm') or [5.0, 3.0]))
    body_dims = tuple(float(v) for v in (flare.get('body_footprint_mm') or [4.0, 2.0]))
    patterns = list(itertools.product(GEOMETRY_SCALE_LEVELS, repeat=4))
    patterns_by_ratio = {'1.000000': [], '1.050000': [], '1.052632': [], '1.105263': []}
    rows = []
    max_force_residual = max_moment_residual = source_reaction_delta = 0.0
    for group_index, group in enumerate(source['groups']):
        baseline = solve_group(group, (1.0, 1.0, 1.0, 1.0), root_dims, body_dims, z0, z1)
        for scales in patterns:
            result = solve_group(group, scales, root_dims, body_dims, z0, z1)
            ratio = max(scales) / min(scales)
            ratio_key = f'{ratio:.6f}'
            patterns_by_ratio.setdefault(ratio_key, []).append(result['max_root_normal_stress_proxy_mpa'])
            source_case = group['source_case']
            rows.append({
                'source_group_index': group_index,
                'side': group['side'],
                'rope_tension_per_strand_n': source_case['rope_tension_per_strand_n'],
                'block_reaction_factor': source_case['block_reaction_factor'],
                'load_imbalance_fraction': source_case['load_imbalance_fraction'],
                'imbalance_direction': source_case['imbalance_direction'],
                'tongue1_geometry_scale': scales[0],
                'tongue2_geometry_scale': scales[1],
                'tongue3_geometry_scale': scales[2],
                'tongue4_geometry_scale': scales[3],
                'max_to_min_geometry_scale_ratio': ratio,
                'max_reaction_n': result['max_reaction_n'],
                'max_root_normal_stress_proxy_mpa': result['max_root_normal_stress_proxy_mpa'],
                'equal_geometry_baseline_stress_proxy_mpa': baseline['max_root_normal_stress_proxy_mpa'],
                'stress_amplification_vs_equal_geometry': result['max_root_normal_stress_proxy_mpa'] / max(baseline['max_root_normal_stress_proxy_mpa'], 1e-12),
                'force_residual_n': result['force_residual_n'],
                'moment_residual_nmm': result['moment_residual_nmm'],
                'worst_tongue_id': result['worst_tongue_id'],
                'tongue_reactions': result['reactions'],
            })
            max_force_residual = max(max_force_residual, result['force_residual_n'])
            max_moment_residual = max(max_moment_residual, result['moment_residual_nmm'])
        # Recompute equal geometry a second time, and compare against direct source equilibrium reactions.
        source_reactions = {int(t['tongue_id']): t for t in group['tongues']}
        for reaction in baseline['reactions']:
            for key, value in zip(('force_x_n', 'force_y_n', 'force_z_n'), reaction['reaction_force_n']):
                source_reaction_delta = max(source_reaction_delta, abs(value - source_reactions[reaction['tongue_id']][key]))

    ratio_summary = {}
    for ratio, values in patterns_by_ratio.items():
        if not values:
            continue
        ratio_rows = [row for row in rows if f'{row["max_to_min_geometry_scale_ratio"]:.6f}' == ratio]
        worst = max(ratio_rows, key=lambda row: row['max_root_normal_stress_proxy_mpa'])
        ratio_summary[ratio] = {
            'configuration_rows': len(ratio_rows),
            'max_root_normal_stress_proxy_mpa': max(values),
            'maximum_amplification_vs_equal_geometry': max(row['stress_amplification_vs_equal_geometry'] for row in ratio_rows),
            'mean_amplification_vs_equal_geometry': sum(row['stress_amplification_vs_equal_geometry'] for row in ratio_rows) / len(ratio_rows),
            'worst_case': {k: v for k, v in worst.items() if k != 'tongue_reactions'},
        }
    worst = max(rows, key=lambda row: row['max_root_normal_stress_proxy_mpa'])
    worst_ratio = max(rows, key=lambda row: row['stress_amplification_vs_equal_geometry'])
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1',
        'status': 'GEOMETRY_DERIVED_TAPERED_FLARE_TONGUE_SIZE_VARIATION_SENSITIVITY_ONLY',
        'sources': {
            'v3_group_reaction_report': str(SOURCE.relative_to(ROOT)),
            'verified_sharp_flare_CAD_report': str(CAD_REPORT.relative_to(ROOT)),
        },
        'geometry': {
            'root_footprint_mm': list(root_dims),
            'body_footprint_mm': list(body_dims),
            'flare_z_bounds_mm': [z0, z1],
            'geometry_scale_levels': list(GEOMETRY_SCALE_LEVELS),
            'root_section_at_cheek_surface': section(ROOT_PLANE_Z_MM, z0, z1, root_dims, body_dims),
        },
        'model': {
            'per_tongue_stiffness': 'Each of four tongue stiffness matrices is recomputed from its own geometry scale using axial, bending and transverse shear compliance through the tapered section.',
            'reference_interpretation': 'The equal-geometry baseline is this beam model with all tongue scales set to 1.0; it is not expected to reproduce the older V3 equal-isotropic point-support reaction split.',
            'scale_application': 'Each tongue uses one independent isotropic geometric scale factor applied to root and body X/Y dimensions; flare and tongue lengths are unchanged.',
            'stiffness_levels': list(GEOMETRY_SCALE_LEVELS),
            'patterns_per_group': len(patterns),
            'source_wrenches': 'Existing V3 source wrenches retained unchanged.',
            'engagement': 'All four tongues assumed simultaneously engaged.',
            'stress_proxy': 'Per-tongue nominal rectangular root section at Z=8 mm, using its own scaled dimensions.',
            'poisson_ratio_assumption': POISSON_RATIO,
            'shear_correction_assumption': SHEAR_CORRECTION,
        },
        'sweeps': {
            'source_group_count': len(source['groups']),
            'geometry_patterns_per_group': len(patterns),
            'total_rows': len(rows),
            'configuration_counts_by_max_min_scale_ratio': {key: len(value) for key, value in patterns_by_ratio.items()},
        },
        'summary_by_geometry_scale_ratio': ratio_summary,
        'summary': {
            'max_root_normal_stress_proxy_mpa': worst['max_root_normal_stress_proxy_mpa'],
            'max_reaction_n': max(row['max_reaction_n'] for row in rows),
            'max_stress_amplification_vs_equal_geometry': max(row['stress_amplification_vs_equal_geometry'] for row in rows),
            'max_force_equilibrium_residual_n': max_force_residual,
            'max_moment_equilibrium_residual_nmm': max_moment_residual,
            'max_delta_vs_original_v3_equal_isotropic_reactions_n': source_reaction_delta,
            'case_count_over_1p1_amplification': sum(row['stress_amplification_vs_equal_geometry'] > 1.1 for row in rows),
            'case_count_over_1p2_amplification': sum(row['stress_amplification_vs_equal_geometry'] > 1.2 for row in rows),
        },
        'worst_case': {k: v for k, v in worst.items() if k != 'tongue_reactions'},
        'maximum_amplification_case': {k: v for k, v in worst_ratio.items() if k != 'tongue_reactions'},
        'authorizations': {
            'manufacturing_tolerances_selected': False,
            'actual_tongue_sizes_measured': False,
            'unilateral_contact_and_clearance_takeup_verified': False,
            'material_allowable_selected': False,
            'FEA_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'Geometry scale levels 0.95/1.0/1.05 are illustrative sensitivity values, not selected drawing tolerances.',
            'Each tongue scales root/body width and thickness together; independent X/Y manufacturing deviations and angular errors are not represented.',
            'All four tongues are assumed simultaneously engaged; real mortise contact is unilateral, anisotropic and clearance-dependent.',
            'Poisson ratio 0.30 and shear correction 5/6 are assumptions; no material E or allowable is selected.',
            'The source V3 load wrench is held fixed; altered geometry is not coupled back to the winch, rope or vehicle dynamics.',
            'The geometry-derived anisotropic beam model is a different compliance model from the original V3 equal-isotropic point-support model; their individual tongue reactions are not expected to match.',
            'The stress output is a nominal section proxy, not FEA, notch stress or fatigue life.',
        ],
        'outputs': {'report': str(REPORT.relative_to(ROOT)), 'csv': str(CSV.relative_to(ROOT))},
        'rows': rows,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    with CSV.open('w', newline='', encoding='utf-8') as f:
        fields = [k for k in rows[0] if k != 'tongue_reactions']
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows([{k: v for k, v in row.items() if k in fields} for row in rows])
    print(json.dumps({
        'status': result['status'],
        'sweeps': result['sweeps'],
        'summary': result['summary'],
        'ratio_summary': ratio_summary,
        'worst_case': result['worst_case'],
        'maximum_amplification_case': result['maximum_amplification_case'],
        'outputs': result['outputs'],
    }, indent=2))


if __name__ == '__main__':
    main()
