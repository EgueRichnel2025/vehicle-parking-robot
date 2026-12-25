#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric tapered tongue-root flare and mortise-entry relief sizing screen."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ROOT_REPORT = ROOT / 'simulation/results/compact_v2_external_axial_key_v3_tongue_root_section_demand_v1.json'
GEOMETRY_REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1.csv'
FLARE_HEIGHTS_MM = tuple(round(i * 0.05, 3) for i in range(16))
BASE_Z_OVERLAP_MM = 0.05
RELIEF_TOP_CLEARANCE_MM = 0.05


def normal_proxy(force: list[float], lever: float, width_x: float, width_y: float) -> dict:
    fx, fy, fz = (float(v) for v in force)
    area = width_x * width_y
    sx = width_x * width_y**2 / 6.0
    sy = width_y * width_x**2 / 6.0
    axial = abs(fz) / area
    bend_x = abs(fy * lever) / sx
    bend_y = abs(fx * lever) / sy
    return {
        'area_mm2': area,
        'section_modulus_x_mm3': sx,
        'section_modulus_y_mm3': sy,
        'axial_normal_mpa': axial,
        'bending_normal_x_mpa': bend_x,
        'bending_normal_y_mpa': bend_y,
        'normal_stress_proxy_mpa': axial + bend_x + bend_y,
    }


