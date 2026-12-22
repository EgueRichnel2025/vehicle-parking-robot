# SPDX-License-Identifier: Apache-2.0
"""Tests for the qualitative TR24x5 connection process decision matrix."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_connection_process_decision_matrix_v1.py"
SOURCE = ROOT / "cad/assemblies/test-benches/tr24x5_connection_architecture_study_v1/tr24x5_connection_architecture_study_v1.json"
OUT = ROOT / "simulation/results/tr24x5_connection_process_decision_matrix_v1/tr24x5_connection_process_decision_matrix_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-connection-process-decision-matrix-v1.md"
TEMPLATE = ROOT / "simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json"


def data():
    return json.loads(OUT.read_text(encoding="utf-8"))


def test_matrix_covers_all_nine_existing_topologies_without_creating_new_ones():
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    result = data()
    assert len(result["alternatives"]) == 9
    assert {(x["interface"], x["code"]) for x in result["alternatives"]} == {
        (x["interface"], x["code"]) for x in source["alternatives"]
    }


def test_every_topology_has_welded_bolted_and_hybrid_process_routes():
    for alt in data()["alternatives"]:
        assert set(alt["process_fit"]) == {"welded", "bolted", "hybrid"}
        assert all(
            alt["process_fit"][process]["conceptual_compatibility"]
            and alt["process_fit"][process]["assessment"]
            for process in ("welded", "bolted", "hybrid")
        )


def test_floor_support_distinguishes_steel_connection_from_concrete_anchorage():
    result = data()
    floor = [x for x in result["alternatives"] if x["interface"] == "FLOOR_SUPPORT"]
    assert len(floor) == 3
    for alt in floor:
        for process in ("welded", "bolted", "hybrid"):
            assessment = alt["process_fit"][process]["assessment"].lower()
            assert "concrete" in assessment or "slab" in assessment or "anchor" in assessment
    assert "welded-only connection to an existing concrete slab" in " ".join(result["cross_interface_decision_rules"])


def test_process_family_comparison_has_specific_shop_and_inspection_evidence():
    families = data()["process_family_comparison"]
    assert set(families) == {"welded", "bolted", "hybrid"}
    for family in families.values():
        assert family["advantages"]
        assert family["risks_and_evidence"]
        assert family["required_shop_evidence"]
        assert family["maintenance_and_reversibility"]


def test_interface_demands_are_explicitly_not_connector_capacities():
    result = data()
    demand = result["interface_demand_context"]["screening_demands_at_reference_nodes_not_connector_capacities"]
    for key in ("TOP_FRAME_JOINT", "BASE_COLUMN_JOINT", "FLOOR_SUPPORT"):
        assert demand[key]["max_force_and_moment_may_be_from_different_cases"] is True
    assert "not a code factor" in result["source_cases"]["load_sensitivity_multipliers"].__repr__() or "sensitivity" in result["source_cases"].__repr__().lower()
    floor = result["interface_demand_context"]["interface_mapping_and_qualifiers"]["FLOOR_SUPPORT"]
    assert "Anchor" in floor["qualifier"] or "anchor" in floor["qualifier"]


def test_no_topology_process_material_or_release_is_selected():
    decisions = data()["decisions"]
    assert all(value is None for value in decisions["selected_topology_by_interface"].values())
    assert all(value is None for value in decisions["selected_process_by_interface"].values())
    assert decisions["material_or_profile_selected"] is False
    assert decisions["connection_dimensioning_complete"] is False
    assert decisions["local_fea_authorized"] is False
    assert decisions["fabrication_release"] is False
    assert decisions["structural_release"] is False
    assert data()["status"] == "QUALITATIVE_TOPOLOGY_AND_PROCESS_SCREEN_NO_SELECTION_NO_DIMENSIONING"


def test_selection_inputs_cover_supplier_shop_slab_and_load_requirements():
    required = " ".join(data()["required_inputs_before_selection"]).lower()
    for term in ("profile", "design code", "welding", "drilling", "slab", "corrosion", "fatigue", "cost"):
        assert term in required


def test_template_links_matrix_without_filling_selected_topology_or_process():
    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    section = template["connection_architecture_research"]
    assert section["decision_matrix_reference"].endswith("tr24x5_connection_process_decision_matrix_v1.json")
    assert section["selection_effect"] == "REFERENCE_ONLY_SELECTED_TOPOLOGY_AND_PROCESS_FIELDS_REMAIN_NULL"
    for interface in ("top_joint", "base_column_joint", "floor_support"):
        node = template[interface]
        key = "selected_topology" if interface != "floor_support" else "selected_topology"
        assert node[key] is None
    assert template["top_joint"]["connection_process"] is None
    assert template["base_column_joint"]["connection_process"] is None


def test_document_explains_nonselection_and_floor_anchor_distinction():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("soudée", "boulonnée", "mixte", "béton", "aucune option", "aucun joint n'est dimensionné"):
        assert phrase in text


def test_builder_reproduces_matrix_from_existing_atlas():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = data()
    assert len(result["alternatives"]) == 9
    assert result["decisions"]["selected_process_by_interface"]["TOP_FRAME_JOINT"] is None
