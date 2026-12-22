#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Preliminary shaft bending/torsion and bearing-reaction screen for TR24x5 drive."""
from __future__ import annotations
import csv, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_shafts_bearings_v1"
OUT = ROOT / "simulation/results" / CASE
OUT.mkdir(parents=True, exist_ok=True)
SIZING = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
BEVEL = ROOT / "simulation/results/tr24x5_bevel_gear_stage_v1/tr24x5_bevel_gear_stage_v1.json"
GEOMETRY = ROOT / "cad/reports/robot/wheel_lift_drive_train_geometry_audit_v1.json"
E_PA = 210e9
YIELD_MPA_ASSUMED = 355.0
SHAFT_DIAMETERS_MM = (12, 14, 16, 18, 20, 22, 25)
CROSS_BEARING_SPANS_MM = (30, 40, 50, 60)
CROSS_GEAR_OVERHANGS_MM = (10, 15, 20)

def overhung_reactions(load_n: float, bearing_span_mm: float, overhang_mm: float) -> dict:
    if load_n < 0 or bearing_span_mm <= 0 or overhang_mm < 0:
        raise ValueError("load must be non-negative, span positive, overhang non-negative")
    return {
        "near_bearing_reaction_N": load_n * (bearing_span_mm + overhang_mm) / bearing_span_mm,
        "far_bearing_reaction_N": load_n * overhang_mm / bearing_span_mm,
        "maximum_bending_moment_Nm": load_n * overhang_mm / 1000.0,
    }

def circular_shaft_screen(diameter_mm: float, torque_nm: float, bending_nm: float,
                          axial_n: float, tip_load_n: float = 0.0,
                          bearing_span_mm: float = 0.0, overhang_mm: float = 0.0) -> dict:
    if diameter_mm <= 0 or torque_nm < 0 or bending_nm < 0:
        raise ValueError("invalid shaft dimensions or load")
    d = diameter_mm / 1000.0
    area = math.pi * d**2 / 4
    inertia = math.pi * d**4 / 64
    sigma_axial = axial_n / area / 1e6
    sigma_bending = 32 * bending_nm / (math.pi * d**3) / 1e6
    tau_torsion = 16 * torque_nm / (math.pi * d**3) / 1e6
    sigma_vm = math.sqrt((sigma_axial + sigma_bending)**2 + 3*tau_torsion**2)
    tip_deflection = None
    if tip_load_n and bearing_span_mm > 0:
        L = bearing_span_mm / 1000
        e = overhang_mm / 1000
        tip_deflection = tip_load_n * e**2 * (L+e) / (3*E_PA*inertia) * 1000
    return {
        "diameter_mm": diameter_mm,
        "axial_stress_MPa": sigma_axial,
        "bending_stress_MPa": sigma_bending,
        "torsional_shear_MPa": tau_torsion,
        "von_mises_nominal_MPa": sigma_vm,
        "yield_ratio_to_assumed_355MPa": YIELD_MPA_ASSUMED/sigma_vm if sigma_vm else None,
        "tip_deflection_mm_linear_elastic": tip_deflection,
    }

