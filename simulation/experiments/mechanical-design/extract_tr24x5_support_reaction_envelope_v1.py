#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract simultaneous four-foot reactions from the existing 3D frame sweep.

This is a bookkeeping/extraction layer over the existing beam-frame screen.
It does not add loads, infer anchor capacity, or authorize fabrication/testing.
"""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_bench_space_frame_v1/space_frame_case_sweep_v1.csv"
OFFSET_SOURCE = ROOT / "simulation/results/tr24x5_bench_space_frame_v1/out_of_plane_offset_sensitivity_v1.csv"
OUT = ROOT / "simulation/results/tr24x5_support_reaction_envelope_v1"
FORCE_TOL_N = 1e-6
FOOT_POSITIONS = {
    "FRONT_LEFT": [-470.0, -270.0, 35.0],
    "FRONT_RIGHT": [470.0, -270.0, 35.0],
    "REAR_RIGHT": [470.0, 270.0, 35.0],
    "REAR_LEFT": [-470.0, 270.0, 35.0],
}
FORCE_COMPONENTS = ("Fx_N", "Fy_N", "Fz_N")
MOMENT_COMPONENTS = ("Mx_Nm", "My_Nm", "Mz_Nm")


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def finite(row: dict[str, str], key: str) -> float:
    value = float(row[key])
    if not math.isfinite(value):
        raise ValueError(f"Non-finite source value: {key}={row[key]!r}")
    return value


def case_id(row: dict[str, str]) -> str:
    return "|".join((
        row["base_condition"], row["crosshead_candidate"], row["column_candidate"],
        row["base_candidate"], f"ex{float(row['eccentricity_x_mm']):+.0f}",
    ))


def build_main_cases() -> list[dict[str, Any]]:
    rows = read_rows(SOURCE)
    service_rows = [r for r in rows if math.isclose(finite(r, "load_multiplier_sensitivity"), 1.0, abs_tol=1e-12)]
    cases: list[dict[str, Any]] = []
    for row in service_rows:
        force = finite(row, "force_N")
        supports = {}
        vertical_sum = 0.0
        for foot in FOOT_POSITIONS:
            force_vector = {key: finite(row, f"{foot}_{key}") for key in FORCE_COMPONENTS}
            moment_vector = {key: finite(row, f"{foot}_{key}") for key in MOMENT_COMPONENTS}
            vertical_sum += force_vector["Fz_N"]
            f_resultant = math.sqrt(sum(v * v for v in force_vector.values()))
            m_resultant = math.sqrt(sum(v * v for v in moment_vector.values()))
            supports[foot.lower()] = {
                "position_xyz_mm": FOOT_POSITIONS[foot],
                "reaction_force_global_N": force_vector,
                "reaction_moment_global_Nm": moment_vector,
                "reaction_force_resultant_N": f_resultant,
                "reaction_moment_resultant_Nm": m_resultant,
            }
        equilibrium_error = vertical_sum - force
        if abs(equilibrium_error) > FORCE_TOL_N:
            raise RuntimeError(f"Vertical reaction equilibrium failed for {case_id(row)}: {equilibrium_error} N")
        cases.append({
            "case_id": case_id(row),
            "boundary_condition": row["base_condition"],
            "applied_vertical_payload_N": force,
            "load_multiplier_sensitivity": finite(row, "load_multiplier_sensitivity"),
            "load_line_eccentricity_x_mm": finite(row, "eccentricity_x_mm"),
            "load_line_eccentricity_y_mm": 0.0,
            "crosshead_candidate": row["crosshead_candidate"],
            "column_candidate": row["column_candidate"],
            "base_candidate": row["base_candidate"],
            "supports": supports,
            "sum_of_four_vertical_reactions_N": vertical_sum,
            "vertical_equilibrium_error_N": equilibrium_error,
        })
    if len(cases) != 162:
        raise RuntimeError(f"Expected 162 service cases from the source sweep, found {len(cases)}")
    return cases


def build_component_extrema(cases: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for boundary in ("pinned", "fixed"):
        result[boundary] = {}
        for foot in FOOT_POSITIONS:
            result[boundary][foot.lower()] = {}
            subset = [c for c in cases if c["boundary_condition"] == boundary]
            for component in (*FORCE_COMPONENTS, *MOMENT_COMPONENTS):
                metric = "reaction_force_global_N" if component in FORCE_COMPONENTS else "reaction_moment_global_Nm"
                values = [(c["supports"][foot.lower()][metric][component], c) for c in subset]
                low_value, low_case = min(values, key=lambda item: item[0])
                high_value, high_case = max(values, key=lambda item: item[0])
                result[boundary][foot.lower()][component] = {
                    "minimum": {"value": low_value, "case_id": low_case["case_id"]},
                    "maximum": {"value": high_value, "case_id": high_case["case_id"]},
                }
            f_peak, f_case = max(
                ((c["supports"][foot.lower()]["reaction_force_resultant_N"], c) for c in subset),
                key=lambda item: item[0],
            )
            m_peak, m_case = max(
                ((c["supports"][foot.lower()]["reaction_moment_resultant_Nm"], c) for c in subset),
                key=lambda item: item[0],
            )
            result[boundary][foot.lower()]["resultant_peaks"] = {
                "force": {"value_N": f_peak, "case_id": f_case["case_id"]},
                "moment": {"value_Nm": m_peak, "case_id": m_case["case_id"]},
            }
    return result


def build_offset_sensitivity() -> dict[str, Any]:
    rows = read_rows(OFFSET_SOURCE)
    if len(rows) != 18:
        raise RuntimeError(f"Expected 18 separate out-of-plane sensitivity cases, found {len(rows)}")
    result: dict[str, Any] = {"source_case_count": len(rows), "by_boundary_condition": {}}
    for boundary in ("pinned", "fixed"):
        result["by_boundary_condition"][boundary] = {}
        subset = [r for r in rows if r["base_condition"] == boundary]
        for foot in (name.lower() for name in FOOT_POSITIONS):
            key = f"{foot}_Fz_N"
            low = min(subset, key=lambda r: finite(r, key))
            high = max(subset, key=lambda r: finite(r, key))
            result["by_boundary_condition"][boundary][foot] = {
                "minimum": {
                    "value_N": finite(low, key),
                    "eccentricity_x_mm": finite(low, "eccentricity_x_mm"),
                    "eccentricity_y_sensitivity_mm": finite(low, "out_of_plane_eccentricity_y_sensitivity_mm"),
                },
                "maximum": {
                    "value_N": finite(high, key),
                    "eccentricity_x_mm": finite(high, "eccentricity_x_mm"),
                    "eccentricity_y_sensitivity_mm": finite(high, "out_of_plane_eccentricity_y_sensitivity_mm"),
                },
            }
    return result


def build_report() -> dict[str, Any]:
    cases = build_main_cases()
    offsets = build_offset_sensitivity()
    by_boundary = {name: sum(c["boundary_condition"] == name for c in cases) for name in ("pinned", "fixed")}
    return {
        "case": "tr24x5_support_reaction_envelope_v1",
        "status": "SIMULTANEOUS_SUPPORT_REACTION_EXTRACTION_ONLY_NO_ANCHOR_DESIGN",
        "date": "2026-12-23",
        "units": {"force": "N", "moment": "N.m", "position": "mm"},
        "source": {
            "main_sweep": str(SOURCE.relative_to(ROOT)),
            "out_of_plane_sensitivity": str(OFFSET_SOURCE.relative_to(ROOT)),
            "main_sweep_filter": "load_multiplier_sensitivity == 1.0 only; 1.5 and 2.0 rows excluded from this service-reference envelope",
        },
        "load_basis": {
            "vertical_payload_reference_N": 7063.2,
            "historical_payload_mass_case_kg": 720.0,
            "main_sweep_load_line_eccentricity_x_mm": [-120.0, 0.0, 120.0],
            "main_sweep_load_line_eccentricity_y_mm": 0.0,
            "fixture_tare_and_self_weight_included": False,
            "dynamic_start_stop_emergency_stop_or_stall_loads_included": False,
        },
        "model_boundary_conditions": {
            "pinned": "All four support translations fixed; rotations free. Reactions contain force components but no idealized support moment.",
            "fixed": "All six DOF restrained at each support point. The resulting moments are idealized rotational-restraint reactions, not anchor-group forces.",
        },
        "scope": {
            "source_main_case_count": len(cases),
            "cases_by_boundary_condition": by_boundary,
            "supports_per_case": 4,
            "support_case_rows": len(cases) * 4,
            "all_four_support_reactions_preserved_per_case": True,
            "reaction_force_sign_convention": "Positive Fz is the upward restraint reaction on the frame.",
            "vertical_equilibrium_tolerance_N": FORCE_TOL_N,
            "all_cases_vertical_equilibrium_pass": all(abs(c["vertical_equilibrium_error_N"]) <= FORCE_TOL_N for c in cases),
            "minimum_vertical_support_reaction_in_main_screen_N": min(s["reaction_force_global_N"]["Fz_N"] for c in cases for s in c["supports"].values()),
            "maximum_vertical_support_reaction_in_main_screen_N": max(s["reaction_force_global_N"]["Fz_N"] for c in cases for s in c["supports"].values()),
            "all_main_screen_vertical_reactions_nonnegative": all(s["reaction_force_global_N"]["Fz_N"] >= -FORCE_TOL_N for c in cases for s in c["supports"].values()),
        },
        "simultaneous_cases": cases,
        "component_extrema_by_support_and_boundary_condition": build_component_extrema(cases),
        "out_of_plane_offset_sensitivity_separate": {
            **offsets,
            "status": "ILLUSTRATIVE_REFERENCE_SECTION_ONLY_NOT_PART_OF_MAIN_SWEEP",
            "load_line_eccentricity_y_sensitivity_mm": [-50.0, 0.0, 50.0],
            "method": "Equivalent nodal couple in the beam model; no physical actuator bracket, seat or eccentric load-introduction hardware model.",
        },
        "limitations": [
            "Beam-frame screen only; rigid beam intersections and idealized support boundary conditions.",
            "No self-weight, fixture tare, moving assembly weight, drive reactions, friction, start/stop dynamics, emergency stop, jam/stall, maintenance, handling or proof-test actions.",
            "No slab, concrete, reinforcement, anchor, plate, weld, bolt, contact, shim or support-pad model.",
            "Section combinations are comparison candidates, not selected or measured profiles.",
            "Component minima/maxima are independent extrema; their vectors must not be assembled into a fictitious simultaneous load case. Use simultaneous_cases for coherent four-foot states.",
            "The fixed-support moments are boundary-condition reactions, not direct design actions for an anchor group.",
            "Non-negative vertical reactions in this limited set do not prove that a real foot remains in contact or that uplift cannot occur in omitted cases.",
        ],
        "decision": {
            "selected_base_section": None,
            "anchor_group_actions_approved": False,
            "anchor_or_plate_design_authorized": False,
            "drilling_fabrication_or_loading_authorized": False,
            "next_gate": "Establish actual mass distribution, approved load scenarios and simultaneous load histories, then replace idealized foot restraints with reviewed plate/contact/anchor models using surveyed slab data.",
        },
    }


def write_outputs(report: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_support_reaction_envelope_v1.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = ["case_id", "boundary_condition", "applied_vertical_payload_N", "load_line_eccentricity_x_mm", "crosshead_candidate", "column_candidate", "base_candidate", "foot", "x_mm", "y_mm", "z_mm", *FORCE_COMPONENTS, *MOMENT_COMPONENTS, "reaction_force_resultant_N", "reaction_moment_resultant_Nm", "sum_of_four_vertical_reactions_N", "vertical_equilibrium_error_N"]
    with (OUT / "tr24x5_support_reaction_simultaneous_cases_v1.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for case in report["simultaneous_cases"]:
            for foot, support in case["supports"].items():
                xyz = support["position_xyz_mm"]
                writer.writerow({
                    "case_id": case["case_id"], "boundary_condition": case["boundary_condition"],
                    "applied_vertical_payload_N": case["applied_vertical_payload_N"],
                    "load_line_eccentricity_x_mm": case["load_line_eccentricity_x_mm"],
                    "crosshead_candidate": case["crosshead_candidate"], "column_candidate": case["column_candidate"],
                    "base_candidate": case["base_candidate"], "foot": foot,
                    "x_mm": xyz[0], "y_mm": xyz[1], "z_mm": xyz[2],
                    **support["reaction_force_global_N"], **support["reaction_moment_global_Nm"],
                    "reaction_force_resultant_N": support["reaction_force_resultant_N"],
                    "reaction_moment_resultant_Nm": support["reaction_moment_resultant_Nm"],
                    "sum_of_four_vertical_reactions_N": case["sum_of_four_vertical_reactions_N"],
                    "vertical_equilibrium_error_N": case["vertical_equilibrium_error_N"],
                })
    lines = [
        "# TR24×5 — enveloppe des réactions aux quatre pieds", "",
        "**Statut :** `SIMULTANEOUS_SUPPORT_REACTION_EXTRACTION_ONLY_NO_ANCHOR_DESIGN`  ",
        "**Charge de référence :** 7 063,2 N (cas historique de 720 kg) ; hors poids propre et tare.", "",
        "## Méthode", "",
        f"L'extraction conserve {report['scope']['source_main_case_count']} états simultanés du balayage principal, soit {report['scope']['support_case_rows']} lignes pied/état. Les états 1,5× et 2,0× du balayage ont été exclus de cette enveloppe de référence ; ils restent des sensibilités, pas des coefficients de calcul. Les deux conditions d'appui sont séparées.",
        "Chaque état conserve les quatre réactions ensemble. Les extrema composante par composante sont fournis avec leur identifiant d'état ; ils ne doivent pas être recombinés en un vecteur artificiel.", "",
        "## Enveloppe verticale par pied", "",
        "| Condition d'appui | Pied | Réaction verticale min. | Réaction verticale max. | Résultante de force max. | Moment résultant max. |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for bc in ("pinned", "fixed"):
        for foot, values in report["component_extrema_by_support_and_boundary_condition"][bc].items():
            fz = values["Fz_N"]
            peak = values["resultant_peaks"]
            lines.append(f"| {bc} | {foot} | {fz['minimum']['value']/1000:.3f} kN | {fz['maximum']['value']/1000:.3f} kN | {peak['force']['value_N']/1000:.3f} kN | {peak['moment']['value_Nm']:.1f} N·m |")
    lines += [
        "", "## Sensibilité séparée à l'excentricité transversale", "",
        "Le fichier de sensibilité existant utilise une section de référence unique et un couple nodal équivalent pour ±50 mm en Y. Il ne représente pas un support physique d'actionneur. Ces valeurs ne sont pas fusionnées à l'enveloppe principale.", "",
        "| Condition | Réaction verticale min. parmi les pieds | Réaction verticale max. parmi les pieds |", "|---|---:|---:|",
    ]
    for bc in ("pinned", "fixed"):
        vals = report["out_of_plane_offset_sensitivity_separate"]["by_boundary_condition"][bc]
        lows = [v["minimum"]["value_N"] for v in vals.values()]
        highs = [v["maximum"]["value_N"] for v in vals.values()]
        lines.append(f"| {bc} | {min(lows)/1000:.3f} kN | {max(highs)/1000:.3f} kN |")
    lines += [
        "", "## Interprétation et limites", "",
        "- `pinned` : translations bloquées aux quatre points, rotations libres ; les moments de réaction sont nuls par construction.",
        "- `fixed` : six degrés de liberté bloqués à chaque point ; les moments calculés sont des réactions de maintien rotationnel idéalisé, pas des efforts directement applicables à un groupe d'ancrages.",
        "- Aucun poids propre, masse mobile, tare, effort de transmission, frottement, arrêt d'urgence, blocage ou cas d'épreuve n'est inclus.",
        "- Aucune platine, soudure, boulon, cale, contact au sol, dalle ou ancre n'est modélisé.",
        "- Les profils sont des variantes candidates non sélectionnées. Les réactions ne sont donc pas une base d'achat ou de fabrication.",
        "- L'absence de réaction verticale négative dans ces cas limités ne prouve pas l'absence de décollement dans le système réel.",
        "", "## Décision", "",
        "Cette extraction améliore la traçabilité des efforts transmis au niveau des quatre points de support. Elle ne dimensionne pas les pieds ou les ancrages et n'autorise ni perçage, ni fabrication, ni mise en charge. Il faut d'abord établir les masses réelles, les scénarios approuvés et leurs simultanéités, puis remplacer les appuis idéalisés par un modèle revu de platine/contact/ancrage sur dalle relevée.",
        "", "Générateur : `simulation/experiments/mechanical-design/extract_tr24x5_support_reaction_envelope_v1.py`", "CSV simultané : `tr24x5_support_reaction_simultaneous_cases_v1.csv`", "JSON : `tr24x5_support_reaction_envelope_v1.json`", "",
    ]
    (OUT / "tr24x5_support_reaction_envelope_v1.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    report = build_report()
    write_outputs(report)
    print(json.dumps({
        "status": report["status"],
        "simultaneous_cases": report["scope"]["source_main_case_count"],
        "support_case_rows": report["scope"]["support_case_rows"],
        "cases_by_boundary_condition": report["scope"]["cases_by_boundary_condition"],
        "vertical_equilibrium_pass": report["scope"]["all_cases_vertical_equilibrium_pass"],
        "offset_sensitivity_cases_separate": report["out_of_plane_offset_sensitivity_separate"]["source_case_count"],
    }, indent=2))


if __name__ == "__main__":
    main()
