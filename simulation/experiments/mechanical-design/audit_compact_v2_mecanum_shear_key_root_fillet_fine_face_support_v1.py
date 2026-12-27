#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Refine the Mecanum shear-key root-fillet / entry-relief face-support boundary.

Read-only geometry audit. It reopens the independently validated V1 key scene,
then ray-samples the *outer ring* of each candidate mortise entry relief against
all 16 real side-plate proxy meshes. It builds no CAD variant and changes no
source scene.

The ring sampling step is 0.25 mm (finer than the 0.5 mm builder screen). The
radius sweep is a geometry-support sensitivity only; it is not tolerance,
strength, fatigue, or manufacturing qualification.

Run from repository root:
    /snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1.py
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
SOURCE_VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
MAIN_MORTISE_RADIAL_LENGTH_MM = 5.3
MAIN_MORTISE_TANGENTIAL_WIDTH_MM = 3.3
MORTISE_SIDE_CLEARANCE_MM = 0.15
FASTENER_COUNTERBORE_RADIUS_MM = 4.2
PLATE_OUTER_RADIUS_MM = 43.7
PLATE_CENTRAL_BORE_RADIUS_MM = 19.1
MIN_COUNTERBORE_TO_MOUTH_GAP_MM = 1.0
MIN_OUTER_LIGAMENT_MM = 2.0
MIN_INNER_LIGAMENT_MM = 2.0
FACE_SAMPLE_STEP_MM = 0.25
FACE_SAMPLE_OFFSET_MM = 0.05
FACE_SAMPLE_DEPTH_MM = 0.15
RADII_MM = tuple(round(value, 2) for value in (
    0.15, 0.25, 0.35,
    0.36, 0.37, 0.38, 0.39, 0.40, 0.41, 0.42, 0.43, 0.44, 0.45,
    0.46, 0.47, 0.48, 0.49, 0.50,
))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def identity(obj: bpy.types.Object) -> tuple[str, str, str]:
    parts = [part.strip() for part in obj.name.split("|")]
    if len(parts) < 4:
        raise RuntimeError(f"Unrecognized interface object name: {obj.name}")
    return tuple(parts[1:4])


def mesh_tree(obj: bpy.types.Object) -> BVHTree:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def face_hit(tree: BVHTree, x_mm: float, z_mm: float, side: str, interface_y_mm: float) -> bool:
    if side == "LEFT":
        start_y = interface_y_mm - FACE_SAMPLE_OFFSET_MM
        direction_y = 1.0
    else:
        start_y = interface_y_mm + FACE_SAMPLE_OFFSET_MM
        direction_y = -1.0
    hit, _normal, _index, _distance = tree.ray_cast(
        Vector((x_mm / 1000.0, start_y / 1000.0, z_mm / 1000.0)),
        Vector((0.0, direction_y, 0.0)),
        FACE_SAMPLE_DEPTH_MM / 1000.0,
    )
    return hit is not None


def rectangle_samples(
    cx: float, cz: float, angle_deg: float, radial_length: float, tangential_width: float,
):
    angle = math.radians(angle_deg)
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    n_radial = max(1, math.ceil(radial_length / FACE_SAMPLE_STEP_MM))
    n_tangent = max(1, math.ceil(tangential_width / FACE_SAMPLE_STEP_MM))
    for i in range(n_radial + 1):
        dr = -radial_length / 2 + radial_length * i / n_radial
        for j in range(n_tangent + 1):
            dt = -tangential_width / 2 + tangential_width * j / n_tangent
            yield dr, dt, cx + dr * ux + dt * tx, cz + dr * uz + dt * tz


def point_to_rectangle_gap_mm(
    cx: float, cz: float, angle_deg: float, radial_length: float,
    tangential_width: float, px: float, pz: float,
) -> float:
    angle = math.radians(angle_deg)
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    dx, dz = px - cx, pz - cz
    dr = dx * ux + dz * uz
    dt = dx * tx + dz * tz
    outside_r = max(abs(dr) - radial_length / 2, 0.0)
    outside_t = max(abs(dt) - tangential_width / 2, 0.0)
    return math.hypot(outside_r, outside_t)


