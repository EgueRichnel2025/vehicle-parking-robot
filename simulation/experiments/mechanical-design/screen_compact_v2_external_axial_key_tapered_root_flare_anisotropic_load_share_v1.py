#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Geometry-derived anisotropic beam stiffness for the verified sharp V1 tongue-root flare."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
CAD_REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.csv'
ROOT_PLANE_Z_MM = 8.0
LOAD_CENTROID_Z_MM = 9.225
FLARE_ROOT_DIMS_MM = (5.0, 3.0)
TONGUE_BODY_DIMS_MM = (4.0, 2.0)
FLARE_ROOT_Z_MM = 7.95
FLARE_TIP_Z_MM = 8.55
POISSON_RATIO = 0.30
SHEAR_CORRECTION = 5.0 / 6.0
INTEGRATION_STEPS = 400


def section(z_mm: float, z0: float, z1: float):
    """Rectangular section linearly tapered through the flare, then constant tongue body."""
    if z_mm <= z1:
        f = min(1.0, max(0.0, (z_mm - z0) / (z1 - z0)))
        wx = FLARE_ROOT_DIMS_MM[0] + f * (TONGUE_BODY_DIMS_MM[0] - FLARE_ROOT_DIMS_MM[0])
        wy = FLARE_ROOT_DIMS_MM[1] + f * (TONGUE_BODY_DIMS_MM[1] - FLARE_ROOT_DIMS_MM[1])
    else:
        wx, wy = TONGUE_BODY_DIMS_MM
    area = wx * wy
    ixx = wx * wy**3 / 12.0
    iyy = wy * wx**3 / 12.0
    return {
        'width_x_mm': wx, 'width_y_mm': wy, 'area_mm2': area,
        'Ixx_mm4': ixx, 'Iyy_mm4': iyy,
        'Sx_mm3': ixx / (wy / 2.0), 'Sy_mm3': iyy / (wx / 2.0),
    }


def integrate_beam_stiffness(z0: float, z1: float):
    nu = POISSON_RATIO
    g_over_e = 1.0 / (2.0 * (1.0 + nu))
    length_to_load = LOAD_CENTROID_Z_MM - ROOT_PLANE_Z_MM
    flare_segment_start = ROOT_PLANE_Z_MM
    flare_segment_end = min(z1, LOAD_CENTROID_Z_MM)
    if z0 >= ROOT_PLANE_Z_MM or z1 <= ROOT_PLANE_Z_MM or flare_segment_end <= flare_segment_start:
        raise ValueError('The V1 flare must cross the cheek surface and end before the tongue load centroid.')
    dz = (flare_segment_end - flare_segment_start) / INTEGRATION_STEPS
    c_axial = c_shear = c_bend_x = c_bend_y = 0.0
    for index in range(INTEGRATION_STEPS):
        z = flare_segment_start + (index + 0.5) * dz
        s = section(z, z0, z1)
        lever = LOAD_CENTROID_Z_MM - z
        c_axial += dz / s['area_mm2']
        c_shear += dz / (SHEAR_CORRECTION * g_over_e * s['area_mm2'])
        c_bend_x += dz * lever**2 / s['Iyy_mm4']
        c_bend_y += dz * lever**2 / s['Ixx_mm4']
    if LOAD_CENTROID_Z_MM > z1:
        body = section(z1 + 1e-9, z0, z1)
        body_len = LOAD_CENTROID_Z_MM - z1
        c_axial += body_len / body['area_mm2']
        c_shear += body_len / (SHEAR_CORRECTION * g_over_e * body['area_mm2'])
        c_bend_x += ((LOAD_CENTROID_Z_MM - z1)**3 / 3.0) / body['Iyy_mm4']
        c_bend_y += ((LOAD_CENTROID_Z_MM - z1)**3 / 3.0) / body['Ixx_mm4']
    compliance_x = c_bend_x + c_shear
    compliance_y = c_bend_y + c_shear
    compliance_z = c_axial
    return {
        'poisson_ratio_assumption': nu,
        'shear_modulus_over_youngs_modulus': g_over_e,
        'shear_correction_factor': SHEAR_CORRECTION,
        'integration_steps_in_flare': INTEGRATION_STEPS,
        'load_application_lever_mm': length_to_load,
        'flare_length_inside_beam_mm': flare_segment_end - flare_segment_start,
        'body_length_to_load_centroid_mm': max(0.0, LOAD_CENTROID_Z_MM - z1),
        'compliance_x_normalized': c_bend_x + c_shear,
        'compliance_y_normalized': c_bend_y + c_shear,
        'compliance_z_normalized': c_axial,
        'stiffness_x_normalized': 1.0 / compliance_x,
        'stiffness_y_normalized': 1.0 / compliance_y,
        'stiffness_z_normalized': 1.0 / compliance_z,
        'stiffness_ratio_x_to_y': compliance_y / compliance_x,
        'stiffness_ratio_z_to_x': compliance_x / compliance_z,
    }


