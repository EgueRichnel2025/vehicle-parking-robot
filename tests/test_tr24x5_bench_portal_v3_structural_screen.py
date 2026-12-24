"""Regression tests for the V3 portal frame geometry and self-weight screen."""
import json, math, runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODEL=runpy.run_path(str(ROOT/"simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v3.py"))
def test_v3_frame_matches_680mm_cad_depth_and_80x50_base_envelope():
    assert MODEL["BASE_Y_END_RIGID_OFFSET_MM"] == 40.0
    assert MODEL["BASE_Y_SPAN_MM"] + 2*MODEL["BASE_Y_END_RIGID_OFFSET_MM"] == 680.0
    assert MODEL["BASE_CANDIDATES"][0] == {"name":"RHS_80x50x4","breadth_mm":80.0,"depth_mm":50.0,"wall_mm":4.0}
    nodes,members,supports,_=MODEL["build_space_frame"](0.0,1)
    assert {tuple(nodes[i]) for i in supports.values()} == {(-470.,-300.,5.),(470.,-300.,5.),(470.,300.,5.),(-470.,300.,5.)}
    transverse=[]
    for a,b,role,oa,ob in members:
        if role=="base_y":
            transverse.extend((nodes[a]+oa,nodes[b]+ob))
    assert any(tuple(p)==(-470.,-340.,35.) for p in transverse)
    assert any(tuple(p)==(-470.,340.,35.) for p in transverse)
def test_v3_analysis_and_self_weight_equilibrium_outputs():
    p=ROOT/"simulation/results/tr24x5_bench_space_frame_v3/tr24x5_bench_space_frame_v3.json"
    q=ROOT/"simulation/results/tr24x5_bench_self_weight_v3/tr24x5_bench_self_weight_v3.json"
    a=json.loads(p.read_text()); b=json.loads(q.read_text())
    assert a["study"]=="tr24x5_bench_space_frame_v3"
    assert a["geometry"]["base_member_physical_span_y_mm"]==680.0
    assert a["equilibrium_verification"]["all_cases_in_global_equilibrium"] is True
    assert b["case_count"]==162
    assert b["summary"]["all_vertical_equilibria_pass"] is True
    assert b["summary"]["all_global_equilibria_pass"] is True
def test_v3_four_foot_reaction_envelope_preserves_simultaneous_vectors():
    p=ROOT/"simulation/results/tr24x5_support_reaction_envelope_v3/tr24x5_support_reaction_envelope_v3.json"
    d=json.loads(p.read_text())
    assert d["case_count"]==162
    assert d["support_state_rows"]==648
    assert d["equilibrium"]["all_vertical_equilibria_pass"] is True
    assert d["equilibrium"]["maximum_global_force_residual_N"] < 1e-5
    assert d["equilibrium"]["maximum_global_moment_residual_Nm"] < 1e-4
    assert set(d["cases"][0]["supports"])=={"front_left","front_right","rear_right","rear_left"}
