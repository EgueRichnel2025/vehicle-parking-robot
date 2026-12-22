#!/usr/bin/env python3
"""Material shortlist and pressure/PV comparison for twin-rail V2 guide liners."""
from pathlib import Path
import csv, json, math

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
V2=ROOT/"cad/reports/robot/front_arm_twin_rail_captured_guide_study_v2.json"
ACT=ROOT/"simulation/results/twin_rail_v2_actuator_force_screen_v1.json"
OUT=ROOT/"simulation/results/guide_liner_material_screen_v1.json"
CSV=ROOT/"simulation/results/guide_liner_material_screen_v1.csv"
DOC=ROOT/"docs/mechanical/guide-liner-material-screen-v1.md"

v2=json.loads(V2.read_text(encoding="utf-8"))
act=json.loads(ACT.read_text(encoding="utf-8"))
interfaces={x["interface"]:x for x in v2["guide_interfaces"]}
load_cases={x["interface"]:x for x in v2["guide_reaction_screen"]}
act_cases=act["scenarios"]["interface_summary"]

PSI_TO_MPA=0.006894757293
FPM_TO_MPS=0.00508
STEEL_CTE=12e-6
TEMP_DELTA_C=40.0
SERVICE_FACTOR=2.0

def pv_from_psi_fpm(value):
    return value*PSI_TO_MPA*FPM_TO_MPS

materials={
 "iglide_G":{
  "manufacturer":"igus","grade":"iglide G (previously G300)","type":"tribological polymer bushing compound",
  "density_g_cm3":1.45,"dynamic_friction_dry_steel":[0.08,0.15],
  "static_surface_pressure_MPa_20C":11600*PSI_TO_MPA,
  "static_surface_pressure_MPa_130C":5800*PSI_TO_MPA,
  "pv_limit_MPa_m_s_68F":pv_from_psi_fpm(12000),
  "compressive_strength_MPa":11310*PSI_TO_MPA,
  "elastic_modulus_MPa":1131000*PSI_TO_MPA,
  "long_term_temperature_C":130.0,"short_term_temperature_C":220.0,
  "water_absorption_50RH_pct":0.7,"water_absorption_max_pct":4.0,
  "cte_per_K":9e-5,
  "data_kind":"manufacturer permissible static pressure and dry bushing PV; comparison only for flat slider pads",
  "source":"https://www.igus.com/plastic-bearings/resources/iglide-material-g300"
 },
 "iglide_J":{
  "manufacturer":"igus","grade":"iglide J","type":"tribological polymer bushing compound",
  "density_g_cm3":1.49,"dynamic_friction_dry_steel":[0.06,0.18],
  "static_surface_pressure_MPa_20C":5076*PSI_TO_MPA,
  "static_surface_pressure_MPa_130C":None,
  "pv_limit_MPa_m_s_68F":pv_from_psi_fpm(9700),
  "compressive_strength_MPa":8702*PSI_TO_MPA,
  "elastic_modulus_MPa":348100*PSI_TO_MPA,
  "long_term_temperature_C":90.0,"short_term_temperature_C":120.0,
  "water_absorption_50RH_pct":0.3,"water_absorption_max_pct":1.3,
  "cte_per_K":1.0e-4,
  "data_kind":"manufacturer permissible static pressure and dry bushing PV; comparison only for flat slider pads",
  "source":"https://www.igus.com/plastic-bearings/resources/iglide-material-j"
 },
 "POM_C_Tecaform_AH":{
  "manufacturer":"Ensinger","grade":"TECAFORM AH natural (POM-C unfilled)","type":"engineering acetal copolymer",
  "density_g_cm3":1.41,"dynamic_friction_dry_steel":[0.21,0.21],
  "static_surface_pressure_MPa_20C":None,"static_surface_pressure_MPa_130C":None,
  "pv_limit_MPa_m_s_68F":None,
  "compressive_stress_at_strain_MPa":{"1pct":20.0,"2pct":35.0,"5pct":68.0},
  "compressive_strength_MPa":68.0,"elastic_modulus_MPa":2800.0,
  "long_term_temperature_C":100.0,"short_term_temperature_C":140.0,
  "water_absorption_24_96h_pct":[0.05,0.10],"water_absorption_max_pct":None,
  "cte_per_K":1.3e-4,
  "data_kind":"compression stress at stated strain, not a permissible bearing pressure; friction from ASTM D3702 listing",
  "source":"https://www.ensingerplastics.com/en/shapes/acetal-tecaform-ah-natural",
  "source_us":"https://www.ensingerplastics.com/en-us/shapes/acetal-tecaform-ah-natural"
 },
 "TIVAR_1000_UHMWPE":{
  "manufacturer":"Mitsubishi Chemical Advanced Materials","grade":"TIVAR 1000 natural","type":"virgin UHMW-PE",
  "density_g_cm3":0.93,"dynamic_friction_dry_steel":[0.12,0.30],
  "static_surface_pressure_MPa_20C":None,"static_surface_pressure_MPa_130C":None,
  "pv_limit_MPa_m_s_at_0_1m_s":0.08,"pv_limit_MPa_m_s_at_1m_s":0.05,
  "compressive_stress_at_strain_MPa":{"1pct":6.5,"2pct":10.5,"5pct":17.0},
  "compressive_strength_MPa":20.7,"elastic_modulus_MPa":750.0,
  "long_term_temperature_C":80.0,"short_term_temperature_C":None,
  "water_absorption_24h_pct":0.1,"water_absorption_saturation_pct":0.1,
  "cte_per_K":2.0e-4,
  "data_kind":"indicative compression strain and cylindrical-bearing PV values; not a flat-pad design allowable",
  "source":"https://www.piedmontcmg.com/wp-content/uploads/2022/02/MCAM_03000_PE_TIVAR-1000-UHMW-PE-natural_PDS_en-US.pdf"
 }
}

