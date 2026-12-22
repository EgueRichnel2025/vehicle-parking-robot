#!/usr/bin/env python3
"""Analytical comparison of captured guide architectures for the front-arm telescope.

This is a demand/packaging screen only. It does not assign allowable bearing pressure,
qualify a material, or replace detailed CAD, FEA, tolerancing, or physical tests.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
OUT_JSON = ROOT / "simulation/results/captured_telescope_guide_architecture_screen_v1.json"
OUT_CSV = ROOT / "simulation/results/captured_telescope_guide_architecture_screen_v1.csv"

G = 9.80665
WHEEL_CORNER_MASS_KG = 420.0  # provisional V10 simulation assumption, not measured
DYNAMIC_SCREEN_MULTIPLIER = 1.5  # screening assumption, not a qualified standard factor
CURRENT_OVERLAP_MM = 60.0
CURRENT_MEMBER_LENGTH_MM = 186.0
CURRENT_STROKE_MM = 123.0
CURRENT_RETRACTED_PACKAGE_MM = 203.84  # V5 measured X span, approximate package proxy
INTERFACES = [
    {"name": "I1 Base/Stage_1", "lever_mm": 563.897},
    {"name": "I2 Stage_1/Stage_2", "lever_mm": 437.897},
    {"name": "I3 Stage_2/Stage_3", "lever_mm": 311.897},
]

corner_force = WHEEL_CORNER_MASS_KG * G
loads = {
    "two_shoes_equal_share_x1_5": corner_force / 2.0 * DYNAMIC_SCREEN_MULTIPLIER,
    "one_shoe_carries_full_corner_x1_5": corner_force * DYNAMIC_SCREEN_MULTIPLIER,
}

# Two bearing blocks per station means two laterally separated blocks share the
# station reaction equally. Their actual stiffness/preload/contact sharing is unverified.
ARCHITECTURES = [
    {
        "id": "V5_open_U_reference",
        "description": "Open U channels with existing small floor-pad concept",
        "captured_bidirectional": False,
        "overlap_mm": 60.0,
        "pad_length_mm": 18.0,
        "station_spacing_mm": 34.0,
        "pads_per_station": 1,
        "pad_length_face_mm": 18.0,
        "pad_width_face_mm": 14.0,
        "support_type": "single floor pad idealisation",
        "design_status": "rejected_as_load_path",
    },
    {
        "id": "captured_box_80mm_span",
        "description": "Closed telescoping box with opposed replaceable bearing cassettes",
        "captured_bidirectional": True,
        "overlap_mm": 100.0,
        "pad_length_mm": 20.0,
        "station_spacing_mm": 80.0,
        "pads_per_station": 2,
        "pad_length_face_mm": 40.0,
        "pad_width_face_mm": 30.0,
        "support_type": "two polymer bearing blocks per station",
        "design_status": "analytical_candidate_only",
    },
    {
        "id": "twin_rail_100mm_span",
        "description": "Twin closed rails with a captured two-block carriage at each station",
        "captured_bidirectional": True,
        "overlap_mm": 120.0,
        "pad_length_mm": 20.0,
        "station_spacing_mm": 100.0,
        "pads_per_station": 2,
        "pad_length_face_mm": 50.0,
        "pad_width_face_mm": 40.0,
        "support_type": "two bearing blocks per station, one per rail",
        "design_status": "preferred_for_next_CAD_concept",
    },
    {
        "id": "twin_rail_120mm_span",
        "description": "Twin closed rails with longer captured carriage and larger bearing blocks",
        "captured_bidirectional": True,
        "overlap_mm": 140.0,
        "pad_length_mm": 20.0,
        "station_spacing_mm": 120.0,
        "pads_per_station": 2,
        "pad_length_face_mm": 50.0,
        "pad_width_face_mm": 50.0,
        "support_type": "two bearing blocks per station, one per rail",
        "design_status": "larger_package_tradeoff",
    },
]

detail_rows = []
for arch in ARCHITECTURES:
    geometric_max_spacing = arch["overlap_mm"] - arch["pad_length_mm"]
    geometric_fit = arch["station_spacing_mm"] <= geometric_max_spacing
    single_pad_area = arch["pad_length_face_mm"] * arch["pad_width_face_mm"]
    total_bearing_area = single_pad_area * arch["pads_per_station"]
    required_overlap = arch["station_spacing_mm"] + arch["pad_length_mm"]
    package_delta = arch["overlap_mm"] - CURRENT_OVERLAP_MM
    estimated_package = CURRENT_RETRACTED_PACKAGE_MM + package_delta

    for interface in INTERFACES:
        for load_name, load_n in loads.items():
            moment_nm = load_n * interface["lever_mm"] / 1000.0
            reaction_n = load_n * interface["lever_mm"] / arch["station_spacing_mm"]
            force_per_pad_n = reaction_n / arch["pads_per_station"]
            pressure_mpa = reaction_n / total_bearing_area
            detail_rows.append({
                "architecture": arch["id"],
                "interface": interface["name"],
                "load_case": load_name,
                "shoe_load_N": load_n,
                "lever_mm": interface["lever_mm"],
                "moment_Nm": moment_nm,
                "station_spacing_mm": arch["station_spacing_mm"],
                "station_reaction_N": reaction_n,
                "pads_per_station": arch["pads_per_station"],
                "force_per_pad_N_equal_share_assumed": force_per_pad_n,
                "pad_length_mm": arch["pad_length_face_mm"],
                "pad_width_mm": arch["pad_width_face_mm"],
                "total_bearing_area_per_station_mm2": total_bearing_area,
                "average_pressure_MPa_ideal": pressure_mpa,
                "overlap_mm": arch["overlap_mm"],
                "minimum_overlap_for_spacing_mm": required_overlap,
                "geometric_overlap_fit": geometric_fit,
                "captured_bidirectional": arch["captured_bidirectional"],
            })

summary_rows = []
for arch in ARCHITECTURES:
    selected = [
        r for r in detail_rows
        if r["architecture"] == arch["id"]
        and r["load_case"] == "one_shoe_carries_full_corner_x1_5"
    ]
    worst = max(selected, key=lambda r: r["average_pressure_MPa_ideal"])
    summary_rows.append({
        "architecture": arch["id"],
        "description": arch["description"],
        "design_status": arch["design_status"],
        "captured_bidirectional": arch["captured_bidirectional"],
        "overlap_mm": arch["overlap_mm"],
        "station_spacing_mm": arch["station_spacing_mm"],
        "maximum_geometric_spacing_mm": arch["overlap_mm"] - arch["pad_length_mm"],
        "geometric_overlap_fit": arch["station_spacing_mm"] <= arch["overlap_mm"] - arch["pad_length_mm"],
        "pads_per_station": arch["pads_per_station"],
        "bearing_block_face_mm": [arch["pad_length_face_mm"], arch["pad_width_face_mm"]],
        "estimated_stowed_package_proxy_mm": CURRENT_RETRACTED_PACKAGE_MM + arch["overlap_mm"] - CURRENT_OVERLAP_MM,
        "estimated_package_method": "V5 X-span plus overlap increase; one-dimensional proxy only",
        "worst_interface_one_shoe_case": worst["interface"],
        "worst_station_reaction_N_one_shoe_case": worst["station_reaction_N"],
        "worst_force_per_pad_N_one_shoe_case": worst["force_per_pad_N_equal_share_assumed"],
        "worst_average_pressure_MPa_one_shoe_case": worst["average_pressure_MPa_ideal"],
    })

# Sensitivity grid: force demand does not depend on pad area; pressure does.
sweep_rows = []
for spacing in (42.0, 60.0, 80.0, 100.0, 120.0):
    for pad_dims in ((30.0, 30.0), (40.0, 30.0), (50.0, 40.0), (50.0, 50.0)):
        for pads_per_station in (1, 2, 4):
            for load_name, load_n in loads.items():
                interface = INTERFACES[0]
                reaction_n = load_n * interface["lever_mm"] / spacing
                area = pad_dims[0] * pad_dims[1] * pads_per_station
                sweep_rows.append({
                    "interface": interface["name"],
                    "load_case": load_name,
                    "station_spacing_mm": spacing,
                    "pad_length_mm": pad_dims[0],
                    "pad_width_mm": pad_dims[1],
                    "pads_per_station": pads_per_station,
                    "station_reaction_N": reaction_n,
                    "force_per_pad_N_equal_share_assumed": reaction_n / pads_per_station,
                    "total_area_mm2": area,
                    "average_pressure_MPa_ideal": reaction_n / area,
                    "minimum_overlap_mm_for_20mm_pad": spacing + 20.0,
                })

report = {
    "schema_version": "1.0",
    "study": "captured_telescope_guide_architecture_screen_v1",
    "load_basis": {
        "wheel_corner_mass_kg": WHEEL_CORNER_MASS_KG,
        "is_measured": False,
        "two_shoe_equal_share_x1_5_N": loads["two_shoes_equal_share_x1_5"],
        "one_shoe_full_corner_x1_5_N": loads["one_shoe_carries_full_corner_x1_5"],
        "multiplier": DYNAMIC_SCREEN_MULTIPLIER,
        "warning": "Provisional V10 simulation assumption; confirm actual vehicle axle/corner loads and certification limits.",
    },
    "current_v5_reference": {
        "overlap_mm": CURRENT_OVERLAP_MM,
        "member_length_mm": CURRENT_MEMBER_LENGTH_MM,
        "stroke_mm": CURRENT_STROKE_MM,
        "pad_length_mm": 18.0,
        "station_spacing_mm": 34.0,
        "maximum_geometric_spacing_mm": CURRENT_OVERLAP_MM - 18.0,
        "captured_bidirectional": False,
    },
    "architectures": summary_rows,
    "sweep": {
        "case_count": len(sweep_rows),
        "spacing_values_mm": [42, 60, 80, 100, 120],
        "bearing_face_sizes_mm": [[30,30], [40,30], [50,40], [50,50]],
        "pads_per_station_values": [1, 2, 4],
        "rows": sweep_rows,
    },
    "preferred_next_step": {
        "architecture": "twin_rail_100mm_span",
        "reason": "Captured opposed bearing path, 100 mm guide-station spacing, two blocks sharing each station reaction, and a 50 x 40 mm nominal bearing face.",
        "estimated_overlap_mm": 120.0,
        "estimated_member_length_mm_if_123mm_stroke_preserved": CURRENT_MEMBER_LENGTH_MM + (120.0 - CURRENT_OVERLAP_MM),
        "estimated_stowed_package_proxy_mm": CURRENT_RETRACTED_PACKAGE_MM + 60.0,
        "warning": "Package proxy only. This architecture has not been drawn or checked for fit, rail bending, local wall stress, block stiffness, bearing limits, wear, preload, tolerances, or actuation.",
    },
    "decisions": [
        "Keep the V5 open-U geometry as a kinematic reference only; do not use it as a load-bearing guide.",
        "Carry the twin-rail captured 100 mm guide-span concept into a separate CAD study, not the production V5 scene.",
        "With 20 mm-long bearing blocks, 100 mm centre spacing requires at least 120 mm overlap; preserving the 123 mm stroke therefore increases each nested member length by about 60 mm versus the 186 mm V5 section.",
        "In the one-shoe full-corner screen, the first interface of the 100 mm twin-rail concept demands about 34.84 kN at a guide station; two blocks would each carry about 17.42 kN under ideal equal sharing, giving 8.71 MPa average pressure on each 50 x 40 mm face.",
        "The calculated pressure is a demand indicator only. No bearing material allowable, fatigue, creep, edge loading, friction, or load-sharing proof is supplied.",
        "Do not integrate the proposed geometry into Blender until the section bending, torsion, overlap, block mounting, positive retention, drive force, and full swept collision checks are performed.",
    ],
    "limitations": [
        "Static ideal beam-moment couple only; dynamic impact, vehicle motion, uneven floor, braking, lateral load, torsion and misalignment are omitted.",
        "Two-block load sharing is an ideal assumption. Tolerance and stiffness may make the distribution unequal.",
        "No assigned POM, steel, roller or bearing material properties/allowables.",
        "No local bearing stress concentration, contact edge stress, bolt preload, fastener, weld, fatigue, wear or buckling checks.",
        "One-dimensional package estimate is not a CAD envelope or collision validation.",
        "This study is not a safe-to-build or safe-to-lift qualification.",
    ],
}

OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(detail_rows[0]))
    writer.writeheader()
    writer.writerows(detail_rows)

# Internal consistency checks.
assert abs(loads["two_shoes_equal_share_x1_5"] - 3089.09475) < 1e-6
assert abs(loads["one_shoe_carries_full_corner_x1_5"] - 6178.1895) < 1e-6
assert all(a["station_spacing_mm"] <= a["overlap_mm"] - a["pad_length_mm"] for a in ARCHITECTURES)
preferred = next(a for a in summary_rows if a["architecture"] == "twin_rail_100mm_span")
assert abs(preferred["worst_average_pressure_MPa_one_shoe_case"] - 8.709) < 0.01
assert len(detail_rows) == len(ARCHITECTURES) * len(INTERFACES) * 2
assert len(sweep_rows) == 5 * 4 * 3 * 2
print(f"json={OUT_JSON}")
print(f"csv={OUT_CSV}")
print(f"architectures={len(summary_rows)} detail_rows={len(detail_rows)} sweep_rows={len(sweep_rows)}")
for row in summary_rows:
    print(
        f"{row['architecture']}: span={row['station_spacing_mm']:.0f}mm "
        f"overlap={row['overlap_mm']:.0f}mm fit={row['geometric_overlap_fit']} "
        f"worst_one_shoe_pressure={row['worst_average_pressure_MPa_one_shoe_case']:.2f}MPa"
    )
