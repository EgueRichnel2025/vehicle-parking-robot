#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Map free plan-envelope windows in the inherited TR24x5 foot outline.

Exclusion-zone screening only. Does not size or locate anchors.
"""
from __future__ import annotations
import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "simulation/results/tr24x5_foot_anchor_clearance_windows_v1"
SURVEY = ROOT / "simulation/inputs/mechanical-design/tr24x5_workshop_and_slab_survey_template_v1.json"
BASES = [
    {"name": "SHS_50x50x4", "breadth_mm": 50.0, "depth_mm": 50.0, "wall_mm": 4.0},
    {"name": "SHS_60x60x4", "breadth_mm": 60.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "SHS_80x80x5", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 5.0},
]
PLATE_X, PLATE_Y = 160.0, 650.0
HALF_X, HALF_Y = PLATE_X / 2, PLATE_Y / 2
TRANSVERSE_Y_END = 295.0
RAIL_Y = (-270.0, 270.0)
LONGITUDINAL_X_END = 500.0
OLD_MARKERS = ((0.0, -275.0), (0.0, 275.0))


def load_survey() -> dict[str, Any]:
    data = json.loads(SURVEY.read_text(encoding="utf-8"))
    if data.get("schema") != "tr24x5_workshop_and_slab_survey_v1":
        raise ValueError("Unexpected site survey schema")
    return data


def marker_intersections(x: float, y: float, width: float) -> tuple[bool, bool]:
    half = width / 2
    transverse = abs(x) <= half and abs(y) <= TRANSVERSE_Y_END
    longitudinal = any(
        abs(y - centre) <= half and abs(x) <= LONGITUDINAL_X_END
        for centre in RAIL_Y
    )
    return transverse, longitudinal


def build_configuration(base: dict[str, Any]) -> dict[str, Any]:
    width = float(base["breadth_mm"])
    half = width / 2
    raw_side_width = HALF_X - half
    central_half_length = min(abs(y) for y in RAIL_Y) - half
    raw_central_length = 2 * central_half_length
    end_band = max(0.0, HALF_Y - (max(abs(y) for y in RAIL_Y) + half))
    markers = []
    for i, (x, y) in enumerate(OLD_MARKERS, 1):
        cross, long = marker_intersections(x, y, width)
        markers.append({
            "marker_id": f"OLD-MARKER-{i:02d}", "position_xy_mm": [x, y],
            "visual_radius_mm": 10.0,
            "intersects_transverse_member_envelope": cross,
            "intersects_longitudinal_member_envelope": long,
            "usable_anchor_location": False,
            "reason": "AXIS_LIES_INSIDE_MEMBER_ENVELOPES",
        })
    zones = []
    for side, xb in (("LEFT", [-HALF_X, -half]), ("RIGHT", [half, HALF_X])):
        zones.append({
            "zone_id": f"{base['name']}-{side}-CENTRAL", "side": side,
            "x_bounds_mm": xb,
            "y_bounds_mm": [-central_half_length, central_half_length],
            "raw_clear_width_mm": raw_side_width,
            "raw_clear_length_mm": raw_central_length,
            "raw_plan_area_mm2": raw_side_width * raw_central_length,
            "status": "UNOBSTRUCTED_OUTER_ENVELOPE_WINDOW_ONLY",
            "anchor_fit": "UNASSESSED_HARDWARE_AND_EDGE_DISTANCES_UNKNOWN",
        })
    return {
        "section": base,
        "foot_outline_mm": [PLATE_X, PLATE_Y],
        "central_outboard_window_each_side": {
            "raw_width_mm": raw_side_width,
            "raw_length_mm": raw_central_length,
            "y_bounds_mm": [-central_half_length, central_half_length],
            "area_each_side_mm2": raw_side_width * raw_central_length,
        },
        "outer_end_band_each_end_mm": end_band,
        "old_marker_checks": markers,
        "candidate_unobstructed_zones": zones,
        "anchor_hole_or_axis_positions_defined": False,
        "selected_anchor_product": None,
        "selection_status": "NO_ANCHOR_ZONE_SELECTED",
    }


def build_report() -> dict[str, Any]:
    survey = load_survey()
    configs = [build_configuration(base) for base in BASES]
    groups = (
        survey["slab"]["geometry"],
        survey["slab"]["materials_and_reinforcement"],
        survey["slab"]["foundation_and_environment"],
    )
    filled = sum(value is not None for group in groups for value in group.values())
    all_old_blocked = all(
        m["intersects_transverse_member_envelope"] and m["intersects_longitudinal_member_envelope"]
        for c in configs for m in c["old_marker_checks"]
    )
    return {
        "case": "tr24x5_foot_anchor_clearance_windows_v1",
        "status": "PLAN_ENVELOPE_EXCLUSION_SCREEN_ONLY_NO_ANCHOR_DESIGN",
        "date": "2026-12-23", "units": "mm",
        "inputs": {
            "survey_template": str(SURVEY.relative_to(ROOT)),
            "survey_status": survey.get("status"),
            "populated_slab_fields": filled,
            "total_slab_fields": sum(len(group) for group in groups),
            "inherited_foot_outline_mm": [PLATE_X, PLATE_Y],
            "floor_datum_z_mm": 5.0, "base_member_centreline_z_mm": 35.0,
            "longitudinal_rail_centres_y_mm": list(RAIL_Y),
            "transverse_member_y_extent_mm": [-TRANSVERSE_Y_END, TRANSVERSE_Y_END],
        },
        "method": "Subtract nominal outer plan envelopes of one transverse and two longitudinal SHS base members from the inherited 160x650 mm visual foot outline.",
        "summary": {
            "candidate_sections": len(configs),
            "candidate_unobstructed_side_zones": sum(len(c["candidate_unobstructed_zones"]) for c in configs),
            "all_inherited_markers_overlap_both_member_envelopes": all_old_blocked,
            "raw_side_window_widths_mm": {c["section"]["name"]: c["central_outboard_window_each_side"]["raw_width_mm"] for c in configs},
            "raw_central_window_lengths_mm": {c["section"]["name"]: c["central_outboard_window_each_side"]["raw_length_mm"] for c in configs},
            "anchors_located": 0, "anchors_selected": 0,
        },
        "configurations": configs,
        "missing_before_anchor_design": [
            "anchor manufacturer/product and concrete approval",
            "anchor and hole diameter, washer/head envelope, installation clearance",
            "minimum anchor spacing and steel plate edge distance",
            "concrete strength, slab thickness, concrete edge distances and embedment",
            "reinforcement and embedded-services scan",
            "actual plate geometry, thickness, welds and load path into both base members",
            "combined tension/shear demand, prying and local member checks",
            "independent engineering review and site-owner drilling authorization",
        ],
        "decision": "DO_NOT_DRILL_OR_SELECT_ANCHORS_FROM_THIS_SCREEN",
    }


def render_svg(report: dict[str, Any]) -> str:
    scale, height, width = 0.52, 520, 1150
    centres = [205, 575, 945]
    plate_w, plate_h, top = PLATE_X * scale, PLATE_Y * scale, 78
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f7f8fa"/>',
        '<text x="575" y="30" text-anchor="middle" font-family="Arial" font-size="21" font-weight="bold" fill="#202833">TR24x5 — fenêtres géométriques libres dans l’empreinte héritée</text>',
        '<text x="575" y="53" text-anchor="middle" font-family="Arial" font-size="13" fill="#4c5663">Vert : hors enveloppes de profilés | Bleu : profilés | Rouge : anciens repères bloqués</text>',
    ]
    for cx, config in zip(centres, report["configurations"]):
        name = config["section"]["name"]
        b = float(config["section"]["breadth_mm"])
        half = b / 2
        left = cx - plate_w / 2
        def px(x: float) -> float:
            return left + (x + HALF_X) * scale
        def py(y: float) -> float:
            return top + (HALF_Y - y) * scale
        lines.append(f'<text x="{cx}" y="72" text-anchor="middle" font-family="Arial" font-size="16" font-weight="bold" fill="#202833">{name}</text>')
        lines.append(f'<rect x="{left:.2f}" y="{top:.2f}" width="{plate_w:.2f}" height="{plate_h:.2f}" fill="#ffffff" stroke="#202833" stroke-width="2"/>')
        y_low, y_high = -270 + half, 270 - half
        for x_low, x_high in ((-HALF_X, -half), (half, HALF_X)):
            lines.append(
                f'<rect x="{px(x_low):.2f}" y="{py(y_high):.2f}" '
                f'width="{(x_high-x_low)*scale:.2f}" height="{(y_high-y_low)*scale:.2f}" '
                'fill="#b8dfc2" stroke="#287a43" stroke-width="1.5"/>'
            )
        lines.append(f'<rect x="{px(-half):.2f}" y="{py(TRANSVERSE_Y_END):.2f}" width="{b*scale:.2f}" height="{2*TRANSVERSE_Y_END*scale:.2f}" fill="#427aa5" opacity="0.9"/>')
        for ry in RAIL_Y:
            lines.append(f'<rect x="{px(-HALF_X):.2f}" y="{py(ry+half):.2f}" width="{plate_w:.2f}" height="{b*scale:.2f}" fill="#427aa5" opacity="0.9"/>')
        for _, my in OLD_MARKERS:
            mx, cy = px(0), py(my)
            lines.append(f'<circle cx="{mx:.2f}" cy="{cy:.2f}" r="5" fill="#d62828" stroke="#ffffff" stroke-width="1"/>')
            lines.append(f'<path d="M {mx-7:.2f} {cy-7:.2f} L {mx+7:.2f} {cy+7:.2f} M {mx-7:.2f} {cy+7:.2f} L {mx+7:.2f} {cy-7:.2f}" stroke="#a10f19" stroke-width="2"/>')
        win = config["central_outboard_window_each_side"]
        lines.append(f'<text x="{cx}" y="432" text-anchor="middle" font-family="Arial" font-size="13" fill="#202833">Fenêtre brute : {win["raw_width_mm"]:.0f} × {win["raw_length_mm"]:.0f} mm</text>')
        lines.append(f'<text x="{cx}" y="452" text-anchor="middle" font-family="Arial" font-size="11" fill="#4c5663">Par côté, avant jeux et distances d’arête</text>')
    lines.extend([
        '<text x="575" y="485" text-anchor="middle" font-family="Arial" font-size="12" fill="#a10f19">Aucun trou ni axe d’ancrage proposé. Les zones vertes ne prouvent pas qu’un ancrage y tient.</text>',
        '</svg>',
    ])
    return "\n".join(lines) + "\n"


def write_outputs(report: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_foot_anchor_clearance_windows_v1.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (OUT / "tr24x5_foot_anchor_clearance_windows_v1.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["section", "side", "x_min_mm", "x_max_mm", "y_min_mm", "y_max_mm", "raw_clear_width_mm", "raw_clear_length_mm", "raw_plan_area_mm2", "anchor_fit", "status"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for config in report["configurations"]:
            for zone in config["candidate_unobstructed_zones"]:
                writer.writerow({
                    "section": config["section"]["name"], "side": zone["side"],
                    "x_min_mm": zone["x_bounds_mm"][0], "x_max_mm": zone["x_bounds_mm"][1],
                    "y_min_mm": zone["y_bounds_mm"][0], "y_max_mm": zone["y_bounds_mm"][1],
                    "raw_clear_width_mm": zone["raw_clear_width_mm"],
                    "raw_clear_length_mm": zone["raw_clear_length_mm"],
                    "raw_plan_area_mm2": zone["raw_plan_area_mm2"],
                    "anchor_fit": zone["anchor_fit"], "status": zone["status"],
                })
    (OUT / "tr24x5_foot_anchor_clearance_windows_v1.svg").write_text(render_svg(report), encoding="utf-8")
    s = report["summary"]
    rows = [
        "# TR24×5 — écran des fenêtres libres autour des profilés de base", "",
        "Date : 23 décembre 2026  ",
        "Statut : PLAN_ENVELOPE_EXCLUSION_SCREEN_ONLY_NO_ANCHOR_DESIGN  ",
        "Décision : DO_NOT_DRILL_OR_SELECT_ANCHORS_FROM_THIS_SCREEN", "",
        "## Entrées", "",
        f"- Empreinte visuelle héritée : {PLATE_X:.0f} × {PLATE_Y:.0f} mm ; ce n’est pas une platine dimensionnée.",
        f"- Relevé atelier/dalle : {report['inputs']['survey_status']} ({report['inputs']['populated_slab_fields']}/{report['inputs']['total_slab_fields']} champs de dalle renseignés).",
        "- Sections candidates : SHS 50×50×4, SHS 60×60×4 et SHS 80×80×5.", "",
        "## Fenêtres latérales centrales", "",
        "| Profilé de base | Largeur brute par côté | Longueur brute centrale |",
        "|---|---:|---:|",
    ]
    for c in report["configurations"]:
        w = c["central_outboard_window_each_side"]
        rows.append(f"| {c['section']['name']} | {w['raw_width_mm']:.0f} mm | {w['raw_length_mm']:.0f} mm |")
    rows.extend([
        "", "![Carte de plan des fenêtres libres](tr24x5_foot_anchor_clearance_windows_v1.svg)", "",
        "Les fenêtres vertes sont situées de part et d’autre de la traverse transversale, entre les enveloppes des deux longerons. Elles résultent d’une soustraction d’enveloppes extérieures nominales, sans tolérances ni jeux.",
        "",
        "Les anciens repères (0, −275) mm et (0, +275) mm se trouvent dans l’enveloppe de la traverse transversale et dans celle d’un longeron pour les trois sections. Ils ne sont ni des trous ni des positions d’ancrage utilisables.",
        "",
        "## Limites", "",
        "La largeur libre brute descend à 40 mm pour le SHS 80×80×5, avant diamètre du trou, rondelle, jeu d’installation et distances aux bords. Le produit d’ancrage, le diamètre, l’épaisseur réelle de platine, les propriétés du béton, les rives, les armatures, les réseaux et les efforts combinés restent inconnus.",
        "",
        "Le relevé reste UNSURVEYED. Une zone libre sur le plan ne prouve donc pas qu’un ancrage y est admissible ou que la dalle peut le recevoir. Aucune position d’ancrage n’est proposée ; aucun perçage, ancrage, fabrication ou chargement n’est autorisé.",
        "",
        "Générateur : simulation/experiments/mechanical-design/screen_tr24x5_foot_anchor_clearance_windows_v1.py",
        "Résultats : simulation/results/tr24x5_foot_anchor_clearance_windows_v1/",
    ])
    (OUT / "tr24x5_foot_anchor_clearance_windows_v1.md").write_text("\n".join(rows) + "\n", encoding="utf-8")


def main() -> None:
    report = build_report()
    write_outputs(report)
    print(json.dumps(report["summary"], indent=2))
    print(f"Survey status: {report['inputs']['survey_status']}")
    print(f"Decision: {report['decision']}")


if __name__ == "__main__":
    main()