def skew(r):
    x, y, z = (float(v) for v in r)
    return np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]], dtype=float)


def solve_group(group: dict, stiffness_diagonal):
    centre = np.asarray(group['new_reference_point_tongue_centroid_mm'], dtype=float)
    kt = np.diag(np.asarray(stiffness_diagonal, dtype=float))
    global_k = np.zeros((6, 6), dtype=float)
    support_data = []
    for tongue in group['tongues']:
        point = np.array([tongue['x_mm'], tongue['y_mm'], tongue['z_mm']], dtype=float)
        b = np.column_stack((np.eye(3), -skew(point - centre)))
        global_k += b.T @ kt @ b
        support_data.append((b, tongue, point))
    wrench = np.concatenate((
        np.asarray(group['resultant_force_n'], dtype=float),
        np.asarray(group['moment_at_tongue_centroid_nmm'], dtype=float),
    ))
    generalized_displacement = np.linalg.solve(global_k, wrench)
    resultant = np.zeros(3)
    moment = np.zeros(3)
    root_section = section(ROOT_PLANE_Z_MM, FLARE_ROOT_Z_MM, FLARE_TIP_Z_MM)
    lever = LOAD_CENTROID_Z_MM - ROOT_PLANE_Z_MM
    reactions = []
    for b, tongue, point in support_data:
        force = kt @ (b @ generalized_displacement)
        resultant += force
        moment += np.cross(point - centre, force)
        fx, fy, fz = force
        demand = abs(fz) / root_section['area_mm2'] + abs(fy * lever) / root_section['Sx_mm3'] + abs(fx * lever) / root_section['Sy_mm3']
        reactions.append({
            'tongue_id': int(tongue['tongue_id']),
            'reaction_force_n': [float(v) for v in force],
            'reaction_resultant_n': float(np.linalg.norm(force)),
            'root_normal_stress_proxy_mpa': float(demand),
        })
    target_force = np.asarray(group['resultant_force_n'], dtype=float)
    target_moment = np.asarray(group['moment_at_tongue_centroid_nmm'], dtype=float)
    worst = max(reactions, key=lambda item: item['root_normal_stress_proxy_mpa'])
    return {
        'reactions': reactions,
        'max_reaction_n': max(item['reaction_resultant_n'] for item in reactions),
        'max_root_normal_stress_proxy_mpa': worst['root_normal_stress_proxy_mpa'],
        'worst_tongue_id': worst['tongue_id'],
        'force_residual_n': float(np.linalg.norm(resultant - target_force)),
        'moment_residual_nmm': float(np.linalg.norm(moment - target_moment)),
    }


