#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen local side-plate wall thickness under Mecanum key-mortise mouth reliefs."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_relief_local_plate_thickness_v1.json"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
MORTISE_SIDE_CLEARANCE_MM = 0.15
ROOT_FILLET_RADIUS_MM = 0.402
RELIEF_DEPTH_MM = ROOT_FILLET_RADIUS_MM
MIN_EXPLORATORY_RESIDUAL_FLOOR_MM = 0.15
THICKNESS_THRESHOLD_MM = RELIEF_DEPTH_MM + MIN_EXPLORATORY_RESIDUAL_FLOOR_MM
PLATE_THICKNESS_REFERENCE_MM = 3.0
FACE_SAMPLE_OFFSET_MM = 0.05
FACE_SAMPLE_DEPTH_MM = 0.15
FAR_SIDE_RAY_LIMIT_MM = 4.0
OTHER_SITE_SAMPLE_PITCH_MM = 0.10
SITE3_SAMPLE_PITCH_MM = 0.025
SITE3_CLIPBACK_TRIALS_MM = (0.0, 0.10, 0.85)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def point_in_polygon(x, y, polygon):
    inside = False
    previous = len(polygon) - 1
    for current in range(len(polygon)):
        x0, y0 = polygon[current]
        x1, y1 = polygon[previous]
        if ((y0 > y) != (y1 > y)) and x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-30) + x0:
            inside = not inside
        previous = current
    return inside


def rectangle_polygon(half_r, half_t):
    return [(-half_r, -half_t), (half_r, -half_t), (half_r, half_t), (-half_r, half_t)]


def clip_rectangle_corner(half_r, half_t, cutback_mm, corner_index):
    corners = rectangle_polygon(half_r, half_t)
    corner = corners[corner_index]
    previous = corners[(corner_index - 1) % 4]
    following = corners[(corner_index + 1) % 4]

    def point_toward(point):
        fraction = cutback_mm / math.dist(corner, point)
        return (corner[0] + (point[0] - corner[0]) * fraction,
                corner[1] + (point[1] - corner[1]) * fraction)

    polygon = []
    for index, point in enumerate(corners):
        if index == corner_index:
            polygon.extend((point_toward(previous), point_toward(following)))
        else:
            polygon.append(point)
    return polygon


def relief_area_samples(polygon, main_half_r, main_half_t, pitch_mm):
    min_r = min(point[0] for point in polygon)
    max_r = max(point[0] for point in polygon)
    min_t = min(point[1] for point in polygon)
    max_t = max(point[1] for point in polygon)
    n_r = max(1, math.ceil((max_r - min_r) / pitch_mm))
    n_t = max(1, math.ceil((max_t - min_t) / pitch_mm))
    points = []
    for i in range(n_r + 1):
        dr = min_r + (max_r - min_r) * i / n_r
        for j in range(n_t + 1):
            dt = min_t + (max_t - min_t) * j / n_t
            if point_in_polygon(dr, dt, polygon) and not (
                abs(dr) <= main_half_r + 1e-9 and abs(dt) <= main_half_t + 1e-9
            ):
                points.append((dr, dt))
    for start, end in zip(polygon, polygon[1:] + polygon[:1]):
        count = max(1, math.ceil(math.dist(start, end) / pitch_mm))
        for index in range(count + 1):
            fraction = index / count
            dr = start[0] + (end[0] - start[0]) * fraction
            dt = start[1] + (end[1] - start[1]) * fraction
            if not (abs(dr) <= main_half_r + 1e-9 and abs(dt) <= main_half_t + 1e-9):
                points.append((dr, dt))
    return list(dict.fromkeys(points))


def face_supported(tree, x_mm, z_mm, side, interface_y_mm):
    if side == "LEFT":
        start_y = interface_y_mm - FACE_SAMPLE_OFFSET_MM
        direction = (0.0, 1.0, 0.0)
    else:
        start_y = interface_y_mm + FACE_SAMPLE_OFFSET_MM
        direction = (0.0, -1.0, 0.0)
    hit, _normal, _index, _distance = tree.ray_cast(
        Vector((x_mm / 1000.0, start_y / 1000.0, z_mm / 1000.0)),
        Vector(direction),
        FACE_SAMPLE_DEPTH_MM / 1000.0,
    )
    return hit is not None


