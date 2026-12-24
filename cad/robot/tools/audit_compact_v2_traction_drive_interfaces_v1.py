#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the eight compact V2 traction-drive corner interfaces in Blender.

The audit is read-only. It uses native mesh bounds and component names from the
compact V2 presentation platform scene. It exposes missing shaft/hub continuity,
solid proxy hubs/wheels, unmodelled bearings/output coupling, and a packaging
conflict between a hypothetical continuous shaft and the current controller
block. It does not add dimensions to the design or authorize a drive layout.

Run from the repository root:
    blender -b -t 2 --python cad/robot/tools/audit_compact_v2_traction_drive_interfaces_v1.py
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend"
BUILDER_PATH = ROOT / "cad/robot/builders/build_robot_compact_v2.py"
OUTPUT_DIR = ROOT / "simulation/results/compact_v2_traction_drive_interface_audit_v1"
OUTPUT_JSON = OUTPUT_DIR / "compact_v2_traction_drive_interface_audit_v1.json"
OUTPUT_CSV = OUTPUT_DIR / "compact_v2_traction_drive_corner_inventory_v1.csv"
ROBOTS = ("Front", "Rear")
CORNER_BASE_INDICES = (8, 13, 18, 23)
COMPONENT_OFFSETS = {"wheel": 0, "hub": 1, "gearbox_envelope": 2, "controller_envelope": 3, "axle": 4}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def world_bounds_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lower = [round(min(float(point[i]) for point in points) * 1000.0, 6) for i in range(3)]
    upper = [round(max(float(point[i]) for point in points) * 1000.0, 6) for i in range(3)]
    return {
        "min_xyz_mm": lower,
        "max_xyz_mm": upper,
        "size_xyz_mm": [round(upper[i] - lower[i], 6) for i in range(3)],
        "center_xyz_mm": [round((upper[i] + lower[i]) / 2.0, 6) for i in range(3)],
    }


def interval_gap(a: list[float], b: list[float]) -> float:
    """Return positive separation, zero for touching, negative for overlap."""
    if a[1] < b[0]:
        return b[0] - a[1]
    if b[1] < a[0]:
        return a[0] - b[1]
    return -min(a[1], b[1]) + max(a[0], b[0])


def aabb_overlap_dimensions(a: dict[str, Any], b: dict[str, Any]) -> list[float]:
    return [
        round(max(0.0, min(a["max_xyz_mm"][i], b["max_xyz_mm"][i]) - max(a["min_xyz_mm"][i], b["min_xyz_mm"][i])), 6)
        for i in range(3)
    ]


def get_object(robot: str, base_index: int, offset: int) -> bpy.types.Object:
    name = f"{robot}_Compact_v2_Base_{base_index + offset:02d}"
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise KeyError(f"Missing compact V2 drive component: {name}")
    if obj.type != "MESH":
        raise TypeError(f"Expected a mesh for compact V2 component {name}, got {obj.type}")
    return obj


