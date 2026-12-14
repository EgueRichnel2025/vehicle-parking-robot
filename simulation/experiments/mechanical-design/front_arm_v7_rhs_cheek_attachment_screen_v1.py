#!/usr/bin/env python3
"""First-order geometry and load-introduction screen for the V7 cheek/RHS joint.

This is deliberately not a weld-code design or local-shell qualification.
All dimensions are mm, forces N, moments N.mm and stresses MPa.
"""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
V7_CAD = ROOT / 'cad/reports/robot/front_arm_v7_structural_keeper_concept.json'
V7_STRENGTH = ROOT / 'simulation/results/front_arm_v7_keeper_strength_screen_v1.json'
ACTUATOR = ROOT / 'simulation/results/twin_rail_v2_actuator_force_screen_v1.json'
OUT_JSON = ROOT / 'simulation/results/front_arm_v7_rhs_cheek_attachment_screen_v1.json'
OUT_CSV = ROOT / 'simulation/results/front_arm_v7_rhs_cheek_attachment_screen_v1.csv'

cad = json.loads(V7_CAD.read_text(encoding='utf-8'))
strength = json.loads(V7_STRENGTH.read_text(encoding='utf-8'))
actuator = json.loads(ACTUATOR.read_text(encoding='utf-8'))

# Host RHS and cheek positions are taken from the V7 builder, checked against its report.
HOST_W, HOST_H, HOST_T = map(float, cad['source_basis']['host_section_mm'])
CHEEK_X_LENGTH = 22.0
CHEEK_Z_HEIGHT = 24.0
CHEEK_Z_CENTER = 44.5
CHEEK_T = float(cad['keeper']['cheek_thickness_mm'])
STRAP_T = 9.5  # V7 builder geometry; the moving strap's load resultant is at its mid-thickness.
WELD_THROAT_SENSITIVITY = 2.0  # assumed only; not a selected size or code-compliant detail.

F_BASE = float(cad['source_basis']['design_axial_load_N'])
F_HIGH = float(actuator['scenarios']['interface_summary']['I1']['conservative_screen']['candidate_rated_thrust_with_service_factor_2_N'])
SCENARIOS = [
    ('V6_reported_load_1p229kN', F_BASE,
     'Legacy V2 drag-screen basis, mu=0.30 and factor 2; not recalibrated for final V7 moving mass.'),
    ('prior_actuator_high_sensitivity_2p176kN', F_HIGH,
     'Legacy I1 sensitivity, mu=0.30, slope 5 deg, hypothetical 500 N lateral tip load, 2 s travel and factor 2; not a measured actuator stall or limit force.'),
]

# Geometry of the flat RHS side panel. The top/bottom roof plates are omitted from
# the V7 cutaway. The flat side-wall face runs from -(H/2-T) to +(H/2-T).
SIDE_WALL_FLAT_Z_MIN = -(HOST_H / 2.0 - HOST_T)
SIDE_WALL_FLAT_Z_MAX = +(HOST_H / 2.0 - HOST_T)
CHEEK_Z_MIN = CHEEK_Z_CENTER - CHEEK_Z_HEIGHT / 2.0
CHEEK_Z_MAX = CHEEK_Z_CENTER + CHEEK_Z_HEIGHT / 2.0
CHEEK_X_MIN = 3.0
CHEEK_X_MAX = CHEEK_X_MIN + CHEEK_X_LENGTH
FLAT_OVERLAP_Z_MIN = max(CHEEK_Z_MIN, SIDE_WALL_FLAT_Z_MIN)
FLAT_OVERLAP_Z_MAX = min(CHEEK_Z_MAX, SIDE_WALL_FLAT_Z_MAX)
FLAT_OVERLAP_H = max(0.0, FLAT_OVERLAP_Z_MAX - FLAT_OVERLAP_Z_MIN)
FLAT_OVERLAP_AREA = CHEEK_X_LENGTH * FLAT_OVERLAP_H
CHEEK_HEIGHT_ABOVE_FLAT_WALL = max(0.0, CHEEK_Z_MAX - SIDE_WALL_FLAT_Z_MAX)
PATCH_Z_CENTRE = (FLAT_OVERLAP_Z_MIN + FLAT_OVERLAP_Z_MAX) / 2.0
LOAD_Z = CHEEK_Z_CENTER
IN_PLANE_ECCENTRICITY_Z = LOAD_Z - PATCH_Z_CENTRE
# Screw/strap load resultant is 12 mm cheek thickness + half 9.5 mm strap
# beyond the RHS outer wall plane, matching the V7 strength-screen lever.
OUT_OF_PLANE_ECCENTRICITY_Y = CHEEK_T + STRAP_T / 2.0

