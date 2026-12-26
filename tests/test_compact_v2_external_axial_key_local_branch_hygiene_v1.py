import importlib.util
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'simulation/experiments/mechanical-design/audit_local_root_flare_branch_hygiene_v1.py'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_local_branch_hygiene_v1.json'
spec=importlib.util.spec_from_file_location('branch_hygiene',SCRIPT)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_porcelain_parser_preserves_status_and_paths():
    rows=module.parse_porcelain(' M a.csv\n?? b.py\nA  c.json')
    assert rows==[
        {'status':' M','path':'a.csv'},
        {'status':'??','path':'b.py'},
        {'status':'A ','path':'c.json'},
    ]


def test_porcelain_parser_uses_destination_of_renamed_paths():
    rows=module.parse_porcelain('R  old/file.csv -> new/file.csv')
    assert rows==[{'status':'R ','path':'new/file.csv'}]


def test_preexisting_csv_protection_manifest_contains_all_23_paths():
    assert len(module.PROTECTED)==23
    assert all(path.endswith('.csv') for path in module.PROTECTED)


def test_staged_path_protection_is_exact_not_directory_wide():
    protected=next(iter(module.PROTECTED))
    safe='simulation/results/new_study_result.csv'
    assert protected in module.PROTECTED
    assert safe not in module.PROTECTED


def test_local_branch_hygiene_report_does_not_claim_any_push_or_pull_request():
    import json
    d=json.loads(REPORT.read_text(encoding='utf-8'))
    assert d['policy']=={'push_performed':False,'pull_request_created':False,'protected_csvs_staged':False}
