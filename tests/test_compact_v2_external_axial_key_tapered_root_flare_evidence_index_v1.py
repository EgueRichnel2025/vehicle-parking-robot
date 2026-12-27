import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_evidence_index_validation_v1.json'
INDEX = ROOT / 'docs/mechanical/compact-v2-external-axial-key-v3-evidence-index.md'
MASTER = ROOT / 'docs/mechanical/compact-v2-external-axial-key-cap-interlock-study-v3.md'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_evidence_index_report_lists_all_eleven_sharp_flare_workstreams():
    d = read()
    assert len(d['manifest']) == 11
    assert {r['section'] for r in d['manifest']} == {
        'anisotropic beam model', 'geometry variation', 'section web tradeoff',
        'independent xy tradeoff', 'partial contact', 'partial contact rank tolerance', 'all telescope envelope',
        'all frame envelope', 'yaw envelope', 'vehicle envelope', 'm6 tool access',
    }


def test_every_manifested_script_report_csv_test_and_note_exists():
    for row in read()['manifest']:
        for artifact in row['artifacts']:
            assert artifact['exists'] is True, artifact['path']
            assert (ROOT / artifact['path']).is_file()


def test_each_workstream_note_is_linked_from_the_evidence_index():
    index = INDEX.read_text(encoding='utf-8')
    for row in read()['manifest']:
        note = next(a['path'] for a in row['artifacts'] if a['role'] == 'note')
        assert note.split('/')[-1] in index


def test_each_workstream_note_is_linked_from_the_master_design_record():
    master = MASTER.read_text(encoding='utf-8')
    for row in read()['manifest']:
        note = next(a['path'].split('/')[-1] for a in row['artifacts'] if a['role'] == 'note')
        assert note in master


def test_evidence_index_validator_does_not_claim_engineering_correctness():
    d = read()
    assert d['all_checks_passed'] is True
    assert all(d['checks'].values())
    assert any('not the engineering correctness' in item for item in d['limitations'])
