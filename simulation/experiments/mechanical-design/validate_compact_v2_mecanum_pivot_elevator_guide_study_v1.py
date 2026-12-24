#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and screen the twin-guide 47mm pivot-elevator packaging study.

Checks native mesh topology, guide/screw passages, rail/base interfaces, stop
collars, and a full 181-frame AABB sweep against the Mecanum drive and the
underbody proxy set. Exact Boolean volumes are used for selected static/key
interfaces. This is a geometry screen only, not a mechanical qualification.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_elevator_guide_study_v1.blend"
BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_elevator_guide_study_v1.json"
UNDERBODY_REPORT = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_elevator_guide_study_v1_validation.json"
OUTPUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_pivot_elevator_guide_validation_v1/pivot_elevator_clearance_sweep_v1.csv"
COLLECTION_NAME = "08 | Pivot elevator guided carriage packaging study"
DRIVE_ROLES = {
    "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY", "HOLLOW_BARREL_MECANUM_ROLLER_PROXY",
    "MECANUM_SIDE_PLATE_PROXY", "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
    "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
}
ROLES = {
    "rail": "HOLLOW_SIDE_RAIL_WITH_TWO_AXLE_BORE_STATIONS",
    "base": "FIXED_GUIDE_MAST_BASE_PLATE_PROXY",
    "anchor": "INTERNAL_GUIDE_MAST_ANCHOR_PLATE_PROXY",
    "rod": "FIXED_VERTICAL_GUIDE_ROD_PROXY",
    "screw": "VERTICAL_LEAD_SCREW_PROXY_NO_THREAD_OR_DRIVE",
    "collar": "AXIAL_TRAVEL_STOP_COLLAR_PROXY",
    "yoke": "MONOLITHIC_MOVING_CARRIAGE_YOKE_PROXY",
}
KEYFRAMES = (1, 11, 51, 96, 111, 126, 166, 176, 181)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bounds_mm(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return ([min(float(p[i]) for p in points) * 1000.0 for i in range(3)],
            [max(float(p[i]) for p in points) * 1000.0 for i in range(3)])


def aabb_gap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> float:
    gaps = []
    for axis in range(3):
        if a[1][axis] < b[0][axis]: gaps.append(b[0][axis] - a[1][axis])
        elif b[1][axis] < a[0][axis]: gaps.append(a[0][axis] - b[1][axis])
        else: gaps.append(0.0)
    return sum(x*x for x in gaps) ** 0.5


def aabb_overlap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> bool:
    return all(a[0][i] < b[1][i] - 1e-8 and b[0][i] < a[1][i] - 1e-8 for i in range(3))


def mesh_quality(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.normal_update()
    boundary = sum(len(e.link_faces) == 1 for e in bm.edges)
    loose = sum(len(e.link_faces) == 0 for e in bm.edges)
    nonmanifold = sum(not e.is_manifold for e in bm.edges)
    adjacency = {v.index: {e.other_vert(v).index for e in v.link_edges} for v in bm.verts}
    seen: set[int] = set(); components = 0
    for start in range(len(bm.verts)):
        if start in seen: continue
        components += 1; seen.add(start); stack = [start]
        while stack:
            cur = stack.pop()
            for nxt in adjacency[cur]:
                if nxt not in seen: seen.add(nxt); stack.append(nxt)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(obj.matrix_world.to_3x3().determinant())) * 1e9
    result = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
              "boundary_edges": boundary, "loose_edges": loose, "non_manifold_edges": nonmanifold,
              "connected_components": components, "volume_mm3": volume,
              "closed_manifold": boundary == 0 and loose == 0 and nonmanifold == 0,
              "single_component": components == 1, "positive_volume": volume > 0.0}
    bm.free(); return result


def exact_intersection_mm3(a: bpy.types.Object, b: bpy.types.Object) -> float:
    temp = bpy.data.objects.new("_TEMP_PIVOT_ELEVATOR_INTERSECTION", a.data.copy())
    bpy.context.scene.collection.objects.link(temp); temp.matrix_world = a.matrix_world.copy()
    mod = temp.modifiers.new("_TEMP_EXACT_INTERSECTION", "BOOLEAN")
    mod.operation = "INTERSECT"; mod.solver = "EXACT"; mod.object = b
    bpy.context.view_layer.objects.active = temp; bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=mod.name)
    if "FINISHED" not in result:
        mesh = temp.data; bpy.data.objects.remove(temp, do_unlink=True)
        if mesh.users == 0: bpy.data.meshes.remove(mesh)
        raise RuntimeError(f"Boolean intersection failed: {a.name} / {b.name}")
    bm = bmesh.new(); bm.from_mesh(temp.data)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(temp.matrix_world.to_3x3().determinant())) * 1e9
    bm.free(); mesh = temp.data; bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0: bpy.data.meshes.remove(mesh)
    return volume