# Static V2 wheel-support case: the reaction at each guide station is already calculated
# for the provisional one-shoe load. Compare both-rail sharing and one-rail carry.
static_rows=[]
for ident,gi in interfaces.items():
    reaction=load_cases[ident]["total_station_reaction_N_one_shoe_case"]
    area_two=gi["two_rail_bearing_area_per_station_mm2"]
    area_one=area_two/2
    for rail_case,area in (("two_rails_equal",area_two),("one_rail_carries_station",area_one)):
        p=reaction/area
        for fraction in (1.0,0.75,0.5,0.25):
            effective_area=area*fraction
            static_rows.append({
              "interface":ident,"rail_load_case":rail_case,"effective_contact_fraction":fraction,
              "station_reaction_N":reaction,"effective_area_mm2":effective_area,
              "mean_pressure_MPa":reaction/effective_area
            })

# Unloaded motion, using high sensitivity actuator case (mu=.30, 5deg, 500 N tip-side load, 2 s).
dynamic_rows=[]
for ident,gi in interfaces.items():
    c=act_cases[ident]["conservative_screen"]
    area_two=gi["two_rail_bearing_area_per_station_mm2"]
    area_one=area_two/2
    max_station=c["maximum_station_resultant_N"]
    speed=c["peak_speed_mm_s"]/1000.0
    for rail_case,area in (("two_rails_equal",area_two),("one_rail_carries_station",area_one)):
        for fraction in (1.0,0.75,0.5,0.25):
            pressure=max_station/(area*fraction)
            dynamic_rows.append({
              "interface":ident,"rail_load_case":rail_case,"effective_contact_fraction":fraction,
              "max_station_resultant_N":max_station,"effective_area_mm2":area*fraction,
              "mean_pressure_MPa":pressure,"peak_slide_speed_m_s":speed,
              "pv_MPa_m_s":pressure*speed
            })

