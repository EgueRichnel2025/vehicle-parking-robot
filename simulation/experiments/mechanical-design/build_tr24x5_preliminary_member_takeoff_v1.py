#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a preliminary net-member takeoff from the TR24x5 space-frame geometry.

This exports geometric member lengths and ideal sharp-corner mass estimates
for supplier quotations. It does not define cuts, bevels, joints, kerf, waste,
commercial stock optimization, or final fabrication quantities.
"""
from __future__ import annotations

import csv
import json
import runpy
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py"
REGISTER = ROOT / "simulation/inputs/mechanical-design/tr24x5_profile_supplier_register_v1.json"
QUOTE_CSV = ROOT / "simulation/inputs/mechanical-design/tr24x5_profile_supplier_quote_lines_v1.csv"
OUT_DIR = ROOT / "simulation/results/tr24x5_preliminary_member_takeoff_v1"
OUT_JSON = OUT_DIR / "tr24x5_preliminary_member_takeoff_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_preliminary_member_takeoff_v1.csv"
DENSITY_KG_M3 = 7850.0


def load_geometry() -> dict:
    namespace = runpy.run_path(str(SOURCE), run_name="tr24x5_space_frame_geometry_source")
    return {
        "portal_x_centres_mm": namespace["PORTAL_X_CENTRES_MM"],
        "base_y_rail_centres_mm": namespace["BASE_Y_RAIL_CENTRES_MM"],
        "base_x_end_offset_mm": namespace["BASE_X_END_RIGID_OFFSET_MM"],
        "base_y_end_offset_mm": namespace["BASE_Y_END_RIGID_OFFSET_MM"],
        "crosshead_end_offset_mm": namespace["CROSSHEAD_END_RIGID_OFFSET_MM"],
        "column_base_z_mm": namespace["COLUMN_BASE_CONTACT_Z_MM"],
        "column_top_physical_z_mm": namespace["COLUMN_TOP_PHYSICAL_END_Z_MM"],
    }


def member_lengths(geometry: dict) -> dict:
    x_left, x_right = geometry["portal_x_centres_mm"]
    y_front, y_rear = geometry["base_y_rail_centres_mm"]
    x_offset = float(geometry["base_x_end_offset_mm"])
    y_offset = float(geometry["base_y_end_offset_mm"])
    cross_offset = float(geometry["crosshead_end_offset_mm"])

    return {
        "crosshead": {
            "quantity": 1,
            "net_member_length_mm": (x_right + cross_offset) - (x_left - cross_offset),
            "basis": "One continuous upper crosshead between physical end planes; FEM subdivision at load node is analytical only.",
        },
        "columns": {
            "quantity": 2,
            "net_member_length_mm": float(geometry["column_top_physical_z_mm"]) - float(geometry["column_base_z_mm"]),
            "basis": "Two physical column axes from Z=60 mm to Z=1140 mm.",
        },
        "base_x": {
            "quantity": 2,
            "net_member_length_mm": (x_right + x_offset) - (x_left - x_offset),
            "basis": "Two longitudinal base rails at Y=±270 mm; physical end offsets extend to X=±500 mm.",
        },
        "base_y_continuous": {
            "quantity": 2,
            "net_member_length_mm": (y_rear + y_offset) - (y_front - y_offset),
            "basis": "Two transverse base rails at X=±470 mm, continuous through the column-base intersection; physical end planes Y=±295 mm.",
        },
        "base_y_fem_half_segments": {
            "quantity": 4,
            "net_member_length_mm": ((y_rear + y_offset) - (y_front - y_offset)) / 2.0,
            "basis": "Alternative FEM half-member segmentation at Y=0; not a required physical splice or fabrication recommendation.",
        },
    }


def section_mass(section: dict) -> dict:
    width = float(section["outer_width_mm"])
    height = float(section["outer_height_mm"])
    wall = float(section["wall_thickness_mm"])
    area = width * height - (width - 2 * wall) * (height - 2 * wall)
    mass_per_m = area * 1e-6 * DENSITY_KG_M3
    return {
        "ideal_sharp_corner_area_mm2": area,
        "theoretical_mass_kg_per_m": mass_per_m,
    }


def build() -> dict:
    geometry = load_geometry()
    lengths = member_lengths(geometry)
    register = json.loads(REGISTER.read_text(encoding="utf-8"))
    role_sections = register["manufacturer_catalogue_reference"]["catalogue_candidates_by_role"]

    member_groups: dict[str, list[dict]] = defaultdict(list)
    for role, entries in role_sections.items():
        if role == "crosshead":
            length_key = "crosshead"
        elif role == "columns":
            length_key = "columns"
        elif role == "base_members":
            length_key = "base_x"
        else:
            raise ValueError(role)
        for section in entries:
            member_groups[section["model_name"]].append({
                "role": role,
                "section": section,
                "length_key": length_key,
            })

    base_sections = {x["model_name"] for x in role_sections["base_members"]}
    line_items = []
    detail_rows = []
    for model_name, uses in sorted(member_groups.items()):
        # One quote line can combine repeated sections when one profile is used
        # in more than one structural role.
        first = uses[0]["section"]
        mass = section_mass(first)
        role_schedules = []
        total_length_mm = 0.0
        mass_total = 0.0
        for use in uses:
            role = use["role"]
            if role == "base_members":
                schedules = [
                    ("base_x", "base_x"),
                    ("base_y_continuous", "base_y_continuous"),
                ]
            else:
                schedules = [(role, use["length_key"])]
            for schedule_role, key in schedules:
                item = lengths[key]
                qty = int(item["quantity"])
                length = float(item["net_member_length_mm"])
                net_total = qty * length
                theoretical_mass = net_total / 1000.0 * mass["theoretical_mass_kg_per_m"]
                total_length_mm += net_total
                mass_total += theoretical_mass
                role_schedules.append({
                    "role": schedule_role,
                    "quantity": qty,
                    "net_member_length_mm": length,
                    "net_total_length_mm": net_total,
                    "basis": item["basis"],
                })
                detail_rows.append({
                    "model_section": model_name,
                    "role": schedule_role,
                    "quantity": qty,
                    "net_member_length_mm": length,
                    "net_total_length_m": net_total / 1000.0,
                    "ideal_sharp_corner_area_mm2": mass["ideal_sharp_corner_area_mm2"],
                    "theoretical_mass_kg_per_m": mass["theoretical_mass_kg_per_m"],
                    "theoretical_mass_estimate_kg": theoretical_mass,
                    "status": "PRELIMINARY_NET_GEOMETRY_NOT_A_CUT_LIST",
                })
        line_items.append({
            "model_section": model_name,
            "catalogue_designation": first["catalogue_designation"],
            "product_form": first["product_form"],
            "outer_width_mm": first["outer_width_mm"],
            "outer_height_mm": first["outer_height_mm"],
            "wall_thickness_mm": first["wall_thickness_mm"],
            "roles": sorted({use["role"] for use in uses}),
            "net_member_schedule": role_schedules,
            "total_net_member_length_m": total_length_mm / 1000.0,
            **mass,
            "theoretical_total_mass_estimate_kg": mass_total,
            "mass_density_kg_m3": DENSITY_KG_M3,
            "mass_method": "Sharp-corner rectangular hollow section area multiplied by 7850 kg/m3; no corner radii, seam, tolerances, coating or mill mass tolerance.",
            "selected": False,
        })

    # Add the alternative analytical split of transverse base rails without
    # adding it to the continuous-member mass estimate.
    fem_alt = {
        "quantity": 4,
        "net_member_length_mm": lengths["base_y_fem_half_segments"]["net_member_length_mm"],
        "total_net_member_length_m": 4 * lengths["base_y_fem_half_segments"]["net_member_length_mm"] / 1000.0,
        "status": "ANALYTICAL_HALF_SEGMENT_ALTERNATIVE_NOT_A_REQUIRED_PHYSICAL_SPLICE",
    }
    result = {
        "case": "tr24x5_preliminary_member_takeoff_v1",
        "date": "2026-12-22",
        "status": "PRELIMINARY_NET_MEMBER_TAKEOFF_NO_CUTTING_OR_PROCUREMENT_RELEASE",
        "source_geometry": str(SOURCE.relative_to(ROOT)),
        "source_supplier_register": str(REGISTER.relative_to(ROOT)),
        "geometry_inputs_mm": geometry,
        "physical_net_member_lengths": lengths,
        "transverse_base_rail_alternative": fem_alt,
        "supplier_quote_line_items": line_items,
        "detail_rows": detail_rows,
        "limitations": [
            "No connection plates, seats, gussets, diaphragms, end caps, anchor plates or reinforcement parts included.",
            "No allowance for saw kerf, bevel, cope, mitre, weld gap, trimming, end preparation, machining or stock optimization.",
            "No commercial stock length, minimum order quantity, offcut reuse or supplier cutting service assumed.",
            "Base-Y rail is counted as one continuous physical member per side for net takeoff; FEM's two half-elements are an analytical split only.",
            "Alternative four 295 mm FEM half-segments are shown for traceability but are not counted in place of the two continuous rails.",
            "All candidate profile options are alternatives; do not add all seven line-item masses into one finished assembly bill.",
            "Theoretical mass ignores corner radii, weld seam, thickness tolerance, coating, mill tolerance and actual product mass tables.",
            "Final cut lengths and quantities depend on selected section, connection topology, detailed drawings and supplier response.",
        ],
        "procurement_decision": "REQUEST_BUDGETARY_QUOTES_ONLY_NET_MEMBER_LENGTHS_NOT_FINAL_CUTTING_INSTRUCTIONS",
        "fabrication_release": False,
    }
    return result


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result = build()
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(result["detail_rows"][0].keys()))
        writer.writeheader()
        writer.writerows(result["detail_rows"])

    # Enrich the seven-section quote sheet with preliminary net dimensions.
    quote_rows = []
    for line in result["supplier_quote_line_items"]:
        schedule = "; ".join(
            f'{entry["role"]}: {entry["quantity"]} × {entry["net_member_length_mm"]:.0f} mm'
            for entry in line["net_member_schedule"]
        )
        quote_rows.append({
            "section": line["catalogue_designation"],
            "roles": "; ".join(line["roles"]),
            "preliminary_net_member_schedule": schedule,
            "preliminary_total_net_member_length_m": f'{line["total_net_member_length_m"]:.3f}',
            "ideal_sharp_corner_mass_kg_per_m": f'{line["theoretical_mass_kg_per_m"]:.3f}',
            "theoretical_total_mass_estimate_kg": f'{line["theoretical_total_mass_estimate_kg"]:.2f}',
            "quantity_m": "",
            "requested_stock_lengths_m": "",
            "unit_price": "",
            "currency": "",
            "stock_and_delivery_to_cotonou": "",
            "supplier_response_status": "NOT_REQUESTED",
            "notes": "Net geometric estimate only; final cut lengths/allowances and commercial stock lengths are not established.",
        })
    with QUOTE_CSV.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(quote_rows[0].keys()))
        writer.writeheader()
        writer.writerows(quote_rows)

    print(json.dumps({
        "status": result["status"],
        "line_items": len(result["supplier_quote_line_items"]),
        "physical_lengths_mm": {key: value for key, value in result["physical_net_member_lengths"].items()},
        "json": str(OUT_JSON),
        "csv": str(OUT_CSV),
        "quote_csv": str(QUOTE_CSV),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
