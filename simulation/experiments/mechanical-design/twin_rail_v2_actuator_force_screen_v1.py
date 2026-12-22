#!/usr/bin/env python3
"""Unloaded deployment actuator envelope for the V2 twin-rail telescope.

The vehicle support load is explicitly excluded from motion: positive mechanical
locks carry service load after deployment. Results are first-pass sensitivity
estimates, not a selected actuator or a structural rating.
"""
from pathlib import Path
import csv, json, math

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SOURCE=ROOT/"cad/reports/robot/front_arm_twin_rail_captured_guide_study_v2.json"
OUT_JSON=ROOT/"simulation/results/twin_rail_v2_actuator_force_screen_v1.json"
OUT_CSV=ROOT/"simulation/results/twin_rail_v2_actuator_force_screen_v1.csv"
OUT_MD=ROOT/"docs/mechanical/twin-rail-v2-actuator-force-screen-v1.md"

g=9.80665
rho=7850e-9
stroke=88.6323333333
station_x=(-231.3161666667,-131.3161666667)
station_spacing=100.0
deploy={"Base":0.0,"Stage_1":-91.6323333333,"Stage_2":-183.2646666667,"Stage_3":-274.897}
retract={"Base":0.0,"Stage_1":-3.0,"Stage_2":-6.0,"Stage_3":-9.0}
profiles={
 "Base":(70.0,82.0,4.5),
 "Stage_1":(56.0,68.0,4.0),
 "Stage_2":(45.0,57.0,4.5),
 "Stage_3":(34.0,46.0,4.5),
}
stages=("Base","Stage_1","Stage_2","Stage_3")
interfaces=[("I1","Base","Stage_1"),("I2","Stage_1","Stage_2"),("I3","Stage_2","Stage_3")]
travel_times=(2.0,4.0,6.0,8.0,10.0)
mus=(0.05,0.10,0.15,0.20,0.25,0.30)
tilts_deg=(0.0,5.0)
side_loads=(0.0,100.0,250.0,500.0)
service_factor=2.0
drive_efficiencies=(0.70,0.80,0.85)

def rhs_area(w,h,t):
    return w*h-(w-2*t)*(h-2*t)
def rhs_mass(w,h,t,length=264.0,rails=2):
    return rhs_area(w,h,t)*length*rho*rails

# Metal-proxy components. Liners, screws, bearings, actuator, wires and weld metal
# are omitted because their materials/designs have not been selected.
part_masses={}
for name,dim in profiles.items():
    part_masses[name]=rhs_mass(*dim)
crosshead_area=25*24-(25-6)*(24-6)
crosshead_mass=crosshead_area*150*rho
tie_web_mass=26*12*20*rho
lug_mass=(math.pi*(10**2-5**2)*8 + 24*8*4)*rho
cage_rail_mass=2*112.6323333333*12*2*rho
cage_stop_mass=2*2*12*24*rho
cage_mass=cage_rail_mass+cage_stop_mass
# Stage-local component mass list with longitudinal centroid from that stage origin.
stage_parts={name:[] for name in ("Stage_1","Stage_2","Stage_3")}
for name in ("Stage_1","Stage_2","Stage_3"):
    stage_parts[name].append((part_masses[name],-132.0,f"{name}_RHS_pair"))
    stage_parts[name].append((2*tie_web_mass,(-180.0-24.0)/2,f"{name}_tie_webs"))
    stage_parts[name].append((crosshead_mass,-276.5,f"{name}_distal_crosshead"))
    stage_parts[name].append((lug_mass,-48.0,f"{name}_retention_lug_and_neck"))
# The cage for the next inner stage is mounted on this host stage.
stage_parts["Stage_1"].append((cage_mass,(-153.6323333333-37.0)/2,"I2_host_cage"))
stage_parts["Stage_2"].append((cage_mass,(-153.6323333333-37.0)/2,"I3_host_cage"))

def moving_subtree(child):
    idx=stages.index(child)
    return stages[idx:]

