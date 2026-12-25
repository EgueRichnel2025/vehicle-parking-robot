#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconcile rounded-root-flare source, scene, builder report and independent reopen hashes."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUILDER = ROOT / 'simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py'
VALIDATOR = ROOT / 'simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.py'
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend'
BUILD_REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json'
VALIDATION = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2_validation.json'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1.json'


def digest(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def read_json(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def main():
    source = BUILDER.read_text(encoding='utf-8') if BUILDER.is_file() else ''
    validator_source = VALIDATOR.read_text(encoding='utf-8') if VALIDATOR.is_file() else ''
    build = read_json(BUILD_REPORT) or {}
    validation = read_json(VALIDATION) or {}
    scene_hash = digest(SCENE)
    source_endpoint_fix = 'range(segments_per_corner + 1)' in source
    build_hash_matches_scene = bool(scene_hash and build.get('output_scene_sha256') == scene_hash)
    validation_hash_matches_scene = bool(scene_hash and validation.get('scene_sha256') == scene_hash)
    validation_passed = bool(validation.get('all_checks_passed') is True and all(validation.get('checks', {}).values()))
    flare_overlap = None
    try:
        marker = 'ROOT_OVERLAP = '
        line = next(line for line in source.splitlines() if line.strip().startswith(marker))
        flare_overlap = float(line.split('=', 1)[1].split('#', 1)[0].strip())
    except (StopIteration, ValueError):
        pass
    checks = {
        'builder_source_exists': BUILDER.is_file(),
        'validator_source_exists': VALIDATOR.is_file(),
        'rounded_rectangle_arc_endpoints_are_included': source_endpoint_fix,
        'scene_exists': SCENE.is_file(),
        'builder_report_exists': bool(build),
        'independent_validation_report_exists': bool(validation),
        'builder_scene_hash_matches_current_scene': build_hash_matches_scene,
        'independent_validation_hash_matches_current_scene': validation_hash_matches_scene,
        'independent_validation_all_checks_passed': validation_passed,
        'flare_root_overlap_parameter_recorded': flare_overlap is not None,
    }
    source_mtime = BUILDER.stat().st_mtime if BUILDER.is_file() else None
    scene_mtime = SCENE.stat().st_mtime if SCENE.is_file() else None
    source_newer_than_scene = bool(source_mtime is not None and scene_mtime is not None and source_mtime > scene_mtime)
    fully_revalidated = all(checks.values()) and not source_newer_than_scene
    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1',
        'status': 'ROUNDED_PROFILE_REVALIDATED' if fully_revalidated else 'ROUNDED_PROFILE_NOT_CURRENTLY_VALIDATED',
        'source_builder': str(BUILDER.relative_to(ROOT)),
        'source_builder_sha256': digest(BUILDER),
        'source_validator': str(VALIDATOR.relative_to(ROOT)),
        'source_validator_sha256': digest(VALIDATOR),
        'scene': str(SCENE.relative_to(ROOT)),
        'scene_sha256': scene_hash,
        'builder_report': str(BUILD_REPORT.relative_to(ROOT)),
        'builder_report_scene_sha256': build.get('output_scene_sha256'),
        'independent_validation': str(VALIDATION.relative_to(ROOT)),
        'independent_validation_scene_sha256': validation.get('scene_sha256'),
        'flare_root_overlap_mm': flare_overlap,
        'builder_source_newer_than_scene': source_newer_than_scene,
        'rounded_rectangle_endpoint_fix_present': source_endpoint_fix,
        'builder_scene_hash_matches_scene': build_hash_matches_scene,
        'independent_validation_hash_matches_scene': validation_hash_matches_scene,
        'independent_validation_all_checks_passed': validation_passed,
        'checks': checks,
        'all_checks_passed': fully_revalidated,
        'interpretation': (
            'The corrected rounded profile is tied to the saved scene and an independent passing reopen report.'
            if fully_revalidated else
            'Do not treat the rounded-root-flare V2 scene/report as a currently validated rounded geometry. '
            'The source, saved scene and independent validation are missing, stale or inconsistent.'
        ),
        'limitations': [
            'This is a source/artifact provenance gate, not a geometry-strength or finite-element analysis.',
            'Even if all checks pass, rounded-root-flare material capacity, fillet stress, fatigue and manufacturing readiness remain unverified.',
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ('status', 'flare_root_overlap_mm', 'builder_source_newer_than_scene', 'checks', 'scene_sha256', 'builder_report_scene_sha256', 'independent_validation_scene_sha256')}, indent=2))


if __name__ == '__main__':
    main()
