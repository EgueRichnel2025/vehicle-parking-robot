#!/usr/bin/env python3
"""Preliminary weld, spring-clip and nesting-tolerance screen for V4 guide cassettes."""
from pathlib import Path
import csv
import json
import math

ROOT = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
V4_REPORT = ROOT / "cad/reports/robot/front_arm_twin_rail_captured_guide_study_v4.json"
OUT_JSON = ROOT / "simulation/results/front_arm_v4_cassette_joint_screen_v1.json"
OUT_CSV = ROOT / "simulation/results/front_arm_v4_cassette_joint_screen_v1.csv"
OUT_MD = ROOT / "docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v1.md"
v4 = json.loads(V4_REPORT.read_text(encoding="utf-8"))
assert v4["status"] == "validated_sampled_geometry"

# Screening assumptions. S355 is only a comparison proxy; no material is assigned in CAD.
Fy_host_MPa = 355.0
FOS_weld_screen = 2.0
tau_allow_MPa = Fy_host_MPa / math.sqrt(3.0) / FOS_weld_screen
throat_mm = 0.70
insert_density_kg_mm3 = 1.45e-6
inertial_accel_g = 20.0
clip_retention_factor = 4.0
backer_t = 1.0
backer_tol_mm = 0.05
liner_tol_mm = 0.05
weld_form_distortion_mm = 0.10
weld_length_mm = 62.0
mu_sensitivities = (0.15, 0.30)

reactions = {}
for item in v4["guide_reaction_screen"]:
    reactions[item["interface"]] = item["total_station_reaction_N_one_shoe_case"]
interfaces = {
    "I1": {"host_w": 76.0, "host_t": 4.5, "child_w": 60.0, "liner_t": 2.0,
           "nominal_clearance": 0.50, "bearing_width": 56.0},
    "I2": {"host_w": 60.0, "host_t": 4.0, "child_w": 47.0, "liner_t": 1.2,
           "nominal_clearance": 0.30, "bearing_width": 43.0},
    "I3": {"host_w": 47.0, "host_t": 4.5, "child_w": 34.0, "liner_t": 0.7,
           "nominal_clearance": 0.30, "bearing_width": 30.0},
}

def rhs_external_dim_tol(b_mm: float) -> float:
    return max(0.5, 0.01 * b_mm)

def standard_internal_dim_tol(host_w: float, host_t: float) -> float:
    return rhs_external_dim_tol(host_w) + 2.0 * (0.10 * host_t)

def clearance_standard_worst_case(spec: dict) -> dict:
    host_id = spec["host_w"] - 2.0 * spec["host_t"]
    id_tol = standard_internal_dim_tol(spec["host_w"], spec["host_t"])
    child_od_tol = rhs_external_dim_tol(spec["child_w"])
    c_dim = (id_tol + child_od_tol) / 2.0
    total = c_dim + backer_tol_mm + liner_tol_mm + weld_form_distortion_mm
    nominal = spec["nominal_clearance"]
    return {
        "host_internal_width_nominal_mm": host_id,
        "host_internal_dimension_tolerance_mm": id_tol,
        "child_external_dimension_tolerance_mm": child_od_tol,
        "radial_stack_from_RHS_dimensions_mm": c_dim,
        "backer_thickness_tolerance_mm": backer_tol_mm,
        "liner_thickness_tolerance_mm": liner_tol_mm,
        "assumed_post_weld_form_error_each_side_mm": weld_form_distortion_mm,
        "total_worst_case_each_side_mm": total,
        "nominal_clearance_mm": nominal,
        "minimum_clearance_standard_worst_case_mm": nominal - total,
        "maximum_clearance_standard_worst_case_mm": nominal + total,
        "risk": "interference_or_excessive_clearance" if nominal - total < 0 else "clearance_positive",
        "not_included": [
            "RHS concavity/convexity, corner radius and local flatness",
            "twist, straightness and axis parallelism",
            "coating thickness and corrosion protection",
            "thermal expansion and operating temperature",
            "local weld pull/distortion beyond assumed 0.10 mm",
            "actual supplier certificate and measurement uncertainty"
        ]
    }

