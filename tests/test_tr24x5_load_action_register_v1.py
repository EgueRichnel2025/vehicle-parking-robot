# SPDX-License-Identifier: Apache-2.0
"""Tests for the fail-closed TR24x5 load-action register."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_load_action_register_v1.json"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_load_action_register_v1.py"
OUT = ROOT / "simulation/results/tr24x5_load_action_register_v1/tr24x5_load_action_register_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-load-action-register-v1.md"

def load_module():
    spec = importlib.util.spec_from_file_location("load_action_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module

def test_register_is_unresolved_and_has_no_authorized_combinations():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "UNDEFINED"
    assert data["governance"]["jurisdiction"] is None
    assert data["governance"]["governing_standard"] is None
    assert data["governance"]["combination_authorization"] is False
    assert data["governance"]["coefficients_assigned"] is False
    assert data["governance"]["load_combinations_generated"] is False

def test_inventory_covers_permanent_operating_transient_fault_and_handling_actions():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    names = {item["name"] for item in data["action_definitions"]}
    required = {
        "structure_self_weight", "moving_assembly_weight", "rated_payload",
        "twin_screw_axial_drive_force", "drive_reaction_torque",
        "guide_and_thread_resistance", "twin_drive_imbalance",
        "geometric_misalignment", "start_stop_acceleration", "emergency_stop",
        "jam_or_stall", "maintenance_access_and_handling", "lifting_and_transport",
        "proof_or_acceptance_test", "impact_or_collision_if_credible",
    }
    assert required <= names

def test_candidate_scenarios_reference_existing_actions_only():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    action_ids = {item["id"] for item in data["action_definitions"]}
    for scenario in data["candidate_scenarios"]:
        assert scenario["status"] == "CANDIDATE_ONLY"
        assert set(scenario["action_ids"]) <= action_ids
        assert scenario["combination_rule"] is None

def test_blank_register_audit_is_incomplete_and_fail_closed():
    result = load_module().build()
    assert result["definition_readiness"] == "INCOMPLETE"
    assert result["basis_and_system_boundary_completed_field_count"] == 0
    assert result["missing_action_definition_fields"]
    assert result["missing_scenario_definition_fields"]
    assert result["combination_authorization"] is False

def test_audit_never_generates_factors_or_releases_engineering_work():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    for key in (
        "combination_authorization", "coefficients_assigned",
        "load_combinations_generated", "connection_dimensioning_authorized",
        "local_fea_authorized", "fabrication_release", "loading_release",
    ):
        assert result[key] is False

def test_document_explains_concomitance_and_unknown_values():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("simultanéité", "aucun coefficient", "arrêt d'urgence", "déséquilibre", "valeurs inconnues"):
        assert phrase in text

def test_csv_is_an_intake_register_with_all_actions():
    rows = (ROOT / "simulation/inputs/mechanical-design/tr24x5_load_action_lines_v1.csv").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 16
    assert rows[0].startswith("action_id,name,category,status")
