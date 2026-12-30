#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen catalog inboard bearing candidates against the current Mecanum envelope.

This is a sourced catalog/packaging compatibility screen, not bearing selection
or structural qualification. It keeps load-sharing and dynamic factors explicit.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCENARIO_PATH = ROOT / "simulation/results/compact_v2_mecanum_physical_load_path_v1.json"
PHASE_LOAD_PATH = ROOT / "simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.json"
SUPPORT_ARCH_PATH = ROOT / "simulation/results/compact_v2_mecanum_roller_support_architectures_v1.json"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.json"
OUTPUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.csv"

# Manufacturer/distributor catalog data checked 2026-12-30. The source URL for
# each item is preserved in the report; do not silently treat cross-brand data
# or a bearing designation as an approved purchase specification.
BEARINGS = [
    {
        "designation": "EZO MR128ZZ",
        "type": "single-row miniature deep-groove ball bearing",
        "bore_or_Fw_mm": 8.0,
        "outer_diameter_mm": 12.0,
        "width_mm": 3.5,
        "dynamic_load_C_N": 545.0,
        "static_load_C0_N": 274.0,
        "fatigue_limit_Pu_N": None,
        "limiting_speed_rpm": 46000.0,
        "speed_rating_basis": "manufacturer grease limiting speed",
        "source": "Kitanihon Seiki / EZO manufacturer product specification",
        "source_url": "https://www.ezo-brg.co.jp/english/product/spec.php?eid=00829",
        "data_quality": "manufacturer product page",
        "static_safety_rule": "No MR128-specific S0 criterion asserted in this screen; compare C0/P0 only.",
        "radial_only": False,
        "requires_hardened_ground_shaft_raceway": False,
        "radial_load_only": False,
        "lubricant_as_supplied": "manufacturer page does not expose lubricant fill in this screen",
        "sealing_as_supplied": "ZZ shielded designation",
        "suitable_inner_ring_reference": None,
    },
    {
        "designation": "INA HK0808",
        "type": "drawn-cup needle roller bearing, open ends, no inner ring",
        "bore_or_Fw_mm": 8.0,
        "outer_diameter_mm": 12.0,
        "width_mm": 8.0,
        "dynamic_load_C_N": 2750.0,
        "static_load_C0_N": 2600.0,
        "fatigue_limit_Pu_N": 300.0,
        "limiting_speed_rpm": 17700.0,
        "speed_rating_basis": "manufacturer grease limiting speed",
        "source": "Schaeffler/INA product datasheet via MSC Direct; Schaeffler design guidance",
        "source_url": "https://cdn.mscdirect.com/global/images/ProductDataSheet/pds_sku_1660608_technicaldatasheet_technicalspecifications_spec.pdf",
        "design_guidance_url": "https://medias.schaeffler.com.au/en/knowledge-center/rolling-bearings/drawn-cup-needle-roller-bearings",
        "data_quality": "manufacturer product datasheet and manufacturer design guidance",
        "static_safety_rule": "S0 = C0/P0 >= 3 required by Schaeffler for drawn-cup needle roller bearings.",
        "radial_only": True,
        "requires_hardened_ground_shaft_raceway": True,
        "radial_load_only": True,
        "lubricant_as_supplied": "not specified in the linked product sheet",
        "sealing_as_supplied": "open ends; seal variant not included in this designation",
        "suitable_inner_ring_reference": None,
    },
    {
        "designation": "INA HK0810",
        "type": "drawn-cup needle roller bearing, open ends, no inner ring",
        "bore_or_Fw_mm": 8.0,
        "outer_diameter_mm": 12.0,
        "width_mm": 10.0,
        "dynamic_load_C_N": 3800.0,
        "static_load_C0_N": 3950.0,
        "fatigue_limit_Pu_N": 510.0,
        "limiting_speed_rpm": 17700.0,
        "speed_rating_basis": "manufacturer grease limiting speed",
        "source": "Schaeffler/INA product datasheet via Schaeffler medias",
        "source_url": "https://medias-at.schaeffler.com/en/p/pdf/381626?timezone=America%2FLos_Angeles&unit=Metric",
        "design_guidance_url": "https://medias.schaeffler.com.au/en/knowledge-center/rolling-bearings/drawn-cup-needle-roller-bearings",
        "data_quality": "manufacturer product datasheet and manufacturer design guidance",
        "static_safety_rule": "S0 = C0/P0 >= 3 required by Schaeffler for drawn-cup needle roller bearings.",
        "radial_only": True,
        "requires_hardened_ground_shaft_raceway": True,
        "radial_load_only": True,
        "lubricant_as_supplied": "without lubricant",
        "sealing_as_supplied": "without sealing",
        "suitable_inner_ring_reference": "IR5X8X12-XL (5 mm bore; not a drop-in match for the current 7.8885 mm pin)",
    },
    {
        "designation": "SKF 608",
        "type": "single-row deep-groove ball bearing",
        "bore_or_Fw_mm": 8.0,
        "outer_diameter_mm": 22.0,
        "width_mm": 7.0,
        "dynamic_load_C_N": 3450.0,
        "static_load_C0_N": 1370.0,
        "fatigue_limit_Pu_N": 57.0,
        "limiting_speed_rpm": 48000.0,
        "speed_rating_basis": "manufacturer limiting speed; lubrication variant not specified in this screen",
        "source": "SKF product catalogue page",
        "source_url": "https://www.skf.com/ca/fr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-608",
        "data_quality": "manufacturer product page",
        "static_safety_rule": "No application-specific SKF S0 target applied; compare C0/P0 only.",
        "radial_only": False,
        "requires_hardened_ground_shaft_raceway": False,
        "radial_load_only": False,
        "lubricant_as_supplied": "variant-dependent; not resolved in this screen",
        "sealing_as_supplied": "variant-dependent; not resolved in this screen",
        "suitable_inner_ring_reference": None,
    },
]


