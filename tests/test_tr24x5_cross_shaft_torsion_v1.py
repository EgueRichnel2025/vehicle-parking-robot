import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_cross_shaft_torsion_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_cross_shaft_torsion_v1.py"
REPORT = ROOT / "docs/mechanical/tr24x5-cross-shaft-torsion-screen-v1.md"

def data():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))

def test_outputs_and_reproducible_script_exist():
    assert SCRIPT.is_file()
    assert SUMMARY.is_file()
    assert CSV.is_file()
    assert REPORT.is_file()

def test_reconciles_old_420kg_and_current_worst_arm_torque_cases():
    d = data()["torque_reconciliation"]
    old = d["old_420kg_mujoco_v3"]
    scaled = d["same_old_formula_scaled_to_720kg"]
    worst = d["current_worst_arm_analytical"]
    assert old["corner_supported_mass_kg"] == 420.0
    assert math.isclose(old["mean_thread_friction_corrected_screw_torque_Nm"], 0.699, abs_tol=1e-9)
    assert math.isclose(scaled["equal_share_screw_torque_Nm"], 1.0775724090597119, rel_tol=1e-9)
    assert math.isclose(worst["screw_torque_Nm_including_thread_and_bearing_allowance"], 3.422921808847863, rel_tol=1e-9)
    assert "not measurements of the same load case" in d["reconciliation_note"]

def test_pair_torque_split_and_branch_torque_are_consistent():
    t = data()["transmission_loads"]
    assert math.isclose(t["one_screw_branch_design_torque_Nm"], 3.422921808847863, rel_tol=1e-9)
    assert math.isclose(t["pair_total_at_central_input_design_torque_Nm"], 2*t["one_screw_branch_design_torque_Nm"], rel_tol=1e-12)
    assert t["cross_shaft_branch_length_mm"] == 220.0
    assert t["cross_shaft_total_physical_length_mm"] == 496.0
    assert t["cross_shaft_torque_path_total_mm"] == 440.0
    assert t["cross_shaft_end_overhang_each_mm"] == 28.0
    assert t["longitudinal_input_shaft_length_mm"] == 181.38521110463165

def test_18mm_cross_shaft_torsion_screen_values():
    x = data()["assumed_18mm_shaft_results"]
    b = x["cross_shaft_one_branch"]
    assert math.isclose(b["max_nominal_shear_MPa"], 2.9891628296032335, rel_tol=1e-9)
    assert math.isclose(b["twist_deg"], 0.052993827244729376, rel_tol=1e-9)
    assert math.isclose(b["linear_screw_phase_mismatch_mm"], 0.0007360253783990191, rel_tol=1e-9)
    inp = x["longitudinal_input_shaft"]
    assert math.isclose(inp["max_nominal_shear_MPa"], 5.978325659206467, rel_tol=1e-9)

def test_150n_disturbance_and_extreme_one_side_mismatch_are_distinct():
    x = data()["assumed_18mm_shaft_results"]
    assert math.isclose(
        x["cross_shaft_150N_disturbance"]["differential_torque_Nm"],
        0.3180277607525431, rel_tol=1e-9
    )
    assert math.isclose(
        x["cross_shaft_150N_disturbance"]["screw_wedge_mismatch_mm"],
        0.00006838499855422409, rel_tol=1e-9
    )
    assert x["cross_shaft_full_one_side_design_imbalance"]["screw_wedge_mismatch_mm"] > x["cross_shaft_150N_disturbance"]["screw_wedge_mismatch_mm"]

def test_diameter_sweep_is_monotonic_in_shear_and_twist():
    rows = data()["diameter_sweep"]
    assert [r["diameter_mm"] for r in rows] == [12,14,16,18,20,22,25,30]
    for small, large in zip(rows, rows[1:]):
        assert large["cross_branch_nominal"]["max_nominal_shear_MPa"] < small["cross_branch_nominal"]["max_nominal_shear_MPa"]
        assert large["cross_branch_nominal"]["twist_deg"] < small["cross_branch_nominal"]["twist_deg"]

def test_assumptions_and_nonqualification_limitations_are_explicit():
    d = data()
    assert d["status"] == "ANALYTICAL_PURE_TORSION_SCREEN_ONLY_NOT_A_SHAFT_OR_GEARBOX_RELEASE"
    assert d["inputs"]["shear_modulus_GPa_assumed"] == 79.0
    limits = " ".join(d["limitations"]).lower()
    assert "no bending" in limits
    assert "no real bevel gear" in limits
    assert "no motor or gearbox has been selected" in limits

def test_report_documents_torque_reconciliation_and_limits():
    text = REPORT.read_text(encoding="utf-8").lower()
    assert "3,423 n·m" in text
    assert "0,699 n·m" in text
    assert "flexion + torsion" in text
    assert "aucun levage réel" in text