def precision_clearance_budget(spec: dict) -> dict:
    host_internal_tol = 0.05
    child_external_tol = 0.05
    backer_tol = 0.03
    liner_tol = 0.03
    residual_form = 0.05
    total = (host_internal_tol + child_external_tol) / 2.0 + backer_tol + liner_tol + residual_form
    nominal = spec["nominal_clearance"]
    return {
        "host_internal_dimension_tolerance_mm": host_internal_tol,
        "child_external_dimension_tolerance_mm": child_external_tol,
        "backer_thickness_tolerance_mm": backer_tol,
        "liner_thickness_tolerance_mm": liner_tol,
        "post_weld_form_and_parallelism_residual_each_side_mm": residual_form,
        "total_worst_case_each_side_mm": total,
        "nominal_clearance_mm": nominal,
        "minimum_clearance_mm": nominal - total,
        "maximum_clearance_mm": nominal + total,
        "minimum_clearance_target_mm": 0.10,
        "status": "conditional_precision_route" if nominal - total >= 0.10 else "not_closed"
    }

# Screen the backer weld for tangential drag, not normal compression bearing.
weld_rows = []
for ident, spec in interfaces.items():
    reaction = reactions[ident]
    width = spec["bearing_width"]
    layouts = {
        "two_50mm_longitudinal_seams": 2.0 * 50.0,
        "two_62mm_longitudinal_seams": 2.0 * weld_length_mm,
        "full_62mm_carrier_perimeter": 2.0 * (weld_length_mm + width),
    }
    for mu in mu_sensitivities:
        drag = mu * reaction
        required_length = drag / (throat_mm * tau_allow_MPa)
        for layout, length in layouts.items():
            stress = drag / (throat_mm * length)
            weld_rows.append({
                "interface": ident,
                "station_reaction_one_rail_N": reaction,
                "load_case": f"friction_drag_mu_{mu:.2f}_movement_under_service_load_prohibited",
                "friction_coefficient_assumed": mu,
                "tangential_drag_N": drag,
                "weld_layout": layout,
                "effective_total_weld_length_mm": length,
                "effective_throat_mm": throat_mm,
                "effective_throat_area_mm2": throat_mm * length,
                "nominal_average_shear_MPa": stress,
                "comparison_allowable_shear_MPa": tau_allow_MPa,
                "utilization_vs_comparison": stress / tau_allow_MPa,
                "required_total_effective_weld_length_mm": required_length,
                "screen": "within_comparison_only" if stress <= tau_allow_MPa else "exceeds_comparison"
            })
    drag = 500.0
    length = layouts["two_50mm_longitudinal_seams"]
    stress = drag / (throat_mm * length)
    weld_rows.append({
        "interface": ident,
        "station_reaction_one_rail_N": reaction,
        "load_case": "500N_independent_lateral_motion_sensitivity_unloaded",
        "friction_coefficient_assumed": None,
        "tangential_drag_N": drag,
        "weld_layout": "two_50mm_longitudinal_seams",
        "effective_total_weld_length_mm": length,
        "effective_throat_mm": throat_mm,
        "effective_throat_area_mm2": throat_mm * length,
        "nominal_average_shear_MPa": stress,
        "comparison_allowable_shear_MPa": tau_allow_MPa,
        "utilization_vs_comparison": stress / tau_allow_MPa,
        "required_total_effective_weld_length_mm": drag / (throat_mm * tau_allow_MPa),
        "screen": "within_comparison_only" if stress <= tau_allow_MPa else "exceeds_comparison"
    })

# Spring clip sensitivity: two leaf-spring fingers in 301 half-hard strip.
max_insert = max(v4["cassette_groups"], key=lambda x: x["liner_volume_mm3"])
max_pad_volume = max_insert["liner_volume_mm3"]
max_pad_mass = max_pad_volume * insert_density_kg_mm3
inertial_load = max_pad_mass * inertial_accel_g * 9.80665
retention_design_load = inertial_load * clip_retention_factor
hook_load_each = retention_design_load / 2.0
E_spring_MPa = 193000.0
yield_301_half_hard_MPa = 758.0
spring_FOS = 2.0
spring_allowable_MPa = yield_301_half_hard_MPa / spring_FOS
spring_geometry = {
    "material_candidate": "301 stainless steel, 1/2 hard strip",
    "minimum_0_2pct_yield_MPa": yield_301_half_hard_MPa,
    "modulus_assumed_MPa": E_spring_MPa,
    "active_finger_length_mm": 20.0,
    "finger_width_mm": 14.0,
    "strip_thickness_mm": 0.50,
    "seated_pre_deflection_mm": 0.50,
    "maximum_release_deflection_mm": 0.80,
    "hook_width_mm": 2.0,
    "number_of_fingers": 2,
    "spring_FOS_against_yield": spring_FOS,
}

