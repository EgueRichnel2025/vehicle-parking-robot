#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build supplier-specific RFQ tracking rows from the approved research register.

The generator does not contact suppliers and does not imply that any product is
available, certified, selected, or approved for structural use.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REGISTER = ROOT / "simulation/inputs/mechanical-design/tr24x5_profile_supplier_register_v1.json"
QUOTE_LINES = ROOT / "simulation/inputs/mechanical-design/tr24x5_profile_supplier_quote_lines_v1.csv"
OUT_DIR = ROOT / "simulation/results/tr24x5_supplier_rfq_pack_v1"
OUT_CSV = OUT_DIR / "tr24x5_supplier_rfq_tracking_v1.csv"
OUT_JSON = OUT_DIR / "tr24x5_supplier_rfq_pack_v1.json"


def supplier_id(name: str) -> str:
    folded = name.lower()
    if folded.startswith("siab"):
        return "SIAB"
    if folded.startswith("jlo"):
        return "JLO"
    if folded.startswith("kodama"):
        return "KODAMA"
    if folded.startswith("découpe") or folded.startswith("decoupe"):
        return "DECOUPE_LASER"
    return re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")


def build() -> tuple[list[dict], dict]:
    register = json.loads(REGISTER.read_text(encoding="utf-8"))
    suppliers = register["local_supplier_enquiry_register"]
    with QUOTE_LINES.open(newline="", encoding="utf-8-sig") as handle:
        quote_lines = list(csv.DictReader(handle))

    if len(suppliers) != 4:
        raise ValueError(f"Expected 4 local enquiry leads, received {len(suppliers)}")
    if len(quote_lines) != 7:
        raise ValueError(f"Expected 7 unique quote lines, received {len(quote_lines)}")

    rows: list[dict] = []
    for supplier in suppliers:
        for line in quote_lines:
            rows.append({
                "supplier_id": supplier_id(supplier["supplier"]),
                "supplier_name": supplier["supplier"],
                "supplier_location": supplier.get("location", ""),
                "contact_phone": supplier.get("contact_phone", ""),
                "contact_email": supplier.get("contact_email", ""),
                "public_evidence_status": supplier["evidence_status"],
                "public_source_url": supplier["source_url"],
                "section": line["section"],
                "roles": line["roles"],
                "preliminary_net_member_schedule": line["preliminary_net_member_schedule"],
                "preliminary_total_net_length_m": line["preliminary_total_net_member_length_m"],
                "theoretical_mass_kg_per_m": line["ideal_sharp_corner_mass_kg_per_m"],
                "theoretical_total_mass_estimate_kg": line["theoretical_total_mass_estimate_kg"],
                "requested_grade_reference_not_selected": "S355J2H is a quotation reference only; state actual offered grade or alternative.",
                "required_product_standard_response": "State exact structural hollow-section product standard and edition; EN 10219 is the project reference to assess.",
                "required_certificate_response": "EN 10204 type 3.1 with heat/lot traceability requested; if unavailable, state exact documents supplied.",
                "offered_manufacturer": "",
                "offered_product_designation": "",
                "offered_grade": "",
                "offered_product_standard_and_edition": "",
                "offered_supply_condition": "",
                "offered_outer_dimensions_mm": "",
                "offered_wall_thickness_mm": "",
                "dimensional_tolerances": "",
                "external_internal_corner_radii": "",
                "weld_seam_position_and_internal_bead": "",
                "certificate_type_and_reference": "",
                "heat_lot_traceability": "",
                "offered_yield_mpa": "",
                "offered_tensile_mpa": "",
                "offered_impact_result": "",
                "offered_cev": "",
                "offered_mass_kg_per_m": "",
                "available_stock_quantity": "",
                "available_stock_lengths_m": "",
                "minimum_order_quantity": "",
                "price_per_m_or_bar": "",
                "currency": "",
                "tax_terms": "",
                "delivery_cost_to_cotonou": "",
                "incoterm_or_delivery_basis": "",
                "lead_time": "",
                "surface_condition_and_corrosion_protection": "",
                "quote_reference_and_date": "",
                "quote_validity": "",
                "response_status": "NOT_SENT",
                "sent_date": "",
                "response_date": "",
                "review_notes": "",
            })

    manifest = {
        "case": "tr24x5_supplier_rfq_pack_v1",
        "date": "2026-12-22",
        "status": "RFQ_DRAFT_PREPARED_NOT_SENT_NO_SUPPLIER_CONTACTED",
        "supplier_count": len(suppliers),
        "unique_profile_quote_lines": len(quote_lines),
        "supplier_profile_tracking_rows": len(rows),
        "supplier_ids": [supplier_id(x["supplier"]) for x in suppliers],
        "source_register": str(REGISTER.relative_to(ROOT)),
        "source_quote_lines": str(QUOTE_LINES.relative_to(ROOT)),
        "tracking_csv": str(OUT_CSV.relative_to(ROOT)),
        "important_limits": [
            "No email, call, WhatsApp message or other supplier contact was sent.",
            "Public product evidence is not proof of current stock, dimensions, grade, certificate, price or delivery.",
            "S355J2H is a quote reference only and is not a selected or approved material.",
            "EN 10219 is a candidate product reference; supplier must state the actual standard and edition of the offered product.",
            "Net member lengths are preliminary geometric quantities, not final cutting instructions or a bill of materials.",
            "Mass estimates use ideal sharp-corner sections and are not certified product masses.",
            "No substitute section, grade or certificate is accepted without engineering review.",
        ],
        "all_rows_initial_status": "NOT_SENT",
    }
    return rows, manifest


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows, manifest = build()
    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    OUT_JSON.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": manifest["status"],
        "suppliers": manifest["supplier_count"],
        "profile_lines": manifest["unique_profile_quote_lines"],
        "tracking_rows": manifest["supplier_profile_tracking_rows"],
        "csv": str(OUT_CSV),
        "json": str(OUT_JSON),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