def main() -> None:
    root_data = json.loads(ROOT_REPORT.read_text(encoding='utf-8'))
    geometry = json.loads(GEOMETRY_REPORT.read_text(encoding='utf-8'))['geometry_mm']
    full = root_data['worst_full_contact_root_section_case']['worst_tongue_root_result']
    partial = root_data['worst_partial_contact_root_section_case']['worst_tongue_root_result']
    original_x, original_y = (float(x) for x in geometry['tongue_size'][:2])
    mortise_x, mortise_y = (float(x) for x in geometry['mortise_size'][:2])
    station_pitch = abs(float(geometry['tongue_x_centres_mm'][1]) - float(geometry['tongue_x_centres_mm'][0]))
    headwell_start_z = 9.5
    root_plane_z = 8.0
    lever = 9.225 - root_plane_z
    rows = []
    for height in FLARE_HEIGHTS_MM:
        base_x = original_x + 2.0 * height
        base_y = original_y + 2.0 * height
        relief_x = mortise_x + 2.0 * height
        relief_y = mortise_y + 2.0 * height
        relief_top_z = root_plane_z + height + BASE_Z_OVERLAP_MM + RELIEF_TOP_CLEARANCE_MM
        interstation_web = station_pitch - relief_x
        headwell_vertical_separation = headwell_start_z - relief_top_z
        full_demand = normal_proxy(full['reaction_force_n'], lever, base_x, base_y)
        partial_demand = normal_proxy(partial['reaction_force_n'], lever, base_x, base_y)
        rows.append({
            'flare_height_mm': height,
            'flare_side_expansion_mm': height,
            'root_section_width_x_mm': base_x,
            'root_section_width_y_mm': base_y,
            'root_section_area_mm2': base_x * base_y,
            'mortise_entry_relief_width_x_mm': relief_x,
            'mortise_entry_relief_width_y_mm': relief_y,
            'remaining_cap_web_between_x_stations_mm': interstation_web,
            'relief_top_z_mm': relief_top_z,
            'vertical_separation_to_M6_headwell_start_mm': headwell_vertical_separation,
            'geometrically_separate_x_reliefs': interstation_web > 1e-9,
            'geometrically_separate_from_headwell_in_z': headwell_vertical_separation > 1e-9,
            'full_contact_root_normal_proxy_mpa': full_demand['normal_stress_proxy_mpa'],
            'full_contact_reduction_vs_original_fraction': 1.0 - full_demand['normal_stress_proxy_mpa'] / full['conservative_corner_normal_stress_proxy_mpa'],
            'partial_contact_root_normal_proxy_mpa': partial_demand['normal_stress_proxy_mpa'],
            'partial_contact_reduction_vs_original_fraction': 1.0 - partial_demand['normal_stress_proxy_mpa'] / partial['conservative_corner_normal_stress_proxy_mpa'],
            'full_contact_section_properties': full_demand,
            'partial_contact_section_properties': partial_demand,
        })

    candidate = next(r for r in rows if abs(r['flare_height_mm'] - 0.5) < 1e-12)
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_v3_tapered_root_flare_sizing_v1',
        'status': 'TAPERED_ROOT_FLARE_GEOMETRY_AND_FIXED_LOAD_SECTION_SENSITIVITY_ONLY',
        'sources': {
            'root_section_demand_report': str(ROOT_REPORT.relative_to(ROOT)),
            'v3_base_geometry_report': str(GEOMETRY_REPORT.relative_to(ROOT)),
        },
        'base_geometry': {
            'tongue_size_mm': [original_x, original_y, float(geometry['tongue_size'][2])],
            'mortise_size_mm': [mortise_x, mortise_y, float(geometry['mortise_size'][2])],
            'tongue_x_station_pitch_mm': station_pitch,
            'nominal_root_plane_abs_z_mm': root_plane_z,
            'headwell_start_z_mm': headwell_start_z,
            'fixed_load_centroid_lever_mm': lever,
        },
        'model': {
            'flare_shape': 'Four-sided 45-degree tapered rectangular flare; base footprint expands by h on each side and returns to the nominal tongue footprint over flare height h.',
            'matching_mortise_relief': 'A rectangular entry relief expands each mortise dimension by 2h over the lower mortise mouth only; the upper mortise and its headwell land remain at the nominal V3 dimensions.',
            'root_section': 'The widened base section dimensions are used for area and rectangular bending section moduli.',
            'fixed_load_assumption': 'The V3 worst full/partial reaction vectors are held fixed while the root section is enlarged; stiffness/load redistribution is not recomputed for the modified geometry.',
            'relief_axial_extent': 'Relief starts 0.05 mm inside the cap underside and ends 0.05 mm above the flare transition.',
            'geometry_checks': 'Positive X-station web and positive vertical separation from the M6 headwell start indicate simple non-overlap of the idealized relief boxes only.',
        },
        'sweep': {
            'flare_height_mm': list(FLARE_HEIGHTS_MM),
            'base_overlap_mm': BASE_Z_OVERLAP_MM,
            'relief_top_clearance_mm': RELIEF_TOP_CLEARANCE_MM,
            'row_count': len(rows),
        },
        'illustrative_half_mm_candidate': candidate,
        'rows': rows,
        'authorizations': {
            'flare_geometry_built_in_blender': False,
            'matching_mortise_relief_boolean_verified': False,
            'root_stress_verified_by_fea': False,
            'load_redistribution_recomputed': False,
            'material_capacity_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'The taper is a geometric flare concept, not a true circular fillet; the transition has sharp edges unless later rounded.',
            'Section-demand reductions are fixed-load arithmetic only; the changed geometry changes support stiffness and may redistribute the reactions.',
            'No root stress concentration, local 3D stress, contact pressure or plasticity is calculated.',
            'The entry relief removes additional cap material and the remaining inter-station web is only a geometric dimension, not a strength check.',
            'Headwell separation is checked only in Z for the lower relief box; a full exact Boolean and detailed wall-distance audit is still required.',
            'No material, tolerance, machining process or manufacturing release is selected.',
        ],
        'outputs': {
            'report': str(REPORT.relative_to(ROOT)),
            'csv': str(CSV.relative_to(ROOT)),
        },
    }
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    with CSV.open('w', newline='', encoding='utf-8') as f:
        fields = [k for k in rows[0] if not k.endswith('_section_properties')]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows([{k: v for k, v in row.items() if k in fields} for row in rows])
    print(json.dumps({
        'status': result['status'],
        'candidate': {k: v for k, v in candidate.items() if not k.endswith('_section_properties')},
        'candidate_full_section': candidate['full_contact_section_properties'],
        'candidate_partial_section': candidate['partial_contact_section_properties'],
        'max_flare_height_with_positive_station_web': max(r['flare_height_mm'] for r in rows if r['geometrically_separate_x_reliefs']),
        'outputs': result['outputs'],
    }, indent=2))


if __name__ == '__main__':
    main()