def support_reactions(loads, x_support):
    # loads = [(force_N, x_mm)] with a common transverse direction
    xa,xb=x_support
    span=xb-xa
    total=sum(force for force,_ in loads)
    moment=sum(force*(x-xa) for force,x in loads)
    rb=moment/span
    ra=total-rb
    return ra,rb

def stage_case(host,child,mu,tilt_deg,side_load,duration):
    subtree=moving_subtree(child)
    components=[]
    for stage in subtree:
        rel_origin=deploy[stage]-deploy[host]
        for mass,xlocal,label in stage_parts[stage]:
            components.append((mass,rel_origin+xlocal,label))
    moving_mass=sum(x[0] for x in components)
    # Self-weight acts normal to a nominally horizontal extension axis. Tilt affects
    # both the normal component and the axial gravity component.
    tilt=math.radians(tilt_deg)
    vertical_loads=[(m*g*math.cos(tilt),x) for m,x,_ in components]
    rv_a,rv_b=support_reactions(vertical_loads,station_x)
    # An externally applied side load is a pure sensitivity input, not a measured load.
    tip_x=deploy["Stage_3"]-264.0-deploy[host]
    rh_a,rh_b=support_reactions([(side_load,tip_x)],station_x)
    station_a=math.hypot(rv_a,rh_a)
    station_b=math.hypot(rv_b,rh_b)
    normal_sum=station_a+station_b
    friction=mu*normal_sum
    grade=moving_mass*g*math.sin(tilt)
    # Quintic position profile: s(0)=0, s(1)=1, zero endpoint velocity/acceleration.
    v_peak=1.875*(stroke/1000.0)/duration
    a_peak=5.7735026919*(stroke/1000.0)/(duration**2)
    inertia=moving_mass*a_peak
    demand=friction+grade+inertia
    rated=demand*service_factor
    # Product of independent peak force and peak speed is a conservative upper bound.
    p_mech=demand*v_peak
    powers={str(eta):p_mech/eta for eta in drive_efficiencies}
    rated_powers={str(eta):rated*v_peak/eta for eta in drive_efficiencies}
    kinetic=0.5*moving_mass*v_peak*v_peak
    return {
        "interface":interfaces[[x[0] for x in interfaces].index(next(i[0] for i in interfaces if i[1]==host and i[2]==child))][0],
        "host":host,"child":child,"moving_stages":list(subtree),
        "moving_mass_kg":moving_mass,"mu_assumed":mu,"tilt_deg":tilt_deg,
        "tip_side_load_sensitivity_N":side_load,"travel_time_s":duration,
        "stroke_mm":stroke,"peak_speed_mm_s":v_peak*1000,
        "peak_acceleration_mm_s2":a_peak*1000,
        "support_reactions_vertical_N":[rv_a,rv_b],
        "support_reactions_side_N":[rh_a,rh_b],
        "resultant_reaction_per_station_N":[station_a,station_b],
        "maximum_station_resultant_N":max(station_a,station_b),
        "normal_reaction_sum_N":normal_sum,"guide_friction_N":friction,
        "gravity_axial_N":grade,"inertial_force_N":inertia,
        "working_thrust_estimate_N":demand,
        "candidate_rated_thrust_with_service_factor_2_N":rated,
        "mechanical_power_upper_bound_W":p_mech,
        "electrical_input_power_upper_bound_W_by_efficiency":powers,
        "rated_thrust_electrical_power_upper_bound_W_by_efficiency":rated_powers,
        "moving_assembly_kinetic_energy_at_peak_speed_J":kinetic,
        "calculation_basis":"unloaded deployment only; vehicle load prohibited by interlock"
    }

rows=[]
for ident,host,child in interfaces:
    for mu in mus:
        for tilt in tilts_deg:
            for side in side_loads:
                for duration in travel_times:
                    row=stage_case(host,child,mu,tilt,side,duration)
                    row["interface"]=ident
                    rows.append(row)

# Nominal and conservative scenario records for concise report selection.
def find_row(ident,mu,tilt,side,duration):
    return next(r for r in rows if r["interface"]==ident and r["mu_assumed"]==mu and
                r["tilt_deg"]==tilt and r["tip_side_load_sensitivity_N"]==side and
                r["travel_time_s"]==duration)