def cantilever_leaf(delta_mm: float) -> dict:
    b = spring_geometry["finger_width_mm"]
    t = spring_geometry["strip_thickness_mm"]
    L = spring_geometry["active_finger_length_mm"]
    force_n = delta_mm * E_spring_MPa * b * t**3 / (4.0 * L**3)
    stress_mpa = 1.5 * E_spring_MPa * t * delta_mm / (L**2)
    return {
        "deflection_mm": delta_mm,
        "force_per_finger_N": force_n,
        "total_two_finger_force_N": 2.0 * force_n,
        "maximum_root_bending_stress_MPa": stress_mpa,
        "allowable_yield_over_FOS_MPa": spring_allowable_MPa,
        "utilization_vs_yield_over_FOS": stress_mpa / spring_allowable_MPa,
        "yield_factor": yield_301_half_hard_MPa / stress_mpa,
        "screen": "within_elastic_comparison_only" if stress_mpa <= spring_allowable_MPa else "exceeds_elastic_comparison"
    }

spring_seated = cantilever_leaf(spring_geometry["seated_pre_deflection_mm"])
spring_release = cantilever_leaf(spring_geometry["maximum_release_deflection_mm"])
hook_bearing_area = spring_geometry["strip_thickness_mm"] * spring_geometry["hook_width_mm"]
hook_shear_stress = hook_load_each / hook_bearing_area
spring_results = {
    "maximum_insert_cassette_id": max_insert["cassette_id"],
    "maximum_insert_interface": max_insert["interface"],
    "maximum_insert_volume_mm3": max_pad_volume,
    "maximum_insert_mass_g": max_pad_mass * 1000.0,
    "handling_acceleration_g_assumed": inertial_accel_g,
    "insert_inertial_load_N": inertial_load,
    "retention_factor_assumed": clip_retention_factor,
    "retention_design_load_N": retention_design_load,
    "design_load_per_hook_N": hook_load_each,
    "hook_nominal_bearing_area_mm2": hook_bearing_area,
    "hook_average_bearing_stress_MPa": hook_shear_stress,
    "spring_geometry_candidate": spring_geometry,
    "seated_preload_case": spring_seated,
    "maximum_release_case": spring_release,
    "spring_preload_margin_over_hook_design_load": spring_seated["force_per_finger_N"] / hook_load_each,
    "limits": [
        "beam model ignores formed-root radius and local stress concentration",
        "no S-N curve, fatigue life or corrosion-assisted cracking assessment",
        "301 half-hard properties must be guaranteed by coil certificate",
        "hook shoulder/notch bearing, pull-through and accidental cam-out require separate geometry and proof test",
        "spring preload is not ultimate pull-out capacity; positive hook engagement carries the load"
    ]
}

tolerance_rows = []
for ident, spec in interfaces.items():
    standard = clearance_standard_worst_case(spec)
    precision = precision_clearance_budget(spec)
    tolerance_rows.append({
        "interface": ident,
        "nominal_clearance_mm": spec["nominal_clearance"],
        "standard_dimensional_worst_case_min_mm": standard["minimum_clearance_standard_worst_case_mm"],
        "standard_dimensional_worst_case_max_mm": standard["maximum_clearance_standard_worst_case_mm"],
        "standard_stack_total_each_side_mm": standard["total_worst_case_each_side_mm"],
        "precision_route_min_mm": precision["minimum_clearance_mm"],
        "precision_route_max_mm": precision["maximum_clearance_mm"],
        "precision_route_stack_each_side_mm": precision["total_worst_case_each_side_mm"],
        "precision_route_status": precision["status"],
    })