def build() -> dict:
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))
    bevel = json.loads(BEVEL.read_text(encoding="utf-8"))
    geom = json.loads(GEOMETRY.read_text(encoding="utf-8"))
    gear = bevel["illustrative_candidate_2p5mm_20teeth"]
    screw_torque = float(bevel["architecture"]["torque_basis_per_screw_Nm"])
    if not math.isclose(screw_torque, sizing["wedge_actuator"]["two_wedge_screw_torque_Nm"]/2, rel_tol=1e-4):
        raise ValueError("Bevel-stage torque does not reconcile with source screw-pair torque")
    Ft = float(gear["tangential_tooth_force_N"])
    Fr = float(gear["radial_force_N"])
    Fa = float(gear["axial_force_N"])
    transverse = math.hypot(Ft, Fr)
    screw_thrust = float(sizing["wedge_actuator"]["horizontal_force_per_wedge_N"])
    pair_torque = 2*screw_torque
    screw_bearing_span = 480.0
    screw_gear_overhang = 50.0
    cross_nominal = overhung_reactions(transverse, 40.0, 15.0)
    screw_nominal = overhung_reactions(transverse, screw_bearing_span, screw_gear_overhang)
    screw_axial_worst = screw_thrust + Fa
    cross_diameter_sweep = []
    for d in SHAFT_DIAMETERS_MM:
        row = circular_shaft_screen(d, screw_torque, cross_nominal["maximum_bending_moment_Nm"],
                                    Fa, transverse, 40.0, 15.0)
        row["torque_Nm"] = screw_torque
        row["bending_moment_Nm"] = cross_nominal["maximum_bending_moment_Nm"]
        cross_diameter_sweep.append(row)
    input_shaft_sweep = []
    for d in SHAFT_DIAMETERS_MM:
        row = circular_shaft_screen(d, pair_torque, 0.0, 0.0)
        row["torque_Nm"] = pair_torque
        input_shaft_sweep.append(row)
    cross_support_sweep = []
    for span in CROSS_BEARING_SPANS_MM:
        for overhang in CROSS_GEAR_OVERHANGS_MM:
            r = overhung_reactions(transverse, span, overhang)
            shaft = circular_shaft_screen(18.0, screw_torque, r["maximum_bending_moment_Nm"],
                                          Fa, transverse, span, overhang)
            cross_support_sweep.append({
                "bearing_span_mm": span, "gear_overhang_mm": overhang,
                **r, "near_bearing_radial_load_N": r["near_bearing_reaction_N"],
                "far_bearing_radial_load_N": r["far_bearing_reaction_N"],
                "18mm_shaft_von_mises_nominal_MPa": shaft["von_mises_nominal_MPa"],
                "18mm_tip_deflection_mm": shaft["tip_deflection_mm_linear_elastic"],
            })
    screw_shaft = circular_shaft_screen(18.5, screw_torque, screw_nominal["maximum_bending_moment_Nm"],
                                        screw_axial_worst, transverse, screw_bearing_span, screw_gear_overhang)
    screw_near_resultant = math.hypot(screw_nominal["near_bearing_reaction_N"], screw_axial_worst)
    cross_near_resultant = math.hypot(cross_nominal["near_bearing_reaction_N"], Fa)
    return {
      "study": CASE,
      "status": "PRELIMINARY_BEAM_AND_REACTION_SCREEN_NOT_BEARING_SELECTION_NOT_SHAFT_RELEASE",
      "load_basis": {
        "screw_torque_each_Nm": screw_torque, "pair_input_torque_Nm": pair_torque,
        "TR24x5_axial_thrust_each_screw_N": screw_thrust,
        "bevel_tangential_force_N": Ft, "bevel_radial_force_N": Fr,
        "bevel_axial_force_N": Fa, "transverse_resultant_per_mesh_N": transverse,
        "co_directional_axial_worst_case_screw_N": screw_axial_worst,
        "load_multipliers_sensitivity": [1.0, 1.5, 2.0]},
      "audited_geometry": {
        "screw_support_centres_mm": [-240.0, 240.0], "screw_bearing_span_mm": screw_bearing_span,
        "screw_bevel_gear_overhang_mm_assumed_from_CAD_envelopes": screw_gear_overhang,
        "cross_shaft_branch_length_mm": 220.0, "cross_shaft_total_span_mm": geom["cross_shaft"]["length_mm"],
        "cross_shaft_bearing_span_mm_not_defined_in_CAD": True,
        "cross_shaft_nominal_screen_span_mm": 40.0, "cross_shaft_nominal_screen_gear_overhang_mm": 15.0,
        "cross_shaft_scenarios": {"bearing_spans_mm": list(CROSS_BEARING_SPANS_MM),
                                  "gear_overhangs_mm": list(CROSS_GEAR_OVERHANGS_MM)},
        "screw_root_diameter_assumed_mm": sizing["screw"]["root_diameter_assumed_mm"]},
      "cross_shaft_nominal_40mm_span_15mm_overhang": {
        **cross_nominal, "near_bearing_radial_load_N": cross_nominal["near_bearing_reaction_N"],
        "far_bearing_radial_load_N": cross_nominal["far_bearing_reaction_N"],
        "locating_bearing_axial_load_N": Fa,
        "near_locating_bearing_combined_vector_load_N": cross_near_resultant,
        "shaft_diameter_sweep": cross_diameter_sweep},
      "screw_shaft_480mm_span_50mm_overhang": {
        **screw_nominal, "near_bearing_radial_load_N": screw_nominal["near_bearing_reaction_N"],
        "far_bearing_radial_load_N": screw_nominal["far_bearing_reaction_N"],
        "locating_bearing_axial_load_N": screw_axial_worst,
        "near_locating_bearing_combined_vector_load_N": screw_near_resultant,
        "shaft_root_diameter_assumed_mm": 18.5,
        "shaft_combined_stress_screen": screw_shaft,
        "bearing_architecture_concept": "drive-end bidirectional locating/thrust support; opposite end radial floating support",
        "axial_load_direction_note": "bevel axial force added to screw thrust in the worst co-directional case; actual orientation must be confirmed"},
      "cross_shaft_support_sensitivity": cross_support_sweep,
      "longitudinal_input_shaft": {
        "length_mm": geom["longitudinal_drive_shaft"]["length_mm"],
        "pair_transmitted_torque_Nm": pair_torque, "diameter_sweep_pure_torsion_only": input_shaft_sweep,
        "note": "No input-shaft gear mesh force or bearing stations are modelled; pure torsion only."},
      "bearing_design_guidance": [
        "At each screw, use a defined fixed/locating end capable of carrying bidirectional axial thrust; pair with an opposite radial floating support to accommodate thermal expansion.",
        "Do not assume a single deep-groove radial bearing can accept the screw thrust without checking its catalogue axial rating and combined-load method.",
        "For the cross shaft, one support must locate axial position and the other should avoid over-constraining thermal expansion; bevel orientation determines thrust direction.",
        "Use manufacturer factors for equivalent dynamic/static bearing load and life only after bearing type, series, lubrication, speed, duty cycle, fits and contamination are specified."],
      "limitations": [
        "Cross-shaft bearing span and bevel-gear overhang are not present in CAD; 40 mm and 15 mm are explicit sensitivity assumptions only.",
        "The 50 mm screw gear overhang is inferred from conceptual block/envelope centres, not a dimensioned shaft shoulder or gear mounting drawing.",
        "Beam model is prismatic and linear elastic; no stepped journals, keyways, splines, shoulders or gear hub compliance.",
        "No fatigue, stress concentration, critical speed, vibration, buckling, shaft alignment, bearing fits, preload, internal clearance or thermal growth.",
        "No bearing dynamic/static rating, equivalent-load factors, L10 life, oscillation/fretting or lubrication life calculation.",
        "No gear contact or ISO/AGMA verification; tooth forces are taken from the previous simplified bevel screen.",
        "TR24x5 screw thrust, thread/wedge friction, vehicle mass, load split and 3.423 N m screw torque remain provisional assumptions.",
        "355 MPa is a carried-over S355 assumption used only to contextualize nominal stress; no material or allowable is selected.",
        "No actual lifting capacity, manufacturing or procurement approval is established."
      ]}

