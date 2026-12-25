#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Four-tongue V3 load redistribution under unequal isotropic spring stiffness."""
from __future__ import annotations
import csv
import itertools
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1.csv'
STIFFNESS_LEVELS = (0.5, 1.0, 2.0)
ROOT_PLANE_ABS_Z_MM = 8.0
TONGUE_WIDTH_X_MM = 4.0
TONGUE_WIDTH_Y_MM = 2.0


def skew(r: np.ndarray) -> np.ndarray:
    x, y, z = (float(v) for v in r)
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]], dtype=float)


def section_demand(force: np.ndarray, z_centre: float) -> float:
    fx, fy, fz = (float(v) for v in force)
    lever = abs(z_centre) - ROOT_PLANE_ABS_Z_MM
    area = TONGUE_WIDTH_X_MM * TONGUE_WIDTH_Y_MM
    sx = TONGUE_WIDTH_X_MM * TONGUE_WIDTH_Y_MM**2 / 6.0
    sy = TONGUE_WIDTH_Y_MM * TONGUE_WIDTH_X_MM**2 / 6.0
    return abs(fz) / area + abs(fy * lever) / sx + abs(fx * lever) / sy


def solve_group(group: dict, stiffness: tuple[float, ...]) -> dict:
    centre = np.asarray(group['new_reference_point_tongue_centroid_mm'], dtype=float)
    stiffness_matrix = np.zeros((6, 6), dtype=float)
    support_matrices = []
    tongue_rows = []
    for tongue, k in zip(group['tongues'], stiffness):
        point = np.array([tongue['x_mm'], tongue['y_mm'], tongue['z_mm']], dtype=float)
        relative_position = point - centre
        # d_i = u + theta × r_i = [I, -skew(r_i)] q
        b = np.column_stack((np.eye(3), -skew(relative_position)))
        support_matrices.append(b)
        stiffness_matrix += float(k) * (b.T @ b)
        tongue_rows.append(tongue)
    wrench = np.concatenate((
        np.asarray(group['resultant_force_n'], dtype=float),
        np.asarray(group['moment_at_tongue_centroid_nmm'], dtype=float),
    ))
    generalized_displacement = np.linalg.solve(stiffness_matrix, wrench)
    reactions = []
    total_force = np.zeros(3)
    total_moment = np.zeros(3)
    for tongue, b, k in zip(tongue_rows, support_matrices, stiffness):
        force = float(k) * (b @ generalized_displacement)
        point = np.array([tongue['x_mm'], tongue['y_mm'], tongue['z_mm']], dtype=float)
        lever = point - centre
        total_force += force
        total_moment += np.cross(lever, force)
        reactions.append({
            'tongue_id': int(tongue['tongue_id']),
            'stiffness_factor': float(k),
            'reaction_force_n': [float(v) for v in force],
            'reaction_resultant_n': float(np.linalg.norm(force)),
            'root_normal_stress_proxy_mpa': section_demand(force, float(tongue['z_mm'])),
        })
    force_target = np.asarray(group['resultant_force_n'], dtype=float)
    moment_target = np.asarray(group['moment_at_tongue_centroid_nmm'], dtype=float)
    force_error = float(np.linalg.norm(total_force - force_target))
    moment_error = float(np.linalg.norm(total_moment - moment_target))
    worst = max(reactions, key=lambda r: r['root_normal_stress_proxy_mpa'])
    return {
        'reactions': reactions,
        'max_reaction_n': max(r['reaction_resultant_n'] for r in reactions),
        'max_root_normal_stress_proxy_mpa': worst['root_normal_stress_proxy_mpa'],
        'worst_tongue_id': worst['tongue_id'],
        'force_equilibrium_error_n': force_error,
        'moment_equilibrium_error_nmm': moment_error,
    }


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    patterns = list(itertools.product(STIFFNESS_LEVELS, repeat=4))
    rows = []
    detailed = []
    grouped: dict[str, list[dict]] = {'1': [], '2': [], '4': []}
    max_force_error = 0.0
    max_moment_error = 0.0
    all_equal_diffs = []
    for group_index, group in enumerate(source['groups']):
        baseline = solve_group(group, (1.0, 1.0, 1.0, 1.0))
        for pattern in patterns:
            solved = solve_group(group, pattern)
            ratio = max(pattern) / min(pattern)
            amplification = (solved['max_root_normal_stress_proxy_mpa'] /
                             baseline['max_root_normal_stress_proxy_mpa']) if baseline['max_root_normal_stress_proxy_mpa'] > 1e-12 else 1.0
            source_case = group['source_case']
            row = {
                'source_group_index': group_index,
                'side': group['side'],
                'rope_tension_per_strand_n': source_case['rope_tension_per_strand_n'],
                'block_reaction_factor': source_case['block_reaction_factor'],
                'load_imbalance_fraction': source_case['load_imbalance_fraction'],
                'imbalance_direction': source_case['imbalance_direction'],
                'k_tongue_1': pattern[0],
                'k_tongue_2': pattern[1],
                'k_tongue_3': pattern[2],
                'k_tongue_4': pattern[3],
                'max_to_min_stiffness_ratio': ratio,
                'max_reaction_n': solved['max_reaction_n'],
                'max_root_normal_stress_proxy_mpa': solved['max_root_normal_stress_proxy_mpa'],
                'equal_stiffness_baseline_root_normal_stress_proxy_mpa': baseline['max_root_normal_stress_proxy_mpa'],
                'root_normal_stress_amplification_vs_equal': amplification,
                'worst_tongue_id': solved['worst_tongue_id'],
                'force_equilibrium_error_n': solved['force_equilibrium_error_n'],
                'moment_equilibrium_error_nmm': solved['moment_equilibrium_error_nmm'],
            }
            rows.append(row)
            detailed.append({**row, 'tongue_reactions': solved['reactions']})
            grouped[str(int(ratio))].append(row)
            max_force_error = max(max_force_error, solved['force_equilibrium_error_n'])
            max_moment_error = max(max_moment_error, solved['moment_equilibrium_error_nmm'])
            if pattern == (1.0, 1.0, 1.0, 1.0):
                all_equal_diffs.append(abs(solved['max_root_normal_stress_proxy_mpa'] - baseline['max_root_normal_stress_proxy_mpa']))

    ratio_summary = {}
    for ratio, subset in grouped.items():
        worst = max(subset, key=lambda r: r['max_root_normal_stress_proxy_mpa'])
        ratio_summary[ratio] = {
            'pattern_rows': len(subset),
            'max_root_normal_stress_proxy_mpa': worst['max_root_normal_stress_proxy_mpa'],
            'max_reaction_n': max(r['max_reaction_n'] for r in subset),
            'maximum_amplification_vs_equal': max(r['root_normal_stress_amplification_vs_equal'] for r in subset),
            'mean_amplification_vs_equal': sum(r['root_normal_stress_amplification_vs_equal'] for r in subset) / len(subset),
            'worst_case': worst,
        }
    worst_all = max(rows, key=lambda r: r['max_root_normal_stress_proxy_mpa'])
    worst_amplification = max(rows, key=lambda r: r['root_normal_stress_amplification_vs_equal'])
    amplifications = [r['root_normal_stress_amplification_vs_equal'] for r in rows]
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_v3_tongue_stiffness_imbalance_v1',
        'status': 'V3_FOUR_TONGUE_RELATIVE_STIFFNESS_LOAD_SHARING_SENSITIVITY_ONLY',
        'source_group_report': str(SOURCE.relative_to(ROOT)),
        'geometry': {
            'tongue_centres_x_mm': [118.0, 124.0],
            'tongue_centres_y_abs_mm': 29.5,
            'tongue_centres_z_abs_mm': 9.225,
            'root_section_proxy_mm': [TONGUE_WIDTH_X_MM, TONGUE_WIDTH_Y_MM],
            'root_plane_abs_z_mm': ROOT_PLANE_ABS_Z_MM,
            'root_load_lever_mm': 1.225,
        },
        'model': {
            'support_type': 'Four engaged, three-dimensional isotropic linear point springs; each tongue has one scalar translational stiffness factor applied equally in X/Y/Z.',
            'relative_stiffness_only': 'Only stiffness ratios matter; the 81 patterns exhaust all four-tongue assignments from factors 0.5, 1 and 2.',
            'equilibrium': 'Rigid-body generalized translation/rotation is solved from the assembled 6×6 stiffness matrix; tongue forces are recovered from each support displacement.',
            'baseline': 'Equal stiffness (1,1,1,1) is recomputed independently and checked against the previous V3 group report.',
            'stress_proxy': 'Same nominal 4×2 mm rectangular root-section corner-normal proxy used in the companion V3 root-section screen.',
        },
        'sweeps': {
            'source_group_count': len(source['groups']),
            'stiffness_patterns_per_group': len(patterns),
            'rows': len(rows),
            'stiffness_levels': list(STIFFNESS_LEVELS),
            'max_to_min_ratio_categories': [1, 2, 4],
        },
        'summary_by_max_to_min_stiffness_ratio': ratio_summary,
        'summary': {
            'max_root_normal_stress_proxy_mpa': worst_all['max_root_normal_stress_proxy_mpa'],
            'max_reaction_n': max(r['max_reaction_n'] for r in rows),
            'max_amplification_case': worst_amplification,
            'max_amplification_vs_equal': max(amplifications),
            'amplification_case_count_over_1p25': sum(a > 1.25 for a in amplifications),
            'amplification_case_count_over_1p5': sum(a > 1.5 for a in amplifications),
            'amplification_case_count_over_2': sum(a > 2.0 for a in amplifications),
            'max_force_equilibrium_error_n': max_force_error,
            'max_moment_equilibrium_error_nmm': max_moment_error,
            'max_equal_stiffness_reproduction_error_mpa': max(all_equal_diffs),
        },
        'worst_case': worst_all,
        'max_amplification_case': worst_amplification,
        'authorizations': {
            'actual_tongue_stiffness_measured': False,
            'all_four_tongues_engage_simultaneously_verified': False,
            'unilateral_contact_and_clearance_takeup_verified': False,
            'cap_and_cheek_flexibility_verified': False,
            'material_capacity_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'All four tongue supports are assumed engaged; this does not model contact loss or sequential engagement.',
            'Each tongue stiffness is isotropic and linear with one scalar factor; actual mortise contact is anisotropic, unilateral and nonlinear.',
            'Stiffness factors are normalized sensitivity inputs, not measured material or geometry-derived stiffness values.',
            'Rigid cap and cheek bodies are assumed; local bending and deformation of the interlock are omitted.',
            'The root stress remains the nominal rectangular-section proxy, not FEA or a notch stress.',
            'No material strength, fatigue allowable, preload or safe operating envelope is established.',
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
        'summary': result['summary'],
        'summary_by_max_to_min_stiffness_ratio': ratio_summary,
        'worst_case': worst_all,
        'max_amplification_case': worst_amplification,
        'outputs': result['outputs'],
    }, indent=2))


if __name__ == '__main__':
    main()
