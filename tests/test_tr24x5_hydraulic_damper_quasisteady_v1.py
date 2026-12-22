import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASE="tr24x5_hydraulic_damper_quasisteady_v1"
OUT=ROOT/"simulation/results"/CASE
def data(): return json.loads((OUT/f"{CASE}.json").read_text())
def test_grid_and_unverified_load():
    d=data()
    assert d["case_count"]==9 and d["load_verified"] is False
    with (OUT/f"{CASE}.csv").open() as f: assert len(list(csv.DictReader(f)))==9
def test_hydraulic_force_depends_on_velocity_and_pressure_is_bounded():
    d=data()
    assert len({round(r["peak_damper_force_kN"],4) for r in d["results"]})>1
    assert all(0<=r["peak_pressure_MPa"]<=15.000001 for r in d["results"])
def test_damper_does_not_claim_static_hold_and_reports_latch_energy():
    d=data()
    assert all(r["residual_velocity_m_s"]>0 for r in d["results"])
    assert all(r["residual_kinetic_energy_J"]>0 for r in d["results"])
def test_energy_balance_and_time_step_convergence():
    d=data()
    assert all(abs(r["energy_balance_residual_J"])<1.0 for r in d["results"])
    a=d["time_step_sensitivity"]["dt_10us"]["residual_velocity_m_s"]
    b=d["time_step_sensitivity"]["dt_5us"]["residual_velocity_m_s"]
    assert abs(a-b)<0.02
def test_report_states_quasisteady_limitations():
    t=(ROOT/"docs/mechanical"/f"{CASE}.md").read_text().lower()
    assert "quasi-stationnaire" in t and "verrou mécanique" in t and "non vérifiée" in t