def local_plate_thickness(tree, x_mm, z_mm, side, interface_y_mm):
    if side == "LEFT":
        start_y = interface_y_mm + PLATE_THICKNESS_REFERENCE_MM
        direction = (0.0, -1.0, 0.0)
    else:
        start_y = interface_y_mm - PLATE_THICKNESS_REFERENCE_MM
        direction = (0.0, 1.0, 0.0)
    _hit, _normal, _index, distance = tree.ray_cast(
        Vector((x_mm / 1000.0, start_y / 1000.0, z_mm / 1000.0)),
        Vector(direction),
        FAR_SIDE_RAY_LIMIT_MM / 1000.0,
    )
    if distance is None:
        return None
    return max(0.0, PLATE_THICKNESS_REFERENCE_MM - distance * 1000.0)


def measure_polygon(tree, site, side, interface_y, polygon, pitch):
    angle = math.radians(float(site["key_angle_deg"]))
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
    main_half_r = KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM
    main_half_t = KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM
    points = relief_area_samples(polygon, main_half_r, main_half_t, pitch)
    minimum = float("inf")
    min_point = None
    below_depth = 0
    below_floor_threshold = 0
    missing_support = 0
    no_far_surface = 0
    for dr, dt in points:
        x = cx + dr * ux + dt * tx
        z = cz + dr * uz + dt * tz
        if not face_supported(tree, x, z, side, interface_y):
            missing_support += 1
        thickness = local_plate_thickness(tree, x, z, side, interface_y)
        if thickness is None:
            no_far_surface += 1
            thickness_value = 0.0
        else:
            thickness_value = thickness
        if thickness_value < minimum:
            minimum = thickness_value
            min_point = {"radial_local_mm": dr, "tangential_local_mm": dt, "x_mm": x, "z_mm": z}
        if thickness_value <= RELIEF_DEPTH_MM:
            below_depth += 1
        if thickness_value < THICKNESS_THRESHOLD_MM:
            below_floor_threshold += 1
    if not points:
        raise RuntimeError("Relief polygon unexpectedly has no sample points outside the main mortise")
    return {
        "sample_pitch_mm": pitch,
        "samples": len(points),
        "minimum_local_plate_thickness_mm": minimum,
        "minimum_remaining_floor_after_relief_mm": minimum - RELIEF_DEPTH_MM,
        "minimum_thickness_sample_local_point": min_point,
        "samples_at_or_below_relief_depth": below_depth,
        "samples_below_relief_depth_plus_0_15mm_floor": below_floor_threshold,
        "face_support_missing_samples": missing_support,
        "far_side_surface_missing_samples": no_far_surface,
        "sampled_no_breakthrough": below_depth == 0 and no_far_surface == 0,
        "sampled_floor_at_least_0_15mm": below_floor_threshold == 0 and no_far_surface == 0,
    }


