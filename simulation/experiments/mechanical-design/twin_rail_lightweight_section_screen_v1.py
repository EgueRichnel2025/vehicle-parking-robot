#!/usr/bin/env python3
"""Wall-thickness optimisation screen for the twin-rail telescopic RHS concept."""
from __future__ import annotations
import csv, itertools, json, math
from pathlib import Path

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
OUT_JSON=ROOT/"simulation/results/twin_rail_lightweight_section_screen_v1.json"
OUT_CSV=ROOT/"simulation/results/twin_rail_lightweight_section_screen_v1.csv"
OUT_MD=ROOT/"docs/mechanical/twin-rail-lightweight-section-screen-v1.md"

CORNER_MASS_KG=420.0
G=9.80665
LOAD_MULTIPLIER=1.5
FULL_SHOE_LOAD_N=CORNER_MASS_KG*G*LOAD_MULTIPLIER
E_MPA=210000.0
NU=0.30
FY_MPA=355.0
ALLOWABLE_MPA=FY_MPA/2.0
DENSITY_KG_M3=7850.0
LENGTH_MM=264.0
DEFLECTION_RATIO=250.0
T_VALUES=(3.0,3.5,4.0,4.5,5.0)
MAX_LINER_THICKNESS_MM=2.0
MIN_LINER_THICKNESS_MM=0.5
SECTIONS=[
 {"name":"Base","w":70.0,"h":82.0,"lever":563.897},
 {"name":"Stage_1","w":56.0,"h":68.0,"lever":437.897},
 {"name":"Stage_2","w":45.0,"h":57.0,"lever":311.897},
 {"name":"Stage_3","w":34.0,"h":46.0,"lever":185.897},
]
INTERFACE_CLEARANCE={"I1":0.5,"I2":0.3,"I3":0.3}
HOST_CHILD=[("I1","Base","Stage_1"),("I2","Stage_1","Stage_2"),("I3","Stage_2","Stage_3")]
BASELINE=(5.0,4.5,4.5,5.0)

def rhs(w,h,t):
    area=2*t*(w+h-2*t)
    iy=(w*h**3-(w-2*t)*(h-2*t)**3)/12.0
    wy=iy/(h/2.0)
    return area,iy,wy

def plate_buckling_stress_mpa(panel_width,t):
    # Ideal simply supported internal plate in uniform compression, k=4.
    return 4.0*math.pi**2*E_MPA/(12.0*(1.0-NU**2))*(t/panel_width)**2

def mass_two_rails_kg(area):
    return area*LENGTH_MM*1e-9*DENSITY_KG_M3*2.0

