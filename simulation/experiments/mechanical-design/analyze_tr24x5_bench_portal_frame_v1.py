#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""2D rigid-jointed portal-frame solver for the TR24x5 test bench.

Linear elastic Euler-Bernoulli plane-frame screening only. This is not a
qualified design, code check, 3D FEA, connection design, or loading release.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CAD_BUILDER = ROOT / "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py"
CAD_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v1/tr24x5_dual_screw_bench_portal_concept_v1.json"
LOAD_MANIFEST = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/tr24x5_dual_screw_bench_instrumentation_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_bench_portal_frame_v1"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = OUT_DIR / "tr24x5_bench_portal_frame_v1.json"
OUT_CSV = OUT_DIR / "portal_frame_case_sweep_v1.csv"

E_MPA = 210_000.0
FY_MPA = 355.0
MATERIAL_LABEL = "generic steel benchmark only; E=210 GPa, Fy=355 MPa assumed"
PORTAL_SPAN_MM = 940.0
PORTAL_HEIGHT_MM = 1_080.0
ECCENTRICITIES_MM = (-120.0, 0.0, 120.0)
LOAD_MULTIPLIERS = (1.0, 1.5, 2.0)
BASE_CONDITIONS = ("fixed", "pinned")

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


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rhs_properties(breadth_mm: float, depth_mm: float, wall_mm: float) -> dict:
    if min(breadth_mm, depth_mm, wall_mm) <= 0 or 2 * wall_mm >= min(breadth_mm, depth_mm):
        raise ValueError("Invalid RHS/SHS dimensions")
    bi = breadth_mm - 2 * wall_mm
    hi = depth_mm - 2 * wall_mm
    area = breadth_mm * depth_mm - bi * hi
    i_y = (breadth_mm * depth_mm**3 - bi * hi**3) / 12.0
    i_x = (depth_mm * breadth_mm**3 - hi * bi**3) / 12.0
    return {
        "area_mm2": area,
        "I_y_mm4": i_y,
        "I_x_mm4": i_x,
        "I_weak_mm4": min(i_x, i_y),
        "W_y_mm3": i_y / (depth_mm / 2.0),
        "W_x_mm3": i_x / (breadth_mm / 2.0),
        "radius_gyration_weak_mm": math.sqrt(min(i_x, i_y) / area),
    }


def local_frame_stiffness(ea: float, ei: float, length: float) -> np.ndarray:
    """6x6 Euler-Bernoulli plane-frame local stiffness matrix."""
    if length <= 0:
        raise ValueError("Frame member length must be positive")
    a = ea / length
    b = 12.0 * ei / length**3
    c = 6.0 * ei / length**2
    d = 4.0 * ei / length
    e = 2.0 * ei / length
    return np.array([
        [ a, 0, 0, -a, 0, 0],
        [ 0, b, c,  0,-b, c],
        [ 0, c, d,  0,-c, e],
        [-a, 0, 0,  a, 0, 0],
        [ 0,-b,-c,  0, b,-c],
        [ 0, c, e,  0,-c, d],
    ], dtype=float)


def transformation(c: float, s: float) -> np.ndarray:
    """Global-to-local displacement transformation for each node [ux, uz, rot]."""
    one = np.array([
        [c, s, 0.0],
        [-s, c, 0.0],
        [0.0, 0.0, 1.0],
    ])
    t = np.zeros((6, 6), dtype=float)
    t[:3, :3] = one
    t[3:, 3:] = one
    return t


def build_frame_nodes(eccentricity_mm: float) -> tuple[list[tuple[float, float]], list[tuple[int, int, str]]]:
    x_load = PORTAL_SPAN_MM / 2.0 + eccentricity_mm
    if not 0 < x_load < PORTAL_SPAN_MM:
        raise ValueError("Ram position must stay strictly between the column centre lines")
    # x-z plane coordinates; positive z upward.
    nodes = [
        (0.0, 0.0),                       # 0 left base
        (0.0, PORTAL_HEIGHT_MM),         # 1 left rigid corner
        (x_load, PORTAL_HEIGHT_MM),      # 2 ram load node
        (PORTAL_SPAN_MM, PORTAL_HEIGHT_MM),  # 3 right rigid corner
        (PORTAL_SPAN_MM, 0.0),           # 4 right base
    ]
    members = [
        (0, 1, "left_column"),
        (1, 2, "crosshead_left"),
        (2, 3, "crosshead_right"),
        (4, 3, "right_column"),
    ]
    return nodes, members