summary={}
for ident,host,child in interfaces:
    summary[ident]={
      "moving_stages":list(moving_subtree(child)),
      "moving_mass_kg":find_row(ident,0.15,0.0,0.0,6.0)["moving_mass_kg"],
      "nominal_screen":find_row(ident,0.15,0.0,0.0,6.0),
      "alignment_tolerance_screen":find_row(ident,0.15,5.0,100.0,6.0),
      "conservative_screen":find_row(ident,0.30,5.0,500.0,2.0),
      "low_friction_screen":find_row(ident,0.05,0.0,0.0,10.0)
    }

# Calculate theoretical kinetic energy and force needed to stop over a defined buffer distance.
stop_sensitivity=[]
for ident,host,child in interfaces:
    mass=summary[ident]["moving_mass_kg"]
    for duration in travel_times:
        v=1.875*(stroke/1000)/duration
        energy=0.5*mass*v*v
        for buffer_mm in (1.0,2.0,5.0):
            stop_sensitivity.append({
                "interface":ident,"travel_time_s":duration,"buffer_distance_mm":buffer_mm,
                "moving_mass_kg":mass,"peak_speed_mm_s":v*1000,
                "kinetic_energy_J":energy,
                "average_deceleration_force_N":energy/(buffer_mm/1000)
            })

source=json.loads(SOURCE.read_text(encoding="utf-8"))
report={
 "schema_version":"1.0","study":"twin_rail_v2_actuator_force_screen_v1",
 "source_v2_report":str(SOURCE),
 "operating_principle":{
   "telescope_deploys_and_retracts_unloaded":True,
   "vehicle_service_load_allowed_during_motion":False,
   "positive_mechanical_locks_carry_service_load":True,
   "actuator_is_not_a_vehicle_support_or_holding_lock":True,
   "three_independent_linear_actuator_channels_screened":True,
   "stage_motion_is_assumed_sequential_not_simultaneous":True
 },
 "geometry":{"stroke_per_interface_mm":stroke,"nominal_tip_reach_mm":563.897,
             "full_extension_overlap_mm":172.3676666667},
 "model":{
  "mass_basis":"recomputed steel-proxy components from V2 geometry; liners/actuators/fasteners/cables/weld metal omitted",
  "friction_coefficients_screened":list(mus),"tilt_angles_deg":list(tilts_deg),
  "external_tip_side_load_sensitivity_N":list(side_loads),
  "travel_times_s":list(travel_times),"drive_efficiencies_for_input_power":list(drive_efficiencies),
  "service_factor_for_rated_output_thrust":service_factor,
  "quintic_profile_peak_speed_factor":1.875,
  "quintic_profile_peak_acceleration_factor":5.7735026919,
  "support_station_spacing_mm":station_spacing,
  "support_station_host_local_X_mm":list(station_x),
  "limitations":[
    "Self-weight is represented by point masses at estimated component centroids in a two-support static beam model.",
    "The support reactions are used only to estimate sliding friction; guide contact compliance and actual pad load distribution are unknown.",
    "Friction coefficients are unverified sensitivity inputs, not material-pair specifications.",
    "The 0-500 N side load is an arbitrary sensitivity sweep, not a measured or approved operational side load.",
    "Tilting the extension axis by 5 degrees is a sensitivity assumption, not confirmed installed geometry.",
    "Force demand excludes seals, cable drag, screw/chain drag, misalignment preload, dirt, corrosion and breakaway friction.",
    "Rated thrust is a first-pass output-force target with a factor of 2; actuator stall force must be limited below the end-stop/lock structural limit.",
    "Power upper bound multiplies peak force by peak speed; these maxima may not occur simultaneously in the actual quintic time history.",
    "No actuator, transmission, mounting, buckling, pin or end-stop structural design is qualified."
  ]
 },
 "moving_mass_model":{
  "steel_proxy_mass_kg_by_stage_local":{
    name:sum(m for m,_,_ in stage_parts[name]) for name in ("Stage_1","Stage_2","Stage_3")
  },
  "subtree_summary":summary
 },
 "scenarios":{"grid_case_count":len(rows),"rows_in_csv":len(rows),"interface_summary":summary},
 "loaded_motion_prohibited_case":{
  "wheel_corner_load_assumption_N":source["load_basis"]["single_shoe_full_corner_load_N"] if "single_shoe_full_corner_load_N" in source["load_basis"] else 6178.1895,
  "principle":"illustrative sliding-friction demand if the arm were incorrectly moved while carrying the service wheel load; not an actuator sizing case",
  "assumed_two_station_normal_sum_is_twice_reported_station_reaction":True,
  "friction_by_interface":{
   "mu_0_15":{x["interface"]:2.0*0.15*x["total_station_reaction_N_one_shoe_case"] for x in source["guide_reaction_screen"]},
   "mu_0_30":{x["interface"]:2.0*0.30*x["total_station_reaction_N_one_shoe_case"] for x in source["guide_reaction_screen"]}
  },
  "movement_during_vehicle_service_load":"prohibited; software and hardware interlock required"
 },
 "end_stop_kinetic_energy_sensitivity":stop_sensitivity,
 "decision":{
  "no_commercial_actuator_selected":True,
  "provisional_architecture":"one independently controlled linear actuator per telescopic interface, sequential operation, with independent positive mechanical locking",
  "minimum_nominal_stroke_target_mm":100.0,
  "stroke_margin_note":"88.632 mm motion plus provisional end-of-stroke allowance; mounting geometry still to be designed",
  "force_specification_rule":"select rated rod thrust above the chosen operational scenario with service factor 2, while hardware/controller stall limit remains below verified stop/lock capacity",
  "next_required_inputs":[
    "Confirm that extension/retraction occurs only with zero vehicle support load on the telescope.",
    "Select/measure real liner material pair and sliding/breakaway friction under contamination and temperature.",
    "Define maximum allowed side load and installed telescope-axis slope.",
    "Choose target travel time and verify the actual stage deployment sequence.",
    "Obtain candidate actuator force-speed-duty-cycle/stall curve and mounting/buckling data.",
    "Design independent mechanical locks and stop absorbers before setting actuator stall current/force limit."
  ]
 }
}
OUT_JSON.parent.mkdir(parents=True,exist_ok=True)
OUT_JSON.write_text(json.dumps(report,indent=2),encoding="utf-8")
with OUT_CSV.open("w",newline="",encoding="utf-8") as f:
    fields=list(rows[0].keys())
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)