# Rectangle-line weld-group surrogate around only the side-wall overlap patch.
# This does not imply that this perimeter is physically accessible or selected.
b = CHEEK_X_LENGTH
h = FLAT_OVERLAP_H
perimeter = 2.0 * (b + h)
r_max = math.hypot(b / 2.0, h / 2.0)
# Polar line integral int(r^2 ds), rectangle perimeter, centroid at patch centre.
J_line = b**3 / 6.0 + b * h**2 / 2.0 + h**3 / 6.0 + b**2 * h / 2.0
# int(x^2 ds), used for linear normal stress from the out-of-plane moment about Z.
I_z_line = b**3 / 6.0 + h * b**2 / 2.0

# Legacy full-cheek weld group from the earlier V7 screen, retained only to show
# how the assumption changes when the unavailable 24 mm face height is counted.
legacy_perimeter = 2.0 * (CHEEK_X_LENGTH + CHEEK_Z_HEIGHT)
legacy_Iz = (2.0 * CHEEK_X_LENGTH**3 / 12.0
             + 2.0 * CHEEK_Z_HEIGHT * (CHEEK_X_LENGTH / 2.0)**2)

# Global, idealized closed thin-walled RHS response after the load has spread
# into the full section. This cannot resolve local load introduction at the cheek.
SIDE_WALL_AXIAL_AREA = HOST_T * (HOST_H - 2.0 * HOST_T)
MIDLINE_B = HOST_W - HOST_T
MIDLINE_H = HOST_H - HOST_T
MIDLINE_ENCLOSED_AREA = MIDLINE_B * MIDLINE_H