report = {
    "schema_version": "1.0",
    "study": "front_arm_v4_cassette_joint_screen_v1",
    "status": "preliminary_screen_only",
    "source_v4_report": str(V4_REPORT),
    "load_basis": {
        "corner_mass_kg": v4["load_basis"]["wheel_corner_mass_kg"],
        "measured": False,
        "load_factor": v4["load_basis"]["multiplier"],
        "one_shoe_load_N": v4["load_basis"]["one_shoe_full_corner_load_N"],
        "comparison_host_material": "S355 proxy only; actual RHS/backer grades are unassigned",
        "comparison_shear_allowable_MPa": tau_allow_MPa,
        "normal_service_station_reactions_are_compression_bearing_into_RHS": True
    },
    "weld_screen": {
        "backer_thickness_mm": backer_t,
        "effective_throat_assumed_mm": throat_mm,
        "weld_base_strength_proxy_MPa": Fy_host_MPa,
        "allowable_method": "S355 Fy / sqrt(3) / FOS2; screening comparator, not code design",
        "movement_under_loaded_vehicle": "PROHIBITED; friction-drag cases are fault/misuse sensitivities only",
        "rows": weld_rows,
        "interpretation": [
            "Normal service reaction should pass by direct compression/bearing of the backer against RHS wall, not by weld shear.",
            "Welds are screened for tangential drag, cassette peel/reversal and handling loads. Actual load sharing among pads and rails is unknown.",
            "Two 50 mm longitudinal beads do not pass the mu=0.30 under-load fault sensitivity for I1-I3; a full-perimeter seam passes the simple average-shear comparison but may cause distortion and is not a selected weld detail.",
            "Production weld must be detailed, qualified and inspected under the applicable welding code/WPS; throat, effective length, end returns, base-metal failure and fatigue remain open."
        ]
    },
    "spring_clip_screen": spring_results,
    "tolerance_stack": {
        "standard_reference": "EN 10219-2:2019 dimensional tolerances for cold-formed welded RHS; confirm actual supplier/product route",
        "standard_route_assumptions": {
            "external_dimension_tolerance": "±1% for dimensions under 100 mm, with a ±0.5 mm minimum",
            "wall_thickness_tolerance": "±10% for wall thickness <=5 mm",
            "backer_thickness_tolerance_mm_assumed": backer_tol_mm,
            "liner_thickness_tolerance_mm_assumed": liner_tol_mm,
            "post_weld_form_error_each_side_mm_assumed": weld_form_distortion_mm,
            "shape_deviation_not_included": True
        },
        "standard_route_rows": [{"interface": k, **clearance_standard_worst_case(interfaces[k])} for k in ("I1", "I2", "I3")],
        "precision_route_proposal": {
            "process": "finish-machine or grind guide interfaces after cassette welding; inspect assembled rail pairs",
            "requirements": {
                "host_internal_dimension_plus_minus_mm": 0.05,
                "child_external_dimension_plus_minus_mm": 0.05,
                "backer_thickness_plus_minus_mm": 0.03,
                "liner_thickness_plus_minus_mm": 0.03,
                "post_weld_form_parallelism_residual_each_side_mm": 0.05
            },
            "rows": [{"interface": k, **precision_clearance_budget(interfaces[k])} for k in ("I1", "I2", "I3")],
            "note": "Proposed process acceptance targets; not achieved supplier capabilities."
        },
        "summary_rows": tolerance_rows
    },
    "decisions": [
        "Do not release the current V4 clip geometry: 0.30 mm pieces and 1.4 mm hook ears are not defined as active elastic beams and no measurable engagement notch is present.",
        "Candidate clip: 301 stainless 1/2 hard, two 20 x 14 x 0.50 mm cantilever fingers, 0.50 mm seated deflection and 0.80 mm maximum release deflection; requires detailed latch geometry and proof testing.",
        "Keep 1.00 mm backer as packaging candidate only; weld detail and distortion require qualification.",
        "Standard RHS dimensional tolerances cannot guarantee 0.30-0.50 mm clearances; precision post-weld machining and measured inspection are required.",
        "No telescope movement while vehicle load is supported; lock the telescope mechanically before vehicle load is applied."
    ],
    "unresolved": [
        "Actual RHS/backer steel grades, filler metal, welding process and qualified WPS",
        "Weld throat, length, pitch, end returns, base-metal tear-out, local wall distortion and fatigue",
        "301 half-hard strip supply/certificate at 0.50 mm; formed geometry and residual stress",
        "Hook notch dimensions, shoulder bearing, pull-out, accidental release and cycle life",
        "Actual measured corner loads and load distribution across two rails/four guide faces",
        "Final machining capability, coating, parallelism, temperature, contamination and lubrication",
        "Representative prototype tests and engineering approval"
    ]
}

OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
OUT_MD.parent.mkdir(parents=True, exist_ok=True)
OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    fields = [
        "interface", "station_reaction_one_rail_N", "load_case", "friction_coefficient_assumed",
        "tangential_drag_N", "weld_layout", "effective_total_weld_length_mm",
        "effective_throat_mm", "effective_throat_area_mm2", "nominal_average_shear_MPa",
        "comparison_allowable_shear_MPa", "utilization_vs_comparison",
        "required_total_effective_weld_length_mm", "screen"
    ]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(weld_rows)

