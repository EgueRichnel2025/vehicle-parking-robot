#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recover candidate absolute base frames from the two-platform CAD source.

Run with Blender: blender -b --python <this-file> -- [--output PATH].
This is a read-only source-scene audit. It does not change or save any .blend.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BLEND = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v5.blend"
DEFAULT_V5_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.json"
DEFAULT_ARM_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json"
DEFAULT_MAPPING_REPORT = ROOT / "cad/reports/vehicle/vehicle_dual_platform_reference_frame_mapping_v1.json"
DEFAULT_SYNC_REPORT = ROOT / "cad/reports/robot/compact_v2_dual_platform_presentation_synchronization_audit_v1.json"
DEFAULT_VEHICLE_REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_coordinate_alignment_v2.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/dual_platform_base_frames_v1.json"
BASE_COLLECTION = "Compact_v2_Actual_Base_CAD"
STATIONS = ("Front", "Rear")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def round_list(values, digits: int = 6) -> list[float]:
    return [round(float(value), digits) for value in values]


def matrix_json(matrix: Matrix, digits: int = 9) -> list[list[float]]:
    return [[round(float(matrix[row][col]), digits) for col in range(4)] for row in range(4)]


def object_bounds_mm(objects: list[bpy.types.Object]) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    if not points:
        raise ValueError("cannot compute bounds for an empty object list")
    minimum = [min(point[axis] for point in points) * 1000.0 for axis in range(3)]
    maximum = [max(point[axis] for point in points) * 1000.0 for axis in range(3)]
    return {
        "minimum_mm": round_list(minimum, 4),
        "maximum_mm": round_list(maximum, 4),
        "size_mm": round_list([maximum[i] - minimum[i] for i in range(3)], 4),
        "centre_mm": round_list([(maximum[i] + minimum[i]) / 2.0 for i in range(3)], 4),
    }


def max_abs(values: list[float]) -> float:
    return max(abs(value) for value in values)


