#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit traceability and completeness of the TR24x5 section supplier register.

This does not select a supplier or approve a structural material. It only
summarizes published catalogue evidence versus unverified local procurement.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
INPUT = ROOT / "simulation/inputs/mechanical-design/tr24x5_profile_supplier_register_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_profile_supplier_register_v1"
OUT = OUT_DIR / "tr24x5_profile_supplier_register_v1.json"


def load_register() -> dict:
    data = json.loads(INPUT.read_text(encoding="utf-8"))
    if data.get("status") != "PRELIMINARY_CATALOGUE_MATCH_NO_LOCAL_QUOTE_NO_MATERIAL_SELECTION":
        raise ValueError("Supplier register status must remain preliminary until evidence is supplied")
    return data


def audit(data: dict) -> dict:
    catalog = data["manufacturer_catalogue_reference"]
    all_roles = catalog["catalogue_candidates_by_role"]
    candidates = [item for role in ("crosshead", "columns", "base_members") for item in all_roles[role]]
    supplier_rows = data["local_supplier_enquiry_register"]
    unique_items = data["unique_quote_line_items"]

    if len(candidates) != 9:
        raise ValueError(f"Expected 9 role-specific candidates, found {len(candidates)}")
    ids = [item["candidate_id"] for item in candidates]
    if len(set(ids)) != len(ids):
        raise ValueError("Candidate IDs must be unique")
    if any(item["catalogue_state"] != "REGULARLY_ROLLED" for item in candidates):
        raise ValueError("All catalogue rows must be checked against the Forcon 355 product table")
    if any(item["manufacturer_grade_candidate"] != "S355J2H" for item in candidates):
        raise ValueError("Catalogue candidate grade mismatch")
    if any(item["material_selection_status"] != "NOT_SELECTED" for item in candidates):
        raise ValueError("A product candidate has been accidentally selected")
    if len(unique_items) != 7:
        raise ValueError(f"Expected 7 unique quote lines, found {len(unique_items)}")
    if len(supplier_rows) < 3:
        raise ValueError("Expected at least three local supplier enquiry leads")
    if any(row["evidence_status"].startswith("CONFIRMED_STOCK") for row in supplier_rows):
        raise ValueError("Local stock may not be claimed confirmed without a dated quote/stock response")
    if any(row["selected_supplier"] if "selected_supplier" in row else False for row in supplier_rows):
        raise ValueError("Supplier selection is not part of this research phase")
    decision = data["selection_decision"]
    if any(decision.get(key) is not None for key in ("selected_supplier", "selected_product", "selected_grade", "selected_product_standard")):
        raise ValueError("Selection fields must remain null pending supplier evidence")
    if decision.get("fabrication_release") is not False or decision.get("structural_release") is not False:
        raise ValueError("Release flags must remain false")

    return {
        "case": "tr24x5_profile_supplier_register_audit_v1",
        "status": "CATALOGUE_CANDIDATES_IDENTIFIED_LOCAL_SUPPLY_UNVERIFIED_NO_SELECTION",
        "input_register": str(INPUT.relative_to(ROOT)),
        "candidate_counts": {
            "crosshead_role_candidates": len(all_roles["crosshead"]),
            "column_role_candidates": len(all_roles["columns"]),
            "base_member_role_candidates": len(all_roles["base_members"]),
            "total_role_candidate_rows": len(candidates),
            "unique_quote_line_items": len(unique_items),
        },
        "manufacturer_catalogue": {
            "manufacturer": catalog["manufacturer"],
            "product_family": catalog["product_family"],
            "grade_candidate": catalog["grade"],
            "catalogue_exact_size_thickness_matches": len(candidates),
            "interpretation": "Manufacturer catalogue range evidence only; stock and delivery to Benin not checked.",
        },
        "local_supplier_enquiries": {
            "supplier_leads": len(supplier_rows),
            "exact_size_grade_certificate_confirmed": 0,
            "dated_quotations_received": 0,
        },
        "required_response_fields": len(data["minimum_supplier_response_fields"]),
        "selected_supplier": None,
        "selected_grade": None,
        "material_selection_complete": False,
        "fabrication_release": False,
        "structural_release": False,
        "next_action": "Obtain written quotations and batch-specific traceable material evidence for the seven unique section/thickness line items; compare cost, lead time, tolerances, corner radii, seam position and delivery to Cotonou.",
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result = audit(load_register())
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
