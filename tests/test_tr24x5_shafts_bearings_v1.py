import importlib.util
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"simulation/experiments/mechanical-design/screen_tr24x5_shafts_bearings_v1.py"
spec=importlib.util.spec_from_file_location("shaft_bearing_screen",SCRIPT)
mod=importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)
def test_overhung_reactions_satisfy_force_and_moment_equilibrium():
    r=mod.overhung_reactions(100.0,40.0,10.0)
    assert r["near_bearing_reaction_N"]-r["far_bearing_reaction_N"]==pytest.approx(100.0)
    assert r["maximum_bending_moment_Nm"]==pytest.approx(1.0)
def test_overhang_increases_reactions_and_bending():
    a=mod.overhung_reactions(100.0,40.0,10.0);b=mod.overhung_reactions(100.0,40.0,20.0)
    assert b["near_bearing_reaction_N"]>a["near_bearing_reaction_N"]
    assert b["maximum_bending_moment_Nm"]==pytest.approx(2*a["maximum_bending_moment_Nm"])
def test_shaft_stress_decreases_with_diameter_and_increases_with_torque():
    a=mod.circular_shaft_screen(18,3.4,2.0,100)
    b=mod.circular_shaft_screen(20,3.4,2.0,100)
    c=mod.circular_shaft_screen(18,6.8,2.0,100)
    assert b["von_mises_nominal_MPa"]<a["von_mises_nominal_MPa"]
    assert c["von_mises_nominal_MPa"]>a["von_mises_nominal_MPa"]
def test_build_reconciles_screw_and_bevel_torque_and_load_paths():
    d=mod.build()
    assert d["load_basis"]["screw_torque_each_Nm"]==pytest.approx(3.4229,rel=1e-4)
    assert d["screw_shaft_480mm_span_50mm_overhang"]["locating_bearing_axial_load_N"]>1400
    assert len(d["cross_shaft_support_sensitivity"])==12
def test_cross_shaft_spacing_is_explicit_assumption_not_cad_fact():
    d=mod.build();g=d["audited_geometry"]
    assert g["cross_shaft_bearing_span_mm_not_defined_in_CAD"] is True
    assert 40 in g["cross_shaft_scenarios"]["bearing_spans_mm"]
def test_limits_prevent_false_bearing_life_or_release_claim():
    d=mod.build()
    assert any("L10" in x for x in d["limitations"])
    assert "NOT_BEARING_SELECTION" in d["status"]