def evaluate(values):
    thicknesses=dict(zip([s["name"] for s in SECTIONS],values))
    rows=[]
    all_ok=True
    for s in SECTIONS:
        t=thicknesses[s["name"]]
        area,iy,wy=rhs(s["w"],s["h"],t)
        stress=FULL_SHOE_LOAD_N*s["lever"]/wy
        deflection=FULL_SHOE_LOAD_N*s["lever"]**3/(3.0*E_MPA*iy)
        deflection_limit=s["lever"]/DEFLECTION_RATIO
        compression_panel=s["w"]-2*t
        web_panel=s["h"]-2*t
        sigma_cr_flange=plate_buckling_stress_mpa(compression_panel,t)
        sigma_cr_web=plate_buckling_stress_mpa(web_panel,t)
        checks={
          "bending":stress<=ALLOWABLE_MPA,
          "deflection":deflection<=deflection_limit,
          "flange_elastic_local_buckling_before_yield":sigma_cr_flange>=FY_MPA,
          "web_elastic_plate_buckling_before_yield":sigma_cr_web>=FY_MPA,
        }
        ok=all(checks.values()); all_ok &= ok
        rows.append({
          "section":s["name"],"width_mm":s["w"],"height_mm":s["h"],"wall_mm":t,
          "area_mm2_per_rail":area,"I_y_mm4_per_rail":iy,"W_y_mm3_per_rail":wy,
          "mass_kg_two_rails":mass_two_rails_kg(area),
          "lever_mm":s["lever"],"bending_stress_MPa_one_rail_full_shoe":stress,
          "bending_utilization_vs_177_5MPa":stress/ALLOWABLE_MPA,
          "deflection_mm_one_rail_full_shoe":deflection,
          "deflection_limit_mm_L_over_250":deflection_limit,
          "deflection_utilization":deflection/deflection_limit,
          "compression_flange_panel_width_mm":compression_panel,
          "flange_elastic_buckling_stress_MPa_ideal":sigma_cr_flange,
          "web_panel_width_mm":web_panel,
          "web_elastic_buckling_stress_MPa_ideal":sigma_cr_web,
          "checks":checks,"section_pass":ok,
        })
    liner_rows=[]
    for ident,host_name,child_name in HOST_CHILD:
        host=next(s for s in SECTIONS if s["name"]==host_name)
        child=next(s for s in SECTIONS if s["name"]==child_name)
        th=thicknesses[host_name]
        gap_y=(host["w"]-2*th-child["w"])/2.0
        gap_z=(host["h"]-2*th-child["h"])/2.0
        clear=INTERFACE_CLEARANCE[ident]
        liner_y=gap_y-clear
        liner_z=gap_z-clear
        fit=(MIN_LINER_THICKNESS_MM<=liner_y<=MAX_LINER_THICKNESS_MM
             and MIN_LINER_THICKNESS_MM<=liner_z<=MAX_LINER_THICKNESS_MM
             and abs(liner_y-liner_z)<1e-9)
        liner_rows.append({
          "interface":ident,"host":host_name,"child":child_name,
          "available_gap_each_face_Y_mm":gap_y,"available_gap_each_face_Z_mm":gap_z,
          "target_running_clearance_mm":clear,
          "required_liner_thickness_Y_mm":liner_y,
          "required_liner_thickness_Z_mm":liner_z,
          "common_liner_thickness_mm":min(liner_y,liner_z),
          "liner_fit_with_0_5_to_2_0mm_range":fit,
        })
        all_ok &= fit
    total=sum(r["mass_kg_two_rails"] for r in rows)
    return {"thickness_tuple_mm":[thicknesses[s["name"]] for s in SECTIONS],
            "total_profile_pair_mass_kg_per_arm":total,
            "total_profile_mass_kg_eight_arms":total*8,
            "section_results":rows,"liner_results":liner_rows,"all_screen_checks_pass":all_ok}

all_candidates=[]
for values in itertools.product(T_VALUES,repeat=4):
    result=evaluate(values)
    result["configuration_id"]="_".join(str(v).replace(".","p") for v in values)
    all_candidates.append(result)

baseline=evaluate(BASELINE)
feasible=[x for x in all_candidates if x["all_screen_checks_pass"]]
feasible.sort(key=lambda x:x["total_profile_pair_mass_kg_per_arm"])
selected=[]
for item in feasible:
    if not selected or item["total_profile_pair_mass_kg_per_arm"] < selected[-1]["total_profile_pair_mass_kg_per_arm"]-1e-8:
        selected.append(item)
    if len(selected)>=12: break

for item in all_candidates:
    saving=baseline["total_profile_pair_mass_kg_per_arm"]-item["total_profile_pair_mass_kg_per_arm"]
    item["mass_saving_vs_baseline_kg_per_arm"]=saving
    item["mass_saving_percent_vs_baseline"]=100* saving / baseline["total_profile_pair_mass_kg_per_arm"]

all_candidates.sort(key=lambda x:x["total_profile_pair_mass_kg_per_arm"])
csv_rows=[]
for item in all_candidates:
    for s in item["section_results"]:
        csv_rows.append({
          "configuration_id":item["configuration_id"],
          "total_mass_kg_per_arm":item["total_profile_pair_mass_kg_per_arm"],
          "mass_saving_percent":item["mass_saving_percent_vs_baseline"],
          "all_screen_checks_pass":item["all_screen_checks_pass"],
          **{k:v for k,v in s.items() if k!="checks"},
        })

