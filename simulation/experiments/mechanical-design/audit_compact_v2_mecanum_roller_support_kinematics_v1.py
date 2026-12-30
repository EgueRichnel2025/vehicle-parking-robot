#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read-only kinematic topology and support-architecture screen for Compact V2 rollers.

Run with Blender:
  blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_roller_support_kinematics_v1.py
This script never saves or modifies the source .blend scene.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
PHASE = ROOT / "simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.json"
LOAD_PATH = ROOT / "simulation/results/compact_v2_mecanum_physical_load_path_v1.json"
BEARING = ROOT / "simulation/results/compact_v2_mecanum_inboard_bearing_catalog_compatibility_v1.json"
BUSHING = ROOT / "simulation/results/compact_v2_mecanum_c93200_plain_bushing_candidate_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.csv"

MM_PER_M = 1000.0
PSI_TO_MPA = 0.006894757293168
FT_MIN_TO_M_S = 0.00508
INCHES_PER_MM = 1.0 / 25.4


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def finite(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def vector_list(value: np.ndarray, digits: int = 9) -> list[float]:
    return [round(float(x), digits) for x in value]


def pca_axis(obj, parent) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return centre, principal axes (descending variance), and extents in parent-local mm."""
    if obj.type != "MESH" or len(obj.data.vertices) < 12:
        raise ValueError(f"Expected a mesh with enough vertices: {obj.name}")
    inv_parent = parent.matrix_world.inverted_safe()
    vertices = np.asarray([
        tuple(inv_parent @ (obj.matrix_world @ vertex.co))
        for vertex in obj.data.vertices
    ], dtype=float) * MM_PER_M
    centre = vertices.mean(axis=0)
    covariance = np.cov((vertices - centre).T)
    eigenvalues, eigenvectors = np.linalg.eigh(covariance)
    order = np.argsort(eigenvalues)[::-1]
    axes = eigenvectors[:, order].T
    extents = np.asarray([
        np.ptp((vertices - centre) @ axes[index])
        for index in range(3)
    ], dtype=float)
    return centre, axes, extents


def axis_alignment(a: np.ndarray, b: np.ndarray) -> float:
    return abs(float(np.dot(a / np.linalg.norm(a), b / np.linalg.norm(b))))


def roller_key(name: str) -> tuple[str, str, int]:
    parts = name.split(" | ")
    return parts[1], parts[2], int(parts[3])


def audit_scene() -> tuple[dict, list[dict]]:
    source_sha_before = sha256(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    bpy.context.view_layer.update()

    rollers = {
        roller_key(obj.name): obj for obj in bpy.data.objects
        if obj.name.startswith("MECANUM_ROLLER | ")
    }
    pins = {
        roller_key(obj.name): obj for obj in bpy.data.objects
        if obj.name.startswith("MECANUM_ROLLER_AXLE_PIN | ")
    }
    cartridges: dict[tuple[str, str, int], dict[str, object]] = {}
    for obj in bpy.data.objects:
        if not obj.name.startswith("MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE | "):
            continue
        parts = obj.name.split(" | ")
        key = (parts[1], parts[2], int(parts[3]))
        cartridges.setdefault(key, {})[parts[4]] = obj

    expected_keys = set(rollers)
    if len(rollers) != 72 or len(pins) != 72 or len(cartridges) != 72:
        raise ValueError(
            f"Unexpected inventory: rollers={len(rollers)}, pins={len(pins)}, cartridge pairs={len(cartridges)}"
        )
    if set(pins) != expected_keys or set(cartridges) != expected_keys:
        raise ValueError("Roller / pin / cartridge keys do not reconcile")
    if any(set(pair) != {"NEG", "POS"} for pair in cartridges.values()):
        raise ValueError("Every roller must have exactly one NEG and POS support envelope")

    rows: list[dict] = []
    max_pin_axis_error = 0.0
    min_pin_axis_dot = 1.0
    max_pin_centerline_offset = 0.0
    max_support_station_error = 0.0
    max_support_axis_error = 0.0
    min_support_axis_dot = 1.0
    max_support_centerline_offset = 0.0
    parent_mismatch_count = 0
    joint_constraint_count = 0
    scene_sha = sha256(SCENE)

    for key in sorted(expected_keys):
        roller = rollers[key]
        pin = pins[key]
        parent = roller.parent
        if parent is None or pin.parent is not parent:
            parent_mismatch_count += 1
            raise ValueError(f"Roller and pin do not share the same root: {key}")
        roller_center, roller_axes, roller_extents = pca_axis(roller, parent)
        pin_center, pin_axes, pin_extents = pca_axis(pin, parent)
        roller_axis = roller_axes[0]
        pin_axis = pin_axes[0]
        pin_dot = axis_alignment(roller_axis, pin_axis)
        pin_delta = pin_center - roller_center
        pin_offset = float(np.linalg.norm(pin_delta - np.dot(pin_delta, roller_axis) * roller_axis))
        pin_axis_error = 1.0 - pin_dot
        max_pin_axis_error = max(max_pin_axis_error, pin_axis_error)
        min_pin_axis_dot = min(min_pin_axis_dot, pin_dot)
        max_pin_centerline_offset = max(max_pin_centerline_offset, pin_offset)

        pin_props = {name: pin.get(name) for name in (
            "pin_diameter_mm", "pin_length_mm", "bearing_support_span_mm",
            "axial_retention_defined", "bearing_design_approved"
        )}
        roller_props = {name: roller.get(name) for name in (
            "roller_axis_length_mm", "through_bore_diameter_mm",
            "barrel_radius_centre_mm", "barrel_radius_end_mm",
            "roller_angle_deg", "roller_hand"
        )}

        support_details = {}
        support_offsets = []
        for side in ("NEG", "POS"):
            support = cartridges[key][side]
            if support.parent is not parent:
                parent_mismatch_count += 1
                raise ValueError(f"Support envelope does not share roller root: {key}/{side}")
            support_center, support_axes, support_extents = pca_axis(support, parent)
            support_axis = support_axes[-1]  # minimum-variance axis of an annular washer/cup
            support_dot = axis_alignment(roller_axis, support_axis)
            support_delta = support_center - roller_center
            signed_station = float(np.dot(support_delta, roller_axis))
            centerline_offset = float(np.linalg.norm(
                support_delta - signed_station * roller_axis
            ))
            station = abs(signed_station)
            station_error = abs(station - float(support.get("support_station_absolute_mm")))
            support_axis_error = 1.0 - support_dot
            support_offsets.append(signed_station)
            support_details[side] = {
                "signed_station_mm": signed_station,
                "station_error_mm": station_error,
                "axis_dot_abs": support_dot,
                "axis_misalignment_error": support_axis_error,
                "centerline_offset_mm": centerline_offset,
                "axial_thickness_mm": float(support_extents[-1]),
                "outer_diameter_estimate_mm": float(max(support_extents[0], support_extents[1])),
                "bearing_selected": bool(support.get("bearing_selected", False)),
            }
            max_support_station_error = max(max_support_station_error, station_error)
            max_support_axis_error = max(max_support_axis_error, support_axis_error)
            min_support_axis_dot = min(min_support_axis_dot, support_dot)
            max_support_centerline_offset = max(max_support_centerline_offset, centerline_offset)
            joint_constraint_count += len(support.constraints)

        if roller.parent_type != "OBJECT":
            raise ValueError(f"Unexpected roller parent type: {roller.name}")
        joint_constraint_count += len(roller.constraints) + len(pin.constraints)
        rows.append({
            "robot_end": key[0],
            "wheel_position": key[1],
            "roller_index": key[2],
            "roller_name": roller.name,
            "pin_name": pin.name,
            "root_name": parent.name,
            "roller_length_pca_mm": float(roller_extents[0]),
            "roller_axis_parent_local": vector_list(roller_axis),
            "pin_length_pca_mm": float(pin_extents[0]),
            "pin_axis_dot_abs": pin_dot,
            "pin_centerline_offset_mm": pin_offset,
            "roller_pin_center_offset_xyz_mm": vector_list(pin_delta, 6),
            "support_neg_signed_station_mm": support_details["NEG"]["signed_station_mm"],
            "support_pos_signed_station_mm": support_details["POS"]["signed_station_mm"],
            "support_neg_axis_dot_abs": support_details["NEG"]["axis_dot_abs"],
            "support_pos_axis_dot_abs": support_details["POS"]["axis_dot_abs"],
            "support_neg_centerline_offset_mm": support_details["NEG"]["centerline_offset_mm"],
            "support_pos_centerline_offset_mm": support_details["POS"]["centerline_offset_mm"],
            "support_neg_thickness_mm": support_details["NEG"]["axial_thickness_mm"],
            "support_pos_thickness_mm": support_details["POS"]["axial_thickness_mm"],
            "roller_hand": roller.get("roller_hand"),
            "pin_axial_retention_defined": bool(pin.get("axial_retention_defined", False)),
            "mechanical_constraints_present": bool(
                roller.constraints or pin.constraints
                or cartridges[key]["NEG"].constraints or cartridges[key]["POS"].constraints
            ),
        })

    scene_sha_after = sha256(SCENE)
    representative_roller = rollers[sorted(expected_keys)[0]]
    scene_audit = {
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256": scene_sha,
        "source_scene_sha256_before": source_sha_before,
        "source_scene_sha256_after": scene_sha_after,
        "source_scene_unchanged": source_sha_before == scene_sha_after == scene_sha,
        "representative_roller_end_radius_mm": float(representative_roller.get("barrel_radius_end_mm")),
        "roller_count": len(rollers),
        "pin_count": len(pins),
        "support_envelope_count": sum(len(pair) for pair in cartridges.values()),
        "roller_pin_axis_minimum_absolute_dot": min_pin_axis_dot,
        "roller_pin_axis_maximum_misalignment_error": max_pin_axis_error,
        "roller_pin_maximum_centerline_offset_mm": max_pin_centerline_offset,
        "support_axis_minimum_absolute_dot": min_support_axis_dot,
        "support_axis_maximum_misalignment_error": max_support_axis_error,
        "support_maximum_centerline_offset_mm": max_support_centerline_offset,
        "support_maximum_station_error_mm": max_support_station_error,
        "parent_mismatch_count": parent_mismatch_count,
        "mechanical_constraint_count": joint_constraint_count,
        "all_relevant_meshes_are_study_proxies": all(
            bool(rollers[key].get("physical_component", True)) is False
            and bool(pins[key].get("physical_component", True)) is False
            and all(bool(support.get("physical_component", True)) is False
                    for support in cartridges[key].values())
            for key in expected_keys
        ),
        "pin_axial_retention_defined_count": sum(
            bool(pins[key].get("axial_retention_defined", False))
            for key in expected_keys
        ),
        "bearing_selected_count": sum(
            bool(support.get("bearing_selected", False))
            for pair in cartridges.values() for support in pair.values()
        ),
    }
    return scene_audit, rows


def audit_sources_and_architectures(scene_audit: dict) -> dict:
    phase = read_json(PHASE)
    load_path = read_json(LOAD_PATH)
    bearing_report = read_json(BEARING)
    bushing_report = read_json(BUSHING)

    scene_sha = scene_audit["source_scene_sha256"]
    phase_sha = phase["source_revisions"]["source_scene_sha256"]
    physical_before = load_path["source_scene_sha256_before"]
    physical_after = load_path["source_scene_sha256_after"]
    bearing_sha = bearing_report["source_reports"]["source_scene_sha256"]
    bushing_sha = bushing_report["source_reports"]["scene_sha256"]
    if len({scene_sha, phase_sha, physical_before, physical_after, bearing_sha, bushing_sha}) != 1:
        raise ValueError("Source reports do not refer to the same Blender scene revision")
    if load_path["source_scene_unchanged"] is not True:
        raise ValueError("Physical-load-path audit reports a modified source scene")

    front = finite("front wheel reaction", phase["load_basis"]["front_mecanum_wheel_normal_load_n"])
    rear = finite("rear wheel reaction", phase["load_basis"]["rear_mecanum_wheel_normal_load_n"])
    if not math.isclose(front, load_path["wheel_normal_load_basis"]["front_mecanum_wheel_normal_load_n"], abs_tol=1e-6):
        raise ValueError("Front wheel load does not match physical load-path report")
    if not math.isclose(rear, load_path["wheel_normal_load_basis"]["rear_mecanum_wheel_normal_load_n"], abs_tol=1e-6):
        raise ValueError("Rear wheel load does not match physical load-path report")

    contact = phase["contact_screen"]
    total = int(contact["scenario_count"])
    one = int(contact["single_active_roller_cases"])
    two = int(contact["two_active_roller_cases"])
    if total != one + two or total != 324 or int(contact["wheel_roller_count"]) != 9:
        raise ValueError("Phase-aware contact scenario totals do not reconcile")
    if contact["all_equilibrium_screens_pass"] is not True:
        raise ValueError("Phase-aware source has failed equilibrium cases")

    g = load_path["roller_pin_and_support_geometry"]
    roller_length = float(g["roller_axis_length_mm"])
    roller_half = roller_length / 2.0
    current_span = float(g["bearing_support_span_mm"])
    current_pin_d = float(g["pin_diameter_mm"])
    current_support_half = current_span / 2.0
    support_gap = float(g["roller_end_to_cartridge_inner_face_gap_mm"])
    support_station = float(g["bearing_support_station_from_roller_midplane_mm"])
    tread_end_radius = float(scene_audit["representative_roller_end_radius_mm"])
    if tread_end_radius <= 0:
        raise ValueError("Could not retrieve representative roller end radius")

    # Catalogue values are from manufacturer-linked reports merged in PRs #27 and #28.
    bronze = bushing_report["candidate"]
    hk = next(
        item for item in bearing_report["bearing_candidates"]
        if item["designation"] == "INA HK0810"
    )
    load_factor_rows = []
    bronze_area_mm2 = float(bronze["id_min_mm"]) * float(bronze["length_min_mm"])
    bronze_pmax_mpa = float(bronze["maximum_pressure_psi"]) * PSI_TO_MPA
    hk_c0 = float(hk["static_load_C0_N"])
    for case_name, wheel_load in (("front_provisional", front), ("rear_provisional", rear)):
        for factor in (1.0, 1.5, 2.0):
            per_support = wheel_load * factor / 2.0
            pressure = per_support / bronze_area_mm2
            pressure_psi = pressure / PSI_TO_MPA
            pv_velocity_ft_min = float(bronze["maximum_pv_psi_ft_min"]) / pressure_psi
            max_velocity_ft_min = min(float(bronze["maximum_velocity_ft_min"]), pv_velocity_ft_min)
            rpm_bound = max_velocity_ft_min / (
                0.262 * (current_pin_d * INCHES_PER_MM)
            )
            load_factor_rows.append({
                "load_case": case_name,
                "dynamic_factor": factor,
                "reaction_per_support_n": per_support,
                "c93200_pressure_mpa_conservative": pressure,
                "c93200_catalog_Pmax_mpa": bronze_pmax_mpa,
                "c93200_catalog_Pmax_pass": pressure <= bronze_pmax_mpa,
                "c93200_PV_limited_surface_speed_ft_min": pv_velocity_ft_min,
                "c93200_conditional_journal_speed_rpm": rpm_bound,
                "hk0810_S0_C0_over_P0": hk_c0 / per_support,
                "hk0810_S0_ge_3_pass": hk_c0 / per_support >= 3.0,
            })

    # Internal fixed-axle variants: each bearing supports half the roller load.
    # The pin is anchored at the existing ±14.2466 mm support stations. Loads are
    # represented by two uniform bearing-band resultants near roller ends.
    internal_variants = []
    for name, width, kind in (
        ("fixed_axle_internal_C93200_sleeves", float(bronze["length_max_mm"]), "plain_sleeve"),
        ("fixed_axle_internal_INA_HK0810", float(hk["width_mm"]), "drawn_cup_needle"),
    ):
        half_band_centre = roller_half - width / 2.0
        pin_moment_per_front_load = 0.5 * (current_support_half - half_band_centre)
        rows = []
        for factor in (1.0, 1.5, 2.0):
            load = front * factor
            moment = load * pin_moment_per_front_load
            stress = 32.0 * moment / (math.pi * current_pin_d ** 3)
            rows.append({
                "dynamic_factor": factor,
                "front_pin_load_n": load,
                "maximum_symmetric_four_point_beam_moment_nmm": moment,
                "maximum_bending_stress_mpa_idealized": stress,
            })
        inner_bearing_station = roller_half - width / 2.0
        internal_variants.append({
            "id": name,
            "bearing_type": kind,
            "bearing_count_total": 144,
            "bearing_width_mm": width,
            "roller_length_mm": roller_length,
            "nominal_central_barrel_length_remaining_mm": roller_length - 2.0 * width,
            "minimum_central_barrel_length_remaining_mm": roller_length - 2.0 * width,
            "internal_bearing_station_from_roller_midplane_mm": inner_bearing_station,
            "internal_bearing_pair_center_span_mm": 2.0 * inner_bearing_station,
            "support_station_from_roller_midplane_mm": support_station,
            "support_span_mm": current_span,
            "pin_support_span_mm": current_span,
            "stationary_pin_length_current_mm": float(g["pin_length_mm"]),
            "pin_diameter_mm": current_pin_d,
            "internal_cup_shell_radial_wall_min_mm": tread_end_radius - (
                (float(bronze["od_max_mm"]) if kind == "plain_sleeve" else float(hk["outer_diameter_mm"])) / 2.0
            ),
            "counterbore_or_cup_seat_defined_in_current_CAD": False,
            "shaft_fit_or_raceway_defined": False,
            "axial_thrust_solution_defined": False,
            "pin_bending_sensitivity": rows,
            "pin_bending_model": (
                "simply supported pin at the current outer support stations ±14.2466 mm; "
                "each internal bearing transfers half the roller load as a uniform band load "
                "across its own axial width at the roller end"
            ),
            "kinematics": {
                "pin_to_carrier": "FIXED",
                "roller_to_pin": "REVOLUTE",
                "relative_rotation_interface": "internal bearing pair installed in roller end bores",
                "torsional_pin_to_roller_coupling_required": False,
                "stationary_pin_carrier_retention_required": True,
            },
        })

    # External fixed bushings: bushing width determines support-centre shift.
    external_width = float(bronze["length_max_mm"])
    external_station = roller_half + support_gap + external_width / 2.0
    external_span = 2.0 * external_station
    external_pin_length = external_span + 2.0
    max_axial = float(
        bearing_report["current_support_envelope"]["available_axial_length_from_roller_inner_face_to_sideplate_inner_face_mm"]
    )
    external_clearance = max_axial - external_width
    front_point_rows = []
    for factor in (1.0, 1.5, 2.0):
        load = front * factor
        uniform_moment = load * (2.0 * external_span - roller_length) / 8.0
        point_moment = load * external_span / 4.0
        front_point_rows.append({
            "dynamic_factor": factor,
            "uniform_load_bending_stress_mpa_idealized": 32.0 * uniform_moment / (math.pi * current_pin_d ** 3),
            "central_point_load_bound_stress_mpa_idealized": 32.0 * point_moment / (math.pi * current_pin_d ** 3),
        })

    # Exact axial width left between two internal end bearings.
    internal_shell = {
        "roller_length_mm": roller_length,
        "C93200_bushing_nominal_length_mm": float(bronze["length_nominal_mm"]),
        "C93200_bushing_max_length_mm": external_width,
        "C93200_central_barrel_length_nominal_mm": roller_length - 2.0 * float(bronze["length_nominal_mm"]),
        "C93200_central_barrel_length_minimum_mm": roller_length - 2.0 * external_width,
        "HK0810_bearing_width_mm": float(hk["width_mm"]),
        "HK0810_central_barrel_length_remaining_mm": roller_length - 2.0 * float(hk["width_mm"]),
        "roller_end_outer_radius_mm": tread_end_radius,
        "C93200_seat_wall_at_max_OD_mm": tread_end_radius - float(bronze["od_max_mm"]) / 2.0,
        "HK0810_seat_wall_at_OD_mm": tread_end_radius - float(hk["outer_diameter_mm"]) / 2.0,
        "seat_geometry_or_material_qualified": False,
    }

    variants = [
        {
            "id": internal_variants[0]["id"],
            "description": "Stationary pin anchored at both wheel-side supports; two C93200 plain sleeves are retained in counterbores at the two roller ends, so the roller turns around the fixed pin.",
            "load_path": "floor -> roller shell -> internal bronze sleeves -> stationary pin -> fixed flange seats/retention -> spider/hub",
            **internal_variants[0],
            "pin_to_bushing_bore_diametral_clearance_range_mm": [
                float(bushing_report["dimensional_fit_screen"]["resulting_diametral_clearance_min_mm"]),
                float(bushing_report["dimensional_fit_screen"]["resulting_diametral_clearance_max_mm"]),
            ],
            "shaft_fit_selected": False,
            "pressure_and_PV": [row for row in load_factor_rows if row["load_case"] == "front_provisional"],
        },
        {
            "id": internal_variants[1]["id"],
            "description": "Stationary pin anchored at both wheel-side supports; two HK0810 drawn cups are installed in rigid internal roller-end seats and the roller turns around the pin raceway.",
            "load_path": "floor -> roller shell -> HK0810 cups/needles -> stationary hardened pin raceway -> fixed flange seats/retention -> spider/hub",
            **internal_variants[1],
            "pin_diameter_shortfall_vs_HK0810_Fw_mm": float(hk["bore_or_Fw_mm"]) - current_pin_d,
            "HK0810_catalog": {
                "Fw_mm": float(hk["bore_or_Fw_mm"]),
                "OD_mm": float(hk["outer_diameter_mm"]),
                "width_mm": float(hk["width_mm"]),
                "Cr_N": float(hk["dynamic_load_C_N"]),
                "C0r_N": hk_c0,
                "Pu_N": float(hk["fatigue_limit_Pu_N"]),
                "grease_limiting_speed_rpm": float(hk["limiting_speed_rpm"]),
                "as_supplied_lubricant": hk["lubricant_as_supplied"],
                "as_supplied_sealing": hk["sealing_as_supplied"],
                "manufacturer_guidance_url": hk["design_guidance_url"],
            },
            "HK0810_static_sensitivities": [
                {
                    "dynamic_factor": row["dynamic_factor"],
                    "reaction_per_support_n": row["reaction_per_support_n"],
                    "S0": row["hk0810_S0_C0_over_P0"],
                    "S0_ge_3": row["hk0810_S0_ge_3_pass"],
                    "Pu_N": float(hk["fatigue_limit_Pu_N"]),
                }
                for row in load_factor_rows if row["load_case"] == "front_provisional"
            ],
        },
        {
            "id": "rotating_pin_roller_external_C93200_sleeves",
            "description": "The roller and pin are positively coupled and rotate as one assembly; two C93200 sleeves are fixed in the inboard carrier roots outside the roller.",
            "load_path": "floor -> roller shell + positively coupled rotating pin -> external fixed bronze sleeves -> carrier/flange roots -> spider/hub",
            "bearing_type": "plain_sleeve",
            "bearing_count_total": 144,
            "bearing_width_mm": external_width,
            "support_station_from_roller_midplane_mm": external_station,
            "support_span_mm": external_span,
            "pin_diameter_mm": current_pin_d,
            "pin_length_for_1mm_overhang_mm": external_pin_length,
            "pin_length_growth_vs_current_mm": external_pin_length - float(g["pin_length_mm"]),
            "available_external_axial_space_mm": max_axial,
            "remaining_axial_margin_at_max_bushing_length_mm": external_clearance,
            "fits_available_axial_space_nominally": external_clearance >= 0.0,
            "front_catalog_pressure_pass_by_dynamic_factor": {
                str(row["dynamic_factor"]): row["c93200_catalog_Pmax_pass"]
                for row in load_factor_rows if row["load_case"] == "front_provisional"
            },
            "carrier_full_cylindrical_precision_seat_exists": False,
            "radial_boss_wall_vs_tread": [
                {
                    "target_wall_mm": item["target_nominal_wall_mm"],
                    "boss_OD_mm": item["boss_outer_diameter_mm"],
                    "tread_clearance_mm": item["tread_radial_clearance_mm"],
                }
                for item in bushing_report["dimensional_fit_screen"]["radial_boss_sensitivities"]
            ],
            "pin_to_roller_torsional_coupling_defined": False,
            "rotating_pin_axial_retention_defined": False,
            "axial_thrust_solution_defined": False,
            "kinematics": {
                "pin_to_roller": "FIXED_TOGETHER",
                "roller_to_carrier": "REVOLUTE",
                "relative_rotation_interface": "external C93200 bushings in fixed carrier roots",
                "torsional_pin_to_roller_coupling_required": True,
                "stationary_pin_carrier_retention_required": False,
            },
            "bending_sensitivity": front_point_rows,
            "pressure_and_PV": [row for row in load_factor_rows if row["load_case"] == "front_provisional"],
        },
    ]

    checks = {
        "source_scene_hash_matches_all_four_reports": True,
        "front_and_rear_load_basis_matches": True,
        "phase_contact_cases_reconcile": True,
        "72_rollers_72_pins_144_support_envelopes": (
            scene_audit["roller_count"] == 72
            and scene_audit["pin_count"] == 72
            and scene_audit["support_envelope_count"] == 144
        ),
        "roller_pin_axes_aligned": scene_audit["roller_pin_axis_minimum_absolute_dot"] >= 0.99999,
        "roller_pin_centerlines_coincident": scene_audit["roller_pin_maximum_centerline_offset_mm"] <= 0.01,
        "support_axes_aligned": scene_audit["support_axis_minimum_absolute_dot"] >= 0.99999,
        "support_centerlines_coaxial": scene_audit["support_maximum_centerline_offset_mm"] <= 0.01,
        "support_stations_match_metadata": scene_audit["support_maximum_station_error_mm"] <= 0.01,
        "scene_graph_contains_no_mechanical_joint_constraints": scene_audit["mechanical_constraint_count"] == 0,
        "source_blender_scene_unchanged": scene_audit["source_scene_unchanged"] is True,
        "all_relevant_meshes_are_proxies": scene_audit["all_relevant_meshes_are_study_proxies"] is True,
    }
    report = {
        "audit": "compact_v2_mecanum_roller_support_kinematics_v1",
        "date": "2026-12-30",
        "status": "KINEMATICS_ALTERNATIVES_SCREENED_NOT_SELECTED",
        "source_reports": {
            "source_scene_sha256": scene_sha,
            "phase_aware_report": str(PHASE.relative_to(ROOT)),
            "physical_load_path_report": str(LOAD_PATH.relative_to(ROOT)),
            "bearing_catalog_report": str(BEARING.relative_to(ROOT)),
            "plain_bushing_catalog_report": str(BUSHING.relative_to(ROOT)),
            "front_wheel_load_n": front,
            "rear_wheel_load_n": rear,
            "phase_scenarios": total,
            "single_active_roller_cases": one,
            "two_active_roller_handoff_cases": two,
            "load_basis_measured": False,
        },
        "scene_geometry_audit": scene_audit,
        "current_geometry": {
            "roller_length_mm": roller_length,
            "roller_pin_diameter_mm": current_pin_d,
            "roller_bore_diameter_mm": float(g["roller_bore_diameter_mm"]),
            "pin_support_span_mm": current_span,
            "pin_support_station_mm": support_station,
            "roller_axis_angle_deg": 45.0,
            "roller_count_per_wheel": 9,
            "wheel_count": 8,
            "bearing_pair_count_total": 144,
            "current_support_gap_mm": support_gap,
            "current_external_cartridge_width_mm": float(g["cartridge_axial_width_mm"]),
            "current_pin_axial_retention_defined": False,
        },
        "internal_roller_shell_packaging_screen": internal_shell,
        "front_load_pressure_sensitivity": [row for row in load_factor_rows if row["load_case"] == "front_provisional"],
        "rear_load_pressure_sensitivity": [row for row in load_factor_rows if row["load_case"] == "rear_provisional"],
        "support_architecture_alternatives": variants,
        "kinematic_interpretation": {
            "fixed_axle_options": "pin fixed to wheel carrier; roller has one revolute degree of freedom around the pin through internal bearings",
            "rotating_axle_option": "pin positively coupled to roller; combined assembly has one revolute degree of freedom relative to the carrier through external bushings",
            "existing_scene_joint_state": "transform parenting only; no physical revolute/fixed joint or rotation ownership is encoded",
            "all_variants_require_separate_axial_thrust_location": True,
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "authorizations": {
            "roller_support_kinematics_selected": False,
            "plain_bushing_selected": False,
            "rolling_element_bearing_selected": False,
            "pin_raceway_selected": False,
            "roller_pin_torsional_coupling_selected": False,
            "axial_thrust_solution_selected": False,
            "pin_axial_retention_selected": False,
            "shaft_fit_or_housing_seat_selected": False,
            "material_allowables_selected": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "The scene audit evaluates mesh principal axes and transform parenting; it does not infer or prove physical joints from geometry.",
            "All roller, pin and cartridge meshes in the source scene are study proxies and are not physical components or manufacturing geometry.",
            "The fixed-axle internal-bearing alternatives require two real counterbored seats inside each roller; those seats do not exist in the current CAD scene.",
            "The internal sleeve wall estimate uses the measured roller end envelope minus half the catalog OD; it is not a section analysis, fit check or proof of cup support stiffness.",
            "HK0810 requires a rigid full-circumference/full-width housing seat and a hardened/ground shaft raceway; the current pin and roller are not qualified raceways or seats.",
            "The external rotating-pin C93200 option requires a full cylindrical external housing seat, positive pin-to-roller torsional coupling and axial retention; none is present.",
            "C93200 P/V/PV limits are published catalogue maxima, not application allowables; relative RPM, duty, lubrication, contamination and temperature remain unknown.",
            "HK0810 S0=C0/P0 is a static screen only, not bearing life; Cr/Pu, speed spectrum, oscillation, lubrication and misalignment remain unresolved.",
            "The pin beam calculations are idealized load-shape sensitivities, not FEA, not material allowables and not physical tests.",
            "The provisional wheel loads and 1-active-roller contact states come from rigid static simulation proxies, not measured wheel loads or validated physical load-sharing.",
            "All variants are radial-support concepts and require a separate solution for axial load/thrust and axial retention.",
            "No purchase, CAD modification, FEA qualification, structural release, manufacturing or loaded operation is authorized.",
        ],
        "next_gate": "Choose the kinematic boundary conditions from an actual joint and retention design, then build a non-destructive roller-end seat/carrier CAD candidate and validate fits, thrust, tolerance stack and measured load spectrum before bearing selection.",
    }
    if not all(checks.values()):
        failed = [key for key, value in checks.items() if not value]
        raise ValueError(f"Audit checks failed: {failed}")
    return report, rows


def _all_roller_rows_for_shell_proxy():
    """Placeholder so report construction never relies on hidden global Blender state."""
    roller = next(
        obj for obj in bpy.data.objects
        if obj.name == "MECANUM_ROLLER | Front | front_left | 00"
    )
    return [roller]


def write_report() -> dict:
    scene_audit, scene_rows = audit_scene()
    report, _ = audit_sources_and_architectures(scene_audit)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = list(scene_rows[0])
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(scene_rows)
    print(json.dumps({
        "status": report["status"],
        "scene_geometry_audit": report["scene_geometry_audit"],
        "source_reports": report["source_reports"],
        "internal_roller_shell_packaging_screen": report["internal_roller_shell_packaging_screen"],
        "front_load_pressure_sensitivity": report["front_load_pressure_sensitivity"],
        "variants": [
            {
                "id": variant["id"],
                "bearing_count_total": variant["bearing_count_total"],
                "support_span_mm": variant.get("support_span_mm"),
                "central_barrel_length_remaining_mm": variant.get("minimum_central_barrel_length_remaining_mm"),
                "remaining_axial_margin_at_max_bushing_length_mm": variant.get("remaining_axial_margin_at_max_bushing_length_mm"),
            }
            for variant in report["support_architecture_alternatives"]
        ],
        "checks": report["checks"],
        "all_authorizations_false": all(value is False for value in report["authorizations"].values()),
        "json": str(OUT_JSON),
        "csv": str(OUT_CSV),
    }, indent=2))
    return report


if __name__ == "__main__":
    write_report()
