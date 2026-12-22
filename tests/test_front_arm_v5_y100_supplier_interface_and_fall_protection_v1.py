import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_supplier_interface_and_fall_protection_v1.json"
FMEA = ROOT / "cad/reports/robot/front_arm_v5_y100_fall_protection_fmea_v1.csv"
DIAGRAM = ROOT / "assets/diagrams/mechanical/front-arm-v5-y100-fall-protection-architecture-v1.svg"


def load():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_candidate_pair_matches_size_and_accuracy_class():
    pair = load()["candidate_pair"]
    assert pair["rail"]["size"] == pair["runner_block"]["size"] == 20
    assert pair["rail"]["accuracy_class"] == pair["runner_block"]["accuracy_class"] == "H"
    assert pair["compatibility"]["rail_family_SNS"] is True
    assert pair["compatibility"]["block_family_SNS"] is True
    assert pair["compatibility"]["catalogue_family_pairing_compatible"] is True


def test_candidate_order_numbers_and_rail_length_are_consistent():
    pair = load()["candidate_pair"]
    assert pair["rail"]["candidate_material_number"] == "R1607 803 31"
    assert pair["rail"]["candidate_order_length_mm"] == 116
    assert pair["rail"]["two_hole_length_calculated_mm"] if "two_hole_length_calculated_mm" in pair["rail"] else pair["rail"]["two_hole_length_formula"] == "L = nB*T - 4 mm"
    assert pair["runner_block"]["candidate_material_number"] == "R1622 813 20"
    assert pair["runner_block"]["preload_class"] == "C1"
    assert pair["runner_block"]["seal"] == "SS"


def test_catalogue_compatibility_does_not_overclaim_reversed_orientation():
    pair = load()["candidate_pair"]["compatibility"]
    assert pair["catalogue_family_pairing_compatible"] is True
    assert pair["reverse_180_degree_block_orientation_approved"] is False
    assert pair["type_specific_above_below_attachment_face_verified_for_R1622_813_20"] is False
    assert pair["exact_order_codes_confirmed_by_eShop_or_supplier"] is False


def test_vertical_use_requires_a_fall_protection_function():
    data = load()
    safety = data["vertical_safety"]
    assert safety["vertical_or_overhead_block_release_warning_present_in_current_2025_11_catalogue_copy"] is True
    assert safety["local_block_keeper_designed"] is False
    assert safety["independent_load_catcher_designed"] is False
    assert safety["vehicle_lifting_authorized"] is False


def test_fall_protection_layers_are_independent_and_not_dimensioned():
    arch = load()["fall_protection_architecture"]
    assert arch["status"] == "FUNCTIONAL_REQUIREMENTS_ONLY_NOT_DIMENSIONED"
    assert arch["layer_A_local_runner_block_keeper"]["sufficient_as_only_fall_protection"] is False
    assert arch["layer_B_independent_load_catcher"]["must_be_independent_of_primary_rail_support_and_fasteners"] is True
    assert arch["layer_B_independent_load_catcher"]["dynamic_energy_and_anchor_forces_calculated"] is False


def test_fmea_contains_distinct_primary_and_common_cause_failures():
    with FMEA.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    modes = {row["failure_mode"] for row in rows}
    assert len(rows) >= 7
    assert "runner_block_separation" in modes
    assert "rail_fastener_failure" in modes
    assert "support_frame_failure" in modes
    assert "drive_failure" in modes
    assert "maintenance_release" in modes


def test_diagram_and_report_are_valid_and_all_release_gates_remain_open():
    ET.parse(DIAGRAM)
    gates = load()["release_gates"]
    assert gates["exact_order_codes_supplier_confirmed"] is False
    assert gates["reverse_block_orientation_supplier_approved"] is False
    assert gates["fall_protection_architecture_selected"] is False
    assert gates["formal_risk_assessment_completed"] is False
    assert gates["vehicle_lifting_authorized"] is False
