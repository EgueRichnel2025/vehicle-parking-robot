#!/usr/bin/env python3
"""Preliminary strength screen of V6 keeper load path. All dimensions in mm, loads in N."""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
V6_REPORT = ROOT / 'cad/reports/robot/front_arm_v6_floating_keeper_spacer_detail.json'
ACTUATOR_REPORT = ROOT / 'simulation/results/twin_rail_v2_actuator_force_screen_v1.json'
OUT_JSON = ROOT / 'simulation/results/front_arm_v6_keeper_joint_strength_screen_v1.json'
OUT_CSV = ROOT / 'simulation/results/front_arm_v6_keeper_joint_strength_screen_v1.csv'

v6 = json.loads(V6_REPORT.read_text(encoding='utf-8'))
act = json.loads(ACTUATOR_REPORT.read_text(encoding='utf-8'))
F_V6 = float(v6['source_basis']['design_axial_load_N'])
F_HIGH = float(act['scenarios']['interface_summary']['I1']['conservative_screen']['candidate_rated_thrust_with_service_factor_2_N'])

# Candidate comparators, deliberately kept separate from code-qualified design resistances.
S355_FY = 355.0
S355_ALLOW_NORMAL = S355_FY / 2.0
S355_ALLOW_SHEAR = S355_FY / math.sqrt(3.0) / 2.0
BOLT_88_FY = 640.0
BOLT_88_PROOF_STRESS = 580.0
BOLT_88_ALLOW_SHEAR = 0.58 * BOLT_88_FY / 2.0

# Geometry read from the V6 builder/scene.
BAR_SPAN = 52.0  # clear span between the inner edges of the two 18 mm connector arms
BAR_THICK_X = 1.50
BAR_HEIGHT_Z = 1.80
BAR_E = 210000.0
BAR_I = BAR_HEIGHT_Z * BAR_THICK_X**3 / 12.0
BAR_W = BAR_I / (BAR_THICK_X / 2.0)

M3_AS = 5.03
M3_PROOF = 2920.0
M3_D = 3.0
SPACER_OD = 4.0
SPACER_ID = 3.2
SPACER_LEN = 3.2
WASHER_OD = 6.0
SLOT_L = 4.7
SLOT_W = 4.2
STRAP_T = 3.0
STRAP_L = 16.0
STRAP_H = 8.0
CHEEK_T = 4.0
CHEEK_H = 12.0
CHEEK_L = 14.0
WELD_THROAT_ASSUMED = 0.70  # carried only as a sensitivity assumption; not a selected weld
WELD_PERIMETER = 2.0 * (CHEEK_L + CHEEK_H)
WELD_LINE_IZ = 1633.3333333333333  # integral(x^2 dl) for 14 x 12 mm rectangle
LOAD_ECCENTRICITY = 5.6  # cheek-to-host plane to sleeve centreline, V6 geometry

rows: list[dict] = []

def add(scenario, component, check, load, stress, allowable, notes, demand=None):
    util = stress / allowable if allowable else None
    rows.append({
        'scenario': scenario, 'component': component, 'check': check,
        'load_N': round(float(load), 6), 'stress_MPa': round(float(stress), 6),
        'allowable_MPa': round(float(allowable), 6),
        'utilization': round(float(util), 6) if util is not None else None,
        'screen_pass': bool(util is not None and util <= 1.0),
        'notes': notes,
    })

scenarios = [
    ('V6_reported_load_1p229kN', F_V6, 'V6 V2 drag screen: mu=0.30 with factor 2; not actuator stall rating.'),
    ('prior_actuator_high_sensitivity_2p176kN', F_HIGH, 'Prior I1 scenario: mu=0.30, 5 deg, 500 N lateral sensitivity, 2 s, then service factor 2; not a selected actuator rating.'),
]

