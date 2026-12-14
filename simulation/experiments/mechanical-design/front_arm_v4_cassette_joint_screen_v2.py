#!/usr/bin/env python3
"""Preliminary weld, spring-clip and nesting-tolerance screen for V4 guide cassettes."""
from pathlib import Path
import csv
import json
import math

ROOT = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
V4_REPORT = ROOT / "cad/reports/robot/front_arm_twin_rail_captured_guide_study_v4.json"
MATERIAL_REPORT = ROOT / "simulation/results/guide_liner_material_screen_v2.json"
OUT_JSON = ROOT / "simulation/results/front_arm_v4_cassette_joint_screen_v2.json"
OUT_CSV = ROOT / "simulation/results/front_arm_v4_cassette_joint_screen_v2.csv"
OUT_MD = ROOT / "docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v2.md"
v4 = json.loads(V4_REPORT.read_text(encoding="utf-8"))
material_report = json.loads(MATERIAL_REPORT.read_text(encoding="utf-8"))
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
    "study": "front_arm_v4_cassette_joint_screen_v2",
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
# V2 supplements are inserted below after the baseline V1 model has been assembled.

# Supplementary V2 checks: unloaded sliding drag, keeper alternative and thermal growth.
# Dynamic station reactions are inherited from the V2 actuator sensitivity, not recalibrated
# for V4 moving mass. They are not service-load reactions.
dynamic_one_rail = {}
for row in material_report["unloaded_motion_contact"]:
    if row["rail_load_case"] == "one_rail_carries_station" and row["effective_contact_fraction"] == 1.0:
        dynamic_one_rail[row["interface"]] = row

unloaded_drag_rows = []
hook_drag_rows = []
bolt_keeper_rows = []
for ident in ("I1", "I2", "I3"):
    normal = dynamic_one_rail[ident]["max_station_resultant_N"]
    for mu in (0.15, 0.30):
        drag = normal * mu
        design_drag = drag * 2.0
        seam_area = 2.0 * weld_length_mm * throat_mm
        unloaded_drag_rows.append({
            "interface": ident,
            "mu_assumed": mu,
            "normal_station_resultant_one_rail_N": normal,
            "unloaded_axial_drag_N": drag,
            "design_axial_drag_N_factor_2": design_drag,
            "two_62mm_seams_throat_0p7_average_shear_MPa": design_drag / seam_area,
            "source_note": "V2 actuator sensitivity carried forward; not recalibrated for V4 mass"
        })
    design_drag = normal * 0.30 * 2.0
    two_hook_area = 2.0 * 2.0 * 0.50
    hook_stress = design_drag / two_hook_area
    hook_allow = yield_301_half_hard_MPa / spring_FOS
    hook_drag_rows.append({
        "interface": ident,
        "design_drag_N_mu_0p30_factor_2": design_drag,
        "two_hook_projected_bearing_area_mm2": two_hook_area,
        "mean_hook_bearing_stress_MPa": hook_stress,
        "301_half_hard_yield_over_FOS_comparator_MPa": hook_allow,
        "utilization": hook_stress / hook_allow,
        "screen": "within_comparison_only" if hook_stress <= hook_allow else "exceeds_comparison",
        "interpretation": "If the clip shoulder is the only axial stop, compare only; actual notch geometry and load path not modelled."
    })
    # Alternative removable hard stop: two M3 8.8 fasteners in single shear into 4 mm cheeks.
    bolt_root_area = 5.03
    bolt_shear_allow = 0.58 * 640.0 / 2.0
    cheek_t = 4.0
    cheek_bearing_allow = 355.0 / 2.0
    per_bolt = design_drag / 2.0
    bolt_shear = per_bolt / bolt_root_area
    cheek_bearing = design_drag / (2.0 * 3.0 * cheek_t)
    bolt_keeper_rows.append({
        "interface": ident,
        "design_axial_load_N": design_drag,
        "arrangement": "two M3 class 8.8 bolts in single shear into 4 mm host-side cheeks",
        "load_per_bolt_N": per_bolt,
        "bolt_root_area_mm2_assumed": bolt_root_area,
        "bolt_shear_MPa": bolt_shear,
        "bolt_shear_comparator_MPa": bolt_shear_allow,
        "bolt_shear_utilization": bolt_shear / bolt_shear_allow,
        "cheek_thickness_mm": cheek_t,
        "cheek_bearing_MPa": cheek_bearing,
        "cheek_bearing_comparator_MPa": cheek_bearing_allow,
        "cheek_bearing_utilization": cheek_bearing / cheek_bearing_allow,
        "screen": "candidate_for_detail_design_only" if max(bolt_shear / bolt_shear_allow, cheek_bearing / cheek_bearing_allow) <= 1 else "requires_redesign",
        "limits": "Thread engagement, proof, prying, bolt bending, edge tear-out, fatigue, cheek welds, locking and access are not checked."
    })