def load_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Required input report missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def make_report(scenario: dict, phase_load: dict, support_arch: dict) -> tuple[dict, list[dict]]:
    geometry = scenario["roller_pin_and_support_geometry"]
    load_basis = scenario["wheel_normal_load_basis"]
    front_load = float(load_basis["front_mecanum_wheel_normal_load_n"])
    rear_load = float(load_basis["rear_mecanum_wheel_normal_load_n"])
    roller_length = float(geometry["roller_axis_length_mm"])
    roller_half = roller_length / 2.0
    gap = float(geometry["roller_end_to_cartridge_inner_face_gap_mm"])
    current_width = float(geometry["cartridge_axial_width_mm"])
    wheel_radius = float(support_arch["wheel_geometry"]["roller_centreline_radius_mm"])
    axis_angle = math.radians(45.0)
    tread_radius = 44.2
    measured_tread_radius = float(scenario["current_scene_geometry"]["mean_roller_tread_outer_radial_extent_mm"])
    plate_radius = float(scenario["current_scene_geometry"]["mean_side_plate_outer_radial_extent_mm"])
    plate_inner_face_station = float(geometry["bearing_support_station_from_roller_midplane_mm"]) + current_width / 2.0 + float(scenario["inboard_standoff_geometry"]["axial_length_mm"])
    inner_bearing_face_station = roller_half + gap
    available_axial_length = plate_inner_face_station - inner_bearing_face_station
    current_support_span = float(geometry["bearing_support_span_mm"])
    pin_diameter = float(geometry["pin_diameter_mm"])
    contact = phase_load["contact_screen"]
    phase_scene_sha = phase_load["source_revisions"]["source_scene_sha256"]
    physical_scene_sha = scenario["source_scene_sha256_after"]
    if phase_scene_sha != physical_scene_sha:
        raise ValueError("Phase-aware contact report and physical load-path report use different Blender scenes")
    if not contact["all_equilibrium_screens_pass"]:
        raise ValueError("Phase-aware contact report contains failed equilibrium screens")
    if int(contact["scenario_count"]) != 324 or int(contact["wheel_roller_count"]) != 9:
        raise ValueError("Unexpected phase-aware contact coverage; refusing to apply catalog load screen")
    single_active = int(contact["single_active_roller_cases"])
    two_active = int(contact["two_active_roller_cases"])
    if single_active + two_active != int(contact["scenario_count"]):
        raise ValueError("Active-roller distribution does not reconcile to the scenario count")
    active_counts = {1: single_active, 2: two_active}

    phase_load_basis = phase_load["load_basis"]
    for name in ("front_mecanum_wheel_normal_load_n", "rear_mecanum_wheel_normal_load_n"):
        physical_value = float(load_basis[name])
        phase_value = float(phase_load_basis[name])
        if not math.isclose(physical_value, phase_value, rel_tol=0.0, abs_tol=1e-8):
            raise ValueError(f"Wheel load basis mismatch across reports for {name}: {physical_value} vs {phase_value}")

    load_rows = []
    for axle_name, wheel_load in (("front", front_load), ("rear", rear_load)):
        for active_count in (1, 2, 4):
            for factor in (1.0, 1.5, 2.0):
                reaction = wheel_load * factor / (2.0 * active_count)
                load_rows.append({
                    "axle": axle_name,
                    "wheel_load_n": wheel_load,
                    "active_rollers_assumed": active_count,
                    "dynamic_sensitivity_factor": factor,
                    "reaction_per_bearing_n": reaction,
                })

    bearing_rows = []
    for bearing in BEARINGS:
        width = float(bearing["width_mm"])
        outer_d = float(bearing["outer_diameter_mm"])
        support_station = roller_half + gap + width / 2.0
        support_span = 2.0 * support_station
        radial_station = support_station * math.cos(axis_angle)
        support_centre_radius = math.hypot(wheel_radius, radial_station)
        radial_outer_extent = support_centre_radius + outer_d / 2.0
        tread_clearance_nominal = tread_radius - radial_outer_extent
        tread_clearance_measured = measured_tread_radius - radial_outer_extent
        plate_edge_clearance = plate_radius - radial_outer_extent
        axial_margin = available_axial_length - width
        pin_length_for_1mm_end_overhang = support_span + 2.0
        load_metrics = {}
        for factor in (1.0, 1.5, 2.0):
            reaction_front = front_load * factor / 2.0  # one active roller; one of two end bearings
            c0_ratio = float(bearing["static_load_C0_N"]) / reaction_front
            c_ratio = float(bearing["dynamic_load_C_N"]) / reaction_front
            load_metrics[str(factor)] = {
                "front_reaction_per_bearing_one_active_roller_n": reaction_front,
                "C0_over_P0_basic_static_ratio": c0_ratio,
                "C_over_P_dynamic_ratio_not_a_life_result": c_ratio,
                "manufacturer_static_safety_factor_pass_if_S0_3_applies": (c0_ratio >= 3.0) if bearing["radial_only"] else None,
                "C0_required_for_S0_3_n": 3.0 * reaction_front if bearing["radial_only"] else None,
                "C0_shortfall_for_S0_3_n": max(0.0, 3.0 * reaction_front - float(bearing["static_load_C0_N"])) if bearing["radial_only"] else None,
            }
        if bearing["radial_only"]:
            s0_nominal = load_metrics["1.0"]["C0_over_P0_basic_static_ratio"]
            s0_at_1_5 = load_metrics["1.5"]["C0_over_P0_basic_static_ratio"]
            s0_at_2 = load_metrics["2.0"]["C0_over_P0_basic_static_ratio"]
            load_gate = "PASS_ONLY_AT_1X_NOT_AT_1P5X_OR_2X" if s0_nominal >= 3 and (s0_at_1_5 < 3 or s0_at_2 < 3) else ("FAILS_S0_3_AT_NOMINAL" if s0_nominal < 3 else "PASS_S0_3_ALL_CHECKED_FACTORS")
        else:
            load_gate = "BASIC_RATINGS_BELOW_OR_ABOVE_LOAD_ONLY_APPLICATION_SAFETY_NOT_ASSESSED"
        sideplate_normal_translation_per_side = max(0.0, -axial_margin) * math.sin(axis_angle)
        bearing_rows.append({
            **bearing,
            "bearing_selected": False,
            "support_station_from_roller_midplane_mm": support_station,
            "support_station_shift_vs_current_mm": support_station - (roller_half + gap + current_width / 2.0),
            "support_span_mm": support_span,
            "support_span_growth_vs_current_mm": support_span - current_support_span,
            "pin_length_for_1mm_end_overhang_mm": pin_length_for_1mm_end_overhang,
            "pin_length_growth_vs_current_mm": pin_length_for_1mm_end_overhang - float(geometry["pin_length_mm"]),
            "axial_space_available_mm": available_axial_length,
            "axial_margin_to_sideplate_mm": axial_margin,
            "axial_relayout_required_mm": max(0.0, -axial_margin),
            "sideplate_normal_translation_required_per_side_mm": sideplate_normal_translation_per_side,
            "total_wheel_width_growth_if_both_sideplates_move_outward_mm": 2.0 * sideplate_normal_translation_per_side,
            "support_centre_radial_radius_mm": support_centre_radius,
            "outer_envelope_radial_max_mm": radial_outer_extent,
            "tread_clearance_to_nominal_envelope_mm": tread_clearance_nominal,
            "tread_clearance_to_measured_scene_extent_mm": tread_clearance_measured,
            "plate_outer_radius_margin_mm": plate_edge_clearance,
            "static_dynamic_load_sensitivity": load_metrics,
            "needle_bearing_static_gate": load_gate,
            "fits_current_axial_envelope": axial_margin >= 0.0,
            "fits_current_nominal_tread_envelope": tread_clearance_nominal >= 0.0,
        })

    hk0810 = next(row for row in bearing_rows if row["designation"] == "INA HK0810")
    hk0810_boss_options = []
    for boss_od in (12.0, 13.0, 14.0):
        boss_radial_extent = hk0810["support_centre_radial_radius_mm"] + boss_od / 2.0
        hk0810_boss_options.append({
            "housing_boss_outer_diameter_mm": boss_od,
            "nominal_wall_around_12mm_cup_mm": (boss_od - 12.0) / 2.0,
            "radial_extent_mm": boss_radial_extent,
            "clearance_to_nominal_tread_envelope_mm": tread_radius - boss_radial_extent,
            "clearance_to_measured_scene_tread_extent_mm": measured_tread_radius - boss_radial_extent,
            "protrusion_beyond_sideplate_radial_extent_mm": max(0.0, boss_radial_extent - plate_radius),
        })

    source_contact_distribution = {
        "cases_total": int(contact["scenario_count"]),
        "one_active_roller": single_active,
        "two_active_rollers": two_active,
        "more_than_two_active_rollers": int(contact["scenario_count"]) - single_active - two_active,
        "phase_interval_deg": contact["phase_interval_deg"],
        "phase_step_deg": contact["phase_step_deg"],
        "wheel_roller_count": int(contact["wheel_roller_count"]),
        "all_equilibrium_screens_pass": bool(contact["all_equilibrium_screens_pass"]),
        "maximum_roller_load_share_percent": contact["maximum_roller_load_share_percent"],
        "source_scene_sha256": phase_scene_sha,
        "source_file": "simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.json",
        "interpretation": "Static rigid MuJoCo contact screen; active-count distribution is sourced from the report and is not a measured road-contact history.",
    }
    report = {
        "audit": "compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1",
        "date": "2026-12-30",
        "status": "NO_BEARING_SELECTED_CATALOG_SCREEN_IDENTIFIES_HK0810_AS_RELAYOUT_CANDIDATE_ONLY",
        "source_reports": {
            "physical_load_path": str(SCENARIO_PATH.relative_to(ROOT)),
            "phase_aware_contact": str(PHASE_LOAD_PATH.relative_to(ROOT)),
            "support_architecture_parameters": str(SUPPORT_ARCH_PATH.relative_to(ROOT)),
            "roller_centreline_radius_mm": wheel_radius,
            "source_scene_sha256_match": phase_scene_sha == physical_scene_sha,
            "source_scene_sha256": phase_scene_sha,
            "front_load_basis_matches": math.isclose(front_load, float(phase_load_basis["front_mecanum_wheel_normal_load_n"]), rel_tol=0.0, abs_tol=1e-8),
            "rear_load_basis_matches": math.isclose(rear_load, float(phase_load_basis["rear_mecanum_wheel_normal_load_n"]), rel_tol=0.0, abs_tol=1e-8),
        },
        "current_support_envelope": {
            "roller_axis_length_mm": roller_length,
            "roller_inner_face_clearance_mm": gap,
            "current_cartridge_width_mm": current_width,
            "current_bearing_support_span_mm": current_support_span,
            "available_axial_length_from_roller_inner_face_to_sideplate_inner_face_mm": available_axial_length,
            "current_pin_diameter_mm": pin_diameter,
            "nominal_pin_to_8mm_raceway_diametral_difference_mm": 8.0 - pin_diameter,
            "nominal_tread_envelope_radius_mm": tread_radius,
            "measured_scene_tread_radius_mm": measured_tread_radius,
            "measured_sideplate_radial_extent_mm": plate_radius,
            "front_wheel_normal_load_n": front_load,
            "rear_wheel_normal_load_n": rear_load,
            "load_sharing_is_measured": False,
        },
        "contact_distribution": source_contact_distribution,
        "bearing_candidates": bearing_rows,
        "HK0810_housing_boss_screen": hk0810_boss_options,
        "load_scenarios": load_rows,
        "design_guidance": {
            "Schaeffler_drawn_cup_static_safety_factor": "S0 = C0/P0 >= 3 for drawn-cup needle roller bearings.",
            "Schaeffler_drawn_cup_load_type": "HK drawn-cup bearings are radial-only; any axial support needs a separate thrust bearing/washer arrangement.",
            "Schaeffler_drawn_cup_support": "Thin drawn outer cup must be rigidly supported over full circumference and full width by a cylindrical housing seat.",
            "Schaeffler_direct_raceway": "Without inner ring, shaft raceway requires h6 diameter class, IT3 roundness, IT3 parallelism, Ra <= 0.2 micrometre, and surface hardness >= 670 HV.",
            "Schaeffler_axial_scope": "HK drawn-cup needle bearings are pure radial bearings; axial reaction requires a separate axial bearing solution.",
            "Schaeffler_misalignment": "Not suitable for shaft misalignment compensation; no generic permissible angular value is supplied.",
            "housing_bore_steel_or_cast_iron": "N6 bore tolerance; IT5/2 roundness and parallelism; Ra <= 0.8 micrometre per Schaeffler guidance.",
        },
        "decision": {
            "MR128ZZ": "Rejected as a single support bearing for the current one-active-roller nominal load: its basic static rating 274 N is below the provisional 932.98 N per-bearing reaction; radial dimension fits but axial width differs from current proxy.",
            "HK0808": "Axially fits with only about 0.491 mm remaining, but C0/P0 is about 2.79 at nominal one-roller load, below Schaeffler S0 >= 3. A true 12 mm housing bore and hardened/ground raceway are absent.",
            "HK0810": "Best catalog lead in the current radial envelope: C0/P0 about 4.23 at nominal one-roller load. However, width 10 mm exceeds the current axial space by about 1.509 mm; the existing support is not a full-width Ø12 housing seat; the current pin is not a specified 8 mm hardened/ground raceway; S0 falls below 3 at 1.5x and 2.0x sensitivity loads.",
            "SKF_608": "Basic static rating exceeds the nominal one-bearing reaction, but 22 mm OD exceeds the current nominal radial tread envelope by several millimetres; not a direct packaging candidate.",
            "overall": "Do not select or purchase any bearing from this screen. HK0810 is only a geometry/load-study lead: it requires roughly 1.509 mm more axial space per side along the roller axis (about 1.067 mm normal movement per side for a 45-degree axis), and its support span/pin length would grow about 8 mm. A separate radial-only seat and axial-load solution are required. The next CAD study must provide a full-circumference rigid cup seat, a viable shaft raceway/inner-ring option, axial location, and vehicle-envelope checks before selection.",
        },
        "limitations": [
            "Loads are provisional vehicle-model reactions, not measured wheel loads; the active roller count comes from a rigid static contact screen.",
            "C/P and C0/P0 ratios are screens, not bearing life, application factors, or approval; the full load spectrum, speed, oscillation, lubrication, contamination and axial loads are missing.",
            "The Schaeffler S0 >= 3 requirement is applied only to the drawn-cup needle bearing candidates, not generalized to the ball bearings.",
            "The 8.491 mm axial envelope is a geometric estimate along the roller support axis. It does not account for assembly tolerance, cup shoulders, retaining lips, seals, lead-in chamfers or service access.",
            "The current Ø7.8885 pin has no specified material, hardness, surface finish or fit. Relative to an 8 mm HK direct raceway, its nominal diameter is 0.11147 mm smaller; no h6 shaft tolerance, IT3 roundness/parallelism or Ra 0.2 micrometre finish is established.",
            "The HK0810 sheet lists optional inner ring IR5X8X12-XL, whose 5 mm bore is not a drop-in match for the current Ø7.8885 mm pin. A direct raceway or a separately engineered inner-ring solution would be required.",
            "HK0810 is listed without lubricant and without sealing. Lubrication, sealing and contamination control have not been designed.",
            "The current integrated support is not a 12 mm housing bore: it is a tapered through-bore sleeve. It cannot be treated as the required rigid outer-cup seat.",
            "No CAD modification, material selection, bearing purchase, FEA, proof test, structural release, manufacturing release or loaded operation is authorized.",
        ],
        "authorizations": {
            "bearing_selected": False,
            "shaft_raceway_selected": False,
            "housing_seat_selected": False,
            "material_selected": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
            "loaded_operation_authorized": False,
        },
    }
    csv_rows = []
    for row in bearing_rows:
        for factor in (1.0, 1.5, 2.0):
            metrics = row["static_dynamic_load_sensitivity"][str(factor)]
            csv_rows.append({
                "bearing": row["designation"],
                "bore_or_Fw_mm": row["bore_or_Fw_mm"],
                "outer_diameter_mm": row["outer_diameter_mm"],
                "width_mm": row["width_mm"],
                "dynamic_C_N": row["dynamic_load_C_N"],
                "static_C0_N": row["static_load_C0_N"],
                "factor": factor,
                "front_reaction_per_bearing_one_active_roller_n": metrics["front_reaction_per_bearing_one_active_roller_n"],
                "C_over_P": metrics["C_over_P_dynamic_ratio_not_a_life_result"],
                "C0_over_P0": metrics["C0_over_P0_basic_static_ratio"],
                "S0_3_pass_if_applicable": metrics["manufacturer_static_safety_factor_pass_if_S0_3_applies"],
                "axial_margin_mm": row["axial_margin_to_sideplate_mm"],
                "sideplate_normal_translation_per_side_mm": row["sideplate_normal_translation_required_per_side_mm"],
                "tread_clearance_mm": row["tread_clearance_to_nominal_envelope_mm"],
            })
    return report, csv_rows


