#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Nominal cantilever-root section-demand screen for V3 cheek/cap tongues."""
from __future__ import annotations
import csv
import itertools
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.csv'
SAFETY_FACTORS = (1.5, 2.0, 3.0)
ROOT_PLANE_ABS_Z_MM = 8.0
TONGUE_WIDTH_X_MM = 4.0
TONGUE_WIDTH_Y_MM = 2.0


def wrench_matrix(points: list[list[float]], centre: list[float]) -> np.ndarray:
    columns = []
    c = np.asarray(centre, dtype=float)
    for point in points:
        r = np.asarray(point, dtype=float) - c
        for direction in np.eye(3):
            columns.append(np.concatenate((direction, np.cross(r, direction))))
    return np.column_stack(columns)


def root_section_demand(force: np.ndarray, z_centre: float) -> dict:
    fx, fy, fz = (float(v) for v in force)
    lever = abs(z_centre) - ROOT_PLANE_ABS_Z_MM
    area = TONGUE_WIDTH_X_MM * TONGUE_WIDTH_Y_MM
    sx = TONGUE_WIDTH_X_MM * TONGUE_WIDTH_Y_MM**2 / 6.0
    sy = TONGUE_WIDTH_Y_MM * TONGUE_WIDTH_X_MM**2 / 6.0
    axial = abs(fz) / area
    moment_x = fy * lever
    moment_y = -fx * lever
    bending_x = abs(moment_x) / sx
    bending_y = abs(moment_y) / sy
    normal = axial + bending_x + bending_y
    transverse_average_shear = float(np.hypot(fx, fy)) / area
    return {
        'root_to_load_centroid_lever_mm': lever,
        'root_area_mm2': area,
        'section_modulus_x_mm3': sx,
        'section_modulus_y_mm3': sy,
        'axial_normal_demand_mpa': axial,
        'bending_normal_demand_about_x_mpa': bending_x,
        'bending_normal_demand_about_y_mpa': bending_y,
        'conservative_corner_normal_stress_proxy_mpa': normal,
        'average_transverse_shear_proxy_mpa': transverse_average_shear,
        'required_normal_strength_by_screening_factor_mpa': {
            str(sf): normal * sf for sf in SAFETY_FACTORS
        },
    }


