#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sweep TR24x5 screw Euler buckling sensitivity over the CAD nut travel."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "simulation/results/tr24x5_nut_travel_buckling_v1"
CASSETTE_GEOMETRY = OUT / "cassette_scene_geometry.json"
BEARING_GEOMETRY = OUT / "bearing_detail_scene_geometry.json"
SIZING = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
ELASTIC_MODULUS_MPA = 210000.0
K_FACTORS = {"fixed_pinned_ideal": 0.7, "pinned_pinned_ideal": 1.0, "fixed_free_boundary": 2.0}


def circular_second_moment_mm4(diameter_mm: float) -> float:
    if diameter_mm <= 0:
        raise ValueError("diameter must be positive")
    return math.pi * diameter_mm**4 / 64.0


def euler_critical_load_n(diameter_mm: float, free_length_mm: float, k_factor: float, elastic_modulus_mpa: float = ELASTIC_MODULUS_MPA) -> float:
    if diameter_mm <= 0 or free_length_mm <= 0 or k_factor <= 0 or elastic_modulus_mpa <= 0:
        raise ValueError("diameter, length, K and elastic modulus must be positive")
    effective_length_mm = k_factor * free_length_mm
    return math.pi**2 * elastic_modulus_mpa * circular_second_moment_mm4(diameter_mm) / effective_length_mm**2