# Differential free growth of iglide G relative to an assumed steel CTE.
steel_cte = 12e-6
polymer_cte = material_report["manufacturer_data"]["iglide_G"]["cte_per_K"]
thermal_rows = []
for ident, spec in interfaces.items():
    for delta_t in (20.0, 40.0, 60.0):
        dcte = polymer_cte - steel_cte
        width = spec["bearing_width"]
        length = 50.0
        width_growth = dcte * width * delta_t
        length_growth = dcte * length * delta_t
        thermal_rows.append({
            "interface": ident,
            "temperature_rise_C": delta_t,
            "pad_width_mm": width,
            "pad_length_mm": length,
            "differential_width_growth_total_mm": width_growth,
            "differential_width_growth_each_side_if_centred_mm": width_growth / 2.0,
            "differential_length_growth_total_mm": length_growth,
            "differential_thickness_growth_mm": dcte * spec["liner_t"] * delta_t,
            "note": "Free iglide G expansion relative to steel; mounting restraint, moisture and creep are not represented."
        })

# Add surface finish/coating and assembly centering to the V1 precision route budget.
extended_precision_rows = []
for ident, spec in interfaces.items():
    base = precision_clearance_budget(spec)
    extra_surface = 0.01
    extra_centering = 0.02
    total = base["total_worst_case_each_side_mm"] + extra_surface + extra_centering
    extended_precision_rows.append({
        "interface": ident,
        "nominal_clearance_mm": spec["nominal_clearance"],
        "base_precision_stack_mm": base["total_worst_case_each_side_mm"],
        "surface_treatment_allowance_mm": extra_surface,
        "assembly_centering_allowance_mm": extra_centering,
        "extended_total_one_side_stack_mm": total,
        "minimum_clearance_mm": spec["nominal_clearance"] - total,
        "minimum_clearance_target_mm": 0.10,
        "status": "conditional_precision_route" if spec["nominal_clearance"] - total >= 0.10 else "not_closed"
    })

