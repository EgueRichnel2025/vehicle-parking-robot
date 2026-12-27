#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen an external annular clamp-cap concept for the monoblock wheel faces."""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_annular_clamp_cap_screen_v1.json"
AUDIT_MODULE = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_attachment_zone_map_v1.py"

CAP_INNER_RADIUS_MM = 19.6
CAP_OUTER_RADIUS_MM = 43.7
HUB_RING_OUTER_RADIUS_MM = 22.5
LOBE_PAD_RADII_MM = (4.5, 5.0, 6.0)
CAP_THICKNESSES_MM = (1.0, 1.25, 1.5, 1.75)
HEAD_ENVELOPE_DIAMETERS_MM = (6.0, 8.0, 10.0, 12.0)
HEAD_EDGE_MARGIN_MM = 0.5
SHAFT_CLEARANCE_DIAMETER_MM = 3.2
GRID_BUFFER_MM = 0.5 * math.sqrt(2.0) / 2.0
TREAD_RADIUS_MM = 44.2
AXIAL_PACKAGE_LIMIT_MM = 44.0
CURRENT_MAX_AXIAL_WIDTH_MM = 40.741875767707825
MAX_REPORTED_SITES = 9


def load_zone_module():
    spec = importlib.util.spec_from_file_location("attachment_zone_audit", AUDIT_MODULE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load attachment-zone module: {AUDIT_MODULE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_reference_sites():
    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 144:
        raise RuntimeError(f"Expected 144 reference sites, got {len(rows)}")
    sites = {}
    for row in rows:
        key = (row["robot_end"], row["wheel_position"], row["face_side"])
        sites.setdefault(key, []).append({
            "candidate_index": int(row["candidate_index"]),
            "x_mm": float(row["x_mm"]),
            "z_mm": float(row["z_mm"]),
        })
    if len(sites) != 16 or any(len(value) != 9 for value in sites.values()):
        raise RuntimeError("Reference CSV must have nine centres for each of 16 interfaces")
    return sites


def main():
    zone = load_zone_module()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    monoblocks = [obj for obj in meshes if obj.name.startswith(zone.MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(zone.PLATE_PREFIX)]
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError(f"Expected 16 monoblocks and plates; got {len(monoblocks)}, {len(plates)}")

    reference = read_reference_sites()
    plate_by_key = {zone_identity(obj): obj for obj in plates}
    x_values = zone.GRID_MIN_MM + np.arange(zone.GRID_COUNT) * zone.GRID_STEP_MM
    z_values = zone.GRID_MIN_MM + np.arange(zone.GRID_COUNT) * zone.GRID_STEP_MM
    xx, zz = np.meshgrid(x_values, z_values)
    radial_grid = np.hypot(xx, zz)

    cap_planform = (
        (radial_grid >= CAP_INNER_RADIUS_MM + GRID_BUFFER_MM)
        & (radial_grid <= CAP_OUTER_RADIUS_MM - GRID_BUFFER_MM)
    )
    if not cap_planform.any():
        raise RuntimeError("Annular cap mask unexpectedly empty")

    interface_rows = []
    cap_style_names = ["full_annular_bridge"] + [f"nine_lobe_cap_r{radius:.1f}mm" for radius in LOBE_PAD_RADII_MM]
    support_area_values = {name: [] for name in cap_style_names}
    head_aggregate = {
        name: {
            diameter: {"sites_checked": 0, "sites_with_head_envelope": 0, "interfaces_with_all_nine": 0}
            for diameter in HEAD_ENVELOPE_DIAMETERS_MM
        }
        for name in cap_style_names
    }
    for monoblock in sorted(monoblocks, key=lambda obj: obj.name):
        key = zone_identity(monoblock)
        plate = plate_by_key.get(key)
        if plate is None:
            raise RuntimeError(f"No matching side plate for {monoblock.name}")
        sites = reference[key]
        hole_clear_mask = np.ones_like(cap_planform, dtype=bool)
        lobe_masks = {
            f"nine_lobe_cap_r{lobe_radius:.1f}mm": (
                (radial_grid >= CAP_INNER_RADIUS_MM + GRID_BUFFER_MM)
                & (radial_grid <= HUB_RING_OUTER_RADIUS_MM - GRID_BUFFER_MM)
            )
            for lobe_radius in LOBE_PAD_RADII_MM
        }
        for site in sites:
            distance_to_site = np.hypot(xx - site["x_mm"], zz - site["z_mm"])
            hole_clear_mask &= distance_to_site >= SHAFT_CLEARANCE_DIAMETER_MM / 2.0 + GRID_BUFFER_MM
            for lobe_radius in LOBE_PAD_RADII_MM:
                style = f"nine_lobe_cap_r{lobe_radius:.1f}mm"
                lobe_masks[style] |= distance_to_site <= lobe_radius - GRID_BUFFER_MM
        cap_style_masks = {"full_annular_bridge": cap_planform.copy()}
        cap_style_masks.update(lobe_masks)
        for style in cap_style_masks:
            cap_style_masks[style] &= hole_clear_mask
        side = key[2]
        monoblock_y = [float(v.co.y) * 1000.0 for v in monoblock.data.vertices]
        plate_y = [float(v.co.y) * 1000.0 for v in plate.data.vertices]
        outer_face_y = min(monoblock_y) if side == "LEFT" else max(monoblock_y)
        plate_contact_y = min(plate_y) if side == "LEFT" else max(plate_y)
        interface_plane_deviation = abs(abs(outer_face_y) - abs(plate_contact_y))
        if interface_plane_deviation > zone.PLANE_TOLERANCE_MM:
            # The cap contacts the monoblock outside face, not the plate plane.
            # Only the monoblock face itself is rasterized below.
            pass

        monoblock_face_mask = zone.rasterize_triangles(
            zone.mesh_triangles_xz(monoblock, outer_face_y)
        )
        site_rows = []
        for site in sites:
            radius = math.hypot(site["x_mm"], site["z_mm"])
            site_rows.append({
                **site,
                "radial_position_mm": radius,
            })

        style_rows = []
        interface = {
            "monoblock": monoblock.name,
            "side_plate": plate.name,
            "face_side": side,
            "reference_sites": len(sites),
            "outer_monoblock_face_local_y_mm": outer_face_y,
            "candidate_sites": site_rows,
            "cap_styles": style_rows,
        }
        for style, cap_mask in cap_style_masks.items():
            support_mask = cap_mask & monoblock_face_mask
            cap_cells = int(cap_mask.sum())
            supported_cells = int(support_mask.sum())
            cap_area_mm2 = cap_cells * zone.GRID_STEP_MM ** 2
            supported_area_mm2 = supported_cells * zone.GRID_STEP_MM ** 2
            support_fraction = supported_cells / cap_cells if cap_cells else 0.0
            support_area_values[style].append(supported_area_mm2)

            if style == "full_annular_bridge":
                radial_min = CAP_INNER_RADIUS_MM
                radial_max = CAP_OUTER_RADIUS_MM
                lobe_radius = None
            else:
                lobe_radius = float(style.rsplit("r", 1)[1].replace("mm", ""))
                radial_min = min(math.hypot(site["x_mm"], site["z_mm"]) - lobe_radius for site in sites)
                radial_max = max(math.hypot(site["x_mm"], site["z_mm"]) + lobe_radius for site in sites)

            head_scenarios = []
            for diameter in HEAD_ENVELOPE_DIAMETERS_MM:
                head_radius = diameter / 2.0
                fitted = 0
                for site in site_rows:
                    if style == "full_annular_bridge":
                        inner_clearance = site["radial_position_mm"] - head_radius - CAP_INNER_RADIUS_MM
                        outer_clearance = CAP_OUTER_RADIUS_MM - site["radial_position_mm"] - head_radius
                        passes = (
                            inner_clearance >= HEAD_EDGE_MARGIN_MM + GRID_BUFFER_MM
                            and outer_clearance >= HEAD_EDGE_MARGIN_MM + GRID_BUFFER_MM
                        )
                    else:
                        passes = lobe_radius >= head_radius + HEAD_EDGE_MARGIN_MM + GRID_BUFFER_MM
                    if passes:
                        fitted += 1
                agg = head_aggregate[style][diameter]
                agg["sites_checked"] += len(sites)
                agg["sites_with_head_envelope"] += fitted
                if fitted == len(sites):
                    agg["interfaces_with_all_nine"] += 1
                head_scenarios.append({
                    "illustrative_head_or_washer_envelope_diameter_mm": diameter,
                    "minimum_planar_edge_margin_mm": HEAD_EDGE_MARGIN_MM,
                    "sites_with_envelope_clearance": fitted,
                })

            style_rows.append({
                "cap_style": style,
                "cap_inner_radius_or_local_minimum_mm": radial_min,
                "cap_outer_radius_or_local_maximum_mm": radial_max,
                "lobe_pad_radius_mm": lobe_radius,
                "central_aperture_intrusion_mm": max(0.0, CAP_INNER_RADIUS_MM - radial_min),
                "connected_planform_regions": len(zone.connected_regions(cap_mask)),
                "cap_planform_grid_cells": cap_cells,
                "cap_planform_area_mm2": cap_area_mm2,
                "cap_underside_supported_grid_cells": supported_cells,
                "cap_underside_supported_area_mm2": supported_area_mm2,
                "cap_underside_supported_fraction": support_fraction,
                "head_envelope_scenarios": head_scenarios,
            })
        interface_rows.append(interface)

    thickness_rows = []
    for thickness in CAP_THICKNESSES_MM:
        added_total_axial = 2.0 * thickness
        total_width = CURRENT_MAX_AXIAL_WIDTH_MM + added_total_axial
        thickness_rows.append({
            "cap_thickness_per_side_mm": thickness,
            "number_of_caps_per_wheel_assembly": 2,
            "added_total_axial_width_mm": added_total_axial,
            "resulting_maximum_axial_width_mm": total_width,
            "axial_package_limit_mm": AXIAL_PACKAGE_LIMIT_MM,
            "remaining_axial_margin_mm": AXIAL_PACKAGE_LIMIT_MM - total_width,
            "axial_package_fits": total_width <= AXIAL_PACKAGE_LIMIT_MM + 1e-9,
        })

    cap_style_aggregate = []
    for style in cap_style_names:
        supports = [row for interface in interface_rows for row in interface["cap_styles"] if row["cap_style"] == style]
        head_rows = [
            {"illustrative_head_or_washer_envelope_diameter_mm": diameter, **head_aggregate[style][diameter]}
            for diameter in HEAD_ENVELOPE_DIAMETERS_MM
        ]
        cap_style_aggregate.append({
            "cap_style": style,
            "minimum_underside_supported_area_mm2": min(support_area_values[style]),
            "maximum_underside_supported_area_mm2": max(support_area_values[style]),
            "mean_underside_supported_area_mm2": sum(support_area_values[style]) / len(support_area_values[style]),
            "minimum_underside_supported_fraction": min(row["cap_underside_supported_fraction"] for row in supports),
            "maximum_underside_supported_fraction": max(row["cap_underside_supported_fraction"] for row in supports),
            "connected_planform_regions_minimum": min(row["connected_planform_regions"] for row in supports),
            "connected_planform_regions_maximum": max(row["connected_planform_regions"] for row in supports),
            "maximum_central_aperture_intrusion_mm": max(row["central_aperture_intrusion_mm"] for row in supports),
            "head_envelope_scenarios": head_rows,
        })

    report = {
        "audit": "compact_v2_mecanum_monoblock_annular_clamp_cap_screen_v1",
        "status": "ANNULAR_AND_NINE_LOBE_CLAMP_CAP_GEOMETRY_SCREEN_COMPLETED_NO_STRUCTURAL_RELEASE",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "concepts": {
            "full_annular_bridge": {
                "type": "continuous external annular cap over monoblock outer face",
                "inner_radius_mm": CAP_INNER_RADIUS_MM,
                "outer_radius_mm": CAP_OUTER_RADIUS_MM,
            },
            "nine_lobe_hub_caps": {
                "type": "central annular web with nine integral radial head-seat lobes",
                "hub_ring_inner_radius_mm": CAP_INNER_RADIUS_MM,
                "hub_ring_outer_radius_mm": HUB_RING_OUTER_RADIUS_MM,
                "lobe_pad_radii_mm": list(LOBE_PAD_RADII_MM),
            },
            "shaft_clearance_holes_per_cap": 9,
            "illustrative_shaft_clearance_diameter_mm": SHAFT_CLEARANCE_DIAMETER_MM,
            "head_or_washer_envelope_diameters_mm": list(HEAD_ENVELOPE_DIAMETERS_MM),
            "planar_edge_margin_for_head_envelope_mm": HEAD_EDGE_MARGIN_MM,
        },
        "method": {
            "grid_step_mm": zone.GRID_STEP_MM,
            "conservative_half_cell_diagonal_buffer_mm": GRID_BUFFER_MM,
            "cap_underside_support_method": "intersection of each cap planform less nine shaft holes with the monoblock outer planar face mask",
            "full_annulus_head_envelope_method": "radial annulus containment around each shaft centre, including edge margin and raster buffer",
            "nine_lobe_head_envelope_method": "each head-seat disk plus edge margin and raster buffer must fit within its concentric lobe pad",
        },
        "counts": {
            "monoblocks": len(monoblocks),
            "side_plates": len(plates),
            "interfaces": len(interface_rows),
            "reference_holes_per_cap": 9,
            "reference_centres_total": 144,
        },
        "cap_style_aggregate": cap_style_aggregate,
        "axial_thickness_sweep": thickness_rows,
        "radial_package": {
            "full_annular_cap_outer_radius_mm": CAP_OUTER_RADIUS_MM,
            "full_annular_radial_clearance_to_tread_mm": TREAD_RADIUS_MM - CAP_OUTER_RADIUS_MM,
            "maximum_nine_lobe_cap_radius_mm": max(
                math.hypot(site["x_mm"], site["z_mm"]) + max(LOBE_PAD_RADII_MM)
                for values in reference.values() for site in values
            ),
            "minimum_nine_lobe_cap_radius_mm": min(
                math.hypot(site["x_mm"], site["z_mm"]) - max(LOBE_PAD_RADII_MM)
                for values in reference.values() for site in values
            ),
            "nominal_tread_radius_mm": TREAD_RADIUS_MM,
            "nominal_side_plate_outer_radius_mm": 43.7,
        },
        "interfaces": interface_rows,
        "limitations": [
            "The full annular bridge and nine-lobe hub cap are separate geometry concepts, not selected or validated clamp plates.",
            "The cap is assumed to use a 3.2 mm clearance opening at each inherited candidate centre; no actual fastener is selected.",
            "The cap underside support fraction measures projected contact with the monoblock outer planar face. Regions between radial arms are potential bridging spans and have no stiffness or deflection validation.",
            "No cap material, thickness strength, plate bending, fastener preload, bearing pressure, local stress, fatigue or load transfer is validated.",
            "No manufacturing tolerances, flatness, surface finish, tool access, thread engagement or serviceability is evaluated.",
            "The 1.5 mm cap leaves only about 0.258 mm nominal axial package margin; real tolerances and deflection are not included.",
            "No hub bearing, axle-pin retention or structural release is authorized.",
        ],
        "authorizations": {
            "annular_cap_architecture_selected": False,
            "nine_lobe_cap_architecture_selected": False,
            "fastener_family_selected": False,
            "cap_stiffness_validated": False,
            "joint_capacity_validated": False,
            "loaded_motion_authorized": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
        "axial_thickness_sweep": thickness_rows,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "cap_style_aggregate": report["cap_style_aggregate"],
        "axial_thickness_sweep": thickness_rows,
        "radial_package": report["radial_package"],
    }, indent=2))


def zone_identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


if __name__ == "__main__":
    main()
