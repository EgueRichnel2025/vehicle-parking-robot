#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and validate static Mecanum-to-frame packaging, excluding arm motion.

The validator checks the native Blender variant after reopening it. It compares
wheel/drive candidates against the fixed chassis, hollow rails, access covers,
power-module envelopes, end ties and generic drive envelopes. Shaft/gearbox
engagement is separated and counted as an intended scenario interface.

The animated arms and vehicle-underbody proxies are deliberately reported as
separate dynamic integration gates; they are not silently counted as static
frame geometry. This script provides no strength, bearing, torque or release.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_rail_support_study_v1.blend"
BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_rail_support_study_v1.json"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_rail_support_study_v1_validation.json"
OUTPUT_PAIRS = ROOT / "simulation/results/compact_v2_mecanum_rail_support_validation_v1/compact_v2_mecanum_rail_support_interference_pairs_v1.csv"
CANDIDATE_ROLES = {
    "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY",
    "HOLLOW_BARREL_MECANUM_ROLLER_PROXY",
    "MECANUM_SIDE_PLATE_PROXY",
    "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
    "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
}


def bounds_mm(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        [min(float(point[i]) for point in points) * 1000.0 for i in range(3)],
        [max(float(point[i]) for point in points) * 1000.0 for i in range(3)],
    )


