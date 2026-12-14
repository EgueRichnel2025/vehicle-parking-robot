#!/usr/bin/env python3
"""Preliminary analytical screen of V7 keeper load path; not a code design or release."""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
V7_REPORT = ROOT / 'cad/reports/robot/front_arm_v7_structural_keeper_concept.json'
ACTUATOR_REPORT = ROOT / 'simulation/results/twin_rail_v2_actuator_force_screen_v1.json'
OUT_JSON = ROOT / 'simulation/results/front_arm_v7_keeper_strength_screen_v1.json'
OUT_CSV = ROOT / 'simulation/results/front_arm_v7_keeper_strength_screen_v1.csv'

v7 = json.loads(V7_REPORT.read_text(encoding='utf-8'))
act = json.loads(ACTUATOR_REPORT.read_text(encoding='utf-8'))
F_BASE = float(v7['source_basis']['design_axial_load_N'])
F_HIGH = float(act['scenarios']['interface_summary']['I1']['conservative_screen']['candidate_rated_thrust_with_service_factor_2_N'])

# Screening comparators (not substitutes for design resistances or certified material data).
S355_FY = 355.0
S355_ALLOW_NORMAL = S355_FY / 2.0
S355_ALLOW_SHEAR = S355_FY / math.sqrt(3.0) / 2.0
ISO_12_9_RP02 = 1100.0
ISO_12_9_PROOF_STRESS = 970.0
M5_STRESS_AREA = 14.2
M5_PROOF_LOAD = 13800.0
SHOULDER_D_MIN = 6.451
SHOULDER_D_MAX = 6.487
SHOULDER_D_DESIGN = SHOULDER_D_MIN
SHOULDER_SHEAR_ALLOW = 0.58 * ISO_12_9_RP02 / 2.0
SHOULDER_BEND_ALLOW = ISO_12_9_RP02 / 2.0

# V7 concept geometry, mm.
WEB_T_X = 12.0
WEB_H_Z = 16.0
WEB_SPAN = 68.0
WEB_E = 210000.0
WEB_I = WEB_H_Z * WEB_T_X**3 / 12.0
WEB_W = WEB_I / (WEB_T_X / 2.0)
TOE_FACE_WIDTH = 56.0
TOE_HEIGHT = 1.8
TOE_CONTACT_AREA = TOE_FACE_WIDTH * TOE_HEIGHT

SHOULDER_D = SHOULDER_D_DESIGN
SHOULDER_LEVER = 9.8 / 2.0
SHOULDER_AREA = math.pi * SHOULDER_D**2 / 4.0
SHOULDER_W = math.pi * SHOULDER_D**3 / 32.0
THREAD_D, THREAD_PITCH, THREAD_ENGAGEMENT = 5.0, 0.8, 9.5
THREAD_PRELOAD_FRACTION = 0.50
THREAD_PRELOAD = THREAD_PRELOAD_FRACTION * M5_PROOF_LOAD
STRAP_T = 9.8
STRAP_LENGTH = 40.0
SLOT_L = 7.2
CHEEK_T = 12.0
CHEEK_H = 24.0
CHEEK_X_LENGTH = 22.0
CHEEK_LOAD_E = 16.75
CHEEK_W = CHEEK_H * CHEEK_T**2 / 6.0
CHEEK_A = CHEEK_T * CHEEK_H
WELD_THROAT_SCREEN = 2.0
WELD_PERIMETER = 2.0 * (CHEEK_X_LENGTH + CHEEK_H)
WELD_LINE_IZ = 2.0 * (CHEEK_X_LENGTH**3 / 12.0) + 2.0 * CHEEK_H * (CHEEK_X_LENGTH/2.0)**2
WEB_GUSSET_TRANSFER_AREA = WEB_T_X * WEB_H_Z
GUSSET_STRAP_TRANSFER_AREA = 12.5 * 16.0

rows: list[dict] = []

def add(scenario, component, check, load, stress, allowable, notes):
    utilization = None if allowable is None else stress / allowable
    rows.append({
        'scenario': scenario,
        'component': component,
        'check': check,
        'load_N': round(float(load), 6),
        'stress_MPa': round(float(stress), 6),
        'allowable_MPa': None if allowable is None else round(float(allowable), 6),
        'utilization': None if utilization is None else round(float(utilization), 6),
        'screen_pass': None if utilization is None else bool(utilization <= 1.0),
        'notes': notes,
    })