for name, F, scenario_note in scenarios:
    # Cap crossbar: simply supported between inner faces of connector arms.
    M_udl = F * BAR_SPAN / 8.0
    sig_udl = M_udl / BAR_W
    delta_udl = 5.0 * (F / BAR_SPAN) * BAR_SPAN**4 / (384.0 * BAR_E * BAR_I)
    M_point = F * BAR_SPAN / 4.0
    sig_point = M_point / BAR_W
    delta_point = F * BAR_SPAN**3 / (48.0 * BAR_E * BAR_I)
    add(name, 'cap_crossbar_1p5x1p8', 'bending_uniform_load_over_clear_span', F, sig_udl, S355_ALLOW_NORMAL,
        f'{scenario_note} Simply-supported beam idealization, 52 mm clear span, uniformly distributed load over that span; delta={delta_udl:.3f} mm.')
    add(name, 'cap_crossbar_1p5x1p8', 'bending_midspan_point_load_sensitivity', F, sig_point, S355_ALLOW_NORMAL,
        f'{scenario_note} Same 52 mm span, full load concentrated at midspan; delta={delta_point:.3f} mm.')

    # Two M3 screws: ideal equal share and adverse full load on one fastener.
    for share, label in [(0.5, 'equal_two_fastener_share'), (1.0, 'single_fastener_takes_all')]:
        P = F * share
        add(name, 'M3x8_class8p8', f'bolt_shear_{label}', P, P / M3_AS, BOLT_88_ALLOW_SHEAR,
            f'{scenario_note} Single-shear comparator; does not include simultaneous preload/bending interaction.')

    # Stand-off spacer as short simply-supported tubular beam between cheek and washer.
    A_ring = math.pi / 4.0 * (SPACER_OD**2 - SPACER_ID**2)
    I_ring = math.pi / 64.0 * (SPACER_OD**4 - SPACER_ID**4)
    W_ring = I_ring / (SPACER_OD / 2.0)
    for share, label in [(0.5, 'equal_two_spacer_share'), (1.0, 'single_spacer_takes_all')]:
        P = F * share
        M_sp = P * SPACER_LEN / 4.0
        add(name, 'M3_spacer_OD4_ID3p2', f'spacer_bending_{label}', P, M_sp / W_ring, S355_ALLOW_NORMAL,
            f'{scenario_note} Short-span simply-supported tube model with central transverse load; material assumed S355 proxy.')
        add(name, 'M3_spacer_OD4_ID3p2', f'spacer_slot_end_bearing_{label}', P, P / (STRAP_T * SPACER_OD), S355_ALLOW_NORMAL,
            f'{scenario_note} Projected slot bearing area = strap thickness x sleeve OD; cap strap material assumed S355 proxy.')

    # Single cheek takes all load: axial section stress plus eccentric bending.
    cheek_A = CHEEK_T * CHEEK_H
    cheek_W = CHEEK_H * CHEEK_T**2 / 6.0
    cheek_direct = F / cheek_A
    cheek_bend = F * LOAD_ECCENTRICITY / cheek_W
    add(name, '4mm_host_side_cheek', 'combined_direct_plus_eccentric_bending_single_cheek', F,
        cheek_direct + cheek_bend, S355_ALLOW_NORMAL,
        f'{scenario_note} Conservative one-cheek load; e={LOAD_ECCENTRICITY:.1f} mm from host-wall weld plane to spacer axis.')

    # Weld group around the 14 x 12 mm cheek footprint; throat remains an assumption.
    q_direct = F / WELD_PERIMETER
    M_weld = F * LOAD_ECCENTRICITY
    q_bend = M_weld * (CHEEK_L / 2.0) / WELD_LINE_IZ
    q_res = math.hypot(q_direct, q_bend)
    add(name, 'cheek_to_RHS_perimeter_weld', 'elastic_weld_group_line_stress', F,
        q_res / WELD_THROAT_ASSUMED, S355_ALLOW_SHEAR,
        f'{scenario_note} 14x12 mm perimeter, assumed effective throat 0.70 mm only for sensitivity; no WPS/code selection.')

    # Strap slot end tear-out (two shear planes) with all load on one strap.
    end_distance = (STRAP_L - SLOT_L) / 2.0
    tear_area = 2.0 * end_distance * STRAP_T
    add(name, '3mm_cap_side_strap', 'slot_end_tearout_single_strap', F, F / tear_area, S355_ALLOW_SHEAR,
        f'{scenario_note} Two-plane shear-out idealization; end distance={end_distance:.2f} mm, slot-end radius/stress concentration excluded.')