def solve_portal_frame(
    force_n: float,
    eccentricity_mm: float,
    base_condition: str,
    crosshead: dict,
    column: dict,
) -> dict:
    if force_n <= 0:
        raise ValueError("Force must be positive")
    if base_condition not in BASE_CONDITIONS:
        raise ValueError("base_condition must be fixed or pinned")
    nodes, members = build_frame_nodes(eccentricity_mm)
    n_dof = 3 * len(nodes)
    global_k = np.zeros((n_dof, n_dof), dtype=float)
    global_f = np.zeros(n_dof, dtype=float)
    load_node = 2
    global_f[3 * load_node + 1] = -force_n

    props_by_role = {
        "left_column": (column, rhs_properties(**{
            "breadth_mm": column["breadth_mm"],
            "depth_mm": column["depth_mm"],
            "wall_mm": column["wall_mm"],
        })),
        "right_column": (column, rhs_properties(**{
            "breadth_mm": column["breadth_mm"],
            "depth_mm": column["depth_mm"],
            "wall_mm": column["wall_mm"],
        })),
        "crosshead_left": (crosshead, rhs_properties(**{
            "breadth_mm": crosshead["breadth_mm"],
            "depth_mm": crosshead["depth_mm"],
            "wall_mm": crosshead["wall_mm"],
        })),
        "crosshead_right": (crosshead, rhs_properties(**{
            "breadth_mm": crosshead["breadth_mm"],
            "depth_mm": crosshead["depth_mm"],
            "wall_mm": crosshead["wall_mm"],
        })),
    }
    element_data = []
    for start, end, role in members:
        x1, z1 = nodes[start]
        x2, z2 = nodes[end]
        dx, dz = x2 - x1, z2 - z1
        length = math.hypot(dx, dz)
        c, s = dx / length, dz / length
        spec, props = props_by_role[role]
        i_bend = props["I_y_mm4"]  # bending in the portal x-z plane
        k_local = local_frame_stiffness(E_MPA * props["area_mm2"], E_MPA * i_bend, length)
        trans = transformation(c, s)
        k_global_e = trans.T @ k_local @ trans
        dofs = np.array([3*start, 3*start+1, 3*start+2, 3*end, 3*end+1, 3*end+2])
        global_k[np.ix_(dofs, dofs)] += k_global_e
        element_data.append({
            "start": start, "end": end, "role": role,
            "length_mm": length, "c": c, "s": s,
            "dofs": dofs, "k_local": k_local, "transformation": trans,
            "area_mm2": props["area_mm2"], "I_y_mm4": i_bend,
            "W_y_mm3": props["W_y_mm3"], "spec": spec,
        })

    restrained = [0, 1, 12, 13]  # base UX and UZ at both feet
    if base_condition == "fixed":
        restrained += [2, 14]  # base rotations restrained
    free = np.array([i for i in range(n_dof) if i not in set(restrained)], dtype=int)
    displacements = np.zeros(n_dof, dtype=float)
    k_ff = global_k[np.ix_(free, free)]
    f_f = global_f[free]
    try:
        displacements[free] = np.linalg.solve(k_ff, f_f)
    except np.linalg.LinAlgError as exc:
        raise RuntimeError(f"Singular portal stiffness for {base_condition} support") from exc

    reactions = global_k @ displacements - global_f
    element_results = []
    for item in element_data:
        d_global = displacements[item["dofs"]]
        d_local = item["transformation"] @ d_global
        end_forces = item["k_local"] @ d_local
        n_abs = max(abs(float(end_forces[0])), abs(float(end_forces[3])))
        m_abs = max(abs(float(end_forces[2])), abs(float(end_forces[5])))
        sigma_axial = n_abs / item["area_mm2"]
        sigma_bending = m_abs / item["W_y_mm3"]
        # Conservative envelope: combine independent absolute maxima, not
        # necessarily co-located or same-sign stresses.
        sigma_envelope = sigma_axial + sigma_bending
        element_results.append({
            "role": item["role"],
            "length_mm": item["length_mm"],
            "max_abs_axial_force_N": n_abs,
            "max_abs_end_moment_Nm": m_abs / 1000.0,
            "max_abs_end_shear_N": max(abs(float(end_forces[1])), abs(float(end_forces[4]))),
            "axial_stress_envelope_MPa": sigma_axial,
            "bending_stress_envelope_MPa": sigma_bending,
            "combined_absolute_stress_envelope_MPa": sigma_envelope,
            "combined_envelope_over_assumed_yield": sigma_envelope / FY_MPA,
            "end_forces_local": [float(v) for v in end_forces],
        })

    left_base = {"Fx_N": float(reactions[0]), "Fz_N": float(reactions[1]), "moment_Nm": float(reactions[2] / 1000.0)}
    right_base = {"Fx_N": float(reactions[12]), "Fz_N": float(reactions[13]), "moment_Nm": float(reactions[14] / 1000.0)}
    reaction_fx = left_base["Fx_N"] + right_base["Fx_N"]
    reaction_fz = left_base["Fz_N"] + right_base["Fz_N"]
    # In the adopted x-z plane, moment about the left base is x*Fz - z*Fx.
    reaction_moment = (
        left_base["moment_Nm"] + right_base["moment_Nm"]
        + (PORTAL_SPAN_MM / 1000.0) * right_base["Fz_N"]
    )
    load_moment = (nodes[load_node][0] / 1000.0) * (-force_n)
    vertical_displacement = float(displacements[3 * load_node + 1])
    horizontal_drift = max(abs(float(displacements[3 * i])) for i in (1, 3))
    max_vertical_displacement = max(abs(float(displacements[3*i+1])) for i in (1, 2, 3))
    max_element_stress = max(e["combined_absolute_stress_envelope_MPa"] for e in element_results)
    max_member_moment = max(e["max_abs_end_moment_Nm"] for e in element_results)

    return {
        "base_condition": base_condition,
        "eccentricity_mm": eccentricity_mm,
        "force_N": force_n,
        "ram_position_from_left_column_mm": nodes[load_node][0],
        "crosshead_candidate": crosshead["name"],
        "column_candidate": column["name"],
        "left_base_reaction": left_base,
        "right_base_reaction": right_base,
        "sum_base_reaction_Fx_N": reaction_fx,
        "sum_base_reaction_Fz_N": reaction_fz,
        "sum_base_reaction_moment_about_left_base_Nm": reaction_moment,
        "load_moment_about_left_base_Nm": load_moment,
        "vertical_force_balance_error_N": reaction_fz - force_n,
        "horizontal_force_balance_error_N": reaction_fx,
        "moment_balance_error_Nm": reaction_moment + load_moment,
        "ram_vertical_displacement_mm": vertical_displacement,
        "max_top_vertical_displacement_mm": max_vertical_displacement,
        "max_top_horizontal_drift_mm": horizontal_drift,
        "max_member_end_moment_Nm": max_member_moment,
        "max_combined_absolute_stress_envelope_MPa": max_element_stress,
        "max_combined_envelope_over_assumed_yield": max_element_stress / FY_MPA,
        "member_results": element_results,
        "nodal_displacements_mm_rad": [
            [float(displacements[3*i]), float(displacements[3*i+1]), float(displacements[3*i+2])]
            for i in range(len(nodes))
        ],
        "model_status": "LINEAR_2D_RIGID_JOINT_FRAME_SCREEN_ONLY",
    }