def main():
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_hash_before = sha256(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    plates = {}
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name.split("|")[0].strip() == PLATE_PREFIX:
            plates[identity(obj)] = obj
    if len(plates) != 16:
        raise RuntimeError(f"Expected 16 side plates, found {len(plates)}")

    interface_rows = []
    for interface in source["interfaces"]:
        key = (interface["robot_end"], interface["wheel_position"], interface["face_side"])
        plate = plates[key]
        tree = BVHTree.FromObject(plate, depsgraph)
        interface_y = float(interface["interface_plane_local_y_mm"])
        site_rows = []
        for site in interface["sites"]:
            radius = ROOT_FILLET_RADIUS_MM
            half_r = KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + radius
            half_t = KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + radius
            rectangle = rectangle_polygon(half_r, half_t)
            pitch = SITE3_SAMPLE_PITCH_MM if int(site["site_index"]) == 3 else OTHER_SITE_SAMPLE_PITCH_MM
            baseline = measure_polygon(tree, site, key[2], interface_y, rectangle, pitch)
            site_row = {"site_index": int(site["site_index"]), "baseline_rectangular_relief": baseline}
            if int(site["site_index"]) == 3:
                corner_index = int(site.get("local_relief_unsupported_corner_index", -1))
                # Determine the face-opening corner directly from the four relief-envelope corners.
                if corner_index not in range(4):
                    angle = math.radians(float(site["key_angle_deg"]))
                    ux, uz = math.cos(angle), math.sin(angle)
                    tx, tz = -uz, ux
                    cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
                    unsupported = []
                    for index, (dr, dt) in enumerate(rectangle):
                        x = cx + dr * ux + dt * tx
                        z = cz + dr * uz + dt * tz
                        if not face_supported(tree, x, z, key[2], interface_y):
                            unsupported.append(index)
                    if len(unsupported) != 1:
                        raise RuntimeError(f"{key} site 3: expected one unsupported mouth corner, found {unsupported}")
                    corner_index = unsupported[0]
                trials = []
                for cutback in SITE3_CLIPBACK_TRIALS_MM:
                    polygon = rectangle if cutback == 0 else clip_rectangle_corner(half_r, half_t, cutback, corner_index)
                    measured = measure_polygon(tree, site, key[2], interface_y, polygon, pitch)
                    trials.append({"corner_index": corner_index, "corner_cutback_mm": cutback, **measured})
                site_row["site3_corner_clipback_trials"] = trials
            site_rows.append(site_row)
        interface_rows.append({
            "robot_end": key[0], "wheel_position": key[1], "face_side": key[2],
            "side_plate": plate.name,
            "interface_plane_local_y_mm": interface_y,
            "sites": site_rows,
        })
        print(f"[{len(interface_rows):02d}/16] {key}: measured 9 relief envelopes", flush=True)

    source_hash_after = sha256(SCENE)
    summary = {}
    for site_index in range(1, 10):
        rows = [site["baseline_rectangular_relief"] for interface in interface_rows for site in interface["sites"] if site["site_index"] == site_index]
        summary[str(site_index)] = {
            "interface_sites": len(rows),
            "minimum_local_plate_thickness_mm": min(row["minimum_local_plate_thickness_mm"] for row in rows),
            "sites_with_sampled_breakthrough_risk": sum(not row["sampled_no_breakthrough"] for row in rows),
            "sites_below_0_15mm_residual_floor_screen": sum(not row["sampled_floor_at_least_0_15mm"] for row in rows),
            "samples_at_or_below_relief_depth": sum(row["samples_at_or_below_relief_depth"] for row in rows),
            "samples_below_relief_depth_plus_0_15mm_floor": sum(row["samples_below_relief_depth_plus_0_15mm_floor"] for row in rows),
        }
    site3_trials = {}
    for cutback in SITE3_CLIPBACK_TRIALS_MM:
        trials = [trial for interface in interface_rows for site in interface["sites"] if site["site_index"] == 3 for trial in site["site3_corner_clipback_trials"] if abs(trial["corner_cutback_mm"] - cutback) < 1e-9]
        site3_trials[f"{cutback:.2f}"] = {
            "interface_sites": len(trials),
            "minimum_local_plate_thickness_mm": min(row["minimum_local_plate_thickness_mm"] for row in trials),
            "sites_with_sampled_breakthrough_risk": sum(not row["sampled_no_breakthrough"] for row in trials),
            "sites_below_0_15mm_residual_floor_screen": sum(not row["sampled_floor_at_least_0_15mm"] for row in trials),
            "samples_at_or_below_relief_depth": sum(row["samples_at_or_below_relief_depth"] for row in trials),
            "samples_below_relief_depth_plus_0_15mm_floor": sum(row["samples_below_relief_depth_plus_0_15mm_floor"] for row in trials),
        }
    all_baselines = [site["baseline_rectangular_relief"] for interface in interface_rows for site in interface["sites"]]
    report = {
        "audit": "compact_v2_mecanum_relief_local_plate_thickness_v1",
        "status": "R0_402_DEPTH_RELIEF_LOCAL_WALL_THICKNESS_SCREEN_FAILED_NOT_STRUCTURAL",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "source_scene_unchanged": source_hash_before == source_hash_after,
        "source_interface_report": str(SOURCE_REPORT.relative_to(ROOT)),
        "geometry": {
            "root_fillet_radius_mm": ROOT_FILLET_RADIUS_MM,
            "mortise_mouth_radial_length_mm": 2 * half_r,
            "mortise_mouth_tangential_width_mm": 2 * half_t,
            "relief_depth_mm": RELIEF_DEPTH_MM,
            "minimum_exploratory_residual_floor_mm": MIN_EXPLORATORY_RESIDUAL_FLOOR_MM,
            "local_wall_thickness_threshold_mm": THICKNESS_THRESHOLD_MM,
            "main_mortise_radial_length_mm": KEY_RADIAL_LENGTH_MM + 2 * MORTISE_SIDE_CLEARANCE_MM,
            "main_mortise_tangential_width_mm": KEY_TANGENTIAL_WIDTH_MM + 2 * MORTISE_SIDE_CLEARANCE_MM,
        },
        "method": {
            "thickness_definition": "Distance from the mating face plane to the first opposing side-plate surface along the global Y axis, ray-cast from 3.0 mm beyond the interface plane.",
            "left_face_ray_direction": "from interface_y + 3.0 mm toward -Y",
            "right_face_ray_direction": "from interface_y - 3.0 mm toward +Y",
            "region": "expanded mouth polygon minus the unchanged main mortise rectangle; includes area grid and polygon boundary samples",
            "site_sample_pitch_mm": {"sites_1_2_4_5_6_7_8_9": OTHER_SITE_SAMPLE_PITCH_MM, "site_3": SITE3_SAMPLE_PITCH_MM},
            "site3_corner_trials_mm": list(SITE3_CLIPBACK_TRIALS_MM),
            "site3_corner_index_detection": "single unsupported corner among the four enlarged-mouth rectangle vertices on the original mating face",
            "floor_threshold_basis": "exploratory screen only: relief depth plus 0.15 mm residual material; not a structural allowable or fabrication rule",
        },
        "summary_by_site_index": summary,
        "site3_corner_clipback_trials_summary": site3_trials,
        "counts": {
            "interfaces": len(interface_rows),
            "site_interface_pairs": sum(len(row["sites"]) for row in interface_rows),
            "rectangular_relief_samples": sum(row["samples"] for row in all_baselines),
            "rectangular_reliefs_with_sampled_breakthrough_risk": sum(not row["sampled_no_breakthrough"] for row in all_baselines),
            "rectangular_reliefs_below_0_15mm_residual_floor_screen": sum(not row["sampled_floor_at_least_0_15mm"] for row in all_baselines),
        },
        "interfaces": interface_rows,
        "authorizations": {
            "local_wall_thickness_validated_for_all_reliefs": all(row["sampled_floor_at_least_0_15mm"] for row in all_baselines),
            "all_relief_floors_preserved": False,
            "root_stress_validated": False,
            "joint_strength_validated": False,
            "fatigue_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "This is a ray-cast geometry screen on the nominal CAD mesh, not physical metrology or a certified minimum-wall measurement.",
            "Area and boundary sampling are discrete; unsampled local minima may exist.",
            "The 0.15 mm residual floor is an analyst-selected screening margin, not a validated strength or manufacturing requirement.",
            "The 0.85 mm site-3 corner clipback is a diagnostic trial only; its diagonal crosses the main-mortise corner envelope and no tongue/mortise interference test has been completed.",
            "The audit does not compute stresses, contact pressure, fatigue, fastener load sharing, or structural capacity.",
            "No structural, manufacturing, or loaded-operation release is authorized.",
        ],
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "counts": report["counts"],
                      "summary_by_site_index": summary, "site3_clipback_trials": site3_trials,
                      "source_scene_unchanged": report["source_scene_unchanged"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