def main() -> None:
    if not SCENE_PATH.is_file() or not BUILDER_PATH.is_file():
        raise FileNotFoundError("Compact V2 source scene or builder is missing")
    builder_text = BUILDER_PATH.read_text(encoding="utf-8")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    bpy.context.view_layer.update()

    records: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    missing: list[str] = []
    for robot in ROBOTS:
        for base_index in CORNER_BASE_INDICES:
            objects = {
                category: get_object(robot, base_index, offset)
                for category, offset in COMPONENT_OFFSETS.items()
            }
            bounds = {category: world_bounds_mm(obj) for category, obj in objects.items()}
            wheel, hub, gearbox, controller, axle = (bounds[k] for k in ("wheel", "hub", "gearbox_envelope", "controller_envelope", "axle"))

            # Positive Y corners have an outer face in +Y; negative Y corners
            # have the mirrored geometry in -Y. Infer direction from hub center.
            side_sign = 1 if hub["center_xyz_mm"][1] > 0 else -1
            if side_sign > 0:
                axle_outboard_face = axle["max_xyz_mm"][1]
                axle_inboard_face = axle["min_xyz_mm"][1]
                hub_inboard_face = hub["min_xyz_mm"][1]
                gearbox_outboard_face = gearbox["max_xyz_mm"][1]
                controller_side_interval = [controller["min_xyz_mm"][1], controller["max_xyz_mm"][1]]
                candidate_shaft_interval = [gearbox_outboard_face - 13.0, hub["max_xyz_mm"][1]]
            else:
                axle_outboard_face = axle["min_xyz_mm"][1]
                axle_inboard_face = axle["max_xyz_mm"][1]
                hub_inboard_face = hub["max_xyz_mm"][1]
                gearbox_outboard_face = gearbox["min_xyz_mm"][1]
                controller_side_interval = [controller["min_xyz_mm"][1], controller["max_xyz_mm"][1]]
                candidate_shaft_interval = [hub["min_xyz_mm"][1], gearbox_outboard_face + 13.0]

            shaft_to_hub_axial_gap = abs(hub_inboard_face - axle_outboard_face)
            motor_case_to_axle_face_gap = abs(axle_inboard_face - gearbox_outboard_face)
            controller_shaft_gap_y = interval_gap(controller_side_interval, candidate_shaft_interval)
            controller_shaft_overlap = aabb_overlap_dimensions(
                controller,
                {
                    "min_xyz_mm": [axle["center_xyz_mm"][0] - axle["size_xyz_mm"][0] / 2.0, candidate_shaft_interval[0], axle["center_xyz_mm"][2] - axle["size_xyz_mm"][2] / 2.0],
                    "max_xyz_mm": [axle["center_xyz_mm"][0] + axle["size_xyz_mm"][0] / 2.0, candidate_shaft_interval[1], axle["center_xyz_mm"][2] + axle["size_xyz_mm"][2] / 2.0],
                },
            )
            concentricity_errors = {
                pair: {
                    "x_mm": round(bounds[pair]["center_xyz_mm"][0] - wheel["center_xyz_mm"][0], 6),
                    "z_mm": round(bounds[pair]["center_xyz_mm"][2] - wheel["center_xyz_mm"][2], 6),
                }
                for pair in ("hub", "axle", "gearbox_envelope", "controller_envelope")
            }
            checks = {
                "wheel_hub_share_xz_axis_within_0p01mm": abs(concentricity_errors["hub"]["x_mm"]) < 0.01 and abs(concentricity_errors["hub"]["z_mm"]) < 0.01,
                "wheel_axle_share_xz_axis_within_0p01mm": abs(concentricity_errors["axle"]["x_mm"]) < 0.01 and abs(concentricity_errors["axle"]["z_mm"]) < 0.01,
                "hub_is_inside_wheel_axial_bounds": hub["min_xyz_mm"][1] >= wheel["min_xyz_mm"][1] and hub["max_xyz_mm"][1] <= wheel["max_xyz_mm"][1],
                "axle_to_hub_gap_closed": shaft_to_hub_axial_gap <= 0.01,
                "controller_clear_of_continuous_shaft_candidate": not all(value > 0 for value in controller_shaft_overlap),
            }
            # The candidate shaft/controller overlap calculation is deliberately
            # conservative AABB, not an exact Boolean. Report raw dimensions.
            prefix = f"{robot.lower()}_corner_{base_index}"
            record = {
                "robot": robot,
                "corner_base_index": base_index,
                "corner_id": prefix,
                "side_sign_y": side_sign,
                "object_names": {key: obj.name for key, obj in objects.items()},
                "native_mesh_vertex_counts": {key: len(obj.data.vertices) for key, obj in objects.items()},
                "bounds_mm": bounds,
                "nominal_proxy_dimensions_mm": {
                    "wheel_outer_diameter": round(max(wheel["size_xyz_mm"][0], wheel["size_xyz_mm"][2]), 6),
                    "wheel_axial_width": wheel["size_xyz_mm"][1],
                    "hub_outer_diameter": round(max(hub["size_xyz_mm"][0], hub["size_xyz_mm"][2]), 6),
                    "hub_axial_width": hub["size_xyz_mm"][1],
                    "axle_diameter": round(max(axle["size_xyz_mm"][0], axle["size_xyz_mm"][2]), 6),
                    "axle_axial_length": axle["size_xyz_mm"][1],
                    "gearbox_envelope_xyz": gearbox["size_xyz_mm"],
                    "controller_envelope_xyz": controller["size_xyz_mm"],
                },
                "interface_diagnostics_mm": {
                    "existing_axle_to_hub_axial_gap": round(shaft_to_hub_axial_gap, 6),
                    "gearbox_to_axle_face_gap": round(motor_case_to_axle_face_gap, 6),
                    "hypothetical_continuous_shaft_bounds_y": [round(v, 6) for v in candidate_shaft_interval],
                    "hypothetical_shaft_controller_aabb_overlap_xyz": controller_shaft_overlap,
                    "hypothetical_shaft_controller_y_interval_gap": round(controller_shaft_gap_y, 6),
                    "controller_clearance_screen_status": "AABB_OVERLAP" if all(value > 0 for value in controller_shaft_overlap) else "NO_POSITIVE_VOLUME_AABB_OVERLAP",
                    "concentricity_errors_xz_mm": concentricity_errors,
                },
                "checks": checks,
                "all_interface_checks_passed": all(checks.values()),
                "engineering_status": "BLOCKED_MISSING_SHAFT_HUB_BORE_OUTPUT_BEARING_AND_RETENTION_DEFINITION",
            }
            records.append(record)
            rows.append({
                "robot": robot,
                "corner_id": prefix,
                "wheel_object": objects["wheel"].name,
                "hub_object": objects["hub"].name,
                "gearbox_envelope_object": objects["gearbox_envelope"].name,
                "controller_envelope_object": objects["controller_envelope"].name,
                "axle_object": objects["axle"].name,
                "wheel_od_mm": record["nominal_proxy_dimensions_mm"]["wheel_outer_diameter"],
                "wheel_width_mm": record["nominal_proxy_dimensions_mm"]["wheel_axial_width"],
                "hub_od_mm": record["nominal_proxy_dimensions_mm"]["hub_outer_diameter"],
                "hub_width_mm": record["nominal_proxy_dimensions_mm"]["hub_axial_width"],
                "axle_od_mm": record["nominal_proxy_dimensions_mm"]["axle_diameter"],
                "axle_length_mm": record["nominal_proxy_dimensions_mm"]["axle_axial_length"],
                "axle_to_hub_gap_mm": record["interface_diagnostics_mm"]["existing_axle_to_hub_axial_gap"],
                "gearbox_to_axle_gap_mm": record["interface_diagnostics_mm"]["gearbox_to_axle_face_gap"],
                "candidate_shaft_controller_aabb_overlap_mm": json.dumps(controller_shaft_overlap),
                "controller_clearance_screen_status": record["interface_diagnostics_mm"]["controller_clearance_screen_status"],
                "wheel_hub_axis_check": checks["wheel_hub_share_xz_axis_within_0p01mm"],
                "wheel_axle_axis_check": checks["wheel_axle_share_xz_axis_within_0p01mm"],
            })

    base_collection = bpy.data.collections.get("Compact_v2_Actual_Base_CAD")
    base_objects = list(base_collection.objects) if base_collection else []
    drive_component_names = {name for record in records for name in record["object_names"].values()}
    builder_has_generic_motor_envelopes = (
        'add_box(renderer,f"{prefix}_motor_gearbox_' in builder_text
        and 'add_box(renderer,f"{prefix}_motor_controller_' in builder_text
    )
    builder_uses_cube_source_for_boxes = "vtkCubeSource()" in builder_text
    builder_has_no_traction_motor_catalogue_reference = not any(
        token in builder_text for token in ("manufacturer_part_number", "motor_catalogue_reference", "traction_motor_model")
    )
    all_gap_values = [item["interface_diagnostics_mm"]["existing_axle_to_hub_axial_gap"] for item in records]
    all_controller_overlaps = [item["interface_diagnostics_mm"]["hypothetical_shaft_controller_aabb_overlap_xyz"] for item in records]
    consistent_gaps = len(all_gap_values) == 8 and all(abs(v - 31.0) < 0.01 for v in all_gap_values)
    controller_aabb_conflicts = sum(1 for overlap in all_controller_overlaps if all(component > 0 for component in overlap))

    findings = [
        "The two compact platforms contain eight traction-drive corner proxy groups; each group has one drive-wheel cylinder, one solid hub cylinder, one motor/gearbox envelope box, one controller envelope box and one short axle cylinder.",
        "The existing Ø22 x 46 mm axle proxy ends 31 mm before the inboard face of the Ø38 x 8 mm hub proxy at all eight corners. The current geometry therefore does not provide a continuous axle-to-hub path.",
        "A continuous shaft candidate spanning the gearbox output face to the hub outer face overlaps the current controller envelope in the conservative AABB screen at all corners; the controller packaging must be resolved before adding that shaft.",
        "The wheel and hub are modeled as solid cylinders, not as a bored wheel/rim and annular hub. No shaft bore, keyed/splined engagement, wheel bearing, gearbox output bearing, coupling, axial retention or fastener is present in the compact V2 builder.",
        "The motor/gearbox and controller are generic rectangular envelope proxies generated as boxes. No traction motor supplier/model, rated torque, speed, voltage, power, gear ratio, efficiency, thermal duty or braking spec is selected by the compact V2 builder.",
    ]
    report = {
        "case": "compact_v2_traction_drive_interface_audit_v1",
        "status": "BLOCKED_AXLE_TO_HUB_CONTINUITY_AND_CONTROLLER_PACKAGING" if consistent_gaps and controller_aabb_conflicts == 8 else "INCOMPLETE_OR_UNEXPECTED_TRACTION_GEOMETRY",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "source_scene_sha256": sha256_file(SCENE_PATH),
        "source_builder": str(BUILDER_PATH.relative_to(ROOT)),
        "source_builder_sha256": sha256_file(BUILDER_PATH),
        "units": "mm",
        "scope": "Read-only native mesh inventory and conservative AABB interface screen for the eight compact V2 traction-drive corners in the two-robot system.",
        "platform_base_actual_cad_collection_objects": len(base_objects),
        "traction_corner_count": len(records),
        "drive_component_object_count": len(drive_component_names),
        "builder_classification": {
            "motor_gearbox_created_as_box_envelope": builder_has_generic_motor_envelopes and builder_uses_cube_source_for_boxes,
            "motor_controller_created_as_box_envelope": builder_has_generic_motor_envelopes and builder_uses_cube_source_for_boxes,
            "traction_motor_catalogue_reference_present": not builder_has_no_traction_motor_catalogue_reference,
            "actual_motor_internal_geometry_present": False,
            "output_bearing_geometry_present": False,
            "wheel_bearing_geometry_present": False,
            "hub_bore_or_keyway_geometry_present": False,
            "axial_retention_geometry_present": False,
        },
        "system_summary": {
            "axle_to_hub_axial_gap_corner_count": sum(value > 0.01 for value in all_gap_values),
            "axle_to_hub_gap_min_mm": min(all_gap_values),
            "axle_to_hub_gap_max_mm": max(all_gap_values),
            "axle_to_hub_gap_consistent_at_31mm": consistent_gaps,
            "candidate_shaft_controller_aabb_conflict_corner_count": controller_aabb_conflicts,
        },
        "findings": findings,
        "corners": records,
        "all_current_interfaces_accepted": False,
        "authorizations": {
            "traction_motor_selected": False,
            "gear_ratio_selected": False,
            "wheel_hub_fit_accepted": False,
            "shaft_and_bearing_design_approved": False,
            "axial_retention_approved": False,
            "drive_torque_calculated_from_verified_loads": False,
            "braking_and_fail_safe_hold_approved": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "All values are read from the existing compact V2 Blender scene and builder assumptions; none are physical measurements or selected manufacturing dimensions.",
            "The hypothetical shaft overlap with the controller is a conservative AABB screen, not an exact Boolean collision result.",
            "The 31 mm gap is a geometric omission in the current scene, not a target shaft extension length or accepted repair.",
            "No material, fit class, shaft shoulder, output bearing, wheel bearing, coupling, spline/key, press fit, fastener, axial retention or motor specification is established.",
            "No traction torque, wheel force, motor current, thermal duty, brake capacity, stability, fatigue, FEA or physical test is part of this audit.",
        ],
        "next_step": "Resolve controller location and gearbox output/bearing interface, then define a measured or supplier-backed continuous axle/hub/wheel interface before generating a separate CAD scenario.",
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({
        "status": report["status"],
        "traction_corner_count": len(records),
        "axle_hub_gap_mm": all_gap_values,
        "candidate_controller_conflicts": controller_aabb_conflicts,
        "inventory": [{"corner": row["corner_id"], "axle_od": row["axle_od_mm"], "axle_length": row["axle_length_mm"], "gap": row["axle_to_hub_gap_mm"], "controller_conflict": row["controller_clearance_screen_status"]} for row in rows],
        "json": str(OUTPUT_JSON),
        "csv": str(OUTPUT_CSV),
    }, indent=2))


if __name__ == "__main__":
    main()
