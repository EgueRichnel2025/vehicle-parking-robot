#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sweep matched Mecanum root-fillet / mortise-mouth radii against local plate wall thickness."""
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
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_root_radius_local_wall_thickness_sweep_v1.json"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
FASTENER_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER"
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
KEY_PITCH_RADIUS_MM = 35.0
MORTISE_SIDE_CLEARANCE_MM = 0.15
FASTENER_COUNTERBORE_RADIUS_MM = 4.2
PLATE_OUTER_RADIUS_MM = 43.7
PLATE_CENTRAL_BORE_RADIUS_MM = 19.1
MIN_COUNTERBORE_TO_MOUTH_GAP_MM = 1.0
MIN_OUTER_LIGAMENT_MM = 2.0
MIN_INNER_LIGAMENT_MM = 2.0
PLATE_THICKNESS_REFERENCE_MM = 3.0
FAR_SIDE_RAY_LIMIT_MM = 4.0
FACE_SAMPLE_OFFSET_MM = 0.05
FACE_SAMPLE_DEPTH_MM = 0.15
SAMPLE_PITCH_MM = 0.025
MIN_EXPLORATORY_RESIDUAL_FLOOR_MM = 0.15
RADII_MM = (0.15, 0.175, 0.20)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def point_to_rectangle_gap_mm(cx, cz, angle_deg, radial_length, tangential_width, px, pz):
    angle = math.radians(angle_deg)
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    dx, dz = px - cx, pz - cz
    dr = dx * ux + dz * uz
    dt = dx * tx + dz * tz
    outside_r = max(abs(dr) - radial_length / 2, 0.0)
    outside_t = max(abs(dt) - tangential_width / 2, 0.0)
    return math.hypot(outside_r, outside_t)


def point_in_rectangle(dr, dt, half_r, half_t):
    return abs(dr) <= half_r + 1e-9 and abs(dt) <= half_t + 1e-9


def face_supported(tree, x_mm, z_mm, side, interface_y_mm):
    if side == "LEFT":
        start_y, direction = interface_y_mm - FACE_SAMPLE_OFFSET_MM, (0.0, 1.0, 0.0)
    else:
        start_y, direction = interface_y_mm + FACE_SAMPLE_OFFSET_MM, (0.0, -1.0, 0.0)
    hit, _normal, _index, _distance = tree.ray_cast(
        Vector((x_mm / 1000.0, start_y / 1000.0, z_mm / 1000.0)),
        Vector(direction), FACE_SAMPLE_DEPTH_MM / 1000.0,
    )
    return hit is not None


def local_plate_thickness(tree, x_mm, z_mm, side, interface_y_mm):
    if side == "LEFT":
        start_y, direction = interface_y_mm + PLATE_THICKNESS_REFERENCE_MM, (0.0, -1.0, 0.0)
    else:
        start_y, direction = interface_y_mm - PLATE_THICKNESS_REFERENCE_MM, (0.0, 1.0, 0.0)
    _hit, _normal, _index, distance = tree.ray_cast(
        Vector((x_mm / 1000.0, start_y / 1000.0, z_mm / 1000.0)),
        Vector(direction), FAR_SIDE_RAY_LIMIT_MM / 1000.0,
    )
    if distance is None:
        return None
    return max(0.0, PLATE_THICKNESS_REFERENCE_MM - distance * 1000.0)


def sample_relief_region(half_r, half_t, main_half_r, main_half_t, pitch_mm):
    n_r = max(1, math.ceil(2 * half_r / pitch_mm))
    n_t = max(1, math.ceil(2 * half_t / pitch_mm))
    points = []
    for i in range(n_r + 1):
        dr = -half_r + 2 * half_r * i / n_r
        for j in range(n_t + 1):
            dt = -half_t + 2 * half_t * j / n_t
            if not point_in_rectangle(dr, dt, main_half_r, main_half_t):
                points.append((dr, dt))
    # Include the complete outer rectangle boundary, including corner points.
    for i in range(n_r + 1):
        dr = -half_r + 2 * half_r * i / n_r
        points.extend(((dr, -half_t), (dr, half_t)))
    for j in range(n_t + 1):
        dt = -half_t + 2 * half_t * j / n_t
        points.extend(((-half_r, dt), (half_r, dt)))
    return list(dict.fromkeys(points))