def build() -> dict:
    cassette = json.loads(CASSETTE_GEOMETRY.read_text(encoding="utf-8"))
    bearing = json.loads(BEARING_GEOMETRY.read_text(encoding="utf-8"))
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))

    screw = sizing["screw"]
    axial_load = float(sizing["wedge_actuator"]["horizontal_force_per_wedge_N"])
    diameter = float(screw["root_diameter_assumed_mm"])
    lead = float(screw["lead_mm"])
    support_centres = [float(y) for y in bearing["bearing_support_centres_y_mm"]]
    fixed_pair_centre = sum(support_centres[:2]) / 2.0
    distal_support_centre = support_centres[2]
    threaded_start, threaded_end = [float(y) for y in bearing["threaded_section_y_mm"]]
    shaft_start, shaft_end = [float(y) for y in bearing["shaft_root_core"]["world_y_bounds_mm"]]
    thread_length = threaded_end - threaded_start
    shaft_length = shaft_end - shaft_start

    old_axis = cassette["static_objects_at_open_frame"]["TR24x5 screw | smooth axis envelope"]
    old_axis_start, old_axis_end = [float(y) for y in old_axis["world_y_bounds_mm"]]
    bearing_width = 14.0
    fixed_pair_envelope = [min(support_centres[:2]) - bearing_width / 2, max(support_centres[:2]) + bearing_width / 2]

    frame_rows = []
    for sample in cassette["frame_samples"]:
        frame = int(sample["frame"])
        nuts = sample["nut_blocks"]
        centres = [float(nut["world_location_mm"][1]) for nut in nuts]
        bounds = [[float(v) for v in nut["world_y_bounds_mm"]] for nut in nuts]
        far_index = max(range(len(nuts)), key=lambda i: centres[i])
        far_centre = centres[far_index]
        far_face = bounds[far_index][1]
        compression_length_centre = far_centre - fixed_pair_centre
        compression_length_face = far_face - fixed_pair_centre
        compression_from_fixed_plane_1 = far_face - support_centres[0]
        compression_from_fixed_plane_2 = far_face - support_centres[1]
        entry_margin = min(bound[0] for bound in bounds) - threaded_start
        exit_margin = threaded_end - max(bound[1] for bound in bounds)
        row = {
            "frame": frame,
            "nut_block_1_centre_y_mm": centres[0],
            "nut_block_2_centre_y_mm": centres[1],
            "nut_block_spacing_mm": abs(centres[1] - centres[0]),
            "farthest_nut_centre_y_mm": far_centre,
            "farthest_nut_outer_face_y_mm": far_face,
            "compression_length_to_nut_centre_mm": compression_length_centre,
            "compression_length_to_nut_outer_face_mm": compression_length_face,
            "compression_span_from_fixed_pressure_plane_1_to_nut_face_mm": compression_from_fixed_plane_1,
            "compression_span_from_fixed_pressure_plane_2_to_nut_face_mm": compression_from_fixed_plane_2,
            "thread_entry_margin_mm": entry_margin,
            "thread_exit_margin_mm": exit_margin,
            "nut_group_within_threaded_section": entry_margin >= 0 and exit_margin >= 0,
        }
        for label, k_factor in K_FACTORS.items():
            pcr = euler_critical_load_n(diameter, compression_length_face, k_factor)
            row[f"euler_pcr_{label}_N"] = pcr
            row[f"euler_ratio_{label}"] = pcr / axial_load
        frame_rows.append(row)

    if not frame_rows:
        raise ValueError("no Blender frame samples were found")
    retracted, full_lift = frame_rows[0], frame_rows[-1]
    min_entry = min(row["thread_entry_margin_mm"] for row in frame_rows)
    min_exit = min(row["thread_exit_margin_mm"] for row in frame_rows)
    max_length = max(row["compression_length_to_nut_outer_face_mm"] for row in frame_rows)
    max_row = max(frame_rows, key=lambda row: row["compression_length_to_nut_outer_face_mm"])
    max_fixed_plane_span = max(
        max(row["compression_span_from_fixed_pressure_plane_1_to_nut_face_mm"], row["compression_span_from_fixed_pressure_plane_2_to_nut_face_mm"])
        for row in frame_rows
    )
    conservative_euler = {
        label: {
            "K_factor": k_factor,
            "effective_span_mm": max_fixed_plane_span,
            "critical_load_N": euler_critical_load_n(diameter, max_fixed_plane_span, k_factor),
            "critical_load_over_axial_load": euler_critical_load_n(diameter, max_fixed_plane_span, k_factor) / axial_load,
        }
        for label, k_factor in K_FACTORS.items()
    }
    legacy_fixed_centres_outside = [y for y in support_centres[:2] if y < old_axis_start or y > old_axis_end]
    legacy_pair_envelope_outside = fixed_pair_envelope[0] < old_axis_start or fixed_pair_envelope[1] < old_axis_start or fixed_pair_envelope[0] > old_axis_end or fixed_pair_envelope[1] > old_axis_end

    return {
        "study": "tr24x5_nut_travel_buckling_v1",
        "status": "GEOMETRY_INFORMED_EULER_SENSITIVITY_NOT_COLUMN_OR_SCREW_VALIDATION",
        "source_geometry": {
            "cassette_blend_extraction": str(CASSETTE_GEOMETRY.relative_to(ROOT)),
            "bearing_detail_blend_extraction": str(BEARING_GEOMETRY.relative_to(ROOT)),
            "axial_load_basis": str(SIZING.relative_to(ROOT)),
            "blender_version": cassette["blender_version"],
        },
        "material_and_load_assumptions": {
            "elastic_modulus_MPa": ELASTIC_MODULUS_MPA,
            "screw_root_diameter_assumed_mm": diameter,
            "axial_compressive_load_per_screw_N": axial_load,
            "lead_mm_per_rev": lead,
            "note": "Axial load and root diameter are inherited preliminary values; no proof of actual material grade, straightness, residual stress or thread-root profile is available.",
        },
        "updated_bearing_detail_geometry": {
            "shaft_root_core_y_bounds_mm": [shaft_start, shaft_end],
            "shaft_root_core_length_mm": shaft_length,
            "threaded_section_y_bounds_mm": [threaded_start, threaded_end],
            "threaded_length_mm": thread_length,
            "fixed_7204_pair_centres_y_mm": support_centres[:2],
            "fixed_pair_geometric_centre_y_mm": fixed_pair_centre,
            "fixed_pair_envelope_y_mm_14mm_bearings": fixed_pair_envelope,
            "distal_NU204_centre_y_mm": distal_support_centre,
            "radial_support_centre_span_mm": distal_support_centre - fixed_pair_centre,
        },
        "legacy_cassette_geometry": {
            "source_screw_axis_y_bounds_mm": [old_axis_start, old_axis_end],
            "source_screw_axis_length_mm": old_axis_end - old_axis_start,
            "legacy_bearing_block_centres_y_mm": [
                cassette["static_objects_at_open_frame"]["TR24x5 screw | bearing block inner"]["world_location_mm"][1],
                cassette["static_objects_at_open_frame"]["TR24x5 screw | bearing block outer"]["world_location_mm"][1],
            ],
            "updated_fixed_pair_centres_outside_legacy_shaft_envelope_y_mm": legacy_fixed_centres_outside,
            "updated_fixed_pair_envelope_outside_legacy_shaft_envelope": legacy_pair_envelope_outside,
            "interpretation": "The old cassette shaft/bearing proxies are not geometrically compatible with the later 620 mm shaft and -326/-312 mm fixed pair. Use the newer shaft-bearing model for support stations; the old animation is used only as nut-motion source.",
        },
        "travel_summary": {
            "analyzed_frames": len(frame_rows),
            "retracted_nut_centres_y_mm": [retracted["nut_block_1_centre_y_mm"], retracted["nut_block_2_centre_y_mm"]],
            "full_lift_nut_centres_y_mm": [full_lift["nut_block_1_centre_y_mm"], full_lift["nut_block_2_centre_y_mm"]],
            "nut_travel_mm": full_lift["nut_block_1_centre_y_mm"] - retracted["nut_block_1_centre_y_mm"],
            "nut_block_spacing_mm": full_lift["nut_block_spacing_mm"],
            "minimum_thread_entry_margin_mm_over_motion": min_entry,
            "minimum_thread_exit_margin_mm_over_motion": min_exit,
            "all_sampled_nut_blocks_within_threaded_section": all(row["nut_group_within_threaded_section"] for row in frame_rows),
            "maximum_compression_length_to_far_nut_outer_face_mm": max_length,
            "maximum_compression_length_frame": max_row["frame"],
            "maximum_compression_length_to_nut_centre_mm": max_row["compression_length_to_nut_centre_mm"],
            "full_lift_span_from_fixed_pressure_plane_1_to_nut_face_mm": full_lift["compression_span_from_fixed_pressure_plane_1_to_nut_face_mm"],
            "full_lift_span_from_fixed_pressure_plane_2_to_nut_face_mm": full_lift["compression_span_from_fixed_pressure_plane_2_to_nut_face_mm"],
            "conservative_maximum_span_from_fixed_pair_to_nut_face_mm": max_fixed_plane_span,
            "distal_bearing_centre_minus_farthest_nut_face_at_full_lift_mm": distal_support_centre - full_lift["farthest_nut_outer_face_y_mm"],
        },
        "euler_sensitivity_at_full_lift_from_pair_centroid": {
            label: {
                "K_factor": k_factor,
                "critical_load_N": full_lift[f"euler_pcr_{label}_N"],
                "critical_load_over_axial_load": full_lift[f"euler_ratio_{label}"],
            }
            for label, k_factor in K_FACTORS.items()
        },
        "euler_sensitivity_at_full_lift_conservative_fixed_row_span": conservative_euler,
        "frame_sweep": frame_rows,
        "limitations": [
            "The nut blocks are illustrative geometric envelopes; actual thread engagement, bearing pressure and load-sharing between the two blocks are not specified.",
            "The fixed 7204 pair and distal NU204 are modeled as idealized support stations; bearing internal contact, preload, housing rotational stiffness and shaft shoulder flexibility are omitted.",
            "The K factors are ideal Euler boundary-condition sensitivities, not measured end conditions or a code-compliant column design.",
            "The distal NU204 lies beyond the travelling nut at the full-lift position; it does not shorten the compressed screw segment between the fixed drive-end support and the loaded nut.",
            "The load used is the preliminary 1.404 kN per screw. Combined bending from gear forces, thread runout, buckling imperfections, fatigue, vibration, critical speed and yielding are not included.",
            "The extracted 620 mm shaft is a CAD packaging concept, and the 520 mm animation shaft remains an older proxy. The complete updated geometry has not yet been integrated into one assembly.",
        ],
    }



