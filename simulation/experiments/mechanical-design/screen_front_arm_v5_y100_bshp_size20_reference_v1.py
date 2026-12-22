#!/usr/bin/env python3
"""Screen Y100 packaging against a documented Bosch Rexroth BSHP size-20 reference.

The manufacturer data are transcribed from catalog R999000485/2025-11.
This is a reference-envelope screen only: no component is selected and no
bearing capacity, safety factor, or vehicle-lifting approval is calculated.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
INPUT = ROOT / 'cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1.json'
OUTPUT = ROOT / 'cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v1.json'

# Bosch Rexroth R999000485/2025-11, steel BSHP, SNS size 20 (R1622).
# Dimensions are interpreted using the manufacturer's dimension drawing:
# A = axial block length along rail travel; B+0.5 = transverse block width;
# H = block height normal to the rail mounting plane. Confirm orientation in
# the final supplier CAD/installation documentation before geometry changes.
BOSCH = {
    'manufacturer': 'Bosch Rexroth',
    'catalog': 'R999000485/2025-11',
    'family': 'BSHP high-precision ball rail systems, steel standard block',
    'block_format': 'SNS — slimline, normal, standard height',
    'block_type_reference': 'R1622, size 20 (family reference; not a complete order code)',
    'compatible_rail_family_reference': 'SNS/SNO standard ball guide rail R1605, size 20',
    'block_dimensions_mm': {'A_axial': 44.0, 'B_transverse_plus_0_5': 75.0, 'H_normal_to_mounting_face': 30.0},
    'block_mass_kg': 0.35,
    'rail': {'nominal_size_width_mm': 20.0, 'mounting_screw': 'M6', 'mounting_hole_pitch_T_mm': 60.0,
             'recommended_length_formula': 'L = n_B * T - 4 mm', 'T1_preferred_mm': 28.0,
             'T1_min_mm': 10.0, 'T1_max_mm': 50.0},
    'ratings_per_runner_block_without_ball_chain': {
        'dynamic_load_C_N': 23400.0,
        'static_load_C0_N': 29800.0,
        'dynamic_moment_Mt_Nm': 300.0,
        'static_moment_Mt0_Nm': 380.0,
        'dynamic_moment_ML_Nm': 200.0,
        'static_moment_ML0_Nm': 260.0,
        'dynamic_rating_life_basis_m': 100000.0,
    },
    'configuration_options': {
        'preload_classes': {'C0': 'no preload / clearance', 'C1': 'moderate', 'C2': 'average', 'C3': 'high'},
        'seal_codes': {'SS': 'standard seal', 'LS': 'low-friction seal', 'DS': 'double-lip seal'},
        'lubrication_note': 'Pre-lubricated as listed for this block family; maintenance/relubrication still follows the installation manual and operating conditions.',
    },
}


def main():
    raise SystemExit('SUPERSEDED: V1 transposed catalog A/B dimensions. Use screen_front_arm_v5_y100_bshp_size20_reference_v2.py instead.')
    source = json.loads(INPUT.read_text(encoding='utf-8'))
    layout = source['layout']
    pitch = float(layout['rail_center_spacing_mm'])
    rail_span = float(layout['rail_z_span_mm'][1] - layout['rail_z_span_mm'][0])
    current_yoke_y = layout['moving_yoke']['bounds_mm'][1]
    current_yoke_width = current_yoke_y[1] - current_yoke_y[0]
    current_block_y_span = float(layout['guide_blocks']['outer_dimensions_mm'][1])
    current_block_z = float(layout['guide_blocks']['outer_dimensions_mm'][2])
    current_block_bounds_z = layout['guide_blocks']['objects'][0]['bounds_mm'][2]
    current_block_center_z = (float(current_block_bounds_z[0]) + float(current_block_bounds_z[1])) / 2.0
    rail_z_min = float(layout['rail_z_span_mm'][0])
    rail_z_max = float(layout['rail_z_span_mm'][1])
    stroke = 36.0

    a = BOSCH['block_dimensions_mm']['A_axial']
    b = BOSCH['block_dimensions_mm']['B_transverse_plus_0_5']
    h = BOSCH['block_dimensions_mm']['H_normal_to_mounting_face']
    swept_axial = a + stroke
    residual_current = rail_span - swept_axial
    supplier_block_start_bounds_z = [current_block_center_z - a / 2.0, current_block_center_z + a / 2.0]
    supplier_block_end_bounds_z = [supplier_block_start_bounds_z[0] + stroke, supplier_block_start_bounds_z[1] + stroke]
    start_bottom_margin = supplier_block_start_bounds_z[0] - rail_z_min
    start_top_margin = rail_z_max - supplier_block_start_bounds_z[1]
    end_bottom_margin = supplier_block_end_bounds_z[0] - rail_z_min
    end_top_margin = rail_z_max - supplier_block_end_bounds_z[1]
    min_existing_center_margins = min(start_bottom_margin, start_top_margin, end_bottom_margin, end_top_margin)
    shift_up_to_center_swept_envelope = (end_top_margin - start_bottom_margin) / 2.0
    shifted_stowed_bounds = [supplier_block_start_bounds_z[0] + shift_up_to_center_swept_envelope, supplier_block_start_bounds_z[1] + shift_up_to_center_swept_envelope]
    shifted_full_stroke_bounds = [supplier_block_end_bounds_z[0] + shift_up_to_center_swept_envelope, supplier_block_end_bounds_z[1] + shift_up_to_center_swept_envelope]
    actual_pair_outside_span = pitch + b
    yoke_width_deficit = actual_pair_outside_span - current_yoke_width
    per_side_overhang = yoke_width_deficit / 2.0
    two_hole_rail_length = 2 * BOSCH['rail']['mounting_hole_pitch_T_mm'] - 4.0
    residual_two_hole = two_hole_rail_length - swept_axial

    report = {
        'schema_version': '1.0',
        'study': 'front_arm_v5_y100_bshp_size20_reference_v1',
        'status': 'REFERENCE_ENVELOPE_MISMATCH_REQUIRES_YOKE_AND_RAIL_LENGTH_REDESIGN',
        'source_scene_report': str(INPUT.relative_to(ROOT)),
        'manufacturer_reference': BOSCH,
        'existing_y100_concept': {
            'rail_center_spacing_mm': pitch,
            'current_rail_proxy_span_mm': rail_span,
            'current_rail_proxy_cross_section_mm': [20.0, 20.0],
            'current_guide_block_proxy_dimensions_mm': list(layout['guide_blocks']['outer_dimensions_mm']),
            'current_yoke_y_bounds_mm': current_yoke_y,
            'current_yoke_width_y_mm': current_yoke_width,
            'nominal_lift_stroke_mm': stroke,
        },
        'comparisons': {
            'block_axial_length_ratio_supplier_to_proxy': round(a / current_block_z, 6),
            'block_transverse_width_ratio_supplier_to_proxy': round(b / current_block_y_span, 6),
            'block_height_normal_ratio_supplier_to_proxy': round(h / layout['guide_blocks']['outer_dimensions_mm'][0], 6),
            'supplier_pair_outside_span_y_mm': round(actual_pair_outside_span, 6),
            'existing_yoke_width_y_mm': round(current_yoke_width, 6),
            'yoke_width_deficit_against_full_block_envelopes_mm': round(yoke_width_deficit, 6),
            'symmetric_outer_block_overhang_beyond_yoke_mm_per_side': round(per_side_overhang, 6),
            'current_rail_span_mm': round(rail_span, 6),
            'supplier_block_axial_length_mm': a,
            'lift_stroke_mm': stroke,
            'block_plus_stroke_swept_length_mm': round(swept_axial, 6),
            'existing_proxy_block_centre_z_mm': round(current_block_center_z, 6),
            'supplier_block_bounds_at_existing_stowed_centre_z_mm': [round(v, 6) for v in supplier_block_start_bounds_z],
            'supplier_block_bounds_at_existing_full_stroke_end_z_mm': [round(v, 6) for v in supplier_block_end_bounds_z],
            'existing_stowed_bottom_rail_end_margin_mm': round(start_bottom_margin, 6),
            'existing_stowed_top_rail_end_margin_mm': round(start_top_margin, 6),
            'existing_full_stroke_bottom_rail_end_margin_mm': round(end_bottom_margin, 6),
            'existing_full_stroke_top_rail_end_margin_mm': round(end_top_margin, 6),
            'minimum_rail_end_margin_with_existing_block_centre_mm': round(min_existing_center_margins, 6),
            'simple_vertical_shift_up_to_equalize_geometric_end_margins_mm': round(shift_up_to_center_swept_envelope, 6),
            'bounds_after_arithmetic_shift_stowed_mm': [round(v, 6) for v in shifted_stowed_bounds],
            'bounds_after_arithmetic_shift_full_stroke_mm': [round(v, 6) for v in shifted_full_stroke_bounds],
            'minimum_end_margin_after_arithmetic_shift_mm': round(min(start_bottom_margin + shift_up_to_center_swept_envelope, end_top_margin - shift_up_to_center_swept_envelope), 6),
            'remaining_current_rail_length_after_block_and_stroke_mm': round(residual_current, 6),
            'remaining_current_rail_end_margin_if_optimally_centered_mm_per_end': round(residual_current / 2.0, 6),
            'two_hole_recommended_rail_length_mm': round(two_hole_rail_length, 6),
            'rail_length_formula_result_nB_2': 'L = 2 * 60 - 4 = 116 mm',
            'remaining_two_hole_rail_length_after_block_and_stroke_mm': round(residual_two_hole, 6),
            'remaining_two_hole_rail_end_margin_if_centered_mm_per_end': round(residual_two_hole / 2.0, 6),
            'current_rail_length_matches_recommended_integer_hole_formula': any(
                abs(rail_span - (n * BOSCH['rail']['mounting_hole_pitch_T_mm'] - 4.0)) < 1e-6
                for n in range(1, 100)
            ),
        },
        'selection_gates': {
            'verified_service_loads_and_combinations': False,
            'load_distribution_to_each_block_defined': False,
            'equivalent_dynamic_load_and_life_calculated': False,
            'static_safety_factor_calculated': False,
            'moment_directions_mapped_to_manufacturer_axes': False,
            'block_and_rail_rigidity_reviewed': False,
            'preload_selected_from_load_and_rigidity': False,
            'accuracy_class_selected_from_alignment_requirements': False,
            'seal_and_contamination_strategy_selected': False,
            'lubrication_and_maintenance_plan_defined': False,
            'rail_mounting_surface_and_fasteners_designed': False,
            'yoke_mounting_hole_pattern_checked_against_supplier_drawing': False,
            'supplier_cad_and_current_order_code_verified': False,
            'physical_chassis_interface_measured': False,
            'independent_safety_locks_and_fall_protection_approved': False,
        },
        'authorization': {
            'Bosch_Rexroth_SNS_size20_selected': False,
            'any_rail_or_block_supplier_selected': False,
            'guide_capacity_approved_for_vehicle_lifting': False,
            'yoke_redesign_release_authorized': False,
            'fea_authorized': False,
            'manufacturing_release_authorized': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
        },
        'interpretation': [
            'The catalog block envelope is materially larger than the existing 34x34x16 mm guide-block proxy; the Y100 proxy must not be mistaken for a supplier component.',
            'At the existing stowed block centre Z=74 mm, an A=44 mm supplier block would span Z52..96 mm on a rail Z56..140 mm, protruding 4 mm past the lower rail end. At full stroke it would span Z88..132 mm, leaving 8 mm at the upper end. A pure geometric +6 mm reposition would make the end margins 2 mm/2 mm, but it would move the pivot/arm and require a full packaging re-check; it is not approved.',
            'A two-hole size-20 rail using T=60 mm and the published formula L=n_B*T-4 mm gives 116 mm for n_B=2. A 116 mm rail leaves 36 mm beyond the 80 mm block-plus-stroke swept envelope (18 mm per end if centred); actual travel stops and edge margins must follow the installation documentation.',
            'The block pair outer envelope is 175 mm across Y at 100 mm center spacing, while the existing yoke is 128 mm wide; the outer block envelopes extend 23.5 mm beyond each yoke edge if centered. A detailed fastening/interface design may change the needed support width.',
            'Load ratings are per runner block. They must not be multiplied by two without resolving load distribution, moment axes, system rigidity, mounting stiffness and combined loading.',
            'The catalog selection process requires equivalent-load calculations, static safety factor, rigidity, accuracy, preload, service life, lubrication, corrosion protection and contamination protection.',
            'The manufacturer describes ball rail systems as guidance/positioning components; their use in safety-critical applications requires explicit permission in the product documentation. The guide is not a positive service lock or independent fall-arrest device.',
        ],
        'source_document': {
            'title': 'Ball rail systems — High Precision BSHP: ball runner blocks, ball guide rails, accessories',
            'publisher': 'Bosch Rexroth AG',
            'document_number_revision': 'R999000485/2025-11',
            'official_product_page': 'https://www.boschrexroth.com/en/us/c/high-precision-ball-rail-systems-bshp/',
            'catalog_copy_examined': 'https://img.margo24.com/media/knowledge/files/BSHP_R999000485_2025_11_EN_Ball_rail_systems_High_Precision_BSHP.pdf',
            'relevant_catalog_pages': [8, 10, 12, 56, 57, 113],
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('STATUS', report['status'])
    for key in ('supplier_pair_outside_span_y_mm','existing_yoke_width_y_mm','yoke_width_deficit_against_full_block_envelopes_mm','symmetric_outer_block_overhang_beyond_yoke_mm_per_side','block_plus_stroke_swept_length_mm','remaining_current_rail_length_after_block_and_stroke_mm','two_hole_recommended_rail_length_mm','remaining_two_hole_rail_length_after_block_and_stroke_mm'):
        print(key, report['comparisons'][key])
    print('SUPPLIER_SELECTED', report['authorization']['Bosch_Rexroth_SNS_size20_selected'])
    print('REPORT', OUTPUT.relative_to(ROOT))


if __name__ == '__main__':
    main()
