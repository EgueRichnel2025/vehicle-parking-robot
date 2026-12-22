#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""First-pass analytical member screen for the TR24x5 test-bench portal.

This is a deliberately limited beam/column comparison model, not a frame
analysis, code design, finite-element model, or release for fabrication/loading.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CAD_BUILDER = ROOT / "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py"
CAD_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v1/tr24x5_dual_screw_bench_portal_concept_v1.json"
LOAD_MANIFEST = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/tr24x5_dual_screw_bench_instrumentation_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_bench_portal_members_v1"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = OUT_DIR / "tr24x5_bench_portal_members_v1.json"
OUT_CROSSHEAD = OUT_DIR / "crosshead_section_sweep_v1.csv"
OUT_COLUMNS = OUT_DIR / "column_section_sweep_v1.csv"

# Benchmark elastic properties only; no real material grade or product is selected.
E_MPA = 210_000.0
FY_MPA = 355.0
MATERIAL_LABEL = "generic steel benchmark (E=210 GPa, Fy=355 MPa assumed only)"
G_MM_S2 = 9_810.0

# Portal reference geometry read from the concept builder.
COLUMN_CENTRE_X_MM = (-470.0, 470.0)
PORTAL_CLEAR_SPAN_MM = COLUMN_CENTRE_X_MM[1] - COLUMN_CENTRE_X_MM[0]
PORTAL_COLUMN_UNBRACED_LENGTH_MM = 1_080.0
ECCENTRICITY_CASES_MM = (-120.0, 0.0, 120.0)
LOAD_MULTIPLIERS = (1.0, 1.5, 2.0)  # sensitivity values, NOT code/design factors

