#!/usr/bin/env python3
"""Screen transverse bending demand in the inboard Mecanum standoff envelopes.

This is an idealized cantilever-beam sensitivity, not a structural qualification.
It joins phase-resolved cartridge reactions to the current V3 standoff geometry.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
LOAD_PATH = ROOT / "simulation/results/compact_v2_mecanum_physical_load_path_v1.json"
PIN_LOAD = ROOT / "simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_standoff_bending_demand_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_standoff_bending_demand_v1.csv"
E_MPA = 200_000.0  # illustrative only; not a selected material


def _finite(value: Any, name: str) -> float:
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


def section_inertia(outer_diameter_mm: float, bore_diameter_mm: float) -> float:
    if not 0 < bore_diameter_mm < outer_diameter_mm:
        raise ValueError("annular section requires 0 < bore < outer diameter")
    return math.pi / 64.0 * (outer_diameter_mm**4 - bore_diameter_mm**4)


def beam_screen(force_n: float, length_mm: float, root_od_mm: float,
                tip_od_mm: float, bore_mm: float, modulus_mpa: float = E_MPA,
                segments: int = 400) -> dict[str, float]:
    """Cantilever with transverse tip force and linearly tapered OD.

    Euler-Bernoulli unit-load integration estimates tip deflection. Peak nominal
    bending stress is searched along the taper. No stress concentration is added.
    """
    vals = (force_n, length_mm, root_od_mm, tip_od_mm, bore_mm, modulus_mpa)
    if any(not math.isfinite(float(v)) for v in vals) or force_n < 0 or length_mm <= 0 or modulus_mpa <= 0:
        raise ValueError("invalid beam inputs")
    if min(root_od_mm, tip_od_mm) <= bore_mm:
        raise ValueError("bore must be smaller than both outer diameters")
    peak = 0.0
    peak_x = 0.0
    integral = 0.0
    dx = length_mm / segments
    for i in range(segments + 1):
        x = i * dx
        od = root_od_mm + (tip_od_mm - root_od_mm) * x / length_mm
        inertia = section_inertia(od, bore_mm)
        moment = force_n * (length_mm - x)
        stress = moment * (od / 2.0) / inertia
        if stress > peak:
            peak, peak_x = stress, x
        integrand = (length_mm - x) ** 2 / (modulus_mpa * inertia)
        weight = 0.5 if i in (0, segments) else 1.0
        integral += weight * integrand * dx
    return {
        "maximum_nominal_bending_stress_mpa": peak,
        "peak_stress_station_from_plate_mm": peak_x,
        "tip_deflection_mm": force_n * integral,
        "root_section_second_moment_mm4": section_inertia(root_od_mm, bore_mm),
    }


def build_report(load_path: dict[str, Any], pin_load: dict[str, Any], pin_details: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if load_path.get("audit") != "compact_v2_mecanum_physical_load_path_v1":
        raise ValueError("unexpected physical load-path report")
    if pin_load.get("audit") != "compact_v2_mecanum_phase_aware_roller_pin_load_v1":
        raise ValueError("unexpected phase-aware pin-load report")
    scene_a = load_path.get("source_scene_sha256_before")
    scene_b = pin_load.get("source_revisions", {}).get("source_scene_sha256")
    if not scene_a or scene_a != scene_b or scene_a != load_path.get("source_scene_sha256_after"):
        raise ValueError("source-scene SHA mismatch between load reports")

    g = load_path["inboard_standoff_geometry"]
    pin_g = load_path["roller_pin_and_support_geometry"]
    length = _finite(g["axial_length_mm"], "standoff length")
    root_od = _finite(g["outer_diameter_at_sideplate_mm"], "root OD")
    tip_od = _finite(g["outer_diameter_at_cartridge_mm"], "tip OD")
    bore = _finite(g["through_bore_diameter_mm"], "bore")
    if not math.isclose(bore, _finite(pin_g["roller_bore_diameter_mm"], "roller bore"), abs_tol=1e-6):
        raise ValueError("standoff bore does not match current pin/cartridge bore")
    if int(load_path["object_inventory"]["standoff"]) != 144:
        raise ValueError("expected 144 standoff positions")

    details = []
    for row in pin_details:
        reaction = _finite(row["reaction_per_inboard_cartridge_n"], "cartridge reaction")
        result = beam_screen(reaction, length, root_od, tip_od, bore)
        details.append({
            "handedness": row["handedness"], "load_case": row["load_case"],
            "wheel_phase_deg": float(row["wheel_phase_deg"]),
            "roller_index": int(row["roller_index"]),
            "active_roller_count": int(row["active_roller_count"]),
            "dynamic_load_factor": float(row["dynamic_load_factor"]),
            "cartridge_reaction_n": reaction,
            **result,
        })
    if not details:
        raise ValueError("phase-aware report contains no detail rows")

    factors = {}
    for factor in (1.0, 1.5, 2.0):
        rows = [r for r in details if r["dynamic_load_factor"] == factor]
        worst = max(rows, key=lambda r: r["maximum_nominal_bending_stress_mpa"])
        factors[str(factor)] = {
            "case_count": len(rows),
            "maximum_cartridge_reaction_n": max(r["cartridge_reaction_n"] for r in rows),
            "maximum_nominal_bending_stress_mpa": worst["maximum_nominal_bending_stress_mpa"],
            "worst_case": {k: worst[k] for k in ("handedness", "load_case", "wheel_phase_deg", "roller_index")},
            "maximum_tip_deflection_mm": max(r["tip_deflection_mm"] for r in rows),
        }

    report = {
        "audit": "compact_v2_mecanum_standoff_bending_demand_v1",
        "status": "IDEALIZED_STANDOFF_CANTILEVER_DEMAND_SCREEN_NOT_STRUCTURAL_VALIDATION",
        "source_scene_sha256": scene_a,
        "source_reports": [str(LOAD_PATH.relative_to(ROOT)), str(PIN_LOAD.relative_to(ROOT))],
        "source_contact_case_count": pin_load["contact_screen"]["scenario_count"],
        "geometry": {
            "standoff_count": 144, "standoff_axial_length_mm": length,
            "root_outer_diameter_at_sideplate_mm": root_od,
            "tip_outer_diameter_at_cartridge_mm": tip_od,
            "constant_bore_diameter_mm": bore,
            "measured_clipped_end_minimum_radial_wall_mm": _finite(g["minimum_radial_wall_at_clipped_end_mm"], "clipped wall"),
            "ideal_root_annular_wall_mm": (root_od - bore) / 2.0,
            "elastic_modulus_mpa_assumption": E_MPA,
            "model": "fixed-at-sideplate cantilever, transverse cartridge reaction at free end, linearly tapered circular annulus, Euler-Bernoulli beam",
        },
        "dynamic_factor_sensitivity": factors,
        "limitations": [
            "Wheel reactions are provisional synthetic assumptions, not measured loads.",
            "The contact model is rigid and static; the one-active-roller cases dominate its sampled phases.",
            "The standoff is treated as an ideal circular annular beam; the oblique clipped end has a measured local minimum radial wall and is not represented in section stiffness.",
            "The plate attachment is assumed perfectly fixed; no weld, bolt, contact, plate flexibility or load sharing is modeled.",
            "No stress concentration, buckling, fatigue, nonlinear contact, material allowable, FEA or physical test is included.",
            "The 200 GPa modulus is illustrative, not a selected material property.",
        ],
        "authorizations": {"bearing_selected": False, "material_selected": False, "carrier_load_path_validated": False, "structural_release": False, "manufacturing_release": False, "loaded_operation": False},
        "detail_rows": len(details),
    }
    return report, details


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    load_path = json.loads((args.root / LOAD_PATH.relative_to(ROOT)).read_text())
    pin_load = json.loads((args.root / PIN_LOAD.relative_to(ROOT)).read_text())
    with (args.root / Path("simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.csv")).open(newline="", encoding="utf-8") as f:
        pin_details = list(csv.DictReader(f))
    report, details = build_report(load_path, pin_load, pin_details)
    out_json = args.root / OUT_JSON.relative_to(ROOT)
    out_csv = args.root / OUT_CSV.relative_to(ROOT)
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(details[0]), lineterminator="\n")
        writer.writeheader(); writer.writerows(details)
    print(json.dumps({"status": report["status"], "dynamic_factor_sensitivity": report["dynamic_factor_sensitivity"], "outputs": [str(out_json), str(out_csv)]}, indent=2))

if __name__ == "__main__":
    main()
