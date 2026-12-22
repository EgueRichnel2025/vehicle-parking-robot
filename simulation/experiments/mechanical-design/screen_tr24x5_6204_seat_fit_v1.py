#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen ISO seat-fit envelopes for the TR24x5 cross-shaft SKF 6204 candidate.

All fit classes are screening alternatives, not released manufacturing fits.
Uses the SKF product deviations and the SKF standard-condition guidance for
a light rotating inner-ring load.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOADS = ROOT / "simulation/results/tr24x5_crossshaft_floating_bearings_v1/tr24x5_crossshaft_floating_bearings_v1.json"
MOUNT = ROOT / "simulation/results/tr24x5_floating_bearing_mount_v1/tr24x5_floating_bearing_mount_v1.json"
OUT = ROOT / "simulation/results/tr24x5_6204_seat_fit_screen_v1"
OUT.mkdir(parents=True, exist_ok=True)

# SKF 6204 catalogue deviations (mm): d=20 -0.008/0, D=47 -0.009/0.
BEARING_BORE_MIN_MM = 19.992
BEARING_BORE_MAX_MM = 20.000
BEARING_OD_MIN_MM = 46.991
BEARING_OD_MAX_MM = 47.000
C_DYNAMIC_N = 13_500.0
C_STATIC_N = 6_550.0

# ISO 286 limit deviations for size ranges 18-30 mm shafts and 30-50 mm holes.
# Values are [upper, lower] deviations, converted from micrometres to mm.
SHAFT_FITS_MM = {
    "j6": (0.009, -0.004),
    "k5": (0.011, 0.002),
}
HOUSING_FITS_MM = {
    "H7": (0.025, 0.000),
    "H8": (0.039, 0.000),
}


def fit_result(bore_min: float, bore_max: float, shaft_min: float, shaft_max: float) -> dict:
    """Positive values are clearance; negative values are interference."""
    return {
        "minimum_clearance_mm": bore_min - shaft_max,
        "maximum_clearance_mm": bore_max - shaft_min,
        "minimum_interference_mm": max(0.0, shaft_min - bore_max),
        "maximum_interference_mm": max(0.0, shaft_max - bore_min),
    }