scenarios = [
    ('V6_reported_load_1p229kN', F_BASE,
     'V6 V2 drag-screen basis: mu=0.30 with factor 2; old actuator sensitivity not recalibrated for final V4/V7 mass.'),
    ('prior_actuator_high_sensitivity_2p176kN', F_HIGH,
     'Prior I1 actuator sensitivity: mu=0.30, 5 deg tilt, 500 N tip lateral-load sensitivity, 2 s movement and factor 2; not a selected rating or stall limit.'),
]

# M5x0.8 ISO basic-profile internal thread stripping area approximation.
def internal_thread_shear_area(d: float, pitch: float, engagement: float) -> float:
    n = 1.0 / pitch
    d2 = d - 0.649519 * pitch
    return math.pi * n * engagement * d * (1.0 / (2.0*n) + 0.57735 * (d-d2))

thread_area = internal_thread_shear_area(THREAD_D, THREAD_PITCH, THREAD_ENGAGEMENT)
thread_capacity = thread_area * S355_ALLOW_SHEAR
thread_preload_stress = THREAD_PRELOAD / thread_area

for name, F, scenario_note in scenarios:
    # Deep transverse web: conservative full midspan point load on simply-supported 68 mm span.
    M_web = F * WEB_SPAN / 4.0
    sigma_web = M_web / WEB_W
    delta_web = F * WEB_SPAN**3 / (48.0 * WEB_E * WEB_I)
    add(name, 'V7_deep_web_12x16', 'midspan_point_load_bending', F, sigma_web, S355_ALLOW_NORMAL,
        f'{scenario_note} Simply supported over 68 mm between gusset support regions; elastic deflection={delta_web:.4f} mm. Local buckling, welds and load distribution are not modelled.')

    # Contact toe carries the liner end reaction in compression over the nominal liner face.
    toe_pressure = F / TOE_CONTACT_AREA
    add(name, 'V7_contact_toe_6p5x1p8', 'liner_face_contact_pressure', F, toe_pressure, None,
        f'{scenario_note} Assumes the entire 56 x 1.8 mm liner end face is in contact. No allowable is assigned: the flat-pad polymer contact is not qualified.')
    add(name, 'V7_contact_toe_6p5x1p8', 'steel_toe_axial_compression', F, toe_pressure, S355_ALLOW_NORMAL,
        f'{scenario_note} Same gross contact area used as a simple steel-toe compression proxy; toe root/transition stress and local buckling excluded.')

    # Load split between two shoulder screws or a one-side/full-load fault.
    for share, label in [(0.5, 'equal_two_fastener_share'), (1.0, 'single_fastener_takes_all')]:
        P = F * share
        tau_shoulder = P / SHOULDER_AREA
        sigma_bend = P * SHOULDER_LEVER / SHOULDER_W
        sigma_vm = math.sqrt(sigma_bend**2 + 3.0*tau_shoulder**2)
        add(name, 'ISO7379_M5_DS6p5_class12p9', f'shoulder_shear_{label}', P,
            tau_shoulder, SHOULDER_SHEAR_ALLOW,
            f'{scenario_note} Smooth 6.451 mm shoulder section assumed at shear plane; 12.9 Rp0.2 comparator, FOS2.')
        add(name, 'ISO7379_M5_DS6p5_class12p9', f'shoulder_cantilever_bending_{label}', P,
            sigma_bend, SHOULDER_BEND_ALLOW,
            f'{scenario_note} Shoulder overhang idealized as cantilever with 4.90 mm lever to centre of 9.8 mm cap strap; root support by tapped thread not resolved.')
        add(name, 'ISO7379_M5_DS6p5_class12p9', f'shoulder_shear_bending_von_mises_{label}', P,
            sigma_vm, SHOULDER_BEND_ALLOW,
            f'{scenario_note} Simplified von Mises interaction of shoulder bending and transverse shear; actual fillet/root geometry and fatigue excluded.')

        # Cap strap slot bearing and two-plane tear-out around the shoulder.
        bearing_area = STRAP_T * SHOULDER_D
        tau_area = 2.0 * ((STRAP_LENGTH-SLOT_L)/2.0) * STRAP_T
        add(name, 'V7_cap_side_strap_40x16x9p8', f'slot_shoulder_bearing_{label}', P,
            P/bearing_area, S355_ALLOW_NORMAL,
            f'{scenario_note} Projected bearing area=strap thickness x minimum shoulder diameter; material S355 proxy.')
        add(name, 'V7_cap_side_strap_40x16x9p8', f'slot_end_two_plane_tearout_{label}', P,
            P/tau_area, S355_ALLOW_SHEAR,
            f'{scenario_note} Two-plane shear-out using end distance (40-7.2)/2 mm; radius stress concentration and edge finish excluded.')

    # External cheek plate: full load on one cheek, including the eccentric line of action.
    sigma_direct = F / CHEEK_A
    sigma_bending = F * CHEEK_LOAD_E / CHEEK_W
    add(name, 'V7_external_cheek_22x24x12', 'direct_plus_eccentric_bending_one_cheek', F,
        sigma_direct + sigma_bending, S355_ALLOW_NORMAL,
        f'{scenario_note} One cheek takes all force; 16.75 mm line-of-action eccentricity to RHS wall weld plane. Local wall plate bending, bolt hole stress concentration and cheek prying excluded.')

    # Elastic perimeter weld-group sensitivity, not a weld size recommendation.
    q_direct = F / WELD_PERIMETER
    M_weld = F * CHEEK_LOAD_E
    q_bending = M_weld * (CHEEK_X_LENGTH/2.0) / WELD_LINE_IZ
    q_resultant = math.hypot(q_direct, q_bending)
    add(name, 'V7_cheek_to_RHS_weld_group', 'perimeter_weld_group_elastic_line_stress', F,
        q_resultant/WELD_THROAT_SCREEN, S355_ALLOW_SHEAR,
        f'{scenario_note} 22 x 24 mm perimeter and assumed 2.0 mm effective throat used only for sensitivity. Not a selected weld detail; local 4.5 mm RHS wall, distortion, code, WPS/PQR and fatigue not qualified.')

    # Average transfer stress across gusset interfaces, idealized as bonded/one-piece contact patches.
    add(name, 'V7_side_gusset_interfaces', 'deep_web_to_gusset_average_shear_one_side', F,
        F/WEB_GUSSET_TRANSFER_AREA, S355_ALLOW_SHEAR,
        f'{scenario_note} 12 x 16 mm nominal web-to-gusset transfer area; this is a bonded-section proxy, not a weld assessment.')
    add(name, 'V7_side_gusset_interfaces', 'gusset_to_strap_average_shear_one_side', F,
        F/GUSSET_STRAP_TRANSFER_AREA, S355_ALLOW_SHEAR,
        f'{scenario_note} 12.5 x 16 mm nominal overlap area; local weld/one-piece detail and fatigue not modelled.')

    # Cheek-to-RHS weld sensitivity: retain the same load path and full-load one-side case.
    # A simple net-section check around the M5 tapped hole.
    cheek_net_area = CHEEK_T * (CHEEK_X_LENGTH-5.0)
    add(name, 'V7_external_cheek_22x24x12', 'net_section_around_M5_tap_one_cheek', F,
        F/cheek_net_area, S355_ALLOW_NORMAL,
        f'{scenario_note} Simplified net section=(12 mm cheek thickness)*(22-5 mm width); no local thread stress concentration or prying.')