report["unloaded_motion_drag_screen"] = {
    "source": str(MATERIAL_REPORT),
    "source_caveat": "V2 actuator sensitivity carried forward; dynamic reactions not recalibrated for V4 moving mass.",
    "service_rule": "Telescope movement under supported vehicle load is prohibited.",
    "rows": unloaded_drag_rows,
    "spring_clip_as_axial_stop_check": hook_drag_rows
}
report["positive_keeper_bolt_screen"] = {
    "rows": bolt_keeper_rows,
    "interpretation": "Candidate removable cap with two M3 bolts into 4 mm host-side cheeks; do not fasten into the 1 mm cassette backer."
}
report["thermal_growth_sensitivity"] = {
    "polymer_cte_per_K": polymer_cte,
    "steel_cte_per_K_assumed": steel_cte,
    "rows": thermal_rows,
    "recommendation": "Use one axial datum and one floating end; provide about 0.20-0.25 mm axial float for a +40 C rise, then confirm against the measured operating envelope and moisture exposure."
}
report["tolerance_stack"]["extended_precision_route_with_surface_and_centering"] = {
    "rows": extended_precision_rows,
    "note": "Adds 0.01 mm surface-treatment allowance and 0.02 mm centering allowance to the 0.16 mm baseline precision route."
}
report["decisions"].extend([
    "The clip is an anti-rattle/handling latch only. Under the carried-forward unloaded actuator sensitivity at mu=0.30 and factor 2, its nominal two-hook shoulder screen exceeds the 301 half-hard yield/FOS2 comparator on I1 and I2.",
    "A detachable two-M3 keeper into 4 mm host-side cheeks is a candidate operational axial stop; this alternative is not detailed or present in the current V4 CAD.",
    "At +40 C, free iglide G growth relative to steel over the 50 mm insert length is approximately 0.156 mm; provide an axial floating end and confirm the lateral clearance after thermal/moisture effects.",
    "Including a 0.01 mm surface-treatment allowance and 0.02 mm assembly-centering allowance expands the one-side precision stack to 0.19 mm, leaving about 0.11 mm worst-case clearance at I2/I3."
])
report["unresolved"].extend([
    "V2 actuator sensitivity used for unloaded sliding drag is not recalibrated to V4 moving mass.",
    "The proposed two-M3 keeper requires detailed design of host-side cheeks, threads, proof load, prying, edge distance, fatigue, locking, welding and tool access.",
    "Thermal expansion is a free-growth comparison; humidity uptake, creep, mounting restraint and local temperature gradients are not modelled."
])
report["references"] = {
    "AWS_D1_3_2025": "https://pubs.aws.org/Download_PDFS/D1.3-D1.3M-2025-PV.pdf#page=16",
    "AWS_D1_1_2025_AMD1": "https://pubs.aws.org/p/2330/d11d11m2025-amd1-structural-welding-code-steel",
    "EN_10219_2_2019": "https://standards.iteh.ai/catalog/standards/cen/073cb87d-d24a-4cde-b626-79d9b01cb537/en-10219-2-2019",
    "igus_iglide_G_CTE": "https://www.igus.com/plastic-bearings/resources/iglide-material-g300",
    "301_half_hard_properties": "https://www.ess-steel.com/docs/301-stainless-steel_data-sheet.pdf"
}

report["weld_screen"]["code_scope_note"] = (
    "AWS D1.3/D1.3M:2025 covers arc welding of sheet/strip up to 5 mm, but its explicit "
    "HSS inclusion is limited to walls under 3 mm and HSS connection design is outside its scope. "
    "The V4 RHS walls are 4.0-4.5 mm, so D1.3 alone is not a sufficient global code designation. "
    "AWS D1.1/D1.1M:2025-AMD1 is a structural steel reference to assess for the RHS side, "
    "subject to the actual base metals and approval by the responsible welding engineer. "
    "Neither reference automatically qualifies a laser process."
)
OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
csv_rows = (
    [{"table": "weld_service_fault", **x} for x in weld_rows]
    + [{"table": "unloaded_motion_drag", **x} for x in unloaded_drag_rows]
    + [{"table": "spring_hook_axial_drag", **x} for x in hook_drag_rows]
    + [{"table": "positive_keeper_bolt", **x} for x in bolt_keeper_rows]
    + [{"table": "thermal_growth", **x} for x in thermal_rows]
    + [{"table": "extended_precision_tolerance", **x} for x in extended_precision_rows]
)
with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    fields = sorted({key for row in csv_rows for key in row.keys()})
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(csv_rows)

