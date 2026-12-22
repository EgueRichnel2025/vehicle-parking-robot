# SPDX-License-Identifier: Apache-2.0
"""Tests for the fail-closed TR24x5 supplier offer intake audit."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_supplier_offers_v1.py"
INPUT = ROOT / "simulation/inputs/mechanical-design/tr24x5_supplier_offer_intake_v1.csv"
OUT_DIR = ROOT / "simulation/results/tr24x5_supplier_offer_audit_v1"
OUT_CSV = OUT_DIR / "tr24x5_supplier_offer_audit_v1.csv"
OUT_JSON = OUT_DIR / "tr24x5_supplier_offer_audit_v1.json"

spec = importlib.util.spec_from_file_location("supplier_offer_audit", SCRIPT)
audit_module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(audit_module)


def intake_rows():
    with INPUT.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def complete_offer(row: dict) -> dict:
    result = dict(row)
    expected = audit_module.parse_expected_section(result["section"])
    result.update({
        "response_status": "RECEIVED_COMPLETE",
        "sent_date": "2026-12-23",
        "response_date": "2026-12-24",
        "quote_reference_and_date": "Q-2026-001 / 2026-12-24",
        "offered_manufacturer": "Example manufacturer",
        "offered_product_designation": "Structural hollow section example",
        "offered_section_type": expected["form"],
        "offered_member_orientation": "80 mm dimension vertical; subject to drawing review",
        "offered_grade": "S355J2H",
        "offered_product_standard_and_edition": "EN 10219-2:2019",
        "offered_supply_condition": "As manufactured",
        "offered_outer_dimensions_mm": f'{expected["width_mm"]} x {expected["height_mm"]} mm',
        "offered_wall_thickness_mm": f'{expected["wall_mm"]} mm',
        "dimensional_tolerances": "Declared per supplier datasheet",
        "external_internal_corner_radii": "External 1.5t; internal not stated in product data",
        "weld_seam_position_and_internal_bead": "Seam at one face; internal bead condition declared",
        "certificate_type_and_reference": "EN 10204 type 3.1, certificate CERT-001",
        "supplier_documents_reference": "CERT-001.pdf; product-datasheet.pdf; stock-marking-photo.jpg",
        "heat_lot_traceability": "Heat H123 / lot L456; traceability statement supplied",
        "offered_yield_mpa": "355 MPa minimum",
        "offered_tensile_mpa": "470-630 MPa",
        "offered_impact_result": "27 J at -20 C",
        "offered_cev": "0.45 maximum",
        "offered_mass_kg_per_m": "9.55",
        "available_stock_quantity": "2 bars",
        "available_stock_lengths_m": "6 m",
        "minimum_order_quantity": "1 bar",
        "price_per_m_or_bar": "100000",
        "currency": "XOF",
        "tax_terms": "VAT included",
        "delivery_cost_to_cotonou": "5000",
        "incoterm_or_delivery_basis": "Delivered Cotonou",
        "lead_time": "3 days",
        "surface_condition_and_corrosion_protection": "Black, mill finish",
        "quote_validity": "15 days",
    })
    return result


def test_empty_intake_has_28_not_sent_rows_and_no_fabricated_offer():
    rows = intake_rows()
    assert len(rows) == 28
    assert {row["response_status"] for row in rows} == {"NOT_SENT"}
    assert all(not row["offered_grade"] and not row["price_per_m_or_bar"] for row in rows)
    result = audit_module.audit(rows)
    assert result["technical_review_status_counts"] == {"NOT_SENT": 28}
    assert result["ready_for_independent_engineering_review"] == 0
    assert result["material_selected"] is False
    assert result["engineering_approved"] is False


def test_complete_exact_offer_only_reaches_independent_engineering_review():
    row = complete_offer(intake_rows()[0])
    result = audit_module.audit_row(row)
    assert result["section_match_status"] == "MATCHES_REQUESTED_FORM_DIMENSIONS_AND_THICKNESS"
    assert result["grade_status"] == "S355J2H_REFERENCE_MATCH_PENDING_CERTIFICATE_REVIEW"
    assert result["certificate_status"] == "3_1_AND_TRACEABILITY_DECLARED_DOCUMENT_NOT_VERIFIED"
    assert result["technical_review_status"] == "READY_FOR_INDEPENDENT_ENGINEERING_REVIEW"
    assert result["commercial_completeness_status"] == "COMMERCIAL_FIELDS_COMPLETE_FOR_COMPARISON"
    assert result["material_selected"] is False
    assert result["engineering_approved"] is False


def test_alternate_grade_is_not_auto_rejected_or_auto_accepted():
    row = complete_offer(intake_rows()[0])
    row["offered_grade"] = "S275JR"
    result = audit_module.audit_row(row)
    assert result["grade_status"] == "ALTERNATE_GRADE_REQUIRES_ENGINEERING_REVIEW"
    assert result["technical_review_status"] == "ALTERNATE_GRADE_REQUIRES_ENGINEERING_REVIEW"


def test_nonmatching_thickness_blocks_engineering_review_readiness():
    row = complete_offer(intake_rows()[0])
    row["offered_wall_thickness_mm"] = "3 mm"
    result = audit_module.audit_row(row)
    assert result["section_match_status"] == "NONMATCHING_OR_UNVERIFIABLE_SECTION"
    assert result["technical_review_status"] == "NONMATCHING_OR_UNVERIFIABLE_SECTION"


def test_missing_heat_lot_traceability_creates_certificate_gap():
    row = complete_offer(intake_rows()[0])
    row["heat_lot_traceability"] = ""
    result = audit_module.audit_row(row)
    assert result["certificate_status"] == "3_1_CLAIM_WITHOUT_HEAT_LOT_TRACEABILITY"
    assert result["technical_review_status"] == "CERTIFICATE_GAP_OR_TRACEABILITY_UNCONFIRMED"


def test_incomplete_technical_response_is_not_ready():
    row = complete_offer(intake_rows()[0])
    row["external_internal_corner_radii"] = ""
    result = audit_module.audit_row(row)
    assert "external_internal_corner_radii" in result["missing_technical_fields"]
    assert result["technical_review_status"] == "TECHNICAL_RESPONSE_INCOMPLETE"


def test_received_status_without_any_offer_data_is_flagged():
    row = dict(intake_rows()[0])
    row["response_status"] = "RECEIVED_COMPLETE"
    result = audit_module.audit_row(row)
    assert result["technical_review_status"] == "RECEIVED_STATUS_WITHOUT_OFFER_DATA"


def test_missing_quote_reference_or_response_date_blocks_review_readiness():
    row = complete_offer(intake_rows()[0])
    row["quote_reference_and_date"] = ""
    result = audit_module.audit_row(row)
    assert "quote_reference_and_date" in result["missing_response_metadata_fields"]
    assert result["technical_review_status"] == "RESPONSE_DATE_OR_QUOTE_REFERENCE_MISSING"


def test_supplier_document_references_are_required_for_review_readiness():
    row = complete_offer(intake_rows()[0])
    row["supplier_documents_reference"] = ""
    result = audit_module.audit_row(row)
    assert "supplier_documents_reference" in result["missing_technical_fields"]
    assert result["technical_review_status"] == "TECHNICAL_RESPONSE_INCOMPLETE"


def test_invalid_numeric_properties_are_flagged():
    row = complete_offer(intake_rows()[0])
    row["offered_yield_mpa"] = "to be confirmed"
    result = audit_module.audit_row(row)
    assert "offered_yield_mpa" in result["invalid_numeric_fields"]
    assert result["technical_review_status"] == "TECHNICAL_RESPONSE_HAS_INVALID_NUMERIC_DATA"


def test_missing_member_orientation_blocks_a_complete_offer():
    row = complete_offer(next(x for x in intake_rows() if x["section"].startswith("RHS 80/60")))
    row["offered_member_orientation"] = ""
    result = audit_module.audit_row(row)
    assert "offered_member_orientation" in result["missing_technical_fields"]
    assert result["technical_review_status"] == "TECHNICAL_RESPONSE_INCOMPLETE"


def test_negative_strength_or_cev_values_are_invalid():
    row = complete_offer(intake_rows()[0])
    row["offered_yield_mpa"] = "-355 MPa"
    row["offered_cev"] = "-0.2"
    result = audit_module.audit_row(row)
    assert "offered_yield_mpa" in result["invalid_numeric_fields"]
    assert "offered_cev" in result["invalid_numeric_fields"]
    assert result["technical_review_status"] == "TECHNICAL_RESPONSE_HAS_INVALID_NUMERIC_DATA"


def test_reversed_rectangular_dimensions_require_orientation_review():
    row = complete_offer(next(x for x in intake_rows() if x["section"].startswith("RHS 80/60")))
    row["offered_outer_dimensions_mm"] = "60 x 80 mm"
    result = audit_module.audit_row(row)
    assert result["section_match_status"] == "MATCHES_REQUESTED_FORM_DIMENSIONS_AND_THICKNESS"
    assert result["dimension_orientation_status"] == "REVERSED_DIMENSION_ORDER_REVIEW_ORIENTATION"


def test_entered_offer_data_without_status_update_is_flagged():
    row = dict(intake_rows()[0])
    row["offered_grade"] = "S355J2H"
    result = audit_module.audit_row(row)
    assert result["technical_review_status"] == "DATA_ENTERED_BUT_STATUS_NOT_UPDATED"


def test_offer_data_entered_while_status_still_sent_is_flagged():
    row = complete_offer(intake_rows()[0])
    row["response_status"] = "SENT"
    result = audit_module.audit_row(row)
    assert result["technical_review_status"] == "RESPONSE_DATA_ENTERED_BUT_STATUS_NOT_UPDATED"


def test_invalid_status_and_duplicate_supplier_section_rows_fail_closed():
    row = dict(intake_rows()[0])
    row["response_status"] = "APPROVED"
    try:
        audit_module.audit_row(row)
    except ValueError as exc:
        assert "Unsupported response_status" in str(exc)
    else:
        raise AssertionError("Invalid response status must be rejected")
    rows = intake_rows()
    rows.append(dict(rows[0]))
    try:
        audit_module.audit(rows)
    except ValueError as exc:
        assert "Duplicate supplier/section" in str(exc)
    else:
        raise AssertionError("Duplicate supplier/section rows must be rejected")


def test_audit_output_is_summary_only_and_keeps_release_flags_false():
    assert OUT_CSV.is_file() and OUT_JSON.is_file()
    data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    assert data["status"] == "OFFER_INTAKE_AUDIT_ONLY_NO_MATERIAL_SELECTION_OR_APPROVAL"
    assert data["supplier_profile_rows"] == 28
    assert data["material_selected"] is False
    assert data["engineering_approved"] is False
    assert data["fabrication_release"] is False
    assert data["structural_release"] is False
