#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit hypothetical roller-thrust washer envelopes against Compact V2 proxy geometry.

Runs inside Blender. This is a geometry/tolerance screen only: no washer, bearing,
carrier, anti-rotation feature, material, load, or operating condition is selected.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.blend"
SOURCE_THRUST = ROOT / "simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json"
SOURCE_STACK = ROOT / "simulation/results/compact_v2_mecanum_roller_thrust_washer_stack_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.csv"

ROLLER_PREFIX = "MECANUM_ROLLER | "
PIN_PREFIX = "MECANUM_ROLLER_AXLE_PIN | "
SUPPORT_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE | "
WASHER_ID_MM = 8.10  # illustrative envelope, not a selected standard part
WASHER_OD_SCENARIOS_MM = (11.80, 12.00, 12.05)
SUPPORT_OVERLAP_MIN = 0.98
BUSHING_FACE_COVERAGE_MIN = 0.98
GAP_TOLERANCE_PER_END_MM = 0.05  # half of the previous +/-0.10 mm total-gap scenario
WASHER_THICKNESS_TOLERANCE_MM = 0.02


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pca_axis(obj: bpy.types.Object, parent: bpy.types.Object) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return local-mm centroid, principal axes (descending variance), extents and projections."""
    if obj.type != "MESH" or len(obj.data.vertices) < 12:
        raise ValueError(f"Expected mesh with enough vertices: {obj.name}")
    inverse_parent = parent.matrix_world.inverted_safe()
    points = np.asarray([
        tuple(inverse_parent @ (obj.matrix_world @ vertex.co))
        for vertex in obj.data.vertices
    ], dtype=float) * 1000.0
    centre = points.mean(axis=0)
    eigenvalues, eigenvectors = np.linalg.eigh(np.cov((points - centre).T))
    order = np.argsort(eigenvalues)[::-1]
    axes = eigenvectors[:, order].T
    projections = (points - centre) @ axes.T
    extents = np.ptp(projections, axis=0)
    return centre, axes, extents, projections


def annulus_area(outer_diameter: float, inner_diameter: float) -> float:
    if outer_diameter <= inner_diameter:
        return 0.0
    return math.pi * 0.25 * (outer_diameter**2 - inner_diameter**2)


def annulus_overlap_area(od_a: float, id_a: float, od_b: float, id_b: float) -> float:
    outer = min(od_a, od_b)
    inner = max(id_a, id_b)
    return annulus_area(outer, inner)


def parse_key(name: str, prefix: str) -> tuple[str, str, int]:
    parts = name[len(prefix):].split(" | ")
    if len(parts) < 3:
        raise ValueError(f"Unexpected object name: {name}")
    return parts[0], parts[1], int(parts[2])


def audit_scene() -> dict[str, Any]:
    scene_sha_before = sha256(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    rollers: dict[tuple[str, str, int], bpy.types.Object] = {}
    pins: dict[tuple[str, str, int], bpy.types.Object] = {}
    supports: dict[tuple[str, str, int], dict[str, bpy.types.Object]] = defaultdict(dict)

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if obj.name.startswith(ROLLER_PREFIX):
            rollers[parse_key(obj.name, ROLLER_PREFIX)] = obj
        elif obj.name.startswith(PIN_PREFIX):
            pins[parse_key(obj.name, PIN_PREFIX)] = obj
        elif obj.name.startswith(SUPPORT_PREFIX):
            parts = obj.name[len(SUPPORT_PREFIX):].split(" | ")
            if len(parts) != 4 or parts[3] not in {"NEG", "POS"}:
                raise ValueError(f"Unexpected support name: {obj.name}")
            key = (parts[0], parts[1], int(parts[2]))
            supports[key][parts[3]] = obj

    expected = set(rollers)
    if len(rollers) != 72 or len(pins) != 72 or len(supports) != 72:
        raise ValueError(f"Inventory mismatch: rollers={len(rollers)}, pins={len(pins)}, support pairs={len(supports)}")
    if set(pins) != expected or set(supports) != expected or any(set(v) != {"NEG", "POS"} for v in supports.values()):
        raise ValueError("Roller, pin, and support keys do not reconcile")

    thrust_source = json.loads(SOURCE_THRUST.read_text(encoding="utf-8"))
    stack_source = json.loads(SOURCE_STACK.read_text(encoding="utf-8"))
    sleeve = thrust_source["baseline_geometry"]
    sleeve_id_min, sleeve_id_max = map(float, sleeve["sleeve_id_min_max_mm"])
    sleeve_od_min, sleeve_od_max = map(float, sleeve["sleeve_od_min_max_mm"])
    candidate_thicknesses = [float(x) for x in stack_source["scenarios_passing_illustrative_clearance_screen_mm"]]
    if candidate_thicknesses != [0.1, 0.125]:
        raise ValueError(f"Unexpected prior stack-screen candidates: {candidate_thicknesses}")

    # The current support-envelope mesh carries an explicit nominal through-bore property.
    rows: list[dict[str, Any]] = []
    site_geometry: dict[tuple[str, str, int, str], dict[str, Any]] = {}
    pin_axis_min_dot = 1.0
    support_axis_min_dot = 1.0
    max_pin_centerline_offset = 0.0
    max_support_centerline_offset = 0.0
    max_gap_deviation = 0.0
    max_support_thickness_error = 0.0

    for key in sorted(expected):
        roller = rollers[key]
        pin = pins[key]
        parent = roller.parent
        if parent is None or pin.parent is not parent:
            raise ValueError(f"Roller and pin must share a wheel root: {key}")
        roller_centre, roller_axes, roller_extents, _ = pca_axis(roller, parent)
        pin_centre, pin_axes, pin_extents, _ = pca_axis(pin, parent)
        roller_axis = roller_axes[0]
        pin_axis = pin_axes[0]
        pin_dot = abs(float(np.dot(roller_axis, pin_axis)))
        pin_delta = pin_centre - roller_centre
        pin_offset = float(np.linalg.norm(pin_delta - np.dot(pin_delta, roller_axis) * roller_axis))
        roller_half_span = float(roller_extents[0]) / 2.0
        pin_diameter = float(pin.get("pin_diameter_mm"))
        pin_axis_min_dot = min(pin_axis_min_dot, pin_dot)
        max_pin_centerline_offset = max(max_pin_centerline_offset, pin_offset)

        for side in ("NEG", "POS"):
            support = supports[key][side]
            if support.parent is not parent:
                raise ValueError(f"Support and roller must share wheel root: {key}/{side}")
            support_centre, support_axes, support_extents, _ = pca_axis(support, parent)
            support_axis = support_axes[-1]  # minimum-variance axis is the axial normal of the annular cup proxy
            support_dot = abs(float(np.dot(roller_axis, support_axis)))
            support_delta = support_centre - roller_centre
            signed_station = float(np.dot(support_delta, roller_axis))
            # PCA axis direction is sign-ambiguous; classify each support by its
            # measured station rather than assuming NEG/POS labels match it.
            sign = 1.0 if signed_station >= 0.0 else -1.0
            centreline_offset = float(np.linalg.norm(support_delta - signed_station * roller_axis))
            nominal_station = abs(float(support.get("support_station_absolute_mm")))
            station_error = abs(abs(signed_station) - nominal_station)
            thickness = float(support_extents[-1])
            thickness_error = abs(thickness - float(support.get("axial_width_mm")))
            support_od = float(support.get("outer_diameter_mm"))
            support_bore = float(support.get("bore_diameter_mm"))
            roller_end_station = sign * roller_half_span
            support_inner_face_station = signed_station - sign * thickness / 2.0
            gap = sign * (support_inner_face_station - roller_end_station)
            support_axis_min_dot = min(support_axis_min_dot, support_dot)
            max_support_centerline_offset = max(max_support_centerline_offset, centreline_offset)
            max_gap_deviation = max(max_gap_deviation, abs(gap - float(support.get("inner_face_clearance_to_roller_end_mm"))))
            max_support_thickness_error = max(max_support_thickness_error, thickness_error)

            site_key = (key[0], key[1], key[2], side)
            site_geometry[site_key] = {
                "root": parent.name,
                "center_mm": (roller_centre + roller_axis * support_inner_face_station).tolist(),
                "axis_local": roller_axis.tolist(),
                "support_centerline_offset_mm": centreline_offset,
                "gap_mm": gap,
                "support_od_mm": support_od,
                "support_id_mm": support_bore,
                "pin_diameter_mm": pin_diameter,
            }
            base_row = {
                "robot_end": key[0],
                "wheel_position": key[1],
                "roller_index": key[2],
                "support_side": side,
                "roller_name": roller.name,
                "pin_name": pin.name,
                "support_name": support.name,
                "wheel_root": parent.name,
                "pin_axis_alignment_abs_dot": pin_dot,
                "support_axis_alignment_abs_dot": support_dot,
                "pin_centerline_offset_mm": pin_offset,
                "support_centerline_offset_mm": centreline_offset,
                "support_station_error_mm": station_error,
                "support_axial_thickness_mm": thickness,
                "support_thickness_error_mm": thickness_error,
                "measured_nominal_gap_mm": gap,
                "nominal_gap_error_vs_source_mm": abs(gap - float(support.get("inner_face_clearance_to_roller_end_mm"))),
            }
            if pin_offset > 0.001 or centreline_offset > 0.001 or station_error > 0.001 or thickness_error > 0.001:
                raise ValueError(f"Proxy geometry no longer matches audited station/axis: {site_key}: {base_row}")
            if support_dot < 0.999 or pin_dot < 0.999 or gap <= 0.0:
                raise ValueError(f"Invalid support/pin alignment or non-positive gap: {site_key}: {base_row}")

            bushing_face_area = annulus_area(sleeve_od_min, sleeve_id_max)
            support_face_area = annulus_area(support_od, support_bore)
            for washer_od in WASHER_OD_SCENARIOS_MM:
                washer_area = annulus_area(washer_od, WASHER_ID_MM)
                support_overlap = annulus_overlap_area(washer_od, WASHER_ID_MM, support_od, support_bore)
                bushing_overlap = annulus_overlap_area(washer_od, WASHER_ID_MM, sleeve_od_min, sleeve_id_max)
                supported_fraction = support_overlap / washer_area if washer_area else 0.0
                support_face_coverage = support_overlap / support_face_area if support_face_area else 0.0
                bushing_face_coverage = bushing_overlap / bushing_face_area if bushing_face_area else 0.0
                pin_radial_clearance = 0.5 * (WASHER_ID_MM - pin_diameter)
                support_outer_overhang = max(0.0, 0.5 * (washer_od - support_od))
                bushing_outer_mismatch = max(0.0, 0.5 * (sleeve_od_min - washer_od))
                for washer_thickness in candidate_thicknesses:
                    worst_residual = gap - GAP_TOLERANCE_PER_END_MM - (washer_thickness + WASHER_THICKNESS_TOLERANCE_MM)
                    nominal_residual = gap - washer_thickness
                    envelope_pass = (
                        supported_fraction >= SUPPORT_OVERLAP_MIN
                        and bushing_face_coverage >= BUSHING_FACE_COVERAGE_MIN
                        and pin_radial_clearance > 0.0
                        and worst_residual > 0.0
                    )
                    rows.append({
                        **base_row,
                        "washer_id_scenario_mm": WASHER_ID_MM,
                        "washer_od_scenario_mm": washer_od,
                        "washer_thickness_scenario_mm": washer_thickness,
                        "washer_nominal_annular_area_mm2": washer_area,
                        "support_nominal_annular_face_area_mm2": support_face_area,
                        "support_overlap_area_mm2": support_overlap,
                        "washer_supported_area_fraction": supported_fraction,
                        "support_face_coverage_fraction": support_face_coverage,
                        "bushing_minimum_end_face_area_mm2": bushing_face_area,
                        "washer_to_bushing_overlap_area_mm2": bushing_overlap,
                        "bushing_end_face_coverage_fraction": bushing_face_coverage,
                        "pin_radial_clearance_mm": pin_radial_clearance,
                        "washer_outer_overhang_beyond_support_mm": support_outer_overhang,
                        "bushing_outer_edge_uncovered_mm": bushing_outer_mismatch,
                        "nominal_residual_gap_per_end_mm": nominal_residual,
                        "worst_case_residual_gap_per_end_mm": worst_residual,
                        "geometry_only_envelope_screen_pass": envelope_pass,
                        "screen_is_not_a_hardware_selection": True,
                    })

    # Conservative circumscribed-radius separation check for all 18 washer sites in each wheel root.
    by_root: dict[str, list[tuple[tuple[str, str, int, str], np.ndarray]]] = defaultdict(list)
    for site_key, geometry in site_geometry.items():
        by_root[geometry["root"]].append((site_key, np.asarray(geometry["center_mm"], dtype=float)))
    neighbour_clearance: dict[str, float] = {}
    widest_od = max(WASHER_OD_SCENARIOS_MM)
    thickest = max(candidate_thicknesses)
    washer_sphere_diameter = 2.0 * math.sqrt((widest_od / 2.0) ** 2 + (thickest / 2.0) ** 2)
    for root, entries in by_root.items():
        minimum = float("inf")
        for index, (_key_a, point_a) in enumerate(entries):
            for _key_b, point_b in entries[index + 1:]:
                minimum = min(minimum, float(np.linalg.norm(point_b - point_a)))
        neighbour_clearance[root] = minimum - washer_sphere_diameter

    passing = [row for row in rows if row["geometry_only_envelope_screen_pass"]]
    pass_counts: dict[str, int] = defaultdict(int)
    for row in passing:
        pass_counts[f"OD{row['washer_od_scenario_mm']:.2f}_T{row['washer_thickness_scenario_mm']:.3f}"] += 1
    scene_sha_after = sha256(SCENE)
    return {
        "audit": "compact_v2_mecanum_thrust_washer_support_face_envelope_v1",
        "date": "2026-12-31",
        "status": "WASHER_ENVELOPE_ONLY_ANTI_ROTATION_AND_RETENTION_OPEN",
        "source_files": {
            "scene": str(SCENE.relative_to(ROOT)),
            "scene_sha256_before": scene_sha_before,
            "scene_sha256_after": scene_sha_after,
            "scene_unchanged": scene_sha_before == scene_sha_after,
            "pin_thrust_source": {
                "path": str(SOURCE_THRUST.relative_to(ROOT)),
                "sha256": sha256(SOURCE_THRUST),
            },
            "prior_washer_stack_screen": {
                "path": str(SOURCE_STACK.relative_to(ROOT)),
                "sha256": sha256(SOURCE_STACK),
            },
        },
        "inventory": {
            "wheel_assemblies": len(by_root),
            "rollers": len(rollers),
            "stationary_pins": len(pins),
            "support_end_sites": len(site_geometry),
            "scenario_rows": len(rows),
        },
        "measured_proxy_geometry": {
            "pin_axis_minimum_abs_dot_to_roller": pin_axis_min_dot,
            "support_face_normal_minimum_abs_dot_to_roller": support_axis_min_dot,
            "maximum_pin_centerline_offset_mm": max_pin_centerline_offset,
            "maximum_support_centerline_offset_mm": max_support_centerline_offset,
            "maximum_gap_deviation_vs_source_mm": max_gap_deviation,
            "maximum_support_thickness_error_mm": max_support_thickness_error,
            "gap_min_mm": min(item["gap_mm"] for item in site_geometry.values()),
            "gap_max_mm": max(item["gap_mm"] for item in site_geometry.values()),
        },
        "scenario_assumptions": {
            "washer_id_mm": WASHER_ID_MM,
            "washer_od_scenarios_mm": list(WASHER_OD_SCENARIOS_MM),
            "washer_thickness_scenarios_mm": candidate_thicknesses,
            "washer_id_is_a_synthetic_envelope_not_a_catalog_selection": True,
            "washer_od_and_thickness_are_synthetic_envelopes_not_catalog_selections": True,
            "gap_tolerance_per_end_mm": GAP_TOLERANCE_PER_END_MM,
            "washer_thickness_tolerance_mm": WASHER_THICKNESS_TOLERANCE_MM,
            "tolerance_values_are_inherited_exploratory_scenarios_not_controlled_drawings": True,
            "support_overlap_minimum_fraction": SUPPORT_OVERLAP_MIN,
            "bushing_face_coverage_minimum_fraction": BUSHING_FACE_COVERAGE_MIN,
            "support_face_model": "ideal_annular_face_from_proxy_OD_and_bore_properties",
            "bushing_face_model": "minimum_catalog_OD_and_maximum_catalog_ID_annulus",
        },
        "screen_summary": {
            "passing_rows": len(passing),
            "candidate_site_scenario_counts": dict(sorted(pass_counts.items())),
            "all_support_sites_have_positive_nominal_gap": all(item["gap_mm"] > 0.0 for item in site_geometry.values()),
            "minimum_neighbor_sphere_clearance_mm_by_wheel_root": dict(sorted(neighbour_clearance.items())),
            "minimum_neighbor_sphere_clearance_mm": min(neighbour_clearance.values()),
            "neighbor_check_is_conservative_circumscribed_sphere_bound": True,
        },
        "decision": {
            "selected_washer": None,
            "selected_carrier": None,
            "anti_rotation_feature_defined": False,
            "bushing_retention_defined": False,
            "conclusion": "OD 12.05 mm and the two thin stack-screen scenarios may be retained as geometry envelopes for further study only; face overlap and nominal gap do not establish a captured stationary thrust washer.",
            "next_required_evidence": [
                "positive anti-rotation capture feature integrated into a controlled support carrier",
                "actual washer manufacturer drawing, thickness tolerance, flatness and material",
                "defined rotating bushing face and bushing-to-roller retention in both directions",
                "measured/approved axial thrust and relative sliding speed",
                "lubrication, wear, temperature and inspection/replacement method",
                "full service-tool access, installation sequence and physical fit validation",
            ],
        },
        "limitations": [
            "All Blender parts are study proxies, not physical or manufacturing geometry.",
            "The washer is an ideal annular envelope; no tabs, slots, carrier pocket, anti-rotation or fastener is modeled.",
            "Face areas are ideal annulus-overlap calculations, not contact-pressure or load-capacity checks.",
            "The tolerance stack is inherited from explicitly illustrative scenarios, not controlled tolerance drawings.",
            "No bushing retention, axial thrust load, speed, lubrication, PV, wear, heat, fatigue, FEA or physical test is evaluated.",
            "Stationary pin retention and rotating roller thrust retention are separate functions.",
            "ROB-02 and MOB-01 remain BLOCKED; no manufacturing or loaded-operation release is authorized.",
        ],
        "rows": rows,
    }


def main() -> None:
    report = audit_scene()
    csv_rows = report.pop("rows")
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = list(csv_rows[0])
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(csv_rows)
    print(json.dumps({
        "status": report["status"],
        "inventory": report["inventory"],
        "measured_proxy_geometry": report["measured_proxy_geometry"],
        "screen_summary": report["screen_summary"],
        "json": str(OUT_JSON.relative_to(ROOT)),
        "csv": str(OUT_CSV.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
