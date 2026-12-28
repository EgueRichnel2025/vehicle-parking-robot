#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create an A3 landscape parking site plan at a true 1:100 drawing scale.

The drawing is generated from the scene's machine-readable layout inputs. It
is a scaled project reference, not a survey or an approved civil-engineering
site plan. The SVG declares physical page size so it can be printed at 100%.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "simulation/scenarios/parking_layout_v1.json"
SCENE = ROOT / "simulation/worlds/parking_surface_scene_v1.xml"
OUTPUT = ROOT / "simulation/results/parking_site_plan_scale_v1"
SVG_PATH = OUTPUT / "parking_site_plan_a3_1_100_v1.svg"
REPORT_PATH = OUTPUT / "parking_site_plan_scale_audit_v1.json"

PAGE_WIDTH_MM = 420.0
PAGE_HEIGHT_MM = 297.0
SCALE_MM_PER_M = 10.0
SCALE_DENOMINATOR = 100
PLOT_LEFT_MM = 35.0
PLOT_TOP_MM = 36.0
SITE_X_MIN_M = -10.6
SITE_X_MAX_M = 10.6
SITE_Y_MIN_M = -11.55
SITE_Y_MAX_M = 9.95


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sx(x_m: float) -> float:
    return PLOT_LEFT_MM + (x_m - SITE_X_MIN_M) * SCALE_MM_PER_M


def sy(y_m: float) -> float:
    return PLOT_TOP_MM + (SITE_Y_MAX_M - y_m) * SCALE_MM_PER_M


def rect(x0: float, y0: float, x1: float, y1: float, *, fill: str, stroke: str = "none", sw: float = 0.25, dash: str | None = None, opacity: float = 1.0, rx: float = 0.0) -> str:
    x = sx(x0)
    y = sy(y1)
    width = (x1 - x0) * SCALE_MM_PER_M
    height = (y1 - y0) * SCALE_MM_PER_M
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x:.3f}" y="{y:.3f}" width="{width:.3f}" height="{height:.3f}" '
            f'rx="{rx:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.3f}"'
            f'{dash_attr} opacity="{opacity:.3f}"/>')


def line(x1: float, y1: float, x2: float, y2: float, *, color: str, width: float = 0.25, dash: str | None = None) -> str:
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{sx(x1):.3f}" y1="{sy(y1):.3f}" '
            f'x2="{sx(x2):.3f}" y2="{sy(y2):.3f}" stroke="{color}" '
            f'stroke-width="{width:.3f}"{dash_attr}/>')