# Clamp-stack checks for the existing M3x8 + 3.2 mm sleeve + 0.8 mm washer.
M3_PRELOAD_50PCT_PROOF = 0.50 * M3_PROOF
spacer_area = math.pi / 4.0 * (SPACER_OD**2 - SPACER_ID**2)
spacer_comp = M3_PRELOAD_50PCT_PROOF / spacer_area
add('preload_sensitivity_50pct_M3_proof', 'M3_spacer_OD4_ID3p2', 'spacer_axial_compression', M3_PRELOAD_50PCT_PROOF,
    spacer_comp, S355_ALLOW_NORMAL,
    'Illustrative preload = 50% of M3 class 8.8 proof load; not a torque recommendation. S355 proxy compression comparator.')

# Basic-profile M3x0.5 internal-thread stripping sensitivity, 4 mm nominal engagement.
def thread_strip_areas(d: float, pitch: float, engagement: float) -> tuple[float, float]:
    n = 1.0 / pitch
    D1 = d - 1.082532 * pitch
    d2 = d - 0.649519 * pitch
    external = math.pi * n * engagement * D1 * (1.0 / (2.0*n) + 0.57735*(d2-D1))
    internal = math.pi * n * engagement * d * (1.0 / (2.0*n) + 0.57735*(d-d2))
    return external, internal

m3_ext_area, m3_int_area = thread_strip_areas(3.0, 0.5, 4.0)
m3_thread_capacity = m3_int_area * S355_ALLOW_SHEAR
add('preload_sensitivity_50pct_M3_proof', '4mm_tapped_S355_cheek', 'basic_profile_internal_thread_stripping', M3_PRELOAD_50PCT_PROOF,
    M3_PRELOAD_50PCT_PROOF / m3_int_area, S355_ALLOW_SHEAR,
    f'Basic-profile approximation, M3x0.5, 4.0 mm nominal engagement; internal shear area={m3_int_area:.2f} mm2, capacity={m3_thread_capacity:.0f} N; thread class/tap runout/tolerances excluded.')