lines = [
    "# Pré-dimensionnement des jonctions de cassette V4 — V1",
    "",
    "Date : 14 décembre 2026",
    "",
    "**Statut : dépistage analytique préliminaire. Aucun cordon, clip ou tolérance n'est libéré pour fabrication.**",
    "",
    "## 1. Base de calcul et séparation des chemins d'effort",
    "",
    "Le modèle reprend la charge provisoire de 420 kg par coin × 1,5. Cette masse par coin n'est pas mesurée. Le cas défavorable de guidage suppose qu'un seul rail reprend toute la réaction de station :",
    "",
    "| Interface | Réaction totale d'une station |",
    "|---|---:|",
]
for ident in ("I1", "I2", "I3"):
    lines.append(f"| {ident} | {reactions[ident]/1000:.2f} kN |")
lines += [
    "",
    "La réaction normale de service doit passer par l'appui en compression de la tôle support de 1 mm contre la paroi du RHS. Le cordon ne doit pas être crédité comme chemin primaire de compression. La soudure est dépistée pour les efforts tangentiels, le décollement/reversal et les sollicitations de manutention. Tout déplacement du télescope sous charge véhicule reste interdit.",
    "",
    "Le comparateur de cisaillement utilisé est Fy(S355)/√3/FOS2 = %.1f MPa. S355 est uniquement un proxy : les nuances du RHS et de la tôle ne sont pas affectées." % tau_allow_MPa,
    "",
    "## 2. Soudures de la tôle support",
    "",
    "Hypothèses de sensibilité : gorge efficace a = 0,70 mm sur tôle de 1,00 mm, deux cordons longitudinaux, ou cordon périphérique. Ces hypothèses ne remplacent pas un calcul de code ni une qualification de procédé.",
    "",
    "| Interface | Charge tangentielle μ=0,15 | Longueur totale requise |",
    "|---|---:|---:|",
]
for ident in ("I1", "I2", "I3"):
    force = 0.15 * reactions[ident]
    req = force / (throat_mm * tau_allow_MPa)
    lines.append(f"| {ident} | {force/1000:.2f} kN | {req:.1f} mm |")
lines += [
    "",
    "| Interface | Charge tangentielle μ=0,30 | Longueur totale requise |",
    "|---|---:|---:|",
]
for ident in ("I1", "I2", "I3"):
    force = 0.30 * reactions[ident]
    req = force / (throat_mm * tau_allow_MPa)
    lines.append(f"| {ident} | {force/1000:.2f} kN | {req:.1f} mm |")