CROSSHEAD_CANDIDATES = [
    {"name": "RHS_80x60x4", "breadth_mm": 80.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "RHS_80x80x4", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 4.0},
    {"name": "RHS_100x80x5", "breadth_mm": 100.0, "depth_mm": 80.0, "wall_mm": 5.0},
    {"name": "RHS_100x100x5", "breadth_mm": 100.0, "depth_mm": 100.0, "wall_mm": 5.0},
    {"name": "RHS_120x100x6", "breadth_mm": 120.0, "depth_mm": 100.0, "wall_mm": 6.0},
]
COLUMN_CANDIDATES = [
    {"name": "SHS_60x60x4", "breadth_mm": 60.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "SHS_80x80x5", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 5.0},
    {"name": "SHS_100x100x6", "breadth_mm": 100.0, "depth_mm": 100.0, "wall_mm": 6.0},
    {"name": "SHS_120x120x6", "breadth_mm": 120.0, "depth_mm": 120.0, "wall_mm": 6.0},
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rhs_properties(breadth: float, depth: float, wall: float) -> dict:
    if min(breadth, depth, wall) <= 0 or 2 * wall >= min(breadth, depth):
        raise ValueError("Invalid RHS dimensions")
    inner_b = breadth - 2 * wall
    inner_h = depth - 2 * wall
    area = breadth * depth - inner_b * inner_h
    iy = (breadth * depth**3 - inner_b * inner_h**3) / 12.0
    ix = (depth * breadth**3 - inner_h * inner_b**3) / 12.0
    w = iy / (depth / 2.0)
    return {
        "area_mm2": area,
        "I_bending_mm4": iy,
        "W_bending_mm3": w,
        "I_min_mm4": min(ix, iy),
        "radius_gyration_min_mm": math.sqrt(min(ix, iy) / area),
        "inner_breadth_mm": inner_b,
        "inner_depth_mm": inner_h,
    }


def simply_supported_point_load(force_n: float, span_mm: float, eccentricity_mm: float) -> dict:
    if force_n <= 0 or span_mm <= 0 or abs(eccentricity_mm) >= span_mm / 2:
        raise ValueError("Load must be positive and located strictly inside the span")
    a = span_mm / 2.0 + eccentricity_mm  # left support to point load
    b = span_mm - a
    left_reaction = force_n * b / span_mm
    right_reaction = force_n * a / span_mm
    max_moment = force_n * a * b / span_mm
    moment_at_load_eccentricity = force_n * abs(eccentricity_mm)
    return {
        "load_position_from_left_mm": a,
        "distance_to_right_support_mm": b,
        "left_column_reaction_N": left_reaction,
        "right_column_reaction_N": right_reaction,
        "maximum_bending_moment_Nm": max_moment / 1000.0,
        "load_line_moment_about_portal_midline_Nm": moment_at_load_eccentricity / 1000.0,
        "maximum_support_shear_N": max(left_reaction, right_reaction),
        "deflection_at_load_mm_per_EI": force_n * a**2 * b**2 / (3.0 * span_mm),
    }


def evaluate_crosshead(spec: dict, force_n: float, eccentricity_mm: float, multiplier: float) -> dict:
    props = rhs_properties(spec["breadth_mm"], spec["depth_mm"], spec["wall_mm"])
    applied = force_n * multiplier
    beam = simply_supported_point_load(applied, PORTAL_CLEAR_SPAN_MM, eccentricity_mm)
    moment_nmm = beam["maximum_bending_moment_Nm"] * 1000.0
    stress = moment_nmm / props["W_bending_mm3"]
    deflection = beam["deflection_at_load_mm_per_EI"] / (E_MPA * props["I_bending_mm4"])
    shear_area = 2.0 * spec["wall_mm"] * (spec["depth_mm"] - 2.0 * spec["wall_mm"])
    average_web_shear = beam["maximum_support_shear_N"] / shear_area
    return {
        **spec, **props,
        "load_multiplier_sensitivity": multiplier,
        "eccentricity_mm": eccentricity_mm,
        "applied_force_N": applied,
        **{k: v for k, v in beam.items() if k != "deflection_at_load_mm_per_EI"},
        "bending_stress_MPa": stress,
        "bending_stress_over_assumed_yield": stress / FY_MPA,
        "average_two_web_shear_MPa": average_web_shear,
        "deflection_at_load_mm": deflection,
        "deflection_ratio_span_over_delta": PORTAL_CLEAR_SPAN_MM / deflection if deflection else None,
        "deflection_L_over_500_mm": PORTAL_CLEAR_SPAN_MM / 500.0,
        "deflection_L_over_1000_mm": PORTAL_CLEAR_SPAN_MM / 1000.0,
        "deflection_vs_L_over_500": deflection / (PORTAL_CLEAR_SPAN_MM / 500.0),
        "deflection_vs_L_over_1000": deflection / (PORTAL_CLEAR_SPAN_MM / 1000.0),
        "screen_status": "ANALYTICAL_BEAM_ONLY_NOT_A_MEMBER_SELECTION",
    }


def evaluate_column(spec: dict, axial_force_n: float, multiplier: float) -> dict:
    props = rhs_properties(spec["breadth_mm"], spec["depth_mm"], spec["wall_mm"])
    applied = axial_force_n * multiplier
    r = props["radius_gyration_min_mm"]
    slenderness_k1 = PORTAL_COLUMN_UNBRACED_LENGTH_MM / r
    pcr_k1 = math.pi**2 * E_MPA * props["I_min_mm4"] / PORTAL_COLUMN_UNBRACED_LENGTH_MM**2
    stress = applied / props["area_mm2"]
    return {
        **spec, **props,
        "load_multiplier_sensitivity": multiplier,
        "column_axial_load_N": applied,
        "column_compression_stress_MPa": stress,
        "compression_stress_over_assumed_yield": stress / FY_MPA,
        "radius_gyration_min_mm": r,
        "slenderness_K1_L_over_r": slenderness_k1,
        "ideal_euler_pinned_pinned_Pcr_N": pcr_k1,
        "applied_over_ideal_euler_Pcr": applied / pcr_k1,
        "screen_status": "IDEAL_EULER_REFERENCE_ONLY_NOT_A_COLUMN_DESIGN",
    }


def main() -> dict:
    cad = json.loads(CAD_MANIFEST.read_text(encoding="utf-8"))
    load = json.loads(LOAD_MANIFEST.read_text(encoding="utf-8"))["model_envelope"]
    force_n = float(load["maximum_external_payload_force_N"])
    base_reaction_n = float(load["maximum_total_support_reaction_N"])
    max_model_e_mm = float(load["maximum_payload_moment_case"]["eccentricity_mm"])
    assert math.isclose(force_n, 720.0 * 9.81, rel_tol=0, abs_tol=1e-6)
    assert cad["geometry"]["support_span_mm"] == 280.0
    assert cad["geometry"]["eccentricity_range_mm"] == [-120.0, 120.0]
    assert math.isclose(PORTAL_CLEAR_SPAN_MM, 940.0)

    crosshead_rows = [
        evaluate_crosshead(section, force_n, e, factor)
        for section in CROSSHEAD_CANDIDATES
        for factor in LOAD_MULTIPLIERS
        for e in ECCENTRICITY_CASES_MM
    ]
    # Column reactions are generated from the portal beam, not confused with
    # the two specimen support-cell reactions in the separate load-share model.
    column_rows = []
    for factor in LOAD_MULTIPLIERS:
        for e in (-120.0, 120.0):
            beam = simply_supported_point_load(force_n, PORTAL_CLEAR_SPAN_MM, e)
            for side, reaction in (
                ("left", beam["left_column_reaction_N"]),
                ("right", beam["right_column_reaction_N"]),
            ):
                for section in COLUMN_CANDIDATES:
                    column_rows.append({
                        "column_side": side,
                        "eccentricity_mm": e,
                        **evaluate_column(section, reaction, factor),
                    })

    def write_csv(path: Path, rows: list[dict]) -> None:
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    write_csv(OUT_CROSSHEAD, crosshead_rows)
    write_csv(OUT_COLUMNS, column_rows)
    baseline = simply_supported_point_load(force_n, PORTAL_CLEAR_SPAN_MM, 0.0)
    edge = simply_supported_point_load(force_n, PORTAL_CLEAR_SPAN_MM, 120.0)
    crosshead_critical = max(crosshead_rows, key=lambda row: row["bending_stress_MPa"])
    column_critical = max(column_rows, key=lambda row: row["applied_over_ideal_euler_Pcr"])
    report = {
        "study": "tr24x5_bench_portal_members_v1",
        "status": "PRELIMINARY_MEMBER_SCREEN_NO_STRUCTURAL_RELEASE",
        "scope": "2D simply-supported crosshead beam and ideal pin-ended column sensitivity only; not a portal-frame solution or finite-element analysis.",
        "input_basis": {
            "cad_concept_manifest": str(CAD_MANIFEST.relative_to(ROOT)),
            "cad_concept_sha256": sha256(CAD_MANIFEST),
            "cad_builder": str(CAD_BUILDER.relative_to(ROOT)),
            "cad_builder_sha256": sha256(CAD_BUILDER),
            "instrumentation_load_envelope": str(LOAD_MANIFEST.relative_to(ROOT)),
            "instrumentation_load_envelope_sha256": sha256(LOAD_MANIFEST),
        },
        "material_benchmark_only": {
            "label": MATERIAL_LABEL,
            "E_MPa": E_MPA,
            "assumed_yield_strength_MPa": FY_MPA,
            "material_selected": False,
            "design_allowable_or_code_factor": None,
        },
        "geometry": {
            "portal_column_centres_x_mm": list(COLUMN_CENTRE_X_MM),
            "crosshead_simple_support_span_mm": PORTAL_CLEAR_SPAN_MM,
            "column_unbraced_length_reference_mm": PORTAL_COLUMN_UNBRACED_LENGTH_MM,
            "ram_eccentricity_cases_mm": list(ECCENTRICITY_CASES_MM),
            "support_span_under_test_article_mm": cad["geometry"]["support_span_mm"],
            "these_two_spans_are_distinct": True,
            "note": "Portal span is inferred from the concept builder upright centre positions; it is not yet a released fabrication dimension.",
        },
        "loads": {
            "maximum_actuator_payload_force_N": force_n,
            "maximum_total_specimen_support_reaction_N_includes_assumed_mechanism_mass": base_reaction_n,
            "support_model_payload_moment_Nm_at_97_5mm": load["maximum_payload_eccentricity_moment_Nm"],
            "portal_crosshead_loadline_moment_Nm_at_120mm": force_n * 0.120,
            "baseline_central_crosshead_case": baseline,
            "positive_120mm_crosshead_case": edge,
            "sensitivity_multipliers": list(LOAD_MULTIPLIERS),
            "multipliers_are_not_code_or_design_factors": True,
            "support_cell_reactions_are_not_portal_column_reactions": True,
        },
        "crosshead_candidates": {
            "candidate_count": len(CROSSHEAD_CANDIDATES),
            "evaluated_rows": len(crosshead_rows),
            "critical_row_by_bending_stress": crosshead_critical,
            "candidates": CROSSHEAD_CANDIDATES,
            "csv": str(OUT_CROSSHEAD.relative_to(ROOT)),
        },
        "column_candidates": {
            "candidate_count": len(COLUMN_CANDIDATES),
            "evaluated_rows": len(column_rows),
            "critical_row_by_applied_over_euler": column_critical,
            "candidates": COLUMN_CANDIDATES,
            "csv": str(OUT_COLUMNS.relative_to(ROOT)),
            "euler_boundary_condition": "ideal pin-pin, K=1, concentric axial load",
            "euler_result_is_not_a_design_capacity": True,
        },
        "not_analyzed": [
            "rigid-jointed portal frame action, corner moment transfer and joint rotational stiffness",
            "crosshead local flange/web bending, crippling, distortional/local buckling and load introduction patch",
            "column frame sway, initial bow, residual stress, second-order effects and connection eccentricity",
            "base beams, support pedestals, load-cell seats, carriage rails, carriage lock and anchor/floor load paths",
            "weld groups, bolts, base plates, anchor tension/shear, concrete breakout, sliding and overturning",
            "torsion from off-axis actuator/guide alignment and out-of-plane load components",
            "fatigue, impact, actuator stall, end-stop energy, proof load, safety factors and applicable code checks",
            "measured material certificates, actual vehicle corner loads, actual fixture tare and measured frame stiffness",
        ],
        "decision": {
            "status": "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING",
            "reason": "A simple beam and ideal column screen cannot validate the portal frame, joints, base, carriage, anchors or safety containment.",
            "next_structural_gate": "Define the real joint/load-path geometry and a qualified material/product specification, then run a rigid-frame calculation and independent FEA with connection, base and anchor checks.",
        },
    }
    OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "force_N": force_n,
        "portal_span_mm": PORTAL_CLEAR_SPAN_MM,
        "central_Mmax_Nm": baseline["maximum_bending_moment_Nm"],
        "edge_reactions_N": [edge["left_column_reaction_N"], edge["right_column_reaction_N"]],
        "edge_Mmax_Nm": edge["maximum_bending_moment_Nm"],
        "loadline_moment_Nm": force_n * 0.120,
        "crosshead_critical": {
            "section": crosshead_critical["name"],
            "multiplier": crosshead_critical["load_multiplier_sensitivity"],
            "eccentricity_mm": crosshead_critical["eccentricity_mm"],
            "stress_MPa": crosshead_critical["bending_stress_MPa"],
            "deflection_mm": crosshead_critical["deflection_at_load_mm"],
        },
        "column_critical": {
            "section": column_critical["name"],
            "applied_over_euler": column_critical["applied_over_ideal_euler_Pcr"],
            "compression_MPa": column_critical["column_compression_stress_MPa"],
        },
        "outputs": [str(OUT_JSON), str(OUT_CROSSHEAD), str(OUT_COLUMNS)],
    }, indent=2))
    return report


if __name__ == "__main__":
    main()
