#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Section-size trade-off for the sharp V1 tapered root flare, including beam load redistribution."""
from __future__ import annotations
import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = ROOT / 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py'
SOURCE = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
CAD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.csv'
SCALE_LEVELS = (0.85, 0.90, 0.95, 1.00, 1.05, 1.10)
MORTISE_SIDE_CLEARANCE_MM = 0.20
TONGUE_X_STATION_PITCH_MM = 6.0


def load_model():
    spec = importlib.util.spec_from_file_location('sharp_flare_beam_model', MODEL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError('Cannot import the verified sharp-flare beam model.')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    model = load_model()
    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    cad = json.loads(CAD.read_text(encoding='utf-8'))
    flare_rows = cad.get('root_flare_inventory') or cad.get('flare_inventory') or []
    flare = flare_rows[0] if flare_rows else {}
    z0, z1 = (float(v) for v in (flare.get('z_bounds_mm') or [7.95, 8.55]))
    base_root = tuple(float(v) for v in (flare.get('root_footprint_mm') or [5.0, 3.0]))
    body = tuple(float(v) for v in (flare.get('body_footprint_mm') or [4.0, 2.0]))
    station_pitch = abs(float(cad.get('geometry_mm', {}).get('tongue_x_centres_mm', [118.0, 124.0])[1]) -
                        float(cad.get('geometry_mm', {}).get('tongue_x_centres_mm', [118.0, 124.0])[0]))
    rows = []
    for scale in SCALE_LEVELS:
        root = (base_root[0] * scale, base_root[1] * scale)
        model.FLARE_ROOT_DIMS_MM = root
        model.TONGUE_BODY_DIMS_MM = body
        model.FLARE_ROOT_Z_MM = z0
        model.FLARE_TIP_Z_MM = z1
        stiffness = model.integrate_beam_stiffness(z0, z1)
        kd = [stiffness['stiffness_x_normalized'], stiffness['stiffness_y_normalized'], stiffness['stiffness_z_normalized']]
        solved = []
        for index, group in enumerate(source['groups']):
            item = model.solve_group(group, kd)
            solved.append({
                'source_group_index': index,
                'side': group['side'],
                'max_reaction_n': item['max_reaction_n'],
                'max_root_normal_stress_proxy_mpa': item['max_root_normal_stress_proxy_mpa'],
                'force_residual_n': item['force_residual_n'],
                'moment_residual_nmm': item['moment_residual_nmm'],
                'worst_tongue_id': item['worst_tongue_id'],
            })
        worst = max(solved, key=lambda x: x['max_root_normal_stress_proxy_mpa'])
        relief = (root[0] + 2 * MORTISE_SIDE_CLEARANCE_MM,
                  root[1] + 2 * MORTISE_SIDE_CLEARANCE_MM)
        remaining_web = station_pitch - relief[0]
        rows.append({
            'root_section_scale': scale,
            'root_footprint_x_mm': root[0],
            'root_footprint_y_mm': root[1],
            'root_section_area_mm2': root[0] * root[1],
            'mortise_entry_relief_x_mm': relief[0],
            'mortise_entry_relief_y_mm': relief[1],
            'nominal_web_between_x_station_reliefs_mm': remaining_web,
            'web_positive': remaining_web > 0,
            'beam_kx_normalized': kd[0],
            'beam_ky_normalized': kd[1],
            'beam_kz_normalized': kd[2],
            'max_root_normal_stress_proxy_mpa': worst['max_root_normal_stress_proxy_mpa'],
            'max_reaction_n': max(x['max_reaction_n'] for x in solved),
            'worst_source_group_index': worst['source_group_index'],
            'worst_side': worst['side'],
            'worst_tongue_id': worst['worst_tongue_id'],
            'max_force_equilibrium_residual_n': max(x['force_residual_n'] for x in solved),
            'max_moment_equilibrium_residual_nmm': max(x['moment_residual_nmm'] for x in solved),
            'source_group_count': len(solved),
        })
    baseline = next(row for row in rows if row['root_section_scale'] == 1.0)
    for row in rows:
        row['stress_ratio_vs_nominal_scale_1'] = row['max_root_normal_stress_proxy_mpa'] / baseline['max_root_normal_stress_proxy_mpa']
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1',
        'status': 'ANALYTICAL_SECTION_SIZE_STIFFNESS_AND_CAP_WEB_TRADEOFF_ONLY',
        'sources': {
            'beam_stiffness_model': str(MODEL_PATH.relative_to(ROOT)),
            'v3_load_groups': str(SOURCE.relative_to(ROOT)),
            'verified_sharp_flare_CAD': str(CAD.relative_to(ROOT)),
        },
        'assumptions': {
            'root_size_scale_levels': list(SCALE_LEVELS),
            'mortise_side_clearance_mm': MORTISE_SIDE_CLEARANCE_MM,
            'tongue_x_station_pitch_mm': station_pitch,
            'body_footprint_held_fixed_mm': list(body),
            'flare_z_bounds_held_fixed_mm': [z0, z1],
            'all_four_tongues_engaged': True,
            'V3_source_wrenches_held_fixed': True,
        },
        'summary': {
            'candidate_count': len(rows),
            'candidate_count_with_positive_web': sum(row['web_positive'] for row in rows),
            'nominal_scale_1_root_stress_proxy_mpa': baseline['max_root_normal_stress_proxy_mpa'],
            'lowest_root_stress_proxy_mpa': min(row['max_root_normal_stress_proxy_mpa'] for row in rows),
            'highest_root_stress_proxy_mpa': max(row['max_root_normal_stress_proxy_mpa'] for row in rows),
            'nominal_scale_1_web_mm': baseline['nominal_web_between_x_station_reliefs_mm'],
            'minimum_positive_web_mm': min((row['nominal_web_between_x_station_reliefs_mm'] for row in rows if row['web_positive']), default=None),
            'maximum_positive_web_mm': max((row['nominal_web_between_x_station_reliefs_mm'] for row in rows if row['web_positive']), default=None),
        },
        'rows': rows,
        'authorizations': {
            'minimum_cap_web_strength_defined': False,
            'manufacturing_tolerances_selected': False,
            'material_allowable_selected': False,
            'FEA_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'This sweep scales both root X and Y dimensions uniformly; it does not explore independent width/thickness tolerances.',
            'The lower mortise relief is assumed to preserve a 0.20 mm side clearance to the enlarged flare footprint.',
            'Positive residual web is only a geometric observation; no minimum structural or manufacturing web criterion is defined.',
            'The analytical beam model assumes all four tongues engage simultaneously and holds the source V3 wrench fixed.',
            'No local stress concentration, cap-web bending, fatigue, material strength or FEA is calculated.',
        ],
        'outputs': {'report': str(REPORT.relative_to(ROOT)), 'csv': str(CSV.relative_to(ROOT))},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    with CSV.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({'status': result['status'], 'summary': result['summary'], 'rows': rows, 'outputs': result['outputs']}, indent=2))


if __name__ == '__main__':
    main()
