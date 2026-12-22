import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "cad/reports/robot/front_arm_v5_y100_supplier_response_register_v1.csv"
REQUEST = ROOT / "docs/mechanical/front-arm-v5-y100-supplier-technical-clarification-request-v1.md"

def test_supplier_register_covers_all_critical_clarifications():
    with REGISTER.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 10
    topics = {row["topic"] for row in rows}
    assert "Block 180-degree reversed orientation" in topics
    assert "Vehicle lifting or holding function" in topics
    assert "Independent fall protection" in topics
    assert "Exact order codes and commercial pairing" in topics

def test_no_supplier_response_is_fabricated():
    with REGISTER.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert all(row["response_status"] == "OPEN" for row in rows)
    assert all(not row["supplier_answer_reference"] for row in rows)
    assert all(not row["evidence_file"] for row in rows)

def test_register_closure_requires_explicit_vehicle_lifting_statement():
    with REGISTER.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    row = next(x for x in rows if x["item_id"] == "SUP-06")
    assert "Explicit written manufacturer statement" in row["required_evidence_for_closure"]
    assert "do not use" in row["decision_if_unresolved"]
    assert "No approval for vehicle lifting" in REQUEST.read_text(encoding="utf-8")