lines=[
 "# Dépistage de l'actionnement télescopique V2 — V1",
 "",
 "Date : 14 décembre 2026",
 "",
 "## 1. Règle de fonctionnement",
 "",
 "Le télescope doit se déployer et se rétracter à vide. La charge du véhicule est reprise uniquement après confirmation du positionnement et engagement de verrous mécaniques indépendants. L'actionneur n'est ni un support de levage ni un verrou de maintien.",
 "",
 "Le modèle compare trois canaux d'actionnement indépendants, un par interface I1/I2/I3, avec déploiement séquentiel. Il ne sélectionne aucun vérin commercial.",
 "",
 "## 2. Masses mobiles estimées",
 "",
 "| Interface | Sous-ensemble déplacé | Masse acier-proxy estimée (kg) |",
 "|---|---|---:|"
]
for ident in ("I1","I2","I3"):
 s=summary[ident]
 lines.append(f"| {ident} | {', '.join(s['moving_stages'])} | {s['moving_mass_kg']:.3f} |")
lines += [
 "",
 "Ces masses sont reconstruites à partir des profils, traverses, tie-webs, bossages et cages de la V2. Elles omettent doublures, visserie, actionneurs, câbles, soudures et accessoires non définis.",
 "",
 "## 3. Hypothèses de calcul",
 "",
 f"- Course relative par étage : {stroke:.3f} mm.",
 "- Profil de mouvement : quintique, vitesse et accélération nulles aux deux extrémités.",
 "- Frottement de glissement : μ = 0,05 à 0,30 (sensibilité, non mesuré).",
 "- Inclinaison de l'axe : 0° et 5° (sensibilité).",
 "- Charge latérale parasite à l'extrémité : 0 à 500 N (balayage arbitraire, non spécification).",
 "- Durée de course : 2, 4, 6, 8 ou 10 s.",
 "- Facteur appliqué à la poussée calculée pour former une cible de poussée nominale : 2,0 (filtre interne, pas exigence normative).",
 "",
 "Les réactions de guidage proviennent d'un modèle statique simplifié à deux stations, alimenté par les poids propres des pièces et les charges latérales de sensibilité. Les coefficients de frottement ne sont pas attribués à une matière réelle.",
 "",
 "## 4. Efforts de poussée — scénarios représentatifs",
 "",
 "| Interface | μ | Inclinaison | Charge latérale (N) | Durée (s) | Poussée estimée (N) | Cible avec facteur 2 (N) |",
 "|---|---:|---:|---:|---:|---:|---:|"
]
for ident in ("I1","I2","I3"):
 r=summary[ident]["nominal_screen"]
 lines.append(f"| {ident} | {r['mu_assumed']:.2f} | {r['tilt_deg']:.0f}° | {r['tip_side_load_sensitivity_N']:.0f} | {r['travel_time_s']:.0f} | {r['working_thrust_estimate_N']:.1f} | {r['candidate_rated_thrust_with_service_factor_2_N']:.1f} |")
