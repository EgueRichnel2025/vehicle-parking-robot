#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare preliminary radial support architectures for one TR24x5 lift screw."""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "simulation/results/tr24x5_screw_support_architectures_v1"
OUT.mkdir(parents=True, exist_ok=True)
SOURCE_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v2.py"
spec = importlib.util.spec_from_file_location("bearing_screen_v2", SOURCE_SCRIPT)
source = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(source)

E_PA = source.E_STEEL_PA
RHO = source.RHO_STEEL
G = source.G
NU204 = source.SKF["NU 204 ECP"]
SKF_6204 = source.SKF["6204"]
SKF_3204A = {
    "designation": "SKF 3204 A-2ZTN9/MT33",
    "bore_mm": 20.0, "outer_diameter_mm": 47.0, "width_mm": 20.6,
    "pressure_point_distance_mm": 28.0, "contact_angle_deg": 30.0,
    "C_N": 20400.0, "C0_N": 12900.0, "Pu_N": 550.0,
    "kr": 0.06, "e": 0.8, "X": 0.63, "Y1": 0.78,
    "Y2": 1.2, "Y0": 0.66, "reference_speed_rpm": 16000.0,
    "limiting_speed_rpm": 14000.0,
}

def beam_response(
    x_start_mm: float,
    x_end_mm: float,
    support_positions_mm: list[float],
    point_loads_N: dict[float, float],
    distributed_loads_N_per_m: list[tuple[float, float, float]],
    diameter_mm: float,
) -> dict:
    """Euler-Bernoulli FEM: returns support reactions and nodal displacements."""
    pts = {x_start_mm, x_end_mm, *support_positions_mm, *point_loads_N.keys()}
    for a, b, _ in distributed_loads_N_per_m:
        pts.update((a, b))
    xs = sorted(pts)
    if any(x < x_start_mm or x > x_end_mm for x in xs):
        raise ValueError("beam station outside span")
    n = len(xs)
    K = np.zeros((2*n, 2*n))
    F = np.zeros(2*n)
    EI = E_PA * source.circular_I(diameter_mm)
    for i in range(n-1):
        xa, xb = xs[i], xs[i+1]
        L = (xb-xa)/1000.0
        k = EI/L**3*np.array([
            [12,6*L,-12,6*L],
            [6*L,4*L**2,-6*L,2*L**2],
            [-12,-6*L,12,-6*L],
            [6*L,2*L**2,-6*L,4*L**2],
        ])
        idx=[2*i,2*i+1,2*i+2,2*i+3]
        K[np.ix_(idx,idx)] += k
        q=sum(w for a,b,w in distributed_loads_N_per_m
              if xa >= a-1e-9 and xb <= b+1e-9)
        if q:
            F[idx] += np.array([q*L/2,q*L**2/12,q*L/2,-q*L**2/12])
    xidx={x:i for i,x in enumerate(xs)}
    for x,load in point_loads_N.items():
        F[2*xidx[x]] += load
    constrained=[2*xidx[x] for x in support_positions_mm]
    free=[i for i in range(2*n) if i not in constrained]
    u=np.zeros(2*n)
    u[free]=np.linalg.solve(K[np.ix_(free,free)],F[free])
    residual=K@u-F
    return {
        "support_reactions_N":{str(x):float(residual[2*xidx[x]]) for x in support_positions_mm},
        "nodal_deflections_mm":{str(x):float(u[2*xidx[x]]*1000.0) for x in xs},
        "max_abs_deflection_mm":float(max(abs(u[2*i])*1000.0 for i in range(n))),
        "deflection_at_far_end_mm":float(u[2*xidx[x_end_mm]]*1000.0),
        "node_positions_mm":xs,
    }


def deep_groove_minimum_load(speed_rpm: float, viscosity_mm2_s: float) -> float:
    """SKF 6204 minimum radial load from kr*(nu*n/1000)^(2/3)*(dm/100)^2 [kN]."""
    b=SKF_6204
    dm=(b["d_mm"]+b["D_mm"])/2.0
    frm_kn=b["kr"]*((viscosity_mm2_s*speed_rpm/1000.0)**(2.0/3.0))*((dm/100.0)**2)
    return frm_kn*1000.0