def ring_points(site: dict[str, Any], radius_mm: float) -> list[tuple[float, float]]:
    radial_length = KEY_RADIAL_LENGTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + radius_mm)
    tangential_width = KEY_TANGENTIAL_WIDTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + radius_mm)
    cx = float(site["key_centre_x_mm"])
    cz = float(site["key_centre_z_mm"])
    angle_deg = float(site["key_angle_deg"])
    points = []
    for dr, dt, x, z in rectangle_samples(cx, cz, angle_deg, radial_length, tangential_width):
        inside_main = (
            abs(dr) <= MAIN_MORTISE_RADIAL_LENGTH_MM / 2 + 1e-9
            and abs(dt) <= MAIN_MORTISE_TANGENTIAL_WIDTH_MM / 2 + 1e-9
        )
        if not inside_main:
            points.append((x, z))
    return points


def evaluate_site(
    site: dict[str, Any], peer_sites: list[dict[str, Any]], radius_mm: float, side: str,
    interface_y_mm: float, plate_tree: BVHTree,
) -> dict[str, Any]:
    radial_length = KEY_RADIAL_LENGTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + radius_mm)
    tangential_width = KEY_TANGENTIAL_WIDTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + radius_mm)
    cx = float(site["key_centre_x_mm"])
    cz = float(site["key_centre_z_mm"])
    angle_deg = float(site["key_angle_deg"])
    points = ring_points(site, radius_mm)
    missing = []
    for x, z in points:
        if not face_hit(plate_tree, x, z, side, interface_y_mm):
            missing.append((round(x, 5), round(z, 5)))
    other_fasteners = []
    for peer in peer_sites:
        # Match the original V2 builder: include the corresponding fastener
        # centre as well as the other eight fastener centres.
        px = float(peer["source_fastener_centre_x_mm"])
        pz = float(peer["source_fastener_centre_z_mm"])
        other_fasteners.append(point_to_rectangle_gap_mm(
            cx, cz, angle_deg, radial_length, tangential_width, px, pz,
        ) - FASTENER_COUNTERBORE_RADIUS_MM)
    counterbore_gap = min(other_fasteners) if other_fasteners else float("inf")
    pitch_radius = float(site["key_pitch_radius_mm"])
    corner_radius = math.hypot(radial_length / 2, tangential_width / 2)
    outer_ligament = PLATE_OUTER_RADIUS_MM - (pitch_radius + corner_radius)
    inner_ligament = (pitch_radius - corner_radius) - PLATE_CENTRAL_BORE_RADIUS_MM
    return {
        "site_index": int(site["site_index"]),
        "ring_sample_count": len(points),
        "ring_sample_pass_count": len(points) - len(missing),
        "ring_sample_missing_count": len(missing),
        "ring_support_fraction": (len(points) - len(missing)) / len(points) if points else 0.0,
        "first_missing_points_local_xz_mm": [list(point) for point in missing[:4]],
        "minimum_counterbore_edge_gap_mm": counterbore_gap,
        "minimum_outer_radial_ligament_mm": outer_ligament,
        "minimum_inner_radial_ligament_mm": inner_ligament,
        "site_screen_passes": (
            not missing
            and counterbore_gap >= MIN_COUNTERBORE_TO_MOUTH_GAP_MM
            and outer_ligament >= MIN_OUTER_LIGAMENT_MM
            and inner_ligament >= MIN_INNER_LIGAMENT_MM
        ),
    }