def write_geometry_svg(data: dict) -> None:
    """Draw a scaled axial layout to expose the CAD geometry mismatch."""
    summary = data["travel_summary"]
    geo = data["updated_bearing_detail_geometry"]
    legacy = data["legacy_cassette_geometry"]
    width, height = 1440, 710
    x0, x1 = 245.0, 1325.0
    y_min, y_max = -360.0, 280.0
    def xmap(y_mm: float) -> float:
        return x0 + (y_mm - y_min) / (y_max - y_min) * (x1 - x0)
    def text(x: float, y: float, value: str, size: int = 16, color: str = "#293847", weight: str = "normal") -> str:
        return f'<text x="{x:.1f}" y="{y:.1f}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}">{value}</text>'
    def line(xa: float, xb: float, y: float, color: str, stroke: int = 2, dash: str = "") -> str:
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="{color}" stroke-width="{stroke}"{dash_attr}/>'
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fbfcfd"/>',
        text(48, 48, "TR24×5 — course des écrous et implantation des appuis", 27, "#1d2c3b", "bold"),
        text(48, 78, "Vue axiale schématique à l'échelle • positions Y en mm • enveloppes CAO, non libérées pour fabrication", 15, "#5b6c7b"),
    ]
    # Coordinate ruler.
    ruler_y = 120
    parts.append(line(x0, x1, ruler_y, "#6f7d89", 2))
    for tick in range(-350, 281, 50):
        xx = xmap(tick)
        parts.append(line(xx, xx, ruler_y - 6, "#6f7d89", 1))
        parts.append(line(xx, xx, ruler_y + 6, "#6f7d89", 1))
        parts.append(text(xx - 16, ruler_y - 13, str(tick), 11, "#596b78"))

    # Updated 620 mm root core.
    shaft = geo["shaft_root_core_y_bounds_mm"]
    parts.append(text(48, 174, "Noyau de vis 620 mm", 17, "#1f3548", "bold"))
    parts.append(f'<rect x="{xmap(shaft[0]):.1f}" y="184" width="{xmap(shaft[1])-xmap(shaft[0]):.1f}" height="18" rx="5" fill="#71818e"/>')
    parts.append(text(xmap(shaft[0]) + 8, 198, "Ø18,5 supposé", 11, "#ffffff"))

    # Threaded length, based on the shaft detail metadata.
    thread = geo["threaded_section_y_bounds_mm"]
    parts.append(text(48, 250, "Section filetée indiquée 460 mm", 17, "#1f3548", "bold"))
    parts.append(f'<rect x="{xmap(thread[0]):.1f}" y="260" width="{xmap(thread[1])-xmap(thread[0]):.1f}" height="22" rx="4" fill="#aebdca" stroke="#5d7180"/>')
    parts.append(text(xmap(thread[0]) + 7, 276, "Y = −235", 11, "#2e4050"))
    parts.append(text(xmap(thread[1]) - 58, 276, "+225", 11, "#2e4050"))

    # Bearing locations.
    parts.append(text(48, 340, "Appuis du modèle récent", 17, "#1f3548", "bold"))
    for idx, yy in enumerate(geo["fixed_7204_pair_centres_y_mm"]):
        xx = xmap(yy)
        parts.append(f'<rect x="{xx-10:.1f}" y="350" width="20" height="42" rx="3" fill="#276d9b" stroke="#164364" stroke-width="1.5"/>')
        parts.append(text(xx - 24, 408 + idx * 16, f"7204 {chr(65+idx)}", 12, "#245b80"))
    xx = xmap(geo["distal_NU204_centre_y_mm"])
    parts.append(f'<rect x="{xx-10:.1f}" y="350" width="20" height="42" rx="3" fill="#cf8a32" stroke="#89571d" stroke-width="1.5"/>')
    parts.append(text(xx - 35, 408, "NU204", 12, "#8a571d"))

    # Nut positions at both ends of the prescribed travel.
    parts.append(text(48, 470, "Blocs d'écrou : rétracté / levage complet", 17, "#1f3548", "bold"))
    for bounds in ((-197.307, -163.307), (-121.307, -87.307)):
        parts.append(f'<rect x="{xmap(bounds[0]):.1f}" y="482" width="{xmap(bounds[1])-xmap(bounds[0]):.1f}" height="23" rx="3" fill="#83939f" stroke="#536573"/>')
    for bounds in ((87.307, 121.307), (163.307, 197.307)):
        parts.append(f'<rect x="{xmap(bounds[0]):.1f}" y="482" width="{xmap(bounds[1])-xmap(bounds[0]):.1f}" height="23" rx="3" fill="#2f936d" stroke="#1e6449"/>')
    parts.append(text(xmap(-196), 525, "Rétracté", 12, "#536573"))
    parts.append(text(xmap(164), 525, "Haut", 12, "#1e6449"))
    parts.append(line(xmap(-180.307), xmap(104.307), 545, "#2f936d", 3))
    parts.append(f'<path d="M {xmap(104.307):.1f} 545 l -10 -6 l 0 12 z" fill="#2f936d"/>')
    parts.append(text((xmap(-180.307)+xmap(104.307))/2 - 74, 540, "Course = 284,615 mm", 12, "#1e6449"))

    # Conservative compression span from the furthest fixed bearing pressure plane to the loaded nut face.
    face_y = summary["full_lift_nut_centres_y_mm"][1] + 17.0
    fixed_y = min(geo["fixed_7204_pair_centres_y_mm"])
    parts.append(text(48, 600, "Portée géométrique au point haut", 17, "#1f3548", "bold"))
    parts.append(line(xmap(fixed_y), xmap(face_y), 612, "#bf5448", 4))
    parts.append(f'<path d="M {xmap(face_y):.1f} 612 l -11 -6 l 0 12 z" fill="#bf5448"/>')
    parts.append(text((xmap(fixed_y)+xmap(face_y))/2 - 80, 604, f"{face_y-fixed_y:.1f} mm", 15, "#a83f35", "bold"))

    # Stale 520 mm source proxy.
    old = legacy["source_screw_axis_y_bounds_mm"]
    parts.append(text(48, 664, "Ancienne scène animée : axe 520 mm (obsolète pour les appuis fixes récents)", 14, "#7b6260"))
    parts.append(line(xmap(old[0]), xmap(old[1]), 677, "#9c7773", 3, "8 5"))
    for yy in legacy["legacy_bearing_block_centres_y_mm"]:
        parts.append(f'<path d="M {xmap(yy):.1f} 669 l -7 14 l 14 0 z" fill="#9c7773"/>')
    parts.append('</svg>')
    (OUT / "nut_travel_bearing_layout.svg").write_text("\n".join(parts), encoding="utf-8")

def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_nut_travel_buckling_v1.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (OUT / "nut_travel_buckling_frame_sweep.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(data["frame_sweep"][0]))
        writer.writeheader(); writer.writerows(data["frame_sweep"])
    write_geometry_svg(data)


def main() -> None:
    data = build()
    write_outputs(data)
    print(json.dumps({
        "travel_summary": data["travel_summary"],
        "euler_sensitivity_at_full_lift_from_pair_centroid": data["euler_sensitivity_at_full_lift_from_pair_centroid"],
        "euler_sensitivity_at_full_lift_conservative_fixed_row_span": data["euler_sensitivity_at_full_lift_conservative_fixed_row_span"],
        "legacy_geometry": data["legacy_cassette_geometry"],
        "layout_svg": str(OUT / "nut_travel_bearing_layout.svg"),
        "outputs": str(OUT),
    }, indent=2))


if __name__ == "__main__":
    main()
