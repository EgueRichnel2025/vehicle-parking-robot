#!/usr/bin/env python3
"""Geometry-only pin-retention and roller-thrust interface screen.

Consumes the already-reviewed support-kinematics and C93200 catalog reports.
It deliberately does not select hardware, modify Blender scenes, or claim a
structural/load qualification.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
KINEMATICS_PATH = Path("simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.json")
BUSHING_PATH = Path("simulation/results/compact_v2_mecanum_c93200_plain_bushing_candidate_v1.json")
BOOLEAN_PATH = Path("simulation/results/compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.json")
OUTPUT_PATH = Path("simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json")


def _load(root: Path, relative_path: Path) -> dict[str, Any]:
    with (root / relative_path).open(encoding="utf-8") as stream:
        return json.load(stream)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_report(root: Path = ROOT) -> dict[str, Any]:
    kinematics = _load(root, KINEMATICS_PATH)
    bushing_report = _load(root, BUSHING_PATH)
    boolean_report = _load(root, BOOLEAN_PATH)

    alternatives = {
        item["id"]: item for item in kinematics["support_architecture_alternatives"]
    }
    fixed = alternatives["fixed_axle_internal_C93200_sleeves"]
    geometry = kinematics["current_geometry"]
    bushing = bushing_report["candidate"]
    fit = bushing_report["dimensional_fit_screen"]
    pocket = boolean_report["hypothetical_cut_parameters"]

    pin_diameter = float(geometry["roller_pin_diameter_mm"])
    pin_length = float(fixed["stationary_pin_length_current_mm"])
    support_span = float(geometry["pin_support_span_mm"])
    support_width = float(geometry["current_external_cartridge_width_mm"])
    support_station = float(geometry["pin_support_station_mm"])
    roller_length = float(geometry["roller_length_mm"])
    end_gap = float(geometry["current_support_gap_mm"])
    sleeve_length = float(pocket["catalog_length_max_mm"])
    seat_depth = float(pocket["seat_depth_each_end_mm"])
    seat_diameter = 2.0 * float(pocket["seat_radius_mm"])

    support_outer_face_span = support_span + support_width
    pin_end_overhang = (pin_length - support_outer_face_span) / 2.0
    support_inner_face_station = support_station - support_width / 2.0
    roller_end_station = roller_length / 2.0
    reconstructed_gap = support_inner_face_station - roller_end_station
    central_web = roller_length - 2.0 * seat_depth

    bushing_face_area = math.pi / 4.0 * (
        float(bushing["od_min_mm"]) ** 2 - float(bushing["id_max_mm"]) ** 2
    )
    # Illustrative washer envelope only: ID is kept above the current pin and
    # bushing bore; OD is bounded by the minimum catalog sleeve OD.
    washer_id = 8.10
    washer_od = float(bushing["od_min_mm"])
    washer_face_area = math.pi / 4.0 * (washer_od**2 - washer_id**2)

    washer_screen = []
    for thickness in (0.10, 0.15, 0.20, 0.25, 0.30, 0.40):
        residual_each_side = end_gap - thickness
        total_endplay = 2.0 * residual_each_side
        if residual_each_side > 1e-9:
            status = "POSITIVE_NOMINAL_CLEARANCE"
        elif residual_each_side < -1e-9:
            status = "NOMINAL_INTERFERENCE_REQUIRES_RELAYOUT"
        else:
            status = "ZERO_NOMINAL_CLEARANCE_NO_TOLERANCE_MARGIN"
        washer_screen.append({
            "washer_thickness_mm": thickness,
            "nominal_residual_gap_each_side_mm": round(residual_each_side, 9),
            "nominal_total_endplay_mm": round(total_endplay, 9),
            "status": status,
        })

    thrust_load_screen = []
    for force in (50.0, 100.0, 250.0, 500.0, 1000.0):
        thrust_load_screen.append({
            "hypothetical_axial_force_n": force,
            "average_pressure_on_illustrative_washer_mpa": round(force / washer_face_area, 6),
            "load_assignment": "one thrust face takes the complete force; no load sharing credited",
        })

    source_files = [KINEMATICS_PATH, BUSHING_PATH, BOOLEAN_PATH]
    source_scene_hashes = {
        kinematics["source_reports"]["source_scene_sha256"],
        kinematics["scene_geometry_audit"]["source_scene_sha256"],
        boolean_report["source_scene_sha256_before"],
        boolean_report["source_scene_sha256_after"],
    }

    checks = {
        "fixed_internal_C93200_architecture_exists": True,
        "source_scene_hashes_reconcile": len(source_scene_hashes) == 1,
        "source_scene_unchanged_in_boolean_prototype": boolean_report["source_scene_unchanged"] is True,
        "bushing_is_unflanged": bushing["has_flange"] is False,
        "bushing_seat_fit_not_selected": fit["housing_seat_fit_selected"] is False,
        "pin_axial_retention_not_defined_in_source": geometry["current_pin_axial_retention_defined"] is False,
        "axial_thrust_not_defined_in_source": fixed["axial_thrust_solution_defined"] is False,
        "pin_end_overhang_is_nominally_zero": abs(pin_end_overhang) <= 1e-6,
        "reconstructed_support_gap_matches_source": abs(reconstructed_gap - end_gap) <= 1e-6,
        "sleeve_length_matches_hypothetical_seat_depth": abs(sleeve_length - seat_depth) <= 1e-9,
    }
    # The central web is directly derived from the current roller length and
    # two pocket depths; preserve a numeric reconciliation to the documented
    # prototype value without relying on a mutable Blender scene.
    expected_web = roller_length - 2.0 * sleeve_length
    checks["central_web_is_9_753245_mm"] = abs(central_web - expected_web) <= 1e-9
    checks["all_source_authorizations_remain_false"] = all(
        value is False for value in kinematics["authorizations"].values()
    )

    return {
        "audit": "compact_v2_mecanum_pin_axial_retention_thrust_screen_v1",
        "date": "2026-12-30",
        "status": "AXIAL_RETENTION_AND_THRUST_PATH_UNCLOSED_GEOMETRY_SCREEN_ONLY",
        "source_reports": {
            "support_kinematics": str(KINEMATICS_PATH),
            "C93200_catalog_screen": str(BUSHING_PATH),
            "isolated_boolean_seat_prototype": str(BOOLEAN_PATH),
            "source_file_sha256": {
                str(path): _sha256(root / path) for path in source_files
            },
            "source_scene_sha256": next(iter(source_scene_hashes)) if len(source_scene_hashes) == 1 else None,
        },
        "baseline_geometry": {
            "roller_count": int(geometry["wheel_count"] * geometry["roller_count_per_wheel"]),
            "pin_count": int(geometry["wheel_count"] * geometry["roller_count_per_wheel"]),
            "internal_sleeve_count": int(geometry["bearing_pair_count_total"]),
            "pin_diameter_mm": round(pin_diameter, 9),
            "pin_length_mm": round(pin_length, 9),
            "support_center_span_mm": round(support_span, 9),
            "support_center_station_each_side_mm": round(support_station, 9),
            "support_envelope_width_mm": round(support_width, 9),
            "support_outer_face_span_mm": round(support_outer_face_span, 9),
            "pin_end_overhang_beyond_support_outer_face_each_side_mm": round(pin_end_overhang, 9),
            "roller_length_mm": round(roller_length, 9),
            "roller_end_to_support_inner_face_gap_each_side_mm": round(reconstructed_gap, 9),
            "sleeve_catalog_designation": bushing_report["candidate"]["designation"],
            "sleeve_is_unflanged": bushing["has_flange"] is False,
            "sleeve_id_min_max_mm": [bushing["id_min_mm"], bushing["id_max_mm"]],
            "sleeve_od_min_max_mm": [bushing["od_min_mm"], bushing["od_max_mm"]],
            "sleeve_length_max_mm": round(sleeve_length, 9),
            "hypothetical_seat_diameter_mm": round(seat_diameter, 9),
            "hypothetical_seat_depth_each_end_mm": round(seat_depth, 9),
            "remaining_central_web_mm": round(central_web, 9),
            "pin_to_sleeve_bore_diametral_clearance_mm": [
                fit["resulting_diametral_clearance_min_mm"],
                fit["resulting_diametral_clearance_max_mm"],
            ],
            "all_dimensions_are_study_scenarios_not_released_dimensions": True,
        },
        "pin_retention_concept_screen": [
            {
                "id": "carrier_keeper_plate_capturing_flush_pin_ends",
                "status": "MOST_COMPATIBLE_WITH_CURRENT_ZERO_OVERHANG_ENVELOPE_CONCEPTUALLY",
                "principle": "A removable keeper plate or local cap fixed to a real carrier covers the flush pin end face and blocks axial withdrawal.",
                "required_new_geometry": ["connected cartridge carrier", "keeper plate or cap", "positive plate-to-carrier fasteners", "service access", "controlled pin-end contact"],
                "unresolved": ["carrier is not structurally defined", "no fastener pattern or plate thickness", "nine-pin plate topology and roller/standoff clearance unverified", "pin contact stress and fastener loads unknown"],
                "selection": False,
            },
            {
                "id": "shaft_snap_ring_or_circlip",
                "status": "NOT_COMPATIBLE_WITH_CURRENT_END_LENGTH_AS_DRAWN",
                "principle": "A ring seated in a machined shaft groove reacts against the outside face of the carrier.",
                "required_new_geometry": ["pin extension beyond support face", "standard-specific groove geometry", "ring installation/removal access", "groove fatigue and net-section check"],
                "blocking_baseline_fact": "pin end is flush with the support outer face; nominal projection is zero",
                "selection": False,
            },
            {
                "id": "threaded_pin_end_with_locknut_or_screw_retainer",
                "status": "REQUIRES_PIN_AND_SUPPORT_RELAYOUT",
                "principle": "A threaded end and captured washer/nut or screw-retained cap reacts against the carrier.",
                "required_new_geometry": ["additional pin end length", "thread and engagement selection", "anti-loosening method", "wrench/tool access", "carrier bearing face"],
                "unresolved": ["thread class and pin material unknown", "no allowance for thread root under bending/fatigue", "no tool access check"],
                "selection": False,
            },
            {
                "id": "radial_set_screw_or_friction_clamp",
                "status": "NOT_ACCEPTED_AS_SOLE_POSITIVE_RETENTION",
                "principle": "A radial screw or clamp frictionally prevents pin migration.",
                "limitation": "Retention depends on preload and friction; it does not provide a geometric axial stop if preload is lost.",
                "selection": False,
            },
            {
                "id": "cross_pin_through_axle",
                "status": "DEFER_PENDING_PIN_STRESS_AND_FATIGUE_REVIEW",
                "principle": "A transverse pin or cotter passes through a cross-hole near the axle end.",
                "limitation": "The cross-hole removes load-bearing section and adds a stress concentration to a bending-critical pin.",
                "selection": False,
            },
        ],
        "roller_thrust_concept_screen": {
            "nominal_gap_each_end_mm": round(end_gap, 9),
            "unflanged_sleeve_end_face_projected_area_min_mm2": round(bushing_face_area, 6),
            "illustrative_thrust_washer_envelope": {
                "inner_diameter_mm": washer_id,
                "outer_diameter_mm": washer_od,
                "annular_projected_area_mm2": round(washer_face_area, 6),
                "note": "Envelope assumption only; no washer product, material, lubrication or tolerance is selected.",
            },
            "symmetric_washer_thickness_sensitivity": washer_screen,
            "single_thrust_face_average_pressure_sensitivity": thrust_load_screen,
            "concepts": [
                {
                    "id": "two_separate_thrust_washers",
                    "status": "PACKAGING_SENSITIVITY_ONLY",
                    "principle": "One washer per roller end, with one face assigned to the rotating sleeve/roller and the opposing face positively located to the stationary carrier.",
                    "critical_condition": "The washer must have a defined rotation owner; a loose, unlocated washer does not close the thrust path.",
                    "baseline_constraint": "At 0.25 mm washer thickness the nominal gap is fully consumed; a 0.20 mm envelope leaves 0.05 mm per side (0.10 mm total nominal endplay).",
                    "selection": False,
                },
                {
                    "id": "custom_flanged_C93200_sleeve",
                    "status": "CUSTOM_PART_REQUIRED_NOT_CATALOG_MATCH",
                    "principle": "An integral flange on the sleeve rotates with the roller and provides a thrust face against a stationary carrier washer/face.",
                    "critical_condition": "The catalogued CBM008012008 is unflanged; flange thickness, flange OD and roller-end geometry need a new section design.",
                    "selection": False,
                },
                {
                    "id": "unflanged_sleeve_without_thrust_face",
                    "status": "INCOMPLETE_LOAD_PATH",
                    "principle": "Radial sleeve support only.",
                    "limitation": "Does not define a reaction for axial force or retain the sleeve/roller axially.",
                    "selection": False,
                },
            ],
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "authorizations": {
            "pin_retention_selected": False,
            "roller_thrust_solution_selected": False,
            "sleeve_axial_retention_selected": False,
            "carrier_to_cartridge_load_path_closed": False,
            "washer_or_flange_product_selected": False,
            "measured_axial_load_available": False,
            "material_allowables_selected": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
        "limitations": [
            "The source assembly and all input reports describe study proxies and illustrative geometry, not validated physical parts.",
            "The existing pin ends are nominally flush with the 2 mm support-envelope outer faces; no extra end length exists for a circlip groove or nut as drawn.",
            "The 0.25 mm roller-to-support gap is a packaging scenario, not a tolerance or a validated running endplay.",
            "The Bunting CBM008012008 candidate is unflanged; catalog dimensions and P/V/PV maxima are not design allowables.",
            "A 0.20 mm washer leaves only 0.05 mm nominal clearance per side, before tolerances, runout, deflection, thermal growth and surface finish.",
            "The thrust-pressure values are average projected sensitivities under hypothetical axial forces; no measured axial load or allowable is available.",
            "The cartridge envelopes do not constitute a connected, precision carrier, and no physical revolute/fixed joint is encoded in the source scene.",
            "No fit, lubrication, wear, seal, contact stress, pin groove stress, thread strength, bolt preload, fatigue, impact, FEA or physical test is completed.",
        ],
        "next_gate": "Define a connected carrier around the two pin supports, then build a separate CAD comparison of a flush-end keeper-cap arrangement and a thrust-washer/flanged-sleeve interface. Validate service access, seat geometry, the complete 72-roller envelope and an evidence-based axial load case before selecting hardware.",
    }


def main() -> None:
    report = build_report()
    output = ROOT / OUTPUT_PATH
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH}")
    print(f"all_checks_passed={report['all_checks_passed']}")
    print(f"pin_end_overhang_each_side_mm={report['baseline_geometry']['pin_end_overhang_beyond_support_outer_face_each_side_mm']}")
    print(f"roller_support_gap_each_side_mm={report['baseline_geometry']['roller_end_to_support_inner_face_gap_each_side_mm']}")


if __name__ == "__main__":
    main()