report={
 "schema_version":"1.0","study":"twin_rail_lightweight_section_screen_v1",
 "load_basis":{
  "wheel_corner_mass_kg":CORNER_MASS_KG,"measured":False,
  "single_shoe_screen_load_N":FULL_SHOE_LOAD_N,"multiplier":LOAD_MULTIPLIER,
  "material_benchmark":"S355 only","E_MPa":E_MPA,"nu":NU,"Fy_MPa":FY_MPA,
  "comparison_allowable_MPa":ALLOWABLE_MPA,"deflection_screen":"L/250 internal comparison only",
 },
 "search":{
  "thickness_values_mm":list(T_VALUES),"combination_count":len(all_candidates),
  "liner_thickness_range_mm":[MIN_LINER_THICKNESS_MM,MAX_LINER_THICKNESS_MM],
  "desired_clearances_mm":INTERFACE_CLEARANCE,"feasible_count":len(feasible),
 },
 "baseline":baseline,"lightest_feasible":feasible[0] if feasible else None,
 "next_feasible_options":selected,
 "caveats":[
  "Single isolated cantilever member per rail; no combined multi-stage stiffness or load sharing.",
  "Ideal sharp-corner RHS; no seam/weld eccentricity, residual stress or manufacturing imperfections.",
  "Local buckling uses classical simply-supported flat-plate k=4 in uniform compression; not a code-compliant section classification.",
  "Web plate formula is only a comparison indicator; bending gradient and shear interaction are not modelled.",
  "No torsional warping, shear-centre, local crippling, distortional buckling, fatigue, joints, holes or attachment loads.",
  "Liner thickness is inferred to preserve nominal clearances; stiffness, contact stress and retention are not validated.",
  "Actual vehicle corner loads and certification limits remain unmeasured.",
 ],
 "decision":{"status":"screening_only","selected_for_CAD":"lightest_feasible" if feasible else None,
  "warning":"A feasible screen result is not structural approval. No fabrication or vehicle lifting may be based on this script alone."},
}
OUT_JSON.parent.mkdir(parents=True,exist_ok=True)
OUT_JSON.write_text(json.dumps(report,indent=2),encoding="utf-8")
with OUT_CSV.open("w",newline="",encoding="utf-8") as f:
    writer=csv.DictWriter(f,fieldnames=list(csv_rows[0]))
    writer.writeheader(); writer.writerows(csv_rows)

md=[
 "# Pré-dépistage d'allègement des profils twin-rail V1","",
 "Date : 14 décembre 2026","",
 "Statut : calcul analytique de comparaison uniquement, pas une validation structurelle.","",
 "## Base de charge et critères","",
 f"- Charge de dépistage sur une semelle : {FULL_SHOE_LOAD_N:.1f} N (420 kg provisoires par coin × g × 1,5). Non mesurée.",
 f"- Référence : S355, E={E_MPA/1000:.0f} GPa, Fy={FY_MPA:.0f} MPa, contrainte de comparaison {ALLOWABLE_MPA:.1f} MPa (FOS de comparaison 2).",
 "- Flèche comparée à L/250 comme critère interne, non comme exigence réglementaire.",
 "- Flambement local estimé par plaque plate simplement appuyée, k=4 ; non équivalent à une classification normative.","",
 "## Résumé","",
 f"- Configurations examinées : {len(all_candidates)}.",
 f"- Configurations répondant aux critères de dépistage et aux doublures : {len(feasible)}.",
 f"- Masse de référence : {baseline['total_profile_pair_mass_kg_per_arm']:.3f} kg par bras pour les huit profils.","",
 "| Configuration | Épaisseurs Base / S1 / S2 / S3 (mm) | Masse profils/bras | Gain vs référence | Dépistage |",
 "|---|---:|---:|---:|---|",
 f"| Référence | {', '.join(map(str,BASELINE))} | {baseline['total_profile_pair_mass_kg_per_arm']:.3f} kg | 0 % | {'PASS' if baseline['all_screen_checks_pass'] else 'FAIL'} |",
]
for item in selected[:8]:
    vals=", ".join(map(str,item["thickness_tuple_mm"]))
    md.append(f"| {item['configuration_id']} | {vals} | {item['total_profile_pair_mass_kg_per_arm']:.3f} kg | {item['mass_saving_percent_vs_baseline']:.1f} % | PASS |")
