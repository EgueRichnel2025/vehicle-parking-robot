# SPDX-License-Identifier: Apache-2.0
"""Numerical verification of the linear 2D portal-frame screening model."""
from __future__ import annotations
import csv, json, math, runpy
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_portal_frame_v1.py"
OUT = ROOT / "simulation/results/tr24x5_bench_portal_frame_v1"
REPORT = OUT / "tr24x5_bench_portal_frame_v1.json"
SWEEP = OUT / "portal_frame_case_sweep_v1.csv"
model = runpy.run_path(str(SCRIPT))

def approx(value, target, tol=1e-8):
    assert math.isclose(float(value), float(target), rel_tol=tol, abs_tol=tol), (value, target)

def specs():
    cross = {"name":"RHS_80x60x4","breadth_mm":80.0,"depth_mm":60.0,"wall_mm":4.0}
    column = {"name":"SHS_60x60x4","breadth_mm":60.0,"depth_mm":60.0,"wall_mm":4.0}
    return cross, column

def test_rhs_properties_are_positive_and_square_section_is_symmetric():
    p = model["rhs_properties"](60.0,60.0,4.0)
    assert p["area_mm2"] > 0 and p["I_x_mm4"] > 0 and p["I_y_mm4"] > 0
    approx(p["I_x_mm4"],p["I_y_mm4"])

def test_local_frame_stiffness_is_symmetric_with_three_rigid_body_modes():
    k = model["local_frame_stiffness"](210000.0*800.0,210000.0*200000.0,940.0)
    assert np.allclose(k,k.T,rtol=0,atol=1e-8)
    eig = np.linalg.eigvalsh(k)
    assert sum(abs(v)<1e-5 for v in eig)==3
    assert min(v for v in eig if v>1e-5)>0

def test_global_to_local_transformation_is_orthonormal():
    c,s=math.cos(0.61),math.sin(0.61)
    t=model["transformation"](c,s)
    assert np.allclose(t@t.T,np.eye(6),rtol=0,atol=1e-12)

def test_portal_node_geometry_uses_load_line_and_height():
    nodes,members=model["build_frame_nodes"](120.0)
    assert nodes==[(0.0,0.0),(0.0,1080.0),(590.0,1080.0),(940.0,1080.0),(940.0,0.0)]
    assert len(members)==4

def test_fixed_base_frame_balances_force_and_moment():
    c,s=specs()
    r=model["solve_portal_frame"](7063.2,0.0,"fixed",c,s)
    approx(r["sum_base_reaction_Fz_N"],7063.2)
    approx(r["sum_base_reaction_Fx_N"],0.0,1e-7)
    approx(r["moment_balance_error_Nm"],0.0,1e-7)
    assert abs(r["left_base_reaction"]["moment_Nm"])>1.0
    assert abs(r["right_base_reaction"]["moment_Nm"])>1.0

def test_pinned_base_frame_has_zero_base_moments_and_balances_load():
    c,s=specs()
    r=model["solve_portal_frame"](7063.2,0.0,"pinned",c,s)
    approx(r["left_base_reaction"]["moment_Nm"],0.0)
    approx(r["right_base_reaction"]["moment_Nm"],0.0)
    approx(r["sum_base_reaction_Fz_N"],7063.2)
    approx(r["moment_balance_error_Nm"],0.0,1e-7)

def test_eccentric_load_changes_column_reactions_asymmetrically():
    c,s=specs()
    r=model["solve_portal_frame"](7063.2,120.0,"pinned",c,s)
    assert r["right_base_reaction"]["Fz_N"]>r["left_base_reaction"]["Fz_N"]
    approx(r["left_base_reaction"]["Fz_N"],2629.914893617,tol=0.05)
    approx(r["right_base_reaction"]["Fz_N"],4433.285106383,tol=0.05)

