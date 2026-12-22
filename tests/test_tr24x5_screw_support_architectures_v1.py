import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/compare_tr24x5_screw_support_architectures_v1.py"
OUT = ROOT / "simulation/results/tr24x5_screw_support_architectures_v1"
REPORT = ROOT / "docs/mechanical/tr24x5-screw-support-architecture-comparison-v1.md"

spec = importlib.util.spec_from_file_location("support_architectures_v1", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_beam_reaction_equilibrium_includes_point_and_distributed_loads():
    result = mod.beam_response(
        -50.0, 50.0, [-30.0, 30.0], {0.0: 100.0},
        [(-50.0, 50.0, 20.0)], 20.0
    )
    assert sum(result["support_reactions_N"].values()) == pytest.approx(-102.0, abs=1e-7)


def test_four_architectures_are_generated_and_have_expected_support_topology():
    data = mod.build()
    architectures = {a["id"]: a for a in data["architectures"]}
    assert len(architectures) == 4
    assert architectures["A_adjacent_7204_pair_plus_NU204"]["support_positions_mm"] == [-326.0, -312.0, 240.0]
    assert architectures["B_double_row_3204A_plus_NU204"]["fixed_bearing_type"].startswith("1 x SKF 3204")
    assert architectures["C_double_row_3204A_plus_floating_6204"]["far_bearing_type"].startswith("SKF 6204")
    assert architectures["D_double_row_3204A_drive_end_only"]["far_position_mm"] is None


def test_current_nu204_remote_support_does_not_meet_minimum_load_screen():
    data = mod.build()
    for arch_id in ("A_adjacent_7204_pair_plus_NU204", "B_double_row_3204A_plus_NU204"):
        arch = next(a for a in data["architectures"] if a["id"] == arch_id)
        check = arch["far_minimum_load_screen"]
        assert check["meets_at_300rpm"] is False
        assert check["actual_radial_load_N"] < check["required_minimum_load_N"]


def test_6204_nonlocating_candidate_is_viscosity_dependent_and_marginal_at_15cst():
    data = mod.build()
    arch = next(a for a in data["architectures"] if a["id"] == "C_double_row_3204A_plus_floating_6204")
    table = arch["far_minimum_load_screen"]["minimum_load_vs_operating_oil_viscosity"]
    assert table["10"]["meets"] is True
    assert table["15"]["meets"] is True
    assert table["30"]["meets"] is False
    assert 15.0 < arch["far_minimum_load_screen"]["maximum_viscosity_for_minimum_load_at_300rpm_mm2_s"] < 17.0
    assert 1.0 < table["15"]["load_ratio_actual_over_minimum"] < 1.1


def test_double_row_3204_candidate_uses_manufacturer_dimensions_and_pressure_span():
    b = mod.SKF_3204A
    assert (b["bore_mm"], b["outer_diameter_mm"], b["width_mm"]) == (20.0, 47.0, 20.6)
    assert b["pressure_point_distance_mm"] == 28.0
    assert b["contact_angle_deg"] == 30.0
    assert b["C_N"] == 20400.0
    assert b["C0_N"] == 12900.0


def test_drive_end_only_architecture_has_more_deflection_than_supported_alternatives():
    data = mod.build()
    by_id = {a["id"]: a for a in data["architectures"]}
    unsupported = by_id["D_double_row_3204A_drive_end_only"]["shaft_max_vector_deflection_mm"]
    for arch_id in (
        "A_adjacent_7204_pair_plus_NU204",
        "B_double_row_3204A_plus_NU204",
        "C_double_row_3204A_plus_floating_6204",
    ):
        assert unsupported > 50 * by_id[arch_id]["shaft_max_vector_deflection_mm"]
    assert unsupported == pytest.approx(0.427855, rel=1e-4)


def test_buckling_sensitivity_discloses_effective_length_assumption():
    data = mod.build()["buckling_sensitivity"]
    assert data["prior_pinned_pinned_safety_ratio"] == pytest.approx(94.3209, rel=1e-5)
    assert data["540mm_fixed_free_screen"]["safety_ratio"] == pytest.approx(7.27785, rel=1e-5)
    assert "actual nut travel" in data["note"]


def test_pair_and_double_row_load_screen_outputs_remain_distinct():
    data = mod.build()
    by_id = {a["id"]: a for a in data["architectures"]}
    a = by_id["A_adjacent_7204_pair_plus_NU204"]["fixed_support_load_screen"]
    b = by_id["B_double_row_3204A_plus_NU204"]["fixed_support_load_screen"]
    assert "s0_pair" in a
    assert "s0" in b
    assert a["P_dynamic_N"] == pytest.approx(1418.95, rel=1e-4)
    assert b["P_dynamic_N"] == pytest.approx(1815.91, rel=1e-4)


def test_report_does_not_select_architecture_or_claim_final_validation():
    text = REPORT.read_text(encoding="utf-8").lower()
    assert "aucune architecture ne doit être figée" in text
    assert "pas une validation" in text
    assert "glissement de bague" in text
    assert "durée de vie modifiée" in text


def test_output_files_are_written():
    data = mod.build()
    mod.write_outputs(data)
    assert (OUT / "tr24x5_screw_support_architectures_v1.json").is_file()
    assert (OUT / "support_reactions.csv").is_file()
    assert (OUT / "architecture_summary.csv").is_file()
    assert (OUT / "support_architecture_layout.svg").is_file()