# Material capacity comparisons. A factor of 2 is an internal screen, not a code rule.
capacity_rows=[]
for ident in interfaces:
    worst_static=max(r["mean_pressure_MPa"] for r in static_rows
                     if r["interface"]==ident and r["rail_load_case"]=="one_rail_carries_station"
                     and r["effective_contact_fraction"]==0.5)
    worst_dynamic=max(r["pv_MPa_m_s"] for r in dynamic_rows
                      if r["interface"]==ident and r["rail_load_case"]=="one_rail_carries_station"
                      and r["effective_contact_fraction"]==0.5)
    for name,m in materials.items():
        if m.get("static_surface_pressure_MPa_20C") is not None:
            cap=m["static_surface_pressure_MPa_20C"]
            design_cap=cap/SERVICE_FACTOR
            util=worst_static/design_cap
            result="passes_comparison_only" if util<=1 else "exceeds_comparison"
        elif m.get("compressive_stress_at_strain_MPa"):
            cap=m["compressive_stress_at_strain_MPa"]["1pct"]
            util=worst_static/cap
            design_cap=None
            result="above_1pct_strain_reference" if util>1 else "below_1pct_strain_reference_not_allowable"
        else:
            cap=None; design_cap=None; util=None; result="insufficient_static_allowable_data"
        if m.get("pv_limit_MPa_m_s_68F") is not None:
            pv_cap=m["pv_limit_MPa_m_s_68F"]
            pv_util=worst_dynamic/pv_cap
            pv_result="passes_pv_comparison_only" if pv_util<=1 else "exceeds_pv_comparison"
        elif m.get("pv_limit_MPa_m_s_at_0_1m_s") is not None:
            pv_cap=m["pv_limit_MPa_m_s_at_0_1m_s"]
            pv_util=worst_dynamic/pv_cap
            pv_result="near_or_below_pv_indicator_not_directly_comparable" if pv_util<=1 else "exceeds_pv_indicator"
        else:
            pv_cap=None; pv_util=None; pv_result="no_pv_data_found"
        capacity_rows.append({
          "interface":ident,"material":name,"capacity_screen_effective_contact_fraction":0.5,
          "worst_static_single_rail_pressure_MPa":worst_static,
          "manufacturer_static_pressure_comparator_MPa":cap,
          "internal_factor_2_comparison_pressure_MPa":design_cap,
          "static_utilization_against_comparison":util,"static_screen_result":result,
          "worst_dynamic_single_rail_pv_MPa_m_s":worst_dynamic,
          "manufacturer_pv_comparator_MPa_m_s":pv_cap,
          "pv_utilization":pv_util,"pv_screen_result":pv_result
        })

# Contact-area robustness for the preferred lead candidate.
g_cap_20=materials["iglide_G"]["static_surface_pressure_MPa_20C"]
g_cap_130=materials["iglide_G"]["static_surface_pressure_MPa_130C"]
lead_rows=[]
for ident in interfaces:
    reaction=load_cases[ident]["total_station_reaction_N_one_shoe_case"]
    area_one=interfaces[ident]["two_rail_bearing_area_per_station_mm2"]/2
    for fraction in (1.0,0.75,0.5,0.25):
        p=reaction/(area_one*fraction)
        lead_rows.append({
          "interface":ident,"effective_contact_fraction_of_one_rail":fraction,
          "reaction_N":reaction,"effective_area_mm2":area_one*fraction,
          "pressure_MPa":p,
          "utilization_vs_iglide_G_80MPa_at_20C":p/g_cap_20,
          "utilization_vs_iglide_G_40MPa_at_130C":p/g_cap_130,
          "utilization_vs_factor2_screen_at_20C":p/(g_cap_20/SERVICE_FACTOR),
          "utilization_vs_factor2_screen_at_130C":p/(g_cap_130/SERVICE_FACTOR)
        })

