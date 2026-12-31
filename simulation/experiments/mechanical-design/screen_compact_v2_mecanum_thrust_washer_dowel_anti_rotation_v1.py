#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen parametric dowel anti-rotation concepts for the Compact V2 Mecanum thrust washer.

This is a geometry-only concept/sensitivity screen. It does not edit Blender geometry,
select hardware, validate torque capacity, or release a design.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SUPPORT_JSON = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.json"
SOURCE_SUPPORT_CSV = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.csv"
SOURCE_THRUST_JSON = ROOT / "simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.csv"

SUPPORT_SHOULDER_OD_SCENARIOS_MM = (12.00, 12.05, 12.10)
WASHER_ID_MM = 8.10
WASHER_OD_MM = 12.05
WASHER_THICKNESS_SCENARIOS_MM = (0.10, 0.125)
WASHER_THICKNESS_TOLERANCE_MM = 0.02
GAP_TOLERANCE_PER_END_MM = 0.05
SUPPORT_FACE_BORE_MM = 8.088530451232796
SUPPORT_FACE_BASE_OD_MM = 12.00
POST_RADIAL_POSITION_MM = 5.10
POST_HEIGHT_MM = 0.06
POST_HOLE_DIAMETRAL_CLEARANCE_MM = 0.10
MIN_SUPPORT_FRACTION = 0.98
MIN_BUSHING_FACE_COVERAGE = 0.98
TORQUE_SENSITIVITY_NM = (0.01, 0.05, 0.10)