# Preload/thread-stripping sensitivity using 50% of the ISO 898-1:2013 M5 class 12.9 proof load.
add('preload_sensitivity_50pct_M5_proof', 'M5x0p8_internal_thread_in_S355_cheek',
    'basic_profile_internal_thread_stripping', THREAD_PRELOAD,
    thread_preload_stress, S355_ALLOW_SHEAR,
    f'ISO 898-1:2013 M5 class12.9 proof load={M5_PROOF_LOAD:.0f} N; assumed preload=50% only for sensitivity, not a torque recommendation. Internal thread shear area={thread_area:.2f} mm2; capacity comparator={thread_capacity:.0f} N. Tap runout, tolerance and bolt preload method excluded.')

# ISO 7379 head retention geometry and operating float.
head_overlap_side=(10.0-6.8)/2.0
head_overlap_end=(10.0-(7.2+2.0*0.25))/2.0
summary = {
    'schema_version': '1.0',
    'study': 'front_arm_v7_keeper_strength_screen_v1',
    'status': 'preliminary_screen_only',
    'overall_result': 'V7_CONCEPT_IMPROVES_PRIMARY_BEAM_SCREEN_BUT_REMAINS_UNQUALIFIED',
    'source_v7_report': str(V7_REPORT),
    'source_actuator_force_screen': str(ACTUATOR_REPORT),
    'load_scenarios': [
        {'id': n, 'axial_design_load_N': F, 'basis': note}
        for n, F, note in scenarios
    ],
    'material_comparators': {
        'keeper_cheek_and_strap_steel_proxy': 'S355',
        'S355_minimum_yield_MPa': S355_FY,
        'normal_allowable_Fy_over_FOS2_MPa': S355_ALLOW_NORMAL,
        'shear_allowable_Fy_over_sqrt3_over_FOS2_MPa': S355_ALLOW_SHEAR,
        'shoulder_fastener_standard': 'ISO 7379 DS6.5 / M5 x 0.8, property class 12.9 proxy',
        'shoulder_fastener_Rp0p2_min_MPa': ISO_12_9_RP02,
        'shoulder_fastener_bending_allowable_Rp0p2_over_FOS2_MPa': SHOULDER_BEND_ALLOW,
        'shoulder_fastener_shear_comparator_0p58Rp0p2_over_FOS2_MPa': SHOULDER_SHEAR_ALLOW,
        'M5_stress_area_mm2': M5_STRESS_AREA,
        'M5_class12p9_proof_load_N': M5_PROOF_LOAD,
    },
    'v7_geometry': {
        'contact_toe_X_length_Z_height_mm': [6.5, 1.8],
        'contact_toe_contact_area_mm2': TOE_CONTACT_AREA,
        'deep_web_X_thickness_Z_height_mm': [WEB_T_X, WEB_H_Z],
        'deep_web_clear_span_mm': WEB_SPAN,
        'deep_web_I_mm4': WEB_I,
        'deep_web_W_mm3': WEB_W,
        'shoulder_screw': 'ISO7379 DS6.5 / M5x0.8 / 10 mm shoulder / 9.5 mm thread / class 12.9 proxy',
        'shoulder_diameter_min_mm': SHOULDER_D_MIN,
        'shoulder_area_mm2': SHOULDER_AREA,
        'shoulder_section_modulus_mm3': SHOULDER_W,
        'shoulder_shear_plane_is_smooth_shoulder': True,
        'cap_strap_X_length_Z_height_Y_thickness_mm': [STRAP_LENGTH, 16.0, STRAP_T],
        'slot_L_by_W_mm': [SLOT_L, 6.8],
        'nominal_radial_clearance_each_side_mm': (6.8-SHOULDER_D)/2.0,
        'nominal_axial_head_clearance_mm': 10.0-STRAP_T,
        'nominal_geometric_travel_each_direction_mm': (SLOT_L-SHOULDER_D)/2.0,
        'declared_operating_outward_float_mm': 0.25,
        'minimum_head_overlap_each_side_at_nominal_mm': head_overlap_side,
        'minimum_head_end_overlap_at_operating_limit_mm': head_overlap_end,
        'cheek_X_length_Z_height_Y_thickness_mm': [CHEEK_X_LENGTH,CHEEK_H,CHEEK_T],
        'cheek_load_eccentricity_to_RHS_weld_plane_mm': CHEEK_LOAD_E,
        'assumed_weld_throat_sensitivity_mm_not_selected': WELD_THROAT_SCREEN,
    },
    'thread_screen': {
        'thread': 'M5x0.8 internal ISO metric basic profile approximation',
        'nominal_engagement_mm': THREAD_ENGAGEMENT,
        'internal_thread_shear_area_mm2': thread_area,
        'internal_thread_shear_capacity_at_S355_comparator_N': thread_capacity,
        'preload_fraction_of_M5_12p9_proof': THREAD_PRELOAD_FRACTION,
        'preload_sensitivity_N': THREAD_PRELOAD,
    },
    'head_retention_geometry': {
        'ISO7379_head_diameter_nominal_mm': 10.0,
        'slot_width_nominal_mm': 6.8,
        'slot_length_nominal_mm': 7.2,
        'operating_outward_float_mm': 0.25,
        'head_overlap_each_side_mm': head_overlap_side,
        'head_overlap_at_slot_end_each_mm': head_overlap_end,
    },
    'row_summary': {
        'total_checks': len(rows),
        'passed_checks': sum(1 for r in rows if r['screen_pass'] is True),
        'failed_checks': sum(1 for r in rows if r['screen_pass'] is False),
        'checks_without_allowable': sum(1 for r in rows if r['screen_pass'] is None),
        'overall_pass': all(r['screen_pass'] is not False for r in rows),
    },
    'rows': rows,
    'decision': [
        'V7 replaces the extremely thin 1.5 x 1.8 mm V6 stop bar with a short 6.5 x 1.8 mm contact toe and a 12 x 16 mm deep transverse web. The central point-load beam screen is materially improved.',
        'V7 uses two ISO 7379 DS6.5/M5 shoulder-screw proxies; the smooth shoulder carries the slot bearing/shear, while the M5 thread is confined to a 12 mm external cheek. The shoulder length exceeds strap thickness, preserving nominal axial float.',
        'The 2.176 kN case is still an old actuator sensitivity, not a measured or verified stall force. Actual maximum actuator thrust and stop impact must be determined before final design.',
        'The polymer liner contact pressure has no qualified allowable because the iglide G flat-pad application remains unapproved; pressure is reported without a pass/fail.',
        'The cheek perimeter weld is only a 2 mm throat sensitivity; it is not a weld design and no WPS/PQR or local RHS wall check is included.',
        'All V7 analytical rows are simplified first-order checks. Passing rows do not qualify the assembly, its fatigue life, head retention, thread engagement or the vehicle-lifting function.',
    ],
    'references': {
        'ISO_898_1_2013_current_status': 'https://www.iso.org/standard/60610.html',
        'ISO_898_1_2013_M5_proof_loads': 'https://www.iteh.fr/catalog/standards/iso/3f0eaf9a-816b-4af7-8947-0bf298edf1ec/iso-898-1-2013',
        'ISO_898_1_2013_class12p9_strength_table': 'https://www.iteh.us/catalog/standards/cen/24cb4085-b59b-4927-877a-23b00bd73724/en-iso-898-1-2013',
        'ISO_7379_DS6p5_M5_supplier_dimensions': 'https://www.jiangxinfastener.com/product/shoulder-bolts/m5-hex-socket-shoulder-screws-iso-7379-high-tensile-steel-12-9.html',
        'ISO_7379_manufacturer_tightening_torque_note': 'https://www.elesa-ganter.com/siteassets/PDF/EN/ISO%207379.pdf#page=1',
        'ISO_898_1_M5_class12p9_proof_load': 'https://www.iteh.us/catalog/standards/cen/24cb4085-b59b-4927-877a-23b00bd73724/en-iso-898-1-2013',
        'ISO_7379_M5_head_and_shoulder_dimensions': 'https://taurusfix.com/standards/iso-7379',
    },
    'limitations': [
        'S355 and ISO7379 class 12.9 are proxy grades until actual material/fastener certificates and supplier dimensional tolerances are confirmed.',
        'The ISO7379 10 mm shoulder and 9.5 mm thread lengths shown are catalogue series dimensions; exact part availability, shoulder tolerance, length tolerance and finish must be checked with the selected supplier.',
        'The 2.176 kN actuator scenario is not a verified actuator stall force or approved service envelope.',
        'The web beam assumes simply supported conditions and one central point load; local buckling, web-to-gusset welds, contact nonuniformity and residual stress are excluded.',
        'The shoulder screw bending model assumes a 4.75 mm lever to the strap load resultant and does not solve thread support, shoulder-root fillet stress concentration or fatigue.',
        'Weld throat 2.0 mm is a sensitivity assumption only; weld code, joint preparation, RHS wall local capacity, distortion and fatigue remain open.',
        'No FEA, fatigue, vibration, impact, proof load, physical prototype or vehicle test has been performed.',
    ],
}
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
OUT_JSON.write_text(json.dumps(summary, indent=2), encoding='utf-8')
with OUT_CSV.open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print('STATUS', summary['status'], summary['row_summary'])
print('LOADS_N', F_BASE, F_HIGH)
for r in rows:
    if r['scenario']=='prior_actuator_high_sensitivity_2p176kN' and r['check'] in ('midspan_point_load_bending','shoulder_shear_bending_von_mises_single_fastener_takes_all','direct_plus_eccentric_bending_one_cheek'):
        print(r['component'],r['check'],'stress_MPa',r['stress_MPa'],'util',r['utilization'],'pass',r['screen_pass'])
print('WEB_W',WEB_W,'WEB_I',WEB_I)
print('THREAD_AREA',thread_area,'THREAD_CAPACITY_N',thread_capacity,'THREAD_PRELOAD_N',THREAD_PRELOAD,'THREAD_PRELOAD_UTIL',thread_preload_stress/S355_ALLOW_SHEAR)
print('CSV_ROWS',len(rows))
print('JSON',OUT_JSON)
print('CSV',OUT_CSV)