rows: list[dict] = []
for scenario, F, basis in SCENARIOS:
    # The 22 x 7 mm actual flat-face overlap surrogate.
    q_direct = F / perimeter
    moment_in_plane = F * IN_PLANE_ECCENTRICITY_Z
    q_torsion_max = moment_in_plane * r_max / J_line
    # Conservative scalar bound: direct line shear plus maximum torsional line shear.
    q_shear_bound = q_direct + q_torsion_max
    moment_out_of_plane = F * OUT_OF_PLANE_ECCENTRICITY_Y
    q_normal_max = moment_out_of_plane * (b / 2.0) / I_z_line
    tau_weld_indicator = q_shear_bound / WELD_THROAT_SENSITIVITY
    sigma_weld_indicator = q_normal_max / WELD_THROAT_SENSITIVITY
    vm_weld_indicator = math.sqrt(sigma_weld_indicator**2 + 3.0 * tau_weld_indicator**2)
    rows.append({
        'scenario': scenario,
        'component': 'V7_cheek_to_RHS_actual_flat_overlap_surrogate',
        'check': 'rectangular_22x7_weld_group_indicator_not_code_check',
        'load_N': round(F, 6),
        'effective_throat_assumed_mm': WELD_THROAT_SENSITIVITY,
        'flat_overlap_perimeter_mm': round(perimeter, 6),
        'direct_line_shear_N_per_mm': round(q_direct, 6),
        'in_plane_moment_Nmm': round(moment_in_plane, 6),
        'max_torsional_line_shear_N_per_mm': round(q_torsion_max, 6),
        'out_of_plane_moment_Nmm': round(moment_out_of_plane, 6),
        'max_normal_line_force_N_per_mm': round(q_normal_max, 6),
        'weld_shear_indicator_MPa': round(tau_weld_indicator, 6),
        'weld_normal_indicator_MPa': round(sigma_weld_indicator, 6),
        'weld_von_mises_indicator_MPa': round(vm_weld_indicator, 6),
        'allowable_MPa': None,
        'screen_pass': None,
        'notes': basis + ' Assumes a rectangular perimeter around the 22 x 7 mm flat-wall overlap, a 2 mm effective throat, elastic line-weld distribution and full force on one cheek. Not an AWS/EN weld-code check; roof-edge contact, local wall bending, weld access, base-metal failure and fatigue are unresolved.'
    })

    # Historical optimistic full 22 x 24 mm weld group, same geometric load eccentricity.
    qd_legacy = F / legacy_perimeter
    qn_legacy = F * OUT_OF_PLANE_ECCENTRICITY_Y * (CHEEK_X_LENGTH / 2.0) / legacy_Iz
    tau_legacy = qd_legacy / WELD_THROAT_SENSITIVITY
    sigma_legacy = qn_legacy / WELD_THROAT_SENSITIVITY
    vm_legacy = math.sqrt(sigma_legacy**2 + 3.0 * tau_legacy**2)
    rows.append({
        'scenario': scenario,
        'component': 'V7_cheek_to_RHS_legacy_full_face_assumption',
        'check': 'full_22x24_perimeter_optimistic_reference_only',
        'load_N': round(F, 6),
        'effective_throat_assumed_mm': WELD_THROAT_SENSITIVITY,
        'flat_overlap_perimeter_mm': round(legacy_perimeter, 6),
        'direct_line_shear_N_per_mm': round(qd_legacy, 6),
        'in_plane_moment_Nmm': 0.0,
        'max_torsional_line_shear_N_per_mm': 0.0,
        'out_of_plane_moment_Nmm': round(moment_out_of_plane, 6),
        'max_normal_line_force_N_per_mm': round(qn_legacy, 6),
        'weld_shear_indicator_MPa': round(tau_legacy, 6),
        'weld_normal_indicator_MPa': round(sigma_legacy, 6),
        'weld_von_mises_indicator_MPa': round(vm_legacy, 6),
        'allowable_MPa': None,
        'screen_pass': None,
        'notes': basis + ' Retained only as the former full 22 x 24 mm weld-group assumption; it is not supported by flat side-wall overlap geometry and is not a design result.'
    })

    # Global longitudinal stress in one flat side wall if it alone carries F.
    global_axial = F / SIDE_WALL_AXIAL_AREA
    rows.append({
        'scenario': scenario,
        'component': 'host_RHS_flat_side_wall_global_membrane',
        'check': 'one_side_wall_full_axial_force_uniform_distribution',
        'load_N': round(F, 6),
        'effective_throat_assumed_mm': None,
        'flat_overlap_perimeter_mm': None,
        'direct_line_shear_N_per_mm': None,
        'in_plane_moment_Nmm': None,
        'max_torsional_line_shear_N_per_mm': None,
        'out_of_plane_moment_Nmm': None,
        'max_normal_line_force_N_per_mm': None,
        'weld_shear_indicator_MPa': None,
        'weld_normal_indicator_MPa': None,
        'weld_von_mises_indicator_MPa': round(global_axial, 6),
        'allowable_MPa': None,
        'screen_pass': None,
        'notes': basis + f' Uniform longitudinal membrane stress F/[4.5 x {HOST_H-2*HOST_T:.1f} mm] after load spreads over the full flat side wall. Global idealization only; no local concentration or shell buckling.'
    })

    # Bredt thin-walled closed-cell torsion estimate from the same eccentricity.
    torque = F * OUT_OF_PLANE_ECCENTRICITY_Y
    shear_flow = torque / (2.0 * MIDLINE_ENCLOSED_AREA)
    global_torsion_tau = shear_flow / HOST_T
    rows.append({
        'scenario': scenario,
        'component': 'host_RHS_closed_section_global_torsion',
        'check': 'Bredt_thin_wall_torsion_after_full_section_load_spread',
        'load_N': round(F, 6),
        'effective_throat_assumed_mm': None,
        'flat_overlap_perimeter_mm': None,
        'direct_line_shear_N_per_mm': None,
        'in_plane_moment_Nmm': None,
        'max_torsional_line_shear_N_per_mm': round(shear_flow, 6),
        'out_of_plane_moment_Nmm': round(torque, 6),
        'max_normal_line_force_N_per_mm': None,
        'weld_shear_indicator_MPa': None,
        'weld_normal_indicator_MPa': None,
        'weld_von_mises_indicator_MPa': round(global_torsion_tau, 6),
        'allowable_MPa': None,
        'screen_pass': None,
        'notes': basis + f' Idealized closed, uniform-thickness RHS; midline enclosed area={MIDLINE_ENCLOSED_AREA:.1f} mm2. Applies only after torque is distributed around the closed cell; does not qualify the local 4.5 mm wall or cheek attachment.'
    })

