#!/usr/bin/env python3
"""Conditional catalog/load screen for a C93200 plain sleeve bushing.

This is a traceable screening calculation, not bearing selection or design approval.
The proposed bushing is relevant only if the final roller/pin/carrier kinematics
create the assumed relative rotation at the sleeve.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "simulation/results"
CATALOG_PATH = RESULTS / "compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.json"
PHASE_PATH = RESULTS / "compact_v2_mecanum_phase_aware_roller_pin_load_v1.json"
LOAD_PATH = RESULTS / "compact_v2_mecanum_physical_load_path_v1.json"
SUPPORT_PATH = RESULTS / "compact_v2_mecanum_roller_support_architectures_v1.json"
OUTPUT_JSON = RESULTS / "compact_v2_mecanum_c93200_plain_bushing_candidate_v1.json"
OUTPUT_CSV = RESULTS / "compact_v2_mecanum_c93200_plain_bushing_candidate_v1.csv"

# Bunting CBM008012008 product/catalog data. Limits are catalog maxima, not
# application-specific design allowables.
BUSHING = {
    "designation": "Bunting CBM008012008",
    "type": "unflanged cast bronze plain sleeve bushing",
    "material": "C93200 cast bronze / SAE 660",
    "id_nominal_mm": 8.0,
    "id_min_mm": 7.975,
    "id_max_mm": 8.025,
    "od_nominal_mm": 12.0,
    "od_min_mm": 12.050,
    "od_max_mm": 12.076,
    "length_nominal_mm": 8.0,
    "length_min_mm": 7.88,
    "length_max_mm": 8.12,
    "has_flange": False,
    "groove_type": "No Groove",
    "maximum_pressure_psi": 4000.0,
    "maximum_velocity_ft_min": 750.0,
    "maximum_pv_psi_ft_min": 75000.0,
    "product_url": "https://www.applied.com/c-brands/c-bunting-bearings-llc/cbm008012008/Cast-Bronze-C93200-SAE-660-Sleeve-Plain-Metric-Bearing/p/101511149",
    "manufacturer_catalog_url": "https://buntingbearings.com/wp-content/uploads/Product-Catalog-9-24-20.pdf#page=28",
    "manufacturer_pv_chart_url": "https://buntingbearings.com/pv-data-chart/",
    "manufacturer_lubrication_guidance": (
        "Bunting lists oil/grease grooves and graphite-filled/plugged variants as "
        "options; the standard part is not assumed to be self-lubricating."
    ),
}

PSI_TO_MPA = 0.006894757293168
FT_MIN_TO_M_S = 0.00508
INCHES_PER_MM = 1.0 / 25.4
PV_PRESSURE_AREA_BASIS = "projected_area = journal_diameter × sleeve_length"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def finite_positive(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return result


def build_report() -> tuple[dict, list[dict]]:
    catalog = load_json(CATALOG_PATH)
    phase = load_json(PHASE_PATH)
    load_path = load_json(LOAD_PATH)
    support = load_json(SUPPORT_PATH)

    phase_sha = phase["source_revisions"]["source_scene_sha256"]
    physical_sha_before = load_path["source_scene_sha256_before"]
    physical_sha_after = load_path["source_scene_sha256_after"]
    catalog_sources = catalog["source_reports"]
    if not (phase_sha == physical_sha_before == physical_sha_after):
        raise ValueError("Phase-aware and physical-load-path reports use different scene revisions")
    if catalog_sources["source_scene_sha256_match"] is not True:
        raise ValueError("Merged bearing catalog audit reports a source scene mismatch")
    if catalog_sources["source_scene_sha256"] != phase_sha:
        raise ValueError("Bearing catalog audit does not reference the current phase-aware scene SHA")
    if load_path["source_scene_unchanged"] is not True:
        raise ValueError("Physical load-path source scene was modified during its source audit")

    contact = phase["contact_screen"]
    total = int(contact["scenario_count"])
    one_active = int(contact["single_active_roller_cases"])
    two_active = int(contact["two_active_roller_cases"])
    roller_count = int(contact["wheel_roller_count"])
    if total != one_active + two_active or not contact["all_equilibrium_screens_pass"]:
        raise ValueError("Phase-aware contact cases do not reconcile or equilibrium screen failed")
    if roller_count != 9 or total != 324:
        raise ValueError("Unexpected phase-aware scenario or roller count")

    geometry = catalog["current_support_envelope"]
    pin_d = finite_positive("pin_diameter_mm", geometry["current_pin_diameter_mm"])
    available_axial = finite_positive(
        "available_axial_length_mm",
        geometry["available_axial_length_from_roller_inner_face_to_sideplate_inner_face_mm"],
    )
    front_load = finite_positive("front_wheel_load_n", geometry["front_wheel_normal_load_n"])
    rear_load = finite_positive("rear_wheel_load_n", geometry["rear_wheel_normal_load_n"])
    if not math.isclose(front_load, phase["load_basis"]["front_mecanum_wheel_normal_load_n"], abs_tol=1e-6):
        raise ValueError("Front load basis differs between source reports")
    if not math.isclose(rear_load, phase["load_basis"]["rear_mecanum_wheel_normal_load_n"], abs_tol=1e-6):
        raise ValueError("Rear load basis differs between source reports")
    if phase["load_basis"]["measured_physical_wheel_reaction"] is not False:
        raise ValueError("Source load basis unexpectedly changed; review before using this screen")

    # The two-end support assumption assigns half of a one-active-roller load
    # to each sleeve. Contact forces are still unmeasured and not vector-resolved.
    load_cases = {
        "front_provisional": front_load,
        "rear_provisional": rear_load,
    }
    factors = (1.0, 1.5, 2.0)
    pmax_mpa = BUSHING["maximum_pressure_psi"] * PSI_TO_MPA
    pvmax = BUSHING["maximum_pv_psi_ft_min"]
    v_max_catalog = BUSHING["maximum_velocity_ft_min"]
    conservative_area = BUSHING["id_min_mm"] * BUSHING["length_min_mm"]
    nominal_area = BUSHING["id_nominal_mm"] * BUSHING["length_nominal_mm"]
    journal_d_in = pin_d * INCHES_PER_MM
    rows: list[dict] = []

    for case_name, wheel_load in load_cases.items():
        for factor in factors:
            per_sleeve_load = wheel_load * factor / 2.0
            pressure_nominal = per_sleeve_load / nominal_area
            pressure_tolerance_bound = per_sleeve_load / conservative_area
            pressure_psi = pressure_tolerance_bound / PSI_TO_MPA
            pv_limited_velocity = pvmax / pressure_psi
            allowable_velocity_ft_min = min(v_max_catalog, pv_limited_velocity)
            allowable_velocity_m_s = allowable_velocity_ft_min * FT_MIN_TO_M_S
            conditional_rpm_limit = allowable_velocity_ft_min / (0.262 * journal_d_in)
            pressure_pass = pressure_tolerance_bound <= pmax_mpa
            rows.append({
                "load_case": case_name,
                "dynamic_sensitivity_factor": factor,
                "wheel_normal_load_n_provisional": wheel_load,
                "reaction_per_sleeve_n_assumed": per_sleeve_load,
                "projected_area_nominal_mm2": nominal_area,
                "projected_area_tolerance_min_mm2": conservative_area,
                "pressure_nominal_mpa": pressure_nominal,
                "pressure_tolerance_bound_mpa": pressure_tolerance_bound,
                "pressure_tolerance_bound_psi": pressure_psi,
                "catalog_max_pressure_mpa": pmax_mpa,
                "catalog_pressure_limit_pass": pressure_pass,
                "pv_limited_surface_speed_ft_min": pv_limited_velocity,
                "allowable_surface_speed_ft_min_screen": allowable_velocity_ft_min,
                "allowable_surface_speed_m_s_screen": allowable_velocity_m_s,
                "conditional_journal_speed_rpm_screen": conditional_rpm_limit,
                "pv_limit_applies_at_this_pressure": pv_limited_velocity < v_max_catalog,
                "rpm_is_conditional_on_pin_rotating_in_fixed_sleeve": True,
            })

    id_clearance_min = BUSHING["id_min_mm"] - pin_d
    id_clearance_max = BUSHING["id_max_mm"] - pin_d
    axial_margin_nominal = available_axial - BUSHING["length_nominal_mm"]
    axial_margin_worst_length = available_axial - BUSHING["length_max_mm"]

    hk0810 = next(
        row for row in catalog["bearing_candidates"]
        if row["designation"] == "INA HK0810"
    )
    support_center_radius = float(hk0810["support_centre_radial_radius_mm"])
    tread_radius = float(geometry["measured_scene_tread_radius_mm"])
    boss_screens = []
    for nominal_wall in (0.5, 1.0):
        boss_od = BUSHING["od_max_mm"] + 2.0 * nominal_wall
        boss_radial_extent = support_center_radius + boss_od / 2.0
        boss_screens.append({
            "target_nominal_wall_mm": nominal_wall,
            "boss_outer_diameter_mm": boss_od,
            "minimum_wall_at_max_bushing_od_mm": (boss_od - BUSHING["od_max_mm"]) / 2.0,
            "tread_radial_clearance_mm": tread_radius - boss_radial_extent,
            "interpretation": "radial-envelope estimate only; no housing-seat CAD, tolerance stack or Boolean interference validation",
        })

    inventory = load_path["object_inventory"]
    transform_only = inventory.get("all_relevant_objects_share_transform_parenting_only") is True
    parenting_is_joint = inventory.get("parenting_is_physical_joint_evidence") is True
    topology_unresolved = transform_only and not parenting_is_joint

    pressure_front_1x = next(
        row["pressure_tolerance_bound_mpa"] for row in rows
        if row["load_case"] == "front_provisional" and row["dynamic_sensitivity_factor"] == 1.0
    )
    pressure_front_15x = next(
        row["pressure_tolerance_bound_mpa"] for row in rows
        if row["load_case"] == "front_provisional" and row["dynamic_sensitivity_factor"] == 1.5
    )
    pressure_front_2x = next(
        row["pressure_tolerance_bound_mpa"] for row in rows
        if row["load_case"] == "front_provisional" and row["dynamic_sensitivity_factor"] == 2.0
    )

    report = {
        "audit": "compact_v2_mecanum_c93200_plain_bushing_candidate_v1",
        "date": "2026-12-30",
        "status": "CONDITIONAL_PLAIN_BUSHING_CATALOG_SCREEN_NOT_DESIGN_APPROVAL",
        "source_reports": {
            "scene_sha256": phase_sha,
            "scene_sha256_match_across_phase_and_physical_load_path": True,
            "bearing_catalog_audit_scene_sha256_match": True,
            "front_load_basis_matches": True,
            "rear_load_basis_matches": True,
            "source_scene_unchanged": True,
        },
        "contact_basis": {
            "scenario_count": total,
            "one_active_roller_cases": one_active,
            "two_active_roller_handoff_cases": two_active,
            "more_than_two_active_roller_cases": total - one_active - two_active,
            "wheel_rollers": roller_count,
            "all_equilibrium_screens_pass": bool(contact["all_equilibrium_screens_pass"]),
            "interpretation": "rigid static simulation proxy; not measured physical contact or load sharing",
        },
        "candidate": {
            **BUSHING,
            "bearing_selected": False,
            "purchase_approved": False,
            "catalog_maxima_are_design_allowables": False,
        },
        "load_and_pressure_screen": {
            "load_basis_is_measured": False,
            "reaction_model": "one active roller; symmetric two-end support; half wheel normal load per sleeve",
            "force_vector_resolved_against_roller_axis": False,
            "projected_area_formula": PV_PRESSURE_AREA_BASIS,
            "conservative_pressure_uses_minimum_catalog_ID_and_length": True,
            "pressure_maxima_are_catalog_limits_not_design_allowables": True,
            "front_pressure_1x_tolerance_bound_mpa": pressure_front_1x,
            "front_pressure_1_5x_tolerance_bound_mpa": pressure_front_15x,
            "front_pressure_2x_tolerance_bound_mpa": pressure_front_2x,
            "front_pressure_1x_passes_catalog_Pmax": pressure_front_1x <= pmax_mpa,
            "front_pressure_1_5x_passes_catalog_Pmax": pressure_front_15x <= pmax_mpa,
            "front_pressure_2x_passes_catalog_Pmax": pressure_front_2x <= pmax_mpa,
            "csv_rows": len(rows),
        },
        "speed_screen": {
            "surface_speed_formula": "V = 0.262 × RPM × journal_diameter_inch",
            "pv_formula": "PV = P_psi × V_ft_per_min",
            "journal_diameter_for_conditional_rpm_screen_mm": pin_d,
            "rotation_owner_defined": False,
            "rpm_is_only_a_conditional_upper_bound_if_pin_rotates_inside_fixed_bushing": True,
        },
        "dimensional_fit_screen": {
            "current_pin_diameter_mm": pin_d,
            "bushing_bore_min_mm": BUSHING["id_min_mm"],
            "bushing_bore_max_mm": BUSHING["id_max_mm"],
            "resulting_diametral_clearance_min_mm": id_clearance_min,
            "resulting_diametral_clearance_max_mm": id_clearance_max,
            "shaft_fit_selected": False,
            "available_axial_space_per_side_mm": available_axial,
            "nominal_axial_margin_mm": axial_margin_nominal,
            "axial_margin_at_max_catalog_length_mm": axial_margin_worst_length,
            "housing_seat_fit_selected": False,
            "bushing_OD_tolerance_mm": [BUSHING["od_min_mm"], BUSHING["od_max_mm"]],
            "current_integrated_root_is_precision_cylindrical_housing_seat": False,
            "radial_boss_sensitivities": boss_screens,
        },
        "kinematic_architecture_gate": {
            "status": (
                "UNRESOLVED_TRANSFORM_PARENTING_ONLY_NO_PHYSICAL_JOINT_OR_ROTATION_OWNERSHIP"
                if topology_unresolved else "REVIEW_REQUIRED"
            ),
            "all_relevant_objects_share_transform_parenting_only": transform_only,
            "parenting_is_physical_joint_evidence": parenting_is_joint,
            "pin_to_roller_coupling_defined": False,
            "pin_axial_retention_defined": False,
            "bearing_or_bushing_relative_rotation_defined": False,
            "required_decision": (
                "Decide whether the roller rotates around a stationary axle or whether the roller and pin "
                "rotate together in a fixed carrier sleeve. This catalog speed screen assumes only the latter."
            ),
        },
        "limitations": [
            "Front/rear wheel loads are provisional model values, not measured wheel reactions.",
            "The rigid static contact proxy has one active roller in most sampled phases; it is not a physical contact test.",
            "A plain sleeve bushing is not a rolling-element bearing; P/PV limits do not establish fatigue life or wear life.",
            "Pressure assumes the full projected journal area is effective; edge loading, misalignment, interrupted contact and elastic deformation are not modeled.",
            "The vertical wheel-normal reaction is not vector-resolved into radial and axial components at the 45-degree roller axis.",
            "The conditional RPM screen is not usable until rotation ownership, actual journal speed and load spectrum are defined.",
            "Lubrication, contamination, temperature, oscillation, start-stop duty and maintenance interval remain unspecified.",
            "Current pin diameter is smaller than the catalog bore minimum; resulting clearance is a geometric subtraction, not an accepted fit.",
            "No precision housing bore, interference fit, wall-strength check or retention feature exists in the current integrated support.",
            "The bushing is unflanged; axial location and thrust reaction require a separate engineered solution.",
            "No material, shaft finish/hardness, tolerance stack, structural FEA, physical test or manufacturing inspection plan is approved.",
            "This screen does not authorize purchase, CAD modification, structural release, manufacturing or loaded operation.",
        ],
        "authorizations": {
            "plain_bushing_selected": False,
            "shaft_fit_selected": False,
            "housing_seat_selected": False,
            "lubrication_solution_selected": False,
            "axial_thrust_solution_selected": False,
            "kinematic_rotation_ownership_defined": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
            "loaded_operation_authorized": False,
        },
        "next_required_gate": (
            "Freeze the roller/pin rotation topology first; then define measured radial/axial loads, journal speed, "
            "shaft fit and finish, housing fit/wall, lubrication, thrust retention and a full tolerance stack."
        ),
    }
    return report, rows


def write_outputs() -> dict:
    report, rows = build_report()
    OUTPUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = list(rows[0])
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return report


if __name__ == "__main__":
    result = write_outputs()
    print(json.dumps({
        "status": result["status"],
        "scene_sha256": result["source_reports"]["scene_sha256"],
        "contact_cases": result["contact_basis"],
        "front_pressures_mpa": {
            "1x": result["load_and_pressure_screen"]["front_pressure_1x_tolerance_bound_mpa"],
            "1.5x": result["load_and_pressure_screen"]["front_pressure_1_5x_tolerance_bound_mpa"],
            "2x": result["load_and_pressure_screen"]["front_pressure_2x_tolerance_bound_mpa"],
        },
        "front_catalog_pressure_gates": {
            "1x": result["load_and_pressure_screen"]["front_pressure_1x_passes_catalog_Pmax"],
            "1.5x": result["load_and_pressure_screen"]["front_pressure_1_5x_passes_catalog_Pmax"],
            "2x": result["load_and_pressure_screen"]["front_pressure_2x_passes_catalog_Pmax"],
        },
        "kinematic_gate": result["kinematic_architecture_gate"]["status"],
        "all_authorizations_false": all(value is False for value in result["authorizations"].values()),
    }, indent=2))
