#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Selective shim and residual-backlash screen using V3 combined fit tolerances."""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIT = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tongue_fit_tolerance_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_v3_selective_shim_stack_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_v3_selective_shim_stack_v1.csv'
POSITION_TOLS_MM = (0.01, 0.025, 0.05, 0.075)
SIZE_TOLS_MM = (0.0, 0.005, 0.01, 0.025)
SHIM_STEPS_MM = (0.0125, 0.025, 0.05, 0.10)
MEASUREMENT_UNCERTAINTIES_MM = (0.0, 0.005, 0.01, 0.025)
TARGET_RESIDUAL_MM = 0.05


def evaluate(axis: str, nominal_gap: float, position_tol: float, size_tol: float,
             shim_step: float, uncertainty: float) -> dict:
    min_gap = nominal_gap - 2.0 * position_tol - size_tol
    max_gap = nominal_gap + 2.0 * position_tol + size_tol
    interference = min_gap < -1e-12
    # To guarantee the selected shim does not exceed the physical gap, round down
    # from the measured gap's lower bound (measurement minus its uncertainty).
    # In the worst case the measurement under-reads by u, so the guaranteed lower
    # bound is max_gap - 2u for the largest-gap interface.
    safe_gap_bound = max(0.0, max_gap - 2.0 * uncertainty)
    max_stack = math.floor((safe_gap_bound + 1e-12) / shim_step) * shim_step
    # A down-rounded stack can leave almost one full increment; uncertainty adds 2u.
    residual = shim_step + 2.0 * uncertainty
    return {
        'axis': axis,
        'position_tolerance_plus_minus_mm': position_tol,
        'size_tolerance_plus_minus_mm': size_tol,
        'nominal_one_sided_gap_mm': round(nominal_gap, 6),
        'worst_case_minimum_gap_mm': round(min_gap, 6),
        'worst_case_maximum_gap_mm': round(max_gap, 6),
        'interference_possible_before_shim': interference,
        'shim_increment_mm': shim_step,
        'measurement_uncertainty_plus_minus_mm': uncertainty,
        'maximum_safe_shim_stack_mm': round(max_stack, 6),
        'maximum_shim_foil_count': int(round(max_stack / shim_step)),
        'conservative_residual_backlash_mm': round(residual, 6),
        'meets_0p05mm_residual_target': (not interference) and residual <= TARGET_RESIDUAL_MM + 1e-12,
        'requires_rework_or_rejection_for_interference': interference,
    }