def solve_3204_load(Fr_N: float, Fa_N: float) -> dict:
    """Product-factor screening for the double-row 3204 A variant."""
    b=SKF_3204A
    ratio=Fa_N/Fr_N if Fr_N else math.inf
    if ratio <= b["e"]:
        P=Fr_N+b["Y1"]*Fa_N
    else:
        P=b["X"]*Fr_N+b["Y2"]*Fa_N
    P0=max(Fr_N, Fr_N+b["Y0"]*Fa_N)
    return {
        "Fr_N":Fr_N,"Fa_N":Fa_N,"Fa_over_Fr":ratio,"P_dynamic_N":P,
        "P0_static_N":P0,"s0":b["C0_N"]/P0 if P0 else math.inf,
        "L10_basic_million_rev":(b["C_N"]/P)**3 if P else math.inf,
        "C_N":b["C_N"],"C0_N":b["C0_N"],
    }


def build() -> dict:
    sizing=json.loads(source.SIZING.read_text(encoding="utf-8"))
    bevel=json.loads(source.BEVEL.read_text(encoding="utf-8"))
    thrust=float(sizing["wedge_actuator"]["horizontal_force_per_wedge_N"])
    gear=bevel["illustrative_candidate_2p5mm_20teeth"]
    Ft=float(gear["tangential_tooth_force_N"])
    Fr=float(gear["radial_force_N"])
    Fa=float(gear["axial_force_N"])
    gear_transverse=math.hypot(Ft,Fr)
    gear_station=-290.0
    # Existing shaft envelope: 620 mm, threaded core/mass envelope as prior study.
    y0,y1=-340.0,280.0
    d_core=18.5
    q_plain=RHO*math.pi*(0.0185**2)/4*G
    q_thread=RHO*math.pi*(0.024**2)/4*G
    weight_dist=[(y0,-235.0,q_plain),(-235.0,225.0,q_thread),(225.0,y1,q_plain)]
    axial_worst=thrust+Fa

    arch_defs=[
        {
            "id":"A_adjacent_7204_pair_plus_NU204",
            "title":"Paire 7204 BEGAP adjacente + NU 204 ECP éloigné",
            "support_positions_mm":[-326.0,-312.0,240.0],
            "fixed_row_positions_mm":[-326.0,-312.0],
            "far_position_mm":240.0,
            "fixed_bearing_type":"2 x SKF 7204 BEGAP DB/O, immediately adjacent",
            "far_bearing_type":"SKF NU 204 ECP; internal axial float",
            "far_min_load_formula":"cylindrical_roller",
        },
        {
            "id":"B_double_row_3204A_plus_NU204",
            "title":"SKF 3204 A double rangée + NU 204 ECP éloigné",
            "support_positions_mm":[-340.0,-312.0,240.0],
            "fixed_row_positions_mm":[-340.0,-312.0],
            "far_position_mm":240.0,
            "fixed_bearing_type":"1 x SKF 3204 A-2ZTN9/MT33; pressure centres 28 mm apart",
            "far_bearing_type":"SKF NU 204 ECP; internal axial float",
            "far_min_load_formula":"cylindrical_roller",
        },
        {
            "id":"C_double_row_3204A_plus_floating_6204",
            "title":"SKF 3204 A double rangée + 6204 en logement coulissant",
            "support_positions_mm":[-340.0,-312.0,240.0],
            "fixed_row_positions_mm":[-340.0,-312.0],
            "far_position_mm":240.0,
            "fixed_bearing_type":"1 x SKF 3204 A-2ZTN9/MT33; pressure centres 28 mm apart",
            "far_bearing_type":"SKF 6204; outer ring slides axially in extended housing seat",
            "far_min_load_formula":"deep_groove",
        },
        {
            "id":"D_double_row_3204A_drive_end_only",
            "title":"SKF 3204 A double rangée seul, sans palier distant",
            "support_positions_mm":[-340.0,-312.0],
            "fixed_row_positions_mm":[-340.0,-312.0],
            "far_position_mm":None,
            "fixed_bearing_type":"1 x SKF 3204 A-2ZTN9/MT33; pressure centres 28 mm apart",
            "far_bearing_type":"none",
            "far_min_load_formula":"none",
        },
    ]

    results=[]
    for arch in arch_defs:
        supports=arch["support_positions_mm"]
        gear_plane=beam_response(y0,y1,supports,{gear_station:gear_transverse},[],d_core)
        weight_plane=beam_response(y0,y1,supports,{gear_station:0.0},weight_dist,d_core)
        row_reactions={}
        for x in supports:
            key=str(x)
            rg=gear_plane["support_reactions_N"][key]
            rw=weight_plane["support_reactions_N"][key]
            row_reactions[key]={
                "gear_plane_signed_N":rg,
                "weight_plane_signed_N":rw,
                "combined_radial_N":math.hypot(rg,rw),
            }
        fixed_rows=arch["fixed_row_positions_mm"]
        # Sum vector reactions at the fixed cartridge pressure centres.
        fixed_ext_Fr=math.hypot(
            sum(gear_plane["support_reactions_N"][str(x)] for x in fixed_rows),
            sum(weight_plane["support_reactions_N"][str(x)] for x in fixed_rows),
        )
        max_fixed_row=max(row_reactions[str(x)]["combined_radial_N"] for x in fixed_rows)
        combined_deflections={}
        for x in gear_plane["node_positions_mm"]:
            gd=gear_plane["nodal_deflections_mm"][str(x)]
            wd=weight_plane["nodal_deflections_mm"][str(x)]
            combined_deflections[str(x)]=math.hypot(gd,wd)
        max_deflection=max(combined_deflections.values())
        far_reaction=None
        if arch["far_position_mm"] is not None:
            far_reaction=row_reactions[str(arch["far_position_mm"])]["combined_radial_N"]
        # The 3204 A load screen uses resultant external radial load and the product-specific factors.
        fixed_load_result=None
        if "3204" in arch["fixed_bearing_type"]:
            fixed_load_result=solve_3204_load(fixed_ext_Fr,axial_worst)
        else:
            fixed_load_result=source.angular_pair_load(fixed_ext_Fr,axial_worst)
        min_load_info={}
        if arch["far_min_load_formula"]=="cylindrical_roller":
            minimum_300=source.nu204_minimum_load(300.0)
            min_load_info={
                "bearing":"SKF NU 204 ECP",
                "reference_speed_rpm_for_min_load_screen":300.0,
                "required_minimum_load_N":minimum_300,
                "actual_radial_load_N":far_reaction,
                "load_ratio_actual_over_minimum":far_reaction/minimum_300,
                "meets_at_300rpm":far_reaction>=minimum_300,
            }
        elif arch["far_min_load_formula"]=="deep_groove":
            viscosity_table={}
            for nu in (10.0,15.0,30.0,50.0,100.0):
                minimum=deep_groove_minimum_load(300.0,nu)
                viscosity_table[str(int(nu))]={
                    "viscosity_mm2_s":nu,"minimum_load_N":minimum,
                    "actual_radial_load_N":far_reaction,
                    "load_ratio_actual_over_minimum":far_reaction/minimum,
                    "meets":far_reaction>=minimum,
                }
            min_load_info={
                "bearing":"SKF 6204",
                "speed_rpm":300.0,
                "minimum_load_vs_operating_oil_viscosity":viscosity_table,
                "maximum_viscosity_for_minimum_load_at_300rpm_mm2_s":(
                    1000.0/(300.0)*
                    ((far_reaction/1000.0)/(SKF_6204["kr"]*((SKF_6204["d_mm"]+SKF_6204["D_mm"])/2/100.0)**2))**1.5
                ) if far_reaction>0 else 0.0,
                "outer_ring_sliding_fit_warning":"The non-locating 6204 requires controlled axial sliding of one ring, usually the outer ring; sliding fit creep, wear and radial stiffness must be checked.",
            }
        results.append({
            **arch,
            "support_reactions":row_reactions,
            "fixed_support_external_radial_resultant_N":fixed_ext_Fr,
            "fixed_support_max_individual_row_reaction_N":max_fixed_row,
            "fixed_support_axial_worst_N":axial_worst,
            "fixed_support_load_screen":fixed_load_result,
            "far_support_radial_load_N":far_reaction,
            "far_minimum_load_screen":min_load_info,
            "shaft_max_vector_deflection_mm":max_deflection,
            "shaft_far_end_deflection_vector_mm":combined_deflections[str(y1)],
            "gear_plane_max_deflection_mm":gear_plane["max_abs_deflection_mm"],
            "weight_plane_max_deflection_mm":weight_plane["max_abs_deflection_mm"],
            "supports_count":len(supports),
            "limitations":[
                "The pressure-centre model for the double-row 3204 A uses two radial support planes 28 mm apart; it does not solve the internal row contact distribution or moment rating.",
                "The 3204 A equivalent load screen uses the exact catalogue factors for the stated -2ZTN9/MT33 variant; actual mounted fits, internal clearance, grease and temperature must be confirmed.",
                "For option A, the SKF adjacent-pair capacity factor applies only to two immediately adjacent 7204 BEGAP bearings in a qualifying paired arrangement.",
                "The far support radial load is very low because the bevel gear load sits close to the drive-end support cartridge.",
                "The linear beam model omits support stiffness, bearing preload, fits, housing deformation, local shoulder flexibility, shaft grooves and gear hub compliance.",
            ],
        })

    # Buckling sensitivity based on the prior 300 mm pinned-pinned screen and a full 540 mm cantilever upper case.
    P_axial=thrust
    I=source.circular_I(d_core)
    def euler(L_mm,K_factor):
        Le=K_factor*(L_mm/1000.0)
        return math.pi**2*E_PA*I/(Le**2)
    buckling={
        "screw_core_diameter_mm":d_core,
        "axial_compressive_load_N":P_axial,
        "prior_design_free_length_mm":float(sizing["screw"]["free_length_mm"]),
        "prior_pinned_pinned_critical_load_N":euler(300.0,1.0),
        "prior_pinned_pinned_safety_ratio":euler(300.0,1.0)/P_axial,
        "540mm_fixed_free_screen": {
            "effective_length_factor_K":2.0,
            "critical_load_N":euler(540.0,2.0),
            "safety_ratio":euler(540.0,2.0)/P_axial,
        },
        "note":"540 mm fixed-free is an intentionally conservative boundary sensitivity for an unsupported far portion; actual nut travel, shaft end constraint, bearing rotational stiffness and load position determine the effective buckling length."
    }
    return {
        "study":"tr24x5_screw_support_architectures_v1",
        "status":"PRELIMINARY_ARCHITECTURE_COMPARISON_NOT_FINAL_BEARING_SELECTION",
        "load_basis":{
            "screw_axial_thrust_N":thrust,"screw_torque_Nm":float(sizing["wedge_actuator"]["two_wedge_screw_torque_Nm"])/2,
            "gear_mesh_Ft_N":Ft,"gear_mesh_Fr_N":Fr,"gear_mesh_Fa_N":Fa,
            "gear_mesh_transverse_resultant_N":gear_transverse,
            "gear_mesh_station_y_mm":gear_station,"screw_beam_span_mm":[y0,y1],
            "screw_mass_upper_envelope_kg":source.screw_mass_upper_envelope_kg(620,460,18.5,24.0),
            "self_weight_included":True,
            "rpm_for_minimum_load_comparison":300,
            "oil_viscosity_sensitivity_mm2_s":[10,15,30,50,100],
        },
        "bearing_reference_data":{
            "SKF_7204_BEGAP":SKF["7204 BEGAP"] if False else source.SKF["7204 BEGAP"],
            "SKF_NU_204_ECP":NU204,
            "SKF_6204":SKF_6204,
            "SKF_3204_A_2ZTN9_MT33":SKF_3204A,
        },
        "architectures":results,
        "buckling_sensitivity":buckling,
        "limitations":[
            "The screw thrust, bevel gear forces, vehicle mass, load split, friction, and material properties remain provisional assumptions.",
            "The 3204 double-row bearing pressure-centre model is a beam boundary representation, not an internal bearing contact calculation.",
            "The 6204 non-locating arrangement needs a controlled sliding fit, which can cause ring creep/wear if not designed correctly.",
            "NU204 and 6204 minimum-load checks depend on actual speed and operating lubricant viscosity; neither is finalized.",
            "The 540mm fixed-free Euler screen is a boundary sensitivity, not a validated physical effective length.",
            "No ISO 281 modified life, SKF SimPro, dynamic misalignment, shaft fatigue, housing structural analysis, physical test or real vehicle lifting approval.",
        ],
    }