def main():
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_hash_before = sha256(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    plates, fasteners = {}, {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        prefix = obj.name.split("|")[0].strip()
        if prefix == PLATE_PREFIX:
            plates[identity(obj)] = obj
        elif prefix == FASTENER_PREFIX:
            fasteners.setdefault(identity(obj), []).append(obj)
    if len(plates) != 16 or len(fasteners) != 16:
        raise RuntimeError(f"Expected 16 matched side plates/fastener groups, got {len(plates)}/{len(fasteners)}")

    radius_results = []
    for radius in RADII_MM:
        half_r = KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + radius
        half_t = KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + radius
        mouth_radial = 2 * half_r
        mouth_tangential = 2 * half_t
        main_half_r = KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM
        main_half_t = KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM
        interface_rows = []
        all_minima = []
        total_samples = 0
        reliefs_with_breakthrough = 0
        reliefs_below_floor_threshold = 0
        missing_face_samples = 0
        counterbore_minima = []
        outer_ligaments = []
        inner_ligaments = []

        for interface in source["interfaces"]:
            key = (interface["robot_end"], interface["wheel_position"], interface["face_side"])
            plate = plates[key]
            tree = BVHTree.FromObject(plate, depsgraph)
            site_objects = sorted(fasteners[key], key=lambda obj: int(obj["reference_candidate_index"]))
            interface_y = float(interface["interface_plane_local_y_mm"])
            site_rows = []
            for site in interface["sites"]:
                cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
                angle_deg = float(site["key_angle_deg"])
                angle = math.radians(angle_deg)
                ux, uz = math.cos(angle), math.sin(angle)
                tx, tz = -uz, ux
                points = sample_relief_region(half_r, half_t, main_half_r, main_half_t, SAMPLE_PITCH_MM)
                min_thickness = float("inf")
                min_point = None
                breakthrough_samples = 0
                below_floor_samples = 0
                unsupported_face_samples = 0
                for dr, dt in points:
                    x = cx + dr * ux + dt * tx
                    z = cz + dr * uz + dt * tz
                    thickness = local_plate_thickness(tree, x, z, key[2], interface_y)
                    if thickness is None:
                        thickness = 0.0
                    total_samples += 1
                    if thickness < min_thickness:
                        min_thickness = thickness
                        min_point = {"radial_local_mm": dr, "tangential_local_mm": dt, "x_mm": x, "z_mm": z}
                    if thickness <= radius + 1e-9:
                        breakthrough_samples += 1
                    if thickness < radius + MIN_EXPLORATORY_RESIDUAL_FLOOR_MM - 1e-9:
                        below_floor_samples += 1
                    if not face_supported(tree, x, z, key[2], interface_y):
                        unsupported_face_samples += 1
                counter_gaps = []
                for other in site_objects:
                    ox, oz = float(other["centre_x_mm"]), float(other["centre_z_mm"])
                    counter_gaps.append(
                        point_to_rectangle_gap_mm(cx, cz, angle_deg, mouth_radial, mouth_tangential, ox, oz)
                        - FASTENER_COUNTERBORE_RADIUS_MM
                    )
                min_counter_gap = min(counter_gaps)
                corner_radius = math.hypot(half_r, half_t)
                pitch_radius = float(site["key_pitch_radius_mm"])
                outer_ligament = PLATE_OUTER_RADIUS_MM - (pitch_radius + corner_radius)
                inner_ligament = (pitch_radius - corner_radius) - PLATE_CENTRAL_BORE_RADIUS_MM
                row = {
                    "site_index": int(site["site_index"]),
                    "sample_count": len(points),
                    "minimum_local_plate_thickness_mm": min_thickness,
                    "minimum_residual_floor_after_relief_mm": min_thickness - radius,
                    "minimum_thickness_sample_local_point": min_point,
                    "samples_at_or_below_relief_depth": breakthrough_samples,
                    "samples_below_relief_depth_plus_0_15mm_floor": below_floor_samples,
                    "face_support_missing_samples": unsupported_face_samples,
                    "minimum_counterbore_edge_gap_mm": min_counter_gap,
                    "minimum_outer_radial_ligament_mm": outer_ligament,
                    "minimum_inner_radial_ligament_mm": inner_ligament,
                }
                site_rows.append(row)
                all_minima.append(min_thickness)
                reliefs_with_breakthrough += breakthrough_samples > 0
                reliefs_below_floor_threshold += below_floor_samples > 0
                missing_face_samples += unsupported_face_samples
                counterbore_minima.append(min_counter_gap)
                outer_ligaments.append(outer_ligament)
                inner_ligaments.append(inner_ligament)
            interface_rows.append({
                "robot_end": key[0], "wheel_position": key[1], "face_side": key[2],
                "side_plate": plate.name, "sites": site_rows,
            })
            print(f"R{radius:.3f} {len(interface_rows):02d}/16 {key}", flush=True)

        radius_results.append({
            "root_fillet_radius_mm": radius,
            "mouth_radial_length_mm": mouth_radial,
            "mouth_tangential_width_mm": mouth_tangential,
            "relief_depth_mm": radius,
            "sample_pitch_mm": SAMPLE_PITCH_MM,
            "sites": len(all_minima),
            "sample_points": total_samples,
            "minimum_local_plate_thickness_mm": min(all_minima),
            "minimum_residual_floor_after_relief_mm": min(all_minima) - radius,
            "reliefs_with_sampled_breakthrough_risk": reliefs_with_breakthrough,
            "reliefs_below_0_15mm_exploratory_residual_floor": reliefs_below_floor_threshold,
            "face_support_missing_samples": missing_face_samples,
            "minimum_counterbore_edge_gap_mm": min(counterbore_minima),
            "minimum_outer_radial_ligament_mm": min(outer_ligaments),
            "minimum_inner_radial_ligament_mm": min(inner_ligaments),
            "all_first_order_envelopes_pass": min(counterbore_minima) >= MIN_COUNTERBORE_TO_MOUTH_GAP_MM
                and min(outer_ligaments) >= MIN_OUTER_LIGAMENT_MM
                and min(inner_ligaments) >= MIN_INNER_LIGAMENT_MM,
            "local_wall_thickness_pass": reliefs_with_breakthrough == 0 and reliefs_below_floor_threshold == 0,
            "all_face_support_samples_pass": missing_face_samples == 0,
            "interfaces": interface_rows,
        })
        print(json.dumps({k: v for k, v in radius_results[-1].items() if k != "interfaces"}, indent=2), flush=True)

    source_hash_after = sha256(SCENE)
    report = {
        "audit": "compact_v2_mecanum_root_radius_local_wall_thickness_sweep_v1",
        "status": "R0_15_TO_R0_20_LOCAL_WALL_THICKNESS_SWEEP_GEOMETRY_ONLY_NOT_STRUCTURAL",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "source_scene_unchanged": source_hash_before == source_hash_after,
        "source_interface_report": str(SOURCE_REPORT.relative_to(ROOT)),
        "method": {
            "radius_depth_coupling": "The same candidate radius sets the male key-root fillet radius, extra mouth half-width in each local axis, and shallow mouth-relief depth.",
            "region": "expanded mouth rectangular region minus the unchanged main mortise rectangle, including outer boundary samples",
            "wall_thickness": "Ray distance from the interface plane to the first opposing side-plate surface along global Y, measured from 3.0 mm beyond the interface plane",
            "face_support": "Ray-cast into the actual side-plate mating face from 0.05 mm outside, with 0.15 mm search depth",
            "sample_pitch_mm": SAMPLE_PITCH_MM,
            "minimum_exploratory_residual_floor_mm": MIN_EXPLORATORY_RESIDUAL_FLOOR_MM,
            "threshold_not_a_design_requirement": True,
        },
        "radii": radius_results,
        "authorizations": {
            "candidate_radius_selected_for_release": False,
            "structural_strength_validated": False,
            "fatigue_validated": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "This is a nominal ray-cast screen on the source CAD meshes, not physical metrology.",
            "Discrete sampling does not prove continuous minimum wall thickness or continuous face support.",
            "The 0.15 mm residual floor is an analyst-selected exploratory screen, not a qualified structural or process requirement.",
            "The sweep does not yet establish actual male-root / female-mouth clearance under tolerance, key backlash, contact, strength or fatigue.",
            "No root radius is selected for manufacture or loaded operation.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {OUTPUT.relative_to(ROOT)}; source unchanged={report['source_scene_unchanged']}", flush=True)


if __name__ == "__main__":
    main()
