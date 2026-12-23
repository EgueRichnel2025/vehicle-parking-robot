#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen member self-weight on the TR24x5 V2 rigid-offset space frame.

Uses ideal SHS/RHS areas and a nominal steel density. Does not include joint
parts or issue structural, anchor, fabrication or test authorization.
"""
from __future__ import annotations
import csv
import json
import math
import runpy
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py"
TAKEOFF = ROOT / "simulation/results/tr24x5_preliminary_member_takeoff_v1/tr24x5_preliminary_member_takeoff_v1.json"
OUT = ROOT / "simulation/results/tr24x5_bench_self_weight_v1"
DENSITY_KG_M3 = 7850.0
GRAVITY_M_S2 = 9.80665
PAYLOAD_REFERENCE_N = 7063.2
ECCENTRICITIES_X_MM = (-120.0, 0.0, 120.0)
BASE_CONDITIONS = ("pinned", "fixed")


def _vec(values: list[float], scale: float = 1.0) -> list[float]:
    return [float(v) * scale for v in values]


def _case_id(boundary: str, cross: str, column: str, base: str, ex: float) -> str:
    return "|".join((boundary, cross, column, base, f"ex{ex:+.0f}"))


def build_report() -> dict[str, Any]:
    model = runpy.run_path(str(MODEL), run_name="tr24x5_space_frame_v2_self_weight_import")
    takeoff = json.loads(TAKEOFF.read_text(encoding="utf-8"))
    solve = model["solve_space_frame"]
    candidates = {
        "crosshead": model["CROSSHEAD_CANDIDATES"],
        "column": model["COLUMN_CANDIDATES"],
        "base": model["BASE_CANDIDATES"],
    }
    results: list[dict[str, Any]] = []
    for cross in candidates["crosshead"]:
        for column in candidates["column"]:
            for base in candidates["base"]:
                for boundary in BASE_CONDITIONS:
                    for ex in ECCENTRICITIES_X_MM:
                        payload_only = solve(PAYLOAD_REFERENCE_N, ex, boundary, cross, column, base)
                        combined = solve(
                            PAYLOAD_REFERENCE_N, ex, boundary, cross, column, base,
                            self_weight_density_kg_m3=DENSITY_KG_M3,
                        )
                        mass = float(combined["self_weight_total_mass_kg"])
                        weight = mass * GRAVITY_M_S2
                        supports: dict[str, Any] = {}
                        vertical_sum = 0.0
                        for foot in ("front_left", "front_right", "rear_right", "rear_left"):
                            full = combined["support_reactions"][foot]
                            base_reaction = payload_only["support_reactions"][foot]
                            f_full = _vec(full["reaction_force_N"])
                            m_full = _vec(full["reaction_moment_Nm"])
                            f_base = _vec(base_reaction["reaction_force_N"])
                            m_base = _vec(base_reaction["reaction_moment_Nm"])
                            f_delta = [a - b for a, b in zip(f_full, f_base)]
                            m_delta = [a - b for a, b in zip(m_full, m_base)]
                            vertical_sum += f_full[2]
                            supports[foot] = {
                                "position_xyz_mm": full["position_mm"],
                                "payload_only_force_global_N": f_base,
                                "payload_only_moment_global_Nm": m_base,
                                "self_weight_increment_force_global_N": f_delta,
                                "self_weight_increment_moment_global_Nm": m_delta,
                                "combined_force_global_N": f_full,
                                "combined_moment_global_Nm": m_full,
                            }
                        vertical_error = vertical_sum - (PAYLOAD_REFERENCE_N + weight)
                        force_residual = max(abs(v) for v in combined["global_force_residual_N"])
                        moment_residual = max(abs(v) for v in combined["global_moment_residual_Nm"])
                        if abs(vertical_error) > 1e-5 or force_residual > 1e-5 or moment_residual > 1e-4:
                            raise RuntimeError(
                                f"Equilibrium failed for {_case_id(boundary,cross['name'],column['name'],base['name'],ex)}: "
                                f"vertical={vertical_error}, force={force_residual}, moment={moment_residual}"
                            )
                        results.append({
                            "case_id": _case_id(boundary, cross["name"], column["name"], base["name"], ex),
                            "boundary_condition": boundary,
                            "crosshead_candidate": cross["name"],
                            "column_candidate": column["name"],
                            "base_candidate": base["name"],
                            "payload_reference_N": PAYLOAD_REFERENCE_N,
                            "load_line_eccentricity_x_mm": ex,
                            "density_kg_m3": DENSITY_KG_M3,
                            "gravity_m_s2": GRAVITY_M_S2,
                            "member_mass_by_role_kg": combined["self_weight_mass_by_role_kg"],
                            "member_total_mass_kg": mass,
                            "member_self_weight_N": weight,
                            "self_weight_fraction_of_payload_pct": weight / PAYLOAD_REFERENCE_N * 100.0,
                            "member_mass_centre_xyz_mm": combined["self_weight_centre_of_mass_xyz_mm"],
                            "support_vertical_reaction_sum_N": vertical_sum,
                            "vertical_equilibrium_error_N": vertical_error,
                            "global_force_residual_max_N": force_residual,
                            "global_moment_residual_max_Nm": moment_residual,
                            "supports": supports,
                        })
    if len(results) != 162:
        raise RuntimeError(f"Expected 162 cases (27 section groups × 2 supports × 3 offsets), got {len(results)}")

    masses = [c["member_total_mass_kg"] for c in results]
    weights = [c["member_self_weight_N"] for c in results]
    verticals = [s["combined_force_global_N"][2] for c in results for s in c["supports"].values()]
    role_mass_extrema = {}
    for role in ("crosshead", "column", "base_x", "base_y"):
        vals = [c["member_mass_by_role_kg"].get(role, 0.0) for c in results]
        role_mass_extrema[role] = {"minimum_kg": min(vals), "maximum_kg": max(vals)}
    return {
        "case": "tr24x5_bench_self_weight_v1",
        "status": "MEMBER_SELF_WEIGHT_SCREEN_ONLY_NO_STRUCTURAL_RELEASE",
        "date": "2026-12-23",
        "model": str(MODEL.relative_to(ROOT)),
        "source_takeoff": str(TAKEOFF.relative_to(ROOT)),
        "method": {
            "profile_area": "Ideal sharp-corner RHS/SHS area used by the V2 beam model: B×H − (B−2t)×(H−2t).",
            "density_kg_m3": DENSITY_KG_M3,
            "gravity_m_s2": GRAVITY_M_S2,
            "load_application": "Uniform gravity line load applied along each physical beam member as an Euler-Bernoulli consistent nodal load, transformed through the exact rigid offsets to the reference nodes.",
            "member_geometry": "Physical centrelines and end offsets from the V2 model; base cross-members remain continuous in physical geometry and analytically split at column contact nodes.",
            "superposition": "Payload-only and payload-plus-member-self-weight solutions are run with the same section set and boundary condition; their difference isolates the linear self-weight reaction increment.",
        },
        "payload_basis": {
            "force_N": PAYLOAD_REFERENCE_N,
            "historical_mass_case_kg": 720.0,
            "this_is_not_a_rated_capacity": True,
            "load_line_eccentricity_x_mm": list(ECCENTRICITIES_X_MM),
            "out_of_plane_eccentricity_y_mm": 0.0,
        },
        "case_count": len(results),
        "section_combinations": 27,
        "boundary_conditions": list(BASE_CONDITIONS),
        "cases_per_boundary_condition": 81,
        "summary": {
            "member_mass_range_kg": {"minimum": min(masses), "maximum": max(masses)},
            "member_self_weight_range_N": {"minimum": min(weights), "maximum": max(weights)},
            "self_weight_fraction_of_payload_range_pct": {
                "minimum": min(weights) / PAYLOAD_REFERENCE_N * 100.0,
                "maximum": max(weights) / PAYLOAD_REFERENCE_N * 100.0,
            },
            "combined_vertical_support_reaction_range_N": {"minimum": min(verticals), "maximum": max(verticals)},
            "member_mass_by_role_range_kg": role_mass_extrema,
            "all_vertical_equilibria_pass": all(abs(c["vertical_equilibrium_error_N"]) < 1e-5 for c in results),
            "all_global_equilibria_pass": all(c["global_force_residual_max_N"] < 1e-5 and c["global_moment_residual_max_Nm"] < 1e-4 for c in results),
        },
        "candidate_cases": results,
        "limitations": [
            "Only the straight crosshead, columns and base RHS/SHS members are included; no plates, ears, gussets, weld metal, bolts, anchors, sensors, cables, actuator, gearbox, screw drive, carriage, fixtures, test article, coatings or attached accessories.",
            "Steel density 7850 kg/m3 is an assumption, not a supplier material certificate or weighed value.",
            "Sharp-corner nominal areas ignore corner radii, weld seams, thickness tolerance and product mass tolerances.",
            "Section options are alternatives. No candidate is selected or combined with other candidate rows as one physical structure.",
            "Payload is the historical 720 kg reference only; it is not a rated capacity or approved operating case.",
            "The beam model remains linear, Euler-Bernoulli, with rigid joints and idealized pinned/fixed support conditions.",
            "No uplift, contact opening, slab flexibility, plate flexibility, anchor-group mechanics, local shell behavior or connection failure is modeled.",
            "Member end actions from the solver are not a local stress design; distributed-load maximum bending between element ends requires a separate section-force recovery before stress checks.",
        ],
        "decision": {
            "measured_frame_mass_available": False,
            "selected_profile_combination": None,
            "self_weight_design_case_approved": False,
            "anchor_or_plate_design_authorized": False,
            "fabrication_or_loading_authorized": False,
            "next_gate": "Obtain supplier profile mass tables and weigh the actual frame after fabrication; separately inventory drive, carriage, sensors, accessories and fixtures, then update the mass distribution before structural release.",
        },
    }


def write_outputs(report: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_bench_self_weight_v1.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = [
        "case_id", "boundary_condition", "crosshead_candidate", "column_candidate", "base_candidate",
        "payload_reference_N", "load_line_eccentricity_x_mm", "density_kg_m3", "gravity_m_s2",
        "crosshead_mass_kg", "column_mass_kg", "base_x_mass_kg", "base_y_mass_kg",
        "member_total_mass_kg", "member_self_weight_N", "self_weight_fraction_of_payload_pct",
        "member_mass_centre_x_mm", "member_mass_centre_y_mm", "member_mass_centre_z_mm",
        "foot", "foot_x_mm", "foot_y_mm", "foot_z_mm",
        "payload_only_Fx_N", "payload_only_Fy_N", "payload_only_Fz_N",
        "self_weight_increment_Fx_N", "self_weight_increment_Fy_N", "self_weight_increment_Fz_N",
        "combined_Fx_N", "combined_Fy_N", "combined_Fz_N",
        "payload_only_Mx_Nm", "payload_only_My_Nm", "payload_only_Mz_Nm",
        "self_weight_increment_Mx_Nm", "self_weight_increment_My_Nm", "self_weight_increment_Mz_Nm",
        "combined_Mx_Nm", "combined_My_Nm", "combined_Mz_Nm",
        "support_vertical_reaction_sum_N", "vertical_equilibrium_error_N",
        "global_force_residual_max_N", "global_moment_residual_max_Nm",
    ]
    with (OUT / "tr24x5_bench_self_weight_support_cases_v1.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for case in report["candidate_cases"]:
            for foot, support in case["supports"].items():
                pos = support["position_xyz_mm"]
                pf, sf, cf = (support[k] for k in ("payload_only_force_global_N", "self_weight_increment_force_global_N", "combined_force_global_N"))
                pm, sm, cm = (support[k] for k in ("payload_only_moment_global_Nm", "self_weight_increment_moment_global_Nm", "combined_moment_global_Nm"))
                masses = case["member_mass_by_role_kg"]
                writer.writerow({
                    "case_id": case["case_id"], "boundary_condition": case["boundary_condition"],
                    "crosshead_candidate": case["crosshead_candidate"], "column_candidate": case["column_candidate"],
                    "base_candidate": case["base_candidate"], "payload_reference_N": case["payload_reference_N"],
                    "load_line_eccentricity_x_mm": case["load_line_eccentricity_x_mm"],
                    "density_kg_m3": case["density_kg_m3"], "gravity_m_s2": case["gravity_m_s2"],
                    "crosshead_mass_kg": masses.get("crosshead", 0.0), "column_mass_kg": masses.get("column", 0.0),
                    "base_x_mass_kg": masses.get("base_x", 0.0), "base_y_mass_kg": masses.get("base_y", 0.0),
                    "member_total_mass_kg": case["member_total_mass_kg"], "member_self_weight_N": case["member_self_weight_N"],
                    "self_weight_fraction_of_payload_pct": case["self_weight_fraction_of_payload_pct"],
                    "member_mass_centre_x_mm": case["member_mass_centre_xyz_mm"][0],
                    "member_mass_centre_y_mm": case["member_mass_centre_xyz_mm"][1],
                    "member_mass_centre_z_mm": case["member_mass_centre_xyz_mm"][2],
                    "foot": foot, "foot_x_mm": pos[0], "foot_y_mm": pos[1], "foot_z_mm": pos[2],
                    "payload_only_Fx_N": pf[0], "payload_only_Fy_N": pf[1], "payload_only_Fz_N": pf[2],
                    "self_weight_increment_Fx_N": sf[0], "self_weight_increment_Fy_N": sf[1], "self_weight_increment_Fz_N": sf[2],
                    "combined_Fx_N": cf[0], "combined_Fy_N": cf[1], "combined_Fz_N": cf[2],
                    "payload_only_Mx_Nm": pm[0], "payload_only_My_Nm": pm[1], "payload_only_Mz_Nm": pm[2],
                    "self_weight_increment_Mx_Nm": sm[0], "self_weight_increment_My_Nm": sm[1], "self_weight_increment_Mz_Nm": sm[2],
                    "combined_Mx_Nm": cm[0], "combined_My_Nm": cm[1], "combined_Mz_Nm": cm[2],
                    "support_vertical_reaction_sum_N": case["support_vertical_reaction_sum_N"],
                    "vertical_equilibrium_error_N": case["vertical_equilibrium_error_N"],
                    "global_force_residual_max_N": case["global_force_residual_max_N"],
                    "global_moment_residual_max_Nm": case["global_moment_residual_max_Nm"],
                })
    summary = report["summary"]
    lines = [
        "# TR24×5 — écran du poids propre des membres du portique d'essai", "",
        "**Statut :** `MEMBER_SELF_WEIGHT_SCREEN_ONLY_NO_STRUCTURAL_RELEASE`  ",
        "**Base :** modèle 3D V2 avec déports rigides et profils RHS/SHS candidats ; charge verticale historique de 7 063,2 N (720 kg), non homologuée.", "",
        "## Méthode", "",
        "La masse de chaque profil est calculée avec l'aire nominale à coins vifs du modèle et une densité supposée de 7 850 kg/m³. Le poids propre est appliqué comme charge linéique uniforme sur chaque membre physique, transformée en charges nodales cohérentes à travers les déports rigides. Chaque cas est résolu une fois sans poids propre et une fois avec ; la différence isole son incrément par superposition linéaire.", "",
        f"Le balayage comprend {report['case_count']} états : 27 combinaisons de sections × 2 conditions idéalisées de support × 3 excentricités X.", "",
        "## Résultats de masse propre", "",
        f"- Masse théorique des seuls membres : {summary['member_mass_range_kg']['minimum']:.2f} à {summary['member_mass_range_kg']['maximum']:.2f} kg.",
        f"- Poids propre correspondant : {summary['member_self_weight_range_N']['minimum']:.1f} à {summary['member_self_weight_range_N']['maximum']:.1f} N.",
        f"- Part du cas de charge historique 720 kg : {summary['self_weight_fraction_of_payload_range_pct']['minimum']:.1f} à {summary['self_weight_fraction_of_payload_range_pct']['maximum']:.1f} %.",
        f"- Réaction verticale combinée minimale/maximale parmi les quatre appuis et tous les cas : {summary['combined_vertical_support_reaction_range_N']['minimum']/1000:.3f} à {summary['combined_vertical_support_reaction_range_N']['maximum']/1000:.3f} kN.",
        "", "## Par famille de membre", "",
        "| Famille | Masse minimale | Masse maximale |", "|---|---:|---:|",
    ]
    for role, values in summary["member_mass_by_role_range_kg"].items():
        lines.append(f"| {role} | {values['minimum_kg']:.2f} kg | {values['maximum_kg']:.2f} kg |")
    lines += [
        "", "## Validation numérique", "",
        f"- Équilibre vertical de tous les cas : {'OK' if summary['all_vertical_equilibria_pass'] else 'ÉCHEC'}.",
        f"- Équilibre global force/moment de tous les cas : {'OK' if summary['all_global_equilibria_pass'] else 'ÉCHEC'}.",
        "- Les vecteurs complets des quatre pieds, leur incrément dû au poids propre et les identifiants de cas sont conservés dans le CSV.",
        "", "## Limites", "",
        "La masse ne comprend que les membres rectilignes : aucune platine, oreille, gousset, soudure, boulon, ancre, capteur, câble, moteur, réducteur, vis, écrou, chariot, accessoire ou bâti d'instrumentation. La densité est une hypothèse, les profils sont des alternatives et aucune section n'est sélectionnée. Le cas de 720 kg est historique et ne constitue pas une capacité nominale.",
        "Le modèle reste linéaire et à poutres, avec joints rigides et deux idéalisations de support. Il ne modélise ni dalle, ni contact, ni perte de contact, ni ancrage. Les efforts d'extrémité issus de la charge répartie ne constituent pas un calcul de contrainte locale ou une récupération complète du moment maximal entre les extrémités.",
        "", "## Décision", "",
        "Cette étude quantifie l'effet du poids propre des profilés candidats dans le modèle V2 ; elle ne fournit pas la masse réelle du portique. La prochaine mise à jour devra intégrer les masses catalogue confirmées et peser la structure réelle, puis inventorier séparément l'entraînement, les composants mobiles, les capteurs, les câbles et les accessoires. Aucun calcul d'ancrage, perçage, fabrication ou chargement n'est autorisé par ce rapport.",
        "", "Générateur : `simulation/experiments/mechanical-design/screen_tr24x5_bench_self_weight_v1.py`", "CSV : `simulation/results/tr24x5_bench_self_weight_v1/tr24x5_bench_self_weight_support_cases_v1.csv`", "JSON : `simulation/results/tr24x5_bench_self_weight_v1/tr24x5_bench_self_weight_v1.json`", "",
    ]
    (OUT / "tr24x5_bench_self_weight_v1.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    report = build_report()
    write_outputs(report)
    print(json.dumps({"status": report["status"], "cases": report["case_count"], "summary": report["summary"]}, indent=2))


if __name__ == "__main__":
    main()