# Thermal expansion is an envelope-level screening only, not a pad/fit calculation.
thermal_rows=[]
for name,m in materials.items():
    differential=m["cte_per_K"]-STEEL_CTE
    for dimension in (30.0,50.0,70.0):
        total=differential*dimension*TEMP_DELTA_C
        thermal_rows.append({
          "material":name,"dimension_mm":dimension,"temperature_rise_K":TEMP_DELTA_C,
          "steel_cte_assumed_per_K":STEEL_CTE,"polymer_cte_per_K":m["cte_per_K"],
          "differential_growth_mm":total,
          "interpretation":"free differential growth of a polymer feature of this span relative to steel; do not subtract directly from one-side guide clearance without detailed mounting geometry"
        })

report={
 "schema_version":"1.0","study":"guide_liner_material_screen_v1",
 "inputs":{"v2_report":str(V2),"actuator_report":str(ACT),
 "service_wheel_corner_load_basis":"provisional 420 kg/corner × 1.5 × g; full shoe load applied to the screen",
 "service_motion_rule":"telescope moves only unloaded; the lock holds service load",
 "internal_screen_factor":SERVICE_FACTOR},
 "manufacturer_data":materials,
 "static_service_contact":static_rows,
 "unloaded_motion_contact":dynamic_rows,
 "material_capacity_comparison":capacity_rows,
 "iglide_G_contact_area_sensitivity":lead_rows,
 "thermal_expansion_envelope_sensitivity":thermal_rows,
 "decision":{
  "lead_candidate":"iglide G (previously G300), as replaceable captured guide pads, conditional on supplier confirmation for the actual flat-pad geometry and steel counterface",
  "secondary_candidate":"iglide J, if low stick-slip/moisture stability outweighs its lower static-pressure margin",
  "not_lead_candidates":[
    "TECAFORM AH POM-C: stiffness and dimensional stability are attractive, but the 1%-strain compression marker is only 20 MPa versus the 13.4 MPa one-rail full-contact screen; reduced contact area removes the preliminary reserve, and no product-specific PV allowable was identified.",
    "TIVAR 1000 UHMW-PE: low friction and water absorption are attractive, but 1%-strain compressive stress is only 6.5 MPa and 5%-strain stress is 17 MPa; it is too compliant for the current pad area without redesign and long-duration creep validation."
  ],
  "geometry_change":"Do not change the V2 CAD pad thickness or clearance yet. Keep liner material unassigned in the native scene until the grade, counterface and environmental limits are confirmed.",
  "next_required_checks":[
    "Obtain an iglide G design approval or flat-slide test result from igus for the actual steel counterface and projected pad area; catalogue bushing pressure/PV data is not a direct flat pad qualification.",
    "Specify a hardened, wear-resistant and corrosion-protected steel counterface; igus notes that shaft hardness should increase with load and that soft shafts wear more.",
    "Measure or bound temperature at the guide interface and humidity/moisture exposure; include thermal growth and water uptake in the installed tolerance stack.",
    "Validate one-rail loading, 50% effective contact area, edge contact, manufacturing flatness and misalignment by a loaded fixture test.",
    "Measure breakaway and running friction on the finished steel/pad pair in dry, wet, dusty and contaminated conditions.",
    "Calculate pad retention fasteners, local RHS wall bearing, creep, wear life and inspection interval."
  ],
  "caveats":[
    "Manufacturer bushing pressure and PV values are comparative data from specific bushing geometries and test conditions. They cannot be treated as allowables for the V2 flat slider blocks without manufacturer review or representative testing.",
    "The static service pressure calculation uses the existing guide station reaction proxy and ideal nominal projected area; actual contact pressure can be higher due to edge loading, distortion, tolerances and local contact.",
    "The unloaded sliding pressure/PV calculation is an idealized two-station reaction model and assumes the 500 N side-load sensitivity and 2 s motion case.",
    "Compression stress at 1/2/5% strain is not a long-term allowable stress or a creep limit.",
    "Thermal expansion sensitivity treats a free polymer span relative to steel; it is not a direct correction to the current nominal guide clearance."
  ]
}
}
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
with CSV.open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(capacity_rows[0])); w.writeheader(); w.writerows(capacity_rows)

