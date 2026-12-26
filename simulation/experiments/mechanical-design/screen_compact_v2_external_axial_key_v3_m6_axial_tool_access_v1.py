#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric axial tubular-tool envelope screen for the V3 M6 head recesses."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V3_REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3.json'
HEAD_REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_m6_head_seat_clearance_v1.json'
HARDWARE_REPORT = ROOT / 'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'
OUT = ROOT / 'simulation/results'
REPORT = OUT / 'compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.json'
CSV = OUT / 'compact_v2_external_axial_key_v3_m6_axial_tool_access_v1.csv'
INNER_RADIAL_CLEARANCES_MM = (0.0, 0.05, 0.10, 0.20)
TOOL_WALL_THICKNESSES_MM = (0.10, 0.15, 0.18, 0.20, 0.25, 0.30, 0.40, 0.50, 0.75, 1.00)


def main() -> None:
    v3 = json.loads(V3_REPORT.read_text(encoding='utf-8'))
    heads = json.loads(HEAD_REPORT.read_text(encoding='utf-8'))
    hardware = json.loads(HARDWARE_REPORT.read_text(encoding='utf-8'))
    g = v3['geometry_mm']
    arch = json.loads((ROOT / 'cad/reports/robot/compact_v2_external_axial_key_existing_m6_stack_v1.json').read_text(encoding='utf-8'))['fastener_architecture']

    bore_d = float(g['M6_doubler_headwell_diameter_mm'])
    bore_z = [float(x) for x in g['M6_headwell_continuous_z_mm']]
    top_z = float(g['upper_cap_outer_z_mm'][1])
    head_bounds = heads['head_meshes'][0]['bounds_root_local_mm']['z']
    head_top_z = float(head_bounds[1])
    mesh_head_d = max(float(h['mesh_diameter_x_mm']) for h in heads['head_meshes'])
    metadata_head_d = float(hardware['geometry_mm']['m6_side_screw']['head_across_corners_mm'])
    centres = arch['centres_root_local_mm']
    rows = []
    head_scenarios = (
        ('rendered_low_profile_head_proxy', mesh_head_d, 'Circular cylindrical render proxy; not the source hardware outline.'),
        ('inherited_hardware_across_corners_metadata', metadata_head_d, 'Across-corners metadata from the inherited M6 hardware report; applicability to the selected through-bolt remains unverified.'),
    )
    for head_label, head_d, note in head_scenarios:
        for inner_clearance in INNER_RADIAL_CLEARANCES_MM:
            required_id = head_d + 2.0 * inner_clearance
            max_wall = (bore_d - required_id) / 2.0
            for wall in TOOL_WALL_THICKNESSES_MM:
                tool_od = required_id + 2.0 * wall
                radial_clearance = (bore_d - tool_od) / 2.0
                rows.append({
                    'head_envelope_case': head_label,
                    'head_envelope_diameter_mm': head_d,
                    'inner_radial_clearance_mm': inner_clearance,
                    'required_tool_inner_diameter_mm': round(required_id, 6),
                    'tool_radial_wall_thickness_mm': wall,
                    'tool_outer_diameter_mm': round(tool_od, 6),
                    'headwell_diameter_mm': bore_d,
                    'nominal_radial_clearance_to_headwell_mm': round(radial_clearance, 6),
                    'nominal_axial_envelope_pass': radial_clearance >= -1e-12,
                    'max_wall_for_zero_radial_clearance_mm': round(max_wall, 6),
                    'head_case_note': note,
                })

    summary = {}
    for label, head_d, note in head_scenarios:
        summary[label] = {
            'head_envelope_diameter_mm': head_d,
            'head_to_headwell_radial_clearance_mm': round((bore_d - head_d) / 2.0, 6),
            'max_tool_wall_at_0p05mm_inner_radial_clearance_mm': round((bore_d - head_d - 2.0 * 0.05) / 2.0, 6),
            'max_tool_wall_at_0p10mm_inner_radial_clearance_mm': round((bore_d - head_d - 2.0 * 0.10) / 2.0, 6),
            'note': note,
        }

    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_v3_m6_axial_tool_access_v1',
        'status': 'M6_AXIAL_SOCKET_ENVELOPE_CLEARANCE_SCREEN_ONLY',
        'sources': {
            'v3_geometry_report': str(V3_REPORT.relative_to(ROOT)),
            'head_proxy_report': str(HEAD_REPORT.relative_to(ROOT)),
            'inherited_hardware_metadata_report': str(HARDWARE_REPORT.relative_to(ROOT)),
        },
        'geometry': {
            'headwell_diameter_mm': bore_d,
            'headwell_continuous_z_mm': bore_z,
            'cap_outer_top_z_mm': top_z,
            'head_proxy_top_z_mm': head_top_z,
            'head_top_recess_below_cap_surface_mm': round(top_z - head_top_z, 6),
            'headwell_axis_centres_root_local_mm': centres,
            'headwell_count': len(centres),
            'head_envelope_scenarios_mm': {k: v for k, v, _ in head_scenarios},
        },
        'method': {
            'assumption': 'A hypothetical straight cylindrical tubular tool must surround the selected head envelope while passing axially through the Ø12 mm headwell.',
            'equations': {
                'tool_inner_diameter_mm': 'head_envelope_diameter + 2 × required inner radial clearance',
                'tool_outer_diameter_mm': 'tool_inner_diameter + 2 × radial wall thickness',
                'radial_clearance_mm': '(headwell_diameter − tool_outer_diameter) / 2',
            },
            'tool_wall_thickness_sweep_mm': list(TOOL_WALL_THICKNESSES_MM),
            'tool_to_head_inner_radial_clearance_sweep_mm': list(INNER_RADIAL_CLEARANCES_MM),
            'nominal_pass_rule': 'Tool passes the cylindrical bore envelope when nominal radial clearance is non-negative; no manufacturing or handling allowance is included.',
        },
        'summary_by_head_envelope': summary,
        'case_count': len(rows),
        'rows': rows,
        'authorizations': {
            'selected_fastener_head_verified': False,
            'selected_tool_geometry_verified': False,
            'socket_or_driver_access_verified': False,
            'wrench_swing_and_handle_access_verified': False,
            'fastener_installation_sequence_verified': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'The Ø11 mm head is a simplified cylindrical mesh proxy; the 11.54 mm across-corners value is inherited metadata whose applicability to the four vertical through-bolts is not confirmed.',
            'The sweep evaluates only straight cylindrical axial tool envelopes. It does not select or validate a socket, bit, wrench, handle, drive size or torque capability.',
            'No minimum wall thickness, tool strength, manufacturing tolerance, bore tolerance, coaxiality or insertion allowance is assumed.',
            'The recess depth is measured to the top of the simplified head proxy; actual head form and engagement depth are unknown.',
            'Side-entry wrench access, angular approach, nearby chassis/vehicle obstructions and installation/removal sequence are not modeled.',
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
        'case_count': result['case_count'],
        'geometry': result['geometry'],
        'summary_by_head_envelope': summary,
        'metadata_case_tool_wall_0p2': next(r for r in rows if r['head_envelope_case'] == 'inherited_hardware_across_corners_metadata' and r['inner_radial_clearance_mm'] == 0.05 and r['tool_radial_wall_thickness_mm'] == 0.20),
        'outputs': result['outputs'],
    }, indent=2))


if __name__ == '__main__':
    main()
