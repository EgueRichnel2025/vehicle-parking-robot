#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Preliminary straight-bevel 1:1 stage geometry and tooth-load screen.

Transparent Lewis-form-factor bending screen for an illustrative 20/20 pair.
Not an ISO/AGMA rating or a gear release.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_bevel_gear_stage_v1"
OUT = ROOT / "simulation/results" / CASE
OUT.mkdir(parents=True, exist_ok=True)
TORQUE_PER_SCREW_NM = 3.423
TORQUE_MULTIPLIERS = (1.0, 1.5, 2.0)
PRESSURE_ANGLE_DEG = 20.0
GEAR_RATIO = 1.0
CANDIDATES = ((1.5,16),(2.0,16),(2.0,20),(2.5,20),(2.5,24),(3.0,20),(3.0,24),(3.0,30),(4.0,20),(4.0,24))

def bevel_pair(module_mm: float, teeth: int, torque_nm: float, face_width_mm: float | None = None) -> dict:
    if module_mm <= 0 or teeth < 12 or torque_nm < 0:
        raise ValueError("module must be positive, teeth >= 12, torque non-negative")
    pitch_diameter = module_mm * teeth
    cone_distance = math.hypot(pitch_diameter/2, pitch_diameter/2)
    max_face = cone_distance/3
    face = min(4*module_mm, max_face) if face_width_mm is None else face_width_mm
    if face <= 0 or face > max_face + 1e-9:
        raise ValueError("face width must be positive and no greater than cone distance / 3")
    pitch_radius_m = pitch_diameter/2000
    ft = torque_nm/pitch_radius_m
    phi = math.radians(PRESSURE_ANGLE_DEG)
    fr = ft*math.tan(phi)*math.cos(math.pi/4)
    fa = ft*math.tan(phi)*math.sin(math.pi/4)
    resultant = math.sqrt(ft*ft+fr*fr+fa*fa)
    y = 0.154-0.912/teeth
    sigma = ft/(face*module_mm*y)
    return {"module_mm":module_mm,"teeth_pinion":teeth,"teeth_gear":teeth,"ratio":1.0,
        "pitch_diameter_pinion_mm":pitch_diameter,"pitch_diameter_gear_mm":pitch_diameter,
        "pitch_cone_angle_each_deg":45.0,"cone_distance_mm":cone_distance,"face_width_mm":face,
        "face_width_limit_mm_cone_distance_over_3":max_face,"torque_Nm":torque_nm,
        "tangential_tooth_force_N":ft,"radial_force_N":fr,"axial_force_N":fa,
        "resultant_tooth_force_N":resultant,"lewis_form_factor_assumed":y,
        "lewis_nominal_root_bending_stress_MPa":sigma,
        "root_bending_model":"Lewis simplified straight-bevel approximation; no dynamic, overload, rim, fillet or load-distribution factors"}

def build() -> dict:
    rows=[]
    for module,teeth in CANDIDATES:
        b=bevel_pair(module,teeth,TORQUE_PER_SCREW_NM)
        cases={f"{k:g}x":bevel_pair(module,teeth,TORQUE_PER_SCREW_NM*k) for k in TORQUE_MULTIPLIERS}
        rows.append({"module_mm":module,"teeth":teeth,"pitch_diameter_mm":b["pitch_diameter_pinion_mm"],
          "cone_distance_mm":b["cone_distance_mm"],"face_width_mm":b["face_width_mm"],
          "Ft_N":b["tangential_tooth_force_N"],"Fr_N":b["radial_force_N"],"Fa_N":b["axial_force_N"],
          "resultant_N":b["resultant_tooth_force_N"],"Lewis_stress_MPa_nominal":b["lewis_nominal_root_bending_stress_MPa"],
          "Lewis_stress_MPa_1p5x":cases["1.5x"]["lewis_nominal_root_bending_stress_MPa"],
          "Lewis_stress_MPa_2x":cases["2x"]["lewis_nominal_root_bending_stress_MPa"]})
    p=bevel_pair(2.5,20,TORQUE_PER_SCREW_NM)
    backlash=[]
    for b in (0.05,0.10,0.20,0.30):
        angle=b/(p["pitch_diameter_pinion_mm"]/2)
        backlash.append({"circumferential_backlash_mm":b,"angular_backlash_deg":math.degrees(angle),
          "equivalent_screw_linear_phase_mm":5.0*angle/(2*math.pi)})
    return {"study":CASE,"status":"PRELIMINARY_GEOMETRY_AND_LEWIS_LOAD_SCREEN_NOT_ISO_AGMA_RATING_NOT_COMPONENT_SELECTION",
      "architecture":{"stage_count":2,"stage_type":"straight bevel","axes_angle_deg":90,"ratio_each_stage":1.0,
        "paired_equal_teeth":True,"torque_basis_per_screw_Nm":TORQUE_PER_SCREW_NM,
        "torque_basis_source":"previous analytical worst-arm estimate; unverified design scenario",
        "load_multipliers":list(TORQUE_MULTIPLIERS),"pressure_angle_deg_assumed":PRESSURE_ANGLE_DEG},
      "illustrative_candidate_2p5mm_20teeth":p,"candidate_sweep":rows,"backlash_sensitivity":backlash,
      "bearing_load_note":"Gear mesh force components act on the gear shafts; bearing reactions require bearing span, gear overhang, shaft shoulders and support arrangement. Resultant tooth force is not a bearing reaction without that geometry.",
      "limitations":["No ISO 10300 or AGMA 2003 rating; Lewis equation is only a first-pass tooth-root bending screen.",
        "No contact pitting, scuffing, micropitting, wear, lubrication, efficiency or thermal rating.",
        "No dynamic factor, application factor, reliability factor, life cycles, material grade, heat treatment or allowable stress.",
        "No tooth crowning, profile shift, spiral angle, manufacturing accuracy, mounting distance, backlash tolerance or contact pattern.",
        "No bearing reaction/life calculation; gear mesh forces are not the same as bearing loads.",
        "The 3.423 N m per-screw torque is a provisional analytical scenario, not a measured or confirmed load.",
        "The 1:1 straight-bevel geometry is an architectural assumption; centre gearbox and motor input remain unresolved.",
        "No FEA, prototype test, supplier verification or fabrication release is established."]}

def main():
    data=build()
    (OUT/f"{CASE}.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    with (OUT/f"{CASE}.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(data["candidate_sweep"][0]));w.writeheader();w.writerows(data["candidate_sweep"])
    c=data["illustrative_candidate_2p5mm_20teeth"]
    print(json.dumps({"candidate":"m2.5 z20/z20","pitch_diameter_mm":c["pitch_diameter_pinion_mm"],
      "cone_distance_mm":round(c["cone_distance_mm"],3),"face_width_mm":round(c["face_width_mm"],3),
      "Ft_N":round(c["tangential_tooth_force_N"],2),"Fr_N":round(c["radial_force_N"],2),
      "Fa_N":round(c["axial_force_N"],2),"Lewis_stress_MPa":round(c["lewis_nominal_root_bending_stress_MPa"],2),
      "Lewis_stress_1p5x_MPa":round(c["lewis_nominal_root_bending_stress_MPa"]*1.5,2),
      "result":"screen complete; no gear selected"},indent=2))
if __name__=="__main__": main()
