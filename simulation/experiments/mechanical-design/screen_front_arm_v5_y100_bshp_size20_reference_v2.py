#!/usr/bin/env python3
"""Corrected Y100 dimensional screen for Bosch Rexroth BSHP SNS size 20.

Uses the 2025-11 catalog's orthographic dimension convention:
A = transverse width, B+0.5 = axial block length, H = height normal to
mounting face. No supplier CAD file or exact order code is selected.
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
INPUT = ROOT / 'cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1.json'
OUTPUT = ROOT / 'cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v2.json'

BOSCH = {
    'manufacturer': 'Bosch Rexroth',
    'catalog': 'R999000485/2025-11',
    'family': 'BSHP high-precision ball rail systems, steel standard block',
    'block_format': 'SNS — slimline, normal, standard height',
    'block_family_reference': 'R1622, size 20 (not a complete material number)',
    'compatible_rail_family_reference': 'SNS/SNO standard steel guide rail R1605, size 20',
    'dimension_convention_from_orthographic_drawing': {
        'A_mm': 44.0,
        'B_plus_0_5_mm': 75.0,
        'B_upper_envelope_mm': 75.5,
        'H_mm': 30.0,
        'interpretation': {
            'A': 'overall transverse width in the block end view; map to Y for the current pair layout only as a packaging assumption',
            'B_plus_0_5': 'overall longitudinal block length in the side view; follows rail axis Z',
            'H': 'height normal to the rail/block mounting face; map to X for the provisional common mounting-plane assumption',
        },
        'drawing_mapping_status': 'PROVISIONAL_COORDINATE_MAPPING_TO_Y100_NOT_A_SUPPLIER_CAD_ASSEMBLY',
    },
    'block_mass_kg': 0.35,
    'block_attachment_thread_S2': 'M5',
    'rail': {
        'nominal_profile_size_mm': 20.0,
        'mounting_hole_pitch_T_mm': 60.0,
        'recommended_length_formula': 'L = n_B * T - 4 mm',
        'T1_min_mm': 13.0,
        'T1_preferred_mm': 28.0,
        'T1_max_mm': 50.0,
        'rail_fastener_size_not_assumed': True,
    },
    'ratings_per_runner_block_without_ball_chain': {
        'dynamic_load_C_N': 23400.0,
        'static_load_C0_N': 29800.0,
        'dynamic_moment_Mt_Nm': 300.0,
        'static_moment_Mt0_Nm': 380.0,
        'dynamic_moment_ML_Nm': 200.0,
        'static_moment_ML0_Nm': 260.0,
        'dynamic_rating_life_basis_m': 100000.0,
    },
    'options_not_selected': {
        'preload': ['C0', 'C1', 'C2', 'C3'],
        'accuracy': ['N', 'H', 'P', 'XP'],
        'seals_without_ball_chain': ['SS', 'LS', 'DS'],
        'lubrication': 'catalog lists pre-lubricated for this SNS standard steel block family; installation/maintenance instructions remain mandatory',
    },
}


def main():
    source = json.loads(INPUT.read_text(encoding='utf-8'))
    layout = source['layout']
    pitch = float(layout['rail_center_spacing_mm'])
    rail_z_min, rail_z_max = map(float, layout['rail_z_span_mm'])
    rail_span = rail_z_max - rail_z_min
    stroke = 36.0
    proxy_block_z = layout['guide_blocks']['objects'][0]['bounds_mm'][2]
    block_center_stowed = (float(proxy_block_z[0]) + float(proxy_block_z[1])) / 2.0
    proxy_yoke_y = layout['moving_yoke']['bounds_mm'][1]
    yoke_width_y = float(proxy_yoke_y[1]) - float(proxy_yoke_y[0])
    yoke_center_y = (float(proxy_yoke_y[0]) + float(proxy_yoke_y[1])) / 2.0
    rail_center_z = (rail_z_min + rail_z_max) / 2.0

    dims = BOSCH['dimension_convention_from_orthographic_drawing']
    a = dims['A_mm']
    b_upper = dims['B_upper_envelope_mm']
    h = dims['H_mm']
    swept = b_upper + stroke
    # Explicit provisional map: A spans the rail pair direction Y; H normal to
    # a common X-normal rail mounting plane; B is the vertical travel axis Z.
    pair_outer_y = pitch + a
    yoke_deficit = pair_outer_y - yoke_width_y

    current_block_stowed = [block_center_stowed - b_upper / 2.0,
                            block_center_stowed + b_upper / 2.0]
    current_block_raised = [current_block_stowed[0] + stroke,
                            current_block_stowed[1] + stroke]
    current_margins = {
        'stowed_lower_mm': current_block_stowed[0] - rail_z_min,
        'stowed_upper_mm': rail_z_max - current_block_stowed[1],
        'raised_lower_mm': current_block_raised[0] - rail_z_min,
        'raised_upper_mm': rail_z_max - current_block_raised[1],
    }
    current_min_margin = min(current_margins.values())

    n_b = 2
    t = BOSCH['rail']['mounting_hole_pitch_T_mm']
    recommended_rail_length = n_b * t - 4.0
    recommended_rail_reserve = recommended_rail_length - swept
    ideal_end_margin = recommended_rail_reserve / 2.0
    swept_center_z = block_center_stowed + stroke / 2.0
    ideal_rail_bounds = [swept_center_z - recommended_rail_length / 2.0,
                         swept_center_z + recommended_rail_length / 2.0]
    ideal_stowed_margin = current_block_stowed[0] - ideal_rail_bounds[0]
    ideal_raised_margin = ideal_rail_bounds[1] - current_block_raised[1]

    report = {
        'schema_version': '2.0',
        'study': 'front_arm_v5_y100_bshp_size20_reference_v2',
        'status': 'AXIS_MAPPING_CORRECTED; CURRENT_YOKE_INTERFACE_NOT_COMPATIBLE_OR_VERIFIED',
        'supersedes': 'front_arm_v5_y100_bshp_size20_reference_v1',
        'source_scene_report': str(INPUT.relative_to(ROOT)),
        'manufacturer_reference': BOSCH,
        'existing_y100_concept': {
            'rail_centres_xy_mm': layout['rail_centers_xy_mm'],
            'rail_center_spacing_mm': pitch,
            'rail_axis': 'Z',
            'rail_proxy_bounds_z_mm': [rail_z_min, rail_z_max],
            'rail_proxy_length_mm': rail_span,
            'guide_block_proxy_dimensions_xyz_mm': list(layout['guide_blocks']['outer_dimensions_mm']),
            'guide_block_proxy_stowed_bounds_z_mm': [float(proxy_block_z[0]), float(proxy_block_z[1])],
            'guide_block_proxy_stowed_centre_z_mm': round(block_center_stowed, 6),
            'nominal_lift_stroke_mm': stroke,
            'moving_yoke_bounds_y_mm': list(proxy_yoke_y),
            'moving_yoke_width_y_mm': round(yoke_width_y, 6),
            'moving_yoke_plane': 'horizontal XY plate; normal Z',
        },
        'provisional_supplier_coordinate_map': {
            'B_plus_0_5_to_Z_axial_mm': b_upper,
            'A_to_Y_pair_direction_mm': a,
            'H_to_X_mounting_normal_mm': h,
            'rail_mounting_plane': 'YZ plane, normal X (assumed for a common backing plane to both rails)',
            'moving_block_mounting_face_plane': 'parallel to YZ, at the outer H face (provisional drawing interpretation)',
            'status': 'orientation hypothesis for packaging comparison only; must be confirmed against exact supplier STEP and mounting instructions',
        },
        'comparisons': {
            'supplier_pair_outer_span_y_mm': round(pair_outer_y, 6),
            'current_yoke_width_y_mm': round(yoke_width_y, 6),
            'current_yoke_width_shortfall_mm': round(yoke_deficit, 6),
            'symmetric_block_pair_overhang_beyond_current_yoke_mm_per_side': round(yoke_deficit / 2.0, 6),
            'current_yoke_plane_normal_axis': 'Z',
            'provisional_supplier_block_mount_face_normal_axis': 'X',
            'mounting_face_orientation_mismatch': True,
            'block_mounting_plane_verified': False,
            'block_axial_envelope_B_plus_0_5_mm': b_upper,
            'lift_stroke_mm': stroke,
            'block_plus_stroke_swept_length_mm': round(swept, 6),
            'current_rail_length_mm': round(rail_span, 6),
            'current_rail_length_shortfall_vs_swept_envelope_mm': round(swept - rail_span, 6),
            'supplier_block_bounds_at_existing_stowed_centre_z_mm': [round(v, 6) for v in current_block_stowed],
            'supplier_block_bounds_at_existing_full_stroke_end_z_mm': [round(v, 6) for v in current_block_raised],
            'existing_rail_end_margins_mm': {k: round(v, 6) for k, v in current_margins.items()},
            'minimum_existing_rail_end_margin_mm': round(current_min_margin, 6),
            'two_hole_recommended_rail_length_mm': round(recommended_rail_length, 6),
            'rail_length_formula_nB_2': 'L = 2 * 60 - 4 = 116 mm',
            'remaining_rail_length_after_block_and_stroke_mm': round(recommended_rail_reserve, 6),
            'ideal_geometric_end_margin_if_swept_path_centred_mm': round(ideal_end_margin, 6),
            'ideal_rail_bounds_z_mm_if_centred_on_existing_block_sweep': [round(v, 6) for v in ideal_rail_bounds],
            'ideal_rail_stowed_lower_margin_mm': round(ideal_stowed_margin, 6),
            'ideal_rail_raised_upper_margin_mm': round(ideal_raised_margin, 6),
            'rail_mounting_end_spacing_T1_preferred_mm': BOSCH['rail']['T1_preferred_mm'],
        },
        'orientation_and_interface_gates': {
            'exact_supplier_STEP_for_full_material_number_obtained': False,
            'block_orthographic_to_robot_axis_map_verified_in_supplier_CAD': False,
            'rail_mounting_face_and_orientation_defined': False,
            'block_mounting_face_and_hole_pattern_defined': False,
            'common_backing_plane_for_both_rails_verified': False,
            'moving_adapter_plate_architecture_defined': False,
            'moving_adapter_clearance_to_pivot_plate_verified': False,
            'rail_mounting_support_along_full_length_defined': False,
            'physical_crossmember_section_measured': False,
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
            'yoke_or_adapter_mounting_hole_pattern_checked_against_supplier_drawing': False,
            'supplier_CAD_and_current_order_code_verified': False,
            'physical_chassis_interface_measured': False,
            'independent_service_locks_and_fall_protection_approved': False,
        },
        'authorization': {
            'Bosch_Rexroth_SNS_size20_selected': False,
            'any_rail_or_block_supplier_selected': False,
            'mounting_architecture_selected': False,
            'guide_capacity_approved_for_vehicle_lifting': False,
            'FEA_authorized': False,
            'manufacturing_release_authorized': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
        },
        'interpretation': [
            'The previous V1 screen transposed A and B: A=44 mm is the transverse width, while B+0.5=75 mm is the axial block length. Its 175 mm pair span, 44 mm swept block length, 4 mm rail reserve, and +6 mm reposition conclusion are invalid and superseded.',
            'Under the provisional common mounting-plane map, the two 44 mm block widths at 100 mm rail spacing produce a 144 mm pair envelope; the existing 128 mm yoke is 16 mm short in plan. This comparison does not establish an attachment surface or a usable plate design.',
            'The horizontal XY yoke has a normal-Z face, whereas the provisional supplier block mounting face is a YZ plane normal to X. The current yoke-to-block contact arrangement is not validated and should not be resized as a simple horizontal plate.',
            'The upper block length envelope is 75.5 mm and the lift stroke is 36 mm, giving a 111.5 mm swept axial envelope. The current 84 mm rail is 27.5 mm shorter before any end reserve.',
            'For two mounting holes at T=60 mm, the catalog formula yields a recommended rail length of 116 mm. This leaves only 4.5 mm total reserve (2.25 mm per end if centred) beyond the block-plus-stroke envelope. It is a tight arithmetic screen, not an approved end margin or a guarantee of sufficient rail length.',
            'At the existing block centre Z=74 mm, the full supplier block envelope would span Z36.25..111.75 mm stowed and Z72.25..147.75 mm at full stroke, exceeding the current rail ends by 19.75 mm at the lower end when stowed and 7.75 mm at the upper end when raised.',
            'An ideal 116 mm rail centred on the swept path would occupy Z34..150 mm and give 2.25 mm geometric end reserve. This requires a new longitudinal rail support and fastener pattern; it is not a drop-in extension of the present end-foot concept.',
            'The catalogue ratings remain per block, without ball chain, and are not project loads or safety approval. The manufacturer limits intended use to guiding/positioning in a machine; safety-critical use requires explicit permission in product documentation.',
        ],
        'source_document': {
            'title': 'Ball rail systems — High Precision BSHP',
            'publisher': 'Bosch Rexroth AG',
            'document_number_revision': 'R999000485/2025-11',
            'relevant_catalog_pages': [8, 10, 12, 56, 57, 111, 112],
            'official_cad_search': 'https://www.boschrexroth.com/en/tr/downloads/cad-files/',
            'official_linear_motion_configurators': 'https://www.boschrexroth.com/en/tr/c/linear-motion-technology/',
            'catalog_copy_examined': 'https://www.scribd.com/document/1050067054/BSHP-R999000485-2025-11-EN',
            'dimension_orientation_crosscheck_pdf': 'https://www.cmafh.com/images/Master%20PDFs/BRL-LT/Ball%20Rail/Rexroth%20Runner%20Block%20SNS%20%E2%80%93%20Slimline%2C%20normal%2C%20standard%20height.pdf',
            'family_step_probe': {
                'download_url': 'https://www.boschrexroth.com/media/cf83721d-f92e-4fb8-8f9a-7777bc7cc765',
                'http_status': 200,
                'content_disposition_filename': 'R1622_size20.stp',
                'temporary_file_size_bytes': 262174,
                'sha256': 'a6873ebb7c57633ba944ea45e6bab0622d2370743557a72363db9622bdad6197',
                'step_product_definition': '1622-8XX-2X',
                'declared_manifold_solid_brep_count': 1,
                'geometric_brep_import_completed': False,
                'temporary_only_not_committed': True,
                'interpretation': 'Generic size-20 family CAD download; placeholder product definition, not a complete configured material number. No measured B-Rep bounds, mounting-face extraction or hole-pattern verification have been performed.',
            },
            'note': 'The current catalog dimensional values are read from pages 56–57; the orthographic view was visually cross-checked against the earlier drawing page 55 where the same A/B/H view convention is shown. A generic family STEP file was downloaded from the official Bosch media endpoint, but it was not re-opened by a geometry kernel and is not a variant-specific material-number CAD model.',
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('STATUS', report['status'])
    for key, value in report['comparisons'].items():
        print(key, value)
    print('REPORT', OUTPUT.relative_to(ROOT))


if __name__ == '__main__':
    main()