summary = {
    'schema_version': '1.0',
    'study': 'front_arm_v6_keeper_joint_strength_screen_v1',
    'status': 'preliminary_screen_only_not_passed',
    'overall_result': 'V6_existing_keeper_load_path_not_structurally_acceptable_under_screened_loads',
    'source_v6_report': str(V6_REPORT),
    'source_actuator_force_screen': str(ACTUATOR_REPORT),
    'load_scenarios': [
        {'id': n, 'axial_design_load_N': F, 'basis': note}
        for n, F, note in scenarios
    ],
    'material_comparators': {
        'keeper_and_cheek_steel_proxy': 'S355',
        'S355_yield_MPa': S355_FY,
        'normal_allowable_Fy_over_FOS2_MPa': S355_ALLOW_NORMAL,
        'shear_allowable_Fy_over_sqrt3_over_FOS2_MPa': S355_ALLOW_SHEAR,
        'bolt_property_class': '8.8',
        'bolt_minimum_yield_assumed_MPa': BOLT_88_FY,
        'bolt_proof_stress_MPa': BOLT_88_PROOF_STRESS,
        'bolt_single_shear_comparator_0p58Fy_over_FOS2_MPa': BOLT_88_ALLOW_SHEAR,
    },
    'v6_geometry': {
        'crossbar_section_X_by_Z_mm': [BAR_THICK_X, BAR_HEIGHT_Z],
        'crossbar_clear_span_between_connector_arms_mm': BAR_SPAN,
        'crossbar_Iz_mm4': BAR_I,
        'crossbar_Wz_mm3': BAR_W,
        'bolt': '2 x M3x8 class 8.8 proxy',
        'M3_tensile_stress_area_mm2': M3_AS,
        'M3_proof_load_N': M3_PROOF,
        'spacer_OD_ID_length_mm': [SPACER_OD, SPACER_ID, SPACER_LEN],
        'spacer_annular_area_mm2': spacer_area,
        'spacer_I_mm4': I_ring,
        'spacer_W_mm3': W_ring,
        'strap_X_length_Z_height_thickness_mm': [STRAP_L, STRAP_H, STRAP_T],
        'slot_L_by_W_mm': [SLOT_L, SLOT_W],
        'cheek_X_by_Z_by_Y_mm': [CHEEK_L, CHEEK_H, CHEEK_T],
        'cheek_load_eccentricity_mm': LOAD_ECCENTRICITY,
        'assumed_weld_effective_throat_mm_not_selected': WELD_THROAT_ASSUMED,
    },
    'thread_screen': {
        'M3x0p5_basic_profile_nominal_engagement_mm': 4.0,
        'external_thread_shear_area_mm2': m3_ext_area,
        'internal_thread_shear_area_mm2': m3_int_area,
        'internal_thread_shear_capacity_at_S355_comparator_N': m3_thread_capacity,
        'method_note': 'Basic ISO metric thread profile approximation based on published thread stripping area equations; no ISO 965 tolerance dimensions, tap runout or actual thread inspection.',
    },
    'row_summary': {
        'total_checks': len(rows),
        'passed_checks': sum(1 for r in rows if r['screen_pass']),
        'failed_checks': sum(1 for r in rows if not r['screen_pass']),
        'overall_pass': all(r['screen_pass'] for r in rows),
    },
    'rows': rows,
    'decision': [
        'The V6 1.5 x 1.8 mm crossbar is grossly under-sized as a load-bearing stop: even the uniformly distributed 1.229 kN case exceeds the S355/FOS2 comparator by orders of magnitude.',
        'The V6 OD4/ID3.2 spacer is weak in bending for a one-sided load and in axial compression under the illustrative 50% proof preload.',
        'A single M3 may exceed the chosen shear comparator if it attracts the full axial load; direct reliance on the fastener as the lateral stop is not acceptable.',
        'The 4 mm cheek has insufficient section margin when one cheek takes the full eccentric load; load-sharing is not guaranteed by the current CAD.',
        'The V2 actuator high-sensitivity screen is 2.176 kN, above the 1.229 kN V6 basis. Neither is an actuator stall rating; the actual stall/limit force is still unknown.',
        'The current V6 detail is not structurally qualified and must not be treated as a load-rated positive stop or used for vehicle lifting.',
    ],
    'references': {
        'ISO_898_1_2013_proof_loads': 'https://cdn.standards.iteh.ai/samples/60610/e211f7b6697643f192d041ceceb1f2be/ISO-898-1-2013.pdf#page=15',
        'S355_plate_mechanical_properties': 'https://ucpcdn.thyssenkrupp.com/_legacy/UCPthyssenkruppBAMaterialsSchulte/assets.files/content/pdf/leistungserklaerungen/04_walzstahl-flachprodukte/walzstahlflach_marcegaglia_s355j2_en.pdf#page=2',
        'thread_stripping_equations': 'https://www.reliablefastener.org/wp-content/uploads/2020/06/124894297-Asme-b1-13M-2005.pdf#page=61',
        'thread_stripping_background': 'https://dcc.ligo.org/public/0048/C960964/000/C960964-01-V%20%28Att.3-Part%202%29.pdf#page=111',
    },
    'limitations': [
        'The V2 actuator reaction study uses a steel-proxy mass basis and excludes actuators, cables, fasteners and weld metal; it is not recalibrated for final V4/V6 mass.',
        'The 2.176 kN case is a sensitivity target from mu=0.30, 5 degree tilt, 500 N tip side-load sensitivity and 2 s movement; it is not a verified operating envelope or stall setting.',
        'Crossbar is represented as a simply supported beam between connector arms; actual cap/connector weld and contact distribution are unknown.',
        'The spacer beam model is simply supported between cheek and washer; local contact, sleeve-to-cheek bearing, screw bending and washer prying are not captured.',
        'S355 and class 8.8 values are proxies until material certificates and fastener lot data are available.',
        'Weld throat 0.70 mm is an assumed sensitivity value, not a weld recommendation or a qualified WPS/PQR.',
        'No fatigue, vibration, impact, buckling, FEA, proof test, prototype or vehicle test is included.',
    ],
}
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
OUT_JSON.write_text(json.dumps(summary, indent=2), encoding='utf-8')
with OUT_CSV.open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print('STATUS', summary['status'])
print('LOADS_N', F_V6, F_HIGH)
for r in rows:
    if r['scenario'] == 'V6_reported_load_1p229kN' and r['check'] in ('bending_uniform_load_over_clear_span','bending_midspan_point_load_sensitivity','spacer_bending_single_spacer_takes_all','spacer_axial_compression','combined_direct_plus_eccentric_bending_single_cheek'):
        print(r['component'], r['check'], 'stress_MPa', r['stress_MPa'], 'util', r['utilization'], 'pass', r['screen_pass'])
print('CSV_ROWS', len(rows))
print('JSON', OUT_JSON)
print('CSV', OUT_CSV)