def main() -> dict:
    cad = json.loads(CAD_MANIFEST.read_text(encoding="utf-8"))
    load_data = json.loads(LOAD_MANIFEST.read_text(encoding="utf-8"))["model_envelope"]
    force_n = float(load_data["maximum_external_payload_force_N"])
    assert math.isclose(PORTAL_SPAN_MM, 940.0)
    assert cad["geometry"]["eccentricity_range_mm"] == [-120.0, 120.0]
    assert math.isclose(PORTAL_HEIGHT_MM, 1_080.0)

    # Use full force at the service-model envelope and apply separate
    # sensitivity multipliers; multipliers are not load-code or safety factors.
    cases = []
    for cross in CROSSHEAD_CANDIDATES:
        for col in COLUMN_CANDIDATES:
            for support in BASE_CONDITIONS:
                for ecc in ECCENTRICITIES_MM:
                    for multiplier in LOAD_MULTIPLIERS:
                        result = solve_portal_frame(force_n * multiplier, ecc, support, cross, col)
                        result["load_multiplier_sensitivity"] = multiplier
                        cases.append(result)

    # Validate equilibrium numerically on every case before emitting the report.
    max_f_error = max(abs(r["vertical_force_balance_error_N"]) for r in cases)
    max_h_error = max(abs(r["horizontal_force_balance_error_N"]) for r in cases)
    max_m_error = max(abs(r["moment_balance_error_Nm"]) for r in cases)
    if max_f_error > 1e-5 or max_h_error > 1e-5 or max_m_error > 1e-4:
        raise RuntimeError(
            f"Portal equilibrium failure: Fx={max_h_error}, Fz={max_f_error}, M={max_m_error}"
        )

    flat_rows = []
    for r in cases:
        flat_rows.append({
            "crosshead_candidate": r["crosshead_candidate"],
            "column_candidate": r["column_candidate"],
            "base_condition": r["base_condition"],
            "eccentricity_mm": r["eccentricity_mm"],
            "load_multiplier_sensitivity": r["load_multiplier_sensitivity"],
            "force_N": r["force_N"],
            "left_base_Fx_N": r["left_base_reaction"]["Fx_N"],
            "left_base_Fz_N": r["left_base_reaction"]["Fz_N"],
            "left_base_moment_Nm": r["left_base_reaction"]["moment_Nm"],
            "right_base_Fx_N": r["right_base_reaction"]["Fx_N"],
            "right_base_Fz_N": r["right_base_reaction"]["Fz_N"],
            "right_base_moment_Nm": r["right_base_reaction"]["moment_Nm"],
            "ram_vertical_displacement_mm": r["ram_vertical_displacement_mm"],
            "max_top_horizontal_drift_mm": r["max_top_horizontal_drift_mm"],
            "max_top_vertical_displacement_mm": r["max_top_vertical_displacement_mm"],
            "max_member_end_moment_Nm": r["max_member_end_moment_Nm"],
            "max_combined_absolute_stress_envelope_MPa": r["max_combined_absolute_stress_envelope_MPa"],
            "max_combined_envelope_over_assumed_yield": r["max_combined_envelope_over_assumed_yield"],
            "vertical_force_balance_error_N": r["vertical_force_balance_error_N"],
            "horizontal_force_balance_error_N": r["horizontal_force_balance_error_N"],
            "moment_balance_error_Nm": r["moment_balance_error_Nm"],
            "model_status": r["model_status"],
        })
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat_rows[0]))
        writer.writeheader()
        writer.writerows(flat_rows)

    service_cases = [r for r in cases if r["load_multiplier_sensitivity"] == 1.0]
    max_stress = max(service_cases, key=lambda r: r["max_combined_absolute_stress_envelope_MPa"])
    max_deflection = max(service_cases, key=lambda r: abs(r["ram_vertical_displacement_mm"]))
    max_drift = max(service_cases, key=lambda r: r["max_top_horizontal_drift_mm"])
    max_base_moment = max(service_cases, key=lambda r: max(abs(r["left_base_reaction"]["moment_Nm"]), abs(r["right_base_reaction"]["moment_Nm"])))
    central_candidates = [
        r for r in service_cases
        if r["base_condition"] == "pinned"
        and r["eccentricity_mm"] == 0.0
        and r["crosshead_candidate"] == "RHS_80x60x4"
        and r["column_candidate"] == "SHS_60x60x4"
    ]
    report = {
        "study": "tr24x5_bench_portal_frame_v1",
        "status": "PRELIMINARY_2D_FRAME_SCREEN_NO_STRUCTURAL_RELEASE",
        "scope": "Linear elastic 2D rigid-jointed portal frame with axial and bending stiffness; Euler-Bernoulli members; fixed/pinned base sensitivity. Not full 3D FEA, design-code verification or construction release.",
        "input_basis": {
            "cad_manifest": str(CAD_MANIFEST.relative_to(ROOT)),
            "cad_manifest_sha256": file_sha256(CAD_MANIFEST),
            "cad_builder": str(CAD_BUILDER.relative_to(ROOT)),
            "cad_builder_sha256": file_sha256(CAD_BUILDER),
            "load_envelope": str(LOAD_MANIFEST.relative_to(ROOT)),
            "load_envelope_sha256": file_sha256(LOAD_MANIFEST),
        },
        "material_benchmark_only": {
            "label": MATERIAL_LABEL,
            "E_MPa": E_MPA,
            "assumed_yield_strength_MPa": FY_MPA,
            "material_selected": False,
            "allowable_stress_or_code_factor": None,
        },
        "geometry": {
            "portal_span_mm": PORTAL_SPAN_MM,
            "portal_height_mm": PORTAL_HEIGHT_MM,
            "ram_eccentricity_cases_mm": list(ECCENTRICITIES_MM),
            "joint_model": "rigid beam-to-column joints",
            "base_support_sensitivity": list(BASE_CONDITIONS),
            "test_article_support_span_mm": cad["geometry"]["support_span_mm"],
            "distinct_support_spans": True,
        },
        "load_basis": {
            "maximum_unmultiplied_payload_force_N": force_n,
            "source_payload_case_kg": 720.0,
            "model_multiplier_sensitivity": list(LOAD_MULTIPLIERS),
            "multipliers_are_not_design_or_safety_factors": True,
            "fixture_and_mechanism_tare": "not added to actuator force; actual tare and mass distribution must be measured",
        },
        "solver": {
            "element_type": "2D Euler-Bernoulli frame element (axial + bending)",
            "degrees_of_freedom_per_node": ["horizontal_translation_mm", "vertical_translation_mm", "in_plane_rotation_rad"],
            "shear_deformation": "not included",
            "geometric_non_linearity_and_second_order": "not included",
            "plasticity_and_residual_stress": "not included",
            "initial_imperfections": "not included",
            "cross_section": "ideal sharp-corner RHS/SHS, uniform wall, no corner radii",
            "connections": "perfect rigid beam-column intersections; no local joint flexibility or strength check",
        },
        "equilibrium_verification": {
            "case_count": len(cases),
            "max_absolute_horizontal_force_error_N": max_h_error,
            "max_absolute_vertical_force_error_N": max_f_error,
            "max_absolute_global_moment_error_Nm": max_m_error,
            "all_cases_in_equilibrium": True,
        },
        "service_envelope_findings": {
            "max_member_stress_envelope_case": max_stress,
            "max_ram_vertical_displacement_case": max_deflection,
            "max_top_horizontal_drift_case": max_drift,
            "max_base_moment_case": max_base_moment,
            "reference_case_80x60x4_pinned_center": central_candidates[0] if central_candidates else None,
        },
        "results_csv": str(OUT_CSV.relative_to(ROOT)),
        "excluded_from_this_model": [
            "out-of-plane frame stability and torsion",
            "local/distortional buckling and cross-section effective properties",
            "shear deformation and local load introduction / bearing",
            "base plates, gussets, welds, bolts, anchors, concrete/floor bearing and breakout",
            "carriage rails, eccentric carriage lock, actuator mounts and retention",
            "support cell pedestals, spherical seats and lower base frame load path",
            "actuator stall, jam, impact, end-stop energy, fatigue and failure containment",
            "measured section certificates, actual vehicle loads, measured fixture tare and calibration",
            "applicable building/machinery structural design code factors and load combinations",
        ],
        "decision": {
            "status": "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING",
            "reason": "2D linear rigid-jointed analysis is a more complete frame idealization but does not validate local joints, out-of-plane stability, base, anchors, floor, carriage or safety containment.",
            "next_gate": "Freeze connection and base geometry, then perform an independent 3D shell/solid FEA with mesh convergence, imperfections, contact/bolt/weld representations, and hand checks of anchors and the floor before selecting any member.",
        },
    }
    OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "cases": len(cases),
        "equilibrium": report["equilibrium_verification"],
        "service_critical": {
            "crosshead": max_stress["crosshead_candidate"],
            "column": max_stress["column_candidate"],
            "base": max_stress["base_condition"],
            "eccentricity_mm": max_stress["eccentricity_mm"],
            "stress_envelope_MPa": max_stress["max_combined_absolute_stress_envelope_MPa"],
            "stress_over_assumed_yield": max_stress["max_combined_envelope_over_assumed_yield"],
        },
        "max_service_ram_deflection_mm": max_deflection["ram_vertical_displacement_mm"],
        "max_service_top_drift_mm": max_drift["max_top_horizontal_drift_mm"],
        "max_service_base_moment_Nm": max(abs(max_base_moment["left_base_reaction"]["moment_Nm"]), abs(max_base_moment["right_base_reaction"]["moment_Nm"])),
        "outputs": [str(OUT_JSON), str(OUT_CSV)],
    }, indent=2))
    return report


if __name__ == "__main__":
    main()
