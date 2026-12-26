#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Combined position/size fit-tolerance screen for the V3 cheek-to-cap tongues."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GEOMETRY = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.csv'
POSITION_TOLS_MM = (0.005, 0.01, 0.0125, 0.025, 0.05, 0.075, 0.10)
SIZE_TOLS_MM = (0.0, 0.005, 0.01, 0.0125, 0.025, 0.05)
TARGET_GAP_SPREAD_MM = (0.05, 0.10)


def main() -> None:
    g = json.loads(GEOMETRY.read_text(encoding='utf-8'))['geometry_mm']
    tongue_size = [float(x) for x in g['tongue_size']]
    mortise_size = [float(x) for x in g['mortise_size']]
    axis_keys = {'X': 0, 'Y': 1, 'Z': 2}
    nominal = {axis: (mortise_size[i] - tongue_size[i]) / 2.0 for axis, i in axis_keys.items()}
    rows = []
    for axis in ('X', 'Y', 'Z'):
        for position_tol in POSITION_TOLS_MM:
            for size_tol in SIZE_TOLS_MM:
                min_gap = nominal[axis] - 2.0 * position_tol - size_tol
                max_gap = nominal[axis] + 2.0 * position_tol + size_tol
                spread = 4.0 * position_tol + 2.0 * size_tol
                rows.append({
                    'axis': axis,
                    'independent_feature_position_tolerance_plus_minus_mm': position_tol,
                    'independent_feature_size_tolerance_plus_minus_mm': size_tol,
                    'nominal_one_sided_gap_mm': round(nominal[axis], 6),
                    'worst_case_minimum_one_sided_gap_mm': round(min_gap, 6),
                    'worst_case_maximum_one_sided_gap_mm': round(max_gap, 6),
                    'worst_case_gap_spread_between_interfaces_mm': round(spread, 6),
                    'interference_possible': min_gap < -1e-12,
                    'all_interfaces_can_be_clear': min_gap >= -1e-12,
                    'meets_0p05mm_gap_spread_target': spread <= 0.05 + 1e-12,
                    'meets_0p10mm_gap_spread_target': spread <= 0.10 + 1e-12,
                })

    axis_summary = {}
    for axis in ('X', 'Y', 'Z'):
        axis_summary[axis] = {
            'nominal_one_sided_gap_mm': round(nominal[axis], 6),
            'max_position_tolerance_for_no_interference_at_0p01mm_size_tolerance_mm': round((nominal[axis] - 0.01) / 2.0, 6),
            'max_size_tolerance_for_no_interference_at_0p01mm_position_tolerance_mm': round(nominal[axis] - 0.02, 6),
            'minimum_gap_at_position_0p01_and_size_0p01_mm': round(nominal[axis] - 0.02 - 0.01, 6),
            'maximum_gap_at_position_0p01_and_size_0p01_mm': round(nominal[axis] + 0.02 + 0.01, 6),
            'gap_spread_at_position_0p01_and_size_0p01_mm': 0.06,
        }

    candidate_rows = []
    for p in POSITION_TOLS_MM:
        for s in SIZE_TOLS_MM:
            spread = 4.0 * p + 2.0 * s
            min_gaps = {a: nominal[a] - 2.0 * p - s for a in ('X', 'Y', 'Z')}
            if min(min_gaps.values()) >= -1e-12 and spread <= 0.05 + 1e-12:
                candidate_rows.append({
                    'position_tolerance_plus_minus_mm': p,
                    'size_tolerance_plus_minus_mm': s,
                    'worst_case_gap_spread_mm': round(spread, 6),
                    'minimum_gap_by_axis_mm': {a: round(v, 6) for a, v in min_gaps.items()},
                })

    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1',
        'status': 'V3_TONGUE_POSITION_AND_SIZE_FIT_SENSITIVITY_ONLY',
        'source_geometry_report': str(GEOMETRY.relative_to(ROOT)),
        'geometry': {
            'tongue_size_mm': tongue_size,
            'mortise_size_mm': mortise_size,
            'tongue_y_centres_mm': g['tongue_y_centres_mm'],
            'tongues_per_cheek': 4,
            'total_tongues': 8,
            'nominal_one_sided_gap_by_axis_mm': {a: round(v, 6) for a, v in nominal.items()},
        },
        'model': {
            'position_error': 'Tongue and mortise centres have independent per-feature errors bounded by ±p; relative centre offset can reach 2p.',
            'size_error': 'Tongue and mortise full dimensions have independent errors bounded by ±s; the one-sided gap can change by an additional ±s.',
            'minimum_gap': 'g_min = g_nominal − 2p − s.',
            'maximum_gap': 'g_max = g_nominal + 2p + s.',
            'four_interface_spread': 'Worst-case max-to-min spread is 4p + 2s when interfaces take opposite tolerance extremes.',
            'scope': 'Independent scalar per-axis worst-case box model; no datum correlation or multi-axis angular/flatness coupling.',
        },
        'position_tolerance_sweep_mm': list(POSITION_TOLS_MM),
        'size_tolerance_sweep_mm': list(SIZE_TOLS_MM),
        'target_gap_spread_mm': list(TARGET_GAP_SPREAD_MM),
        'axis_summary_at_position_0p01_and_size_0p01_mm': axis_summary,
        'candidate_common_tolerance_pairs_meeting_no_interference_and_0p05mm_spread': candidate_rows,
        'rows': rows,
        'case_count': len(rows),
        'authorizations': {
            'manufacturing_tolerances_selected': False,
            'selective_fit_process_selected': False,
            'shim_geometry_selected': False,
            'simultaneous_four_tongue_contact_verified': False,
            'equal_load_sharing_verified': False,
            'structural_release': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'Only independent centre-position and full-size errors are included; flatness, parallelism, perpendicularity, angularity, burrs, coating and thermal effects are omitted.',
            'The model does not represent correlated machining datums, cap/cheek deformation or the actual contact compliance of the mortise faces.',
            'A positive minimum gap and small gap spread do not establish simultaneous contact or equal load sharing.',
            'Tolerance bands and gap-spread targets are engineering sensitivities, not released drawing tolerances or an external standard.',
            'No physical material, strength, wear or fatigue capacity is evaluated.',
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
        'case_count': len(rows),
        'geometry': result['geometry'],
        'axis_summary_at_position_0p01_and_size_0p01_mm': axis_summary,
        'candidate_common_tolerance_pairs': candidate_rows,
        'outputs': result['outputs'],
    }, indent=2))


if __name__ == '__main__':
    main()