def build() -> dict:
    loads = json.loads(LOADS.read_text(encoding="utf-8"))
    mount = json.loads(MOUNT.read_text(encoding="utf-8"))

    shaft_rows = []
    for fit, (upper, lower) in SHAFT_FITS_MM.items():
        shaft_min, shaft_max = 20.0 + lower, 20.0 + upper
        result = fit_result(BEARING_BORE_MIN_MM, BEARING_BORE_MAX_MM, shaft_min, shaft_max)
        shaft_rows.append({
            "interface": "6204 inner ring / shaft journal",
            "fit_class": fit,
            "nominal_mm": 20.0,
            "shaft_min_mm": shaft_min,
            "shaft_max_mm": shaft_max,
            **result,
            "recommendation_context": (
                "SKF standard-condition light rotating inner-ring load fit for solid steel shaft"
                if fit == "j6" else
                "SKF alternative for normally/heavily loaded ball bearing only with larger-than-normal radial clearance review"
            ),
        })

    housing_rows = []
    for fit, (upper, lower) in HOUSING_FITS_MM.items():
        seat_min, seat_max = 47.0 + lower, 47.0 + upper
        result = fit_result(BEARING_OD_MIN_MM, BEARING_OD_MAX_MM, seat_min, seat_max)
        housing_rows.append({
            "interface": "6204 outer ring / stationary housing seat",
            "fit_class": fit,
            "nominal_mm": 47.0,
            "housing_min_mm": seat_min,
            "housing_max_mm": seat_max,
            "bearing_OD_min_mm": BEARING_OD_MIN_MM,
            "bearing_OD_max_mm": BEARING_OD_MAX_MM,
            "minimum_clearance_mm": BEARING_OD_MIN_MM * 0 + (seat_min - BEARING_OD_MAX_MM),
            "maximum_clearance_mm": seat_max - BEARING_OD_MIN_MM,
            "minimum_interference_mm": max(0.0, BEARING_OD_MAX_MM - seat_min),
            "maximum_interference_mm": max(0.0, BEARING_OD_MAX_MM - seat_min),
            "recommendation_context": (
                "screening clearance fit option; SKF standard-condition stationary outer-ring guidance must be reconciled with load reversal and split housing"
            ),
        })

    load_rows = []
    for case in loads["load_cases"]:
        left = float(case["left_radial_reaction_N"]) if "left_radial_reaction_N" in case else float(case["reactions"]["combined_radial_N"]["-420.0"])
        right = float(case["right_radial_reaction_N"]) if "right_radial_reaction_N" in case else float(case["reactions"]["combined_radial_N"]["-20.0"])
        speed = float(case.get("shaft_speed_rpm", case.get("motor_peak_speed_rpm")))
        for side, radial in (("left", left), ("right", right)):
            load_rows.append({
                "case_id": case["case_id"], "side": side,
                "radial_load_N": radial, "bearing_C_N": C_DYNAMIC_N,
                "P_over_C": radial / C_DYNAMIC_N,
                "SKF_light_load_limit_0_05C_N": 0.05 * C_DYNAMIC_N,
                "below_0_05C": radial <= 0.05 * C_DYNAMIC_N,
                "shaft_speed_rpm": speed,
            })

    return {
        "study": "tr24x5_6204_seat_fit_screen_v1",
        "status": "FIT_CLASSES_SCREENED_NOT_RELEASED",
        "bearing": {
            "designation": "SKF 6204 open",
            "bore_deviation_mm": [-0.008, 0.0],
            "outer_diameter_deviation_mm": [-0.009, 0.0],
            "B_deviation_mm": [-0.060, 0.0],
            "C_N": C_DYNAMIC_N, "C0_N": C_STATIC_N,
        },
        "load_classification": {
            "all_end_support_radial_loads_below_0_05C": all(row["below_0_05C"] for row in load_rows),
            "maximum_P_over_C": max(row["P_over_C"] for row in load_rows),
            "SKF_0_05C_threshold_N": 0.05 * C_DYNAMIC_N,
            "reversing_motor_note": "Lift/lower reversals may make the outer-ring load direction alternating or indeterminate; actual bevel-force vectors over both torque signs must be resolved.",
        },
        "shaft_seat_fit_options": shaft_rows,
        "housing_seat_fit_options": housing_rows,
        "float_and_cartridge_concept": {
            "plain_6204": {
                "architecture": "inner ring interference/transition fit on rotating shaft; outer ring sliding directly in stationary housing",
                "risk": "load reversal may turn the outer-ring load into an indeterminate/oscillating condition; sliding clearance conflicts with the preferred interference fit for an indeterminate load direction and can promote creep/fretting",
            },
            "anti_rotation_floating_cartridge": {
                "architecture": "6204 outer ring interference-fitted into a separate carrier sleeve; carrier sleeve slides axially in housing and is mechanically prevented from rotating by an axial guide",
                "potential_benefit": "bearing outer ring no longer relies on a loose fit directly against the housing; carrier guide can transmit circumferential reaction while preserving axial translation",
                "new_risks": [
                    "carrier-to-housing sliding wear and fretting",
                    "guide key/slot contact stress and jamming under radial load",
                    "additional radial clearance and compliance",
                    "carrier wall thickness, interference pressure and outer-ring distortion",
                    "sealing, lubrication, corrosion and assembly complexity",
                ],
                "status": "concept only; requires separate load, fit, wear and structural design",
            },
            "NU204_internal_float": {
                "architecture": "NU204 ECP fixed to shaft and housing; axial displacement occurs internally",
                "potential_benefit": "both bearing rings can be securely located, avoiding a loose outer-ring sliding seat",
                "unresolved_issue": "SKF minimum radial load screen fails the 420 kg and 720 kg nominal cases in the existing model",
            },
        },
        "load_cases": load_rows,
        "conclusions": [
            "For radial end loads in the current model, P/C is below 0.05; SKF standard-condition guidance for a solid steel shaft with a rotating inner-ring light load points to j6 for the 20 mm shaft seat.",
            "The j6 screening envelope is transitional against the SKF 6204 bore tolerance: up to 4 µm clearance or 17 µm interference; it is not an unconditional guaranteed interference fit.",
            "k5 would produce 2 to 19 µm diametral interference, but SKF notes that greater-than-normal internal clearance is often needed when tighter fits are used for ball bearings; it is not selected here.",
            "H7 and H8 housing options produce 0 to 34 µm and 0 to 48 µm diametral clearance respectively against the SKF 6204 outer-ring tolerance; these are only geometric fit envelopes, not a validated sliding-seat recommendation.",
            "The motor's lift/lower reversal means the outer-ring load direction may be indeterminate. SKF warns that loose fits under oscillating/indeterminate load can cause creep and fretting; the simple sliding-outer-ring concept is therefore not accepted without a validated wear-control strategy.",
            "An anti-rotation floating carrier sleeve is a possible concept, not a selected design. The NU204 internal-float architecture remains the mechanically simpler comparator, subject to resolving minimum load.",
        ],
        "limitations": [
            "The j6/k5 and H7/H8 values are standard ISO 286 fit deviations used for a tolerance envelope screen; actual product, shaft, housing and process requirements must be confirmed.",
            "No bearing internal clearance class has been selected; interference can reduce operating clearance.",
            "No gear force-vector reversal simulation has yet confirmed whether each outer-ring load is stationary, oscillating or indeterminate.",
            "The split housing is an envelope only; housing distortion and axial float guide are not modelled.",
            "No carrier wear, contact pressure, antirotation key, heat treatment or fatigue calculation has been performed.",
            "No ISO 281 life, lubrication, contamination or physical test is performed.",
        ],
        "sources": [
            "SKF 6204 product data: https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204",
            "SKF seat tolerances for standard conditions: https://www.skf.com/uk/products/rolling-bearings/principles-of-rolling-bearing-selection/bearing-selection-process/bearing-interfaces/seat-tolerances-for-standard-conditions",
            "SKF bearing interfaces, conditions of rotation (Rolling bearings catalogue, B.6): https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/0901d196802809de_pdf_preview_medium.pdf",
            "ISO 286-2:2010 current edition status: https://www.iso.org/standard/54915.html",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_6204_seat_fit_screen_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for filename, key in (
        ("6204_shaft_seat_fit_envelope_v1.csv", "shaft_seat_fit_options"),
        ("6204_housing_seat_fit_envelope_v1.csv", "housing_seat_fit_options"),
        ("6204_end_load_ratio_v1.csv", "load_cases"),
    ):
        with (OUT / filename).open("w", newline="", encoding="utf-8") as f:
            rows = data[key]
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    data = build()
    write_outputs(data)
    print("status:", data["status"])
    print("max end P/C:", round(data["load_classification"]["maximum_P_over_C"], 5))
    for row in data["shaft_seat_fit_options"]:
        print("shaft", row["fit_class"], "clearance range", row["minimum_clearance_mm"], row["maximum_clearance_mm"],
              "max interference", row["maximum_interference_mm"])
    for row in data["housing_seat_fit_options"]:
        print("housing", row["fit_class"], "clearance range", row["minimum_clearance_mm"], row["maximum_clearance_mm"])