def solve_subset(group: dict, active_ids: tuple[int, ...]) -> dict:
    tongue_map = {int(t['tongue_id']): t for t in group['tongues']}
    active = [tongue_map[i] for i in active_ids]
    centre = [float(x) for x in group['new_reference_point_tongue_centroid_mm']]
    points = [[float(t['x_mm']), float(t['y_mm']), float(t['z_mm'])] for t in active]
    matrix = wrench_matrix(points, centre)
    force = np.asarray(group['resultant_force_n'], dtype=float)
    moment = np.asarray(group['moment_at_tongue_centroid_nmm'], dtype=float)
    target = np.concatenate((force, moment))
    solution, _, rank, singular = np.linalg.lstsq(matrix, target, rcond=None)
    residual = matrix @ solution - target
    force_error = float(np.linalg.norm(residual[:3]))
    moment_error = float(np.linalg.norm(residual[3:]))
    relative = max(force_error / max(float(np.linalg.norm(force)), 1.0),
                   moment_error / max(float(np.linalg.norm(moment)), 1.0))
    reactions = []
    for index, tongue in enumerate(active):
        reaction = solution[index * 3:index * 3 + 3]
        demand = root_section_demand(reaction, float(tongue['z_mm']))
        reactions.append({
            'tongue_id': int(tongue['tongue_id']),
            'x_mm': float(tongue['x_mm']),
            'y_mm': float(tongue['y_mm']),
            'z_mm': float(tongue['z_mm']),
            'reaction_force_n': [float(v) for v in reaction],
            'reaction_resultant_n': float(np.linalg.norm(reaction)),
            **demand,
        })
    compatible = relative < 1e-8
    worst = max(reactions, key=lambda item: item['conservative_corner_normal_stress_proxy_mpa'])
    return {
        'active_tongue_ids': list(active_ids),
        'active_count': len(active_ids),
        'equilibrium_rank': int(rank),
        'force_residual_n': force_error,
        'moment_residual_nmm': moment_error,
        'relative_wrench_residual': relative,
        'wrench_compatible': compatible,
        'max_active_reaction_n': max(item['reaction_resultant_n'] for item in reactions),
        'max_root_normal_stress_proxy_mpa': worst['conservative_corner_normal_stress_proxy_mpa'],
        'max_root_average_transverse_shear_proxy_mpa': max(item['average_transverse_shear_proxy_mpa'] for item in reactions),
        'worst_tongue_root_result': worst,
    }


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    subsets = [subset for count in range(1, 5) for subset in itertools.combinations((1, 2, 3, 4), count)]
    rows = []
    detailed: list[dict] = []
    by_count: dict[str, dict] = {}
    for group in source['groups']:
        for subset in subsets:
            result = solve_subset(group, subset)
            source_case = group['source_case']
            row = {
                'rope_tension_per_strand_n': source_case['rope_tension_per_strand_n'],
                'block_reaction_factor': source_case['block_reaction_factor'],
                'load_imbalance_fraction': source_case['load_imbalance_fraction'],
                'imbalance_direction': source_case['imbalance_direction'],
                'side': group['side'],
                'active_tongue_ids': '-'.join(str(x) for x in subset),
                'active_count': result['active_count'],
                'equilibrium_rank': result['equilibrium_rank'],
                'wrench_compatible': result['wrench_compatible'],
                'force_residual_n': result['force_residual_n'],
                'moment_residual_nmm': result['moment_residual_nmm'],
                'max_active_reaction_n': result['max_active_reaction_n'],
                'max_root_normal_stress_proxy_mpa': result['max_root_normal_stress_proxy_mpa'],
                'max_root_average_transverse_shear_proxy_mpa': result['max_root_average_transverse_shear_proxy_mpa'],
                'worst_tongue_id': result['worst_tongue_root_result']['tongue_id'],
            }
            rows.append(row)
            detailed.append({**row, 'worst_tongue_root_result': result['worst_tongue_root_result']})

    for count in range(1, 5):
        subset_rows = [r for r in rows if r['active_count'] == count]
        compatible_rows = [r for r in subset_rows if r['wrench_compatible']]
        by_count[str(count)] = {
            'case_rows': len(subset_rows),
            'compatible_rows': len(compatible_rows),
            'rank_set': sorted({int(r['equilibrium_rank']) for r in subset_rows}),
            'max_root_normal_stress_proxy_mpa': max((r['max_root_normal_stress_proxy_mpa'] for r in compatible_rows), default=None),
            'max_root_average_transverse_shear_proxy_mpa': max((r['max_root_average_transverse_shear_proxy_mpa'] for r in compatible_rows), default=None),
            'max_active_reaction_n': max((r['max_active_reaction_n'] for r in compatible_rows), default=None),
        }

    compatible = [r for r in detailed if r['wrench_compatible']]
    partial = [r for r in compatible if r['active_count'] < 4]
    full = [r for r in compatible if r['active_count'] == 4]
    worst_all = max(compatible, key=lambda r: r['max_root_normal_stress_proxy_mpa'])
    worst_partial = max(partial, key=lambda r: r['max_root_normal_stress_proxy_mpa'])
    worst_full = max(full, key=lambda r: r['max_root_normal_stress_proxy_mpa'])

    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_v3_tongue_root_section_demand_v1',
        'status': 'V3_TONGUE_ROOT_NOMINAL_SECTION_DEMAND_SENSITIVITY_ONLY',
        'source_group_report': str(SOURCE.relative_to(ROOT)),
        'geometry': {
            'tongue_root_section_proxy_mm': [TONGUE_WIDTH_X_MM, TONGUE_WIDTH_Y_MM],
            'root_area_mm2': TONGUE_WIDTH_X_MM * TONGUE_WIDTH_Y_MM,
            'root_plane_abs_z_mm': ROOT_PLANE_ABS_Z_MM,
            'load_centroid_abs_z_mm': 9.225,
            'cantilever_lever_mm': 9.225 - ROOT_PLANE_ABS_Z_MM,
            'section_modulus_x_mm3': TONGUE_WIDTH_X_MM * TONGUE_WIDTH_Y_MM**2 / 6.0,
            'section_modulus_y_mm3': TONGUE_WIDTH_Y_MM * TONGUE_WIDTH_X_MM**2 / 6.0,
        },
        'model': {
            'root_load_path': 'Each tongue reaction is treated as a point force at its centroid, transferred to a rectangular 4 × 2 mm root section at the cheek top/bottom plane.',
            'normal_stress_proxy': 'Absolute axial stress plus absolute bending stresses from Fx and Fy at the extreme section corner.',
            'shear_proxy': 'Average transverse shear resultant sqrt(Fx² + Fy²) / root area; not maximum beam shear.',
            'contact_source': 'Same idealized equal-isotropic-stiffness point-support reactions and all 15 active subsets used by the V3 group/contact screens.',
            'screening_factors': list(SAFETY_FACTORS),
        },
        'sweeps': {
            'source_group_count': len(source['groups']),
            'subsets_per_group': len(subsets),
            'rows': len(rows),
            'compatible_rows': len(compatible),
            'partial_contact_compatible_rows': len(partial),
            'full_contact_compatible_rows': len(full),
        },
        'summary_by_active_count': by_count,
        'worst_compatible_root_section_case': worst_all,
        'worst_partial_contact_root_section_case': worst_partial,
        'worst_full_contact_root_section_case': worst_full,
        'rows': rows,
        'case_count': len(rows),
        'authorizations': {
            'root_section_is_physical_and_verified': False,
            'actual_material_and_allowables_selected': False,
            'stress_concentration_or_fillet_effects_verified': False,
            'nonlinear_contact_or_fea_verified': False,
            'fatigue_life_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'The 4 × 2 mm root section is the nominal tongue footprint, not a measured or qualified effective section.',
            'The force set is inherited from idealized equal-isotropic-stiffness point supports; actual unilateral contact, clearance take-up and stiffness variation are not solved.',
            'The normal stress envelope adds absolute axial and bending contributions at a rectangular extreme corner; it is not an FEA result or a local notch stress.',
            'Root fillets, machining marks, welds, grain direction, plasticity, contact pressure redistribution and fatigue are omitted.',
            'No material strength or allowable has been selected; back-calculated strength values are screening demands only.',
            'The model does not resolve the inboard cheek-to-beam ligament load path or prove actual effective section continuity.',
        ],
        'outputs': {
            'report': str(REPORT.relative_to(ROOT)),
            'csv': str(CSV.relative_to(ROOT)),
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    with CSV.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({
        'status': result['status'],
        'sweeps': result['sweeps'],
        'geometry': result['geometry'],
        'summary_by_active_count': by_count,
        'worst_compatible_root_section_case': worst_all,
        'worst_partial_contact_root_section_case': worst_partial,
        'worst_full_contact_root_section_case': worst_full,
        'outputs': result['outputs'],
    }, indent=2))


if __name__ == '__main__':
    main()