def main():
    global FLARE_ROOT_Z_MM, FLARE_TIP_Z_MM, FLARE_ROOT_DIMS_MM, TONGUE_BODY_DIMS_MM
    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    cad = json.loads(CAD_REPORT.read_text(encoding='utf-8'))
    flare_rows = cad.get('root_flare_inventory') or cad.get('flare_inventory') or []
    flare = flare_rows[0] if flare_rows else {}
    z_bounds = flare.get('z_bounds_mm') or cad.get('geometry_mm', {}).get('flare_z_bounds_mm') or [FLARE_ROOT_Z_MM, FLARE_TIP_Z_MM]
    z0, z1 = (float(value) for value in z_bounds)
    dims_root = tuple(float(v) for v in (flare.get('root_footprint_mm') or cad.get('geometry_mm', {}).get('root_footprint_mm') or FLARE_ROOT_DIMS_MM))
    dims_body = tuple(float(v) for v in (flare.get('body_footprint_mm') or cad.get('geometry_mm', {}).get('original_tongue_body_mm', TONGUE_BODY_DIMS_MM)[:2]))
    FLARE_ROOT_Z_MM, FLARE_TIP_Z_MM = z0, z1
    FLARE_ROOT_DIMS_MM, TONGUE_BODY_DIMS_MM = dims_root, dims_body
    stiffness = integrate_beam_stiffness(z0, z1)
    anisotropic = [stiffness['stiffness_x_normalized'], stiffness['stiffness_y_normalized'], stiffness['stiffness_z_normalized']]
    rows = []
    max_force_error = max_moment_error = baseline_reproduction_error = 0.0
    for index, group in enumerate(source['groups']):
        anis = solve_group(group, anisotropic)
        equal = solve_group(group, [1.0, 1.0, 1.0])
        original = {int(t['tongue_id']): t for t in group['tongues']}
        for reaction in equal['reactions']:
            for key, value in zip(('force_x_n', 'force_y_n', 'force_z_n'), reaction['reaction_force_n']):
                baseline_reproduction_error = max(baseline_reproduction_error, abs(value - original[reaction['tongue_id']][key]))
        load = group['source_case']
        rows.append({
            'source_group_index': index,
            'side': group['side'],
            'rope_tension_per_strand_n': load['rope_tension_per_strand_n'],
            'block_reaction_factor': load['block_reaction_factor'],
            'load_imbalance_fraction': load['load_imbalance_fraction'],
            'imbalance_direction': load['imbalance_direction'],
            'stiffness_x_normalized': anisotropic[0],
            'stiffness_y_normalized': anisotropic[1],
            'stiffness_z_normalized': anisotropic[2],
            'anisotropic_max_reaction_n': anis['max_reaction_n'],
            'anisotropic_max_root_normal_stress_proxy_mpa': anis['max_root_normal_stress_proxy_mpa'],
            'equal_isotropic_max_reaction_n': equal['max_reaction_n'],
            'equal_isotropic_max_root_normal_stress_proxy_mpa': equal['max_root_normal_stress_proxy_mpa'],
            'stress_ratio_anisotropic_to_equal_isotropic': anis['max_root_normal_stress_proxy_mpa'] / max(equal['max_root_normal_stress_proxy_mpa'], 1e-12),
            'force_residual_n': anis['force_residual_n'],
            'moment_residual_nmm': anis['moment_residual_nmm'],
            'worst_tongue_id': anis['worst_tongue_id'],
            'anisotropic_reactions': anis['reactions'],
        })
        max_force_error = max(max_force_error, anis['force_residual_n'])
        max_moment_error = max(max_moment_error, anis['moment_residual_nmm'])
    worst = max(rows, key=lambda row: row['anisotropic_max_root_normal_stress_proxy_mpa'])
    worst_ratio = max(rows, key=lambda row: row['stress_ratio_anisotropic_to_equal_isotropic'])
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1',
        'status': 'VERIFIED_SHARP_TAPERED_ROOT_FLARE_ANALYTICAL_BEAM_STIFFNESS_SENSITIVITY_ONLY',
        'sources': {
            'v3_group_reaction_report': str(SOURCE.relative_to(ROOT)),
            'verified_sharp_flare_geometry_report': str(CAD_REPORT.relative_to(ROOT)),
        },
        'geometry': {
            'root_footprint_mm': list(dims_root),
            'tongue_body_footprint_mm': list(dims_body),
            'flare_z_bounds_mm': [z0, z1],
            'root_plane_z_mm': ROOT_PLANE_Z_MM,
            'load_centroid_z_mm': LOAD_CENTROID_Z_MM,
            'root_section_at_cheek_surface': section(ROOT_PLANE_Z_MM, z0, z1),
        },
        'beam_stiffness': stiffness,
        'model': {
            'type': 'Euler-Bernoulli bending compliance plus Timoshenko-style transverse shear and axial compliance, normalized to E=1.',
            'section': 'Sharp rectangular section varying linearly from the CAD root footprint to the straight tongue body.',
            'supports': 'Four simultaneously engaged 3D translational springs, each using the same geometry-derived diagonal stiffness Kx/Ky/Kz.',
            'load_wrenches': 'Existing V3 cheek-group wrenches retained unchanged across all 180 source groups.',
            'reference': 'Equal-isotropic K=I is recomputed and compared against saved V3 point-support tongue reactions.',
            'poisson_ratio_assumption': POISSON_RATIO,
            'shear_correction_assumption': SHEAR_CORRECTION,
        },
        'summary': {
            'group_count': len(rows),
            'anisotropic_max_root_normal_stress_proxy_mpa': worst['anisotropic_max_root_normal_stress_proxy_mpa'],
            'equal_isotropic_max_root_normal_stress_proxy_mpa': max(r['equal_isotropic_max_root_normal_stress_proxy_mpa'] for r in rows),
            'maximum_stress_ratio_anisotropic_to_equal_isotropic': max(r['stress_ratio_anisotropic_to_equal_isotropic'] for r in rows),
            'max_force_equilibrium_residual_n': max_force_error,
            'max_moment_equilibrium_residual_nmm': max_moment_error,
            'equal_isotropic_reproduction_error_n': baseline_reproduction_error,
        },
        'worst_anisotropic_case': worst,
        'maximum_stress_ratio_case': worst_ratio,
        'rows': rows,
        'case_count': len(rows),
        'authorizations': {
            'material_E_selected': False,
            'material_nu_verified': False,
            'actual_joint_contact_measured': False,
            'unilateral_clearance_takeup_verified': False,
            'cap_cheek_flexibility_verified': False,
            'FEA_verified': False,
            'material_capacity_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'Analytical beam-compliance model only; no FEA and no 3D root-notch stress concentration.',
            'Poisson ratio 0.30 and shear correction 5/6 are assumptions, not selected material properties.',
            'All four tongues are assumed simultaneously engaged; contact is not unilateral and clearance take-up is not modelled.',
            'Cap and cheeks are rigid in the global load-sharing system; only tongue-root compliance is represented.',
            'Existing V3 source wrenches are held fixed; the load source itself is not recalculated for the modified flare.',
            'The stress proxy is a nominal rectangular-section corner demand, not a local peak or fatigue result.',
            'No material allowable, safe operation or manufacturing release is established.',
        ],
        'outputs': {'report': str(REPORT.relative_to(ROOT)), 'csv': str(CSV.relative_to(ROOT))},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    with CSV.open('w', newline='', encoding='utf-8') as f:
        fields = [key for key in rows[0] if key != 'anisotropic_reactions']
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows([{k: v for k, v in row.items() if k in fields} for row in rows])
    print(json.dumps({
        'status': result['status'], 'geometry': result['geometry'],
        'beam_stiffness': stiffness, 'summary': result['summary'],
        'worst_case': {k: v for k, v in worst.items() if k != 'anisotropic_reactions'},
        'max_ratio_case': {k: v for k, v in worst_ratio.items() if k != 'anisotropic_reactions'},
        'outputs': result['outputs'],
    }, indent=2))


if __name__ == '__main__':
    main()
