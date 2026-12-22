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
