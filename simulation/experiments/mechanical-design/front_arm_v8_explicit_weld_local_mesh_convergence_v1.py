#!/usr/bin/env python3
"""Track local explicit-weld mesh refinement for the V8 C-weld joint."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
RESULTS = ROOT / "simulation/results"
INPUTS = [
    RESULTS / "front_arm_v8_rhs_explicit_weld_fea_screen_v1_leg3_weld1p0_fullrefine.json",
    RESULTS / "front_arm_v8_rhs_explicit_weld_fea_screen_v1_leg3_weld0p75_fullrefine.json",
    RESULTS / "front_arm_v8_rhs_explicit_weld_fea_screen_v1_leg3_weld0p5_fullrefine.json",
]
OUT = RESULTS / "front_arm_v8_explicit_weld_local_mesh_convergence_v1.json"
CSV_OUT = RESULTS / "front_arm_v8_explicit_weld_local_mesh_convergence_v1.csv"
METRICS = ("von_mises_p95_MPa", "von_mises_p99_MPa", "von_mises_max_gauss_MPa")


def load(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if len(data.get("load_case_results", [])) != 2:
        raise ValueError(f"Both load distributions are required: {path}")
    if data.get("status") != "linear_elastic_explicit_weld_solid_screen_converged_mesh_convergence_pending":
        raise ValueError(f"Unaccepted solver status in {path}: {data.get('status')}")
    if abs(data["mesh"]["explicit_weld_volume_mesh_mm3"] - 585.0) > 1e-8:
        raise ValueError(f"Weld volume mismatch in {path}")
    if data["mesh"].get("weld_elements", 0) <= 0:
        raise ValueError(f"No weld elements in {path}")
    for case in data["load_case_results"]:
        if case["relative_residual"] >= 2e-7 or case["force_balance_error_percent"] >= 1e-5:
            raise ValueError(f"Numerical equilibrium check failed in {path}")
    for row in data["stress_results"]:
        if row["part"] == "fillet_weld_solid":
            if row["allowable_proxy_MPa"] is not None:
                raise ValueError(f"Weld allowable must remain unset in {path}")
            if row["utilization_max"] is not None:
                raise ValueError(f"Weld utilization must remain unset in {path}")
    return data


reports = [load(path) for path in INPUTS]
reports.sort(key=lambda d: d["mesh"]["weld_max_element_edge_mm"], reverse=True)
if len(reports) < 3:
    raise ValueError("At least three weld mesh levels are required for this convergence study")

base = reports[0]
for data in reports[1:]:
    for key in ("max_element_edge_mm", "RHS_wall_max_element_edge_mm"):
        if abs(data["mesh"][key] - base["mesh"][key]) > 1e-9:
            raise ValueError(f"Non-weld mesh setting differs: {key}")
    if abs(data["loads"]["high_sensitivity_N"] - base["loads"]["high_sensitivity_N"]) > 1e-6:
        raise ValueError("Load differs across refinement levels")
    if data["mesh"].get("weld_refinement_scope") != base["mesh"].get("weld_refinement_scope"):
        raise ValueError("Weld refinement scope differs across levels")

rows = []
displacement_rows = []
for coarse, fine in zip(reports[:-1], reports[1:]):
    coarse_cases = {x["distribution"]: x for x in coarse["load_case_results"]}
    fine_cases = {x["distribution"]: x for x in fine["load_case_results"]}
    for distribution in sorted(coarse_cases):
        c = coarse_cases[distribution]
        f = fine_cases[distribution]
        ratio = f["maximum_displacement_mm"] / c["maximum_displacement_mm"]
        displacement_rows.append({
            "coarse_weld_edge_mm": coarse["mesh"]["weld_max_element_edge_mm"],
            "fine_weld_edge_mm": fine["mesh"]["weld_max_element_edge_mm"],
            "distribution": distribution,
            "coarse_max_displacement_mm": c["maximum_displacement_mm"],
            "fine_max_displacement_mm": f["maximum_displacement_mm"],
            "change_percent": 100.0 * (ratio - 1.0),
        })
        c_map = {(x["part"], x["region"]): x for x in c["stress_summary"]}
        f_map = {(x["part"], x["region"]): x for x in f["stress_summary"]}
        for part, region in (("RHS_host", "all"), ("V8_saddle", "all"), ("fillet_weld_solid", "all")):
            cs = c_map.get((part, region))
            fs = f_map.get((part, region))
            if cs is None or fs is None:
                raise ValueError(f"Missing stress region {part}/{region}")
            for metric in METRICS:
                cv, fv = cs[metric], fs[metric]
                rows.append({
                    "coarse_weld_edge_mm": coarse["mesh"]["weld_max_element_edge_mm"],
                    "fine_weld_edge_mm": fine["mesh"]["weld_max_element_edge_mm"],
                    "distribution": distribution,
                    "part": part,
                    "metric": metric,
                    "coarse_value_MPa": cv,
                    "fine_value_MPa": fv,
                    "change_percent": 100.0 * (fv / cv - 1.0) if cv else None,
                    "fine_hotspot_xyz_mm": fs["von_mises_max_element_centroid_xyz_mm"],
                })

max_change = max(abs(x["change_percent"]) for x in rows if x["change_percent"] is not None)
coarsest_final = reports[-2]["mesh"]["weld_max_element_edge_mm"]
finest_final = reports[-1]["mesh"]["weld_max_element_edge_mm"]
final_rows = [x for x in rows if abs(x["coarse_weld_edge_mm"]-coarsest_final)<1e-9 and abs(x["fine_weld_edge_mm"]-finest_final)<1e-9]
final_max_change = max(abs(x["change_percent"]) for x in final_rows if x["change_percent"] is not None)
final_peak_changes = [x for x in final_rows if x["metric"] == "von_mises_max_gauss_MPa"]
final_within_5 = final_max_change < 5.0
status = ("latest_local_stress_refinement_within_5_percent_pending_independent_validation"
          if final_within_5 else "local_weld_and_saddle_peak_stresses_not_converged")
report = {
    "schema_version": "1.0",
    "study": "front_arm_v8_explicit_weld_local_mesh_convergence_v1",
    "status": status,
    "refinement_levels_count": len(reports),
    "final_refinement_threshold_percent": 5.0,
    "final_refinement_max_absolute_stress_change_percent": final_max_change,
    "final_refinement_stress_metrics_within_5_percent": final_within_5,
    "final_refinement_peak_changes": final_peak_changes,
    "input_reports": [str(p) for p in INPUTS],
    "basis": {
        "global_max_element_edge_mm": base["mesh"]["max_element_edge_mm"],
        "RHS_wall_max_element_edge_mm": base["mesh"]["RHS_wall_max_element_edge_mm"],
        "same_geometry_loads_and_supports": True,
        "refinement_axis_intervals": "X=0..3, 3..25, 25..28; Y=±38..±41; Z=15..18 and 18..39.5 mm",
        "cut_cell_method": base["mesh"].get("weld_boundary_representation"),
    },
    "mesh_levels": [
        {
            "weld_max_element_edge_mm": d["mesh"]["weld_max_element_edge_mm"],
            "active_elements": d["mesh"]["active_elements"],
            "nodes": d["mesh"]["nodes"],
            "degrees_of_freedom": d["mesh"]["degrees_of_freedom"],
            "weld_elements": d["mesh"]["weld_elements"],
            "weld_volume_mm3": d["mesh"]["explicit_weld_volume_mesh_mm3"],
        } for d in reports
    ],
    "maximum_absolute_stress_change_percent_between_adjacent_levels": max_change,
    "displacement_comparison": displacement_rows,
    "stress_comparison": rows,
    "limitations": [
        "The weld hypotenuse is represented by fraction-weighted cut hexahedra with a uniform-strain sub-cell approximation, not a conforming tetrahedral weld mesh.",
        "P95/P99 and element maximum summaries are element-sampled, not volume-weighted percentiles; partially filled cut cells still contribute one element sample.",
        "Linear-elastic peak stresses near sharp toes and terminations are mesh-sensitive indicators, not code design stresses.",
        "Weld metal strength, HAZ, residual stress, defects, incomplete fusion, process distortion and fatigue are not represented.",
        "No weld allowable or pass/fail result is assigned.",
    ],
    "decision": "Mesh sensitivity only; no structural qualification or fabrication release.",
}
OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
with CSV_OUT.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print("STATUS", report["status"])
print("MAX_ABS_STRESS_CHANGE_PERCENT_ALL_TRANSITIONS", round(max_change, 3))
print("FINAL_REFINEMENT_MAX_ABS_STRESS_CHANGE_PERCENT", round(final_max_change, 3))
print("FINAL_REFINEMENT_WITHIN_5_PERCENT", final_within_5)
for item in report["mesh_levels"]:
    print("MESH", item)
for item in displacement_rows:
    print("DISPLACEMENT", item)
print("REPORT", OUT)
print("CSV", CSV_OUT)