def write_layout_svg(data:dict)->None:
    """Create a side-view SVG comparing bearing stations along the screw axis."""
    width,height=1480,760
    x_left,x_right=360,1330
    y_min,y_max=-360.0,280.0
    def xmap(mm):
        return x_left+(mm-y_min)/(y_max-y_min)*(x_right-x_left)
    rows=[
        ("A", "2 x 7204 DB/O + NU 204 ECP", -326.0, -312.0, 240.0, "pair"),
        ("B", "3204 A double rangée + NU 204 ECP", -340.0, -312.0, 240.0, "double"),
        ("C", "3204 A double rangée + 6204 flottant", -340.0, -312.0, 240.0, "6204"),
        ("D", "3204 A seul — sans palier distant", -340.0, -312.0, None, "none"),
    ]
    parts=[
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfcfd"/>',
        '<text x="54" y="48" font-family="DejaVu Sans, sans-serif" font-size="28" font-weight="bold" fill="#1c2936">TR24x5 — comparaison des appuis radiaux</text>',
        '<text x="54" y="79" font-family="DejaVu Sans, sans-serif" font-size="16" fill="#536273">Schéma de principe sur l’axe de la vis • positions en mm • non coté pour fabrication</text>',
        f'<line x1="{xmap(-290)}" y1="116" x2="{xmap(-290)}" y2="700" stroke="#b85c38" stroke-width="2.5" stroke-dasharray="7 6"/>',
        f'<text x="{xmap(-290)+8}" y="112" font-family="DejaVu Sans, sans-serif" font-size="14" fill="#9a472a">Renvoi conique / effort radial (Y=-290)</text>',
    ]
    for idx,(tag,label,a,b,far,kind) in enumerate(rows):
        cy=185+idx*145
        parts.append(f'<text x="54" y="{cy-17}" font-family="DejaVu Sans, sans-serif" font-size="21" font-weight="bold" fill="#1c2936">{tag}</text>')
        parts.append(f'<text x="88" y="{cy-17}" font-family="DejaVu Sans, sans-serif" font-size="18" fill="#344454">{label}</text>')
        parts.append(f'<line x1="{x_left}" y1="{cy+25}" x2="{x_right}" y2="{cy+25}" stroke="#657482" stroke-width="8" stroke-linecap="round"/>')
        if kind=="pair":
            for px in (a,b):
                xx=xmap(px)
                parts.append(f'<rect x="{xx-8}" y="{cy+4}" width="16" height="42" rx="3" fill="#286c9b" stroke="#153d59" stroke-width="1.5"/>')
            parts.append(f'<text x="{xmap(-319)-65}" y="{cy+65}" font-family="DejaVu Sans, sans-serif" font-size="13" fill="#245b80">7204 + 7204</text>')
        else:
            xx=(xmap(a)+xmap(b))/2
            parts.append(f'<rect x="{xx-21}" y="{cy-2}" width="42" height="54" rx="5" fill="#286c9b" stroke="#153d59" stroke-width="2"/>')
            parts.append(f'<line x1="{xmap(a)}" y1="{cy+2}" x2="{xmap(a)}" y2="{cy+50}" stroke="#dce9f2" stroke-width="2"/>')
            parts.append(f'<line x1="{xmap(b)}" y1="{cy+2}" x2="{xmap(b)}" y2="{cy+50}" stroke="#dce9f2" stroke-width="2"/>')
            parts.append(f'<text x="{xx-42}" y="{cy+68}" font-family="DejaVu Sans, sans-serif" font-size="13" fill="#245b80">3204 A</text>')
        if far is not None:
            xx=xmap(far)
            fill="#d08731" if kind in ("pair","double") else "#2d8b68"
            stroke="#8b571e" if kind in ("pair","double") else "#1d6449"
            parts.append(f'<rect x="{xx-13}" y="{cy+3}" width="26" height="44" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
            far_label="NU 204 ECP" if kind in ("pair","double") else "6204 coulissant"
            parts.append(f'<text x="{xx-56}" y="{cy+68}" font-family="DejaVu Sans, sans-serif" font-size="13" fill="{stroke}">{far_label}</text>')
        else:
            parts.append(f'<text x="{x_right-130}" y="{cy+68}" font-family="DejaVu Sans, sans-serif" font-size="13" fill="#9b3d32">Pas de support distal</text>')
        gx=xmap(-290)
        parts.append(f'<path d="M {gx} {cy-9} l -10 -17 l 20 0 z" fill="#b85c38"/>')
    parts += [
        '<rect x="54" y="710" width="18" height="18" rx="3" fill="#286c9b"/><text x="80" y="725" font-family="DejaVu Sans, sans-serif" font-size="14" fill="#344454">Palier fixe / localisation axiale</text>',
        '<rect x="360" y="710" width="18" height="18" rx="3" fill="#d08731"/><text x="386" y="725" font-family="DejaVu Sans, sans-serif" font-size="14" fill="#344454">Palier flottant NU</text>',
        '<rect x="610" y="710" width="18" height="18" rx="3" fill="#2d8b68"/><text x="636" y="725" font-family="DejaVu Sans, sans-serif" font-size="14" fill="#344454">6204 dans siège axial coulissant</text>',
        '</svg>'
    ]
    (OUT/"support_architecture_layout.svg").write_text("\n".join(parts),encoding="utf-8")


def write_outputs(data:dict)->None:
    (OUT/"tr24x5_screw_support_architectures_v1.json").write_text(
        json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    rows=[]
    for a in data["architectures"]:
        for pos,r in a["support_reactions"].items():
            rows.append({
                "architecture":a["id"],"support_position_mm":pos,
                "gear_plane_signed_N":r["gear_plane_signed_N"],
                "weight_plane_signed_N":r["weight_plane_signed_N"],
                "combined_radial_N":r["combined_radial_N"],
                "fixed_or_far": "far" if float(pos)==240.0 else "fixed cartridge",
            })
    with (OUT/"support_reactions.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary=[]
    for a in data["architectures"]:
        summary.append({
            "architecture":a["id"],
            "fixed_radial_external_N":a["fixed_support_external_radial_resultant_N"],
            "fixed_max_row_reaction_N":a["fixed_support_max_individual_row_reaction_N"],
            "fixed_axial_N":a["fixed_support_axial_worst_N"],
            "far_radial_N":a["far_support_radial_load_N"] if a["far_support_radial_load_N"] is not None else "",
            "max_shaft_deflection_mm":a["shaft_max_vector_deflection_mm"],
            "far_end_deflection_mm":a["shaft_far_end_deflection_vector_mm"],
            "fixed_P_N":a["fixed_support_load_screen"]["P_dynamic_N"],
            "fixed_P0_N":a["fixed_support_load_screen"]["P0_static_N"],
            "fixed_s0":a["fixed_support_load_screen"].get("s0", a["fixed_support_load_screen"].get("s0_pair")),
        })
    with (OUT/"architecture_summary.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    write_layout_svg(data)


def main()->None:
    data=build();write_outputs(data)
    print(json.dumps({
        "architectures":[{
            "id":a["id"],"fixed_radial_N":a["fixed_support_external_radial_resultant_N"],
            "max_fixed_row_N":a["fixed_support_max_individual_row_reaction_N"],
            "far_radial_N":a["far_support_radial_load_N"],
            "max_deflection_mm":a["shaft_max_vector_deflection_mm"],
            "far_end_deflection_mm":a["shaft_far_end_deflection_vector_mm"],
            "fixed_P_N":a["fixed_support_load_screen"]["P_dynamic_N"],
            "fixed_s0":a["fixed_support_load_screen"].get("s0", a["fixed_support_load_screen"].get("s0_pair")),
            "far_min_load":a["far_minimum_load_screen"],
        } for a in data["architectures"]],
        "buckling":data["buckling_sensitivity"],
        "outputs":str(OUT)
    },indent=2))


if __name__=="__main__":main()