lines += [
 "",
 "Cas avec réserve d'alignement (μ=0,15, axe à 5°, charge latérale de sensibilité 100 N, durée 6 s) :",
 "",
 "| Interface | Poussée estimée (N) | Cible facteur 2 (N) |",
 "|---|---:|---:|"
]
for ident in ("I1","I2","I3"):
 r=summary[ident]["alignment_tolerance_screen"]
 lines.append(f"| {ident} | {r['working_thrust_estimate_N']:.1f} | {r['candidate_rated_thrust_with_service_factor_2_N']:.1f} |")
lines += [
 "",
 "Scénario conservateur de sensibilité (μ=0,30, axe à 5°, charge latérale 500 N, durée 2 s) :",
 "",
 "| Interface | Poussée estimée (N) | Cible facteur 2 (N) | Puissance entrée à la poussée estimée (W) | Puissance entrée à la cible ×2 (W) |",
 "|---|---:|---:|---:|---:|"
]
for ident in ("I1","I2","I3"):
 r=summary[ident]["conservative_screen"]
 lines.append(f"| {ident} | {r['working_thrust_estimate_N']:.1f} | {r['candidate_rated_thrust_with_service_factor_2_N']:.1f} | {r['electrical_input_power_upper_bound_W_by_efficiency']['0.7']:.2f} | {r['rated_thrust_electrical_power_upper_bound_W_by_efficiency']['0.7']:.2f} |")
lines += [
 "",
 "La puissance est bornée en multipliant séparément la poussée de pointe et la vitesse de pointe (elles ne coïncident pas nécessairement dans le profil réel). La colonne de droite applique aussi le facteur de service 2 à la force ; elle représente donc une enveloppe très conservatrice de dimensionnement de puissance, pas une puissance mesurée.",
 "",
 "## 5. Mouvement sous charge véhicule : interdit",
 "",
 "Le rapport de réactions de guidage V2 permet d'illustrer pourquoi l'actionnement est bloqué lorsque le pneu charge le bras. En prenant les réactions aux deux stations comme deux normales opposées, le frottement théorique par interface sous 6,178 kN au patin atteint :",
 "",
 "| Interface | μ=0,15 | μ=0,30 |",
 "|---|---:|---:|"
]
for ident in ("I1","I2","I3"):
 r=report["loaded_motion_prohibited_case"]["friction_by_interface"]
 lines.append(f"| {ident} | {r['mu_0_15'][ident]/1000:.2f} kN | {r['mu_0_30'][ident]/1000:.2f} kN |")