lines=[
"# Sélection préliminaire des patins de guidage — twin-rail V2",
"",
"Date : 14 décembre 2026",
"",
"## 1. Décision",
"",
"Conserver **igus iglide G (anciennement G300)** comme candidat principal de patin remplaçable, sans le figer dans la CAO comme matière approuvée. Le produit a le meilleur compromis trouvé dans les fiches consultées pour la pression statique de contact, le frottement sec contre acier et le comportement PV à faible vitesse. Cette décision est conditionnelle : les valeurs de catalogue décrivent des bagues lisses, pas nos blocs plats.",
"",
"igus annonce pour iglide G : pression statique admissible de 80 MPa à 20 °C, 40 MPa à 130 °C, coefficient de frottement dynamique sec contre acier 0,08–0,15, PV sec 12 000 psi·ft/min, module 7,8 GPa, densité 1,45 g/cm³, absorption d'humidité 0,7 % à 50 % HR et 4 % à saturation. Le fabricant indique aussi que l'admissible statique diminue avec la température et que la pression de surface spécifiée concerne ses géométries de bagues.",
"",
"## 2. Réactions et pressions statiques sous charge service",
"",
"La charge de la V2 est encore l'hypothèse de dépistage 420 kg/coin × 1,5. La réaction de chaque station de guidage est reprise du rapport de réactions V2. Le cas défavorable suppose qu'un seul des deux rails reprend toute la réaction de la station.",
"",
"| Interface | Réaction/station (kN) | Pression, 2 rails partagés (MPa) | Pression, 1 rail seul (MPa) |",
"|---|---:|---:|---:|"
]
for ident in ("I1","I2","I3"):
    r=load_cases[ident]; gi=interfaces[ident]
    lines.append(f"| {ident} | {r['total_station_reaction_N_one_shoe_case']/1000:.2f} | {r['pressure_MPa_two_rail_equal_share']:.2f} | {r['pressure_MPa_single_rail_carries_reaction']:.2f} |")
lines += [
"",
"Le maximum de base est 13,40 MPa. Si seulement 50 % de la surface nominale d'un rail porte réellement (non-planéité, bord, désalignement), la moyenne locale simplifiée double à 26,80 MPa pour I1. Cela reste inférieur à 80 MPa à 20 °C et à 40 MPa à 130 °C pour iglide G, mais ce rapprochement ne constitue pas un facteur de sécurité sur une semelle plate.",
"",
"## 3. Comparaison des matériaux",
"",
"| Matière | Donnée de compression la plus pertinente | Frottement sec sur acier | Température continue annoncée | Eau / humidité |",
"|---|---|---:|---:|---:|",
"| iglide G | 80 MPa pression statique admissible à 20 °C ; 40 MPa à 130 °C | 0,08–0,15 | 130 °C | 0,7 % à 50 % HR ; max 4 % |",
"| iglide J | 35,0 MPa pression statique admissible à 20 °C | 0,06–0,18 | 90 °C | 0,3 % à 50 % HR ; max 1,3 % |",
"| TECAFORM AH POM-C | 20 / 35 / 68 MPa à 1 / 2 / 5 % de compression | 0,21 (ASTM D3702) | 100 °C | 0,05–0,1 % à 24/96 h |",
"| TIVAR 1000 UHMW-PE | 6,5 / 10,5 / 17 MPa à 1 / 2 / 5 % de compression | 0,12 ASTM ; 0,15–0,30 ISO | 80 °C | <0,1 % |",
"",
"Attention : POM-C et UHMW-PE sont décrits avec des niveaux de contrainte associés à des déformations de 1–5 %, pas des pressions admissibles de palier. Les valeurs ne sont pas directement comparables aux pressions admissibles fabricants d'igus.",
"",
"## 4. Vérification PV au cours du mouvement à vide",
"",
"Scénario de sensibilité : μ guide = 0,30 dans le modèle, inclinaison 5°, charge latérale hypothétique 500 N, déplacement en 2 s. La vitesse de pointe de la course quintique est de 83,09 mm/s. Les réactions des deux stations sont converties en pression moyenne sur l'aire projetée de chaque rail.",
"",
"| Interface | Pression max. station, 2 rails (MPa) | Pression max. station, 1 rail (MPa) | PV 1 rail (MPa·m/s) |",
"|---|---:|---:|---:|"
]
for ident in ("I1","I2","I3"):
    x=next(r for r in dynamic_rows if r["interface"]==ident and r["rail_load_case"]=="one_rail_carries_station" and r["effective_contact_fraction"]==1.0)
    y=next(r for r in dynamic_rows if r["interface"]==ident and r["rail_load_case"]=="two_rails_equal" and r["effective_contact_fraction"]==1.0)
    lines.append(f"| {ident} | {y['mean_pressure_MPa']:.3f} | {x['mean_pressure_MPa']:.3f} | {x['pv_MPa_m_s']:.4f} |")