def test_opposite_eccentricities_are_mirror_symmetric():
    c,s=specs()
    left=model["solve_portal_frame"](7063.2,-120.0,"fixed",c,s)
    right=model["solve_portal_frame"](7063.2,120.0,"fixed",c,s)
    approx(left["left_base_reaction"]["Fz_N"],right["right_base_reaction"]["Fz_N"])
    approx(left["right_base_reaction"]["Fz_N"],right["left_base_reaction"]["Fz_N"])
    approx(left["left_base_reaction"]["Fx_N"],-right["right_base_reaction"]["Fx_N"])
    approx(left["ram_vertical_displacement_mm"],right["ram_vertical_displacement_mm"])
    approx(left["max_member_end_moment_Nm"],right["max_member_end_moment_Nm"])

def test_load_multiplier_scales_linear_displacement_and_stress():
    c,s=specs()
    one=model["solve_portal_frame"](7063.2,0.0,"pinned",c,s)
    two=model["solve_portal_frame"](2*7063.2,0.0,"pinned",c,s)
    approx(two["ram_vertical_displacement_mm"],2*one["ram_vertical_displacement_mm"])
    approx(two["max_combined_absolute_stress_envelope_MPa"],2*one["max_combined_absolute_stress_envelope_MPa"])

def test_invalid_force_support_and_position_are_rejected():
    c,s=specs()
    for args in ((0.0,0.0,"pinned",c,s),(-1.0,0.0,"pinned",c,s),(7063.2,470.0,"pinned",c,s),(7063.2,-470.0,"pinned",c,s),(7063.2,0.0,"free",c,s)):
        try: model["solve_portal_frame"](*args)
        except ValueError: pass
        else: raise AssertionError(f"Invalid model input accepted: {args}")

def test_every_sweep_case_has_small_equilibrium_residuals():
    with SWEEP.open(encoding="utf-8",newline="") as f: rows=list(csv.DictReader(f))
    assert len(rows)==5*4*2*3*3
    for row in rows:
        assert abs(float(row["vertical_force_balance_error_N"]))<1e-5
        assert abs(float(row["horizontal_force_balance_error_N"]))<1e-5
        assert abs(float(row["moment_balance_error_Nm"]))<1e-4

def test_report_material_and_support_conditions_remain_assumptions():
    d=json.loads(REPORT.read_text(encoding="utf-8"))
    assert d["status"]=="PRELIMINARY_2D_FRAME_SCREEN_NO_STRUCTURAL_RELEASE"
    assert d["material_benchmark_only"]["material_selected"] is False
    assert d["material_benchmark_only"]["allowable_stress_or_code_factor"] is None
    assert d["geometry"]["base_support_sensitivity"]==["fixed","pinned"]
    assert d["load_basis"]["multipliers_are_not_design_or_safety_factors"] is True

def test_report_keeps_portal_and_specimen_support_spans_distinct():
    d=json.loads(REPORT.read_text(encoding="utf-8"))
    assert d["geometry"]["portal_span_mm"]==940.0
    assert d["geometry"]["test_article_support_span_mm"]==280.0
    assert d["geometry"]["distinct_support_spans"] is True

def test_all_360_reported_cases_pass_global_equilibrium_checks():
    d=json.loads(REPORT.read_text(encoding="utf-8"))
    q=d["equilibrium_verification"]
    assert q["case_count"]==360 and q["all_cases_in_equilibrium"] is True
    assert q["max_absolute_horizontal_force_error_N"]<1e-5
    assert q["max_absolute_vertical_force_error_N"]<1e-5
    assert q["max_absolute_global_moment_error_Nm"]<1e-4

def test_2d_frame_screen_does_not_issue_structural_release():
    d=json.loads(REPORT.read_text(encoding="utf-8"))
    assert d["decision"]["status"]=="DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING"
    excluded=" ".join(d["excluded_from_this_model"]).lower()
    for item in ("out-of-plane","base plates","anchors","welds","fatigue"): assert item in excluded