def underbody_bounds(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8")); result = []
    for comp in data["component_models"]:
        shape = comp.get("shape")
        if shape == "tube":
            pts, r = comp["centerline"], float(comp["radius_mm"])
            lo = [min(p[i] for p in pts) - r for i in range(3)]
            hi = [max(p[i] for p in pts) + r for i in range(3)]
        elif shape == "ellipsoid":
            lo = [comp["center"][i] - comp["radii"][i] for i in range(3)]
            hi = [comp["center"][i] + comp["radii"][i] for i in range(3)]
        elif shape == "box":
            bd = comp["bounds"]; lo = [bd[0], bd[2], bd[4]]; hi = [bd[1], bd[3], bd[5]]
        else: continue
        result.append({"id": comp["id"], "fitment": comp.get("oem_fitment_status", "unresolved"),
                       "bounds": ([-hi[0], -hi[1], lo[2]], [-lo[0], -lo[1], hi[2]])})
    return result


def main() -> None:
    for path in (SCENE_PATH, BUILD_REPORT, UNDERBODY_REPORT):
        if not path.is_file(): raise FileNotFoundError(path)
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    if sha256(SCENE_PATH) != build["output_scene_sha256"]:
        raise RuntimeError("Scene SHA-256 does not match the independent build report")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH)); scene = bpy.context.scene
    coll = bpy.data.collections.get(COLLECTION_NAME)
    if coll is None: raise KeyError(f"Missing collection: {COLLECTION_NAME}")
    parts = {key: [o for o in coll.objects if o.type == "MESH" and o.get("topology_role") == role]
             for key, role in ROLES.items()}
    # Rails are intentionally preserved in the preceding hollow-rail collection.
    parts["rail"] = [o for o in bpy.data.objects if o.type == "MESH" and o.get("topology_role") == ROLES["rail"]]
    expected = {"rail": 4, "base": 8, "anchor": 8, "rod": 16, "screw": 8, "collar": 32, "yoke": 8}
    inventory_ok = {key: len(parts[key]) == count for key, count in expected.items()}
    if not all(inventory_ok.values()):
        raise RuntimeError(f"Elevator inventory mismatch: { {k: len(v) for k,v in parts.items()} }")

    drive = [o for o in bpy.data.objects if o.type == "MESH" and o.get("topology_role") in DRIVE_ROLES]
    if len(drive) != 176: raise RuntimeError(f"Expected 176 Mecanum drive meshes, found {len(drive)}")
    rails = parts["rail"]
    by_name = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
    underbody = underbody_bounds(UNDERBODY_REPORT)
    quality = {key: {o.name: mesh_quality(o) for o in values} for key, values in parts.items()}
    topology_ok = all(item["closed_manifold"] and item["single_component"] and item["positive_volume"]
                      for group in quality.values() for item in group.values())

    exact_pairs: list[dict[str, Any]] = []
    def record(a: bpy.types.Object, b: bpy.types.Object, label: str) -> None:
        vol = exact_intersection_mm3(a, b)
        gap = aabb_gap(bounds_mm(a), bounds_mm(b))
        exact_pairs.append({"interface": label, "object_a": a.name, "object_b": b.name,
                            "intersection_mm3": round(vol, 9), "aabb_surface_gap_mm": round(gap, 6),
                            "clear": vol < 0.01})

    # Aperture/rod coaxial interfaces: exact volume must remain zero.
    for rail in rails:
        robot_side = rail.name.split("|")
        robot, side = robot_side[1].strip(), robot_side[2].strip()
        for rod in parts["rod"]:
            if f"| {robot} |" in rod.name and ("sy+1" in rod.name if side == "LEFT" else "sy-1" in rod.name):
                record(rail, rod, "rail_to_guide_rod_bore")
        for screw in parts["screw"]:
            if f"| {robot} |" in screw.name and ("sy+1" in screw.name if side == "LEFT" else "sy-1" in screw.name):
                record(rail, screw, "rail_to_lead_screw_bore")
    for key in ("base", "anchor"):
        for plate in parts[key]:
            module_id = plate.name.split("|", 1)[1].strip()
            for rod in parts["rod"]:
                if module_id in rod.name: record(plate, rod, f"{key}_plate_to_guide_rod_bore")
            for screw in parts["screw"]:
                if module_id in screw.name: record(plate, screw, f"{key}_plate_to_lead_screw_bore")

    # Fixed plates are seated against the rail roof/cavity without cutting into it.
    module_by_yoke = {m["moving_yoke"]: m for m in build["system"]["modules"]}
    for module in build["system"]["modules"]:
        rail = by_name[module["rail_name"]]
        record(by_name[module["base_plate"]], rail, "base_plate_to_rail_roof")
        record(by_name[module["internal_anchor_plate"]], rail, "internal_anchor_plate_to_rail_cavity")

    # Guide rods remain inside the stop-collar bores; all travel-stop rings are
    # open around their rods, not fused to them.
    for collar in parts["collar"]:
        rod_label = collar.name.split("STOP_COLLAR_")[-1].split(" | ")[0]
        module_id = collar.name.split("|", 1)[1].strip()
        rod = next(o for o in parts["rod"] if module_id in o.name and f"_{rod_label} |" in o.name)
        record(collar, rod, "travel_stop_collar_to_guide_rod_bore")

    # Keyframe checks: moving yoke bores pass over rods/screw; riser web stays
    # within both the rail-roof and fixed-base-plate slots; collars bound travel.
    keyframe_interface_rows = []
    for frame in (1, 11, 96, 181):
        scene.frame_set(frame); bpy.context.view_layer.update()
        for yoke in parts["yoke"]:
            module = module_by_yoke[yoke.name]
            for rod_name in module["guide_rods"]:
                record(yoke, by_name[rod_name], f"yoke_to_guide_rod_bore_frame_{frame}")
            record(yoke, by_name[module["lead_screw"]], f"yoke_to_lead_screw_bore_frame_{frame}")
            rail = by_name[module["rail_name"]]
            base = by_name[module["base_plate"]]
            record(yoke, rail, f"riser_web_to_rail_slot_frame_{frame}")
            record(yoke, base, f"riser_web_to_base_slot_frame_{frame}")

    # Confirm the two lower collars touch the stowed yoke at frames 1/181 and
    # the two upper collars touch it at the raised stop (frame 11), without overlap.
    for frame, stop_token in ((1, "LOWER_STOP"), (11, "UPPER_STOP"), (181, "LOWER_STOP")):
        scene.frame_set(frame); bpy.context.view_layer.update()
        for yoke in parts["yoke"]:
            module = module_by_yoke[yoke.name]
            for collar_name in module["stop_collars"]:
                if stop_token in collar_name:
                    record(yoke, by_name[collar_name], f"stop_collar_to_yoke_{stop_token.lower()}_frame_{frame}")

    # Full animation AABB screen against the 176 wheel-drive meshes and the
    # reconstructed underbody obstacle envelopes.
    fixed_support = parts["base"] + parts["anchor"] + parts["rod"] + parts["screw"] + parts["collar"]
    fixed_support_bounds = [(o, bounds_mm(o)) for o in fixed_support]
    drive_bounds = [(o, bounds_mm(o)) for o in drive]
    frame_rows = []; total_yoke_drive = 0; total_yoke_underbody = 0
    total_fixed_drive = 0; total_fixed_underbody = 0
    min_yoke_drive = float("inf"); min_yoke_underbody = float("inf")
    min_fixed_drive = float("inf"); min_fixed_underbody = float("inf")
    worst = {"yoke_drive": None, "yoke_underbody": None, "fixed_drive": None, "fixed_underbody": None}
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame); bpy.context.view_layer.update()
        yoke_bounds = [(o, bounds_mm(o)) for o in parts["yoke"]]
        ydrive = []; yunder = []; fdrive = []; funder = []
        for obj, obox in yoke_bounds:
            for drive_obj, dbox in drive_bounds:
                gap = aabb_gap(obox, dbox)
                if gap < min_yoke_drive:
                    min_yoke_drive = gap; worst["yoke_drive"] = {"frame": frame, "a": obj.name, "b": drive_obj.name, "gap_mm": gap}
                if aabb_overlap(obox, dbox): ydrive.append((obj.name, drive_obj.name))
            for obstacle in underbody:
                gap = aabb_gap(obox, obstacle["bounds"])
                if gap < min_yoke_underbody:
                    min_yoke_underbody = gap; worst["yoke_underbody"] = {"frame": frame, "a": obj.name, "b": obstacle["id"], "gap_mm": gap}
                if aabb_overlap(obox, obstacle["bounds"]): yunder.append((obj.name, obstacle["id"]))
        if frame == 1:
            for obj, obox in fixed_support_bounds:
                for drive_obj, dbox in drive_bounds:
                    gap = aabb_gap(obox, dbox)
                    if gap < min_fixed_drive:
                        min_fixed_drive = gap; worst["fixed_drive"] = {"a": obj.name, "b": drive_obj.name, "gap_mm": gap}
                    if aabb_overlap(obox, dbox):
                        fdrive.append((obj.name, drive_obj.name))
                        record(obj, drive_obj, "fixed_support_to_drive_aabb_candidate")
                for obstacle in underbody:
                    gap = aabb_gap(obox, obstacle["bounds"])
                    if gap < min_fixed_underbody:
                        min_fixed_underbody = gap; worst["fixed_underbody"] = {"a": obj.name, "b": obstacle["id"], "gap_mm": gap}
                    if aabb_overlap(obox, obstacle["bounds"]): funder.append((obj.name, obstacle["id"]))
            total_fixed_drive += len(fdrive); total_fixed_underbody += len(funder)
        total_yoke_drive += len(ydrive); total_yoke_underbody += len(yunder)
        frame_rows.append({"frame": frame, "yoke_drive_aabb_pairs": len(ydrive),
                           "yoke_underbody_aabb_pairs": len(yunder),
                           "minimum_yoke_drive_aabb_gap_mm": round(min((aabb_gap(b, d) for _, b in yoke_bounds for _, d in drive_bounds), default=float("inf")), 6),
                           "minimum_yoke_underbody_aabb_gap_mm": round(min((aabb_gap(b, u["bounds"]) for _, b in yoke_bounds for u in underbody), default=float("inf")), 6)})

    exact_clear = all(row["clear"] for row in exact_pairs)
    checks = {
        "inventory_counts_match_eight_complete_elevator_modules": all(inventory_ok.values()),
        "all_84_rail_and_elevator_meshes_closed_manifold_single_component": topology_ok and sum(expected.values()) == 84,
        "all_24_rail_rod_and_screw_aperture_interfaces_exactly_clear": all(row["clear"] for row in exact_pairs if row["interface"].startswith("rail_to_")) and sum(row["interface"].startswith("rail_to_") for row in exact_pairs) == 24,
        "all_48_fixed_plate_rod_and_screw_aperture_interfaces_exactly_clear": all(row["clear"] for row in exact_pairs if row["interface"] in {"base_plate_to_guide_rod_bore", "base_plate_to_lead_screw_bore", "anchor_plate_to_guide_rod_bore", "anchor_plate_to_lead_screw_bore"}) and sum(row["interface"] in {"base_plate_to_guide_rod_bore", "base_plate_to_lead_screw_bore", "anchor_plate_to_guide_rod_bore", "anchor_plate_to_lead_screw_bore"} for row in exact_pairs) == 48,
        "all_32_stop_collar_guide_rod_interfaces_exactly_clear": all(row["clear"] for row in exact_pairs if row["interface"] == "travel_stop_collar_to_guide_rod_bore") and sum(row["interface"] == "travel_stop_collar_to_guide_rod_bore" for row in exact_pairs) == 32,
        "all_16_fixed_plates_clear_of_rail_solids_within_boolean_tolerance": all(row["clear"] for row in exact_pairs if row["interface"] in {"base_plate_to_rail_roof", "internal_anchor_plate_to_rail_cavity"}) and sum(row["interface"] in {"base_plate_to_rail_roof", "internal_anchor_plate_to_rail_cavity"} for row in exact_pairs) == 16,
        "all_160_keyframe_yoke_guide_screw_and_riser_interfaces_exactly_clear": all(row["clear"] for row in exact_pairs if row["interface"].startswith(("yoke_to_guide_rod_bore_", "yoke_to_lead_screw_bore_", "riser_web_to_"))) and sum(row["interface"].startswith(("yoke_to_guide_rod_bore_", "yoke_to_lead_screw_bore_", "riser_web_to_")) for row in exact_pairs) == 160,
        "all_48_upper_and_lower_travel_stop_contacts_are_tangent_within_boolean_tolerance": all(row["clear"] and row["aabb_surface_gap_mm"] <= 1e-5 for row in exact_pairs if row["interface"].startswith("stop_collar_to_yoke_")) and sum(row["interface"].startswith("stop_collar_to_yoke_") for row in exact_pairs) == 48,
        "all_181_frames_yoke_to_drive_aabb_clear": total_yoke_drive == 0,
        "all_181_frames_yoke_to_underbody_aabb_clear": total_yoke_underbody == 0,
        "fixed_support_drive_aabb_candidates_have_zero_exact_intersection": all(row["clear"] for row in exact_pairs if row["interface"] == "fixed_support_to_drive_aabb_candidate") and sum(row["interface"] == "fixed_support_to_drive_aabb_candidate" for row in exact_pairs) == total_fixed_drive,
        "fixed_guides_to_underbody_aabb_clear": total_fixed_underbody == 0,
        "all_build_authorizations_remain_false": all(value is False for value in build["authorizations"].values()),
    }
    checks["all_328_exact_interface_pairs_screened"] = len(exact_pairs) == 328
    passed = all(checks.values())
    report = {
        "case": "compact_v2_mecanum_pivot_elevator_guide_study_v1_validation",
        "status": "REOPENED_GUIDED_ELEVATOR_GEOMETRY_SCREEN_PASSED_STUDY_ONLY" if passed else "GUIDED_ELEVATOR_HAS_REMAINING_GEOMETRY_OR_CLEARANCE_FAILURES",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)), "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "source_scene_sha256": sha256(SCENE_PATH), "units": "mm",
        "inventory": {"mecanum_drive_meshes": len(drive), "underbody_aabb_obstacles": len(underbody),
                      "sampled_frames": len(frame_rows), **{key: len(value) for key, value in parts.items()}},
        "topology_quality": quality,
        "exact_interface_pairs": exact_pairs,
        "boolean_volume_numerical_tolerance_mm3": 0.01,
        "dynamic_summary": {"yoke_drive_aabb_pairs_all_frames": total_yoke_drive,
                            "yoke_underbody_aabb_pairs_all_frames": total_yoke_underbody,
                            "fixed_support_drive_aabb_pairs": total_fixed_drive,
                            "fixed_support_drive_exact_positive_pairs": sum(row["interface"] == "fixed_support_to_drive_aabb_candidate" and not row["clear"] for row in exact_pairs),
                            "fixed_support_underbody_aabb_pairs": total_fixed_underbody,
                            "minimum_yoke_drive_aabb_gap_mm": min_yoke_drive,
                            "minimum_yoke_underbody_aabb_gap_mm": min_yoke_underbody,
                            "minimum_fixed_support_drive_aabb_gap_mm": min_fixed_drive,
                            "minimum_fixed_support_underbody_aabb_gap_mm": min_fixed_underbody,
                            "worst_pairs": worst},
        "checks": checks, "all_checks_passed": passed,
        "limitations": [
            "The 112x34mm plates, Ø12 rods at 68mm spacing, Ø12 screw proxy and 0.3mm radial gaps are packaging assumptions, not load-selected engineering dimensions.",
            "AABB checks are conservative bounding-box screens; a clear result is not a continuous exact-surface collision proof.",
            "Underbody obstacle bounds are reconstructed from an incomplete, partly assumed vehicle fitment report and are not OEM-certified keep-out zones.",
            "The guide rods have no selected linear bushings or bearings; friction, wear, fit, lubrication and side-load capability are unknown.",
            "The lead screw has no thread, pitch, nut, motor, reducer, thrust bearings, brake or anti-backdrive design.",
            "The collars are unretained travel-stop proxies, not positive locks. No deployed-position mechanical lock is defined.",
            "Rail slots and internal anchor plates have no reinforcement, weld/bolt details, stress or fatigue calculation; the yaw bearing and arm load path remain undefined.",
            "No measured load cases, structural FEA, stability, loaded motion, vehicle lifting, prototype testing or fabrication release is established.",
        ],
        "authorizations": {"guide_rods_or_bearings_approved": False, "lead_screw_drive_approved": False,
                           "rail_reinforcement_approved": False, "positive_lock_approved": False,
                           "structural_design_approved": False, "fea_authorized": False,
                           "loaded_motion_authorized": False, "vehicle_lifting_authorized": False,
                           "manufacturing_release_authorized": False},
    }
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True); OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(frame_rows[0])); writer.writeheader(); writer.writerows(frame_rows)
    print(json.dumps({"status": report["status"], "inventory": report["inventory"],
                      "checks": checks, "dynamic_summary": report["dynamic_summary"],
                      "exact_interface_pair_count": len(exact_pairs),
                      "failed_exact_interfaces": [x for x in exact_pairs if not x["clear"]][:20],
                      "validation_report": str(OUTPUT_REPORT)}, indent=2))
    if not passed: raise SystemExit(2)


if __name__ == "__main__": main()