POST_LAYOUTS = (
    {"layout": "SINGLE_DOWEL_0.40_0.50", "post_count": 1, "post_diameter_mm": 0.40, "hole_diameter_mm": 0.50},
    {"layout": "SINGLE_DOWEL_0.50_0.60", "post_count": 1, "post_diameter_mm": 0.50, "hole_diameter_mm": 0.60},
    {"layout": "DUAL_DOWEL_0.35_0.45", "post_count": 2, "post_diameter_mm": 0.35, "hole_diameter_mm": 0.45},
    {"layout": "DUAL_DOWEL_0.40_0.50", "post_count": 2, "post_diameter_mm": 0.40, "hole_diameter_mm": 0.50},
    {"layout": "TRIPLE_DOWEL_0.20_0.30", "post_count": 3, "post_diameter_mm": 0.20, "hole_diameter_mm": 0.30},
    {"layout": "TRIPLE_DOWEL_0.25_0.35", "post_count": 3, "post_diameter_mm": 0.25, "hole_diameter_mm": 0.35},
    {"layout": "TRIPLE_DOWEL_0.30_0.40", "post_count": 3, "post_diameter_mm": 0.30, "hole_diameter_mm": 0.40},
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def annulus_area(outer_diameter_mm: float, inner_diameter_mm: float) -> float:
    if outer_diameter_mm <= inner_diameter_mm:
        return 0.0
    return math.pi * 0.25 * (outer_diameter_mm**2 - inner_diameter_mm**2)


def read_support_sites() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    source = json.loads(SOURCE_SUPPORT_JSON.read_text(encoding="utf-8"))
    sites: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    with SOURCE_SUPPORT_CSV.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = (row["robot_end"], row["wheel_position"], row["roller_index"], row["support_side"])
            sites.setdefault(key, {
                "robot_end": row["robot_end"],
                "wheel_position": row["wheel_position"],
                "roller_index": int(row["roller_index"]),
                "support_side": row["support_side"],
                "wheel_root": row["wheel_root"],
                "support_name": row["support_name"],
                "measured_nominal_gap_mm": float(row["measured_nominal_gap_mm"]),
                "support_axial_thickness_mm": float(row["support_axial_thickness_mm"]),
                "pin_centerline_offset_mm": float(row["pin_centerline_offset_mm"]),
                "support_centerline_offset_mm": float(row["support_centerline_offset_mm"]),
            })
    result = list(sites.values())
    if len(result) != 144:
        raise ValueError(f"Expected 144 unique support-end sites, found {len(result)}")
    if len({item["wheel_root"] for item in result}) != 8:
        raise ValueError("Expected eight wheel roots in the upstream support-face audit")
    if any(item["measured_nominal_gap_mm"] <= 0.0 for item in result):
        raise ValueError("Upstream support report contains a non-positive nominal gap")

    expected_area = annulus_area(SUPPORT_FACE_BASE_OD_MM, SUPPORT_FACE_BORE_MM)
    with SOURCE_SUPPORT_CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    measured = [float(row["support_nominal_annular_face_area_mm2"]) for row in rows]
    if max(abs(area - expected_area) for area in measured) > 1e-6:
        raise ValueError("Support bore/OD constants no longer reproduce the upstream annular face area")
    if source["source_files"]["scene_unchanged"] is not True:
        raise ValueError("Upstream source scene was not verified unchanged")
    return result, source


def post_layout_metrics(layout: dict[str, Any]) -> dict[str, float]:
    count = int(layout["post_count"])
    post_d = float(layout["post_diameter_mm"])
    hole_d = float(layout["hole_diameter_mm"])
    radial_clearance = 0.5 * (hole_d - post_d)
    if count < 1 or radial_clearance <= 0.0:
        raise ValueError(f"Invalid post/hole geometry: {layout}")
    if not math.isclose(hole_d - post_d, POST_HOLE_DIAMETRAL_CLEARANCE_MM, abs_tol=1e-12):
        raise ValueError(f"Post/hole clearance differs from the declared scenario: {layout}")
    hole_area = count * math.pi * 0.25 * hole_d**2
    hole_edge_margin_outer = (WASHER_OD_MM / 2.0) - (POST_RADIAL_POSITION_MM + hole_d / 2.0)
    hole_edge_margin_inner = (POST_RADIAL_POSITION_MM - hole_d / 2.0) - (WASHER_ID_MM / 2.0)
    min_edge_margin = min(hole_edge_margin_outer, hole_edge_margin_inner)
    one_way_angular_play_deg = math.degrees(math.atan2(radial_clearance, POST_RADIAL_POSITION_MM))
    post_area = math.pi * 0.25 * post_d**2
    return {
        "total_washer_hole_area_mm2": hole_area,
        "radial_pin_hole_clearance_mm": radial_clearance,
        "diametral_pin_hole_clearance_mm": hole_d - post_d,
        "minimum_hole_edge_margin_to_washer_annulus_mm": min_edge_margin,
        "one_way_angular_free_play_deg": one_way_angular_play_deg,
        "peak_to_peak_angular_free_play_deg": 2.0 * one_way_angular_play_deg,
        "post_cross_section_area_mm2_each": post_area,
    }


def shear_sensitivity(layout: dict[str, Any], torque_nm: float, *, equal_share: bool) -> float:
    count = int(layout["post_count"])
    area = math.pi * 0.25 * float(layout["post_diameter_mm"]) ** 2
    loaded_posts = count if equal_share else 1
    force_n = (torque_nm * 1000.0) / (POST_RADIAL_POSITION_MM * loaded_posts)
    return force_n / area  # N/mm² = MPa


def audit() -> dict[str, Any]:
    sites, source_support = read_support_sites()
    thrust = json.loads(SOURCE_THRUST_JSON.read_text(encoding="utf-8"))
    sleeve = thrust["baseline_geometry"]
    bushing_od_min, bushing_od_max = map(float, sleeve["sleeve_od_min_max_mm"])
    bushing_id_min, bushing_id_max = map(float, sleeve["sleeve_id_min_max_mm"])
    bushing_face_area = annulus_area(bushing_od_min, bushing_id_max)
    washer_area = annulus_area(WASHER_OD_MM, WASHER_ID_MM)

    rows: list[dict[str, Any]] = []
    support_summary: dict[str, Any] = {}
    pass_counts: dict[str, int] = defaultdict(int)
    for support_od in SUPPORT_SHOULDER_OD_SCENARIOS_MM:
        per_layout: dict[str, Any] = {}
        support_face_area = annulus_area(support_od, SUPPORT_FACE_BORE_MM)
        for layout in POST_LAYOUTS:
            post = post_layout_metrics(layout)
            layout_counts = {"passing_site_thickness_rows": 0, "total_site_thickness_rows": 0}
            for thickness in WASHER_THICKNESS_SCENARIOS_MM:
                for site in sites:
                    hole_area = post["total_washer_hole_area_mm2"]
                    support_overlap_area = annulus_area(
                        min(WASHER_OD_MM, support_od),
                        max(WASHER_ID_MM, SUPPORT_FACE_BORE_MM),
                    )
                    support_contact_area = max(0.0, support_overlap_area - hole_area)
                    bushing_overlap_area = annulus_area(
                        min(WASHER_OD_MM, bushing_od_min),
                        max(WASHER_ID_MM, bushing_id_max),
                    )
                    bushing_contact_area = max(0.0, bushing_overlap_area - hole_area)
                    supported_fraction = support_contact_area / washer_area
                    support_face_coverage = support_contact_area / support_face_area
                    bushing_coverage = bushing_contact_area / bushing_face_area

                    radial_shoulder_margin = 0.5 * (support_od - WASHER_OD_MM)
                    min_washer_thickness = thickness - WASHER_THICKNESS_TOLERANCE_MM
                    post_tip_clearance = min_washer_thickness - POST_HEIGHT_MM
                    gap = float(site["measured_nominal_gap_mm"])
                    residual_gap_nominal = gap - thickness
                    residual_gap_worst = gap - GAP_TOLERANCE_PER_END_MM - (thickness + WASHER_THICKNESS_TOLERANCE_MM)
                    post_below_washer_top = post_tip_clearance > 0.0
                    geometry_pass = (
                        supported_fraction >= MIN_SUPPORT_FRACTION
                        and bushing_coverage >= MIN_BUSHING_FACE_COVERAGE
                        and radial_shoulder_margin >= 0.0
                        and post["minimum_hole_edge_margin_to_washer_annulus_mm"] > 0.0
                        and post["radial_pin_hole_clearance_mm"] > 0.0
                        and post_below_washer_top
                        and residual_gap_worst > 0.0
                    )
                    row = {
                        **site,
                        "support_shoulder_od_scenario_mm": support_od,
                        "support_face_bore_mm": SUPPORT_FACE_BORE_MM,
                        "washer_id_mm": WASHER_ID_MM,
                        "washer_od_mm": WASHER_OD_MM,
                        "washer_thickness_scenario_mm": thickness,
                        "washer_minimum_thickness_scenario_mm": min_washer_thickness,
                        "layout": layout["layout"],
                        "post_count": layout["post_count"],
                        "post_diameter_mm": layout["post_diameter_mm"],
                        "washer_hole_diameter_mm": layout["hole_diameter_mm"],
                        "post_radial_position_mm": POST_RADIAL_POSITION_MM,
                        "post_height_mm": POST_HEIGHT_MM,
                        **post,
                        "washer_nominal_annular_area_mm2": washer_area,
                        "support_nominal_annular_face_area_mm2": support_face_area,
                        "support_contact_area_after_holes_mm2": support_contact_area,
                        "washer_supported_area_fraction_after_holes": supported_fraction,
                        "support_face_contact_fraction_after_holes": support_face_coverage,
                        "bushing_minimum_end_face_area_mm2": bushing_face_area,
                        "washer_to_bushing_contact_area_after_holes_mm2": bushing_contact_area,
                        "bushing_end_face_coverage_fraction_after_holes": bushing_coverage,
                        "support_shoulder_radial_margin_mm": radial_shoulder_margin,
                        "post_tip_clearance_to_minimum_washer_top_mm": post_tip_clearance,
                        "nominal_residual_gap_per_end_mm": residual_gap_nominal,
                        "worst_case_residual_gap_per_end_mm": residual_gap_worst,
                        "post_below_washer_top_in_illustrative_stack": post_below_washer_top,
                        "geometry_only_concept_screen_pass": geometry_pass,
                        "not_a_hardware_or_design_selection": True,
                    }
                    for torque_nm in TORQUE_SENSITIVITY_NM:
                        tag = f"{torque_nm:.2f}".replace(".", "p")
                        row[f"post_shear_equal_share_at_{tag}_nm_mpa"] = shear_sensitivity(layout, torque_nm, equal_share=True)
                        row[f"post_shear_one_post_carries_all_at_{tag}_nm_mpa"] = shear_sensitivity(layout, torque_nm, equal_share=False)
                    rows.append(row)
                    layout_counts["total_site_thickness_rows"] += 1
                    if geometry_pass:
                        layout_counts["passing_site_thickness_rows"] += 1
                        pass_counts[f"OD{support_od:.2f}:{layout['layout']}:T{thickness:.3f}"] += 1
            per_layout[layout["layout"]] = {
                **layout,
                **post,
                **layout_counts,
                "equal_share_shear_mpa_at_0p10_nm": shear_sensitivity(layout, 0.10, equal_share=True),
                "one_post_takes_all_shear_mpa_at_0p10_nm": shear_sensitivity(layout, 0.10, equal_share=False),
            }
        support_summary[f"{support_od:.2f}"] = {
            "support_shoulder_od_mm": support_od,
            "radial_shoulder_margin_to_washer_mm": 0.5 * (support_od - WASHER_OD_MM),
            "nominal_annular_support_face_area_mm2": support_face_area,
            "layout_results": per_layout,
        }

    passing_layouts_at_1210 = [
        name for name, item in support_summary["12.10"]["layout_results"].items()
        if item["passing_site_thickness_rows"] == 144 * len(WASHER_THICKNESS_SCENARIOS_MM)
    ]
    scene_source = source_support["source_files"]["scene"]
    return {
        "audit": "compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1",
        "date": date.today().isoformat(),
        "status": "GEOMETRY_ONLY_ANTI_ROTATION_CONCEPT_SCREEN_NOT_SELECTED",
        "source_files": {
            "upstream_support_face_report": {
                "path": str(SOURCE_SUPPORT_JSON.relative_to(ROOT)),
                "sha256": sha256(SOURCE_SUPPORT_JSON),
            },
            "upstream_support_face_csv": {
                "path": str(SOURCE_SUPPORT_CSV.relative_to(ROOT)),
                "sha256": sha256(SOURCE_SUPPORT_CSV),
            },
            "pin_thrust_report": {
                "path": str(SOURCE_THRUST_JSON.relative_to(ROOT)),
                "sha256": sha256(SOURCE_THRUST_JSON),
            },
            "original_blender_scene": scene_source,
            "original_blender_scene_sha256_before_and_after_upstream_audit": source_support["source_files"]["scene_sha256_after"],
            "scene_modified_by_this_screen": False,
        },
        "inventory": {
            "wheel_assemblies": len({site["wheel_root"] for site in sites}),
            "rollers": 72,
            "stationary_pins": 72,
            "support_end_sites": len(sites),
            "support_shoulder_od_scenarios": len(SUPPORT_SHOULDER_OD_SCENARIOS_MM),
            "post_hole_layouts": len(POST_LAYOUTS),
            "washer_thickness_scenarios": len(WASHER_THICKNESS_SCENARIOS_MM),
            "scenario_rows": len(rows),
        },
        "scenario_assumptions": {
            "washer_id_mm": WASHER_ID_MM,
            "washer_od_mm": WASHER_OD_MM,
            "washer_thickness_scenarios_mm": list(WASHER_THICKNESS_SCENARIOS_MM),
            "washer_thickness_tolerance_mm": WASHER_THICKNESS_TOLERANCE_MM,
            "support_shoulder_od_scenarios_mm": list(SUPPORT_SHOULDER_OD_SCENARIOS_MM),
            "support_bore_mm": SUPPORT_FACE_BORE_MM,
            "post_radial_position_mm": POST_RADIAL_POSITION_MM,
            "post_height_mm": POST_HEIGHT_MM,
            "post_hole_diametral_clearance_mm": POST_HOLE_DIAMETRAL_CLEARANCE_MM,
            "gap_tolerance_per_end_mm": GAP_TOLERANCE_PER_END_MM,
            "inherited_tolerances_are_exploratory_not_controlled_drawings": True,
            "bushing_od_min_max_mm": [bushing_od_min, bushing_od_max],
            "bushing_id_min_max_mm": [bushing_id_min, bushing_id_max],
            "bushing_end_face_area_uses_od_min_and_id_max_mm2": bushing_face_area,
            "support_face_model": "ideal_annular_face_from_upstream_proxy_bore_and_candidate_shoulder_OD",
            "washer_holes_model": "circular_through_holes_at_5.10_mm_pitch_radius; hole area deducted from ideal face overlap",
            "post_layouts": list(POST_LAYOUTS),
            "torque_sensitivity_scenarios_nm": list(TORQUE_SENSITIVITY_NM),
            "torque_values_are_unmeasured_sensitivity_inputs_not_service_loads": True,
        },
        "screen_summary": {
            "passing_site_thickness_rows": sum(pass_counts.values()),
            "passing_scenarios_by_support_od_and_layout": dict(sorted(pass_counts.items())),
            "layouts_passing_all_144_sites_and_both_thicknesses_at_support_od_12_10_mm": passing_layouts_at_1210,
            "all_144_sites_have_positive_nominal_gap": all(site["measured_nominal_gap_mm"] > 0.0 for site in sites),
            "nominal_gap_min_mm": min(site["measured_nominal_gap_mm"] for site in sites),
            "nominal_gap_max_mm": max(site["measured_nominal_gap_mm"] for site in sites),
            "one_way_free_angular_play_deg": post_layout_metrics(POST_LAYOUTS[0])["one_way_angular_free_play_deg"],
            "peak_to_peak_free_angular_play_deg": post_layout_metrics(POST_LAYOUTS[0])["peak_to_peak_angular_free_play_deg"],
            "support_scenario_summary": support_summary,
        },
        "decision": {
            "selected_washer": None,
            "selected_support_carrier": None,
            "selected_support_shoulder_geometry": None,
            "selected_post_hole_layout": None,
            "manufacturing_geometry_defined": False,
            "anti_rotation_hypotheses_screened": True,
            "anti_rotation_hardware_selected": False,
            "bushing_retention_defined": False,
            "conclusion": (
                "A 12.10 mm theoretical support shoulder removes the 0.025 mm radial washer overhang. "
                "Five dowel/hole envelopes pass the stated ideal 98% face-overlap and inherited axial-gap "
                "screens at all 144 sites, but this is only a geometric concept screen. Post shear "
                "sensitivities are unqualified because service torque, material, load sharing, bearing "
                "stress, fatigue, tolerances and carrier anchorage are unknown."
            ),
            "next_required_evidence": [
                "authoritative connected stationary carrier and verified load path from support face into the chassis",
                "controlled support shoulder, dowel and washer drawings with positional tolerances and flatness",
                "actual washer material, hardness, thickness tolerance and surface finish",
                "measured axial thrust, breakaway/running torque and relative sliding speed",
                "post shear, post bending, washer-hole bearing, fatigue and carrier strength checks with validated load sharing",
                "bushing-to-roller axial retention in both directions",
                "lubrication, wear, temperature, debris, inspection and replacement strategy",
                "assembly access, installation sequence and physical fit validation across all 144 sites",
            ],
        },
        "limitations": [
            "The screen is an ideal 2D annulus/hole-area calculation and does not construct or boolean-test dowel solids.",
            "The proposed 12.10 mm support shoulder is a dimensional hypothesis; the existing proxy remains 12.00 mm and no carrier geometry was edited.",
            "Posts and washer holes are concentric ideal features; positional tolerance, true position, edge break, burrs, flatness, runout and assembly misalignment are not modeled.",
            "The 0.06 mm post height is a concept input; the 0.02/0.045 mm tip clearance derives only from inherited illustrative washer-thickness tolerance.",
            "The angular free-play estimate is an ideal small-angle clearance calculation, not a dynamic anti-rattle or wear analysis.",
            "Torque sensitivity values 0.01/0.05/0.10 N m are arbitrary study inputs, not measured or approved operating demands.",
            "Nominal post shear assumes equal load sharing; the one-post-carries-all bound is not a material allowable or strength check.",
            "No post bending, washer-hole bearing, local contact pressure, fatigue, stress concentration, material, FEA or physical test is evaluated.",
            "The support proxy is not a connected stationary carrier; a complete structural load path and anchorage remain unproven.",
            "Stationary pin retention, stationary washer anti-rotation and rotating bushing/roller axial retention remain separate functions.",
            "ROB-02 and MOB-01 remain BLOCKED; no hardware selection, manufacturing release or loaded operation is authorized.",
        ],
        "rows": rows,
    }


def main() -> None:
    report = audit()
    rows = report.pop("rows")
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary = report["screen_summary"]
    print(json.dumps({
        "status": report["status"],
        "inventory": report["inventory"],
        "passing_site_thickness_rows": summary["passing_site_thickness_rows"],
        "passing_layouts_at_support_od_12_10_mm": summary["layouts_passing_all_144_sites_and_both_thicknesses_at_support_od_12_10_mm"],
        "scenario_summary": {
            key: {
                "radial_shoulder_margin_mm": value["radial_shoulder_margin_to_washer_mm"],
                "passing_layouts": [
                    name for name, layout in value["layout_results"].items()
                    if layout["passing_site_thickness_rows"] == 288
                ],
            }
            for key, value in summary["support_scenario_summary"].items()
        },
        "json": str(OUT_JSON.relative_to(ROOT)),
        "csv": str(OUT_CSV.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
