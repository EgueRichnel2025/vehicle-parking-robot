#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build connection-interface geometry audit and 3D member-end demand envelopes.

The outputs define locations and load actions to be designed. They do not
dimension plates, welds, bolts, anchors, concrete, or connection capacities.
"""
from __future__ import annotations

import csv
import json
import math
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOLVER_PATH = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py"
CAD_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v1/tr24x5_dual_screw_bench_portal_concept_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_bench_joint_interfaces_v2"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = OUT_DIR / "tr24x5_bench_joint_interface_register_v2.json"
OUT_DEMANDS = OUT_DIR / "joint_demand_envelope_v2.csv"
OUT_GEOMETRY = OUT_DIR / "cad_fem_interface_gap_audit_v2.csv"

solver = runpy.run_path(str(SOLVER_PATH))

X_CENTRES = (-470.0, 470.0)
Y_CENTRES = (-270.0, 270.0)
Z_BASE_MEMBER_CENTRE = 35.0
Z_COLUMN_BASE_REFERENCE = 60.0
Z_FLOOR_REFERENCE = 5.0
Z_TOP_CENTRE = 1100.0
Z_COLUMN_BOTTOM_PHYSICAL = 60.0
Z_COLUMN_TOP_PHYSICAL = 1140.0
Z_FOOT_BOTTOM = 5.0
ANCHOR_MARKER_Y = (-275.0, 275.0)
ANCHOR_MARKER_Z = 27.0
EX_CASES = (-120.0, 0.0, 120.0)
EY_CASES = (-50.0, 0.0, 50.0)
LOAD_FACTORS = (1.0, 1.5, 2.0)

DOF_NAMES = ("Fx_N", "Fy_N", "Fz_N", "Mx_Nm", "My_Nm", "Mz_Nm")


def aabb(center, dims):
    return {
        "min_mm": [float(c - d / 2.0) for c, d in zip(center, dims)],
        "max_mm": [float(c + d / 2.0) for c, d in zip(center, dims)],
    }


def intersection(a, b):
    lo = [max(x, y) for x, y in zip(a["min_mm"], b["min_mm"])]
    hi = [min(x, y) for x, y in zip(a["max_mm"], b["max_mm"])]
    lengths = [max(0.0, y - x) for x, y in zip(lo, hi)]
    if any(v <= 0.0 for v in lengths):
        return {"min_mm": lo, "max_mm": hi, "overlap_dimensions_mm": lengths, "overlap_volume_mm3": 0.0}
    return {
        "min_mm": lo,
        "max_mm": hi,
        "overlap_dimensions_mm": lengths,
        "overlap_volume_mm3": lengths[0] * lengths[1] * lengths[2],
    }


def cad_geometry():
    columns = {
        "left": aabb((-470.0, 0.0, 600.0), (60.0, 60.0, 1080.0)),
        "right": aabb((470.0, 0.0, 600.0), (60.0, 60.0, 1080.0)),
    }
    crosshead = aabb((0.0, 0.0, 1100.0), (1000.0, 80.0, 80.0))
    base_y = {
        "left": aabb((-470.0, 0.0, 35.0), (50.0, 590.0, 50.0)),
        "right": aabb((470.0, 0.0, 35.0), (50.0, 590.0, 50.0)),
    }
    base_x = {
        "front": aabb((0.0, -270.0, 35.0), (1000.0, 50.0, 50.0)),
        "rear": aabb((0.0, 270.0, 35.0), (1000.0, 50.0, 50.0)),
    }
    foot_plate = {
        "left": aabb((-470.0, 0.0, 15.0), (160.0, 650.0, 20.0)),
        "right": aabb((470.0, 0.0, 15.0), (160.0, 650.0, 20.0)),
    }
    top_joints = {}
    base_joints = {}
    for side in ("left", "right"):
        top_joints[side] = intersection(columns[side], crosshead)
        base_joints[side] = intersection(columns[side], base_y[side])
    base_corners = {}
    for x_side in ("left", "right"):
        for y_side in ("front", "rear"):
            label = f"{y_side}_{x_side}"
            base_corners[label] = intersection(base_x[y_side], base_y[x_side])

    foot_overlap = {
        side: intersection(foot_plate[side], base_y[side])
        for side in ("left", "right")
    }
    return {
        "columns": columns,
        "crosshead": crosshead,
        "base_y": base_y,
        "base_x": base_x,
        "foot_plates": foot_plate,
        "top_joint_overlap": top_joints,
        "column_to_base_contact": base_joints,
        "base_corner_overlap": base_corners,
        "foot_plate_to_base_member_overlap": foot_overlap,
    }


def build_interface_registry():
    geom = cad_geometry()
    interfaces = []

    for side, x in (("left", -470.0), ("right", 470.0)):
        interfaces.append({
            "interface_id": f"TOP_{side.upper()}",
            "interface_type": "crosshead_to_column_rigid_node",
            "fem_node_xyz_mm": [x, 0.0, 1100.0],
            "connected_fem_member_roles": ["crosshead", "column"],
            "cad_overlap_envelope": geom["top_joint_overlap"][side],
            "cad_fem_mismatch": {
                "crosshead_centreline_matches_fem_node": True,
                "column_physical_top_z_mm": Z_COLUMN_TOP_PHYSICAL,
                "fem_node_z_mm": Z_TOP_CENTRE,
                "column_end_extension_above_fem_node_mm": Z_COLUMN_TOP_PHYSICAL - Z_TOP_CENTRE,
                "crosshead_physical_end_x_mm": x + (30.0 if side == "right" else -30.0),
                "crosshead_end_extension_beyond_column_axis_mm": 30.0,
            },
            "connection_definition": {
                "topology": "UNSELECTED",
                "plate_thickness_mm": None,
                "gusset_dimensions_mm": None,
                "stiffener_dimensions_mm": None,
                "weld_type_size_length": None,
                "bolt_diameter_grade_pattern": None,
            },
            "design_inputs_missing": [
                "actual member orientation and cut/fit-up detail",
                "end-plate/side-plate/gusset topology",
                "local wall reinforcement or diaphragm concept",
                "weld access, weld procedure and inspection class",
                "bolt layout and edge distances if bolted",
                "fabrication and erection tolerances",
            ],
        })

        interfaces.append({
            "interface_id": f"BASE_COLUMN_{side.upper()}",
            "interface_type": "column_to_transverse_base_member",
            "fem_node_xyz_mm": [x, 0.0, Z_COLUMN_BASE_REFERENCE],
            "physical_contact_plane_z_mm": Z_COLUMN_BOTTOM_PHYSICAL,
            "fem_to_physical_contact_vertical_offset_mm": Z_COLUMN_BOTTOM_PHYSICAL - Z_COLUMN_BASE_REFERENCE,
            "base_member_physical_centreline_z_mm": Z_BASE_MEMBER_CENTRE,
            "base_member_endpoint_rigid_offset_to_reference_mm": [0.0, 0.0, Z_BASE_MEMBER_CENTRE - Z_COLUMN_BASE_REFERENCE],
            "connected_fem_member_roles": ["column", "base_y_front_half", "base_y_rear_half"],
            "cad_contact_envelope": geom["column_to_base_contact"][side],
            "connection_definition": {
                "topology": "UNSELECTED",
                "base_plate_thickness_mm": None,
                "gusset_dimensions_mm": None,
                "weld_type_size_length": None,
                "bolt_diameter_grade_pattern": None,
            },
            "design_inputs_missing": [
                "column end preparation and bearing/contact detail",
                "base crossmember wall reinforcement",
                "base plate or direct weld topology",
                "weld/bolt specification and inspection",
                "local load introduction and wall crippling check",
            ],
        })

    for x_side, x in (("left", -470.0), ("right", 470.0)):
        for y_side, y in (("front", -270.0), ("rear", 270.0)):
            anchor_y = -275.0 if y_side == "front" else 275.0
            label = f"{y_side}_{x_side}"
            marker_bounds = aabb((x, anchor_y, ANCHOR_MARKER_Z), (20.0, 20.0, 5.0))
            base_member_bounds = geom["base_y"][x_side]
            marker_overlap = intersection(marker_bounds, base_member_bounds)
            marker_inside_member = all(
                marker_bounds["min_mm"][axis] >= base_member_bounds["min_mm"][axis]
                and marker_bounds["max_mm"][axis] <= base_member_bounds["max_mm"][axis]
                for axis in range(3)
            )
            interfaces.append({
                "interface_id": f"FOOT_{y_side.upper()}_{x_side.upper()}",
                "interface_type": "base_grillage_to_floor_anchor_zone",
                "fem_support_node_xyz_mm": [x, y, Z_FLOOR_REFERENCE],
                "physical_foot_plate_bottom_z_mm": Z_FOOT_BOTTOM,
                "fem_support_to_floor_vertical_offset_mm": Z_FOOT_BOTTOM - Z_FLOOR_REFERENCE,
                "base_member_physical_centreline_z_mm": Z_BASE_MEMBER_CENTRE,
                "base_member_endpoint_rigid_offset_from_floor_reference_mm": [0.0, 0.0, Z_BASE_MEMBER_CENTRE - Z_FLOOR_REFERENCE],
                "visual_anchor_marker_xyz_mm": [x, anchor_y, ANCHOR_MARKER_Z],
                "fem_support_to_visual_marker_offset_mm": [0.0, anchor_y - y, ANCHOR_MARKER_Z - Z_FLOOR_REFERENCE],
                "visual_anchor_marker_envelope": marker_bounds,
                "visual_anchor_marker_overlap_with_base_member": marker_overlap,
                "visual_anchor_marker_fully_inside_base_member_envelope": marker_inside_member,
                "foot_plate_dimensions_envelope_mm": [160.0, 650.0, 20.0],
                "base_member_overlap_envelope": geom["foot_plate_to_base_member_overlap"][x_side],
                "base_corner_overlap_envelope": geom["base_corner_overlap"][label],
                "connection_definition": {
                    "anchor_count": None,
                    "anchor_diameter_grade_embedment": None,
                    "hole_diameter_edge_distance_pattern": None,
                    "plate_thickness_mm": None,
                    "weld_type_size_length": None,
                    "grout_and_concrete_specification": None,
                },
                "design_inputs_missing": [
                    "actual floor/slab material and thickness",
                    "anchor type, embedment, spacing and edge distance",
                    "base plate contact and grout definition",
                    "tension/shear load path and prying action",
                    "concrete breakout, pull-out, pry-out and bearing checks",
                    "floor flatness and four-point contact/tolerance",
                ],
            })

    return {
        "status": "INTERFACE_GEOMETRY_AND_DEMAND_REGISTER_WITH_RIGID_OFFSETS_NO_CONNECTION_SIZING",
        "units": "mm",
        "space_frame_result": "simulation/results/tr24x5_bench_space_frame_v2/tr24x5_bench_space_frame_v2.json",
        "rigid_offsets_applied": [
            {"interface": "floor_support_to_base_x_end", "offsets_mm": [[-30.0, 0.0, 30.0], [30.0, 0.0, 30.0]], "meaning": "member-axis endpoints to floor reference nodes"},
            {"interface": "floor_support_to_base_y_end", "offsets_mm": [[0.0, -25.0, 30.0], [0.0, 25.0, 30.0]], "meaning": "member-axis endpoints to floor reference nodes"},
            {"interface": "base_member_to_column_base", "offsets_mm": [0.0, 0.0, -25.0], "meaning": "base member centroid line to column contact reference node"},
            {"interface": "column_top", "offsets_mm": [0.0, 0.0, 40.0], "meaning": "column physical end to crosshead-centreline reference node"},
            {"interface": "crosshead_ends", "offsets_mm": [[-30.0, 0.0, 0.0], [30.0, 0.0, 0.0]], "meaning": "physical crosshead endpoints to portal-axis reference nodes"}
        ],
        "geometry_sources": {
            "cad_builder": "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py",
            "space_frame_model": "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py",
        },
        "key_discrepancies": [
            {
                "id": "ANCHOR_MARKER_Y",
                "description": "Visual anchor markers are at Y=±275 mm while the floor reference nodes are at Y=±270 mm; marker locations remain illustrative and are not a designed anchor pattern.",
                "fem_y_mm": [-270.0, 270.0],
                "marker_y_mm": [-275.0, 275.0],
                "offset_mm": 5.0,
                "resolution": "redesign the anchor layout with a dimensioned plate and floor/anchor design; do not drill from the current visual markers",
            },
            {
                "id": "ANCHOR_MARKER_INSIDE_BASE_MEMBER",
                "description": "All four visual anchor markers are fully contained in the transverse base-member envelope; they are not holes and are obstructed by the member volume.",
                "marker_diameter_mm": 20.0,
                "marker_depth_mm": 5.0,
                "base_member_envelope_mm": [50.0, 590.0, 50.0],
                "marker_fully_inside_member": True,
                "resolution": "redesign and dimension the anchor pattern after defining foot plate, member clearance, anchor group and floor; do not drill at these marker coordinates",
            },
            {
                "id": "CROSSHEAD_CANDIDATE_SECTION_ENVELOPE",
                "description": "Not every analytical crosshead section candidate fits inside the existing 80x60 mm visual section envelope.",
                "cad_visual_envelope_mm": [80.0, 60.0],
                "candidate_sections": [x["name"] for x in solver["CROSSHEAD_CANDIDATES"]],
                "resolution": "keep sections as unselected sensitivities; update the CAD proxy if a larger profile is later selected",
            },
            {
                "id": "COLUMN_CANDIDATE_SECTION_ENVELOPE",
                "description": "Some analytical column section candidates exceed the existing 60x60 mm visual envelope.",
                "cad_visual_envelope_mm": [60.0, 60.0],
                "candidate_sections": [x["name"] for x in solver["COLUMN_CANDIDATES"]],
                "resolution": "keep sections as unselected sensitivities; update CAD geometry after profile selection",
            },
            {
                "id": "BASE_CANDIDATE_SECTION_ENVELOPE",
                "description": "Some analytical base section candidates exceed the existing 50x50 mm visual envelope.",
                "cad_visual_envelope_mm": [50.0, 50.0],
                "candidate_sections": [x["name"] for x in solver["BASE_CANDIDATES"]],
                "resolution": "keep sections as unselected sensitivities; update CAD geometry after profile selection",
            },
        ],
        "interfaces": interfaces,
        "not_defined": [
            "plate thicknesses or plan dimensions for load transfer",
            "gusset/stiffener sizes and placement",
            "weld type, throat, length, electrode or inspection requirements",
            "bolt/anchor diameters, grades, patterns, embedment or hole sizes",
            "steel grade certificates, concrete/floor specification or grout",
            "connection stiffness, slip, contact pressure or local failure capacities",
        ],
        "decision": "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING",
    }


def action_magnitude(vector):
    return math.sqrt(sum(float(v) ** 2 for v in vector))


def update_envelope(target, vector, case_meta):
    force = vector[:3]
    moment = vector[3:]
    fm = action_magnitude(force)
    mm = action_magnitude(moment)
    if fm > target["max_resultant_force_N"]:
        target["max_resultant_force_N"] = fm
        target["critical_force_case"] = case_meta
        target["critical_force_vector_global"] = vector
    if mm > target["max_resultant_moment_Nm"]:
        target["max_resultant_moment_Nm"] = mm
        target["critical_moment_case"] = case_meta
        target["critical_moment_vector_global"] = vector
    for i, name in enumerate(DOF_NAMES):
        value = abs(float(vector[i]))
        if value > target["max_abs_component"][name]:
            target["max_abs_component"][name] = value
            target["critical_component_case"][name] = case_meta


def new_demand():
    return {
        "max_resultant_force_N": 0.0,
        "max_resultant_moment_Nm": 0.0,
        "max_abs_component": {name: 0.0 for name in DOF_NAMES},
        "critical_force_case": None,
        "critical_moment_case": None,
        "critical_component_case": {name: None for name in DOF_NAMES},
        "critical_force_vector_global": None,
        "critical_moment_vector_global": None,
    }


def calculate_connection_demands():
    base_condition_values = ("fixed", "pinned")
    sections_cross = solver["CROSSHEAD_CANDIDATES"]
    sections_column = solver["COLUMN_CANDIDATES"]
    sections_base = solver["BASE_CANDIDATES"]
    force_ref = float(json.loads(
        (ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/tr24x5_dual_screw_bench_instrumentation_v1.json")
        .read_text(encoding="utf-8")
    )["model_envelope"]["maximum_external_payload_force_N"])

    internal_joint_xyz = {
        "TOP_LEFT": (-470.0, 0.0, 1100.0),
        "TOP_RIGHT": (470.0, 0.0, 1100.0),
        "BASE_COLUMN_LEFT": (-470.0, 0.0, 60.0),
        "BASE_COLUMN_RIGHT": (470.0, 0.0, 60.0),
    }
    joint_demand = {name: new_demand() for name in internal_joint_xyz}
    foot_demand = {
        name: {
            "max_resultant_force_N": 0.0,
            "max_resultant_moment_Nm": 0.0,
            "max_abs_component": {name: 0.0 for name in DOF_NAMES},
            "critical_force_case": None,
            "critical_moment_case": None,
            "critical_component_case": {name: None for name in DOF_NAMES},
            "critical_force_vector_global": None,
            "critical_moment_vector_global": None,
        }
        for name in ("front_left", "front_right", "rear_right", "rear_left")
    }

    detailed_rows = []
    case_count = 0
    for cross in sections_cross:
        for column in sections_column:
            for base in sections_base:
                for support in base_condition_values:
                    for ex in EX_CASES:
                        for ey in EY_CASES:
                            for factor in LOAD_FACTORS:
                                case_meta = {
                                    "crosshead": cross["name"],
                                    "column": column["name"],
                                    "base": base["name"],
                                    "base_condition": support,
                                    "eccentricity_x_mm": ex,
                                    "eccentricity_y_sensitivity_mm": ey,
                                    "load_multiplier": factor,
                                }
                                result = solver["solve_space_frame"](
                                    force_ref * factor, ex, support, cross, column, base,
                                    divisions=1, eccentricity_y_mm=ey,
                                )
                                case_count += 1
                                nodes = result["support_reactions"]

                                for interface_id, xyz in internal_joint_xyz.items():
                                    actions = []
                                    for element in result["element_end_actions_global"]:
                                        if tuple(round(v, 6) for v in element["start_node_xyz_mm"]) == tuple(round(v, 6) for v in xyz):
                                            actions.append((
                                                "start", element["role"],
                                                element["start_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"],
                                                element["start_physical_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"],
                                                element["start_element_end_xyz_mm"],
                                                element["start_rigid_offset_mm"],
                                            ))
                                        if tuple(round(v, 6) for v in element["end_node_xyz_mm"]) == tuple(round(v, 6) for v in xyz):
                                            actions.append((
                                                "end", element["role"],
                                                element["end_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"],
                                                element["end_physical_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"],
                                                element["end_element_end_xyz_mm"],
                                                element["end_rigid_offset_mm"],
                                            ))
                                    if not actions:
                                        raise RuntimeError(f"No member ends found at interface {interface_id}")
                                    for end_name, role, vector, physical_vector, physical_xyz, rigid_offset in actions:
                                        update_envelope(joint_demand[interface_id], vector, case_meta)
                                        detailed_rows.append({
                                            "case_index": case_count,
                                            "interface_id": interface_id,
                                            "member_role": role,
                                            "member_end": end_name,
                                            "reference_node_action_basis": "reference_node_wrench",
                                            **case_meta,
                                            **{name: vector[i] for i, name in enumerate(DOF_NAMES)},
                                            "physical_end_x_mm": physical_xyz[0],
                                            "physical_end_y_mm": physical_xyz[1],
                                            "physical_end_z_mm": physical_xyz[2],
                                            "rigid_offset_x_mm": rigid_offset[0],
                                            "rigid_offset_y_mm": rigid_offset[1],
                                            "rigid_offset_z_mm": rigid_offset[2],
                                            **{f"physical_{name}": physical_vector[i] for i, name in enumerate(DOF_NAMES)},
                                            "resultant_force_N": action_magnitude(vector[:3]),
                                            "resultant_moment_Nm": action_magnitude(vector[3:]),
                                            "physical_resultant_force_N": action_magnitude(physical_vector[:3]),
                                            "physical_resultant_moment_Nm": action_magnitude(physical_vector[3:]),
                                        })

                                for support_name, reaction in nodes.items():
                                    vector = list(reaction["reaction_force_N"]) + list(reaction["reaction_moment_Nm"])
                                    update_envelope(foot_demand[support_name], vector, case_meta)
                                    detailed_rows.append({
                                        "case_index": case_count,
                                        "interface_id": f"FOOT_{support_name.upper()}",
                                        "member_role": "support_reaction",
                                        "member_end": "support",
                                        "reference_node_action_basis": "floor_support_reaction",
                                        **case_meta,
                                        **{name: vector[i] for i, name in enumerate(DOF_NAMES)},
                                        "physical_end_x_mm": None,
                                        "physical_end_y_mm": None,
                                        "physical_end_z_mm": None,
                                        "rigid_offset_x_mm": None,
                                        "rigid_offset_y_mm": None,
                                        "rigid_offset_z_mm": None,
                                        **{f"physical_{name}": None for name in DOF_NAMES},
                                        "resultant_force_N": action_magnitude(vector[:3]),
                                        "resultant_moment_Nm": action_magnitude(vector[3:]),
                                        "physical_resultant_force_N": None,
                                        "physical_resultant_moment_Nm": None,
                                    })

    with OUT_DEMANDS.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(detailed_rows[0]))
        writer.writeheader()
        writer.writerows(detailed_rows)

    return {
        "case_count": case_count,
        "case_definition": {
            "crosshead_candidates": [x["name"] for x in sections_cross],
            "column_candidates": [x["name"] for x in sections_column],
            "base_candidates": [x["name"] for x in sections_base],
            "base_conditions": list(base_condition_values),
            "eccentricity_x_mm": list(EX_CASES),
            "eccentricity_y_sensitivity_mm": list(EY_CASES),
            "load_multipliers": list(LOAD_FACTORS),
            "base_force_N": force_ref,
        },
        "internal_joint_demand_envelopes": joint_demand,
        "floor_support_demand_envelopes": foot_demand,
        "detail_csv": str(OUT_DEMANDS.relative_to(ROOT)),
    }


def build_geometry_gap_rows(registry):
    rows = []
    for item in registry["key_discrepancies"]:
        values = {
            "gap_id": item["id"],
            "description": item["description"],
            "fem_z_mm": item.get("fem_z_mm"),
            "cad_contact_z_mm": item.get("cad_contact_z_mm"),
            "offset_mm": item.get("offset_mm"),
            "fem_y_mm": json.dumps(item.get("fem_y_mm")),
            "marker_y_mm": json.dumps(item.get("marker_y_mm")),
            "cad_end_x_mm": json.dumps(item.get("cad_end_x_mm")),
            "fem_joint_x_mm": json.dumps(item.get("fem_joint_x_mm")),
            "extension_each_end_mm": item.get("extension_each_end_mm"),
            "cad_visual_envelope_mm": json.dumps(item.get("cad_visual_envelope_mm")),
            "candidate_sections": json.dumps(item.get("candidate_sections")),
            "marker_fully_inside_member": item.get("marker_fully_inside_member"),
            "resolution": item["resolution"],
        }
        rows.append(values)
    with OUT_GEOMETRY.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    registry = build_interface_registry()
    registry["joint_demands"] = calculate_connection_demands()
    registry["geometry_gap_csv"] = str(OUT_GEOMETRY.relative_to(ROOT))
    gap_rows = build_geometry_gap_rows(registry)
    registry["geometry_gap_count"] = len(gap_rows)
    registry["status"] = "INTERFACE_GEOMETRY_AND_DEMAND_REGISTER_WITH_RIGID_OFFSETS_NO_CONNECTION_SIZING"
    OUT_JSON.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": registry["status"],
        "interfaces": len(registry["interfaces"]),
        "geometry_gaps": len(gap_rows),
        "load_cases": registry["joint_demands"]["case_count"],
        "demand_rows": sum(1 for _ in OUT_DEMANDS.open(encoding="utf-8")) - 1,
        "internal_joint_envelopes": {
            name: {
                "max_force_N": round(value["max_resultant_force_N"], 1),
                "max_moment_Nm": round(value["max_resultant_moment_Nm"], 1),
            }
            for name, value in registry["joint_demands"]["internal_joint_demand_envelopes"].items()
        },
        "foot_envelopes": {
            name: {
                "max_force_N": round(value["max_resultant_force_N"], 1),
                "max_moment_Nm": round(value["max_resultant_moment_Nm"], 1),
            }
            for name, value in registry["joint_demands"]["floor_support_demand_envelopes"].items()
        },
        "decision": registry["decision"],
        "outputs": [str(OUT_JSON), str(OUT_DEMANDS), str(OUT_GEOMETRY)],
    }, indent=2))


if __name__ == "__main__":
    main()