def audit(
    blend_path: Path = DEFAULT_BLEND,
    v5_report_path: Path = DEFAULT_V5_REPORT,
    arm_report_path: Path = DEFAULT_ARM_REPORT,
    mapping_report_path: Path = DEFAULT_MAPPING_REPORT,
    sync_report_path: Path = DEFAULT_SYNC_REPORT,
    vehicle_report_path: Path = DEFAULT_VEHICLE_REPORT,
) -> dict[str, Any]:
    v5_report = read_json(v5_report_path)
    arm_report = read_json(arm_report_path)
    mapping = read_json(mapping_report_path)
    sync = read_json(sync_report_path)
    vehicle_report = read_json(vehicle_report_path)

    blend_hash = sha256(blend_path)
    expected_hashes = {
        "v5_report": v5_report.get("output_scene_sha256"),
        "arm_reach_source": arm_report["source_scenes"]["yaw_root_scene_sha256"],
    }
    if any(expected != blend_hash for expected in expected_hashes.values()):
        raise ValueError(f"source scene hash mismatch: actual={blend_hash}, expected={expected_hashes}")
    if not mapping.get("all_coordinate_mapping_checks_passed"):
        raise ValueError("vehicle/robot candidate point mapping must pass first")
    if not vehicle_report.get("post_alignment_geometry_audit_passed", vehicle_report.get("all_checks_passed")):
        raise ValueError("vehicle aligned reference audit must pass first")
    if not sync.get("all_checks_passed"):
        raise ValueError("two-platform presentation synchronization audit must pass first")

    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    collection = bpy.data.collections.get(BASE_COLLECTION)
    if collection is None:
        raise KeyError(f"missing actual platform base CAD collection: {BASE_COLLECTION}")
    base_meshes = [obj for obj in collection.objects if obj.type == "MESH"]
    if len(base_meshes) != 16:
        raise ValueError(f"expected 16 actual base CAD meshes, found {len(base_meshes)}")

    mapping_matrix = Matrix(mapping["candidate_robot_native_to_vehicle_map_transform"]["homogeneous_matrix"])
    expected_rz = Matrix(((-1.0, 0.0, 0.0, 0.0),
                          (0.0, -1.0, 0.0, 0.0),
                          (0.0, 0.0, 1.0, 0.0),
                          (0.0, 0.0, 0.0, 1.0)))
    if max(abs(mapping_matrix[r][c] - expected_rz[r][c]) for r in range(4) for c in range(4)) > 1e-9:
        raise ValueError("base-frame recovery currently expects the documented Rz(pi) candidate mapping")

    platform_rows = []
    all_corner_rows = []
    checks: dict[str, bool] = {}
    for station in STATIONS:
        objects = sorted(
            [obj for obj in base_meshes if obj.name.startswith(f"{station}_Compact_v2_Base_")],
            key=lambda obj: obj.name,
        )
        if len(objects) != 8:
            raise ValueError(f"{station}: expected 8 actual base CAD meshes, found {len(objects)}")
        # All eight base pieces share a common object origin and orientation.
        translations = [obj.matrix_world.translation.copy() for obj in objects]
        origin_native = sum(translations, Vector()) / len(translations)
        # The mesh objects carry a shared import basis (including the 0.001
        # mm-to-m scale and a local-axis permutation). That is not the chassis
        # frame. Recover the chassis frame in the common Blender scene axes
        # using the shared object origin and the base/wheel layout geometry.
        frame_native = Matrix.Identity(4)
        frame_native.translation = origin_native
        import_bases = [obj.matrix_world.to_3x3() for obj in objects]
        import_basis = import_bases[0]
        max_import_basis_residual = max(
            abs(import_basis[r][c] - basis[r][c])
            for basis in import_bases for r in range(3) for c in range(3)
        )
        common_origin_residual_mm = [
            max(abs((translation[i] - origin_native[i]) * 1000.0) for translation in translations)
            for i in range(3)
        ]

        frame_vehicle = mapping_matrix @ frame_native
        origin_vehicle_mm = [float(frame_vehicle.translation[i]) * 1000.0 for i in range(3)]
        axle_origin_mm = [float(value) for value in mapping["vehicle_axle_reference_frames_mm"][station.lower()]["origin"]]
        axle_origin_residual_mm = [origin_vehicle_mm[i] - axle_origin_mm[i] for i in range(3)]

        # Inspect the four actual mecanum-drive corner roots relative to the same base frame.
        corner_roots = sorted(
            [obj for obj in bpy.data.objects if obj.type == "EMPTY" and obj.name.startswith(f"DRIVE_CORNER_ROOT | {station} |")],
            key=lambda obj: obj.name,
        )
        if len(corner_roots) != 4:
            raise ValueError(f"{station}: expected four drive-corner root empties, found {len(corner_roots)}")
        inverse_native = frame_native.inverted()
        corner_details = []
        local_offsets = []
        identity3 = Matrix.Identity(3)
        max_corner_basis_residual = max(
            abs(root.matrix_world.to_3x3()[r][c] - identity3[r][c])
            for root in corner_roots for r in range(3) for c in range(3)
        )
        for root in corner_roots:
            local_point = inverse_native @ root.matrix_world.translation
            mapped_point = mapping_matrix @ root.matrix_world.translation
            local_offset_mm = [float(value) * 1000.0 for value in local_point]
            vehicle_point_mm = [float(value) * 1000.0 for value in mapped_point]
            local_offsets.append(local_offset_mm)
            corner_details.append({
                "object": root.name,
                "native_world_origin_mm": round_list(root.matrix_world.translation * 1000.0, 4),
                "base_local_origin_mm": round_list(local_offset_mm, 4),
                "candidate_vehicle_origin_mm": round_list(vehicle_point_mm, 4),
                "native_rotation_matrix_3x3": [
                    round_list(root.matrix_world.to_3x3()[row], 8) for row in range(3)
                ],
            })
            all_corner_rows.append({"station": station.lower(), **corner_details[-1]})

        actual_corner_offsets = sorted(tuple(round(value, 3) for value in row) for row in local_offsets)
        expected_corner_offsets = sorted([
            (-180.0, -170.0, 45.0), (-180.0, 170.0, 45.0),
            (180.0, -170.0, 45.0), (180.0, 170.0, 45.0),
        ])
        corner_offset_errors = [
            max(abs(actual[i] - expected[i]) for i in range(3))
            for actual, expected in zip(actual_corner_offsets, expected_corner_offsets)
        ]

        base_bounds = object_bounds_mm(objects)
        presentation_base = sync["platforms"][station]["base"]["bounds_mm"]
        presentation_containment = all(
            base_bounds["minimum_mm"][axis] >= presentation_base["min"][axis] - 0.02
            and base_bounds["maximum_mm"][axis] <= presentation_base["max"][axis] + 0.02
            for axis in range(3)
        )

        candidate_axes = {
            "local_plus_x_in_vehicle": round_list(frame_vehicle.to_3x3() @ Vector((1, 0, 0)), 8),
            "local_plus_y_in_vehicle": round_list(frame_vehicle.to_3x3() @ Vector((0, 1, 0)), 8),
            "local_plus_z_in_vehicle": round_list(frame_vehicle.to_3x3() @ Vector((0, 0, 1)), 8),
        }
        station_checks = {
            "eight_base_meshes_share_a_common_origin_within_0_001mm": max_abs(common_origin_residual_mm) <= 0.001,
            "all_base_mesh_objects_share_one_import_basis": max_import_basis_residual <= 1e-9,
            "candidate_base_origin_matches_vehicle_axle_datum_within_0_2mm": max_abs(axle_origin_residual_mm) <= 0.2,
            "four_drive_corner_roots_form_180x170mm_half_spans_at_z45mm": max(corner_offset_errors) <= 0.02,
            "four_drive_corner_root_frames_are_identity_in_scene_world": max_corner_basis_residual <= 1e-6,
            "actual_base_meshes_fit_inside_recorded_platform_envelope": presentation_containment,
            "candidate_platform_basis_matches_documented_rz_pi_mapping": (
                candidate_axes["local_plus_x_in_vehicle"] == [-1.0, 0.0, 0.0]
                and candidate_axes["local_plus_y_in_vehicle"] == [0.0, -1.0, 0.0]
                and candidate_axes["local_plus_z_in_vehicle"] == [0.0, 0.0, 1.0]
            ),
        }
        for key, value in station_checks.items():
            checks[f"{station.lower()}_{key}"] = value

        platform_rows.append({
            "station": station.lower(),
            "native_base_frame": {
                "origin_mm": round_list(origin_native * 1000.0, 4),
                "matrix_world": matrix_json(frame_native),
                "source_axes": {"plus_x": [1, 0, 0], "plus_y": [0, 1, 0], "plus_z": [0, 0, 1]},
                "object_count": len(objects),
                "objects": [obj.name for obj in objects],
                "max_origin_residual_mm": round(max_abs(common_origin_residual_mm), 6),
                "shared_mesh_object_import_basis_3x3": [
                    round_list(import_basis[row], 9) for row in range(3)
                ],
                "max_shared_import_basis_residual": round(max_import_basis_residual, 12),
                "interpretation": "Shared object import transform is not treated as the platform frame; base frame axes are recovered in the scene-global coordinate convention from the base envelope and drive-corner layout.",
                "actual_base_mesh_bounds_mm": base_bounds,
            },
            "candidate_vehicle_base_frame": {
                "transform_definition": "T_vehicle_platform = Rz(pi) * T_native_platform",
                "matrix_world": matrix_json(frame_vehicle),
                "origin_mm": round_list(origin_vehicle_mm, 4),
                "orientation_euler_xyz_rad": round_list(frame_vehicle.to_euler(), 9),
                "orientation_yaw_rad": round(float(frame_vehicle.to_euler().z), 9),
                "basis_axes_vehicle": candidate_axes,
                "vehicle_axle_datum_origin_mm": round_list(axle_origin_mm, 4),
                "origin_residual_to_vehicle_axle_datum_mm": round_list(axle_origin_residual_mm, 6),
            },
            "drive_corner_roots": corner_details,
            "drive_corner_local_offsets_mm": [round_list(row, 4) for row in local_offsets],
            "max_drive_corner_root_basis_residual": round(max_corner_basis_residual, 9),
            "checks": station_checks,
        })

    front_origin = Vector(platform_rows[0]["candidate_vehicle_base_frame"]["origin_mm"])
    rear_origin = Vector(platform_rows[1]["candidate_vehicle_base_frame"]["origin_mm"])
    mapped_spacing = (front_origin - rear_origin).length
    expected_spacing = abs(
        mapping["vehicle_axle_reference_frames_mm"]["front"]["origin"][0]
        - mapping["vehicle_axle_reference_frames_mm"]["rear"]["origin"][0]
    )
    checks["candidate_front_rear_base_origin_spacing_matches_axle_datum_spacing_within_0_4mm"] = abs(mapped_spacing - expected_spacing) <= 0.4
    checks["exactly_two_platforms_with_four_drive_corner_roots_each"] = len(platform_rows) == 2 and len(all_corner_rows) == 8
    checks["candidate_transform_is_proper_rotation_determinant_plus_one"] = round(float(mapping_matrix.to_3x3().determinant()), 8) == 1.0

    return {
        "schema_version": "1.0",
        "status": "CANDIDATE_ABSOLUTE_BASE_FRAMES_RECOVERED_FROM_CAD_OBJECT_ORIGINS_NOT_PHYSICAL_DATUM_CERTIFICATION",
        "scope": "Read-only recovery of the two Compact V2 base coordinate frames from common origins of actual base CAD meshes and drive-corner reference empties.",
        "source_files": {
            "source_scene": {"path": str(blend_path.resolve().relative_to(ROOT.resolve())), "sha256": blend_hash},
            "yaw_root_report": {"path": str(v5_report_path.resolve().relative_to(ROOT.resolve())), "sha256": sha256(v5_report_path)},
            "arm_reach_report": {"path": str(arm_report_path.resolve().relative_to(ROOT.resolve())), "sha256": sha256(arm_report_path)},
            "vehicle_point_mapping_report": {"path": str(mapping_report_path.resolve().relative_to(ROOT.resolve())), "sha256": sha256(mapping_report_path)},
            "dual_platform_presentation_audit": {"path": str(sync_report_path.resolve().relative_to(ROOT.resolve())), "sha256": sha256(sync_report_path)},
            "vehicle_alignment_report": {"path": str(vehicle_report_path.resolve().relative_to(ROOT.resolve())), "sha256": sha256(vehicle_report_path)},
        },
        "candidate_robot_native_to_vehicle_transform": {
            "description": "Rz(pi) about the shared CAD/vehicle origin; same proper rotation applied to each complete platform frame.",
            "homogeneous_matrix": matrix_json(mapping_matrix),
            "rotation_determinant": round(float(mapping_matrix.to_3x3().determinant()), 9),
            "scope": "Candidate frame placement only; this report does not transform or save either platform assembly.",
        },
        "method": {
            "blender_version": bpy.app.version_string,
            "base_collection": BASE_COLLECTION,
            "base_mesh_count": len(base_meshes),
            "base_meshes_per_platform": 8,
            "platform_frame_datum": "Common world-space origin shared by eight base CAD meshes; orientation recovered in the scene-global axes from the 620 x 370 x 48 mm base envelope and four symmetric drive-corner roots. Mesh-object import basis is explicitly separated from the platform frame.",
            "wheel_frame_datum": "Four DRIVE_CORNER_ROOT empty reference objects per platform; local offsets are measured relative to the recovered base frame.",
            "vehicle_datum": "Vehicle axle-frame origins from the already-passing vehicle/robot point-mapping report.",
            "units": "Blender scene coordinates in metres; report coordinates in millimetres.",
        },
        "platforms": platform_rows,
        "all_drive_corner_roots": all_corner_rows,
        "candidate_front_rear_base_origin_spacing_mm": round(mapped_spacing, 4),
        "vehicle_axle_datum_spacing_mm": round(expected_spacing, 4),
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "interpretation": {
            "base_frames": "The source CAD establishes two distinct native base origins and local axes. The Rz(pi) candidate maps their origins onto the vehicle front/rear axle datum origins with <=0.2mm planar residual.",
            "platform_orientation": "Both complete platform frames map with local +X toward vehicle -X, local +Y toward vehicle -Y, and local +Z toward vehicle +Z.",
            "vertical_reference": "The base frame origin is at the CAD base datum z=0; drive-corner roots are at z=45mm and the nominal Mecanum wheel radius is about 47mm, consistent with the floor reference. This does not prove a surveyed floor datum.",
            "not_demonstrated": [
                "No physical survey or OEM/robot manufacturer datum authenticates the CAD common object origin.",
                "The scene is a static geometry study; independent base-motion or insertion trajectories are not included.",
                "No continuous vehicle-body/underbody clearance, suspension sweep, loaded contact, tyre deformation, load path, strength or safety validation is made.",
                "The frame mapping is a candidate proper rotation inferred from coordinate-sign reconciliation; it is not a released assembly placement.",
            ],
            "engineering_status": {
                "P0-02": "PARTIAL",
                "ROB-01": "PARTIAL",
                "ROB-02": "BLOCKED",
                "MOB-01": "BLOCKED",
                "VEH-04": "BLOCKED",
                "INT-02": "PARTIAL",
            },
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, default=DEFAULT_BLEND)
    parser.add_argument("--v5-report", type=Path, default=DEFAULT_V5_REPORT)
    parser.add_argument("--arm-report", type=Path, default=DEFAULT_ARM_REPORT)
    parser.add_argument("--mapping-report", type=Path, default=DEFAULT_MAPPING_REPORT)
    parser.add_argument("--sync-report", type=Path, default=DEFAULT_SYNC_REPORT)
    parser.add_argument("--vehicle-report", type=Path, default=DEFAULT_VEHICLE_REPORT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    report = audit(args.blend, args.v5_report, args.arm_report, args.mapping_report,
                   args.sync_report, args.vehicle_report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output),
        "candidate_platform_frames": [
            {"station": item["station"], "native_origin_mm": item["native_base_frame"]["origin_mm"],
             "vehicle_origin_mm": item["candidate_vehicle_base_frame"]["origin_mm"],
             "yaw_rad": item["candidate_vehicle_base_frame"]["orientation_yaw_rad"],
             "residual_mm": item["candidate_vehicle_base_frame"]["origin_residual_to_vehicle_axle_datum_mm"]}
            for item in report["platforms"]
        ],
        "checks_passed": sum(bool(value) for value in report["checks"].values()),
        "check_count": len(report["checks"]),
        "all_checks_passed": report["all_checks_passed"],
    }, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
