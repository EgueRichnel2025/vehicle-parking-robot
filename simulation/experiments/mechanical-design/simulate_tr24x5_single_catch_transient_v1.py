#!/usr/bin/env python3
"""1D transient screening of a single idealized constant-force catch absorber."""
import csv, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_single_catch_transient_v1"
OUT = ROOT / "simulation/results" / CASE
P, G = 7063.2, 9.81
M = P / G
GAPS_MM, STROKES_MM = [6.25, 8.25, 12.25, 20.5], [10, 15, 20, 25, 30]
FORCE_RATIOS, DT = [1.1, 1.25, 1.4125, 1.5, 1.75, 2.0], 1e-5
rows = []
def simulate(gap_mm, stroke_mm, ratio):
    gap, stroke = gap_mm / 1000, stroke_mm / 1000
    v = math.sqrt(2 * G * gap)
    t, x, force = math.sqrt(2 * gap / G), 0.0, ratio * P
    while x < stroke and v > 0 and t < 2.0:
        vn = max(0.0, v + (G - force / M) * DT)
        xn = x + 0.5 * (v + vn) * DT
        if xn > stroke:
            frac = (stroke - x) / max(xn - x, 1e-15)
            t += DT * frac
            x, v = stroke, v + (vn - v) * frac
            break
        x, v, t = xn, vn, t + DT
    stopped = v <= 0.01
    return dict(gap_mm=gap_mm, stroke_limit_mm=stroke_mm, force_ratio_to_load=ratio,
        catch_force_N=force, free_fall_impact_velocity_m_s=math.sqrt(2*G*gap),
        absorber_travel_mm=x*1000, total_drop_mm=gap_mm+x*1000,
        stop_time_after_engagement_s=t-math.sqrt(2*gap/G), total_time_from_release_s=t,
        velocity_at_end_m_s=v, stopped_within_stroke=stopped,
        stroke_limit_reached=x >= stroke-1e-9 and not stopped,
        absorbed_energy_J=force*x, gravity_energy_input_J=P*(gap+x),
        energy_residual_J=force*x-P*(gap+x), peak_absorber_force_N=force,
        load_N=P, load_verified=False, model="ideal constant-force plateau")
for gap in GAPS_MM:
    for stroke in STROKES_MM:
        for ratio in FORCE_RATIOS:
            rows.append(simulate(gap, stroke, ratio))
OUT.mkdir(parents=True, exist_ok=True)
with (OUT/f"{CASE}.csv").open("w", newline="", encoding="utf-8") as f:
    w=csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
example=[r for r in rows if r["gap_mm"]==8.25 and r["stroke_limit_mm"]==20]
summary=dict(case_count=len(rows), load_N=P, load_verified=False, equivalent_mass_kg=M,
    gravity_m_s2=G, time_step_s=DT, gaps_mm=GAPS_MM, stroke_limits_mm=STROKES_MM,
    force_ratios=FORCE_RATIOS, example_8_25mm_gap_20mm_stroke=example,
    method=["Free fall to catch engagement is solved analytically.",
    "Post-engagement motion is integrated at a fixed time step under an ideal constant force.",
    "Equivalent mass P/g is used only to make the assumed constant load dynamically consistent.",
    "No rebound is modelled; this is a stopping-distance/energy screen."],
    limitations=["7,063.2 N is an unverified hypothetical single-catch load, not an OEM wheel-load rating.",
    "Equivalent mass is not the actual vehicle sprung/unsprung mass or coupled dynamics.",
    "No hydraulic pressure-flow, valve response, force-velocity curve, compliance, contact impact, rebound, end-stop or anti-rebound mechanism.",
    "No structural stress, FEA, fatigue, physical test or independent review.",
    "No component selected and no vehicle lifting authorized."])
(OUT/f"{CASE}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
print(f"cases={len(rows)} dt={DT}s")
for r in example:
    print(f"ratio={r['force_ratio_to_load']:.4f} travel={r['absorber_travel_mm']:.3f}mm stopped={r['stopped_within_stroke']} peak={r['peak_absorber_force_N']/1000:.2f}kN energy_residual={r['energy_residual_J']:.5f}J")
