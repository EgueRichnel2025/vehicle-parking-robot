#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit V3 geometric contacts and transport partial actions to plate contacts.

This is a geometry/equivalent-resultant audit only. It does not calculate
standoff reactions, plate bending, contact pressure, fastener loads or FEA.
"""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
JOINT_PATH = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
PORTAL_PATH = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
PORTAL_BUILDER = ROOT / "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v3.py"
ACTION_PATH = ROOT / "simulation/results/tr24x5_v3_concurrent_bearing_foot_action_set_v1/tr24x5_v3_concurrent_bearing_foot_action_set_v1.json"
OUT = ROOT / "simulation/results/tr24x5_v3_plate_standoff_load_transfer_v1"
TOL_MM = 0.01
BASE_RAIL_LENGTH_MM = 1000.0
BASE_RAIL_WIDTH_MM = 80.0
BASE_RAIL_HEIGHT_MM = 50.0
BASE_RAIL_CENTRE_Z_MM = 35.0


def read(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Missing required source: {path.relative_to(ROOT)}")
    return json.loads(path.read_text(encoding="utf-8"))


def interval_overlap(a: tuple[float, float], b: tuple[float, float]) -> float:
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def aabb_distance_xy(a: dict, b: dict) -> float:
    dx = max(b["x"][0] - a["x"][1], a["x"][0] - b["x"][1], 0.0)
    dy = max(b["y"][0] - a["y"][1], a["y"][0] - b["y"][1], 0.0)
    return math.hypot(dx, dy)


def transform_vector(values: dict[str, float | None], matrix: list[list[float]], axes: tuple[str, str, str]) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    for i, target in enumerate(axes):
        terms = [(float(matrix[i][j]), values[source]) for j, source in enumerate(("Fx", "Fy", "Fz")) if abs(float(matrix[i][j])) > 1e-12]
        if any(value is None for _, value in terms):
            out[target] = None
        else:
            out[target] = sum(coef * float(value) for coef, value in terms)
    return out


def transform_moment(values: dict[str, float | None], matrix: list[list[float]]) -> dict[str, float | None]:
    vector = {"Fx": values.get("Mx"), "Fy": values.get("My"), "Fz": values.get("Mz")}
    rotated = transform_vector(vector, matrix, ("Mx", "My", "Mz"))
    return rotated


def map_axis(module_axis: str, matrix: list[list[float]]) -> tuple[str, float]:
    col = {"X": 0, "Y": 1, "Z": 2}[module_axis]
    rows = [(i, float(matrix[i][col])) for i in range(3) if abs(float(matrix[i][col])) > 1e-12]
    if len(rows) != 1 or abs(abs(rows[0][1]) - 1.0) > 1e-9:
        raise ValueError(f"Expected orthonormal axis mapping for module {module_axis}: {rows}")
    return ("X", "Y", "Z")[rows[0][0]], rows[0][1]


def shifted_contact_moment(
    moment_portal: dict[str, float | None], force_portal: dict[str, float | None], dz_m: float,
) -> dict[str, float | None]:
    """Shift moment from foot centre down to plate-top contact centroid."""
    cross = {
        "Mx": None if force_portal.get("Fy") is None else -dz_m * float(force_portal["Fy"]),
        "My": None if force_portal.get("Fx") is None else dz_m * float(force_portal["Fx"]),
        "Mz": 0.0,
    }
    out = {}
    for key in ("Mx", "My", "Mz"):
        base = moment_portal.get(key)
        add = cross[key]
        out[key] = None if base is None or add is None else float(base) + float(add)
    return out


def foot_geometry_audit(joint: dict, plate: dict, relief: dict) -> list[dict]:
    bounds = plate["bounds_xyz_mm"]
    px = tuple(map(float, bounds["x"]))
    py = tuple(map(float, bounds["y"]))
    pz = tuple(map(float, bounds["z"]))
    relief_aabb = {
        "x": tuple(sorted([float(relief[0][0]), float(relief[1][0])])),
        "y": tuple(sorted([float(relief[0][1]), float(relief[1][1])])),
    }
    rows = []
    rotation = joint["coordinate_system"]["module_to_portal_transform"]["rotation_matrix"]
    translation = joint["coordinate_system"]["module_to_portal_transform"]["translation_xyz_mm"]
    for foot in joint["bearing_foot_joints"]:
        mx, my, mz = map(float, foot["foot_centre_module_xyz_mm"])
        module_centre = [mx, my, mz]
        transformed_centre = [sum(float(rotation[i][j])*module_centre[j] for j in range(3))+float(translation[i]) for i in range(3)]
        registered_centre = list(map(float, foot["foot_centre_portal_xyz_mm"]))
        centre_match = all(abs(a-b) <= TOL_MM for a,b in zip(transformed_centre, registered_centre))
        if not centre_match:
            raise ValueError(f"Foot portal centre does not match its module transform: {foot['interface_id']}")
        cx, cy, cz = registered_centre
        dx_m, dy_m, dz = map(float, foot["foot_envelope_dimensions_xyz_mm"])
        # module->portal is a 90-degree plan rotation: x_portal envelope=dy_module.
        dx_p, dy_p = dy_m, dx_m
        aabb = {
            "x": [cx-dx_p/2, cx+dx_p/2],
            "y": [cy-dy_p/2, cy+dy_p/2],
            "z": [cz-dz/2, cz+dz/2],
        }
        margins = {
            "x_minus": aabb["x"][0] - px[0], "x_plus": px[1] - aabb["x"][1],
            "y_minus": aabb["y"][0] - py[0], "y_plus": py[1] - aabb["y"][1],
        }
        inside = all(v >= -TOL_MM for v in margins.values())
        gap = pz[1] - aabb["z"][0]
        relief_overlap_x = interval_overlap(tuple(aabb["x"]), relief_aabb["x"])
        relief_overlap_y = interval_overlap(tuple(aabb["y"]), relief_aabb["y"])
        relief_overlap = relief_overlap_x > TOL_MM and relief_overlap_y > TOL_MM
        relief_gap = aabb_distance_xy(aabb, relief_aabb)
        rows.append({
            "interface_id": foot["interface_id"],
            "foot_centre_module_xyz_mm": module_centre,
            "foot_centre_portal_xyz_mm": [cx, cy, cz],
            "module_to_portal_centre_transform_matches": centre_match,
            "foot_envelope_dimensions_module_xyz_mm": [dx_m, dy_m, dz],
            "foot_envelope_dimensions_portal_xyz_mm": [dx_p, dy_p, dz],
            "portal_aabb_mm": aabb,
            "plate_edge_margins_mm": margins,
            "inside_plate_plan_envelope": inside,
            "foot_bottom_z_mm": aabb["z"][0],
            "plate_top_z_mm": pz[1],
            "foot_to_plate_top_gap_mm": gap,
            "geometric_contact_with_plate_top": abs(gap) <= TOL_MM and inside,
            "overlaps_reducer_relief_in_plan": relief_overlap,
            "minimum_xy_distance_to_reducer_relief_mm": relief_gap,
            "contact_status": "GEOMETRIC_ENVELOPE_CONTACT_ONLY_NO_JOINT_OR_PRESSURE_MODEL",
        })
    return rows


def add_foot_support_proximity(feet: list[dict], standoffs: list[dict]) -> dict:
    support_x = [min(x["centre_portal_xyz_mm"][0] for x in standoffs), max(x["centre_portal_xyz_mm"][0] for x in standoffs)]
    support_y = [min(x["centre_portal_xyz_mm"][1] for x in standoffs), max(x["centre_portal_xyz_mm"][1] for x in standoffs)]
    for foot in feet:
        a = foot["portal_aabb_mm"]
        margins = {
            "x_minus": a["x"][0] - support_x[0], "x_plus": support_x[1] - a["x"][1],
            "y_minus": a["y"][0] - support_y[0], "y_plus": support_y[1] - a["y"][1],
        }
        distances = []
        for stand in standoffs:
            b = stand["portal_aabb_mm"]
            dx = max(b["x"][0]-a["x"][1], a["x"][0]-b["x"][1], 0.0)
            dy = max(b["y"][0]-a["y"][1], a["y"][0]-b["y"][1], 0.0)
            distances.append((math.hypot(dx,dy), stand["standoff_id"], dx, dy))
        nearest = min(distances)
        foot["standoff_centre_support_polygon_bounds_xy_mm"] = {"x": support_x, "y": support_y}
        foot["standoff_centre_polygon_edge_margins_mm"] = margins
        foot["inside_standoff_centre_support_polygon"] = all(v >= -TOL_MM for v in margins.values())
        foot["nearest_standoff_pad_id"] = nearest[1]
        foot["minimum_xy_gap_to_nearest_standoff_pad_mm"] = nearest[0]
        foot["nearest_standoff_pad_axis_gaps_mm"] = {"x": nearest[2], "y": nearest[3]}
        foot["overlaps_nearest_standoff_pad_in_plan"] = nearest[0] <= TOL_MM
    return {
        "centre_polygon_bounds_xy_mm": {"x": support_x, "y": support_y},
        "all_9_bearing_foot_envelopes_inside_centre_polygon": all(x["inside_standoff_centre_support_polygon"] for x in feet),
        "minimum_foot_envelope_margin_to_support_centre_polygon_mm": min(min(x["standoff_centre_polygon_edge_margins_mm"].values()) for x in feet),
        "minimum_foot_to_standoff_pad_plan_gap_mm": min(x["minimum_xy_gap_to_nearest_standoff_pad_mm"] for x in feet),
        "any_foot_envelope_overlaps_a_standoff_pad_in_plan": any(x["overlaps_nearest_standoff_pad_in_plan"] for x in feet),
        "note": "Support-centre polygon and pad-to-foot distances are plan geometry only; they do not define plate bending or reaction distribution.",
    }


def standoff_geometry_audit(joint: dict, plate: dict, portal_geom: dict) -> list[dict]:
    bounds = plate["bounds_xyz_mm"]
    px, py, pz = tuple(map(float, bounds["x"])), tuple(map(float, bounds["y"])), tuple(map(float, bounds["z"]))
    rail_centres_y = [float(v) for v in portal_geom["base_rail_centres_y_mm"]]
    rail_width = float(portal_geom["base_rail_width_y_mm"])
    rail_top = BASE_RAIL_CENTRE_Z_MM + BASE_RAIL_HEIGHT_MM/2
    rail_x = [-BASE_RAIL_LENGTH_MM/2, BASE_RAIL_LENGTH_MM/2]
    rows = []
    rotation = joint["coordinate_system"]["module_to_portal_transform"]["rotation_matrix"]
    translation = joint["coordinate_system"]["module_to_portal_transform"]["translation_xyz_mm"]
    for st in joint["module_standoff_joints"]:
        module_centre = list(map(float, st["module_centre_xyz_mm"]))
        transformed_centre = [sum(float(rotation[i][j])*module_centre[j] for j in range(3))+float(translation[i]) for i in range(3)]
        registered_centre = list(map(float, st["portal_centre_xyz_mm"]))
        centre_match = all(abs(a-b) <= TOL_MM for a,b in zip(transformed_centre, registered_centre))
        if not centre_match:
            raise ValueError(f"Standoff portal centre does not match its module transform: {st['id']}")
        cx, cy, cz = registered_centre
        dx, dy, dz = map(float, st["envelope_dimensions_xyz_mm"])
        aabb = {"x": [cx-dx/2,cx+dx/2], "y": [cy-dy/2,cy+dy/2], "z": [cz-dz/2,cz+dz/2]}
        margins = {
            "x_minus": aabb["x"][0]-px[0], "x_plus": px[1]-aabb["x"][1],
            "y_minus": aabb["y"][0]-py[0], "y_plus": py[1]-aabb["y"][1],
        }
        nearest_rail_y = min(rail_centres_y, key=lambda y: abs(cy-y))
        rail_y = [nearest_rail_y-rail_width/2, nearest_rail_y+rail_width/2]
        rail_margins = {
            "x_minus": aabb["x"][0]-rail_x[0], "x_plus": rail_x[1]-aabb["x"][1],
            "y_minus": aabb["y"][0]-rail_y[0], "y_plus": rail_y[1]-aabb["y"][1],
        }
        top_gap = pz[0] - aabb["z"][1]
        bottom_gap = rail_top - aabb["z"][0]
        rows.append({
            "standoff_id": st["id"],
            "centre_module_xyz_mm": module_centre,
            "centre_portal_xyz_mm": [cx,cy,cz],
            "module_to_portal_centre_transform_matches": centre_match,
            "envelope_dimensions_xyz_mm": [dx,dy,dz],
            "portal_aabb_mm": aabb,
            "plate_edge_margins_mm": margins,
            "inside_plate_plan_envelope": all(v >= -TOL_MM for v in margins.values()),
            "top_z_mm": aabb["z"][1], "plate_underside_z_mm": pz[0],
            "standoff_to_plate_underside_gap_mm": top_gap,
            "geometric_contact_with_plate_underside": abs(top_gap) <= TOL_MM,
            "matched_base_rail_centre_y_mm": nearest_rail_y,
            "base_rail_envelope_mm": {"x": rail_x, "y": rail_y, "z": [BASE_RAIL_CENTRE_Z_MM-BASE_RAIL_HEIGHT_MM/2, rail_top]},
            "standoff_to_base_rail_top_gap_mm": bottom_gap,
            "standoff_footprint_inside_base_rail_top": all(v >= -TOL_MM for v in rail_margins.values()),
            "base_rail_footprint_margins_mm": rail_margins,
            "contact_status": "GEOMETRIC_ENVELOPE_CONTACT_ONLY_BASE_RAIL_IS_PROXY_NOT_A_SELECTED_SECTION",
        })
    return rows


def transfer_action_to_plate_contact(action: dict, matrix: list[list[float]], translation: list[float], plate_top_z: float) -> dict:
    foot_c = list(map(float, action["foot_reference_module_xyz_mm"])) if "foot_reference_module_xyz_mm" in action else None
    if foot_c is None:
        raise ValueError("A foot reference coordinate is required")
    # Force/moment inputs in the concurrent register are expressed in module XYZ.
    force_module = action["force_on_foot_N"]
    moment_module = action["moment_about_foot_Nm"]
    force_portal = transform_vector(force_module, matrix, ("Fx", "Fy", "Fz"))
    moment_portal = transform_moment(moment_module, matrix)
    cx, cy, cz = [sum(float(matrix[i][j])*foot_c[j] for j in range(3))+float(translation[i]) for i in range(3)]
    contact = [cx, cy, float(plate_top_z)]
    dz_m = (float(plate_top_z) - cz) / 1000.0
    moment_contact = shifted_contact_moment(moment_portal, force_portal, dz_m)
    extra = []
    for item in action.get("additional_axial_actions", []):
        axis, sign = map_axis(item["axis"], matrix)
        record = {"portal_axis": axis, "source_module_axis": item["axis"], "axis_transform_sign": sign, "status": item.get("status")}
        if item.get("value_N") is not None:
            record["signed_value_on_plate_N"] = sign * float(item["value_N"])
        if item.get("magnitude_N") is not None:
            record["magnitude_N"] = float(item["magnitude_N"])
            record["signed_value_on_plate_N"] = None
        extra.append(record)
    force_complete = all(force_portal[k] is not None for k in ("Fx", "Fy", "Fz"))
    moment_complete = all(moment_contact[k] is not None for k in ("Mx", "My", "Mz"))
    return {
        "foot_reference_module_xyz_mm": foot_c,
        "plate_top_contact_reference_portal_xyz_mm": contact,
        "force_on_plate_contact_resultant_portal_N": force_portal,
        "moment_about_plate_top_contact_portal_Nm": moment_contact,
        "additional_axial_actions_not_combined": extra,
        "force_vector_complete": force_complete,
        "moment_vector_complete": moment_complete,
        "reference_shift_mm": [0.0, 0.0, float(plate_top_z)-cz],
        "equivalence_scope": "RIGID_BODY_RESULTANT_REFERENCE_SHIFT_ONLY_NOT_CONTACT_PRESSURE_OR_BOLT_LOAD_DISTRIBUTION",
    }


def build() -> tuple[dict, list[dict]]:
    joint = read(JOINT_PATH)
    portal = read(PORTAL_PATH)
    actions = read(ACTION_PATH)
    portal_geom = portal["geometry"]
    module_transform = joint["coordinate_system"]["module_to_portal_transform"]
    portal_transform = portal_geom["module_to_portal_transform"]
    matrix = module_transform["rotation_matrix"]
    if matrix != portal_transform["rotation_matrix"] or module_transform["translation_xyz_mm"] != portal_transform["translation_xyz_mm"]:
        raise ValueError("Module-to-portal transform differs between module and portal source registers")
    plate = joint["plate_geometry"]
    portal_plate = portal_geom["module_foundation_plate_bounds_portal_mm"]
    for axis in ("x", "y", "z"):
        if any(abs(float(a)-float(b)) > TOL_MM for a,b in zip(plate["bounds_xyz_mm"][axis], portal_plate[axis])):
            raise ValueError(f"Plate bounds mismatch in portal axis {axis}")
    relief = joint["plate_geometry"]["relief_bounds_xyz_mm"]
    portal_relief = portal_geom["module_plate_reducer_relief_portal_mm"]["bounds_xyz_mm"]
    if any(abs(float(relief[i][j])-float(portal_relief[i][j])) > TOL_MM for i in range(2) for j in range(3)):
        raise ValueError("Reducer relief bounds mismatch")

    feet = foot_geometry_audit(joint, plate, relief)
    standoffs = standoff_geometry_audit(joint, plate, portal_geom)
    support_polygon_audit = add_foot_support_proximity(feet, standoffs)
    if len(feet) != 9 or len(standoffs) != 4:
        raise ValueError("Unexpected foot/standoff count")
    if any(not x["geometric_contact_with_plate_top"] or x["overlaps_reducer_relief_in_plan"] for x in feet):
        raise ValueError("A bearing foot is not geometrically seated on intact plate top")
    if any(not x["geometric_contact_with_plate_underside"] or not x["standoff_footprint_inside_base_rail_top"] or abs(x["standoff_to_base_rail_top_gap_mm"]) > TOL_MM for x in standoffs):
        raise ValueError("A standoff is not geometrically seated between plate underside and base-rail proxy")

    foot_geom_map = {x["interface_id"]: x for x in feet}
    plate_top_z = float(plate["bounds_xyz_mm"]["z"][1])
    contact_cases = []
    csv_rows = []
    completeness = {iid: {"rows": 0, "force_complete": 0, "moment_complete": 0} for iid in foot_geom_map}
    for scenario in actions["scenarios"]:
        contacts = {}
        for iid, action in scenario["bearing_foot_actions"].items():
            geometry = foot_geom_map[iid]
            # The concurrent action register stores foot centres in module coordinates.
            joint_foot = next(x for x in joint["bearing_foot_joints"] if x["interface_id"] == iid)
            merged = dict(action)
            merged["foot_reference_module_xyz_mm"] = joint_foot["foot_centre_module_xyz_mm"]
            mapped = transfer_action_to_plate_contact(merged, matrix, module_transform["translation_xyz_mm"], plate_top_z)
            contacts[iid] = mapped
            stats = completeness[iid]
            stats["rows"] += 1
            stats["force_complete"] += int(mapped["force_vector_complete"])
            stats["moment_complete"] += int(mapped["moment_vector_complete"])
            force, moment = mapped["force_on_plate_contact_resultant_portal_N"], mapped["moment_about_plate_top_contact_portal_Nm"]
            csv_rows.append({
                "scenario_id": scenario["scenario_id"], "case_id": scenario["case_id"],
                "load_share_case_id": scenario["load_share_case_id"],
                "central_gear_axial_sign": scenario["central_gear_axial_sign"],
                "interface_id": iid,
                "contact_x_portal_mm": mapped["plate_top_contact_reference_portal_xyz_mm"][0],
                "contact_y_portal_mm": mapped["plate_top_contact_reference_portal_xyz_mm"][1],
                "contact_z_portal_mm": plate_top_z,
                "Fx_on_plate_N": force["Fx"], "Fy_on_plate_N": force["Fy"], "Fz_on_plate_N": force["Fz"],
                "Mx_at_contact_Nm": moment["Mx"], "My_at_contact_Nm": moment["My"], "Mz_at_contact_Nm": moment["Mz"],
                "additional_axial_actions_not_combined_json": json.dumps(mapped["additional_axial_actions_not_combined"], separators=(",", ":")),
                "force_vector_complete": mapped["force_vector_complete"],
                "moment_vector_complete": mapped["moment_vector_complete"],
                "status": "RIGID_BODY_RESULTANT_AT_CONTACT_CENTROID_ONLY_NOT_PRESSURE_DISTRIBUTION",
            })
        contact_cases.append({
            "scenario_id": scenario["scenario_id"],
            "case_id": scenario["case_id"],
            "load_share_case_id": scenario["load_share_case_id"],
            "central_gear_axial_sign": scenario["central_gear_axial_sign"],
            "foot_contact_actions": contacts,
            "standoff_reactions": None,
            "standoff_reaction_status": "NOT_COMPUTED_PLATE_SUPPORT_STIFFNESS_AND_CONNECTIONS_UNDEFINED",
        })

    min_relief = min(x["minimum_xy_distance_to_reducer_relief_mm"] for x in feet)
    min_foot_edge = min(min(x["plate_edge_margins_mm"].values()) for x in feet)
    min_standoff_edge = min(min(x["plate_edge_margins_mm"].values()) for x in standoffs)
    return {
        "schema": "tr24x5_v3_plate_standoff_load_transfer_v1",
        "status": "GEOMETRIC_CONTACT_CHAIN_CONFIRMED_PARTIAL_ACTIONS_MAPPED_STANDOFF_REACTIONS_BLOCKED",
        "purpose": "Verify bearing-foot/plate/standoff/base-rail geometric contacts and move partial bearing-foot resultants to plate-top contact reference points.",
        "sources": {
            "joint_and_foot_register": str(JOINT_PATH.relative_to(ROOT)),
            "portal_geometry_register": str(PORTAL_PATH.relative_to(ROOT)),
            "portal_geometry_builder": str(PORTAL_BUILDER.relative_to(ROOT)),
            "concurrent_partial_actions": str(ACTION_PATH.relative_to(ROOT)),
        },
        "coordinate_transform": {
            "module_to_portal_rotation_matrix": matrix,
            "translation_xyz_mm": module_transform["translation_xyz_mm"],
            "force_and_moment_rule": "F_portal=R*F_module; M_portal=R*M_module",
            "contact_reference_shift": "r=(0,0,-7 mm) from foot centre Z=103 to plate-top contact Z=96; M_contact=M_portal+r×F_portal",
        },
        "plate_geometry": {
            "bounds_xyz_mm": plate["bounds_xyz_mm"],
            "nominal_thickness_mm": plate["nominal_thickness_mm"],
            "reducer_relief_bounds_xyz_mm": relief,
            "relief_remaining_local_thickness_mm": plate["minimum_local_thickness_mm"],
            "minimum_bearing_foot_to_relief_plan_clearance_mm": round(min_relief, 6),
            "all_9_foot_envelopes_contact_intact_plate_top": True,
            "minimum_bearing_foot_plate_edge_margin_mm": round(min_foot_edge, 6),
            "contact_plane_top_z_mm": plate_top_z,
            "contact_plane_bottom_z_mm": float(plate["bounds_xyz_mm"]["z"][0]),
        },
        "bearing_foot_support_polygon_audit": support_polygon_audit,
        "bearing_foot_contact_geometry": {
            "count": len(feet), "all_geometrically_seated": True,
            "all_module_to_portal_centre_transforms_match": all(x["module_to_portal_centre_transform_matches"] for x in feet),
            "all_inside_plate_plan": all(x["inside_plate_plan_envelope"] for x in feet),
            "any_reducer_relief_overlap": any(x["overlaps_reducer_relief_in_plan"] for x in feet),
            "contacts": feet,
        },
        "standoff_and_base_rail_contact_geometry": {
            "standoff_count": len(standoffs),
            "all_module_to_portal_centre_transforms_match": all(x["module_to_portal_centre_transform_matches"] for x in standoffs),
            "all_standoffs_contact_plate_underside": all(x["geometric_contact_with_plate_underside"] for x in standoffs),
            "all_standoffs_contact_base_rail_proxy": all(x["standoff_footprint_inside_base_rail_top"] and abs(x["standoff_to_base_rail_top_gap_mm"]) <= TOL_MM for x in standoffs),
            "base_rail_proxy": {"dimensions_mm": [BASE_RAIL_LENGTH_MM, BASE_RAIL_WIDTH_MM, BASE_RAIL_HEIGHT_MM], "centre_z_mm": BASE_RAIL_CENTRE_Z_MM, "top_z_mm": BASE_RAIL_CENTRE_Z_MM+BASE_RAIL_HEIGHT_MM/2, "source": str(PORTAL_BUILDER.relative_to(ROOT)), "status": "VISUAL_ENVELOPE_ONLY_NOT_A_SELECTED_STEEL_SECTION"},
            "minimum_standoff_plate_edge_margin_mm": round(min_standoff_edge, 6),
            "contacts": standoffs,
        },
        "plate_top_contact_action_scenarios": contact_cases,
        "action_mapping": {
            "base_concurrent_scenario_count": actions["scenario_count"],
            "bearing_foot_contact_action_rows": len(csv_rows),
            "per_interface_component_completeness": completeness,
            "reference_shift_applied": True,
            "complete_contact_pressure_distribution": False,
            "complete_foot_wrench_count": 0,
            "note": "This rigid-body reference shift does not solve the pressure field over each foot, local plate bending, bolt tension/shear or contact separation. Additional axial actions retain their conditional/unsigned status and are not combined into the main force vector.",
        },
        "standoff_load_transfer": {
            "four_standoff_reaction_vectors": None,
            "reaction_distribution_method": None,
            "status": "BLOCKED_MISSING_PLATE_AND_JOINT_STIFFNESS_CONTACT_AND_CONNECTION_DEFINITION",
            "why_blocked": [
                "All nine bearing foot-to-plate connection methods and contact/friction definitions remain undefined.",
                "The four plate-to-standoff joints and four standoff-to-base-frame joints are geometry references only; no bolts, welds, preload or contact model is selected.",
                "The plate is a 20 mm nominal concept envelope with 13.9 mm remaining locally; plate material grade and certificate are missing.",
                "The base rails are 1000x80x50 mm visual proxies, not selected structural sections; material, stiffness, joints and frame boundary conditions are unknown.",
                "The relief edge, plate/foot true contact faces, local compliance, initial gaps and possible separation are not modelled.",
                "The concurrent foot actions remain preliminary V4 sensitivity cases, not an approved design load combination.",
            ],
            "required_to_compute_reactions": [
                "Define actual contact faces and connection method at all nine bearing feet.",
                "Specify plate, bearing-foot, standoff and frame materials with certificates or traceable properties.",
                "Define plate-to-standoff and standoff-to-frame bolts/welds, coordinates, preload, friction and installation tolerances.",
                "Replace base-rail proxies with actual cross-section, wall thickness, orientation, joints and support conditions.",
                "Define the plate solid/shell model including the full reducer relief, edge radii, holes and all other attachments/masses.",
                "Select contact, connector and support stiffness models; include separation/slip where physically possible.",
                "Approve a concurrent governing load case and the applicable dynamic/service/fatigue factors.",
            ],
        },
        "authorization": {"compute_standoff_reactions": False, "dimension_plate_or_standoffs": False, "run_plate_fea": False},
        "decision": "GEOMETRIC_SEATING_IS_CONFIRMED_BUT_LOAD_DISTRIBUTION_TO_FOUR_STANDOFFS_CANNOT_BE_CALCULATED_FROM_GEOMETRY_ALONE",
    }, csv_rows


if __name__ == "__main__":
    data, rows = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_v3_plate_standoff_load_transfer_v1.json").write_text(json.dumps(data, indent=2) + "\n")
    with (OUT / "tr24x5_v3_plate_standoff_load_transfer_v1.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    print(f"status={data['status']} feet={data['bearing_foot_contact_geometry']['count']} standoffs={data['standoff_and_base_rail_contact_geometry']['standoff_count']} scenarios={data['action_mapping']['base_concurrent_scenario_count']} action_rows={len(rows)}")