lines += [
 "",
 "Ces valeurs sont uniquement une illustration de frottement sous charge ; elles ne constituent pas des efforts de vérin ni une validation de contact. Elles justifient un interverrouillage indépendant : la séquence ne doit autoriser le déplacement télescopique que lorsque la charge sur le bras est relâchée et confirmée par mesure.",
 "",
 "## 6. Énergie cinétique aux butées",
 "",
 "La matrice de résultats balaie des distances d'arrêt de 1, 2 et 5 mm aux vitesses de pointe du profil quintique. Ces valeurs représentent l'énergie cinétique de l'ensemble mobile à absorber si une butée était atteinte à la vitesse de pointe. Le principe de commande doit au contraire ralentir et arrêter l'étage avant le contact avec la butée mécanique. La butée reste un secours et doit être dimensionnée pour un défaut de commande, pas à partir de ce seul calcul cinématique.",
 "",
 "## 7. Décision provisoire",
 "",
 "Conserver trois canaux d'actionnement indépendants comme architecture de calcul, avec extension séquentielle. Viser provisoirement au moins 100 mm de course utile par canal (88,632 mm de déplacement plus une marge géométrique), sous réserve des interfaces de montage et de la course réellement nécessaire.",
 "",
 "Ne pas commander de vérin maintenant. Le choix devra comparer poussée nominale, limite de poussée/stall, force-vitesse, course, vitesse, cycle thermique, facteur de service, maintien hors tension, longueur rétractée, diamètre de tige, flambement en compression, articulations de fixation et protection environnementale.",
 "",
 "Le courant ou la poussée maximale doivent être limités à une valeur inférieure à la capacité vérifiée des butées et des verrous. Les verrous mécaniques indépendants reprennent les charges en service ; l'actionneur ne doit pas servir de verrou de sécurité.",
 "",
 "## 8. Limites",
 "",
 "Le modèle de poids propre suppose que les pièces sont à l'horizontale et que leur réaction normale se répartit sur deux stations idéales. Le contact réel des patins, la flexibilité des rails, la torsion, le désalignement, le coincement, le frottement de décollement, les tolérances, la contamination et les pertes de transmission ne sont pas modélisés.",
 "",
 "La poussée de levage véhicule (6,178 kN par patin) n'est volontairement pas incluse dans l'effort de déploiement : la séquence impose une extension à vide puis un verrouillage indépendant. Tout mouvement sous charge du véhicule est interdit par cette hypothèse de fonctionnement.",
 "",
 "Aucune qualification structurelle, sélection catalogue, fabrication ou utilisation pour lever un véhicule n'est autorisée par cette étude.",
 "",
 "## 9. Fichiers",
 "",
 "- Script : simulation/experiments/mechanical-design/twin_rail_v2_actuator_force_screen_v1.py",
 "- CSV : simulation/results/twin_rail_v2_actuator_force_screen_v1.csv",
 "- JSON : simulation/results/twin_rail_v2_actuator_force_screen_v1.json"
]
OUT_MD.parent.mkdir(parents=True,exist_ok=True)
OUT_MD.write_text("\n".join(lines)+"\n",encoding="utf-8")

assert len(rows)==3*len(mus)*len(tilts_deg)*len(side_loads)*len(travel_times)
assert all(summary[i]["moving_mass_kg"]>0 for i in summary)
for ident in ("I1","I2","I3"):
 low=find_row(ident,0.05,0.0,0.0,10.0)
 high=find_row(ident,0.30,5.0,500.0,2.0)
 assert high["working_thrust_estimate_N"]>low["working_thrust_estimate_N"]
print("GRID_CASES",len(rows),"ROWS")
for ident in ("I1","I2","I3"):
 s=summary[ident]
 print("INTERFACE",ident,"MASS_KG",round(s["moving_mass_kg"],3),
       "NOMINAL_FORCE_N",round(s["nominal_screen"]["working_thrust_estimate_N"],1),
       "NOMINAL_RATED_TARGET_N",round(s["nominal_screen"]["candidate_rated_thrust_with_service_factor_2_N"],1),
       "CONSERVATIVE_FORCE_N",round(s["conservative_screen"]["working_thrust_estimate_N"],1),
       "CONSERVATIVE_RATED_TARGET_N",round(s["conservative_screen"]["candidate_rated_thrust_with_service_factor_2_N"],1))
print("OUTPUTS",OUT_JSON,OUT_CSV,OUT_MD)