def main() -> None:
    scenario = load_json(SCENARIO_PATH)
    phase_load = load_json(PHASE_LOAD_PATH)
    support_arch = load_json(SUPPORT_ARCH_PATH)
    report, csv_rows = make_report(scenario, phase_load, support_arch)
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(csv_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(csv_rows)
    print(json.dumps({
        "status": report["status"],
        "current_support_envelope": report["current_support_envelope"],
        "bearing_candidates": [
            {
                "designation": row["designation"],
                "dimensions_mm": [row["bore_or_Fw_mm"], row["outer_diameter_mm"], row["width_mm"]],
                "C_N": row["dynamic_load_C_N"],
                "C0_N": row["static_load_C0_N"],
                "axial_margin_mm": row["axial_margin_to_sideplate_mm"],
                "sideplate_normal_translation_per_side_mm": row["sideplate_normal_translation_required_per_side_mm"],
                "tread_clearance_mm": row["tread_clearance_to_nominal_envelope_mm"],
                "load_gate": row["needle_bearing_static_gate"],
            }
            for row in report["bearing_candidates"]
        ],
        "HK0810_housing_boss_screen": report["HK0810_housing_boss_screen"],
        "outputs": [str(OUTPUT_JSON), str(OUTPUT_CSV)],
    }, indent=2))


if __name__ == "__main__":
    main()
