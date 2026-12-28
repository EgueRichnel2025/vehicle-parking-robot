#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the existing Mecanum output-shaft/hub geometry and screen coupling concepts."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
TORQUE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json"

PREFIX = {
    "shaft": "CONTINUOUS_OUTPUT_SHAFT |",
    "hub": "WHEEL_HUB_RING |",
    "wheel_reference": "DRIVE_WHEEL_RING |",
    "monoblock": "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |",
    "plate": "MECANUM_SIDE_PLATE |",
    "gearbox": "GEARBOX_ENVELOPE |",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def prop(obj, key, default=None):
    try:
        return obj[key]
    except (KeyError, TypeError):
        return default


def local_vertices(obj, root):
    inv = root.matrix_world.inverted()
    return [inv @ (obj.matrix_world @ vertex.co) for vertex in obj.data.vertices]


def local_bounds(obj, root):
    points = local_vertices(obj, root)
    return {
        "min_mm": [min(p[i] for p in points) * 1000.0 for i in range(3)],
        "max_mm": [max(p[i] for p in points) * 1000.0 for i in range(3)],
    }


def radial_bounds(obj, root):
    points = local_vertices(obj, root)
    radii = [math.hypot(p.x * 1000.0, p.z * 1000.0) for p in points]
    return {"minimum_radius_mm": min(radii), "maximum_radius_mm": max(radii)}


def planar_y_values(obj):
    vals = []
    for poly in obj.data.polygons:
        ys = [float(obj.data.vertices[i].co.y) * 1000.0 for i in poly.vertices]
        if max(ys) - min(ys) <= 1e-4:
            vals.append(sum(ys) / len(ys))
    return vals


def key_case(torque_nm: float, shaft_d_mm: float, key_b_mm: float, key_h_mm: float, length_mm: float) -> dict:
    force_n = torque_nm * 1000.0 / (shaft_d_mm / 2.0)
    return {
        "torque_nm": torque_nm,
        "tangential_key_force_n": force_n,
        "key_width_mm": key_b_mm,
        "key_height_mm": key_h_mm,
        "effective_key_length_mm": length_mm,
        "nominal_key_shear_area_mm2": key_b_mm * length_mm,
        "nominal_key_bearing_area_mm2": (key_h_mm / 2.0) * length_mm,
        "nominal_key_shear_demand_mpa": force_n / (key_b_mm * length_mm),
        "nominal_key_bearing_demand_mpa": force_n / ((key_h_mm / 2.0) * length_mm),
        "limitations": "Average projected demand only; excludes stress concentration, edge loading, tolerance, fretting, fatigue and material allowables.",
    }


def main() -> None:
    scene_hash_before = sha256(SCENE)
    torque_data = json.loads(TORQUE_REPORT.read_text(encoding="utf-8"))
    mission_torque = float(torque_data["torque_input"]["screening_torque_nm_used_for_all_groups"])
    torque_2x = 2.0 * mission_torque
    torque_3x = 3.0 * mission_torque

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    indexed = {k: [o for o in meshes if o.name.startswith(v)] for k, v in PREFIX.items()}
    expected = {"shaft": 8, "hub": 8, "wheel_reference": 8, "monoblock": 16, "plate": 16, "gearbox": 8}
    for key, count in expected.items():
        if len(indexed[key]) != count:
            raise RuntimeError(f"Expected {count} {key} objects; found {len(indexed[key])}")

    rows = []
    for shaft in sorted(indexed["shaft"], key=lambda o: o.name):
        root = shaft.parent
        if root is None:
            raise RuntimeError(f"Shaft has no corner transform root: {shaft.name}")
        same_root = {k: [o for o in indexed[k] if o.parent == root] for k in indexed}
        for key in ("hub", "wheel_reference", "gearbox"):
            if len(same_root[key]) != 1:
                raise RuntimeError(f"Expected one {key} in {root.name}")
        if len(same_root["plate"]) != 2 or len(same_root["monoblock"]) != 2:
            raise RuntimeError(f"Expected two plates and two monoblocks in {root.name}")
        hub = same_root["hub"][0]
        wheel = same_root["wheel_reference"][0]
        gearbox = same_root["gearbox"][0]
        hub_b = local_bounds(hub, root)
        shaft_b = local_bounds(shaft, root)
        wheel_b = local_bounds(wheel, root)
        shaft_r = radial_bounds(shaft, root)
        hub_r = radial_bounds(hub, root)
        hub_sign = 1.0 if (hub_b["min_mm"][1] + hub_b["max_mm"][1]) >= 0 else -1.0
        driven_plate = max(same_root["plate"], key=lambda o: hub_sign * (sum(local_bounds(o, root)["min_mm"][1:2] + local_bounds(o, root)["max_mm"][1:2]) / 2.0))
        driven_monoblock = max(same_root["monoblock"], key=lambda o: hub_sign * (sum(local_bounds(o, root)["min_mm"][1:2] + local_bounds(o, root)["max_mm"][1:2]) / 2.0))
        plate_b = local_bounds(driven_plate, root)
        mono_b = local_bounds(driven_monoblock, root)
        mono_inner_radius = float(prop(driven_monoblock, "inner_radius_mm"))
        mono_outer_radius = float(prop(driven_monoblock, "outer_radius_mm"))
        base_candidates = planar_y_values(driven_monoblock)
        plate_outer_face = plate_b["max_mm"][1] if hub_sign > 0 else plate_b["min_mm"][1]
        if not base_candidates:
            raise RuntimeError(f"No planar faces found on {driven_monoblock.name}")
        base_face = min(base_candidates, key=lambda v: abs(v - plate_outer_face))
        mono_outer_face = mono_b["max_mm"][1] if hub_sign > 0 else mono_b["min_mm"][1]
        hub_outboard_end = hub_b["max_mm"][1] if hub_sign > 0 else hub_b["min_mm"][1]
        shaft_outboard_end = shaft_b["max_mm"][1] if hub_sign > 0 else shaft_b["min_mm"][1]
        hub_inboard_end = hub_b["min_mm"][1] if hub_sign > 0 else hub_b["max_mm"][1]
        shaft_inboard_end = shaft_b["min_mm"][1] if hub_sign > 0 else shaft_b["max_mm"][1]
        # Use ordered raw intervals in local Y; the signed outboard/inboard
        # labels reverse on the opposite robot side.
        shaft_hub_axial_overlap = max(
            0.0,
            min(shaft_b["max_mm"][1], hub_b["max_mm"][1])
            - max(shaft_b["min_mm"][1], hub_b["min_mm"][1]),
        )
        hub_to_spider_axial_gap = max(0.0, hub_sign * (base_face - hub_outboard_end))
        hub_to_spider_radial_gap = mono_inner_radius - hub_r["maximum_radius_mm"]
        wheel_bore_d = float(prop(wheel, "bore_diameter_mm"))
        hub_od_d = float(prop(hub, "outer_diameter_mm"))
        hub_id_d = float(prop(hub, "bore_diameter_mm"))
        shaft_d = float(prop(shaft, "nominal_diameter_mm"))
        rows.append({
            "corner_root": root.name,
            "robot_end": root.name.split("|")[1].strip(),
            "corner_index": root.name.split("|")[2].strip(),
            "driven_face_side": prop(driven_monoblock, "face_side"),
            "source_object_names": {"shaft": shaft.name, "hub": hub.name, "wheel_reference": wheel.name,
                                    "side_plate": driven_plate.name, "monoblock": driven_monoblock.name,
                                    "gearbox_envelope": gearbox.name},
            "objects_are_hidden_references": {"shaft": bool(shaft.hide_get()), "hub": bool(hub.hide_get()),
                                              "wheel_reference": bool(wheel.hide_get())},
            "shaft": {
                "nominal_diameter_mm": shaft_d,
                "mesh_radial_maximum_mm": shaft_r["maximum_radius_mm"],
                "axial_bounds_local_mm": [shaft_b["min_mm"][1], shaft_b["max_mm"][1]],
                "nominal_length_mm": float(prop(shaft, "total_length_mm")),
                "gearbox_envelope_insertion_mm": float(prop(shaft, "gearbox_envelope_insertion_mm")),
                "hub_engagement_metadata_mm": float(prop(shaft, "hub_engagement_mm")),
                "shaft_shoulder_or_coupling_defined": bool(prop(shaft, "shaft_shoulder_or_coupling_defined", False)),
                "output_bearing_defined": bool(prop(shaft, "output_bearing_defined", False)),
                "axial_retention_defined": bool(prop(shaft, "axial_retention_defined", False)),
            },
            "hub": {
                "outer_diameter_mm": hub_od_d,
                "bore_diameter_mm": hub_id_d,
                "axial_width_mm": float(prop(hub, "axial_width_mm")),
                "axial_bounds_local_mm": [hub_b["min_mm"][1], hub_b["max_mm"][1]],
                "radial_clearance_to_shaft_mm": (hub_id_d - shaft_d) / 2.0,
                "radial_clearance_to_sideplate_central_bore_mm": (float(prop(driven_plate, "central_clearance_bore_mm")) - hub_od_d) / 2.0,
                "hub_to_shaft_torque_transfer_defined": bool(prop(hub, "hub_to_shaft_torque_transfer_defined", False)),
                "hub_to_wheel_retention_defined": bool(prop(hub, "hub_to_wheel_retention_defined", False)),
            },
            "monoblock_drive_ring": {
                "inner_diameter_mm": 2.0 * mono_inner_radius,
                "outer_diameter_mm": 2.0 * mono_outer_radius,
                "radial_wall_width_mm": mono_outer_radius - mono_inner_radius,
                "axial_base_face_at_sideplate_outer_face_mm": base_face,
                "axial_outer_face_mm": mono_outer_face,
                "axial_body_thickness_outboard_of_sideplate_mm": abs(mono_outer_face - base_face),
                "radial_clearance_from_current_hub_outer_diameter_mm": hub_to_spider_radial_gap,
                "axial_gap_from_current_hub_end_to_spider_base_face_mm": hub_to_spider_axial_gap,
                "hub_spider_contact_exists_in_current_proxy": hub_to_spider_radial_gap <= 1e-6 and hub_to_spider_axial_gap <= 1e-6,
            },
            "wheel_reference": {
                "bore_diameter_mm": wheel_bore_d,
                "hub_to_wheel_radial_clearance_mm": (wheel_bore_d - hub_od_d) / 2.0,
                "physical_component": bool(prop(wheel, "physical_component", False)),
                "hub_to_wheel_retention_defined": bool(prop(hub, "hub_to_wheel_retention_defined", False)),
            },
            "gearbox_reference": {
                "topology_role": prop(gearbox, "topology_role"),
                "physical_component": bool(prop(gearbox, "physical_component", False)),
                "actual_output_bearing_or_coupling_defined": False,
                "interpretation": "The 13 mm insertion is into a generic gearbox envelope only; it is not evidence of engagement with a real output shaft, bearing or coupling.",
            },
            "shaft_hub_axial_overlap_mm": shaft_hub_axial_overlap,
            "hub_outboard_end_to_monoblock_base_gap_mm": hub_to_spider_axial_gap,
        })

    if len(rows) != 8:
        raise RuntimeError(f"Expected eight drive-shaft/hub pairs, found {len(rows)}")
    # All eight corners should share the same nominal proxy interface.
    first = rows[0]
    for row in rows[1:]:
        for path in (("shaft", "nominal_diameter_mm"), ("hub", "outer_diameter_mm"), ("hub", "bore_diameter_mm"),
                     ("monoblock_drive_ring", "inner_diameter_mm"), ("monoblock_drive_ring", "outer_diameter_mm")):
            if abs(float(row[path[0]][path[1]]) - float(first[path[0]][path[1]])) > 1e-3:
                raise RuntimeError(f"Drive-interface dimensions vary between corners: {path}")

    nominal_shaft_d = first["shaft"]["nominal_diameter_mm"]
    hub_od = first["hub"]["outer_diameter_mm"]
    hub_id = first["hub"]["bore_diameter_mm"]
    spider_id = first["monoblock_drive_ring"]["inner_diameter_mm"]
    spider_od = first["monoblock_drive_ring"]["outer_diameter_mm"]
    spider_radial_width = (spider_od - spider_id) / 2.0
    engagement_current = min(row["shaft_hub_axial_overlap_mm"] for row in rows)
    axial_hub_spider_gap = max(row["hub_outboard_end_to_monoblock_base_gap_mm"] for row in rows)
    hub_spider_radial_gap = min(row["monoblock_drive_ring"]["radial_clearance_from_current_hub_outer_diameter_mm"] for row in rows)
    torque_1x = mission_torque

    # The DIN table band is strictly 17 < d <= 22 mm for a 6x6 key.
    # The shaft mesh is only a proxy; a real nominal diameter/tolerance must be frozen.
    key_b, key_h, t1, t2, key_min_length = 6.0, 6.0, 3.5, 2.8, 14.0
    key_wall_after_hub_keyseat = (hub_od - hub_id) / 2.0 - t2
    key_cases = [
        key_case(torque_1x, 22.0, key_b, key_h, 8.0),
        key_case(torque_2x, 22.0, key_b, key_h, 8.0),
        key_case(torque_1x, 22.0, key_b, key_h, key_min_length),
        key_case(torque_2x, 22.0, key_b, key_h, key_min_length),
    ]

    # Six drive lugs are a packaging proposal only, not a released feature.
    lug_count = 6
    lug_pitch_radius_mm = (spider_id / 2.0) + 0.5
    lug_radial_depth_mm = 1.0
    lug_axial_engagement_mm = 2.0
    lug_projected_flank_area_mm2 = lug_radial_depth_mm * lug_axial_engagement_mm
    dog_cases = []
    for torque in (torque_1x, torque_2x, torque_3x):
        total_force = torque * 1000.0 / lug_pitch_radius_mm
        dog_cases.append({
            "torque_nm": torque,
            "total_tangential_force_at_lug_pitch_circle_n": total_force,
            "nominal_lug_count": lug_count,
            "lug_radial_depth_mm": lug_radial_depth_mm,
            "lug_axial_engagement_mm": lug_axial_engagement_mm,
            "projected_flank_area_per_lug_mm2": lug_projected_flank_area_mm2,
            "engagement_sensitivity": [
                {"assumed_lugs_engaged": count,
                 "force_per_engaged_lug_n": total_force / count,
                 "average_projected_flank_pressure_mpa": total_force / count / lug_projected_flank_area_mm2}
                for count in (1, 2, 4, 6)
            ],
            "interpretation": "Tangential flank-pressure demand only. Equal sharing is not established; actual dog contact, root stress, tolerance and material are not solved.",
        })

    press_fit_sensitivity = []
    for mu in (0.08, 0.10, 0.12, 0.15, 0.20):
        pressure = 2.0 * torque_2x * 1000.0 / (mu * math.pi * spider_id ** 2 * max(1e-9, first["monoblock_drive_ring"]["axial_body_thickness_outboard_of_sideplate_mm"]))
        press_fit_sensitivity.append({"assumed_friction_coefficient": mu, "required_uniform_interface_pressure_at_2x_torque_mpa": pressure})

    # DIN 471 -22 catalogue envelope: 1.3 mm groove and 1.5 mm minimum edge land.
    circlip_overhang = 1.3 + 1.5
    wheel_half_width = float(prop(indexed["wheel_reference"][0], "axial_width_mm")) / 2.0
    monoblock_outer_face_abs = max(abs(first["monoblock_drive_ring"]["axial_outer_face_mm"]), abs(first["monoblock_drive_ring"]["axial_base_face_at_sideplate_outer_face_mm"]))
    available_axial_overhang = wheel_half_width - monoblock_outer_face_abs

    scene_hash_after = sha256(SCENE)
    if scene_hash_before != scene_hash_after:
        raise RuntimeError("Read-only coupling audit modified the source scene")

    report = {
        "audit": "compact_v2_mecanum_output_hub_coupling_v1",
        "status": "OUTPUT_SHAFT_AND_HUB_ENVELOPES_FOUND_COUPLINGS_UNDEFINED_GEOMETRY_SCREEN_ONLY",
        "date": "2026-12-28",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": scene_hash_before,
        "source_scene_sha256_after": scene_hash_after,
        "source_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_torque_report": str(TORQUE_REPORT.relative_to(ROOT)),
        "source_torque_report_sha256": sha256(TORQUE_REPORT),
        "counts": {key: len(value) for key, value in indexed.items()},
        "current_interface": {
            "corner_count": len(rows),
            "all_corners_share_same_nominal_interface": True,
            "minimum_current_shaft_hub_axial_overlap_mm": engagement_current,
            "current_shaft_hub_radial_clearance_mm": first["hub"]["radial_clearance_to_shaft_mm"],
            "current_hub_sideplate_radial_clearance_mm": first["hub"]["radial_clearance_to_sideplate_central_bore_mm"],
            "current_hub_to_spider_radial_gap_mm": hub_spider_radial_gap,
            "current_hub_to_spider_axial_gap_mm": axial_hub_spider_gap,
            "current_spider_radial_wall_mm": spider_radial_width,
            "current_spider_web_outboard_thickness_mm": first["monoblock_drive_ring"]["axial_body_thickness_outboard_of_sideplate_mm"],
            "nominal_gearbox_envelope_insertion_mm": first["shaft"]["gearbox_envelope_insertion_mm"],
            "continuous_output_shaft_object_exists": True,
            "real_motor_gearbox_output_shaft_exists_in_scene": False,
            "interpretation": "The scene contains a continuous Ø22 shaft proxy. Its 8 mm nominal overlap with the hidden Ø38/Ø22.2 hub reference is only a clearance fit, not torque transfer. The hub does not reach the monoblock annulus: it is 0.6 mm radially undersize at the Ø39.2 bore and ends 0.371 mm before the spider base face. The shaft's 13 mm entry is into a generic gearbox envelope, not a defined output bearing or coupling.",
        },
        "per_corner_geometry": rows,
        "torque_basis": {
            "nominal_mission_peak_wheel_output_torque_nm": torque_1x,
            "2x_sensitivity_torque_nm": torque_2x,
            "3x_sensitivity_torque_nm": torque_3x,
            "wheel_output_torque_limit_configured": bool(torque_data["torque_input"]["wheel_output_torque_limit_configured"]),
            "interpretation": "The source is the maximum simulated nominal closed-loop mission wheel-output torque. It is not motor/reducer rated torque, stall torque or a verified limit; multipliers are sensitivity axes only.",
        },
        "candidate_A_keyed_shaft_to_hub": {
            "reference_standard": "DIN 6885-1 / parallel key table as reproduced in the Flender Technical Handbook",
            "nominal_shaft_diameter_assumption_mm": 22.0,
            "diameter_band_for_22mm_shaft": "17 mm < d <= 22 mm",
            "parallel_key_section_b_x_h_mm": [key_b, key_h],
            "shaft_keyway_depth_t1_mm": t1,
            "hub_keyway_depth_t2_mm": t2,
            "tabulated_minimum_key_length_mm": key_min_length,
            "current_hub_axial_width_mm": float(prop(indexed["hub"][0], "axial_width_mm")),
            "current_hub_shaft_engagement_mm": engagement_current,
            "key_length_shortfall_vs_tabulated_minimum_mm": key_min_length - engagement_current,
            "hub_radial_wall_before_keyway_mm": (hub_od - hub_id) / 2.0,
            "hub_radial_wall_after_nominal_keyway_mm": key_wall_after_hub_keyseat,
            "nominal_demand_cases": key_cases,
            "critical_nominal_diameter_boundary_note": "The mesh proxy reads 22.000075 mm due tessellation. The 6x6 row applies only if the real shaft is specified as nominal Ø22.000 mm or within the 17–22 mm standard band; a nominal diameter above 22 mm enters the next size band (8x7, minimum listed length 18 mm). Freeze the actual shaft nominal size before specifying a key.",
            "status": "STANDARD_KEY_GEOMETRY_IS_A_PLAUSIBLE_SCREEN_BUT_CURRENT_8MM_HUB_IS_TOO_SHORT_FOR_THE_TABULATED_14MM_MINIMUM",
        },
        "candidate_B_six_lug_hub_to_monoblock": {
            "status": "GEOMETRY_CONCEPT_ONLY_NOT_BUILT_OR_SELECTED",
            "proposed_hub_sleeve_od_mm": 38.0,
            "proposed_sleeve_bore_mm": 22.2,
            "proposed_sleeve_length_mm": 14.0,
            "proposed_step_spigot_od_mm": spider_id,
            "proposed_spigot_axial_engagement_mm": first["monoblock_drive_ring"]["axial_body_thickness_outboard_of_sideplate_mm"],
            "proposed_lug_count": lug_count,
            "lug_pitch_radius_mm": lug_pitch_radius_mm,
            "lug_radial_depth_mm": lug_radial_depth_mm,
            "lug_tangential_width_mm": 2.5,
            "lug_slot_tangential_width_mm": 2.7,
            "lug_axial_engagement_mm": lug_axial_engagement_mm,
            "remaining_monoblock_radial_ligament_after_slot_mm": spider_radial_width - lug_radial_depth_mm,
            "torque_demand_sensitivity": dog_cases,
            "interpretation": "A stepped sleeve would retain Ø38.0 mm through the Ø38.2 side-plate bore and increase to a Ø39.2 mm pilot outside that plate, where six axial dogs could engage matching slots in the monoblock's 2 mm annular web. This avoids a conventional bolt circle in the very narrow 2.9 mm ring, but needs a separate CAD Boolean/package test and structural review.",
        },
        "candidate_C_cylindrical_press_fit_sensitivity": {
            "status": "FRICTION_PRESSURE_SENSITIVITY_ONLY_NOT_A_FIT_SPECIFICATION",
            "interface_diameter_mm": spider_id,
            "engagement_length_mm": first["monoblock_drive_ring"]["axial_body_thickness_outboard_of_sideplate_mm"],
            "torque_sensitivity_nm": torque_2x,
            "required_uniform_contact_pressure_mpa_by_assumed_mu": press_fit_sensitivity,
            "limitations": "Uniform cylindrical pressure model only; no elastic shrink/interference solution, hub/spider material, temperature, finish, tolerance, yielding, assembly method or micro-slip is defined.",
        },
        "fastener_circle_geometry_screen": {
            "monoblock_annular_radial_width_mm": spider_radial_width,
            "M3_clearance_hole_diameter_reference_mm": 3.4,
            "M3_hole_exceeds_annular_radial_width_mm": 3.4 - spider_radial_width,
            "illustrative_M2_clearance_diameter_mm": 2.2,
            "remaining_radial_ligament_each_side_for_centered_M2_hole_mm": (spider_radial_width - 2.2) / 2.0,
            "interpretation": "A conventional M3 clearance hole cannot fit fully within the existing 2.9 mm annular web. An M2-scale hole leaves only 0.35 mm radial ligament each side in ideal geometry, so simply bolting the hub flange onto this ring is not a credible drop-in without widening/reworking the web or adding lugs.",
        },
        "axial_retention_screen": {
            "reference": "DIN 471 external retaining ring, 22 mm shaft catalogue envelope",
            "ring_thickness_mm": 1.19,
            "groove_width_mm": 1.30,
            "groove_depth_mm": 0.51,
            "minimum_shaft_end_land_mm": 1.50,
            "required_shaft_projection_beyond_hub_face_mm": circlip_overhang,
            "available_projection_inside_44mm_reference_wheel_width_mm": available_axial_overhang,
            "projection_shortfall_mm": circlip_overhang - available_axial_overhang,
            "interpretation": "A conventional external circlip at the hub end does not fit as a simple outboard addition within the current 44 mm reference width; a recessed retainer, axial screw/washer, redesigned shoulder or package change needs a separate study. Catalogue values are not selected hardware or thrust capacity.",
        },
        "preferred_next_geometry_experiment": {
            "candidate": "14mm keyed Ø22 sleeve with stepped Ø39.2 pilot and six axial drive dogs engaging a matching monoblock annular-web slot pattern",
            "required_changes_in_separate_candidate_scene": [
                "Extend the hub sleeve inboard to provide at least the tabulated 14 mm key length while preserving Ø38.0 pilot through the Ø38.2 side-plate bore.",
                "Extend the outboard hub spigot to engage the monoblock annular web over its 2 mm body thickness.",
                "Add six axial dogs and matching monoblock slots; maintain the 2.9 mm web radial ligament and verify every root/edge.",
                "Add a compact axial-retention concept that remains within the wheel's axial package; do not assume the conventional DIN 471 ring fits.",
                "Preserve the gearbox as a placeholder until the real reducer output shaft, bearing and manufacturer data are known.",
            ],
            "selection_status": "NOT_SELECTED_A_CAD_VARIANT_ONLY",
        },
        "required_inputs_before_strength_or_release": [
            "Confirm actual gearbox output shaft nominal diameter, material, shoulder, keyway/spline and torque-speed limit.",
            "Select actual hub, monoblock and side-plate materials/processes and certified allowables.",
            "Select and tolerance the shaft key, hub bore, stepped spigot, lug/slot pairs and axial retainer.",
            "Resolve hub-to-sideplate and hub-to-monoblock contact, backlash and tolerance-driven lug engagement.",
            "Verify monoblock ring slot roots and the 2 mm annular web by nonlinear contact FEA and proof torsion test.",
            "Verify output and wheel bearing positions, radial/axial reactions, life and lubrication.",
        ],
        "limitations": [
            "The shaft and hub objects are packaging proxies; all eight hubs and shafts remain nonphysical reference geometry.",
            "The 3.854965 N·m source is one simulated mission's peak output torque, not a motor rating or torque limit.",
            "DIN keyway dimensions and length bands are reference dimensions only; nominal shaft size must be frozen before use.",
            "Key and lug stresses are nominal projected-demand indicators, not local stress, fatigue or capacity calculations.",
            "The six-lug candidate, press fit and axial-retention concepts have not been modelled or independently validated in CAD.",
            "No material, bearing, coupling, axial retainer, FEA, proof test, structural release or manufacturing release is established.",
        ],
        "authorizations": {
            "continuous_output_shaft_proxy_identified": True,
            "physical_gearbox_output_defined": False,
            "shaft_hub_torque_coupling_defined": False,
            "hub_monoblock_torque_coupling_defined": False,
            "axial_retention_defined": False,
            "coupling_candidate_selected": False,
            "strength_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "current_interface": report["current_interface"],
        "candidate_A": {k: report["candidate_A_keyed_shaft_to_hub"][k] for k in ("parallel_key_section_b_x_h_mm", "tabulated_minimum_key_length_mm", "key_length_shortfall_vs_tabulated_minimum_mm", "hub_radial_wall_after_nominal_keyway_mm")},
        "candidate_B": {k: report["candidate_B_six_lug_hub_to_monoblock"][k] for k in ("proposed_step_spigot_od_mm", "proposed_spigot_axial_engagement_mm", "lug_pitch_radius_mm", "remaining_monoblock_radial_ligament_after_slot_mm")},
        "axial_retention": report["axial_retention_screen"],
        "source_scene_unchanged": report["source_scene_unchanged"],
    }, indent=2))


if __name__ == "__main__":
    main()
