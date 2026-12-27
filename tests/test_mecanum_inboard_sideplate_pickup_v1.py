import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_sideplate_pickup_v1.json"


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_existing_sideplate_fails_redesigned_bore_ligament_screen() -> None:
    report = load_report()
    assert report["status"] == "EXISTING_SIDEPLATE_FAILS_3MM_OUTER_LIGAMENT_SCREEN_FOR_ENLARGED_BORE"
    assert report["screening_basis"]["existing_3p2mm_hole_passes_minimum_ligament_screen"] is True
    assert report["screening_basis"]["redesigned_8p0885mm_bore_passes_minimum_ligament_screen"] is False


def test_existing_and_redesigned_outer_ligaments_are_recorded() -> None:
    geometry = load_report()["geometry"]
    assert 3.0 <= geometry["existing_outer_ligament_mm"] < 3.1
    assert 0.5 <= geometry["redesigned_outer_ligament_mm"] <= 0.75


def test_plate_growth_to_recover_ligament_exceeds_tread_envelope() -> None:
    geometry = load_report()["geometry"]
    assert geometry["required_plate_outer_radius_mm"] > geometry["tread_envelope_radius_mm"]
    assert geometry["required_radius_excess_beyond_tread_mm"] > 1.8


def test_hole_offset_needed_for_three_mm_ligament_is_not_authorized() -> None:
    report = load_report()
    assert report["geometry"]["required_inward_hole_shift_mm"] > 2.3
    assert report["authorizations"]["roller_axis_relocation_authorized"] is False


def test_sideplate_audit_does_not_claim_structural_strength() -> None:
    report = load_report()
    assert report["geometry"]["material_strength_validated"] is False
    assert report["geometry"]["carrier_load_path_validated"] is False
    assert report["authorizations"]["structural_release"] is False
    assert report["authorizations"]["manufacturing_release_authorized"] is False
