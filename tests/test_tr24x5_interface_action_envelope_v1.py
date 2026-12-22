# SPDX-License-Identifier: Apache-2.0
"""Tests for case-concurrent TR24x5 interface action envelopes."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_interface_action_envelope_v1.py"
OUT = ROOT / "simulation/results/tr24x5_interface_action_envelope_v1"
REPORT = OUT / "tr24x5_interface_action_envelope_v1.json"
TABLE = OUT / "tr24x5_interface_action_envelope_v1.csv"

def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))

def table():
    with TABLE.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))

def test_envelope_dimensions_match_all_source_interfaces_and_channels():
    data = report()
    dims = data["source_dimensions"]
    assert dims == {"cases_per_interface": 1458, "source_rows": 20412,
                    "interfaces": 8, "action_channels": 14, "envelope_records": 28}
    assert len(data["interfaces"]) == 8
    assert len(table()) == 28

def test_every_channel_has_both_concurrent_extrema_and_complete_vectors():
    for interface in report()["interfaces"].values():
        for channel in interface.values():
            assert channel["case_count"] == 1458
            for key in ("maximum_force_case_with_concurrent_moment",
                        "maximum_moment_case_with_concurrent_force"):
                record = channel[key]
                assert len(record["force_vector_N"]) == 3
                assert len(record["moment_vector_Nmm"]) == 3
                assert record["case"]["case_index"] > 0
                assert "same source row" in record["concurrency_note"]

def test_floor_reactions_are_not_mislabelled_as_anchor_forces():
    data = report()
    for interface_id in ("FOOT_FRONT_LEFT", "FOOT_FRONT_RIGHT", "FOOT_REAR_LEFT", "FOOT_REAR_RIGHT"):
        for channel in data["interfaces"][interface_id].values():
            assert channel["action_type"] == "FLOOR_SUPPORT_REACTION"
            for key in ("maximum_force_case_with_concurrent_moment",
                        "maximum_moment_case_with_concurrent_force"):
                record = channel[key]
                assert record["action_source"] == "FLOOR_SUPPORT_REACTION_GLOBAL"
                assert "physical_end_point_xyz_mm" not in record

def test_internal_member_end_actions_remain_distinct_from_connector_loads():
    data = report()
    for interface_id in ("TOP_LEFT", "TOP_RIGHT", "BASE_COLUMN_LEFT", "BASE_COLUMN_RIGHT"):
        for channel in data["interfaces"][interface_id].values():
            assert channel["action_type"] == "INTERNAL_MEMBER_END_ACTION"
            assert channel["maximum_force_case_with_concurrent_moment"]["action_source"] == "ELEMENT_END_ACTION_GLOBAL"
    assert any("action-reaction" in item for item in data["interpretation_rules"])

def test_maximum_force_and_moment_records_retain_case_metadata():
    for row in table():
        assert row["case_index"]
        assert row["crosshead"] and row["column"] and row["base"]
        assert row["load_multiplier_sensitivity"] in ("1.0", "1.5", "2.0")
        assert row["action_source"] in ("ELEMENT_END_ACTION_GLOBAL", "FLOOR_SUPPORT_REACTION_GLOBAL")

def test_sensitivity_multipliers_are_not_promoted_to_code_factors():
    data = report()
    assert any("not code load or safety factors" in item for item in data["interpretation_rules"])
    assert data["decision"].endswith("NO_FABRICATION_OR_LOADING_RELEASE")

def test_builder_reproduces_the_envelope_outputs():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    assert report()["source_dimensions"]["envelope_records"] == 28
    assert len(table()) == 28
