# SPDX-License-Identifier: Apache-2.0
"""Tests for the fail-closed workshop and slab survey intake."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_workshop_and_slab_survey_v1.py"
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_workshop_and_slab_survey_template_v1.json"
OUT = ROOT / "simulation/results/tr24x5_workshop_and_slab_survey_v1/tr24x5_workshop_and_slab_survey_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-workshop-and-slab-survey-v1.md"

def load_module():
    spec = importlib.util.spec_from_file_location("survey_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module

def test_template_is_explicitly_unsurveyed_and_uses_unknown_values():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "UNSURVEYED"
    assert data["slab"]["geometry"]["measured_thickness_mm"] is None
    assert data["slab"]["materials_and_reinforcement"]["reinforcement_scan_report"] is None
    assert data["workshop"]["welding"]["qualified_welding_procedures"] == []

def test_required_fields_cover_shop_and_slab_evidence():
    required = load_module().REQUIRED
    keys = " ".join(required).lower()
    for term in ("welding", "welder", "drilling", "metrology", "lifting", "thickness", "concrete", "reinforcement", "services"):
        assert term in keys

def test_blank_template_is_incomplete_and_fail_closed():
    result = load_module().build()
    assert result["survey_completeness"] == "INCOMPLETE"
    assert result["completed_required_field_count"] == 0
    assert result["missing_required_fields"]
    assert result["engineering_selection_gate"] == "BLOCKED_PENDING_EVIDENCE_AND_INDEPENDENT_REVIEW"

def test_no_engineering_or_release_authority_is_granted():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    for key in ("topology_selection_authorized", "connection_dimensioning_authorized", "anchor_design_authorized", "local_fea_authorized", "fabrication_release", "loading_release"):
        assert result[key] is False

def test_audit_does_not_confuse_populated_fields_with_verified_evidence():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert any("does not verify" in item.lower() for item in result["limitations"])

def test_document_states_survey_limits_and_required_evidence():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("épaisseur", "ferraillage", "résistance", "qualification", "aucune sélection", "aucune autorisation"):
        assert phrase in text

def test_builder_reproduces_audit():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    data = json.loads(OUT.read_text(encoding="utf-8"))
    assert data["required_field_count"] > 15
    assert data["fabrication_release"] is False


def test_blank_strings_and_empty_or_blank_containers_are_not_treated_as_filled():
    audit=load_module()
    for value in (None, "", "   ", [], {}, {"file_path":"   "}, [None, " ", {}]):
        assert audit.is_filled(value) is False
    for value in (0, 0.0, False, "report.pdf", {"file_path":"report.pdf"}, ["evidence.pdf"]):
        assert audit.is_filled(value) is True

def test_evidence_register_requires_identifier_date_author_method_and_file_path():
    audit=load_module()
    result=audit.audit_evidence_register([{}])
    assert result['status']=='INCOMPLETE_EVIDENCE_RECORDS'
    assert result['evidence_item_count']==1
    assert result['valid_evidence_item_count']==0
    assert result['invalid_evidence_items'][0]['missing_fields']==list(audit.EVIDENCE_REQUIRED_FIELDS)
    complete={
        'evidence_id':'SLAB-001',
        'date':'2026-12-24',
        'author_or_organization':'Survey team',
        'method':'Measured survey',
        'file_path':'evidence/slab-survey.pdf'
    }
    valid=audit.audit_evidence_register([complete])
    assert valid['status']=='RECORDS_COMPLETE_REVIEW_REQUIRED'
    assert valid['valid_evidence_item_count']==1
    assert valid['invalid_evidence_items']==[]

def test_evidence_register_rejects_non_list_and_non_object_records():
    audit=load_module()
    assert audit.audit_evidence_register({})['status']=='INVALID_REGISTER_STRUCTURE'
    result=audit.audit_evidence_register(['not-an-object'])
    assert result['status']=='INCOMPLETE_EVIDENCE_RECORDS'
    assert result['invalid_evidence_items'][0]['reason']=='ITEM_NOT_AN_OBJECT'