def aabb_overlap_mm(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> list[float]:
    return [max(0.0, min(a[1][i], b[1][i]) - max(a[0][i], b[0][i])) for i in range(3)]


def aabb_surface_gap_mm(a: bpy.types.Object, b: bpy.types.Object) -> float:
    ab, bb = bounds_mm(a), bounds_mm(b)
    gaps = []
    for axis in range(3):
        if ab[1][axis] < bb[0][axis]:
            gaps.append(bb[0][axis] - ab[1][axis])
        elif bb[1][axis] < ab[0][axis]:
            gaps.append(ab[0][axis] - bb[1][axis])
        else:
            gaps.append(0.0)
    return sum(value * value for value in gaps) ** 0.5


def exact_intersection_mm3(a: bpy.types.Object, b: bpy.types.Object) -> float:
    temporary = bpy.data.objects.new("_TEMP_RAIL_SUPPORT_INTERSECTION", a.data.copy())
    bpy.context.scene.collection.objects.link(temporary)
    temporary.matrix_world = a.matrix_world.copy()
    modifier = temporary.modifiers.new("_TEMP_EXACT_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.context.view_layer.objects.active = temporary
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean intersection failed: {a.name} / {b.name}")
    bm = bmesh.new()
    bm.from_mesh(temporary.data)
    local_volume = abs(float(bm.calc_volume(signed=True)))
    bm.free()
    volume = local_volume * abs(float(temporary.matrix_world.to_3x3().determinant())) * 1e9
    mesh = temporary.data
    bpy.data.objects.remove(temporary, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def mesh_quality(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    boundary = sum(len(edge.link_faces) == 1 for edge in bm.edges)
    loose = sum(len(edge.link_faces) == 0 for edge in bm.edges)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    adjacency = {vert.index: {edge.other_vert(vert).index for edge in vert.link_edges} for vert in bm.verts}
    seen: set[int] = set()
    components = 0
    for start in range(len(bm.verts)):
        if start in seen:
            continue
        components += 1
        seen.add(start)
        stack = [start]
        while stack:
            current = stack.pop()
            for neighbour in adjacency[current]:
                if neighbour not in seen:
                    seen.add(neighbour)
                    stack.append(neighbour)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(obj.matrix_world.to_3x3().determinant())) * 1e9
    result = {
        "vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
        "boundary_edges": boundary, "loose_edges": loose, "non_manifold_edges": nonmanifold,
        "connected_components": components, "volume_mm3": volume,
        "closed_manifold": boundary == 0 and loose == 0 and nonmanifold == 0,
        "single_component": components == 1, "positive_volume": volume > 0.0,
    }
    bm.free()
    return result


def main() -> None:
    if not SCENE_PATH.is_file() or not BUILD_REPORT.is_file():
        raise FileNotFoundError("Build the hollow-rail study before validation")
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    bpy.context.view_layer.update()

    collection = bpy.data.collections.get("05 | Hollow side-rail and axle-guide packaging study")
    if collection is None:
        raise KeyError("Hollow rail support collection missing")
    candidates = [obj for obj in bpy.data.objects if obj.type == "MESH"
                  and obj.get("study_status") == "PACKAGING_STUDY_ONLY_NOT_RELEASED"
                  and obj.get("topology_role") in CANDIDATE_ROLES]
    rails = [obj for obj in collection.objects if obj.type == "MESH" and obj.get("topology_role") == "HOLLOW_SIDE_RAIL_WITH_TWO_AXLE_BORE_STATIONS"]
    sleeves = [obj for obj in collection.objects if obj.type == "MESH" and obj.get("topology_role") == "PLAIN_GUIDE_SLEEVE_PROXY_NOT_A_SELECTED_BEARING"]
    covers = [obj for obj in collection.objects if obj.type == "MESH" and obj.get("topology_role") == "REMOVABLE_POWER_MODULE_ACCESS_COVER_PROXY"]
    modules = [obj for obj in collection.objects if obj.type == "MESH" and obj.get("topology_role") == "INTERNAL_POWER_MODULE_ENVELOPE_REFERENCE"]
    ties = [obj for obj in bpy.data.objects if obj.type == "MESH" and ("_Compact_v2_Base_06" in obj.name or "_Compact_v2_Base_07" in obj.name) and not obj.hide_get()]
    gearboxes = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith("GEARBOX_ENVELOPE | ") and not obj.hide_get()]
    controllers = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith("CONTROLLER_ENVELOPE | ") and not obj.hide_get()]
    fixed_obstructions = list({obj.name: obj for obj in rails + covers + modules + ties + gearboxes + controllers}.values())

    candidate_pairs = []
    interference_pairs = []
    intended_engagements = []
    for candidate in candidates:
        for obstruction in fixed_obstructions:
            overlap = aabb_overlap_mm(bounds_mm(candidate), bounds_mm(obstruction))
            if not all(value > 1e-8 for value in overlap):
                continue
            volume = exact_intersection_mm3(candidate, obstruction)
            expected = candidate.get("topology_role") == "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY" and obstruction.name.startswith("GEARBOX_ENVELOPE | ")
            record = {
                "candidate_object": candidate.name,
                "candidate_role": candidate.get("topology_role"),
                "obstruction_object": obstruction.name,
                "obstruction_role": obstruction.get("topology_role"),
                "aabb_overlap_xyz_mm": [round(value, 6) for value in overlap],
                "exact_intersection_mm3": round(volume, 9),
                "classification": "INTENDED_GEARBOX_OUTPUT_ENGAGEMENT" if expected else ("FRAME_INTERFERENCE" if volume > 1e-6 else "AABB_FALSE_POSITIVE_OR_TANGENCY"),
            }
            candidate_pairs.append(record)
            if expected:
                intended_engagements.append(record)
            elif volume > 1e-6:
                interference_pairs.append(record)

    rail_quality = {obj.name: mesh_quality(obj) for obj in rails}
    sleeve_quality = {obj.name: mesh_quality(obj) for obj in sleeves}

    shaft_rail = []
    shaft_sleeve = []
    sleeve_rail = []
    pin_rail = []
    flange_rail = []
    for shaft in [obj for obj in candidates if obj.get("topology_role") == "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY"]:
        robot = "Front" if "| Front |" in shaft.name else "Rear"
        idx = int(shaft.name.rsplit("|", 1)[-1].strip())
        side = "LEFT" if idx in (8, 18) else "RIGHT"
        rail = next(obj for obj in rails if obj.name == f"HOLLOW_SIDE_RAIL | {robot} | {side}")
        shaft_rail.append({"shaft": shaft.name, "rail": rail.name, "intersection_mm3": exact_intersection_mm3(shaft, rail)})
        shaft_x = (bounds_mm(shaft)[0][0] + bounds_mm(shaft)[1][0]) / 2.0
        side_sign = 1 if side == "LEFT" else -1
        robot_sleeves = []
        for sleeve in sleeves:
            parts = [part.strip() for part in sleeve.name.split("|")]
            if len(parts) < 5 or parts[1] != robot or int(parts[2]) != side_sign:
                continue
            sleeve_box = bounds_mm(sleeve)
            sleeve_x = (sleeve_box[0][0] + sleeve_box[1][0]) / 2.0
            if abs(sleeve_x - shaft_x) < 0.02:
                robot_sleeves.append(sleeve)
        for sleeve in robot_sleeves:
            shaft_sleeve.append({"shaft": shaft.name, "sleeve": sleeve.name, "intersection_mm3": exact_intersection_mm3(shaft, sleeve)})

    for sleeve in sleeves:
        parts = [part.strip() for part in sleeve.name.split("|")]
        robot, side_sign = parts[1], int(parts[2])
        side = "LEFT" if side_sign > 0 else "RIGHT"
        rail = next(obj for obj in rails if obj.name == f"HOLLOW_SIDE_RAIL | {robot} | {side}")
        sleeve_rail.append({"sleeve": sleeve.name, "rail": rail.name, "intersection_mm3": exact_intersection_mm3(sleeve, rail)})

    for pin in [obj for obj in candidates if obj.get("topology_role") == "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION"]:
        robot = "Front" if "| Front |" in pin.name else "Rear"
        wheel_position = pin.name.split("|")[-2].strip()
        side = "LEFT" if wheel_position.endswith("left") else "RIGHT"
        rail = next(obj for obj in rails if obj.name == f"HOLLOW_SIDE_RAIL | {robot} | {side}")
        pin_rail.append({"pin": pin.name, "rail": rail.name, "surface_gap_mm": round(aabb_surface_gap_mm(pin, rail), 6), "intersection_mm3": exact_intersection_mm3(pin, rail), "pin_length_mm": pin.get("pin_length_mm")})

    for flange in [obj for obj in candidates if obj.get("topology_role") == "MECANUM_SIDE_PLATE_PROXY"]:
        parts = [part.strip() for part in flange.name.split("|")]
        robot, wheel_position = parts[1], parts[2]
        side = "LEFT" if wheel_position.endswith("left") else "RIGHT"
        rail = next(obj for obj in rails if obj.name == f"HOLLOW_SIDE_RAIL | {robot} | {side}")
        flange_rail.append({"flange": flange.name, "wheel_position": wheel_position, "rail": rail.name, "surface_gap_mm": round(aabb_surface_gap_mm(flange, rail), 6), "intersection_mm3": exact_intersection_mm3(flange, rail)})

    # Confirm each power module envelope is inside the rail's hollow cross-section.
    module_fit = []
    for module in modules:
        robot = "Front" if "| Front |" in module.name else "Rear"
        side = "LEFT" if module.name.endswith("| 1") else "RIGHT"
        rail = next(obj for obj in rails if obj.name == f"HOLLOW_SIDE_RAIL | {robot} | {side}")
        mb, rb = bounds_mm(module), bounds_mm(rail)
        # Cavity limits exclude 3mm side walls and 3mm top/bottom walls.
        cavity = ([rb[0][0] + 3.0, rb[0][1] + 3.0, rb[0][2] + 3.0], [rb[1][0] - 3.0, rb[1][1] - 3.0, rb[1][2] - 3.0])
        gaps = [min(mb[0][i] - cavity[0][i], cavity[1][i] - mb[1][i]) for i in range(3)]
        module_fit.append({"module": module.name, "rail": rail.name, "cavity_clearance_min_xyz_mm": [round(x, 6) for x in gaps], "inside_cavity": all(x >= 0 for x in gaps)})

    arm_collection = bpy.data.collections.get("Compact_v2_Animated_Arm_Proxies")
    arm_mesh_count = sum(obj.type == "MESH" and not obj.hide_get() for obj in arm_collection.objects) if arm_collection else 0
    source_rails_preserved = all(bpy.data.objects.get(item["source_rail_name"]) is not None and bpy.data.objects[item["source_rail_name"]].hide_get() for item in build["system"]["rail_records"])
    checks = {
        "four_hollow_side_rails_present": len(rails) == 4,
        "sixteen_plain_guide_sleeves_present": len(sleeves) == 16,
        "four_top_access_covers_present": len(covers) == 4,
        "four_power_module_envelopes_present": len(modules) == 4,
        "four_end_ties_retained": len(ties) == 4,
        "eight_robot_wheel_positions_present": len({(obj.get("robot"), obj.get("wheel_position")) for obj in candidates if obj.get("wheel_position") is not None}) == 8,
        "seventy_two_roller_axle_pins_trimmed": len([obj for obj in candidates if obj.get("topology_role") == "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION" and abs(float(obj.get("pin_end_trim_each_side_mm", 0)) - 1.2) < 1e-6]) == 72,
        "four_rails_closed_manifold_single_component": all(x["closed_manifold"] and x["single_component"] and x["positive_volume"] for x in rail_quality.values()),
        "sixteen_sleeves_closed_manifold_single_component": all(x["closed_manifold"] and x["single_component"] and x["positive_volume"] for x in sleeve_quality.values()),
        "all_shaft_rail_intersections_zero": all(x["intersection_mm3"] < 1e-6 for x in shaft_rail),
        "sixteen_sleeves_are_checked_against_rails": len(sleeve_rail) == 16,
        "all_sleeve_rail_intersections_zero": len(sleeve_rail) == 16 and all(x["intersection_mm3"] < 1e-6 for x in sleeve_rail),
        "sixteen_shaft_sleeve_pairs_are_checked": len(shaft_sleeve) == 16,
        "all_shaft_sleeve_intersections_zero": len(shaft_sleeve) == 16 and all(x["intersection_mm3"] < 1e-6 for x in shaft_sleeve),
        "all_pin_rail_intersections_zero": all(x["intersection_mm3"] < 1e-6 for x in pin_rail),
        "all_pin_rail_surface_gaps_at_least_0p8mm": min((x["surface_gap_mm"] for x in pin_rail), default=0) >= 0.8,
        "all_side_plate_rail_intersections_zero": all(x["intersection_mm3"] < 1e-6 for x in flange_rail),
        "all_side_plate_rail_surface_gaps_positive": all(x["surface_gap_mm"] > 0 for x in flange_rail),
        "all_power_modules_inside_rail_cavity": all(x["inside_cavity"] for x in module_fit),
        "no_unintended_static_interferences": len(interference_pairs) == 0,
        "eight_shaft_gearbox_engagements_present": len(intended_engagements) == 8 and all(x["exact_intersection_mm3"] > 0 for x in intended_engagements),
        "source_rails_preserved_hidden": source_rails_preserved,
    }
    passed = all(checks.values())
    report = {
        "case": "compact_v2_mecanum_rail_support_study_v1_validation",
        "status": "STATIC_FRAME_PACKAGING_SCREEN_PASSED_DYNAMIC_ARM_INTEGRATION_REMAINS_OPEN" if passed else "STATIC_FRAME_PACKAGING_HAS_REMAINING_INTERFERENCES",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "units": "mm",
        "inventory": {
            "wheel_drive_candidate_meshes": len(candidates), "hollow_rails": len(rails),
            "guide_sleeves": len(sleeves), "top_covers": len(covers), "power_modules": len(modules),
            "end_ties": len(ties), "gearboxes": len(gearboxes), "controllers": len(controllers),
            "animated_arm_meshes_excluded_from_static_screen": arm_mesh_count,
        },
        "rail_quality": rail_quality,
        "guide_sleeve_quality": sleeve_quality,
        "targeted_interfaces": {
            "shaft_to_rail": shaft_rail, "shaft_to_guide_sleeve": shaft_sleeve,
            "guide_sleeve_to_rail": sleeve_rail, "roller_pin_to_rail": pin_rail, "side_plate_to_rail": flange_rail,
            "power_module_to_cavity": module_fit,
        },
        "static_pair_audit": {
            "exact_pair_count": len(candidate_pairs), "unintended_interference_count": len(interference_pairs),
            "intended_gearbox_engagement_count": len(intended_engagements),
            "unintended_interferences": interference_pairs,
            "intended_gearbox_engagements": intended_engagements,
            "pair_records": candidate_pairs,
        },
        "checks": checks,
        "all_checks_passed": passed,
        "dynamic_integration_status": "NOT_VALIDATED_BY_THIS_STATIC_SCREEN; the arm animation is reviewed separately because its deployed poses can intersect the drive wheel envelopes.",
        "limitations": [
            "Rail offset 4mm, section 560x40x53mm, 3mm walls, bore Ø30mm and sleeve dimensions are packaging assumptions, not measured or structurally selected values.",
            "Guide sleeves are plain bushing proxies, not selected rolling bearings. Load capacity, fit, temperature, wear and lubrication are not established.",
            "Pin tips are inset to create static clearance but no shoulder, circlip, nut, peening or other positive axial retention is defined.",
            "Power modules are still solid envelopes. Brackets, cables, cooling, sealing and maintenance access are not designed.",
            "Shaft engagement is into a generic gearbox envelope; there is no selected reducer, output bearing or coupling.",
            "The arm proxies are excluded from this static screen; their swept movement against the eight wheel modules remains an open integration blocker.",
            "No strength, load path, weld/bolt design, materials, fatigue, FEA, prototype test, loaded movement or fabrication release is established.",
        ],
        "authorizations": {"rail_design_approved": False, "bearing_selected": False, "positive_pin_retention_approved": False,
            "shaft_output_interface_approved": False, "arm_deployment_sweep_approved": False,
            "fea_authorized": False, "loaded_motion_authorized": False, "manufacturing_release_authorized": False},
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PAIRS.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_PAIRS.open("w", newline="", encoding="utf-8") as output:
        fields = list(candidate_pairs[0]) if candidate_pairs else ["candidate_object", "candidate_role", "obstruction_object", "obstruction_role", "aabb_overlap_xyz_mm", "exact_intersection_mm3", "classification"]
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(candidate_pairs)
    print(json.dumps({
        "status": report["status"], "inventory": report["inventory"],
        "checks": checks,
        "minimum_pin_rail_gap_mm": min((x["surface_gap_mm"] for x in pin_rail), default=None),
        "minimum_flange_rail_gap_mm": min((x["surface_gap_mm"] for x in flange_rail), default=None),
        "static_interferences": len(interference_pairs), "expected_gearbox_engagements": len(intended_engagements),
        "validation_report": str(OUTPUT_REPORT),
    }, indent=2))
    if not passed:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