lines += [
    "",
    "Les deux cordons de 50 mm (100 mm cumulés) dépassent le comparateur pour μ=0,30 sur I1 et I2, mais le respectent dans ce modèle simplifié sur I3. Le périmètre complet de cassette donne davantage de longueur efficace dans le modèle de cisaillement moyen sur les trois interfaces, mais un cordon continu peut provoquer retrait, voilage et fermeture des jeux. Il n'est donc pas retenu comme détail de fabrication. Les résultats par disposition sont conservés dans le CSV et le JSON.",
    "",
    "Pour les assemblages en tôle d'acier d'épaisseur ≤5 mm, AWS D1.3/D1.3M:2025 est une référence possible si le procédé utilisé entre dans son champ (soudage à l'arc de tôle/strip). Elle ne qualifie pas un procédé laser. Le code comporte des clauses de conception, qualification de procédure, fabrication et inspection ; le détail définitif doit être choisi par l'ingénieur soudage en fonction du matériau réel.",
    "",
    "## 3. Clip à ressort : dépistage d'une géométrie candidate",
    "",
    "La géométrie V4 actuelle (bande de 0,30 mm et oreilles illustratives de 1,4 mm) ne définit ni longueur libre de poutre ni encoche d'accrochage mesurable. Elle ne peut donc pas être validée mécaniquement comme ressort.",
    "",
    "Le plus gros insert du tableau V4 pèse environ %.2f g avec ρ=1,45 g/cm³. Un choc de manutention hypothétique de %g g, multiplié par un facteur de retenue %.1f, conduit à %.2f N sur le clip, soit %.2f N par crochet." % (
        max_pad_mass*1000, inertial_accel_g, clip_retention_factor, retention_design_load, hook_load_each
    ),
    "",
    "Géométrie candidate de ressort feuille en 301 demi-dur :",
    "",
    "| Paramètre | Proposition |",
    "|---|---:|",
    "| Épaisseur | 0,50 mm |",
    "| Largeur de chaque doigt | 14 mm |",
    "| Longueur active en porte-à-faux | 20 mm |",
    "| Préflèche en position verrouillée | 0,50 mm |",
    "| Déflexion maximale pour libération | 0,80 mm |",
    "| Nombre de doigts | 2 |",
    "",
    "D'après le modèle de poutre encastrée à charge de bout, la précharge est %.2f N par doigt (%.2f N totale) et la contrainte à la préflèche maximale est %.1f MPa. Avec une limite conventionnelle de 2 sur la limite d'élasticité minimale annoncée de 758 MPa pour le 301 demi-dur, l'utilisation du comparateur vaut %.1f %%." % (
        spring_seated["force_per_finger_N"], spring_seated["total_two_finger_force_N"],
        spring_release["maximum_root_bending_stress_MPa"],
        100*spring_release["utilization_vs_yield_over_FOS"]
    ),
    "",
    "La force du ressort maintient les crochets engagés ; elle n'est pas la capacité ultime d'arrachement. Les crochets doivent reprendre l'inertie via un épaulement géométrique. Le calcul moyen de matage/cisaillement de 2 crochets de 2 × 0,50 mm donne %.2f MPa à la charge de retenue, mais l'arrachement de l'encoche, la flexion locale, le cam-out, les concentrations de contrainte et la fatigue restent inconnus." % hook_shear_stress,
    "",
    "La nuance 301 demi-dur est un candidat de matière, pas une désignation d'achat finale. Il faudra un certificat de bobine/lot à 0,50 mm, un rayon de formage, une procédure de découpe sans bavure et un essai de cycles. Le ressort ne doit pas être soudé dans son état écroui.",
    "",
    "## 4. Fermeture des tolérances",
    "",
    "Le jeu radial par face se calcule ainsi : (dimension interne hôte − dimension extérieure enfant)/2 − épaisseur support − épaisseur insert.",
    "",
    "Pour un approvisionnement RHS selon EN 10219-2:2019, l'exemple de tolérances repris ici est ±1 % (minimum ±0,5 mm) sur les dimensions extérieures sous 100 mm, et ±10 % sur l'épaisseur de paroi ≤5 mm. En ajoutant ±0,05 mm sur le support, ±0,05 mm sur l'insert et ±0,10 mm de déformation de soudage supposée par côté, le worst-case devient :",
    "",
    "| Interface | Jeu nominal | Jeu min. avec tolérances RHS | Jeu max. |",
    "|---|---:|---:|---:|",
]
for row in tolerance_rows:
    lines.append(f"| {row['interface']} | {row['nominal_clearance_mm']:.2f} mm | {row['standard_dimensional_worst_case_min_mm']:.2f} mm | {row['standard_dimensional_worst_case_max_mm']:.2f} mm |")
lines += [
    "",
    "Les jeux négatifs montrent que la tolérance dimensionnelle du RHS standard ne suffit pas. Les tolérances de forme EN 10219-2 (concavité/convexité, torsion, rectitude), les revêtements et la température ne sont même pas inclus dans ce worst-case ; ils aggraveraient le risque.",
    "",
    "### Route de précision proposée (non encore démontrée)",
    "",
    "| Contrôle après soudage | Tolérance cible |",
    "|---|---:|",
    "| Dimension interne de l'hôte | ±0,05 mm |",
    "| Dimension extérieure de l'enfant | ±0,05 mm |",
    "| Épaisseur de support | ±0,03 mm |",
    "| Épaisseur d'insert | ±0,03 mm |",
    "| Forme/parallélisme résiduel par côté | ±0,05 mm |",
    "",
    "Le worst-case radial total de cette route est %.2f mm. Les jeux obtenus sont :" % precision_clearance_budget(interfaces["I1"])["total_worst_case_each_side_mm"],
    "",
    "| Interface | Jeu min. route de précision | Jeu max. route de précision |",
    "|---|---:|---:|",
]
for row in tolerance_rows:
    lines.append(f"| {row['interface']} | {row['precision_route_min_mm']:.2f} mm | {row['precision_route_max_mm']:.2f} mm |")
