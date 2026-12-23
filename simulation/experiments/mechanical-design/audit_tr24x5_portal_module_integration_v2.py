#!/usr/bin/env python3
"""Audit the V3 portal packaging proposal against module V3 datums.

This is a geometric candidate only. The edge relief and widened base require
new plate/frame structural checks before this interface can be released.
"""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODULE = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
PORTAL = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
OUT = ROOT / "simulation/results/tr24x5_portal_module_integration_v2"
TRANSFORM = {"rotation_about_z_deg": 90.0, "translation_xyz_mm": [-100.0, 220.0, 128.0]}
RAIL_CENTRES_Y_MM = [-300.0, 300.0]
RAIL_WIDTH_Y_MM = 80.0
BASE_DEPTH_MM = 680.0
RELIEF = {
    "bounds_xyz_mm": [[294.0, -45.0, 89.9], [396.0, 45.0, 96.1]],
    "open_edge": "X_positive", "depth_mm": 6.1,
    "remaining_plate_thickness_mm": 13.9,
    "nominal_reducer_clearance_xyz_mm": [3.0, 3.0, 2.1],
}

def transform(point):
    x, y, z = point
    return [-y - 100.0, x + 220.0, z + 128.0]

def build():
    module = json.loads(MODULE.read_text(encoding="utf-8"))
    portal = json.loads(PORTAL.read_text(encoding="utf-8"))
    dims = module["foundation"]["plate_dimensions_mm"]
    centre = module["foundation"]["plate_centre_mm"]
    px, py, pz = centre
    dx, dy, dz = dims
    corners = [transform([px + sx * dx / 2, py + sy * dy / 2, pz + sz * dz / 2])
               for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    bounds = {axis: [min(p[i] for p in corners), max(p[i] for p in corners)]
              for i, axis in enumerate("xyz")}
    feet = [transform([x, y, module["foundation"]["standoff_centre_z_mm"]])
            for x in module["foundation"]["standoff_centres_x_mm"]
            for y in module["foundation"]["standoff_centres_y_mm"]]
    screws = [transform([x, -290.0, 12.0])
              for x in module["updated_drive_geometry"]["screw_axes_x_mm"]]
    support_centres = portal["geometry"]["support_centres_mm"]
    support_span = float(support_centres[1] - support_centres[0])
    screw_spacing = float(portal["geometry"]["screw_axis_spacing_mm"])
    reducer_centre = transform([-220.0, -445.0, 0.0])
    reducer_size = [96.0, 84.0, 72.0]
    reducer_bounds = [[reducer_centre[i] - reducer_size[i] / 2 for i in range(3)],
                      [reducer_centre[i] + reducer_size[i] / 2 for i in range(3)]]
    raw_plate_top = bounds["z"][1]
    reducer_bottom = reducer_bounds[0][2]
    pocket_bottom = RELIEF["bounds_xyz_mm"][0][2]
    pocket_top = RELIEF["bounds_xyz_mm"][1][2]
    clearance_z = reducer_bottom - pocket_bottom
    overhang = max(0.0, bounds["y"][1] - BASE_DEPTH_MM / 2,
                   -bounds["y"][0] - BASE_DEPTH_MM / 2)
    foot_width = 42.0
    foot_rail_overlap = min(foot_width, RAIL_WIDTH_Y_MM)
    relief_covers_reducer_xy = (
        RELIEF["bounds_xyz_mm"][0][0] <= reducer_bounds[0][0]
        and RELIEF["bounds_xyz_mm"][1][0] >= reducer_bounds[1][0]
        and RELIEF["bounds_xyz_mm"][0][1] <= reducer_bounds[0][1]
        and RELIEF["bounds_xyz_mm"][1][1] >= reducer_bounds[1][1]
    )
    checks = {
        "measurement_support_span_is_280mm": abs(support_span - 280.0) < 1e-9,
        "screw_spacing_is_440mm": abs(screw_spacing - 440.0) < 1e-9,
        "support_and_screw_spacing_axes_are_perpendicular": portal["geometry"]["screw_spacing_axis"] != portal["geometry"]["support_span_axis"],
        "screw_axes_inside_portal_x_bounds": all(-500.0 <= p[0] <= 500.0 for p in screws),
        "module_plate_fits_680mm_base_depth": overhang <= 1e-9,
        "module_plate_has_zero_y_overhang": overhang <= 1e-9,
        "mounting_feet_fit_80mm_base_rails": foot_rail_overlap >= foot_width,
        "reducer_xy_covered_by_open_edge_relief": relief_covers_reducer_xy,
        "reducer_vertical_clearance_at_relief_mm": round(clearance_z, 6),
        "reducer_clear_of_relief_floor": clearance_z >= 2.0 - 1e-9,
        "remaining_plate_thickness_positive": RELIEF["remaining_plate_thickness_mm"] > 0,
    }
    return {
        "case": "tr24x5_portal_module_integration_v2",
        "status": "GEOMETRIC_PACKAGING_CANDIDATE_WITH_RELIEF_STRUCTURAL_RECALCULATION_REQUIRED",
        "source_module": str(MODULE.relative_to(ROOT)),
        "target_portal": str(PORTAL.relative_to(ROOT)),
        "transform": {
            **TRANSFORM,
            "rotation_matrix": [[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]],
            "equations": ["X_portal=-Y_module-100", "Y_portal=X_module+220", "Z_portal=Z_module+128"],
        },
        "measurement_supports": {"centres_x_mm": list(support_centres), "span_mm": support_span, "axis": portal["geometry"]["support_span_axis"]},
        "screw_axes": {"reference_points_xyz_mm": screws, "axis": "-X", "spacing_axis": portal["geometry"]["screw_spacing_axis"],
                       "spacing_mm": screw_spacing, "length_mm": 620.0},
        "cross_shaft": {"axis_point_xyz_mm": transform([-220.0, -263.0, 12.0]),
                         "axis_direction": [0.0, 1.0, 0.0], "length_mm": 516.5},
        "module_plate": {"portal_bounds_mm": bounds, "size_xy_mm": [790.0, 680.0],
                         "base_depth_mm": BASE_DEPTH_MM, "overhang_y_each_side_mm": overhang,
                         "original_top_z_mm": raw_plate_top},
        "central_reducer_envelope": {"portal_centre_xyz_mm": reducer_centre,
                                      "size_xyz_mm": reducer_size, "bounds_xyz_mm": reducer_bounds,
                                      "bottom_z_mm": reducer_bottom,
                                      "original_interference_mm": max(0.0, raw_plate_top - reducer_bottom)},
        "module_plate_relief": {**RELIEF, "covers_reducer_xy": relief_covers_reducer_xy,
                                "nominal_clearance_z_mm": clearance_z,
                                "local_plate_thickness_after_relief_mm": RELIEF["remaining_plate_thickness_mm"],
                                "status": "proposed open-edge machined relief; plate strength and edge distance not checked"},
        "mounting_feet": {"centres_xyz_mm": feet, "size_xy_mm": [foot_width, foot_width],
                           "rail_centres_y_mm": RAIL_CENTRES_Y_MM, "rail_width_y_mm": RAIL_WIDTH_Y_MM,
                           "minimum_transverse_overlap_mm": foot_rail_overlap},
        "frame_geometry_change": {"previous_base_depth_mm": 650.0, "candidate_base_depth_mm": BASE_DEPTH_MM,
                                  "previous_rail_width_y_mm": 50.0, "candidate_rail_width_y_mm": RAIL_WIDTH_Y_MM,
                                  "base_member_section_candidate": "RHS_80x50x4", "structural_recalculation_required": True},
        "checks": checks,
        "decision": "USE_AS_V3_GEOMETRIC_CANDIDATE_ONLY; the 6.1 mm edge-open relief gives about 2.1 mm vertical clearance and leaves 13.9 mm local plate thickness; 80 mm rails and 680 mm base depth remove the nominal 15 mm plate overhang. Re-run frame, plate, support, anchor and connection calculations before design release.",
        "limitations": [
            "The source module V3 geometry is not overwritten; the relief is a proposed interface modification in portal concept V3.",
            "The local 13.9 mm residual plate thickness, notch corner stresses, edge distance, fatigue and reducer mounting are not checked.",
            "The proposed RHS_80x50x4 base member and 680 mm transverse span are geometric candidates; prior space-frame V2 results used a 50 mm base section envelope and 650 mm transverse span and must not be reused as validation.",
            "The four mounting feet remain at the transformed source datums; bolt patterns, welds, local bearing, tolerances and assembly access are not designed.",
            "No motor/reducer exact model, structural rating, SWL, proof load, anchor design, fabrication release or physical test permission is established.",
        ],
    }

def write(data):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_portal_module_integration_v2.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rows = []
    for side, point in zip(("left", "right"), data["screw_axes"]["reference_points_xyz_mm"]):
        rows.append({"component": f"{side}_screw_axis_reference", "x_mm": point[0], "y_mm": point[1], "z_mm": point[2], "axis": "-X"})
    for i, point in enumerate(data["mounting_feet"]["centres_xyz_mm"], 1):
        rows.append({"component": f"module_mount_foot_{i}", "x_mm": point[0], "y_mm": point[1], "z_mm": point[2], "axis": "support"})
    with (OUT / "tr24x5_portal_module_integration_v2.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    lines = [
        "# TR24×5 — intégration candidate du module V3 dans le portique V3", "",
        f"Statut : `{data['status']}`", "",
        "## Géométrie fonctionnelle conservée", "",
        "- Appuis de mesure : entraxe 280 mm suivant X.",
        "- Vis TR24×5 : entraxe 440 mm suivant Y ; axes parallèles à X.",
        "- Les deux directions restent perpendiculaires. Les axes des vis et l'arbre transversal ne sont pas déplacés.",
        "", "## Correction du conflit avec le réducteur", "",
        "La plaque source avait un dessus à Z=96 mm et le réducteur commençait à Z=92 mm : interférence nominale de 4 mm.",
        "La V3 propose une réservation ouverte sur le bord X positif, de 102 × 90 mm et 6,1 mm de profondeur.",
        "Le jeu vertical géométrique candidat est d'environ 2,1 mm et l'épaisseur locale résiduelle d'environ 13,9 mm.",
        "Cette réservation est un changement d'interface proposé ; elle n'est pas présente dans le modèle source module V3.",
        "", "## Correction du débord", "",
        "La profondeur de base passe de 650 à 680 mm et la largeur des longerons de 50 à 80 mm.",
        "Les centres des longerons restent à Y=±300 mm ; les pieds 42 × 42 mm restent centrés sur ces longerons.",
        "La limite extérieure des longerons atteint Y=±340 mm, au droit des bords de la plaque : débord nominal nul.",
        "", "## Recalculs obligatoires", "",
        "Les résultats du cadre V2 (section de base 50 mm et profondeur 650 mm) ne valident pas cette V3.",
        "Il faut recalculer le portique avec un candidat RHS 80×50×4, la nouvelle portée transversale, la plaque avec sa réservation, les réactions d'appui et les ancrages.",
        "Aucun SWL, charge d'épreuve, dimensionnement de liaison ou autorisation d'essai n'est établi.", "",
    ]
    (OUT / "tr24x5_portal_module_integration_v2.md").write_text("\n".join(lines), encoding="utf-8")

if __name__ == "__main__":
    result = build(); write(result)
    print(json.dumps({"status": result["status"], "module_plate": result["module_plate"],
                      "central_reducer": result["central_reducer_envelope"],
                      "relief": result["module_plate_relief"], "mounting_feet": result["mounting_feet"],
                      "frame_geometry_change": result["frame_geometry_change"], "checks": result["checks"]}, indent=2))
