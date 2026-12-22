# SPDX-License-Identifier: Apache-2.0
"""Tests for the TR24x5 profile supplier and material research register."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "simulation/inputs/mechanical-design/tr24x5_profile_supplier_register_v1.json"
AUDIT_SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_profile_supplier_register_v1.py"
AUDIT = ROOT / "simulation/results/tr24x5_profile_supplier_register_v1/tr24x5_profile_supplier_register_v1.json"
TEMPLATE = ROOT / "simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json"


def load(path: Path):
    assert path.is_file()
    return json.loads(path.read_text(encoding="utf-8"))


def test_register_contains_nine_catalogue_role_matches_and_seven_quote_lines():
    data = load(REGISTER)
    products = data["manufacturer_catalogue_reference"]["catalogue_candidates_by_role"]
    assert len(products["crosshead"]) == 3
    assert len(products["columns"]) == 3
    assert len(products["base_members"]) == 3
    assert sum(map(len, products.values())) == 9
    assert len(data["unique_quote_line_items"]) == 7
    assert all(item["catalogue_state"] == "REGULARLY_ROLLED" for group in products.values() for item in group)


def test_manufacturer_grade_remains_a_candidate_not_a_selected_material():
    data = load(REGISTER)
    ref = data["manufacturer_catalogue_reference"]
    assert ref["grade"] == "S355J2H"
    assert ref["product_standard_as_published"] == "EN 10219"
    assert ref["mechanical_properties_from_product_datasheet"]["minimum_yield_strength_mpa"] == 355.0
    assert ref["inspection_and_lengths"]["inspection_certificate"].startswith("EN 10204 type 3.1")
    assert all(item["material_selection_status"] == "NOT_SELECTED"
               for group in ref["catalogue_candidates_by_role"].values() for item in group)


def test_local_supplier_evidence_does_not_claim_confirmed_structural_stock():
    data = load(REGISTER)
    suppliers = data["local_supplier_enquiry_register"]
    assert len(suppliers) == 4
    assert all(not item["evidence_status"].startswith("CONFIRMED_STOCK") for item in suppliers)
    assert data["selection_decision"]["selected_supplier"] is None
    assert data["selection_decision"]["selected_grade"] is None
    assert data["selection_decision"]["fabrication_release"] is False


def test_supplier_catalogue_grade_is_not_inferred_from_unrelated_sheet_product():
    data = load(REGISTER)
    kodama = next(item for item in data["local_supplier_enquiry_register"] if item["supplier"].startswith("KODAMA"))
    assert "S235JR" in kodama["public_product_evidence"]
    assert "not the hollow tubes" in kodama["public_product_evidence"]
    assert "EN_10219_2_2019" in data["standards_watch"]
    assert data["standards_watch"]["EN_10219_2_2019"]["status_at_register_date"].startswith("CURRENT")
    assert data["standards_watch"]["prEN_10219_1_2026"]["status_at_register_date"].startswith("DRAFT")


def test_quote_request_requires_material_traceability_and_geometry_details():
    data = load(REGISTER)
    required = data["minimum_supplier_response_fields"]
    for phrase in ("product standard and edition", "steel grade and supply condition",
                   "external and internal corner radii", "longitudinal weld seam location",
                   "EN 10204 3.1 inspection certificate", "heat/lot traceability"):
        assert any(phrase in item for item in required)


def test_structural_template_links_research_without_populating_selected_fields():
    data = load(TEMPLATE)
    assert data["profile_supplier_research"]["status"] == "CATALOGUE_MATCHES_FOUND_LOCAL_QUOTES_AND_BATCH_CERTIFICATES_PENDING"
    assert data["material"]["specification_and_grade"] is None
    assert data["member_profiles"]["crosshead"]["section_type"] is None
    assert data["member_profiles"]["columns"]["section_type"] is None
    assert data["member_profiles"]["base_members"]["section_type"] is None


def test_audit_script_reports_zero_local_quotes_and_no_selection():
    subprocess.run([sys.executable, str(AUDIT_SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    data = load(AUDIT)
    assert data["status"] == "CATALOGUE_CANDIDATES_IDENTIFIED_LOCAL_SUPPLY_UNVERIFIED_NO_SELECTION"
    assert data["candidate_counts"]["total_role_candidate_rows"] == 9
    assert data["candidate_counts"]["unique_quote_line_items"] == 7
    assert data["local_supplier_enquiries"]["supplier_leads"] == 4
    assert data["local_supplier_enquiries"]["exact_size_grade_certificate_confirmed"] == 0
    assert data["local_supplier_enquiries"]["dated_quotations_received"] == 0
    assert data["material_selection_complete"] is False
