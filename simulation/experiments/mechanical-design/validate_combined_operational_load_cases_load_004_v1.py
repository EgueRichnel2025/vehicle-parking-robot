#!/usr/bin/env python3
"""Validate LOAD-004 capture completeness without approving engineering loads."""
from __future__ import annotations
import argparse, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / 'cad/reports/robot/combined_operational_load_cases_load_004_template_v1.json'
REPORT = ROOT / 'cad/reports/robot/combined_operational_load_cases_load_004_validation_v1.json'
EXPECTED = {
    'LC-001': 'static_vertical',
    'LC-002': 'longitudinal_acceleration_braking',
    'LC-003': 'lateral_cornering',
    'LC-004': 'asymmetric_wheel_loading',
    'LC-005': 'emergency_stop',
    'LC-006': 'uneven_floor_single_wheel_elevation',
    'LC-007': 'fault_transport_and_other_governing_states',
}

def nonempty(value):
    return isinstance(value, str) and bool(value.strip())

def validate(data):
    if not isinstance(data, dict) or data.get('schema_id') != 'combined_operational_load_cases_load_004_v1':
        return {'status': 'INVALID', 'issues': ['schema_id mismatch'], 'load_case_approval': False, 'design_authorized': False}
    issues = []
    ctx = data.get('vehicle_context', {})
    for key in ('vehicle_build_id', 'configuration_revision', 'payload_definition_ref', 'operating_envelope_ref'):
        if not nonempty(ctx.get(key)):
            issues.append(f'vehicle_context.{key}: required')
    cases = data.get('cases', [])
    by_id = {c.get('case_id'): c for c in cases if isinstance(c, dict)}
    for case_id, category in EXPECTED.items():
        c = by_id.get(case_id)
        if c is None:
            issues.append(f'{case_id}: required case missing')
            continue
        if c.get('category') != category:
            issues.append(f'{case_id}: category mismatch')
        for key in ('scenario_definition', 'configuration_ref', 'payload_state_ref', 'assumptions_and_uncertainty'):
            if not nonempty(c.get(key)):
                issues.append(f'{case_id}.{key}: required')
        if not isinstance(c.get('load_components'), list) or not c['load_components']:
            issues.append(f'{case_id}.load_components: at least one sourced component required')
        else:
            for index, component in enumerate(c['load_components']):
                if not isinstance(component, dict):
                    issues.append(f'{case_id}.load_components[{index}]: object required')
                    continue
                for key in ('component', 'value', 'unit', 'source_ref', 'uncertainty_basis', 'review_disposition'):
                    value = component.get(key)
                    if value is None or value == '' or value == []:
                        issues.append(f'{case_id}.load_components[{index}].{key}: required')
        if not c.get('source_evidence_refs'):
            issues.append(f'{case_id}.source_evidence_refs: evidence required')
        if c.get('status') not in ('proposed', 'reviewed', 'approved'):
            issues.append(f'{case_id}.status: explicit review state required')
    if len(by_id) != len(EXPECTED):
        issues.append('cases: duplicate or unexpected case IDs present')
    combo = data.get('combination_rules', {})
    for key in ('combination_definitions', 'factors_and_basis', 'concurrency_rationale', 'fatigue_or_repetition_spectrum', 'governing_case_selection_method'):
        value = combo.get(key)
        if value is None or value == '' or value == []:
            issues.append(f'combination_rules.{key}: required')
    if not combo.get('source_evidence_refs'):
        issues.append('combination_rules.source_evidence_refs: evidence required')
    approval = data.get('approval', {})
    for key in ('authority_name', 'role_and_qualification', 'organization', 'approval_date', 'approval_record_ref'):
        if not nonempty(approval.get(key)):
            issues.append(f'approval.{key}: required')
    complete = not issues
    empty_template = (data.get('record_status') == 'NOT_DEFINED' and len(by_id) == len(EXPECTED) and all(by_id.get(case_id, {}).get('status') == 'not_defined' for case_id in EXPECTED))
    return {
        'status': 'COMPLETE_PENDING_INDEPENDENT_ENGINEERING_REVIEW' if complete else ('TEMPLATE_EMPTY' if empty_template else 'INCOMPLETE'),
        'issues': [] if empty_template else issues,
        'required_case_count': len(EXPECTED),
        'captured_case_count': sum(1 for c in cases if isinstance(c, dict) and c.get('status') in ('proposed', 'reviewed', 'approved')),
        'load_case_approval': False,
        'component_sizing_authorized': False,
        'structural_fea_authorized': False,
        'fabrication_authorized': False,
        'physical_operation_authorized': False,
        'design_authorized': False,
        'warning': 'Completeness is not engineering approval. Numeric loads, factors and combinations require traceable evidence and explicit acceptance by the responsible authority.'
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=TEMPLATE)
    parser.add_argument('--output', type=Path, default=REPORT)
    args = parser.parse_args()
    result = validate(json.loads(args.input.read_text()))
    args.output.write_text(json.dumps(result, indent=2) + '\\n')
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status'] in ('TEMPLATE_EMPTY', 'COMPLETE_PENDING_INDEPENDENT_ENGINEERING_REVIEW') else 1)

if __name__ == '__main__':
    main()
