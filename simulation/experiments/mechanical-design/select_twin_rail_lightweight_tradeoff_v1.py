#!/usr/bin/env python3
"""Select balanced lightweight RHS alternatives from the exhaustive screening CSV."""
import csv, json
from pathlib import Path

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
CSV_IN=ROOT/"simulation/results/twin_rail_lightweight_section_screen_v1.csv"
BASE_JSON=ROOT/"simulation/results/twin_rail_lightweight_section_screen_v1.json"
OUT_JSON=ROOT/"simulation/results/twin_rail_lightweight_tradeoff_v1.json"
OUT_MD=ROOT/"docs/mechanical/twin-rail-lightweight-tradeoff-v1.md"
UTILIZATION_CAP=0.90  # internal prioritisation threshold, not a standard or allowable

with CSV_IN.open(newline="",encoding="utf-8") as f:
    rows=list(csv.DictReader(f))
groups={}
for row in rows:
    groups.setdefault(row["configuration_id"],[]).append(row)

baseline_report=json.loads(BASE_JSON.read_text(encoding="utf-8"))
baseline=baseline_report["baseline"]
feasible=[]
for ident,items in groups.items():
    if items[0]["all_screen_checks_pass"]!="True":
        continue
    stress_u=max(float(x["bending_utilization_vs_177_5MPa"]) for x in items)
    defl_u=max(float(x["deflection_utilization"]) for x in items)
    mass=float(items[0]["total_mass_kg_per_arm"])
    feasible.append({
      "configuration_id":ident,
      "thicknesses_mm":[float(x["wall_mm"]) for x in items],
      "mass_kg_per_arm":mass,
      "mass_saving_kg_per_arm":float(items[0]["total_mass_kg_per_arm"])-baseline["total_profile_pair_mass_kg_per_arm"],
      "mass_saving_percent":float(items[0]["mass_saving_percent"]),
      "max_bending_utilization":stress_u,
      "max_deflection_utilization":defl_u,
      "sections":items,
    })
feasible.sort(key=lambda x:x["mass_kg_per_arm"])
balanced=[x for x in feasible if x["max_bending_utilization"]<=UTILIZATION_CAP]
if not balanced:
    raise SystemExit("No feasible configuration meets internal utilisation cap")
best=balanced[0]
minimum_mass=feasible[0]

names=["Base","Stage_1","Stage_2","Stage_3"]
th=dict(zip(names,best["thicknesses_mm"]))
dims={
 "Base":(70.0,82.0),"Stage_1":(56.0,68.0),
 "Stage_2":(45.0,57.0),"Stage_3":(34.0,46.0)
}
interfaces=[
 ("I1","Base","Stage_1",0.5),
 ("I2","Stage_1","Stage_2",0.3),
 ("I3","Stage_2","Stage_3",0.3)
]
liners=[]
for ident,host,child,clear in interfaces:
 gap_y=(dims[host][0]-2*th[host]-dims[child][0])/2
 gap_z=(dims[host][1]-2*th[host]-dims[child][1])/2
 ty=gap_y-clear; tz=gap_z-clear
 if abs(ty-tz)>1e-9 or not (0.5<=ty<=2.0):
    raise SystemExit(f"Invalid liner fit for {ident}: {ty} / {tz}")
 liners.append({"interface":ident,"host":host,"child":child,
                "liner_thickness_mm":ty,"target_clearance_each_face_mm":clear})

section_details=[]
for row in best["sections"]:
    section_details.append({
      "section":row["section"],"wall_mm":float(row["wall_mm"]),
      "bending_stress_MPa":float(row["bending_stress_MPa_one_rail_full_shoe"]),
      "bending_utilization_vs_177_5MPa":float(row["bending_utilization_vs_177_5MPa"]),
      "deflection_mm":float(row["deflection_mm_one_rail_full_shoe"]),
      "deflection_limit_mm":float(row["deflection_limit_mm_L_over_250"]),
      "flange_elastic_buckling_stress_MPa_ideal":float(row["flange_elastic_buckling_stress_MPa_ideal"]),
      "web_elastic_buckling_stress_MPa_ideal":float(row["web_elastic_buckling_stress_MPa_ideal"]),
    })