def main() -> None:
    if not (SCENE.is_file() and SOURCE_REPORT.is_file() and SOURCE_VALIDATION.is_file()):
        raise FileNotFoundError("The validated V1 positive-key source scene or its reports are missing")
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_validation = json.loads(SOURCE_VALIDATION.read_text(encoding="utf-8"))
    if source.get("status") != "INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("Unexpected source V1 geometry report status")
    if source_validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY":
        raise RuntimeError("The positive-key V1 source is not independently validated")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    monoblocks: dict[tuple[str, str, str], bpy.types.Object] = {}
    plates: dict[tuple[str, str, str], bpy.types.Object] = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        prefix = obj.name.split("|")[0].strip()
        if prefix == MONOBLOCK_PREFIX:
            monoblocks[identity(obj)] = obj
        elif prefix == PLATE_PREFIX:
            plates[identity(obj)] = obj
    if len(monoblocks) != 16 or len(plates) != 16 or len(source.get("interfaces", [])) != 16:
        raise RuntimeError("Expected 16 matching monoblock/side-plate interfaces in the source scene")

    # Cache all local side-plate BVHs once; all radius candidates reuse them.
    plate_trees: dict[tuple[str, str, str], BVHTree] = {}
    for key, plate in plates.items():
        plate_trees[key] = mesh_tree(plate)

    radius_results = []
    for radius in RADII_MM:
        all_interfaces = []
        all_site_passes = 0
        all_site_count = 0
        total_samples = 0
        total_missing = 0
        minimum_counter_gap = float("inf")
        minimum_outer_ligament = float("inf")
        minimum_inner_ligament = float("inf")
        first_failure = None
        for source_row in source["interfaces"]:
            key = (source_row["robot_end"], source_row["wheel_position"], source_row["face_side"])
            site_results = []
            for site in source_row["sites"]:
                result = evaluate_site(
                    site, source_row["sites"], radius, key[2],
                    float(source_row["interface_plane_local_y_mm"]), plate_trees[key],
                )
                site_results.append(result)
                all_site_count += 1
                all_site_passes += int(result["site_screen_passes"])
                total_samples += result["ring_sample_count"]
                total_missing += result["ring_sample_missing_count"]
                minimum_counter_gap = min(minimum_counter_gap, result["minimum_counterbore_edge_gap_mm"])
                minimum_outer_ligament = min(minimum_outer_ligament, result["minimum_outer_radial_ligament_mm"])
                minimum_inner_ligament = min(minimum_inner_ligament, result["minimum_inner_radial_ligament_mm"])
                if first_failure is None and not result["site_screen_passes"]:
                    first_failure = {
                        "interface": list(key),
                        **result,
                    }
            all_interfaces.append({
                "robot_end": key[0],
                "wheel_position": key[1],
                "face_side": key[2],
                "sites_passed": sum(item["site_screen_passes"] for item in site_results),
                "site_count": len(site_results),
                "ring_sample_count": sum(item["ring_sample_count"] for item in site_results),
                "ring_sample_missing_count": sum(item["ring_sample_missing_count"] for item in site_results),
                "minimum_ring_support_fraction": min(item["ring_support_fraction"] for item in site_results),
                "all_sites_pass": all(item["site_screen_passes"] for item in site_results),
                "sites": site_results,
            })
        all_pass = all(row["all_sites_pass"] for row in all_interfaces)
        radial_length = KEY_RADIAL_LENGTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + radius)
        tangential_width = KEY_TANGENTIAL_WIDTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + radius)
        relief_floor = 3.0 - radius
        radius_results.append({
            "root_fillet_radius_mm": radius,
            "entry_relief_radial_length_mm": round(radial_length, 5),
            "entry_relief_tangential_width_mm": round(tangential_width, 5),
            "entry_relief_depth_mm": radius,
            "side_plate_residual_floor_outside_main_mortise_mm": relief_floor,
            "grid_step_mm": FACE_SAMPLE_STEP_MM,
            "interfaces_passed": sum(row["all_sites_pass"] for row in all_interfaces),
            "interface_count": len(all_interfaces),
            "sites_passed": all_site_passes,
            "site_count": all_site_count,
            "all_144_relief_rings_supported": all_pass,
            "ring_samples_total": total_samples,
            "ring_samples_missing": total_missing,
            "minimum_counterbore_edge_gap_mm": minimum_counter_gap,
            "minimum_outer_radial_ligament_mm": minimum_outer_ligament,
            "minimum_inner_radial_ligament_mm": minimum_inner_ligament,
            "first_failure": first_failure,
            "per_interface": all_interfaces,
        })
        print(
            f"R={radius:.2f} mm relief={radial_length:.2f}x{tangential_width:.2f} mm "
            f"sites={all_site_passes}/144 interfaces={sum(row['all_sites_pass'] for row in all_interfaces)}/16 "
            f"missing={total_missing}/{total_samples} first_failure={first_failure['interface'] if first_failure else None}",
            flush=True,
        )

    passing_radii = [row["root_fillet_radius_mm"] for row in radius_results if row["all_144_relief_rings_supported"]]
    boundary = max(passing_radii) if passing_radii else None
    next_radius_after_boundary = min((row["root_fillet_radius_mm"] for row in radius_results if not row["all_144_relief_rings_supported"] and (boundary is None or row["root_fillet_radius_mm"] > boundary)), default=None)
    report = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_shear_key_root_fillet_fine_face_support_v1",
        "status": "FINE_FACE_SUPPORT_RADIUS_BOUNDARY_MAPPED_GEOMETRY_ONLY",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256": sha256(SCENE),
        "source_build_report": str(SOURCE_REPORT.relative_to(ROOT)),
        "source_build_report_sha256": sha256(SOURCE_REPORT),
        "source_independent_validation": str(SOURCE_VALIDATION.relative_to(ROOT)),
        "method": {
            "read_only": True,
            "cad_variant_scene_created": False,
            "source_scene_modified": False,
            "sampled_geometry": "outer ring of each enlarged entry-relief rectangle, excluding the unchanged main mortise footprint",
            "face_check": "BVHTree ray cast from 0.05 mm outside each real source side-plate face toward the face, with a 0.15 mm cast distance",
            "sample_grid_step_mm": FACE_SAMPLE_STEP_MM,
            "candidate_radii_mm": list(RADII_MM),
            "interfaces": 16,
            "sites_per_interface": 9,
            "total_sites_per_radius": 144,
            "counterbore_and_ligament_screen": "same first-order point-to-rectangle and radial-corner checks used by the V2 root-fillet builder",
        },
        "boundary": {
            "largest_sampled_radius_passing_all_144_sites_mm": boundary,
            "next_sampled_radius_failing_any_site_mm": next_radius_after_boundary,
            "interpretation": "discrete 0.25 mm outer-ring sample envelope only; not a continuous perimeter or tolerance guarantee",
        },
        "results": radius_results,
        "authorizations": {
            "source_v1_independent_validation_passed": True,
            "all_16_side_plate_bvhs_reopened": True,
            "source_scene_modified": False,
            "cad_variant_scene_created": False,
            "entry_relief_face_support_screen_geometry_only": True,
            "structural_stress_or_contact_pressure_validated": False,
            "manufacturing_tolerance_stack_validated": False,
            "material_selected": False,
            "root_fillet_radius_selected_for_release": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "The 0.25 mm sample grid is discrete; it does not prove continuous face support between sample points.",
            "The screen reuses the nominal source V1 side-plate mesh and does not include manufacturing tolerance, distortion, flatness or burr allowances.",
            "The entry relief is a clearance mouth only; its floor does not become a credited key bearing surface.",
            "Counterbore gaps and radial ligaments are envelope screens, not joint-strength or material limits.",
            "The study does not calculate stress concentration, local contact pressure, key load sharing, fatigue or fastener preload.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "boundary": report["boundary"],
        "summary": [{key: row[key] for key in (
            "root_fillet_radius_mm", "entry_relief_radial_length_mm", "entry_relief_tangential_width_mm",
            "sites_passed", "ring_samples_missing", "all_144_relief_rings_supported",
            "minimum_counterbore_edge_gap_mm", "minimum_outer_radial_ligament_mm",
            "minimum_inner_radial_ligament_mm",
        )} for row in radius_results],
        "authorizations": report["authorizations"],
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