summary = {
    'schema_version': '1.0',
    'study': 'front_arm_v7_rhs_cheek_attachment_screen_v1',
    'status': 'geometry_and_first_order_load_path_screen_only',
    'decision': 'LEGACY_FULL_PERIMETER_WELD_ASSUMPTION_NOT_SUPPORTED_BY_FLAT_SIDEWALL_OVERLAP; LOCAL_RHS_WALL_AND_WELD_REMAIN_UNQUALIFIED',
    'source_reports': {
        'v7_cad': str(V7_CAD),
        'v7_strength': str(V7_STRENGTH),
        'actuator_sensitivity': str(ACTUATOR),
    },
    'geometry': {
        'host_RHS_outer_W_H_t_mm': [HOST_W, HOST_H, HOST_T],
        'flat_side_wall_Z_range_mm': [SIDE_WALL_FLAT_Z_MIN, SIDE_WALL_FLAT_Z_MAX],
        'cheek_X_range_mm': [CHEEK_X_MIN, CHEEK_X_MAX],
        'cheek_Z_range_mm': [CHEEK_Z_MIN, CHEEK_Z_MAX],
        'cheek_X_by_Z_mm': [CHEEK_X_LENGTH, CHEEK_Z_HEIGHT],
        'flat_side_wall_overlap_X_by_Z_mm': [CHEEK_X_LENGTH, FLAT_OVERLAP_H],
        'flat_side_wall_overlap_area_mm2': FLAT_OVERLAP_AREA,
        'flat_side_wall_overlap_fraction_of_cheek_height': FLAT_OVERLAP_H / CHEEK_Z_HEIGHT,
        'cheek_height_above_flat_side_wall_mm': CHEEK_HEIGHT_ABOVE_FLAT_WALL,
        'flat_overlap_patch_Z_centre_mm': PATCH_Z_CENTRE,
        'load_line_Z_mm': LOAD_Z,
        'in_plane_eccentricity_to_patch_centroid_mm': IN_PLANE_ECCENTRICITY_Z,
        'out_of_plane_eccentricity_from_RHS_outer_wall_mm': OUT_OF_PLANE_ECCENTRICITY_Y,
        'actual_flat_overlap_rectangular_perimeter_mm': perimeter,
        'legacy_full_cheek_perimeter_mm': legacy_perimeter,
        'effective_weld_throat_sensitivity_mm_not_selected': WELD_THROAT_SENSITIVITY,
        'flat_overlap_warning': 'Only 7 mm of the 24 mm cheek height overlaps the flat side-wall panel in the current V7 geometry. The RHS roof is hidden in the cutaway; its edge/corner contribution is not modelled. A full 22 x 24 mm perimeter weld is therefore not justified by the flat-wall contact geometry.'
    },
    'global_RHS_idealization': {
        'one_flat_side_wall_area_mm2': SIDE_WALL_AXIAL_AREA,
        'closed_cell_midline_dimensions_mm': [MIDLINE_B, MIDLINE_H],
        'closed_cell_midline_area_mm2': MIDLINE_ENCLOSED_AREA,
        'assumption': 'closed RHS with uniform 4.5 mm wall, load already spread into the full section',
    },
    'load_scenarios': [
        {'id': name, 'axial_design_load_N': F, 'basis': basis}
        for name, F, basis in SCENARIOS
    ],
    'rows': rows,
    'limitations': [
        'The 2.176 kN value is an old actuator sensitivity, not verified rated thrust, stall force or stop-impact force.',
        'The 22 x 7 mm patch is the flat side-wall overlap only. Actual roof-edge and corner contact are not represented because the V7 cutaway omits the RHS roof.',
        'A 2 mm effective weld throat is a sensitivity only; no process, electrode/filler, weld size, joint preparation, weld access, WPS/PQR, welder qualification or inspection level is selected.',
        'The linear weld-group results are indicators, not AWS D1.1 or EN 1993-1-8 design resistances. No weld-metal strength or direction-specific code interaction has been established.',
        'Global RHS membrane and Bredt torsion estimates assume the load has spread over the closed section. They do not resolve local wall bending, yielding, crippling, shear lag, corner effects, residual stress or fatigue around the cheek.',
        'Actual RHS corner radii, seam location, material grade, thickness tolerance, corrosion allowance and manufacturer profile data are unknown.',
        'No FEA, shell model, fatigue assessment, proof test, physical prototype or vehicle test has been performed.',
    ],
    'next_design_action': 'Develop an independent load-spreading saddle/doubler concept that engages both the side wall and top wall of the closed RHS, then validate exact fit, service/tool access, clearances, weld preparation and local shell stresses. Do not resize the existing cheek weld from this screen alone.',
    'references': {
        'AWS_D1_1_2025_scope': 'https://www.aws.org/standards-and-publications/codes-and-standards/d1-1/',
        'AWS_D1_1_2025_web_preview': 'https://pubs.aws.org/Download_PDFS/D1.1-D1.1M-2025WebPV.pdf',
    },
}
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
OUT_JSON.write_text(json.dumps(summary, indent=2), encoding='utf-8')
with OUT_CSV.open('w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print('STATUS', summary['status'])
print('FLAT_SIDEWALL_OVERLAP_MM', f'{CHEEK_X_LENGTH:.1f} x {FLAT_OVERLAP_H:.1f}')
print('CHEEK_HEIGHT_NOT_OVERLAPPING_FLAT_WALL_MM', f'{CHEEK_HEIGHT_ABOVE_FLAT_WALL:.1f}')
print('ACTUAL_PATCH_PERIMETER_MM', f'{perimeter:.1f}')
print('LEGACY_FULL_FACE_PERIMETER_MM', f'{legacy_perimeter:.1f}')
for row in rows:
    if row['component'] == 'V7_cheek_to_RHS_actual_flat_overlap_surrogate':
        print(row['scenario'], 'tau_ind', row['weld_shear_indicator_MPa'],
              'sigma_ind', row['weld_normal_indicator_MPa'],
              'VM_ind', row['weld_von_mises_indicator_MPa'])
    elif row['component'] == 'host_RHS_flat_side_wall_global_membrane':
        print(row['scenario'], 'global_wall_membrane_MPa', row['weld_von_mises_indicator_MPa'])
    elif row['component'] == 'host_RHS_closed_section_global_torsion':
        print(row['scenario'], 'global_closed_RHS_torsion_MPa', row['weld_von_mises_indicator_MPa'])
print('RESULT_JSON', OUT_JSON)
print('RESULT_CSV', OUT_CSV)
