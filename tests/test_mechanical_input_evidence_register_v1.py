import csv
from pathlib import Path


REGISTER = Path("docs/mechanical/registers/mechanical-input-evidence-register-v1.csv")
REQUIRED = {
    "id", "work_package", "required_evidence", "required_format",
    "source_or_authority", "owner", "status", "configuration_revision",
    "method_and_uncertainty", "acceptance_criterion", "dependency",
    "decision_impact", "notes",
}


def rows():
    with REGISTER.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert REQUIRED <= set(reader.fieldnames or [])
        return list(reader)


def test_register_has_unique_ids_and_explicit_unassigned_owners():
    records = rows()
    ids = [row["id"] for row in records]
    assert len(records) >= 20
    assert len(ids) == len(set(ids))
    assert all(row["owner"] == "UNASSIGNED" for row in records)


def test_missing_evidence_is_not_falsely_marked_accepted():
    records = rows()
    assert all(row["status"] == "MISSING" for row in records)
    assert all(row["source_or_authority"] for row in records)
    assert all(row["acceptance_criterion"] for row in records)


def test_register_covers_all_critical_release_domains():
    packages = {row["work_package"] for row in rows()}
    assert {
        "Configuration", "Robot chassis metrology", "Vehicle geometry",
        "Load basis", "Drive architecture", "Lift contact and load transfer",
        "Joint and materials", "Structural analysis", "Physical validation",
        "Underbody clearance",
    } <= packages
