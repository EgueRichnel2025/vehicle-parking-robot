#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Verify the sharp tapered-root-flare evidence index has complete, existing artifacts."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
INDEX = ROOT / 'docs/mechanical/compact-v2-external-axial-key-v3-evidence-index.md'
MASTER = ROOT / 'docs/mechanical/compact-v2-external-axial-key-cap-interlock-study-v3.md'
MANIFEST = {
    'anisotropic beam model': {
        'screen': 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py',
        'report': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.json',
        'csv': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.csv',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-anisotropic-load-share-v1.md',
    },
    'geometry variation': {
        'screen': 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.py',
        'report': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.json',
        'csv': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.csv',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-geometry-variation-v1.md',
    },
    'section web tradeoff': {
        'screen': 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.py',
        'report': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.json',
        'csv': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.csv',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-section-tradeoff-v1.md',
    },
    'independent xy tradeoff': {
        'screen': 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.py',
        'report': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.json',
        'csv': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.csv',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-xy-tradeoff-v1.md',
    },
    'partial contact': {
        'screen': 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.py',
        'report': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.json',
        'csv': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.csv',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-partial-contact-v1.md',
    },
    'partial contact rank tolerance': {
        'screen': 'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.py',
        'report': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.json',
        'csv': 'simulation/results/compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.csv',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-rank-tolerance-v1.md',
    },
    'all telescope envelope': {
        'audit': 'simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.py',
        'report': 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.json',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-all-telescope-envelope-v1.md',
    },
    'all frame envelope': {
        'audit': 'simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py',
        'report': 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.json',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-all-frame-envelope-v2.md',
    },
    'yaw envelope': {
        'audit': 'simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py',
        'report': 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.json',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-yaw-envelope-v1.md',
    },
    'vehicle envelope': {
        'audit': 'simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.py',
        'report': 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.json',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-vehicle-envelope-v1.md',
    },
    'm6 tool access': {
        'audit': 'simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.py',
        'report': 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.json',
        'test': 'tests/test_compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.py',
        'note': 'docs/mechanical/compact-v2-external-axial-key-tapered-root-flare-m6-tool-access-v1.md',
    },
}
OUTPUT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_evidence_index_validation_v1.json'


def main():
    index = INDEX.read_text(encoding='utf-8')
    master = MASTER.read_text(encoding='utf-8')
    rows = []
    for section, artifacts in MANIFEST.items():
        rows.append({
            'section': section,
            'index_mentions_note': artifacts['note'].split('/')[-1] in index,
            'master_mentions_note': artifacts['note'].split('/')[-1] in master,
            'artifacts': [
                {'role': role, 'path': path, 'exists': (ROOT / path).is_file()}
                for role, path in artifacts.items()
            ],
        })
    missing = [item for row in rows for item in row['artifacts'] if not item['exists']]
    absent_index = [row['section'] for row in rows if not row['index_mentions_note']]
    checks = {
        'index_exists': INDEX.is_file(),
        'master_note_exists': MASTER.is_file(),
        'all_manifested_study_notes_linked_from_index': not absent_index,
        'all_manifested_scripts_reports_tests_and_notes_exist': not missing,
        'all_manifested_study_notes_linked_from_master': all(row['master_mentions_note'] for row in rows),
    }
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_tapered_root_flare_evidence_index_validation_v1',
        'status': 'EVIDENCE_INDEX_COMPLETE' if all(checks.values()) else 'EVIDENCE_INDEX_INCOMPLETE',
        'manifest': rows,
        'missing_artifacts': missing,
        'sections_missing_from_index': absent_index,
        'checks': checks,
        'all_checks_passed': all(checks.values()),
        'limitations': [
            'The index validation checks file existence and keyword coverage, not the engineering correctness of the analyses.',
            'Evidence validity remains subject to the individual report/test and source-scene hash checks.',
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'status': result['status'], 'checks': checks, 'missing': missing, 'sections_missing': absent_index, 'report': str(OUTPUT)}, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f'Evidence index validation failed: {checks}')


if __name__ == '__main__':
    main()
