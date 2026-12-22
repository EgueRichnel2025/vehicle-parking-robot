#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed audit of supplier offers entered in the TR24x5 intake CSV.

The audit classifies completeness, section correspondence, certificate evidence,
and commercial completeness. It never selects a product or approves material.
"""
from __future__ import annotations

import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
INPUT = ROOT / "simulation/inputs/mechanical-design/tr24x5_supplier_offer_intake_v1.csv"
OUT_DIR = ROOT / "simulation/results/tr24x5_supplier_offer_audit_v1"
OUT_CSV = OUT_DIR / "tr24x5_supplier_offer_audit_v1.csv"
OUT_JSON = OUT_DIR / "tr24x5_supplier_offer_audit_v1.json"

TECHNICAL_FIELDS = (
    "offered_manufacturer",
    "offered_product_designation",
    "offered_section_type",
    "offered_member_orientation",
    "offered_grade",
    "offered_product_standard_and_edition",
    "offered_supply_condition",
    "offered_outer_dimensions_mm",
    "offered_wall_thickness_mm",
    "dimensional_tolerances",
    "external_internal_corner_radii",
    "weld_seam_position_and_internal_bead",
    "certificate_type_and_reference",
    "supplier_documents_reference",
    "heat_lot_traceability",
    "offered_yield_mpa",
    "offered_tensile_mpa",
    "offered_impact_result",
    "offered_cev",
)
COMMERCIAL_FIELDS = (
    "offered_mass_kg_per_m",
    "available_stock_quantity",
    "available_stock_lengths_m",
    "minimum_order_quantity",
    "price_per_m_or_bar",
    "currency",
    "tax_terms",
    "delivery_cost_to_cotonou",
    "incoterm_or_delivery_basis",
    "lead_time",
    "surface_condition_and_corrosion_protection",
    "quote_reference_and_date",
    "quote_validity",
)
RESPONSE_STATUSES = {"NOT_SENT", "SENT", "RECEIVED_PARTIAL", "RECEIVED_COMPLETE"}
REQUIRED_CERTIFICATE_TOKEN = "3.1"
EXPECTED_GRADE = "S355J2H"


def parse_expected_section(label: str) -> dict:
    match = re.fullmatch(r"\s*(SHS|RHS)\s+(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)\s+x\s+(\d+(?:\.\d+)?)\s+mm\s*", label, re.I)
    if not match:
        raise ValueError(f"Unsupported section designation: {label!r}")
    return {
        "form": match.group(1).upper(),
        "width_mm": float(match.group(2)),
        "height_mm": float(match.group(3)),
        "wall_mm": float(match.group(4)),
    }


def numeric_values(text: str) -> list[float]:
    normalized = str(text or "").replace(",", ".")
    # A hyphen between two digits is treated as a range separator (470-630),
    # while a leading minus sign remains a negative value.
    normalized = re.sub(r"(?<=\d)\s*-\s*(?=\d)", "–", normalized)
    return [float(x) for x in re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?", normalized)]


def parse_offered_dimensions(text: str) -> tuple[float, float] | None:
    values = numeric_values(text)
    if len(values) != 2:
        return None
    return values[0], values[1]


def parse_single_number(text: str) -> float | None:
    values = numeric_values(text)
    return values[0] if len(values) == 1 else None


def nonempty(row: dict, field: str) -> bool:
    return bool(str(row.get(field, "")).strip())


def has_offer_data(row: dict) -> bool:
    return any(nonempty(row, field) for field in TECHNICAL_FIELDS + COMMERCIAL_FIELDS)


def audit_row(row: dict) -> dict:
    supplier = row.get("supplier_id", "")
    section = row.get("section", "")
    status = (row.get("response_status") or "NOT_SENT").strip().upper()
    if status not in RESPONSE_STATUSES:
        raise ValueError(f"Unsupported response_status {status!r} for {supplier}/{section}")

    expected = parse_expected_section(section)
    result = {
        "supplier_id": supplier,
        "supplier_name": row.get("supplier_name", ""),
        "section": section,
        "roles": row.get("roles", ""),
        "response_status_entered": status,
        "response_date": row.get("response_date", ""),
        "quote_reference_and_date": row.get("quote_reference_and_date", ""),
        "offered_grade": row.get("offered_grade", ""),
        "expected_grade_reference": EXPECTED_GRADE,
        "offered_section_type": row.get("offered_section_type", ""),
        "offered_outer_dimensions_mm": row.get("offered_outer_dimensions_mm", ""),
        "offered_wall_thickness_mm": row.get("offered_wall_thickness_mm", ""),
        "certificate_type_and_reference": row.get("certificate_type_and_reference", ""),
        "heat_lot_traceability": row.get("heat_lot_traceability", ""),
        "missing_technical_fields": [],
        "missing_response_metadata_fields": [],
        "invalid_numeric_fields": [],
        "missing_commercial_fields": [],
        "section_match_status": "NOT_CHECKED",
        "grade_status": "NOT_CHECKED",
        "certificate_status": "NOT_CHECKED",
        "technical_review_status": "",
        "commercial_completeness_status": "",
        "review_required": True,
        "material_selected": False,
        "engineering_approved": False,
    }

    offer_exists = has_offer_data(row)
    if status == "NOT_SENT" and not offer_exists:
        result["technical_review_status"] = "NOT_SENT"
        result["commercial_completeness_status"] = "NO_OFFER"
        result["certificate_status"] = "NOT_RECEIVED"
        result["grade_status"] = "NOT_RECEIVED"
        result["section_match_status"] = "NOT_RECEIVED"
        return result
    if status == "NOT_SENT" and offer_exists:
        result["technical_review_status"] = "DATA_ENTERED_BUT_STATUS_NOT_UPDATED"
    elif status == "SENT" and offer_exists:
        result["technical_review_status"] = "RESPONSE_DATA_ENTERED_BUT_STATUS_NOT_UPDATED"
    elif status == "SENT" and not offer_exists:
        result["technical_review_status"] = "SENT_AWAITING_RESPONSE"
        result["commercial_completeness_status"] = "NO_OFFER"
        result["certificate_status"] = "NOT_RECEIVED"
        result["grade_status"] = "NOT_RECEIVED"
        result["section_match_status"] = "NOT_RECEIVED"
        return result
    elif status in {"RECEIVED_PARTIAL", "RECEIVED_COMPLETE"} and not offer_exists:
        result["technical_review_status"] = "RECEIVED_STATUS_WITHOUT_OFFER_DATA"
        result["commercial_completeness_status"] = "NO_OFFER"
        result["certificate_status"] = "NOT_RECEIVED"
        result["grade_status"] = "NOT_RECEIVED"
        result["section_match_status"] = "NOT_RECEIVED"
        return result

    result["missing_technical_fields"] = [f for f in TECHNICAL_FIELDS if not nonempty(row, f)]
    result["missing_response_metadata_fields"] = [
        field for field in ("response_date", "quote_reference_and_date")
        if not nonempty(row, field)
    ]
    result["missing_commercial_fields"] = [f for f in COMMERCIAL_FIELDS if not nonempty(row, f)]
    numeric_rules = {
        "offered_yield_mpa": lambda value: bool(numeric_values(value)) and all(x > 0 for x in numeric_values(value)),
        "offered_tensile_mpa": lambda value: bool(numeric_values(value)) and all(x > 0 for x in numeric_values(value)),
        "offered_cev": lambda value: bool(numeric_values(value)) and all(x >= 0 for x in numeric_values(value)),
    }
    result["invalid_numeric_fields"] = [
        field for field, valid in numeric_rules.items()
        if nonempty(row, field) and not valid(row[field])
    ]
    if nonempty(row, "offered_mass_kg_per_m"):
        mass_value = parse_single_number(row["offered_mass_kg_per_m"])
        if mass_value is None or mass_value <= 0:
            result["invalid_numeric_fields"].append("offered_mass_kg_per_m")
    result["commercial_completeness_status"] = (
        "COMMERCIAL_FIELDS_COMPLETE_FOR_COMPARISON"
        if not result["missing_commercial_fields"] and "offered_mass_kg_per_m" not in result["invalid_numeric_fields"]
        else "COMMERCIAL_FIELDS_INCOMPLETE_OR_INVALID"
    )

    offered_form = str(row.get("offered_section_type", "")).strip().upper()
    dimensions = parse_offered_dimensions(row.get("offered_outer_dimensions_mm", ""))
    thickness = parse_single_number(row.get("offered_wall_thickness_mm", ""))
    form_match = offered_form == expected["form"]
    if dimensions is None:
        dimension_match = False
        dimension_orientation = "NOT_PARSEABLE"
    else:
        actual_pair = tuple(dimensions)
        expected_pair = (expected["width_mm"], expected["height_mm"])
        if all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(actual_pair, expected_pair)):
            dimension_match = True
            dimension_orientation = "EXPECTED_ORIENTATION"
        elif all(math.isclose(a, b, abs_tol=1e-6) for a, b in zip(actual_pair, expected_pair[::-1])):
            dimension_match = True
            dimension_orientation = "REVERSED_DIMENSION_ORDER_REVIEW_ORIENTATION"
        else:
            dimension_match = False
            dimension_orientation = "DIMENSIONS_DIFFER"
    thickness_match = thickness is not None and math.isclose(thickness, expected["wall_mm"], abs_tol=1e-6)
    if form_match and dimension_match and thickness_match:
        result["section_match_status"] = "MATCHES_REQUESTED_FORM_DIMENSIONS_AND_THICKNESS"
    else:
        result["section_match_status"] = "NONMATCHING_OR_UNVERIFIABLE_SECTION"
    result["dimension_orientation_status"] = dimension_orientation
    result["offered_section_form_matches"] = form_match
    result["offered_dimensions_match"] = dimension_match
    result["offered_thickness_matches"] = thickness_match

    grade = str(row.get("offered_grade", "")).strip().upper().replace(" ", "")
    if not grade:
        result["grade_status"] = "GRADE_MISSING"
    elif grade == EXPECTED_GRADE:
        result["grade_status"] = "S355J2H_REFERENCE_MATCH_PENDING_CERTIFICATE_REVIEW"
    else:
        result["grade_status"] = "ALTERNATE_GRADE_REQUIRES_ENGINEERING_REVIEW"

    certificate = str(row.get("certificate_type_and_reference", "")).upper()
    traceability = str(row.get("heat_lot_traceability", "")).strip()
    if not certificate:
        result["certificate_status"] = "CERTIFICATE_MISSING"
    elif REQUIRED_CERTIFICATE_TOKEN not in certificate:
        result["certificate_status"] = "CERTIFICATE_TYPE_NOT_3_1_REQUIRES_DOCUMENT_REVIEW"
    elif not traceability:
        result["certificate_status"] = "3_1_CLAIM_WITHOUT_HEAT_LOT_TRACEABILITY"
    else:
        result["certificate_status"] = "3_1_AND_TRACEABILITY_DECLARED_DOCUMENT_NOT_VERIFIED"

    if result["technical_review_status"] in {
        "DATA_ENTERED_BUT_STATUS_NOT_UPDATED",
        "RESPONSE_DATA_ENTERED_BUT_STATUS_NOT_UPDATED",
    }:
        pass
    elif result["section_match_status"] != "MATCHES_REQUESTED_FORM_DIMENSIONS_AND_THICKNESS":
        result["technical_review_status"] = "NONMATCHING_OR_UNVERIFIABLE_SECTION"
    elif result["grade_status"] == "ALTERNATE_GRADE_REQUIRES_ENGINEERING_REVIEW":
        result["technical_review_status"] = "ALTERNATE_GRADE_REQUIRES_ENGINEERING_REVIEW"
    elif result["certificate_status"] != "3_1_AND_TRACEABILITY_DECLARED_DOCUMENT_NOT_VERIFIED":
        result["technical_review_status"] = "CERTIFICATE_GAP_OR_TRACEABILITY_UNCONFIRMED"
    elif result["invalid_numeric_fields"]:
        result["technical_review_status"] = "TECHNICAL_RESPONSE_HAS_INVALID_NUMERIC_DATA"
    elif result["missing_response_metadata_fields"]:
        result["technical_review_status"] = "RESPONSE_DATE_OR_QUOTE_REFERENCE_MISSING"
    elif result["missing_technical_fields"]:
        result["technical_review_status"] = "TECHNICAL_RESPONSE_INCOMPLETE"
    else:
        result["technical_review_status"] = "READY_FOR_INDEPENDENT_ENGINEERING_REVIEW"

    # A supplier's declaration is not the underlying certificate or test report.
    # Even the best status above explicitly stops at an independent review gate.
    return result


def audit(rows: list[dict]) -> dict:
    keys = [(row.get("supplier_id", ""), row.get("section", "")) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate supplier/section rows in offer intake CSV")
    if len(rows) != 28:
        raise ValueError(f"Expected 28 intake rows (4 suppliers × 7 sections), found {len(rows)}")

    audited = [audit_row(row) for row in rows]
    counts = Counter(row["technical_review_status"] for row in audited)
    commercial_counts = Counter(row["commercial_completeness_status"] for row in audited)
    per_supplier = {}
    for supplier_id in sorted({row["supplier_id"] for row in audited}):
        supplier_rows = [row for row in audited if row["supplier_id"] == supplier_id]
        per_supplier[supplier_id] = {
            "profile_rows": len(supplier_rows),
            "technical_status_counts": dict(sorted(Counter(row["technical_review_status"] for row in supplier_rows).items())),
            "commercial_status_counts": dict(sorted(Counter(row["commercial_completeness_status"] for row in supplier_rows).items())),
            "responses_received": sum(row["response_status_entered"] in {"RECEIVED_PARTIAL", "RECEIVED_COMPLETE"} for row in supplier_rows),
        }
    return {
        "case": "tr24x5_supplier_offer_audit_v1",
        "status": "OFFER_INTAKE_AUDIT_ONLY_NO_MATERIAL_SELECTION_OR_APPROVAL",
        "input_csv": str(INPUT.relative_to(ROOT)),
        "supplier_count": len({row["supplier_id"] for row in rows}),
        "profile_line_count": len({row["section"] for row in rows}),
        "supplier_profile_rows": len(rows),
        "technical_review_status_counts": dict(sorted(counts.items())),
        "commercial_completeness_counts": dict(sorted(commercial_counts.items())),
        "supplier_summaries": per_supplier,
        "ready_for_independent_engineering_review": sum(
            row["technical_review_status"] == "READY_FOR_INDEPENDENT_ENGINEERING_REVIEW" for row in audited
        ),
        "supplier_responses_received": sum(
            row["response_status_entered"] in {"RECEIVED_PARTIAL", "RECEIVED_COMPLETE"} for row in audited
        ),
        "material_selected": False,
        "engineering_approved": False,
        "fabrication_release": False,
        "structural_release": False,
        "limitations": [
            "The audit checks declared CSV fields only; it does not authenticate certificates, laboratory reports, mill markings or supplier identity.",
            "A 3.1 certificate declaration and heat/lot text must be checked against the actual certificate and delivered product.",
            "S355J2H is a quotation reference, not an approved project material. Alternate grades require a separate engineering decision.",
            "No design tolerance, section substitution, product standard edition or orientation is automatically accepted by this script.",
            "Commercial completeness does not imply technical suitability, and technical completeness does not imply commercial preference.",
            "READY_FOR_INDEPENDENT_ENGINEERING_REVIEW is not material approval, structural release, fabrication release or permission to load the bench.",
        ],
        "next_action": "Enter dated supplier responses in the intake CSV, attach and verify source documents separately, then submit technically complete offers for independent engineering review.",
        "row_results": audited,
    }


def main() -> None:
    if not INPUT.is_file():
        raise FileNotFoundError(f"Offer intake CSV not found: {INPUT}")
    with INPUT.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    result = audit(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as handle:
        fields = list(dict.fromkeys(
            field for row in result["row_results"] for field in row.keys()
        ))
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result["row_results"])
    summary = {k: v for k, v in result.items() if k != "row_results"}
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
