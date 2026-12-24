import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "simulation/results/tr24x5_v3_base_foot_access_review_v1/tr24x5_v3_base_foot_access_review_v1.json"
STUDY = ROOT / "simulation/results/tr24x5_v3_base_foot_connection_architecture_study_v1/tr24x5_v3_base_foot_connection_architecture_study_v1.json"
MOCKUPS = ROOT / "cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1/tr24x5_v3_base_foot_architecture_mockups_v1.json"


def data():
    return json.loads(CASE.read_text(encoding="utf-8"))


def test_access_review_covers_all_three_unselected_architectures():
    report = data()
    study = json.loads(STUDY.read_text(encoding="utf-8"))
    assert {x["id"] for x in report["architectures"]} == {x["id"] for x in study["alternatives"]}
    assert all(x["selection"] == "NOT_SELECTED" for x in report["architectures"])
    assert report["decision"].startswith("KEEP_ALL_OPTIONS_OPEN")


def test_each_architecture_has_the_same_seven_access_review_criteria():
    report = data()
    expected = {"assembly_sequence", "weld_torch_access", "bolt_tool_access", "visual_inspection", "ndt_access", "maintenance_access", "corrosion_protection"}
    assert {x["id"] for x in report["criteria"]} == expected
    for architecture in report["architectures"]:
        assert {x["id"] for x in architecture["checks"]} == expected
        assert all(x["status"] == "OPEN_NOT_VERIFIED_FROM_SCHEMATIC_MOCKUP" for x in architecture["checks"])


def test_review_does_not_claim_clearance_weldability_or_inspectability_proven():
    report = data()
    method = report["method"].lower()
    assert "cannot prove" in method
    assert "tool reach" in method
    assert "inspectability" in method
    assert "no score or ranking" in " ".join(report["excluded"]).lower()


def test_access_review_references_the_exact_three_mockup_assets():
    report = data()
    mockups = json.loads(MOCKUPS.read_text(encoding="utf-8"))
    expected = {x["code"]: x["files"] for x in mockups["architectures"]}
    assert {x["code"]: x["source_mockup_files"] for x in report["architectures"]} == expected
    assert len(report["architectures"]) == 3
    assert sum(len(x["checks"]) for x in report["architectures"]) == 21
