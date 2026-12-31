# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the ROB-02 structural evidence gate."""
from __future__ import annotations
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = runpy.run_path(str(ROOT / "simulation/experiments/mechanical-design/build_rob02_structural_evidence_readiness_audit_v1.py"))
REPORT = AUDIT["build_report"]()


def test_readiness_report_keeps_geometry_and_assumptions_distinct():
    by_id = {item["id"]: item for item in REPORT["evidence"]}
    assert by_id["BODY_GEOMETRY"]["status"] == "VISUAL_PROXY_ONLY"
    assert by_id["UNDERBODY_COMPONENTS"]["status"] == "ESTIMATED"
    assert by_id["AXLE_LOAD_SPLIT"]["status"] == "ASSUMPTION"
    assert by_id["SUPPORTS"]["status"] == "PLACEHOLDER"


def test_no_structural_or_manufacturing_release_is_implied():
    summary = REPORT["summary"]
    assert summary["structural_analysis_authorized"] is False
    assert summary["manufacturing_release"] is False
    assert summary["loaded_operation_release"] is False
    assert all(gate["status"] in {"BLOCKED", "NOT_AUTHORIZED"} for gate in REPORT["release_gates"])


def test_load_and_joint_inputs_are_explicitly_missing():
    joined = " ".join(REPORT["missing_inputs"]).lower()
    for term in ("ground reactions", "shaft torque", "wall thickness", "material", "weld", "fatigue"):
        assert term in joined


def test_rob02_and_mob01_remain_blocked():
    assert "ROB-02 and MOB-01 remain BLOCKED" in REPORT["decision"]