md += ["","## Variante la plus légère satisfaisant le dépistage",""]
if feasible:
    best=feasible[0]
    md.append(f"Épaisseurs Base / Stage 1 / Stage 2 / Stage 3 = {', '.join(map(str,best['thickness_tuple_mm']))} mm.")
    md.append(f"Masse des huit profils par bras : {best['total_profile_pair_mass_kg_per_arm']:.3f} kg, gain {best['mass_saving_percent_vs_baseline']:.1f} %.")
    md += ["","| Section | Contrainte flexion (MPa) | Flèche (mm) | L/250 (mm) | Flambement flange élastique (MPa) |","|---|---:|---:|---:|---:|"]
    for s in best["section_results"]:
        md.append(f"| {s['section']} | {s['bending_stress_MPa_one_rail_full_shoe']:.1f} | {s['deflection_mm_one_rail_full_shoe']:.3f} | {s['deflection_limit_mm_L_over_250']:.3f} | {s['flange_elastic_buckling_stress_MPa_ideal']:.0f} |")
    md += ["","| Interface | Doublure requise (mm) | Jeu visé (mm) |","|---|---:|---:|"]
    for r in best["liner_results"]:
        md.append(f"| {r['interface']} | {r['common_liner_thickness_mm']:.2f} | {r['target_running_clearance_mm']:.2f} |")
else:
    md.append("Aucune configuration n'a satisfait tous les critères.")
md += ["","## Limites","",
 "La recherche optimise uniquement la masse théorique des profils. Elle ne vérifie pas la torsion, le cisaillement combiné, le flambement normatif, la stabilité de l'assemblage, les joints, les soudures, les crossheads, les butées, les actionneurs, la fatigue, le contact réel des doublures ou le véhicule complet. Le résultat ne constitue ni une charge admissible, ni une autorisation de fabrication ou de levage.","",
 "Fichiers générés :",
 f"- {OUT_JSON.relative_to(ROOT)}",f"- {OUT_CSV.relative_to(ROOT)}"]
OUT_MD.write_text("\n".join(md)+"\n",encoding="utf-8")
assert len(all_candidates)==625
assert baseline["all_screen_checks_pass"]
assert all(x["all_screen_checks_pass"] for x in selected)
print("JSON",OUT_JSON); print("CSV",OUT_CSV); print("MD",OUT_MD)
print("COMBINATIONS",len(all_candidates),"FEASIBLE",len(feasible))
print("BASELINE_KG",round(baseline["total_profile_pair_mass_kg_per_arm"],3))
if feasible:
 b=feasible[0]
 print("LIGHTEST",b["thickness_tuple_mm"],"KG",round(b["total_profile_pair_mass_kg_per_arm"],3),
       "SAVING_PERCENT",round(b["mass_saving_percent_vs_baseline"],2))
 for s in b["section_results"]:
  print("SECTION",s["section"],"stress",round(s["bending_stress_MPa_one_rail_full_shoe"],1),
        "deflection",round(s["deflection_mm_one_rail_full_shoe"],3),
        "plate_buckle",round(s["flange_elastic_buckling_stress_MPa_ideal"],0),
        "util",round(s["bending_utilization_vs_177_5MPa"],3))
 for r in b["liner_results"]:
  print("LINER",r["interface"],"t",round(r["common_liner_thickness_mm"],2),
        "clearance",r["target_running_clearance_mm"])