lines = [
    "# Pré-dimensionnement des jonctions de cassette V4 — V2",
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
    "Attention au domaine des codes : AWS D1.3/D1.3M:2025 couvre le soudage à l'arc de tôle/strip d'épaisseur nominale ≤5 mm, mais l'inclusion explicite des HSS dans son champ est limitée aux parois <3 mm et les connexions HSS sont hors de son domaine de conception. Les RHS V4 ont des parois de 4,0 à 4,5 mm ; il ne faut donc pas présumer que D1.3 couvre à lui seul le joint tôle-support/RHS. AWS D1.1/D1.1M:2025-AMD1 est une référence structurelle à examiner pour les éléments acier/tubulaires, sous réserve du matériau, du projet et de l'ingénieur responsable. Aucun de ces codes ne qualifie un procédé laser par la simple référence à leur nom. Le choix code/WPS/PQR et le détail final doivent être approuvés par l'ingénieur soudage.",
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
    "- AWS D1.3/D1.3M:2025, portée officielle (tôle ≤5 mm ; HSS <3 mm seulement) : https://pubs.aws.org/Download_PDFS/D1.3-D1.3M-2025-PV.pdf#page=16",
    "- AWS D1.1/D1.1M:2025-AMD1, code structurel acier actuel : https://pubs.aws.org/p/2330/d11d11m2025-amd1-structural-welding-code-steel",
    "- EN 10219-2:2019, dimensions et tolérances RHS (aperçu de la table 2) : https://standards.iteh.ai/catalog/standards/cen/073cb87d-d24a-4cde-b626-79d9b01cb537/en-10219-2-2019",
    "- Type 301, propriétés 1/2-hard : https://www.ess-steel.com/docs/301-stainless-steel_data-sheet.pdf",
    "- 301 Full Hard, AMS 5519 datasheet : https://www.upmet.com/sites/default/files/products/datasheet/301-fh-datasheet.pdf",
    "",
    "## 7. Livrables",
    "",
    "- Script : simulation/experiments/mechanical-design/front_arm_v4_cassette_joint_screen_v2.py",
    "- JSON : simulation/results/front_arm_v4_cassette_joint_screen_v2.json",
    "- CSV : simulation/results/front_arm_v4_cassette_joint_screen_v2.csv",
    "- Note : docs/mechanical/front-arm-v4-cassette-joint-and-tolerance-screen-v2.md",
    "",
    "**Aucun dimensionnement de cette note n'autorise la fabrication ou le levage d'un véhicule.**",
]
# V2 consolidated additions: unloaded actuator drag, detachable axial keeper and thermal growth.
decision_heading = "## 5. Décisions et points bloquants"
decision_index = lines.index(decision_heading)
extra_lines = [
    "## 5. Mouvement à vide : traînée axiale et arrêt opérationnel",
    "",
    "L'étude d'actionnement V2 donne des réactions normales dynamiques à une station/un rail. Ce scénario est repris tel quel et n'a pas été recalibré pour la masse V4. Il ne représente pas le maintien service du véhicule ; le mouvement sous charge véhicule reste interdit.",
    "",
    "| Interface | Traînée μ=0,15 | Traînée μ=0,30 | μ=0,30 × facteur 2 |",
    "|---|---:|---:|---:|",
]
for ident in ("I1", "I2", "I3"):
    row = next(x for x in unloaded_drag_rows if x["interface"] == ident and x["mu_assumed"] == 0.30)
    row15 = next(x for x in unloaded_drag_rows if x["interface"] == ident and x["mu_assumed"] == 0.15)
    extra_lines.append(f"| {ident} | {row15['unloaded_axial_drag_N']:.0f} N | {row['unloaded_axial_drag_N']:.0f} N | {row['design_axial_drag_N_factor_2']:.0f} N |")