lines += [
"",
"Pour iglide G, la limite PV de catalogue convertie vaut environ %.3f MPa·m/s à 20 °C. Le calcul de premier ordre atteint %.3f MPa·m/s sur I1, soit %.1f %% de cette limite. Ce ratio est seulement indicatif car le tableau PV s'applique aux bagues lisses contre arbre acier et à leur distribution thermique propre."%(materials["iglide_G"]["pv_limit_MPa_m_s_68F"],max(x["pv_MPa_m_s"] for x in dynamic_rows if x["rail_load_case"]=="one_rail_carries_station" and x["effective_contact_fraction"]==1.0),100*max(x["pv_MPa_m_s"] for x in dynamic_rows if x["rail_load_case"]=="one_rail_carries_station" and x["effective_contact_fraction"]==1.0)/materials["iglide_G"]["pv_limit_MPa_m_s_68F"]),
"",
"Le matériau reste beaucoup plus sollicité en compression statique pendant le maintien du véhicule qu'en PV pendant le mouvement à vide. Le verrouillage indépendant et l'interdiction de déplacement sous charge restent donc essentiels.",
"",
"## 5. Sensibilité surface de contact iglide G",
"",
"| Interface | 100 % surface | 75 % surface | 50 % surface | 25 % surface |",
"|---|---:|---:|---:|---:|"
]
for ident in ("I1","I2","I3"):
    vals=[]
    for frac in (1.0,.75,.5,.25):
        x=next(r for r in lead_rows if r["interface"]==ident and r["effective_contact_fraction_of_one_rail"]==frac)
        vals.append(f"{x['pressure_MPa']:.2f} MPa")
    lines.append(f"| {ident} | "+" | ".join(vals)+" |")