def main() -> None:
    fit = json.loads(FIT.read_text(encoding='utf-8'))
    nominal = fit['geometry']['nominal_one_sided_gap_by_axis_mm']
    rows = []
    for axis, gap in nominal.items():
        for p in POSITION_TOLS_MM:
            for s in SIZE_TOLS_MM:
                for step in SHIM_STEPS_MM:
                    for u in MEASUREMENT_UNCERTAINTIES_MM:
                        rows.append(evaluate(axis, float(gap), p, s, step, u))

    groups = []
    for p in POSITION_TOLS_MM:
        for s in SIZE_TOLS_MM:
            for step in SHIM_STEPS_MM:
                for u in MEASUREMENT_UNCERTAINTIES_MM:
                    subset = [r for r in rows if r['position_tolerance_plus_minus_mm'] == p
                              and r['size_tolerance_plus_minus_mm'] == s
                              and r['shim_increment_mm'] == step
                              and r['measurement_uncertainty_plus_minus_mm'] == u]
                    groups.append({
                        'position_tolerance_plus_minus_mm': p,
                        'size_tolerance_plus_minus_mm': s,
                        'shim_increment_mm': step,
                        'measurement_uncertainty_plus_minus_mm': u,
                        'all_axes_fit_without_interference': all(not r['interference_possible_before_shim'] for r in subset),
                        'all_axes_meet_0p05mm_residual_target': all(r['meets_0p05mm_residual_target'] for r in subset),
                        'maximum_safe_shim_stack_by_axis_mm': {r['axis']: r['maximum_safe_shim_stack_mm'] for r in subset},
                        'conservative_residual_by_axis_mm': {r['axis']: r['conservative_residual_backlash_mm'] for r in subset},
                    })
    candidates = [g for g in groups if g['all_axes_fit_without_interference']
                  and g['all_axes_meet_0p05mm_residual_target']]
    candidate = next((g for g in candidates if g['position_tolerance_plus_minus_mm'] == 0.05
                      and g['size_tolerance_plus_minus_mm'] == 0.01
                      and g['shim_increment_mm'] == 0.025
                      and g['measurement_uncertainty_plus_minus_mm'] == 0.005), None)

    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_v3_selective_shim_stack_v1',
        'status': 'V3_SELECTIVE_SHIM_AND_RESIDUAL_BACKLASH_SENSITIVITY_ONLY',
        'source_fit_tolerance_report': str(FIT.relative_to(ROOT)),
        'model': {
            'shim_application': 'Each tongue/mortise face gap is independently measured and receives a one-sided shim stack rounded down to the next available increment.',
            'fit_bounds': 'Combined location and size bounds are inherited from the V3 fit report: g_min = g_nominal − 2p − s; g_max = g_nominal + 2p + s.',
            'conservative_stack_rule': 'Use the measured gap minus uncertainty as a guaranteed lower bound, then round down to the shim increment. With a possible −u measurement error, the largest-gap stack bound is g_max − 2u.',
            'residual_bound': 'Worst-case residual after downward rounding is bounded by one shim increment plus twice the measurement uncertainty.',
            'interference_rule': 'A negative worst-case pre-shim gap cannot be repaired with a positive shim; reject or rework the interface.',
            'target': 'Maximum conservative residual backlash of 0.05 mm on all axes; internal sensitivity target only.',
        },
        'sweeps': {
            'position_tolerance_plus_minus_mm': list(POSITION_TOLS_MM),
            'size_tolerance_plus_minus_mm': list(SIZE_TOLS_MM),
            'shim_increment_mm': list(SHIM_STEPS_MM),
            'measurement_uncertainty_plus_minus_mm': list(MEASUREMENT_UNCERTAINTIES_MM),
            'axes': list(nominal),
            'rows': len(rows),
            'configurations': len(groups),
        },
        'candidate_configurations_meeting_all_axis_target': candidates,
        'illustrative_candidate': candidate,
        'groups': groups,
        'rows': rows,
        'case_count': len(rows),
        'summary': {
            'configurations_screened': len(groups),
            'configurations_meeting_all_axis_target': len(candidates),
            'illustrative_candidate_is_not_a_recommendation': True,
            'candidate_reason': 'Demonstrates one combination that clears the modelled V3 tolerance envelope and internal residual target; not a released manufacturing process.',
        },
        'authorizations': {
            'physical_gap_measurement_process_selected': False,
            'shim_material_selected': False,
            'shim_retention_selected': False,
            'manufacturing_tolerances_released': False,
            'all_tongues_simultaneous_load_share_verified': False,
            'contact_pressure_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'The V3 base builder is proxy geometry, not measured hardware or a released drawing.',
            'Shim stock increments and measurement uncertainties are hypothetical sensitivity inputs, not selected commercial stock or proven inspection capability.',
            'Shims are ideal rigid thickness increments; compression, embedment, creep, fretting, retention, preload and fatigue are not modelled.',
            'Selective shimming may remove geometric backlash but does not guarantee simultaneous tongue contact or equal load sharing under deformation.',
            'Any negative pre-shim gap requires rework or rejection; force-fit and elastic interference are not credited.',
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
        'rows': result['case_count'],
        'configurations': len(groups),
        'meeting_target': len(candidates),
        'illustrative_candidate': candidate,
        'outputs': result['outputs'],
    }, indent=2))


if __name__ == '__main__':
    main()
