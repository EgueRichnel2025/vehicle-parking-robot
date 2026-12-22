import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOLVER = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_rhs_explicit_weld_fea_screen_v1.py"
FEA = ROOT / "simulation/results/front_arm_v8_rhs_explicit_weld_fea_screen_v1_leg3.json"
COMPARISON = ROOT / "simulation/results/front_arm_v8_explicit_weld_vs_perfect_bond_comparison_v1.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _solver_module(monkeypatch):
    monkeypatch.setenv("V8_FEA_MAX_SIZE_MM", "1.4")
    monkeypatch.setenv("V8_FEA_RHS_WALL_MAX_SIZE_MM", "0.9")
    monkeypatch.setenv("V8_FEA_WELD_MAX_SIZE_MM", "1.0")
    monkeypatch.setenv("V8_FEA_WELD_LEG_MM", "3.0")
    spec = importlib.util.spec_from_file_location("front_arm_v8_explicit_weld_fea", SOLVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_explicit_weld_mesh_matches_cad_volume_and_preserves_unwelded_interfaces(monkeypatch):
    module = _solver_module(monkeypatch)
    mesh = module.build_mesh()
    assert mesh["material_counts"]["fillet_weld"] > 0
    assert mesh["fractional_weld_elements"] > 0
    assert abs(mesh["weld_volume_mm3"] - 585.0) < 1e-8
    assert "duplicated" in mesh["split_interface_policy"]
    assert "not fused" in mesh["split_interface_policy"]


def test_explicit_weld_fea_converges_both_load_distributions_without_weld_allowable():
    report = _load(FEA)
    assert report["study"] == "front_arm_v8_rhs_explicit_weld_fea_screen_v1"
    assert report["mesh"]["max_element_edge_mm"] == 1.4
    assert report["mesh"]["RHS_wall_max_element_edge_mm"] == 0.9
    assert report["mesh"]["weld_max_element_edge_mm"] == 1.0
    assert report["mesh"]["weld_elements"] > 0
    assert abs(report["mesh"]["explicit_weld_volume_mesh_mm3"] - 585.0) < 1e-8
    assert report["mesh"]["fractional_weld_boundary_elements"] > 0
    assert len(report["load_case_results"]) == 2
    for case in report["load_case_results"]:
        assert case["relative_residual"] < 2e-7
        assert case["force_balance_error_percent"] < 1e-5
        assert any(row["part"] == "fillet_weld_solid" for row in case["stress_summary"])
    weld_rows = [row for row in report["stress_results"] if row["part"] == "fillet_weld_solid"]
    assert weld_rows
    assert all(row["allowable_proxy_MPa"] is None for row in weld_rows)
    assert all(row["utilization_p95"] is None and row["utilization_p99"] is None
               and row["utilization_max"] is None for row in weld_rows)
    assert "not a weld-code" in report["decision"].lower() or "does not qualify" in report["decision"].lower()


def test_explicit_weld_comparison_uses_matched_cases_and_no_structural_pass():
    report = _load(COMPARISON)
    assert report["status"] == "matched_load_compliance_and_stress_distribution_comparison_no_structural_pass"
    assert report["comparison_basis"]["same_historical_loads_and_distributions"] is True
    assert len(report["compliance_summary"]) == 2
    assert len(report["stress_comparison"]) == 18
    assert all(row["explicit_C_weld_max_displacement_mm"] > 0 for row in report["compliance_summary"])
    assert "no weld-size pass/fail" in report["decision"].lower()
