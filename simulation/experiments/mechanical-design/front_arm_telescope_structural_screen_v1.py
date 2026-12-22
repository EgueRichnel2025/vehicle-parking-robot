#!/usr/bin/env python3
"""Preliminary structural screen for the four-stage front-arm telescope V5."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
OUT_JSON = ROOT / "simulation/results/front_arm_telescope_structural_screen_v1.json"
OUT_CSV = ROOT / "simulation/results/front_arm_telescope_structural_screen_v1.csv"
OUT_MD = ROOT / "docs/mechanical/front-arm-telescope-structural-screen-v1.md"

# Existing project load assumption from docs/mechanical/cad-aligned-wheel-lift-dynamics-v10.md.
WHEEL_CORNER_MASS_KG = 420.0
SUPPORTS_PER_WHEEL = 2
LOAD_AMPLIFICATION = 1.5  # screening multiplier only; not a qualified standard factor
G = 9.80665

# Comparison material only. V5 CAD has no assigned structural material.
E_MPA = 210_000.0
FY_MPA = 355.0
MATERIAL_NAME = "S355 steel benchmark (assumed only)"
MATERIAL_SAFETY_FACTOR = 2.0
ALLOWABLE_BENDING_MPA = FY_MPA / MATERIAL_SAFETY_FACTOR
DEFLECTION_RATIO = 250.0  # L/250 screen; internal criterion, not code compliance
DENSITY_KG_M3 = 7850.0

# Dimensions from the V5 builder and section origins from its telescopic keyframes.
SECTIONS = [
    {"name": "Base", "width_mm": 54.0, "height_mm": 16.0, "wall_mm": 2.0, "root_to_load_mm": 563.897, "start_x_mm": 0.0},
    {"name": "Stage_1", "width_mm": 46.0, "height_mm": 12.0, "wall_mm": 1.6, "root_to_load_mm": 437.897, "start_x_mm": -126.0},
    {"name": "Stage_2", "width_mm": 38.0, "height_mm": 9.0, "wall_mm": 1.4, "root_to_load_mm": 311.897, "start_x_mm": -252.0},
    {"name": "Stage_3", "width_mm": 30.0, "height_mm": 6.0, "wall_mm": 1.2, "root_to_load_mm": 185.897, "start_x_mm": -378.0},
]

# Candidate closed RHS sizes. Successive members have nominal 1 mm clearance per face.
# These sizes are analytical alternatives only; they have not been placed into Blender.
RHS_CANDIDATE = [
    {"name": "Base", "width_mm": 60.0, "height_mm": 86.0, "wall_mm": 4.0, "root_to_load_mm": 563.897, "start_x_mm": 0.0},
    {"name": "Stage_1", "width_mm": 50.0, "height_mm": 76.0, "wall_mm": 3.5, "root_to_load_mm": 437.897, "start_x_mm": -126.0},
    {"name": "Stage_2", "width_mm": 41.0, "height_mm": 67.0, "wall_mm": 3.2, "root_to_load_mm": 311.897, "start_x_mm": -252.0},
    {"name": "Stage_3", "width_mm": 32.5, "height_mm": 58.5, "wall_mm": 3.0, "root_to_load_mm": 185.897, "start_x_mm": -378.0},
]

# More compact closed RHS alternative. It fits nominally with 1 mm clearance per face,
# but only passes the equal-share beam screen; it does not tolerate one shoe taking the
# full wheel-corner load at the same 1.5 multiplier.
RHS_COMPACT = [
    {"name": "Base", "width_mm": 54.0, "height_mm": 70.0, "wall_mm": 4.0, "root_to_load_mm": 563.897, "start_x_mm": 0.0},
    {"name": "Stage_1", "width_mm": 44.0, "height_mm": 60.0, "wall_mm": 3.0, "root_to_load_mm": 437.897, "start_x_mm": -126.0},
    {"name": "Stage_2", "width_mm": 36.0, "height_mm": 52.0, "wall_mm": 2.5, "root_to_load_mm": 311.897, "start_x_mm": -252.0},
    {"name": "Stage_3", "width_mm": 29.0, "height_mm": 45.0, "wall_mm": 2.5, "root_to_load_mm": 185.897, "start_x_mm": -378.0},
]


def u_channel_properties(width: float, height: float, t: float) -> dict:
    """Simple U channel, bottom plate plus two vertical webs."""
    if min(width, height, t) <= 0 or width <= 2*t or height <= t:
        raise ValueError("Invalid U-channel dimensions")
    a0 = width*t
    z0 = t/2
    aw = t*(height-t)
    zw = t+(height-t)/2
    area = a0+2*aw
    zbar = (a0*z0+2*aw*zw)/area
    iy = (
        width*t**3/12 + a0*(z0-zbar)**2
        + 2*(t*(height-t)**3/12 + aw*(zw-zbar)**2)
    )
    w_top = iy/(height-zbar)
    w_bottom = iy/zbar
    return {
        "area_mm2": area, "centroid_from_bottom_mm": zbar,
        "I_y_mm4": iy, "W_top_mm3": w_top,
        "W_bottom_mm3": w_bottom, "W_min_mm3": min(w_top,w_bottom),
    }


def rhs_properties(width: float, height: float, t: float) -> dict:
    """Ideal sharp-corner RHS; corner radii, seams and local details omitted."""
    if min(width, height, t) <= 0 or width <= 2*t or height <= 2*t:
        raise ValueError("Invalid RHS dimensions")
    area = width*height-(width-2*t)*(height-2*t)
    iy = (width*height**3-(width-2*t)*(height-2*t)**3)/12
    w = iy/(height/2)
    return {
        "area_mm2": area, "centroid_from_bottom_mm": height/2,
        "I_y_mm4": iy, "W_top_mm3": w, "W_bottom_mm3": w,
        "W_min_mm3": w, "inner_width_mm": width-2*t,
        "inner_height_mm": height-2*t,
    }


def cantilever_screen(load_n: float, lever_mm: float, props: dict) -> dict:
    moment_nmm = load_n*lever_mm
    stress_mpa = moment_nmm/props["W_min_mm3"]
    delta_mm = load_n*lever_mm**3/(3*E_MPA*props["I_y_mm4"])
    limit_mm = lever_mm/DEFLECTION_RATIO
    return {
        "tip_load_N": load_n, "lever_mm": lever_mm,
        "root_moment_Nm": moment_nmm/1000,
        "bending_stress_MPa": stress_mpa,
        "yield_utilization": stress_mpa/FY_MPA,
        "utilization_vs_allowable": stress_mpa/ALLOWABLE_BENDING_MPA,
        "yield_factor_actual": FY_MPA/stress_mpa if stress_mpa else None,
        "tip_deflection_mm_single_member": delta_mm,
        "deflection_limit_mm_L_over_250": limit_mm,
        "deflection_utilization": delta_mm/limit_mm,
        "required_W_mm3_for_allowable": moment_nmm/ALLOWABLE_BENDING_MPA,
        "required_I_mm4_for_L_over_250": load_n*lever_mm**3/(3*E_MPA*limit_mm),
    }


def profile_mass_kg(area_mm2: float, length_mm: float=186.0) -> float:
    return area_mm2*length_mm*1e-9*DENSITY_KG_M3


curb_lb_range = (2725.0, 2868.0)
lb_to_kg = 0.45359237
curb_kg_range = tuple(x*lb_to_kg for x in curb_lb_range)
curb_average_wheel_kg_range = tuple(x/4 for x in curb_kg_range)
wheel_corner_force_n = WHEEL_CORNER_MASS_KG*G
static_per_support_n = wheel_corner_force_n/SUPPORTS_PER_WHEEL
design_per_support_n = static_per_support_n*LOAD_AMPLIFICATION
single_support_design_n = wheel_corner_force_n*LOAD_AMPLIFICATION
loads = {
    "equal_two_supports_static": static_per_support_n,
    "equal_two_supports_x1_5": design_per_support_n,
    "one_support_carries_full_corner_x1_5": single_support_design_n,
}

profile_rows = []
for profile_type, specs, fn in [
    ("current_V5_open_U", SECTIONS, u_channel_properties),
    ("candidate_closed_RHS_86mm", RHS_CANDIDATE, rhs_properties),
    ("candidate_closed_RHS_70mm", RHS_COMPACT, rhs_properties),
]:
    for spec in specs:
        props = fn(spec["width_mm"], spec["height_mm"], spec["wall_mm"])
        row = {
            "profile_type": profile_type, "section": spec["name"],
            "width_mm": spec["width_mm"], "height_mm": spec["height_mm"],
            "wall_mm": spec["wall_mm"], "length_mm": 186.0,
            "root_to_load_mm": spec["root_to_load_mm"],
            **props, "profile_mass_kg": profile_mass_kg(props["area_mm2"]),
        }
        for load_name, load_n in loads.items():
            for key, value in cantilever_screen(load_n, spec["root_to_load_mm"], props).items():
                row[f"{load_name}__{key}"] = value
        profile_rows.append(row)

nesting = []
for host, child in zip(RHS_CANDIDATE, RHS_CANDIDATE[1:]):
    inner_w = host["width_mm"]-2*host["wall_mm"]
    inner_h = host["height_mm"]-2*host["wall_mm"]
    clear_w = (inner_w-child["width_mm"])/2
    clear_h = (inner_h-child["height_mm"])/2
    nesting.append({
        "host": host["name"], "child": child["name"],
        "host_inner_width_mm": inner_w, "child_outer_width_mm": child["width_mm"],
        "clearance_per_side_mm": clear_w,
        "host_inner_height_mm": inner_h, "child_outer_height_mm": child["height_mm"],
        "clearance_per_vertical_face_mm": clear_h,
        "geometrically_nested": clear_w > 0 and clear_h > 0,
    })

nesting_compact = []
for host, child in zip(RHS_COMPACT, RHS_COMPACT[1:]):
    inner_w = host["width_mm"]-2*host["wall_mm"]
    inner_h = host["height_mm"]-2*host["wall_mm"]
    clear_w = (inner_w-child["width_mm"])/2
    clear_h = (inner_h-child["height_mm"])/2
    nesting_compact.append({
        "host": host["name"], "child": child["name"],
        "host_inner_width_mm": inner_w, "child_outer_width_mm": child["width_mm"],
        "clearance_per_side_mm": clear_w,
        "host_inner_height_mm": inner_h, "child_outer_height_mm": child["height_mm"],
        "clearance_per_vertical_face_mm": clear_h,
        "geometrically_nested": clear_w > 0 and clear_h > 0,
    })

# Guide-pad couple screen: the bending moment is reacted by opposite forces at the
# two longitudinal guide stations. V5 nominal station spacing is 34 mm; with 60 mm
# overlap and 18 mm-long pads, 42 mm is the theoretical maximum centre spacing.
GUIDE_PAD_LENGTH_MM = 18.0
GUIDE_PAD_WIDTH_MM = 14.0
GUIDE_PAD_AREA_MM2 = GUIDE_PAD_LENGTH_MM*GUIDE_PAD_WIDTH_MM
GUIDE_STATION_SPACINGS_MM = [34.0, 42.0]
GUIDE_INTERFACES = [
    {"interface":"I1 Base/Stage_1","lever_mm":563.897},
    {"interface":"I2 Stage_1/Stage_2","lever_mm":437.897},
    {"interface":"I3 Stage_2/Stage_3","lever_mm":311.897},
]
guide_reaction_rows = []
for interface in GUIDE_INTERFACES:
    for spacing in GUIDE_STATION_SPACINGS_MM:
        for load_name, load_n in [
            ("equal_two_shoes_x1_5", design_per_support_n),
            ("one_shoe_full_corner_x1_5", single_support_design_n),
        ]:
            moment_nmm = load_n*interface["lever_mm"]
            reaction_n = moment_nmm/spacing
            pressure_mpa = reaction_n/GUIDE_PAD_AREA_MM2
            guide_reaction_rows.append({
                "interface":interface["interface"],
                "lever_mm":interface["lever_mm"],
                "station_spacing_mm":spacing,
                "load_case":load_name,
                "shoe_load_N":load_n,
                "root_moment_Nm":moment_nmm/1000,
                "opposed_station_reaction_N":reaction_n,
                "single_floor_pad_bearing_area_mm2":GUIDE_PAD_AREA_MM2,
                "average_bearing_pressure_MPa_if_one_floor_pad_takes_reaction":pressure_mpa,
                "required_area_mm2_at_5MPa":reaction_n/5.0,
                "required_area_mm2_at_10MPa":reaction_n/10.0,
                "required_area_mm2_at_20MPa":reaction_n/20.0,
                "note":"ideal static couple only; assumes positive capture can provide both reaction directions",
            })

contact_area_mm2 = 70*50
friction_rows = []
for mu in (0.30, 0.40, 0.60):
    normal_n = design_per_support_n/mu
    friction_rows.append({
        "assumed_mu": mu,
        "vertical_load_per_shoe_N": design_per_support_n,
        "normal_clamp_force_N": normal_n,
        "average_normal_pressure_MPa_over_full_patch": normal_n/contact_area_mm2,
        "average_vertical_shear_MPa_over_full_patch": design_per_support_n/contact_area_mm2,
    })

current_u = [r for r in profile_rows if r["profile_type"]=="current_V5_open_U"]
rhs = [r for r in profile_rows if r["profile_type"]=="candidate_closed_RHS_86mm"]
rhs_compact = [r for r in profile_rows if r["profile_type"]=="candidate_closed_RHS_70mm"]
current_mass = sum(profile_mass_kg(u_channel_properties(s["width_mm"],s["height_mm"],s["wall_mm"])["area_mm2"]) for s in SECTIONS)
rhs_mass = sum(profile_mass_kg(rhs_properties(s["width_mm"],s["height_mm"],s["wall_mm"])["area_mm2"]) for s in RHS_CANDIDATE)
rhs_compact_mass = sum(profile_mass_kg(rhs_properties(s["width_mm"],s["height_mm"],s["wall_mm"])["area_mm2"]) for s in RHS_COMPACT)

report = {
    "schema_version": "1.0",
    "status": "structural_screen_redesign_required",
    "scope": "Preliminary analytical screen only; not FEA, not code-compliant and not a vehicle-lifting safety validation.",
    "load_basis": {
        "source_project_file": "docs/mechanical/cad-aligned-wheel-lift-dynamics-v10.md",
        "wheel_corner_mass_kg": WHEEL_CORNER_MASS_KG,
        "wheel_corner_mass_status": "provisional simulation assumption, not a measured vehicle corner load",
        "supports_per_wheel": SUPPORTS_PER_WHEEL,
        "load_amplification": LOAD_AMPLIFICATION,
        "load_amplification_status": "screening multiplier only, not a qualified dynamic factor",
        "corner_force_N": wheel_corner_force_n,
        "static_load_per_support_N_equal_share": static_per_support_n,
        "design_load_per_support_N_equal_share_x1_5": design_per_support_n,
        "design_load_if_one_support_takes_full_corner_N_x1_5": single_support_design_n,
        "published_2025_Elantra_curb_weight_range_lb": list(curb_lb_range),
        "published_2025_Elantra_curb_weight_range_kg": list(curb_kg_range),
        "equal_average_curb_mass_per_wheel_kg": list(curb_average_wheel_kg_range),
        "420kg_corner_mass_over_upper_equal_average_ratio": WHEEL_CORNER_MASS_KG/curb_average_wheel_kg_range[1],
        "curb_weight_source": "Hyundai USA 2025 Elantra model page",
        "vehicle_specific_GVWR_GAWR": "not assumed; read certification label on the actual vehicle",
    },
    "material_benchmark": {
        "name": MATERIAL_NAME, "E_MPa": E_MPA, "yield_strength_MPa": FY_MPA,
        "material_safety_factor": MATERIAL_SAFETY_FACTOR,
        "allowable_bending_stress_MPa": ALLOWABLE_BENDING_MPA,
        "status": "comparison assumption only; V5 CAD has no assigned structural material",
    },
    "method": {
        "section_axis": "arm axis X; vertical load bends about local Y",
        "lever_lengths_mm": {s["name"]:s["root_to_load_mm"] for s in SECTIONS},
        "beam_model": "each section screened as an isolated cantilever with full shoe load at its distal end; not the coupled nested-beam solution",
        "deflection_screen": "single-member cantilever tip deflection compared with L/250; internal criterion only",
        "excluded": [
            "coupled guide-pad reactions and actual nested-beam load transfer",
            "torsion, warping and open-section distortion",
            "local/distortional buckling, fatigue, welds, holes and stress concentrations",
            "POM pad compression, creep, wear and local bearing",
            "lock-pin shear/bearing because telescope axial thrust and lock load path are undefined",
            "real friction coefficient, tire deformation, contact area and measured axle/corner loads",
        ],
    },
    "current_V5_open_U": current_u,
    "candidate_closed_RHS_86mm": rhs,
    "candidate_RHS_86mm_nesting": nesting,
    "candidate_closed_RHS_70mm": rhs_compact,
    "candidate_RHS_70mm_nesting": nesting_compact,
    "mass_comparison": {
        "current_U_profiles_per_arm_kg": current_mass,
        "candidate_RHS_70mm_profiles_per_arm_kg": rhs_compact_mass,
        "candidate_RHS_86mm_profiles_per_arm_kg": rhs_mass,
        "candidate_RHS_70mm_all_eight_arms_kg": rhs_compact_mass*8,
        "candidate_RHS_86mm_all_eight_arms_kg": rhs_mass*8,
        "current_U_all_eight_arms_kg": current_mass*8,
        "mass_ratio_RHS_70mm_over_current_U": rhs_compact_mass/current_mass,
        "mass_ratio_RHS_86mm_over_current_U": rhs_mass/current_mass,
        "scope": "four 186 mm profiles per arm only; excludes guides, fasteners, terminal and actuators",
    },
    "tire_sidewall_friction_sensitivity": {
        "projected_pad_area_mm2": contact_area_mm2,
        "cases": friction_rows,
        "relation": "ideal Coulomb sensitivity F_vertical <= mu * F_normal; no mu or tire-pressure limit selected",
    },
    "guide_pad_reaction_screen": {
        "nominal_V5_station_spacing_mm":34.0,
        "theoretical_max_station_spacing_mm_with_60mm_overlap_and_18mm_pads":42.0,
        "POM_floor_pad_footprint_mm":[18.0,14.0],
        "POM_floor_pad_area_mm2":GUIDE_PAD_AREA_MM2,
        "assumption":"two opposing guide stations react the bending moment as an ideal force couple; this assumes a captured guide with both reaction directions available",
        "cases":guide_reaction_rows,
        "material_limit_not_selected":True,
        "important_gap":"The current open U-channel model has no explicit full-length upper anti-lift cover or defined opposed bearing surfaces. The calculated couple reactions are therefore a demand estimate, not evidence that the current CAD provides a valid load path.",
    },
    "decisions": [
        "Do not treat the V5 open U profiles as load-bearing or fabrication-ready.",
        "The isolated-member screen shows the current sections exceed the S355/FOS2 comparison allowable by very large factors.",
        "The 70 mm RHS alternative passes the equal-share beam screen but fails the one-support full-corner case; it depends on reliable two-shoe load sharing.",
        "The 86 mm RHS alternative passes the isolated bending screen in both defined load cases, but leaves only 4 mm to the nominal 90 mm envelope and is not packaged.",
        "The idealised guide-couple screen demands 28.3 to 51.2 kN per station at the nominal 34 mm spacing for the equal-share case; a single 18 x 14 mm floor pad per station would see 112 to 203 MPa average bearing pressure. At the theoretical 42 mm spacing, this remains 91 to 165 MPa.",
        "These are demand estimates, not POM allowables. The current open U-channel has no explicit opposed anti-lift bearing path or closed capture in the V5 builder; moment-couple restraint is not physically defined.",
        "Rebuild the load path as a deeper closed section, twin-rail or truss architecture and analyse guide reactions, torsion, local buckling and real fits before updating production CAD.",
        "Obtain actual vehicle certification-label GVWR/GAWR and measured axle/corner loads before freezing design loads.",
    ],
}

OUT_JSON.parent.mkdir(parents=True,exist_ok=True)
OUT_JSON.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
csv_fields = sorted({key for row in profile_rows for key in row})
with OUT_CSV.open("w",newline="",encoding="utf-8") as f:
    writer=csv.DictWriter(f,fieldnames=csv_fields)
    writer.writeheader()
    writer.writerows(profile_rows)

def fmt(x,d=1):
    return f"{x:,.{d}f}"

lines = [
"# Pré-étude structurelle du bras télescopique V5 — V1",
"",
"**Statut :** dépistage défavorable pour les profils U actuels. Un profil RHS fermé est comparé, mais son intégration géométrique n'est pas validée.",
"",
"## 1. Base de charge",
"",
f"Le modèle dynamique V10 du dépôt utilise une masse provisoire de **{WHEEL_CORNER_MASS_KG:.0f} kg par roue**. Avec deux semelles par roue, le partage égal donne {fmt(static_per_support_n/1000,3)} kN par semelle en statique. Le dépistage applique un multiplicateur provisoire de {LOAD_AMPLIFICATION:.1f}, soit **{fmt(design_per_support_n/1000,3)} kN par bras**. Le cas où une seule semelle reprend toute la charge du coin de roue donne **{fmt(single_support_design_n/1000,3)} kN**.",
f"La plage officielle Hyundai 2025 de 2 725–2 868 lb correspond à {curb_kg_range[0]:.0f}–{curb_kg_range[1]:.0f} kg à vide, soit {curb_average_wheel_kg_range[0]:.0f}–{curb_average_wheel_kg_range[1]:.0f} kg par roue en simple moyenne uniforme. Les 420 kg du modèle correspondent à {WHEEL_CORNER_MASS_KG/curb_average_wheel_kg_range[1]:.2f} fois la moyenne par roue à vide haute; cela constitue une hypothèse de coin chargé, pas une mesure réelle.",
"",
"Cette hypothèse de 420 kg n'est pas une mesure du véhicule. Hyundai publie une plage de masse à vide de 2 725 à 2 868 lb pour la gamme Elantra 2025. Les valeurs GVWR/GAWR exactes doivent être lues sur l'étiquette de certification de la voiture réelle.",
"",
"## 2. Hypothèses",
"",
f"Matériau de comparaison : {MATERIAL_NAME}, E = {E_MPA/1000:.0f} GPa, limite d'élasticité supposée {FY_MPA:.0f} MPa. Avec FOS = {MATERIAL_SAFETY_FACTOR:.1f}, la contrainte admissible de dépistage est {ALLOWABLE_BENDING_MPA:.1f} MPa. Chaque section est étudiée isolément comme une poutre encastrée, avec la charge au terminal. La flèche est comparée à L/250, critère interne et non prescription réglementaire.",
"",
"Les profils Blender ne possèdent pas de nuance d'acier définie. Le nom graphique « alloy » ne constitue pas une spécification matériau.",
"",
"## 3. Profils U V5 actuels",
"",
"| Section | U (largeur × hauteur × épaisseur, mm) | I_y (mm⁴) | W_min (mm³) | Levier (mm) | σ à 3,09 kN (MPa) | Flèche isolée (mm) |",
"|---|---:|---:|---:|---:|---:|---:|",
]
for r in current_u:
    lines.append(
        f"| {r['section']} | {r['width_mm']:.1f} × {r['height_mm']:.1f} × {r['wall_mm']:.1f} | "
        f"{fmt(r['I_y_mm4'])} | {fmt(r['W_min_mm3'])} | {r['root_to_load_mm']:.1f} | "
        f"{fmt(r['equal_two_supports_x1_5__bending_stress_MPa'])} | "
        f"{fmt(r['equal_two_supports_x1_5__tip_deflection_mm_single_member'])} |"
    )
lines += [
"",
f"La contrainte maximale du dépistage atteint {fmt(max(r['equal_two_supports_x1_5__bending_stress_MPa'] for r in current_u))} MPa, contre {ALLOWABLE_BENDING_MPA:.1f} MPa de comparaison S355/FOS2. Les profils U actuels sont donc rejetés comme structure porteuse dans cette enveloppe de charge. Le calcul ne capture pas leur torsion et gauchissement, qui peuvent aggraver le comportement.",
"",
"## 4. Comparaison RHS fermé emboîté",
"",
"| Section | RHS extérieur (l × h × t, mm) | Jeu mini nominal (mm/face) | I_y (mm⁴) | W (mm³) | σ à 3,09 kN (MPa) | σ si une semelle porte tout (MPa) | Masse/profil 186 mm (kg) |",
"|---|---:|---:|---:|---:|---:|---:|---:|",
]
for r in rhs:
    n = next((x for x in nesting if x["child"]==r["section"]),None)
    clear = "—" if n is None else f"{min(n['clearance_per_side_mm'],n['clearance_per_vertical_face_mm']):.2f}"
    lines.append(
        f"| {r['section']} | {r['width_mm']:.1f} × {r['height_mm']:.1f} × {r['wall_mm']:.1f} | {clear} | "
        f"{fmt(r['I_y_mm4'])} | {fmt(r['W_min_mm3'])} | "
        f"{fmt(r['equal_two_supports_x1_5__bending_stress_MPa'])} | "
        f"{fmt(r['one_support_carries_full_corner_x1_5__bending_stress_MPa'])} | {r['profile_mass_kg']:.3f} |"
    )
lines += [
"",
"## 5. Alternative RHS compact — hauteur 70 mm",
"",
"| Section | RHS extérieur (l × h × t, mm) | Jeu mini nominal (mm/face) | σ à 3,09 kN (MPa) | σ si une semelle porte tout (MPa) | Flèche isolée à 3,09 kN (mm) | Masse/profil 186 mm (kg) |",
"|---|---:|---:|---:|---:|---:|---:|",
]
for r in rhs_compact:
    n = next((x for x in nesting_compact if x["child"]==r["section"]),None)
    clear = "—" if n is None else f"{min(n['clearance_per_side_mm'],n['clearance_per_vertical_face_mm']):.2f}"
    lines.append(
        f"| {r['section']} | {r['width_mm']:.1f} × {r['height_mm']:.1f} × {r['wall_mm']:.1f} | {clear} | "
        f"{fmt(r['equal_two_supports_x1_5__bending_stress_MPa'])} | "
        f"{fmt(r['one_support_carries_full_corner_x1_5__bending_stress_MPa'])} | "
        f"{fmt(r['equal_two_supports_x1_5__tip_deflection_mm_single_member'])} | {r['profile_mass_kg']:.3f} |"
    )
lines += [
"",
f"Cette variante conserve une hauteur extérieure maximale de 70 mm et laisse donc 20 mm avant le gabarit nominal de 90 mm. Elle passe le cas de partage égal dans ce calcul de flexion simplifié (contrainte maximale {fmt(max(r['equal_two_supports_x1_5__bending_stress_MPa'] for r in rhs_compact))} MPa). Elle échoue toutefois au cas où une seule semelle reprend le coin de roue (contrainte maximale {fmt(max(r['one_support_carries_full_corner_x1_5__bending_stress_MPa'] for r in rhs_compact))} MPa). La masse des seuls profils est {rhs_compact_mass:.2f} kg par bras ({rhs_compact_mass*8:.1f} kg pour huit bras).",
"",
"Le 70 mm RHS est donc un candidat conditionnel à un partage fiable et vérifiable entre les deux semelles, pas une structure robuste à une perte de contact.",
"",
]
lines += [
"",
f"Le premier candidat RHS 86 mm possède lui aussi un jeu nominal positif de 1,00 à 1,05 mm par face. Sa masse de profils est de {rhs_mass:.2f} kg par bras contre {current_mass:.2f} kg pour les U actuels. Il améliore la flexion mais fait 86 mm de haut pour un gabarit robot nominal de 90 mm : les patins, fixations, terminal, câbles et tolérances ne rentrent pas encore dans le bilan.",
"",
"## 6. Réactions des patins de guidage — deuxième point bloquant",
"",
"Pour réagir le moment du bras, deux stations longitudinales opposées doivent former un couple. La V5 place les centres à 34 mm. Avec un recouvrement de 60 mm et des patins de 18 mm, l’écartement maximal théorique des centres est 42 mm. Chaque patin inférieur mesure 18 × 14 mm, soit 252 mm².",
"",
"| Interface | Charge | Réaction par station à 34 mm (kN) | Pression sur 252 mm² (MPa) | Pression à 42 mm (MPa) |",
"|---|---|---:|---:|---:|",
]
for ident, lever in [('I1 Base/Stage_1',563.897),('I2 Stage_1/Stage_2',437.897),('I3 Stage_2/Stage_3',311.897)]:
    vals=[]
    for spacing in (34.0,42.0):
        reaction=design_per_support_n*lever/spacing
        vals.append(reaction/GUIDE_PAD_AREA_MM2)
    lines.append(f"| {ident} | 3,089 kN | {design_per_support_n*lever/34/1000:.2f} | {vals[0]:.1f} | {vals[1]:.1f} |")
lines += [
"",
"Ces pressions sont des demandes idéales calculées en supposant qu’un seul patin de fond de chaque station reprend la réaction. Elles ne sont pas comparées à une limite POM, car le grade, la durée, la température, la vitesse et la lubrification du POM ne sont pas définis. Les surfaces requises pour réduire la pression, les charges de perte de partage et les autres cas figurent dans le JSON.",
"",
"Point d’architecture : le profil U est ouvert vers le haut. Le constructeur V5 ne modélise pas de couvercle anti-soulèvement continu ni deux surfaces de roulement opposées explicitement dimensionnées. Un couple de réactions verticales exige pourtant une retenue dans les deux directions. Tant que cette voie d’effort n’existe pas, le modèle ne prouve pas que les sections restent capturées sous moment.",
"",
"## 7. Serrage du flanc de pneu — sensibilité",
"",
"Si la composante verticale est transmise par frottement sur le flanc, F_v ≤ μF_n donne :",
"",
"| μ hypothétique | Effort normal par semelle (kN) | Pression moyenne sur 70 × 50 mm (MPa) |",
"|---:|---:|---:|",
]

for r in friction_rows:
    lines.append(
        f"| {r['assumed_mu']:.2f} | {r['normal_clamp_force_N']/1000:.2f} | "
        f"{r['average_normal_pressure_MPa_over_full_patch']:.2f} |"
    )
lines += [
"",
"Ces valeurs sont une sensibilité de Coulomb seulement. Le coefficient réel caoutchouc/pneu, la surface réellement en contact et la limite admissible du flanc sont inconnus. L'effort normal est une charge axiale potentielle pour le bras et doit être intégré au flambement et au dimensionnement de l'actionneur.",
"",
"## 8. Décisions",
"",
"1. V5 reste une séquence cinématique et une géométrie d'encombrement ; les profils U ne sont pas acceptés comme structure porteuse.",
"2. Les réactions idéales de couple aux patins sont de 28,3 à 51,2 kN par station pour le partage égal, selon l'interface. Une empreinte POM de 252 mm² donnerait 112 à 203 MPa à 34 mm d'espacement, ou 91 à 165 MPa à 42 mm. Aucun grade POM ni limite de pression n'est défini.",
"3. Le profil U ouvert n'a pas de retenue anti-soulèvement opposée modélisée; le chemin du couple vertical n'est donc pas établi. Une architecture de guidage capturée à deux directions est nécessaire.",
"4. Le RHS 86 mm passe la flexion isolée, mais ne laisse que 4 mm dans le gabarit de 90 mm avant autres composants. Le RHS 70 mm passe seulement le partage égal et échoue au cas une semelle porte tout le coin.",
"5. Le modèle suivant doit traiter les sections emboîtées, les réactions de guides, le contact réparti sur les patins, la retenue verticale, la torsion, l'excentration et le cas de perte d'un appui, puis être vérifié par EF indépendante.",
"6. Relever les étiquettes GVWR/GAWR et mesurer les charges réelles par essieu/coin du véhicule avant de figer les charges.",
"",
"## 9. Limites",
"",
"Pas de FEA, flambement/local buckling, fatigue, matage des goupilles, pression POM, soudure, tolérances, contact pneumatique, stabilité du véhicule ni validation de levage. Aucun essai physique chargé ne doit être fait sur la base de cette étude.",
"",
"## Fichiers",
"",
"- simulation/experiments/mechanical-design/front_arm_telescope_structural_screen_v1.py",
"- simulation/results/front_arm_telescope_structural_screen_v1.csv",
"- simulation/results/front_arm_telescope_structural_screen_v1.json",
"- docs/mechanical/front-arm-telescope-structural-screen-v1.md",
"",
"Références internes : cad-aligned-wheel-lift-dynamics-v10.md (420 kg/coin de roue, hypothèse provisoire) et front-arm-deployment-sequence-v5.md (géométrie V5).",
]
OUT_MD.write_text("\n".join(lines)+"\n",encoding="utf-8")

print("WHEEL_CORNER_STATIC_N", round(wheel_corner_force_n,2))
print("LOAD_PER_SHOE_STATIC_N", round(static_per_support_n,2))
print("LOAD_PER_SHOE_DESIGN_N", round(design_per_support_n,2))
print("SINGLE_SUPPORT_DESIGN_N", round(single_support_design_n,2))
print("CURRENT_U_MAX_STRESS_MPA", round(max(r["equal_two_supports_x1_5__bending_stress_MPa"] for r in current_u),1))
print("RHS_MAX_STRESS_EQUAL_MPA", round(max(r["equal_two_supports_x1_5__bending_stress_MPa"] for r in rhs),1))
print("RHS_86_MAX_STRESS_SINGLE_MPA", round(max(r["one_support_carries_full_corner_x1_5__bending_stress_MPa"] for r in rhs),1))
print("RHS_70_MAX_STRESS_EQUAL_MPA", round(max(r["equal_two_supports_x1_5__bending_stress_MPa"] for r in rhs_compact),1))
print("RHS_70_MAX_STRESS_SINGLE_MPA", round(max(r["one_support_carries_full_corner_x1_5__bending_stress_MPa"] for r in rhs_compact),1))
print("CURRENT_U_MASS_PER_ARM_KG", round(current_mass,3))
print("RHS_70_MASS_PER_ARM_KG", round(rhs_compact_mass,3))
print("RHS_86_MASS_PER_ARM_KG", round(rhs_mass,3))
print("NESTING", nesting)
print("WROTE", OUT_JSON, OUT_CSV, OUT_MD)