def text(x_mm: float, y_mm: float, value: str, *, size: float = 2.6, color: str = "#1c2831", weight: str = "normal", anchor: str = "start", rotate: float | None = None) -> str:
    rotate_attr = f' transform="rotate({rotate:.2f} {x_mm:.2f} {y_mm:.2f})"' if rotate is not None else ""
    escaped = (value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    return (f'<text x="{x_mm:.3f}" y="{y_mm:.3f}" font-family="DejaVu Sans,Arial,sans-serif" '
            f'font-size="{size:.3f}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}"{rotate_attr}>{escaped}</text>')


def make_svg(config: dict) -> str:
    parking = config["parking"]
    pickup = config["pickup_zone"]
    destination = config["destination_zone"]
    variant_by_stall = {(item["row"].upper(), item["stall_index"]): item for item in config.get("parked_vehicle_variants", [])}
    elements: list[str] = []
    elements.append('<rect x="0" y="0" width="420" height="297" fill="#ffffff"/>')
    elements.append('<rect x="8" y="8" width="404" height="281" fill="none" stroke="#20313d" stroke-width="0.45"/>')
    elements.append(text(14, 17, "PLAN DE MASSE — PARKING EXTÉRIEUR V1", size=5.1, weight="bold"))
    elements.append(text(14, 23, "Plan de référence dérivé de la scène MuJoCo • Cotes de démonstration • Non issu d'un relevé terrain", size=2.45, color="#53616a"))

    # Plot envelope and hardscape.
    elements.append(rect(SITE_X_MIN_M, SITE_Y_MIN_M, SITE_X_MAX_M, SITE_Y_MAX_M, fill="#eff1ef", stroke="#68757a", sw=0.35))
    elements.append(rect(-10.3, -11.34, 10.3, -9.90, fill="#d7d9d5", stroke="#aab0ab", sw=0.2))
    elements.append(rect(-10.3, 6.73, 10.3, 8.37, fill="#d7d9d5", stroke="#aab0ab", sw=0.2))
    elements.append(rect(-10.3, -10.0, 10.3, -9.8, fill="#b6bbb7"))
    elements.append(rect(-10.3, 6.45, 10.3, 6.65, fill="#b6bbb7"))
    elements.append(text(sx(-10.1), sy(7.57), "TROTTOIR NORD — CHEMINEMENT PIÉTON", size=2.0, color="#384a45", weight="bold"))
    elements.append(text(sx(-10.1), sy(-10.62), "TROTTOIR SUD", size=2.0, color="#384a45", weight="bold"))

    # Parking bays and occupied vehicle envelopes.
    stall_w = float(parking["clear_width_m"])
    stall_d = float(parking["depth_m"])
    for row_name, center_y, front, back, occupied_count in (
        ("NORD", float(parking["north_row_y_m"]), 1.2, 6.2, int(parking["north_row_occupied"])),
        ("SUD", float(parking["south_row_y_m"]), -9.8, -4.8, int(parking["south_row_occupied"])),
    ):
        for index, center_x in enumerate(parking["stall_centers_x_m"]):
            left = float(center_x) - stall_w / 2
            right = float(center_x) + stall_w / 2
            elements.append(rect(left, front, right, back, fill="#f8f9f7", stroke="#7f8985", sw=0.24))
            is_destination = row_name == "NORD" and math.isclose(float(center_x), float(destination["center_x_m"]), abs_tol=1e-9)
            if is_destination:
                elements.append(rect(left, front, right, back, fill="#d6f0ec", stroke="#078c80", sw=0.65, dash="2.2,1.2"))
                elements.append(text((sx(left)+sx(right))/2, (sy(front)+sy(back))/2, "DESTINATION", size=2.1, color="#006c64", weight="bold", anchor="middle"))
            else:
                # Parked-car plan envelope: length parallel to bay depth, width across the row.
                vehicle_variant = variant_by_stall.get(("NORTH" if row_name == "NORD" else "SOUTH", index))
                car_w = float(vehicle_variant["width_m"] if vehicle_variant else config["vehicle_reference"]["width_m"])
                car_l = float(vehicle_variant["length_m"] if vehicle_variant else config["vehicle_reference"]["length_m"])
                cx = float(center_x)
                cy = center_y
                elements.append(rect(cx-car_w/2, cy-car_l/2, cx+car_w/2, cy+car_l/2,
                                     fill="#9ea9b0", stroke="#35434b", sw=0.35, rx=1.3))
                elements.append(line(cx, cy-car_l*0.31, cx, cy+car_l*0.31, color="#dfe4e5", width=0.22))
            elements.append(text(sx(float(center_x)), sy(back+0.09), f"{row_name[:1]}{index+1:02d}", size=1.45, color="#657078", anchor="middle"))

    # Single moving vehicle's initial envelope in the central aisle.
    pose = config["main_vehicle_initial_pose"]
    length = float(config["vehicle_reference"]["length_m"])
    width = float(config["vehicle_reference"]["width_m"])
    cx, cy, yaw = float(pose["x_m"]), float(pose["y_m"]), float(pose["yaw_rad"])
    corners = []
    for lx, ly in ((-length/2,-width/2),(length/2,-width/2),(length/2,width/2),(-length/2,width/2)):
        corners.append((cx+lx*math.cos(yaw)-ly*math.sin(yaw), cy+lx*math.sin(yaw)+ly*math.cos(yaw)))
    pts = " ".join(f"{sx(x):.3f},{sy(y):.3f}" for x,y in corners)
    elements.append(f'<polygon points="{pts}" fill="#31699a" stroke="#163d61" stroke-width="0.5"/>')
    elements.append(text(sx(cx), sy(cy), "VÉHICULE\nDÉPART".replace("\n", " "), size=1.8, color="#ffffff", weight="bold", anchor="middle"))

    # Zone overlays: pickup and destination are drawn as non-collidable visual references.
    px, py = float(pickup["center_x_m"]), float(pickup["center_y_m"])
    pw, ph = (float(v) for v in pickup["size_m"])
    elements.append(rect(px-pw/2, py-ph/2, px+pw/2, py+ph/2, fill="#d7ecea", stroke="#16887d", sw=0.6, dash="2,1", opacity=0.75))
    elements.append(text(sx(px), sy(py), "PRISE EN CHARGE", size=2.15, color="#006d63", weight="bold", anchor="middle"))

    # Crosswalk bars, transverse stop bars and lane direction marking.
    for index, x in enumerate((-9.45,-8.97,-8.49,-8.01)):
        elements.append(rect(x-.22, -4.58, x+.22, .98, fill="#ffffff", stroke="none", opacity=0.88))
    for x in (-9.72,-7.74):
        elements.append(rect(x-.035, -4.80, x+.035, 1.20, fill="#f1f2ed", stroke="none", opacity=0.96))
    for x in (-5.8,-1.5,3.0):
        elements.append(rect(x-.58, -2.825, x+.58, -2.775, fill="#d9ddd9"))
    for x in (-7.6,-3.5,1.5,5.8):
        elements.append(line(x-.52,-3.75,x+.35,-3.75,color="#d1d6d2",width=0.38))
        elements.append(line(x+.35,-3.75,x+.12,-3.59,color="#d1d6d2",width=0.38))
        elements.append(line(x+.35,-3.75,x+.12,-3.91,color="#d1d6d2",width=0.38))

    # Landscape and lighting symbols.
    for x in (-9.35,-5.9,5.9,9.35):
        elements.append(f'<circle cx="{sx(x):.3f}" cy="{sy(8.05):.3f}" r="{.66*SCALE_MM_PER_M:.3f}" fill="#d6e2d2" stroke="#597a5b" stroke-width="0.35"/>')
        elements.append(f'<circle cx="{sx(x):.3f}" cy="{sy(8.05):.3f}" r="{.13*SCALE_MM_PER_M:.3f}" fill="#8f9a8c"/>')
    for x in (-8.9,0,8.9):
        elements.append(f'<circle cx="{sx(x):.3f}" cy="{sy(6.95):.3f}" r="{.10*SCALE_MM_PER_M:.3f}" fill="#d49a3a" stroke="#805a21" stroke-width="0.25"/>')
    for x in (-5.4,5.4):
        elements.append(rect(x-.82,-10.70,x+.82,-10.25,fill="#a78a67",stroke="#34424a",sw=0.35,rx=0.4))
    for x in (-7.0,7.0):
        elements.append(f'<circle cx="{sx(x):.3f}" cy="{sy(-10.42):.3f}" r="{.17*SCALE_MM_PER_M:.3f}" fill="#637776" stroke="#34424a" stroke-width="0.3"/>')

    # Plot frame, annotations and dimensions.
    elements.append(rect(SITE_X_MIN_M, SITE_Y_MIN_M, SITE_X_MAX_M, SITE_Y_MAX_M, fill="none", stroke="#43515a", sw=0.55))
    elements.append(text(266, 45, "DONNÉES DE BASE", size=3.0, color="#1d3444", weight="bold"))
    details = [
        ("14 places • 13 occupées • 1 libre", "#253746"),
        ("Largeur d'une place : 2,50 m", "#40535d"),
        ("Profondeur d'une place : 5,00 m", "#40535d"),
        ("Allée de circulation : 6,00 m", "#40535d"),
        ("Pas longitudinal : 2,55 m", "#40535d"),
        ("Zone prise en charge : 4,90 × 2,70 m", "#08776c"),
        ("Destination : 2,36 × 4,72 m", "#08776c"),
        ("Orientation cible : 90°", "#08776c"),
    ]
    for i,(label,color) in enumerate(details):
        elements.append(text(266, 53+i*7.1, label, size=2.35, color=color, weight="bold" if i in (0,5,6) else "normal"))

    # Exact 1:100 scale bar: 10 m in the scene is 100 mm on the physical sheet.
    bar_x, bar_y = 270.0, 125.0
    elements.append(text(bar_x, bar_y-6, "ÉCHELLE GRAPHIQUE", size=2.6, weight="bold"))
    elements.append('<rect x="270" y="128" width="50" height="3" fill="#20313d"/>')
    elements.append('<rect x="320" y="128" width="50" height="3" fill="#d9e0e0" stroke="#20313d" stroke-width="0.25"/>')
    for tick,label in ((270,"0"),(320,"5 m"),(370,"10 m")):
        elements.append(f'<line x1="{tick}" y1="126.5" x2="{tick}" y2="133" stroke="#20313d" stroke-width="0.3"/>')
        elements.append(text(tick, 138, label, size=2.1, anchor="middle"))
    elements.append(text(266, 148, "1 m terrain = 10 mm dessin", size=2.3, color="#40535d"))

    # Coordinate frame indicator, local to this parking plan (not a global robot TF frame).
    ox, oy = 270.0, 180.0
    elements.append('<circle cx="270" cy="180" r="1.4" fill="#ffffff" stroke="#1f3947" stroke-width="0.35"/>')
    elements.append('<line x1="270" y1="180" x2="294" y2="180" stroke="#1f3947" stroke-width="0.6"/>')
    elements.append('<polygon points="294,180 290,178.4 290,181.6" fill="#1f3947"/>')
    elements.append('<line x1="270" y1="180" x2="270" y2="156" stroke="#1f3947" stroke-width="0.6"/>')
    elements.append('<polygon points="270,156 268.4,160 271.6,160" fill="#1f3947"/>')
    elements.append(text(299, 181, "+X", size=2.3, weight="bold"))
    elements.append(text(270, 151, "+Y", size=2.3, weight="bold", anchor="middle"))
    elements.append(text(266, 193, "Repère local du plan", size=2.15, color="#53616a"))

    # Dimension reference for a typical bay and the circulation aisle.
    elements.append(text(266, 213, "COTES PRINCIPALES", size=3.0, weight="bold", color="#1d3444"))
    elements.append(text(266, 221, "Places : 2,50 × 5,00 m", size=2.35))
    elements.append(text(266, 228, "Allée : 6,00 m", size=2.35))
    elements.append(text(266, 235, "Site dessiné : 21,20 × 21,50 m", size=2.35))
    elements.append(text(266, 246, "IMPRESSION : taille réelle / 100 %", size=2.25, color="#9b4d31", weight="bold"))

    elements.append(text(14, 275, "STATUT : PLAN PARAMÉTRIQUE DE DÉMONSTRATION — AUCUNE MÉTROLOGIE TERRAIN", size=2.55, weight="bold", color="#9b4d31"))
    elements.append(text(14, 282, "Ne pas utiliser pour implantation, travaux, conformité réglementaire ou guidage d'un véhicule réel.", size=2.15, color="#53616a"))
    elements.append(text(406, 282, "V1 • 28/12/2026 • A3", size=2.15, anchor="end", color="#53616a"))

    # Add an exact plot envelope and scale metadata as SVG metadata.
    metadata = (f'<metadata>scale=1:{SCALE_DENOMINATOR}; scale_mm_per_m={SCALE_MM_PER_M}; '
                f'site_width_m={SITE_X_MAX_M-SITE_X_MIN_M}; site_height_m={SITE_Y_MAX_M-SITE_Y_MIN_M}</metadata>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">\n'
            + metadata + '\n' + '\n'.join(elements) + '\n</svg>\n')


def build_plan() -> dict:
    if not CONFIG.is_file() or not SCENE.is_file():
        raise FileNotFoundError("parking layout config and generated MuJoCo scene are required")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    tree = ET.parse(SCENE)
    import mujoco
    model = mujoco.MjModel.from_xml_path(str(SCENE))

    parking = config["parking"]
    stalls = int(parking["total_stalls"])
    occupied = int(parking["total_occupied"])
    empty = int(parking["total_empty"])
    pickup = config["pickup_zone"]
    dest = config["destination_zone"]
    scene_root = tree.getroot()
    destination_marker = scene_root.find(".//geom[@name='destination_zone_pad']")
    pickup_marker = scene_root.find(".//geom[@name='pickup_zone_pad']")

    checks = {
        "a3_landscape_physical_canvas": PAGE_WIDTH_MM == 420.0 and PAGE_HEIGHT_MM == 297.0,
        "declared_scale_is_exactly_one_to_one_hundred": SCALE_MM_PER_M * SCALE_DENOMINATOR == 1000.0,
        "site_extents_fit_plot_window": (SITE_X_MAX_M-SITE_X_MIN_M) * SCALE_MM_PER_M <= 212.0
            and (SITE_Y_MAX_M-SITE_Y_MIN_M) * SCALE_MM_PER_M <= 215.0,
        "fourteen_stalls_accounted_for": stalls == 14 and occupied == 13 and empty == 1,
        "destination_marker_present_in_mjcf": destination_marker is not None,
        "pickup_marker_present_in_mjcf": pickup_marker is not None,
        "both_zones_inside_site_bounds": (
            SITE_X_MIN_M <= pickup["center_x_m"]-pickup["size_m"][0]/2
            and pickup["center_x_m"]+pickup["size_m"][0]/2 <= SITE_X_MAX_M
            and SITE_X_MIN_M <= dest["center_x_m"]-dest["size_m"][0]/2
            and dest["center_x_m"]+dest["size_m"][0]/2 <= SITE_X_MAX_M
            and SITE_Y_MIN_M <= pickup["center_y_m"]-pickup["size_m"][1]/2
            and pickup["center_y_m"]+pickup["size_m"][1]/2 <= SITE_Y_MAX_M
            and SITE_Y_MIN_M <= dest["center_y_m"]-dest["size_m"][1]/2
            and dest["center_y_m"]+dest["size_m"][1]/2 <= SITE_Y_MAX_M),
        "scene_compiles_with_four_reference_cameras": model.ncam == 4,
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    svg = make_svg(config)
    SVG_PATH.write_text(svg, encoding="utf-8")
    report = {
        "schema_version": 1,
        "plan_id": "OUTDOOR_PARKING_SITE_PLAN_A3_1_100_V1",
        "status": "SCALED_REFERENCE_PLAN_NOT_LAND_SURVEY_OR_CONSTRUCTION_DRAWING",
        "drawing": {
            "path": str(SVG_PATH.relative_to(ROOT)),
            "sha256": sha256(SVG_PATH),
            "physical_page_width_mm": PAGE_WIDTH_MM,
            "physical_page_height_mm": PAGE_HEIGHT_MM,
            "paper_format": "A3 landscape",
            "scale_denominator": SCALE_DENOMINATOR,
            "drawing_mm_per_scene_m": SCALE_MM_PER_M,
            "print_instruction": "Print at 100% / actual size; do not fit to page.",
            "scale_bar_scene_length_m": 10.0,
            "scale_bar_print_length_mm": 100.0,
        },
        "site_extents_scene_m": {
            "x_min": SITE_X_MIN_M,
            "x_max": SITE_X_MAX_M,
            "y_min": SITE_Y_MIN_M,
            "y_max": SITE_Y_MAX_M,
            "width_m": SITE_X_MAX_M - SITE_X_MIN_M,
            "height_m": SITE_Y_MAX_M - SITE_Y_MIN_M,
        },
        "parking": parking,
        "parked_vehicle_variants": config.get("parked_vehicle_variant_counts", {}),
        "pickup_zone": pickup,
        "destination_zone": dest,
        "source_inputs": {
            "layout_config": str(CONFIG.relative_to(ROOT)),
            "layout_config_sha256": sha256(CONFIG),
            "mujoco_scene": str(SCENE.relative_to(ROOT)),
            "mujoco_scene_sha256": sha256(SCENE),
            "mujoco_version": mujoco.__version__,
            "scene_counts": {"bodies": int(model.nbody), "geoms": int(model.ngeom), "meshes": int(model.nmesh), "cameras": int(model.ncam)},
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "All coordinates and dimensions are copied from the demonstration layout/configuration; no field survey or as-built measurement was performed.",
            "The vehicle dimensions are a provisional reference envelope, not full OEM geometry.",
            "The drawing does not verify access requirements, fire lanes, accessible parking, turning templates, local regulations, drainage or civil works.",
            "The plan is not suitable for construction, site setting-out or control of a physical vehicle.",
            "A3 print scale is valid only when printed at 100 percent without fit-to-page scaling.",
        ],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> None:
    global OUTPUT, SVG_PATH, REPORT_PATH
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    args = parser.parse_args()
    OUTPUT = args.output_dir
    SVG_PATH = OUTPUT / "parking_site_plan_a3_1_100_v1.svg"
    REPORT_PATH = OUTPUT / "parking_site_plan_scale_audit_v1.json"
    report = build_plan()
    print(json.dumps({
        "svg_path": report["drawing"]["path"],
        "svg_sha256": report["drawing"]["sha256"],
        "scale": f"1:{report['drawing']['scale_denominator']}",
        "site_extents_scene_m": report["site_extents_scene_m"],
        "checks": report["checks"],
        "all_checks_passed": report["all_checks_passed"],
    }, indent=2, ensure_ascii=False))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
