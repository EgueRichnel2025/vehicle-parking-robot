#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit an SKF N204 ECP internal-floating support against V3 end-bearing packaging.

This study is read-only with respect to CAD. It checks catalogue envelopes,
V3 nominal journal/shoulder/spacer geometry, SKF fit guidance and thermal
travel budget. No manufacturing fit is selected.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V3 = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
SCENE = ROOT / "simulation/results/tr24x5_floating_bearing_mount_v1/v3_crossshaft_scene_geometry_v1.json"
MOUNT = ROOT / "simulation/results/tr24x5_floating_bearing_mount_v1/tr24x5_floating_bearing_mount_v1.json"
ALT = ROOT / "simulation/results/tr24x5_radial_float_bearing_alternatives_v1/tr24x5_radial_float_bearing_alternatives_v1.json"
OUT = ROOT / "simulation/results/tr24x5_n204_mount_compatibility_v1"
OUT.mkdir(parents=True, exist_ok=True)

N204 = {
    "designation": "SKF N 204 ECP",
    "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
    "d1_inner_ring_shoulder_mm": 29.7,
    "E_outer_raceway_mm": 41.5,
    "spacer_diameter_min_mm": 25.0,
    "spacer_diameter_max_mm": 40.0,
    "housing_abutment_diameter_min_mm": 43.0,
    "housing_abutment_diameter_max_mm": 43.5,
    "fillet_radius_a_max_mm": 1.0,
    "fillet_radius_b_max_mm": 0.6,
    "permissible_axial_displacement_mm": 1.0,
    "C_N": 28500.0, "C0_N": 22000.0,
    "kr": 0.12, "reference_speed_rpm": 17000.0, "limiting_speed_rpm": 19000.0,
    "inner_ring_flanges": 2, "outer_ring_flanges": 0,
}