lines += [
    "",
    "Cette route implique un usinage/rectification des surfaces de guidage après soudage, ou une méthode mesurée et contrôlée équivalente. Les valeurs sont des exigences proposées, pas des capacités fournisseurs garanties. Prévoir une inspection du couple hôte/enfant assemblé, sur plusieurs sections et sur toute la course. Un calage sélectif ne peut être introduit qu'avec une conception de cales prévue à cet effet.",
    "",
    "## 5. Décisions et points bloquants",
    "",
    "1. Ne pas libérer la géométrie actuelle du clip V4 : le ressort et son engagement ne sont pas définis.",
    "2. Développer un clip deux doigts en 301 demi-dur, 0,50 × 14 × 20 mm, avec 0,50 mm de préflèche et 0,80 mm de course de libération ; créer les encoches et l'épaulement anti-arrachement.",
    "3. Ne pas imposer un cordon périphérique continu avant une maquette soudée et une mesure de distortion ; vérifier le cisaillement, le pelage, l'arrachement de paroi, la fatigue et l'inspection.",
    "4. Exiger une fabrication de précision post-soudage ; l'approvisionnement RHS EN 10219 seul ne ferme pas les jeux.",
    "5. Mesurer la charge réelle aux coins du véhicule, confirmer le partage entre rails et faces et interdire par interverrouillage tout déplacement sous charge.",
    "",
    "## 6. Références",
    "",
    "- AWS D1.3/D1.3M:2025, Structural Welding Code—Sheet Steel : https://pubs.aws.org/p/2316/d13d13m2025-structural-welding-code-sheet-steel",
    "- AWS D1.3/D1.3M:2025, scope PDF : https://pubs.aws.org/Download_PDFS/D1.3-D1.3M-2025-PV.pdf",
    "- EN 10219-2:2019, dimensions et tolérances RHS (aperçu de la table 2) : https://standards.iteh.ai/catalog/standards/cen/073cb87d-d24a-4cde-b626-79d9b01cb537/en-10219-2-2019",
    "- Type 301, propriétés 1/2-hard : https://www.ess-steel.com/docs/301-stainless-steel_data-sheet.pdf",
    "- 301 Full Hard, AMS 5519 datasheet : https://www.upmet.com/sites/default/files/products/datasheet/301-fh-datasheet.pdf",
    "",
    "## 7. Livrables",
    "",
    "- Script : simulation/experiments/mechanical-design/front_arm_v4_cassette_joint_screen_v1.py",
    "- JSON : simulation/results/front_arm_v4_cassette_joint_screen_v1.json",
    "- CSV : simulation/results/front_arm_v4_cassette_joint_screen_v1.csv",
    "- Note : docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v1.md",
    "",
    "**Aucun dimensionnement de cette note n'autorise la fabrication ou le levage d'un véhicule.**",
]
OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

assert set(reactions) == {"I1", "I2", "I3"}
assert len(weld_rows) == 21
assert spring_release["maximum_root_bending_stress_MPa"] < spring_allowable_MPa
assert spring_seated["total_two_finger_force_N"] >= retention_design_load
assert all(x["minimum_clearance_standard_worst_case_mm"] < 0 for x in report["tolerance_stack"]["standard_route_rows"])
assert all(x["minimum_clearance_mm"] >= 0.10 for x in report["tolerance_stack"]["precision_route_proposal"]["rows"])
print("WELD_ROWS", len(weld_rows))
print("WELD_ALLOWABLE_SHEAR_MPA", round(tau_allow_MPa, 2))
for row in report["tolerance_stack"]["summary_rows"]:
    print("TOLERANCE", row["interface"], "EN10219_MIN", round(row["standard_dimensional_worst_case_min_mm"], 3),
          "PRECISION_MIN", round(row["precision_route_min_mm"], 3))
print("MAX_INSERT_MASS_G", round(max_pad_mass * 1000, 3))
print("CLIP_PRELOAD_N", round(spring_seated["total_two_finger_force_N"], 2),
      "CLIP_RELEASE_FORCE_N", round(spring_release["total_two_finger_force_N"], 2),
      "CLIP_RELEASE_STRESS_MPA", round(spring_release["maximum_root_bending_stress_MPa"], 1),
      "CLIP_RELEASE_UTILIZATION", round(100*spring_release["utilization_vs_yield_over_FOS"], 1))
print("OUTPUTS", OUT_JSON, OUT_CSV, OUT_MD)