def write_outputs(data: dict) -> None:
    (OUT/f"{CASE}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    for key, rows in (("cross_shaft_support_sensitivity", data["cross_shaft_support_sensitivity"]),
                      ("cross_shaft_diameter_sweep", data["cross_shaft_nominal_40mm_span_15mm_overhang"]["shaft_diameter_sweep"]),
                      ("input_shaft_torsion_sweep", data["longitudinal_input_shaft"]["diameter_sweep_pure_torsion_only"])):
        with (OUT/f"{key}.csv").open("w", newline="", encoding="utf-8") as f:
            writer=csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)

def main() -> None:
    data=build(); write_outputs(data)
    c=data["cross_shaft_nominal_40mm_span_15mm_overhang"]
    s=data["screw_shaft_480mm_span_50mm_overhang"]
    print(json.dumps({
      "cross_near_radial_N":round(c["near_bearing_radial_load_N"],2),
      "cross_far_radial_N":round(c["far_bearing_radial_load_N"],2),
      "cross_bending_moment_Nm":round(c["maximum_bending_moment_Nm"],3),
      "cross_18mm_von_mises_MPa":round(c["shaft_diameter_sweep"][3]["von_mises_nominal_MPa"],3),
      "screw_near_radial_N":round(s["near_bearing_radial_load_N"],2),
      "screw_far_radial_N":round(s["far_bearing_radial_load_N"],2),
      "screw_axial_worst_N":round(s["locating_bearing_axial_load_N"],2),
      "screw_root_18p5_von_mises_MPa":round(s["shaft_combined_stress_screen"]["von_mises_nominal_MPa"],3),
      "screw_tip_deflection_mm":round(s["shaft_combined_stress_screen"]["tip_deflection_mm_linear_elastic"],5),
      "result":"screen complete; no bearing selected"}, indent=2))

if __name__ == "__main__":
    main()