report={
 "schema_version":"1.0","study":"twin_rail_lightweight_tradeoff_v1",
 "baseline":{
  "wall_thicknesses_mm":[5.0,4.5,4.5,5.0],
  "profile_mass_kg_per_arm":baseline["total_profile_pair_mass_kg_per_arm"],
  "max_bending_utilization":max(float(x["bending_utilization_vs_177_5MPa"]) for x in baseline["section_results"]),
 },
 "search":{
  "screened_combinations":len(groups),"feasible_by_primary_screen":len(feasible),
  "internal_utilization_cap":UTILIZATION_CAP,
  "cap_is_not_standard":True,
  "feasible_under_utilization_cap":len(balanced),
 },
 "lightest_primary_screen_candidate":{
  "configuration_id":minimum_mass["configuration_id"],
  "wall_thicknesses_mm":minimum_mass["thicknesses_mm"],
  "mass_kg_per_arm":minimum_mass["mass_kg_per_arm"],
  "saving_percent":minimum_mass["mass_saving_percent"],
  "max_bending_utilization":minimum_mass["max_bending_utilization"],
  "decision":"not_selected_for_CAD_due_to_low_remaining_screen_margin",
 },
 "balanced_candidate":{
  "configuration_id":best["configuration_id"],
  "wall_thicknesses_mm":best["thicknesses_mm"],
  "mass_kg_per_arm":best["mass_kg_per_arm"],
  "mass_kg_eight_arms_profiles_only":best["mass_kg_per_arm"]*8,
  "saving_kg_per_arm":baseline["total_profile_pair_mass_kg_per_arm"]-best["mass_kg_per_arm"],
  "saving_percent":best["mass_saving_percent"],
  "max_bending_utilization":best["max_bending_utilization"],
  "max_deflection_utilization":best["max_deflection_utilization"],
  "sections":section_details,"liner_interfaces":liners,
  "decision":"preferred_candidate_for_a_separate_CAD_revision_only",
 },
 "caveats":[
  "The 90% utilisation cap is an internal screening preference only, not a design code limit.",
  "S355 remains a comparison assumption, not an assigned or procured material.",
  "The stress and deflection calculations treat each rail as an isolated cantilever and apply the full shoe load to one rail.",
  "Local buckling results are ideal simply-supported plate estimates, not a code-compliant classification.",
  "No torsion, shear interaction, cumulative multi-stage stiffness, joint flexibility, welds, holes, fatigue or actual contact are qualified.",
  "Liner thicknesses are geometrically inferred to preserve target clearances; material and contact pressure remain unvalidated.",
  "No use for fabrication or vehicle lifting is authorised by this study.",
 ],
}
OUT_JSON.parent.mkdir(parents=True,exist_ok=True)
OUT_JSON.write_text(json.dumps(report,indent=2),encoding="utf-8")

md=[
 "# Arbitrage masse / marge de dépistage — Twin-rail",
 "",
 "Date : 14 décembre 2026",
 "",
 "Le seuil de 90 % d'utilisation est un filtre interne de prudence pour classer les candidats. Ce n'est pas une exigence normative ni une autorisation de dimensionnement.",
 "",
 "| Variante | Épaisseurs Base / S1 / S2 / S3 | Masse profils / bras | Gain masse | Utilisation flexion max. |",
 "|---|---:|---:|---:|---:|",
 f"| Référence | 5 / 4,5 / 4,5 / 5 mm | {baseline['total_profile_pair_mass_kg_per_arm']:.3f} kg | 0 % | {report['baseline']['max_bending_utilization']*100:.1f} % |",
 f"| Plus légère du dépistage | {', '.join(map(str,minimum_mass['thicknesses_mm']))} mm | {minimum_mass['mass_kg_per_arm']:.3f} kg | {minimum_mass['mass_saving_percent']:.2f} % | {minimum_mass['max_bending_utilization']*100:.1f} % |",
 f"| Compromis retenu | {', '.join(map(str,best['thicknesses_mm']))} mm | {best['mass_kg_per_arm']:.3f} kg | {best['mass_saving_percent']:.2f} % | {best['max_bending_utilization']*100:.1f} % |",
 "",
 "## Candidat compromis",
 "",
 f"Masses théoriques des profils uniquement : {best['mass_kg_per_arm']:.3f} kg par bras et {best['mass_kg_per_arm']*8:.3f} kg pour huit bras.",
 "",
 "| Section | Paroi (mm) | Flexion (MPa) | Utilisation | Flèche (mm) | Limite L/250 (mm) |",
 "|---|---:|---:|---:|---:|---:|",
]
for s in section_details:
 md.append(f"| {s['section']} | {s['wall_mm']:.1f} | {s['bending_stress_MPa']:.1f} | {s['bending_utilization_vs_177_5MPa']*100:.1f} % | {s['deflection_mm']:.3f} | {s['deflection_limit_mm']:.3f} |")
md += ["","| Interface | Doublure géométrique (mm) | Jeu visé par face (mm) |","|---|---:|---:|"]
for liner in liners:
 md.append(f"| {liner['interface']} | {liner['liner_thickness_mm']:.2f} | {liner['target_clearance_each_face_mm']:.2f} |")
md += [
 "",
 "## Décision",
 "",
 "Le candidat compromis économise moins de masse que la variante la plus légère, mais réduit le pic d'utilisation en flexion à moins de 90 % du comparateur S355/FOS2. Il est retenu comme candidat à étudier dans une scène CAO indépendante, pas comme dimensionnement final.",
 "",
 "Les résultats restent des poutres isolées. La torsion, le cisaillement, les effets multi-étages, les joints et les soudures, les tolérances, les doublures et la fatigue ne sont pas qualifiés. Aucun matériel n'est spécifié pour fabrication et aucun levage de véhicule n'est autorisé.",
]
OUT_MD.write_text("\n".join(md)+"\n",encoding="utf-8")
assert best["configuration_id"]=="4p5_4p0_4p5_4p5"
assert best["max_bending_utilization"]<=UTILIZATION_CAP
assert best["mass_saving_percent"]>0
print("TRADEOFF_JSON",OUT_JSON)
print("TRADEOFF_MD",OUT_MD)
print("LIGHTEST",minimum_mass["configuration_id"],round(minimum_mass["mass_kg_per_arm"],3),"kg",round(minimum_mass["max_bending_utilization"]*100,1),"% utilization")
print("BALANCED",best["configuration_id"],round(best["mass_kg_per_arm"],3),"kg",round(best["mass_saving_percent"],2),"% saving",round(best["max_bending_utilization"]*100,1),"% utilization")
for x in liners: print("LINER",x)
