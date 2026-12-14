#!/usr/bin/env python3
"""Compare four V8 perfect-bond solid-FE mesh levels.

This is a numerical discretization study only; it does not validate welds,
fasteners, boundary conditions, material allowables, or the physical design.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
MESH_FILES = [
    ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1.json',
    ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p75.json',
    ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p5.json',
    ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p4.json',
    ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p4_wall0p9.json',
]
OUT = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v3.json'
CSV = ROOT / 'simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v3.csv'
STRESS_METRICS = ('von_mises_p95_MPa', 'von_mises_p99_MPa', 'von_mises_max_gauss_MPa')


def load_mesh(path: Path) -> dict:
    report = json.loads(path.read_text(encoding='utf-8'))
    if report.get('study') != 'front_arm_v8_rhs_shell_fea_screen_v1':
        raise ValueError(f'Unexpected study in {path}')
    if report.get('status') != 'linear_elastic_solution_converged_mesh_convergence_pending':
        raise ValueError(f'Unconverged linear solve in {path}')
    if len(report.get('load_case_results', [])) != 2:
        raise ValueError(f'Expected two load distributions in {path}')
    for case in report['load_case_results']:
        if case['relative_residual'] >= 2e-7:
            raise ValueError(f'CG residual too high in {path}: {case["relative_residual"]}')
        if case['force_balance_error_percent'] >= 1e-5:
            raise ValueError(f'Force balance too high in {path}: {case["force_balance_error_percent"]}')
    return report


def compare_pair(coarse: dict, fine: dict, pair_index: int) -> list[dict]:
    coarse_size = float(coarse['mesh']['max_element_edge_mm'])
    fine_size = float(fine['mesh']['max_element_edge_mm'])
    coarse_wall_size = float(coarse['mesh'].get('RHS_wall_max_element_edge_mm', coarse_size))
    fine_wall_size = float(fine['mesh'].get('RHS_wall_max_element_edge_mm', fine_size))
    if (fine_size > coarse_size or fine_wall_size > coarse_wall_size
            or (fine_size == coarse_size and fine_wall_size == coarse_wall_size)):
        raise ValueError(f'Mesh refinement is not monotonic: ({coarse_size},{coarse_wall_size}) -> ({fine_size},{fine_wall_size})')
    rows = []
    fine_cases = {x['distribution']: x for x in fine['load_case_results']}
    for coarse_case in coarse['load_case_results']:
        distribution = coarse_case['distribution']
        fine_case = fine_cases[distribution]
        rows.append({
            'pair_index': pair_index,
            'from_max_edge_mm': coarse_size,
            'to_max_edge_mm': fine_size,
            'from_rhs_wall_max_edge_mm': coarse_wall_size,
            'to_rhs_wall_max_edge_mm': fine_wall_size,
            'distribution': distribution,
            'part': 'all',
            'region': 'global',
            'metric': 'maximum_displacement_mm',
            'from_value': coarse_case['maximum_displacement_mm'],
            'to_value': fine_case['maximum_displacement_mm'],
            'change_percent': 100.0 * (fine_case['maximum_displacement_mm'] / coarse_case['maximum_displacement_mm'] - 1.0),
        })
        fine_stress = {(x['part'], x['region']): x for x in fine_case['stress_summary']}
        for coarse_stress in coarse_case['stress_summary']:
            key = (coarse_stress['part'], coarse_stress['region'])
            fine_stress_row = fine_stress[key]
            for metric in STRESS_METRICS:
                from_value = float(coarse_stress[metric])
                to_value = float(fine_stress_row[metric])
                rows.append({
                    'pair_index': pair_index,
                    'from_max_edge_mm': coarse_size,
                    'to_max_edge_mm': fine_size,
                    'from_rhs_wall_max_edge_mm': coarse_wall_size,
                    'to_rhs_wall_max_edge_mm': fine_wall_size,
                    'distribution': distribution,
                    'part': key[0],
                    'region': key[1],
                    'metric': metric,
                    'from_value': from_value,
                    'to_value': to_value,
                    'change_percent': 100.0 * (to_value / from_value - 1.0) if from_value else 0.0,
                })
    return rows


def main() -> None:
    meshes = [load_mesh(path) for path in MESH_FILES]
    resolutions = [(float(x['mesh']['max_element_edge_mm']), float(x['mesh'].get('RHS_wall_max_element_edge_mm', x['mesh']['max_element_edge_mm']))) for x in meshes]
    for previous, current in zip(resolutions[:-1], resolutions[1:]):
        if (current[0] > previous[0] or current[1] > previous[1]
                or current == previous):
            raise ValueError(f'Mesh files must be ordered coarse to fine: {resolutions}')

    rows = []
    pair_rows = []
    for index, (coarse, fine) in enumerate(zip(meshes[:-1], meshes[1:]), start=1):
        pair_rows.append(compare_pair(coarse, fine, index))
    for block in pair_rows:
        rows.extend(block)

    last_two = pair_rows[-2:]
    final_wall_pair = pair_rows[-1]
    final_wall_stress_changes = [abs(row['change_percent']) for row in final_wall_pair if row['metric'] in STRESS_METRICS]
    final_wall_displacement_changes = [abs(row['change_percent']) for row in final_wall_pair if row['metric'] == 'maximum_displacement_mm']
    last_two_stress = [
        abs(row['change_percent'])
        for block in last_two for row in block
        if row['metric'] in STRESS_METRICS
    ]
    last_two_displacement = [
        abs(row['change_percent'])
        for block in last_two for row in block
        if row['metric'] == 'maximum_displacement_mm'
    ]
    all_stress_percentiles = [
        abs(row['change_percent']) for row in rows
        if row['metric'] in STRESS_METRICS[:2]
    ]
    all_peaks = [
        abs(row['change_percent']) for row in rows
        if row['metric'] == 'von_mises_max_gauss_MPa'
    ]
    last_two_local_stress_max = max(last_two_stress, default=0.0)
    last_two_displacement_max = max(last_two_displacement, default=0.0)
    local_converged = last_two_local_stress_max < 5.0
    displacement_stable = last_two_displacement_max < 2.0

    mesh_meta = []
    for path, report in zip(MESH_FILES, meshes):
        mesh = report['mesh']
        mesh_meta.append({
            'file': str(path.relative_to(ROOT)),
            'max_edge_mm': mesh['max_element_edge_mm'],
            'rhs_wall_max_edge_mm': mesh.get('RHS_wall_max_element_edge_mm', mesh['max_element_edge_mm']),
            'wall_elements_through_thickness': mesh['minimum_RHS_wall_through_thickness_elements'],
            'active_elements': mesh['active_elements'],
            'nodes': mesh['nodes'],
            'degrees_of_freedom': mesh['degrees_of_freedom'],
        })

    status = 'LOCAL_STRESS_AND_GLOBAL_DISPLACEMENT_STABLE_ON_LAST_TWO_REFINEMENTS' if (local_converged and displacement_stable) else (
        'GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED' if displacement_stable else
        'GLOBAL_DISPLACEMENT_AND_LOCAL_STRESS_NOT_CONVERGED'
    )
    report = {
        'schema_version': '2.0',
        'study': 'front_arm_v8_rhs_shell_fea_mesh_convergence_v3',
        'status': status,
        'method': 'Sequential comparison of five independently solved structured 8-node hexahedral perfect-bond meshes, including a wall-targeted refinement.',
        'mesh_levels': mesh_meta,
        'comparison_policy': {
            'global_displacement_threshold_percent': 2.0,
            'local_stress_p95_p99_and_peak_threshold_percent': 5.0,
            'stability_window': 'The last two successive mesh refinements must both satisfy the thresholds.',
            'note': 'Coarse-to-fine comparisons are retained as diagnostics; convergence is judged on the last two refinements.'
        },
        'comparison_summary': {
            'maximum_absolute_displacement_change_percent_all_steps': max(abs(x['change_percent']) for x in rows if x['metric'] == 'maximum_displacement_mm'),
            'maximum_absolute_stress_percentile_change_percent_all_steps': max(all_stress_percentiles, default=0.0),
            'maximum_absolute_peak_stress_change_percent_all_steps': max(all_peaks, default=0.0),
            'maximum_absolute_displacement_change_percent_last_two_refinements': last_two_displacement_max,
            'maximum_absolute_local_stress_change_percent_last_two_refinements': last_two_local_stress_max,
            'maximum_absolute_local_stress_change_percent_final_targeted_wall_refinement': max(final_wall_stress_changes, default=0.0),
            'maximum_absolute_displacement_change_percent_final_targeted_wall_refinement': max(final_wall_displacement_changes, default=0.0),
            'targeted_wall_refinement_local_stress_within_5_percent': max(final_wall_stress_changes, default=0.0) < 5.0,
            'global_displacement_stable_on_last_two_refinements': displacement_stable,
            'local_stress_converged_on_last_two_refinements': local_converged,
        },
        'rows': rows,
        'interpretation': [
            'Each mesh level uses the same idealized geometry, material proxy, cantilever boundary condition, load patch, and perfect shared-node bond; only the discretization changes.',
            'The 1.50 mm mesh raises the one-side-full saddle peak from the 1.75 mm result while the maximum displacement changes by less than 1%; this shows that local peak stress remains mesh-sensitive.',
            'The fifth mesh keeps the 1.40 mm global spacing and refines only the four RHS wall-thickness intervals to 0.90 mm; the maximum local-stress change versus the preceding uniform 1.40 mm mesh is reported separately.',
            'This targeted wall refinement changes the local stress metrics by less than 5%, but the preceding 1.50 to 1.40 mm refinement still changes local stresses by up to 27.71%; the complete mesh-convergence status therefore remains not converged.',
            'The stability decision uses the last two successive refinements and checks P95, P99, and element maximum stress for both parts, both regions, and both load distributions.',
            'Even a numerically converged mesh would not validate the physical joint: weld geometry/process, fastener contact, actual actuator load, material certification, and chassis support remain unresolved.'
        ],
        'decision': 'Numerical mesh convergence only. No structural pass, weld sizing, fabrication release, vehicle lifting, or loaded telescopic operation is authorized.'
    }
    OUT.write_text(json.dumps(report, indent=2), encoding='utf-8')
    with CSV.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print('STATUS', status)
    for key, value in report['comparison_summary'].items():
        print(key.upper(), round(value, 3) if isinstance(value, float) else value)
    print('MESH_LEVELS', len(meshes))
    print('ROWS', len(rows))
    print('REPORT', OUT)
    print('CSV', CSV)


if __name__ == '__main__':
    main()
