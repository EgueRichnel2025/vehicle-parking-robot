# SPDX-License-Identifier: Apache-2.0
"""Tests for the local supplier request-for-quotation pack."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_supplier_rfq_pack_v1.py"
OUT_DIR = ROOT / "simulation/results/tr24x5_supplier_rfq_pack_v1"
TRACKING = OUT_DIR / "tr24x5_supplier_rfq_tracking_v1.csv"
MANIFEST = OUT_DIR / "tr24x5_supplier_rfq_pack_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-supplier-rfq-pack-v1.md"


def rows():
    with TRACKING.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def test_rfq_tracking_has_four_suppliers_and_seven_sections_each():
    records = rows()
    assert len(records) == 28
    supplier_ids = {x["supplier_id"] for x in records}
    assert supplier_ids == {"SIAB", "JLO", "KODAMA", "DECOUPE_LASER"}
    for supplier_id in supplier_ids:
        subset = [x for x in records if x["supplier_id"] == supplier_id]
        assert len(subset) == 7
        assert len({x["section"] for x in subset}) == 7


def test_tracking_rows_retain_contacts_and_provenance():
    records = rows()
    assert all(x["contact_phone"] for x in records)
    assert all(x["public_source_url"].startswith("https://") for x in records)
    assert {x["public_evidence_status"] for x in records} >= {
        "PRODUCT_FAMILY_CONFIRMED_DIMENSIONS_GRADE_AND_THICKNESS_NOT_PUBLISHED",
        "PARTIAL_SIZE_RANGE_PUBLISHED_TARGET_CANDIDATES_NOT_CONFIRMED",
    }


def test_preliminary_lengths_and_schedules_flow_into_each_supplier_row():
    records = rows()
    ref = next(x for x in records if x["supplier_id"] == "SIAB" and x["section"].startswith("SHS 50"))
    assert ref["preliminary_total_net_length_m"] == "3.180"
    assert "2 × 1000 mm" in ref["preliminary_net_member_schedule"]
    assert "2 × 590 mm" in ref["preliminary_net_member_schedule"]
    crosshead = next(x for x in records if x["supplier_id"] == "JLO" and x["section"].startswith("RHS 80/60"))
    assert crosshead["preliminary_total_net_length_m"] == "1.000"


def test_material_and_certificate_fields_are_requests_not_selected_values():
    records = rows()
    assert all("quotation reference only" in x["requested_grade_reference_not_selected"] for x in records)
    assert all(x["requested_grade_reference_not_selected"].startswith("S355J2H is a quotation reference only") for x in records)
    assert all("EN 10204 type 3.1" in x["required_certificate_response"] for x in records)
    assert all(x["offered_grade"] == "" and x["certificate_type_and_reference"] == "" for x in records)


def test_no_contact_or_supplier_response_is_fabricated():
    records = rows()
    assert {x["response_status"] for x in records} == {"NOT_SENT"}
    assert all(x["sent_date"] == "" and x["response_date"] == "" for x in records)
    assert all(x["price_per_m_or_bar"] == "" and x["available_stock_quantity"] == "" for x in records)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["status"] == "RFQ_DRAFT_PREPARED_NOT_SENT_NO_SUPPLIER_CONTACTED"
    assert "No email, call, WhatsApp message or other supplier contact was sent." in manifest["important_limits"]


def test_rfq_document_contains_all_four_personalized_drafts_and_safety_gates():
    text = DOC.read_text(encoding="utf-8")
    for label in ("SIAB", "JLO Mawuton", "KODAMA SERVICES", "Découpe Laser"):
        assert label in text
    for required in ("NOT_SENT", "S355J2H", "EN 10204 type 3.1", "pas des instructions de coupe", "aucun fournisseur n'a été contacté"):
        assert required.lower() in text.lower()


def test_builder_reproduces_28_row_tracking_register():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    records = rows()
    assert len(records) == 28
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["supplier_count"] == 4
    assert manifest["unique_profile_quote_lines"] == 7
    assert manifest["supplier_profile_tracking_rows"] == 28