def build() -> dict:
    v3 = json.loads(V3.read_text(encoding="utf-8"))
    scene = json.loads(SCENE.read_text(encoding="utf-8"))
    mount = json.loads(MOUNT.read_text(encoding="utf-8"))
    alternatives = json.loads(ALT.read_text(encoding="utf-8"))

    def dims(name: str) -> list[float]:
        return scene["objects"][name]["bounds"]["dimensions_mm"]

    def centre(name: str) -> list[float]:
        return scene["objects"][name]["bounds"]["centre_mm"]

    left_journal = dims("Cross shaft | journal Ø20 at X-420")
    right_journal = dims("Cross shaft | journal Ø20 at X-20")
    left_shoulder = dims("Cross shaft | NU204 shaft shoulder Ø28 X-430")
    right_shoulder = dims("Cross shaft | NU204 shaft shoulder Ø28 X-10")
    left_spacer = dims("Cross shaft | NU204 spacer sleeve OD25 X-410")
    right_spacer = dims("Cross shaft | NU204 spacer sleeve OD25 X+0")
    housings = [
        dims("Cross shaft | left SKF NU 204 ECP floating bearing | split housing envelope"),
        dims("Cross shaft | right SKF NU 204 ECP floating bearing | split housing envelope"),
    ]
    thermal = mount["floating_mount_concept"]["thermal_scenarios"]
    max_abs_thermal = max(row["required_float_magnitude_mm"] for row in thermal)

    reactions = []
    for case in alternatives["load_cases"]:
        if case["case_id"] in ("mujoco_420kg_sf2", "mujoco_720kg_sf2"):
            reactions.extend([
                {"case_id": case["case_id"], "side": case["side"], "radial_load_N": case["radial_reaction_N"]}
            ])
    min_n204 = alternatives["summary"]["N204_minimum_load_N"]
    n204_load_checks = [
        {**row, "minimum_load_N": min_n204,
         "load_over_minimum_ratio": row["radial_load_N"] / min_n204,
         "meets_minimum_load": row["radial_load_N"] >= min_n204}
        for row in reactions
    ]

    spacer_diameters = [min(left_spacer[1:]), min(right_spacer[1:])]
    journal_diameters = [min(left_journal[1:]), min(right_journal[1:])]
    shoulder_diameters = [min(left_shoulder[1:]), min(right_shoulder[1:])]
    spacer_widths = [left_spacer[0], right_spacer[0]]
    shoulder_widths = [left_shoulder[0], right_shoulder[0]]

    interface_audit = [
        {
            "interface": "journal / N204 bore",
            "status": "NOMINAL_MATCH_FIT_OPEN",
            "finding": "V3 end journals are Ø20 x 14 mm nominal, matching N204 20 mm bore and 14 mm width; journal tolerance, form, surface finish and internal-clearance reduction are not defined.",
        },
        {
            "interface": "shaft shoulder / inner-ring spacer support",
            "status": "NOMINAL_SPACER_RANGE_MATCH",
            "finding": f"V3 OD25 spacer sleeves ({spacer_diameters[0]:.1f}/{spacer_diameters[1]:.1f} mm) sit at the N204 catalogue minimum 25 mm; V3 Ø28 shoulders ({shoulder_diameters[0]:.1f}/{shoulder_diameters[1]:.1f} mm) are within the N204 25-40 mm spacer/abutment envelope, but the positive axial gaps and actual ring contact faces must be redesigned.",
        },
        {
            "interface": "outer-ring housing seat",
            "status": "NOT_DEFINED_IN_V3",
            "finding": "V3 housing is only a 68 mm split envelope; no machined Ø47 bearing seat, axial end caps or SKF N204 abutment lips with D_a 43-43.5 mm are modelled.",
        },
        {
            "interface": "internal axial float",
            "status": "PROMISING_THERMAL_ENVELOPE",
            "finding": f"N204 internal axial displacement s max 1.0 mm; maximum absolute shift in the illustrative thermal scenarios is {max_abs_thermal:.3f} mm, below the catalogue figure but without the full tolerance/gradient/assembly stack.",
        },
        {
            "interface": "both bearing ring fits under reversing load",
            "status": "FIT_DESIGN_REQUIRED",
            "finding": "Internal axial displacement removes the need for a loose sliding ring seat. SKF guidance permits securing both rings for internally floating cylindrical roller bearings; fit classes and residual internal clearance still need application-specific confirmation.",
        },
    ]

    return {
        "study": "tr24x5_n204_mount_compatibility_v1",
        "status": "PROMISING_CANDIDATE_PACKAGING_AND_FITS_OPEN",
        "bearing_catalogue_data": N204,
        "v3_geometry": {
            "left_journal_diameter_mm": journal_diameters[0],
            "right_journal_diameter_mm": journal_diameters[1],
            "left_journal_width_mm": left_journal[0],
            "right_journal_width_mm": right_journal[0],
            "left_shoulder_diameter_mm": shoulder_diameters[0],
            "right_shoulder_diameter_mm": shoulder_diameters[1],
            "left_shoulder_width_mm": shoulder_widths[0],
            "right_shoulder_width_mm": shoulder_widths[1],
            "left_spacer_diameter_mm": spacer_diameters[0],
            "right_spacer_diameter_mm": spacer_diameters[1],
            "left_spacer_width_mm": spacer_widths[0],
            "right_spacer_width_mm": spacer_widths[1],
            "housing_envelope_dimensions_mm": housings,
            "axial_gaps_mm": scene["axial_gaps_mm"],
        },
        "minimum_load_checks": n204_load_checks,
        "thermal_travel": {
            "catalogue_max_internal_axial_displacement_mm": N204["permissible_axial_displacement_mm"],
            "maximum_absolute_illustrative_thermal_shift_mm": max_abs_thermal,
            "remaining_one_direction_displacement_envelope_mm": N204["permissible_axial_displacement_mm"] - max_abs_thermal,
            "note": "Treat s max 1 mm as a total catalogue permissible displacement envelope until SKF confirms the interpretation for the exact application; do not assume ±1 mm.",
        },
        "fit_guidance": {
            "inner_ring_shaft": {
                "standard_condition_reference": "SKF table 6, radial roller bearing, solid steel shaft, rotating inner-ring load or indeterminate load, light load P <= 0.05 C: j6 for d > 17 to 100 mm.",
                "screening_start": "j6 on the nominal Ø20 journal, subject to actual journal tolerance, steel grade, load reversals, internal clearance and runout validation.",
            },
            "outer_ring_housing": {
                "standard_condition_reference": "SKF table 8, cast iron/steel housing, direction of load indeterminate and light/variable load; evaluate M7 recommendation for the non-locating outer ring when it does not need to slide axially.",
                "screening_start": "M7 is a starting fit-table candidate only; calculate resulting fit against the actual SKF Normal-tolerance outer diameter and confirm with SKF because the bearing must retain operating internal clearance.",
            },
            "axial_location": "Both rings must be positively retained axially in the housing/shaft as appropriate; N204 roller set accommodates shaft/housing axial displacement internally.",
            "not_selected": True,
        },
        "interface_audit": interface_audit,
        "conclusions": [
            "N204 ECP has the same 20 x 47 x 14 mm envelope as the existing end bearings and is designed to accommodate axial displacement in both directions.",
            "Its minimum-load estimate is lower than NU204, but it still fails the 420 kg/side nominal case and passes the 720 kg/side case with limited margin.",
            "The V3 nominal Ø20 journals and OD25 spacers are compatible with N204 principal dimensions, but fit classes and physical shaft continuity remain unresolved.",
            "N204 housing abutments must be redesigned to its 43-43.5 mm specification; current V3 split-housing geometry is only an envelope.",
            "Because the axial float is internal, the outer ring need not slide on the housing seat; this avoids the central creep/fretting conflict of a plain floating 6204 outer ring.",
            "N204 is the strongest candidate to develop next, but not yet selected or released.",
        ],
        "limitations": [
            "The bearing s max 1 mm is not interpreted as ±1 mm; confirm the allowed axial displacement with SKF.",
            "Thermal sensitivities assume generic steel/aluminium coefficients and common reference temperature; actual materials and temperature field are unknown.",
            "No actual tolerance fit calculation for N204 M7/J6 is released; exact bearing size deviations and internal-clearance reduction must be checked.",
            "No bearing life, reliability, lubrication, contamination, fatigue or housing structural calculation is completed.",
            "No CAD is modified and no physical shaft/bearing prototype exists.",
        ],
        "sources": [
            "SKF N204 ECP product data: https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-N%20204%20ECP",
            "SKF bearing interfaces, fit selection and seat tolerances, tables 6 and 8: https://www.skf.com/binaries/pub12/Images/0901d196802809de-Rolling-bearings---17000_1-EN_tcm_12-121486.pdf",
            "ISO 286-2 current edition: https://www.iso.org/standard/54915.html",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_n204_mount_compatibility_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "n204_interface_audit_v1.csv").write_text(
        "interface,status,finding\n" + "\n".join(
            ",".join('"' + str(row[k]).replace('"', '""') + '"' for k in ("interface", "status", "finding"))
            for row in data["interface_audit"]
        ) + "\n", encoding="utf-8")
    with (OUT / "n204_minimum_load_checks_v1.csv").open("w", newline="", encoding="utf-8") as f:
        import csv
        rows = data["minimum_load_checks"]
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    data = build()
    write_outputs(data)
    print("status:", data["status"])
    print("N204 min load:", round(data["bearing_catalogue_data"]["kr"] * (6 + 4 * 1504.893 / 17000) * (33.5 / 100) ** 2 * 1000, 2), "N")
    print("max thermal shift:", round(data["thermal_travel"]["maximum_absolute_illustrative_thermal_shift_mm"], 3), "mm")
    print("remaining catalogue float envelope:", round(data["thermal_travel"]["remaining_one_direction_displacement_envelope_mm"], 3), "mm")
    for row in data["interface_audit"]:
        print(row["interface"], "=>", row["status"])