lines += [
"",
"Application d'un facteur comparatif interne 2 à la pression admissible : 40 MPa à 20 °C et 20 MPa à 130 °C. Le cas 50 % de surface reste sous le seuil interne à 20 °C, mais dépasse celui calculé à 130 °C. Nous devons donc connaître la température réelle du patin et maintenir une répartition régulière du contact ; aucun seuil de fonctionnement thermique n'est fixé ici.",
"",
"## 6. Décision matériaux",
"",
"1. Candidat principal : iglide G comme patin remplaçable, sous validation igus pour la géométrie plane réelle et le couple exact d'acier.",
"2. Candidat secondaire : iglide J si l'absorption d'humidité et le faible stick-slip priment, mais sa pression admissible statique est plus basse.",
"3. POM-C : facile à usiner et dimensionnellement stable, mais il n'offre pas la marge de déformation recherchée dans un cas de contact concentré à un seul rail.",
"4. TIVAR 1000 : faible friction et faible absorption d'eau, mais nettement plus souple ; il faudrait augmenter la surface ou introduire un autre chemin de charge.",
"",
"Je ne modifie pas encore l'épaisseur des doublures ni les jeux de la V2. L'iglide G reste un candidat, pas une spécification libératoire.",
"",
"## 7. Conditions avant validation",
"",
"- Obtenir la validation ou le calcul constructeur igus pour un patin plan, avec la géométrie de contact réelle et le couple de glissement sur acier.",
"- Prévoir une contre-face acier résistante à l'usure et à la corrosion ; igus signale que la dureté de l'arbre/contre-face doit augmenter lorsque la charge augmente.",
"- Mesurer la température maximale réelle dans les patins et l'exposition humidité/eau.",
"- Tester un rail seul, 50 % de surface effective, appui sur arête, tolérances et défaut d'alignement.",
"- Mesurer frottement de décollement et frottement dynamique sur les pièces finies, en sec, humide et poussiéreux.",
"- Vérifier les vis de retenue des patins, l'écrasement local des parois RHS, le fluage, l'usure et l'intervalle d'inspection.",
"",
"## 8. Sources constructeur",
"",
"- igus iglide G : https://www.igus.com/plastic-bearings/resources/iglide-material-g300",
"- igus iglide J : https://www.igus.com/plastic-bearings/resources/iglide-material-j",
"- igus pression de surface des bagues : https://www.igus.com/plastic-bearings/resources/plain-bearings-iglide-plastic-bushings-pressure-ca",
"- Ensinger TECAFORM AH : https://www.ensingerplastics.com/en/shapes/acetal-tecaform-ah-natural",
"- Mitsubishi Chemical Advanced Materials TIVAR 1000 : https://www.piedmontcmg.com/wp-content/uploads/2022/02/MCAM_03000_PE_TIVAR-1000-UHMW-PE-natural_PDS_en-US.pdf",
"",
"## 9. Livrables",
"",
"- Script : simulation/experiments/mechanical-design/guide_liner_material_screen_v1.py",
"- JSON : simulation/results/guide_liner_material_screen_v1.json",
"- CSV : simulation/results/guide_liner_material_screen_v1.csv",
"- Note : docs/mechanical/guide-liner-material-screen-v1.md",
"",
"**Limite absolue :** aucune fabrication, aucun essai de levage et aucune utilisation sur véhicule ne sont autorisés par cette sélection préliminaire."
]
DOC.parent.mkdir(parents=True,exist_ok=True)
DOC.write_text("\n".join(lines)+"\n",encoding="utf-8")

assert len(static_rows)==3*2*4
assert len(dynamic_rows)==3*2*4
assert len(capacity_rows)==3*4
assert all(x["pressure_MPa"]>0 for x in lead_rows)
assert materials["iglide_G"]["static_surface_pressure_MPa_20C"] > materials["iglide_J"]["static_surface_pressure_MPa_20C"]
assert materials["TIVAR_1000_UHMWPE"]["compressive_stress_at_strain_MPa"]["1pct"] < materials["POM_C_Tecaform_AH"]["compressive_stress_at_strain_MPa"]["1pct"]
print("STATIC_CASES",len(static_rows),"DYNAMIC_CASES",len(dynamic_rows),"CAPACITY_CASES",len(capacity_rows))
for ident in ("I1","I2","I3"):
    one=max(r["mean_pressure_MPa"] for r in static_rows if r["interface"]==ident and r["rail_load_case"]=="one_rail_carries_station")
    dyn=max(r["pv_MPa_m_s"] for r in dynamic_rows if r["interface"]==ident and r["rail_load_case"]=="one_rail_carries_station" and r["effective_contact_fraction"]==1.0)
    print("INTERFACE",ident,"STATIC_ONE_RAIL_MPa",round(one,3),"PV_UNLOADED",round(dyn,4))
print("IGLIDE_G_PV_LIMIT",round(materials["iglide_G"]["pv_limit_MPa_m_s_68F"],4))
print("OUTPUTS",OUT,CSV,DOC)