extra_lines += [
    "",
    "Le contrôle des deux épaulements de crochet 2 × 2 × 0,50 mm, s'ils reprenaient seuls la traînée axiale de calcul, donne des utilisations supérieures au comparateur 301 demi-dur/FOS2 sur I1 et I2. Le clip ressort doit donc rester une retenue anti-rattle et de maintenance, pas le seul arrêt axial de fonctionnement.",
    "",
    "Alternative à détailler : capot rigide démontable, repris par deux vis M3 classe 8.8 en cisaillement simple dans deux joues de 4 mm soudées au RHS hôte. Le calcul de premier ordre donne une utilisation maximale de vis de %.3f et de matage de joue de %.3f sur I1. Cela reste un candidat ; filets, prying, fatigue, arrachement de bord, soudures et verrouillage ne sont pas dimensionnés." % (
        max(x["bolt_shear_utilization"] for x in bolt_keeper_rows),
        max(x["cheek_bearing_utilization"] for x in bolt_keeper_rows)
    ),
    "",
    "## 6. Dilatation et tolérance élargie",
    "",
    "Avec le CTE iglide G catalogue et un CTE acier supposé de 12 × 10⁻⁶/K, la croissance libre différentielle sur les 50 mm de longueur d'insert à +40 °C est de %.3f mm. Prévoir une extrémité de référence et une extrémité flottante, avec environ 0,20 à 0,25 mm de course axiale ; confirmer après définition de l'humidité et de la température réelle." % next(x["differential_length_growth_total_mm"] for x in thermal_rows if x["interface"] == "I1" and x["temperature_rise_C"] == 40.0),
    "",
    "| Interface | Croissance différentielle en largeur à +40 °C | Par côté si centrée |",
    "|---|---:|---:|",
]
for ident in ("I1", "I2", "I3"):
    x = next(r for r in thermal_rows if r["interface"] == ident and r["temperature_rise_C"] == 40.0)
    extra_lines.append(f"| {ident} | {x['differential_width_growth_total_mm']:.3f} mm | {x['differential_width_growth_each_side_if_centred_mm']:.3f} mm |")
extra_lines += [
    "",
    "Si l'on ajoute au budget de précision V1 0,01 mm de dépôt de traitement et 0,02 mm de centrage d'assemblage, la pile unilatérale passe à %.2f mm et laisse %.2f mm de jeu au pire cas sur I2/I3. C'est une exigence de procédé proposée, pas une capacité atelier mesurée." % (
        extended_precision_rows[0]["extended_total_one_side_stack_mm"],
        extended_precision_rows[1]["minimum_clearance_mm"]
    ),
    ""
]
lines[decision_index:decision_index] = extra_lines
# Renumber the remaining headings after the inserted sections.
for i, line in enumerate(lines):
    if line == "## 5. Décisions et points bloquants":
        lines[i] = "## 7. Décisions et points bloquants"
    elif line == "## 6. Références":
        lines[i] = "## 8. Références"
    elif line == "## 7. Livrables":
        lines[i] = "## 9. Livrables"
lines.insert(lines.index("## 8. Références") + 2,
             "- igus iglide G, coefficient de dilatation : https://www.igus.com/plastic-bearings/resources/iglide-material-g300")

OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

assert set(reactions) == {"I1", "I2", "I3"}
assert len(weld_rows) == 21
assert spring_release["maximum_root_bending_stress_MPa"] < spring_allowable_MPa
assert spring_seated["total_two_finger_force_N"] >= retention_design_load
assert all(x["minimum_clearance_standard_worst_case_mm"] < 0 for x in report["tolerance_stack"]["standard_route_rows"])
assert all(x["minimum_clearance_mm"] >= 0.10 for x in report["tolerance_stack"]["precision_route_proposal"]["rows"])
assert all(x["minimum_clearance_mm"] >= 0.10 for x in extended_precision_rows)
assert len(unloaded_drag_rows) == 6 and len(hook_drag_rows) == 3 and len(bolt_keeper_rows) == 3
assert len(thermal_rows) == 9
assert hook_drag_rows[0]["utilization"] > 1.0 and hook_drag_rows[1]["utilization"] > 1.0
print("UNLOADED_DRAG_ROWS", len(unloaded_drag_rows), "KEEPER_ROWS", len(bolt_keeper_rows),
      "THERMAL_ROWS", len(thermal_rows), "CSV_ROWS", len(csv_rows))
for row in unloaded_drag_rows:
    if row["mu_assumed"] == 0.30:
        print("DRAG", row["interface"], round(row["unloaded_axial_drag_N"], 1),
              "DESIGN", round(row["design_axial_drag_N_factor_2"], 1))
print("HOOK_UTIL_MAX", round(max(x["utilization"] for x in hook_drag_rows), 2))
print("BOLT_UTIL_MAX", round(max(x["bolt_shear_utilization"] for x in bolt_keeper_rows), 3))
print("CHEEK_UTIL_MAX", round(max(x["cheek_bearing_utilization"] for x in bolt_keeper_rows), 3))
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
