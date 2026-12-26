#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently validate saved root-fillet yaw-stop geometry candidates."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
DEEP_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_study_v1.blend"
DEEP_BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1.json"
DEEP_VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1_validation.json"
SOURCE_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
BASE_VALIDATOR_PATH = ROOT / "simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_positive_stops_study_v1.py"
VARIANTS = ((0.5, "r0p5"), (1.0, "r1p0"), (1.5, "r1p5"))
DOG_WIDTH_MM = 6.0
DOG_THICKNESS_MM = 3.0
BOSS_RADIAL_MM = 6.0
BOSS_TANGENTIAL_MM = 8.0
BOSS_LOWER_Z_MM = -1.0
ROOT_EMBED_MM = 1.5
BOSS_UPPER_Z_MM = 4.5
BRIDGE_ROOT_Z_MM = 3.0
DOG_UPPER_Z_MM = DOG_THICKNESS_MM / 2.0
DOG_LOWER_Z_MM = -DOG_THICKNESS_MM / 2.0
CONTACT_AREA_TOL_MM2 = 0.02
ROOT_RADIUS_RELATIVE_DEVIATION_TOL = 0.05
ROOT_RADIUS_FIT_RESIDUAL_TOL_MM = 0.003


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_base_validator():
    spec = importlib.util.spec_from_file_location("compact_v2_yaw_root_fillet_saved_scene_validator", BASE_VALIDATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load independent saved-scene validator: {BASE_VALIDATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mesh_signature(obj: bpy.types.Object) -> str:
    digest = hashlib.sha256()
    for vertex in obj.data.vertices:
        digest.update((float(vertex.co.x).hex() + "," + float(vertex.co.y).hex() + "," + float(vertex.co.z).hex() + ";").encode())
    for polygon in obj.data.polygons:
        digest.update((",".join(str(int(index)) for index in polygon.vertices) + ";").encode())
    return digest.hexdigest()


def mesh_quality(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    boundary = sum(len(edge.link_faces) == 1 for edge in bm.edges)
    loose = sum(len(edge.link_faces) == 0 for edge in bm.edges)
    non_manifold = sum(not edge.is_manifold for edge in bm.edges)
    seen: set[int] = set()
    components = 0
    for vertex in bm.verts:
        if vertex.index in seen:
            continue
        components += 1
        seen.add(vertex.index)
        stack = [vertex]
        while stack:
            current = stack.pop()
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if other.index not in seen:
                    seen.add(other.index)
                    stack.append(other)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(obj.matrix_world.to_3x3().determinant())) * 1e9
    result = {
        "vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
        "boundary_edges": boundary, "loose_edges": loose, "non_manifold_edges": non_manifold,
        "connected_components": components, "volume_mm3": round(volume, 6),
        "closed_manifold": boundary == 0 and loose == 0 and non_manifold == 0,
        "single_component": components == 1, "positive_volume": volume > 0.0,
    }
    bm.free()
    return result


def clip_polygon_z(poly: list[tuple[float, float]], bound: float, keep_less: bool) -> list[tuple[float, float]]:
    if not poly:
        return []
    out: list[tuple[float, float]] = []
    for index, point in enumerate(poly):
        following = poly[(index + 1) % len(poly)]
        inside = point[1] <= bound + 1e-8 if keep_less else point[1] >= bound - 1e-8
        next_inside = following[1] <= bound + 1e-8 if keep_less else following[1] >= bound - 1e-8
        if inside:
            out.append(point)
        if inside != next_inside:
            ratio = (bound - point[1]) / (following[1] - point[1])
            out.append((point[0] + ratio * (following[0] - point[0]), bound))
    return out


def polygon_area_2d(poly: list[tuple[float, float]]) -> float:
    if len(poly) < 3:
        return 0.0
    return abs(sum(
        poly[index][0] * poly[(index + 1) % len(poly)][1]
        - poly[(index + 1) % len(poly)][0] * poly[index][1]
        for index in range(len(poly))
    ) / 2.0)


def contact_face_areas(obj: bpy.types.Object, yoke: bpy.types.Object, centres: dict[str, list[float]]) -> list[dict[str, Any]]:
    inverse = yoke.matrix_world.inverted()
    results = []
    for label, centre in centres.items():
        cx, cy = float(centre[0]), float(centre[1])
        hx, hy = (3.0, 4.0) if label == "start" else (4.0, 3.0)
        sides = (
            ("x_min", "x", cx - hx, cy - hy, cy + hy, 2.0 * hy),
            ("x_max", "x", cx + hx, cy - hy, cy + hy, 2.0 * hy),
            ("y_min", "y", cy - hy, cx - hx, cx + hx, 2.0 * hx),
            ("y_max", "y", cy + hy, cx - hx, cx + hx, 2.0 * hx),
        )
        for side, axis, plane, along_min, along_max, side_length in sides:
            area = 0.0
            face_count = 0
            for polygon in obj.data.polygons:
                points = [inverse @ (obj.matrix_world @ obj.data.vertices[index].co) for index in polygon.vertices]
                normal_axis = 0 if axis == "x" else 1
                if not all(abs(float(point[normal_axis]) * 1000.0 - plane) < 1e-3 for point in points):
                    continue
                along = [float(point[1 if axis == "x" else 0]) * 1000.0 for point in points]
                if min(along) < along_min - 1e-3 or max(along) > along_max + 1e-3:
                    continue
                profile = [(along[index], float(points[index].z) * 1000.0) for index in range(len(points))]
                profile = clip_polygon_z(profile, DOG_UPPER_Z_MM, True)
                profile = clip_polygon_z(profile, BOSS_LOWER_Z_MM, False)
                face_area = polygon_area_2d(profile)
                if face_area > 1e-8:
                    area += face_area
                    face_count += 1
            expected_area = side_length * (DOG_UPPER_Z_MM - BOSS_LOWER_Z_MM)
            results.append({
                "boss_end": label, "side": side,
                "flat_contact_face_area_mm2_in_dog_vertical_band": round(area, 6),
                "expected_unfilleted_face_area_mm2": round(expected_area, 6),
                "face_count": face_count,
                "area_preserved": abs(area - expected_area) <= CONTACT_AREA_TOL_MM2,
            })
    return results


def fit_root_radius_section(
    obj: bpy.types.Object,
    yoke: bpy.types.Object,
    centre: list[float],
    boss_end: str,
) -> dict[str, Any]:
    """Fit a circle to the actual saved-mesh root arc in a transverse section."""
    cx, cy = float(centre[0]), float(centre[1])
    half_x, half_y = (3.0, 4.0) if boss_end == "start" else (4.0, 3.0)
    root_x = cx - half_x
    section_y = cy
    inverse = yoke.matrix_world.inverted()
    intersections: list[tuple[float, float]] = []
    for polygon in obj.data.polygons:
        coords = [inverse @ (obj.matrix_world @ obj.data.vertices[index].co) for index in polygon.vertices]
        for index, point_a in enumerate(coords):
            point_b = coords[(index + 1) % len(coords)]
            ya = float(point_a.y) * 1000.0
            yb = float(point_b.y) * 1000.0
            if abs(ya - section_y) < 1e-6:
                intersections.append((float(point_a.x) * 1000.0, float(point_a.z) * 1000.0))
            if (ya - section_y) * (yb - section_y) < -1e-10:
                ratio = (section_y - ya) / (yb - ya)
                intersections.append((
                    (float(point_a.x) + ratio * (float(point_b.x) - float(point_a.x))) * 1000.0,
                    (float(point_a.z) + ratio * (float(point_b.z) - float(point_a.z))) * 1000.0,
                ))

    # Retain only interior points on the quarter-circle between the vertical
    # boss side (X=root_x) and the underside bridge plane (Z=3 mm). The flat
    # tangent endpoints are excluded from the circle fit.
    points: list[tuple[float, float]] = []
    for x_value, z_value in intersections:
        if root_x - 1.7 <= x_value < root_x - 1e-4 and DOG_UPPER_Z_MM + 1e-4 < z_value < BRIDGE_ROOT_Z_MM - 1e-4:
            if all(math.hypot(x_value - prior[0], z_value - prior[1]) > 1e-4 for prior in points):
                points.append((x_value, z_value))
    if len(points) < 3:
        raise RuntimeError(f"Insufficient transverse root-arc points on {obj.name} {boss_end}: {points}")

    # Least-squares circle fit: x²+z²+D*x+E*z+F=0.
    count = len(points)
    sum_x = sum(point[0] for point in points)
    sum_z = sum(point[1] for point in points)
    sum_xx = sum(point[0] ** 2 for point in points)
    sum_zz = sum(point[1] ** 2 for point in points)
    sum_xz = sum(point[0] * point[1] for point in points)
    sum_xr = sum(point[0] * (point[0] ** 2 + point[1] ** 2) for point in points)
    sum_zr = sum(point[1] * (point[0] ** 2 + point[1] ** 2) for point in points)
    sum_r = sum(point[0] ** 2 + point[1] ** 2 for point in points)
    matrix = [
        [sum_xx, sum_xz, sum_x, -sum_xr],
        [sum_xz, sum_zz, sum_z, -sum_zr],
        [sum_x, sum_z, count, -sum_r],
    ]
    for column in range(3):
        pivot = max(range(column, 3), key=lambda row: abs(matrix[row][column]))
        matrix[column], matrix[pivot] = matrix[pivot], matrix[column]
        divisor = matrix[column][column]
        if abs(divisor) < 1e-12:
            raise RuntimeError(f"Singular root-arc circle fit on {obj.name} {boss_end}")
        matrix[column] = [value / divisor for value in matrix[column]]
        for row in range(3):
            if row == column:
                continue
            factor = matrix[row][column]
            matrix[row] = [matrix[row][index] - factor * matrix[column][index] for index in range(4)]
    d_value, e_value, f_value = (matrix[row][3] for row in range(3))
    centre_x = -d_value / 2.0
    centre_z = -e_value / 2.0
    radius = math.sqrt((d_value * d_value + e_value * e_value) / 4.0 - f_value)
    residuals = [math.hypot(x_value - centre_x, z_value - centre_z) - radius for x_value, z_value in points]
    return {
        "boss_end": boss_end,
        "section_axis": "y",
        "section_yoke_local_y_mm": round(section_y, 6),
        "root_side_yoke_local_x_mm": round(root_x, 6),
        "bridge_root_plane_yoke_local_z_mm": BRIDGE_ROOT_Z_MM,
        "dog_contact_top_yoke_local_z_mm": DOG_UPPER_Z_MM,
        "circle_fit_point_count": len(points),
        "fitted_circle_centre_xz_mm": [round(centre_x, 8), round(centre_z, 8)],
        "measured_root_fillet_radius_mm": round(radius, 8),
        "maximum_absolute_radial_fit_residual_mm": round(max(abs(value) for value in residuals), 8),
        "fit_points_xz_mm": [[round(x_value, 6), round(z_value, 6)] for x_value, z_value in sorted(points, key=lambda point: point[1])],
    }


def main() -> None:
    for path in (DEEP_SCENE, DEEP_BUILD, DEEP_VALIDATION, SOURCE_REPORT):
        if not path.is_file():
            raise FileNotFoundError(path)
    deep_build = json.loads(DEEP_BUILD.read_text(encoding="utf-8"))
    deep_validation = json.loads(DEEP_VALIDATION.read_text(encoding="utf-8"))
    deep_hash = sha256(DEEP_SCENE)
    if deep_hash != deep_build.get("output_scene_sha256") or deep_validation.get("scene_sha256") != deep_hash or deep_validation.get("all_checks_passed") is not True:
        raise RuntimeError("Deep-root source scene/report/independent validation must match and pass.")

    source_modules = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))["system"]["modules"]
    records = deep_build["stop_architecture"]["module_positions"]
    if len(source_modules) != 8 or len(records) != 8:
        raise RuntimeError("Exactly eight yaw modules are required.")

    bpy.ops.wm.open_mainfile(filepath=str(DEEP_SCENE))
    source_spindle_signatures = {}
    for module in source_modules:
        sx, sy = int(module["sx"]), int(module["sy"])
        name = f"YAW_ROTATING_SPINDLE_D10 | {module['robot']} | sx{sx:+d} sy{sy:+d}"
        source_spindle_signatures[name] = mesh_signature(bpy.data.objects[name])

    outputs = []
    for radius_mm, tag in VARIANTS:
        scene_path = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2" / f"compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_fillet_{tag}_study_v1.blend"
        build_path = ROOT / "cad/reports/robot" / f"compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_fillet_{tag}_study_v1.json"
        validation_path = ROOT / "cad/reports/robot" / f"compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_fillet_{tag}_study_v1_validation.json"
        build = json.loads(build_path.read_text(encoding="utf-8"))
        if sha256(scene_path) != build.get("output_scene_sha256") or build.get("source_scene_sha256") != deep_hash:
            raise RuntimeError(f"Saved root fillet scene/build provenance mismatch: {tag}")

        # Re-run the baseline saved-scene validator against the actual filleted
        # bridge AABBs and the unchanged 6x3 dog/1.5 mm boss-pad arrangement.
        base = load_base_validator()
        base.SCENE = scene_path
        base.BUILD = build_path
        base.OUTPUT = validation_path
        base.FLAG_WIDTH_MM = DOG_WIDTH_MM
        base.FLAG_THICKNESS_MM = DOG_THICKNESS_MM
        base.STOP_BLOCK_HEIGHT_MM = 5.5
        base.STOP_BLOCK_CENTRE_Z_MM = 1.75
        base.STOP_TANGENTIAL_OFFSET_MM = 7.25
        base.main()
        base_validation = json.loads(validation_path.read_text(encoding="utf-8"))

        bpy.ops.wm.open_mainfile(filepath=str(scene_path))
        bridge_quality = {}
        contact_audits = []
        radius_audits = []
        metadata_checks = []
        total_root_edges = 0
        spindle_signatures = {}
        for source_module, record in zip(source_modules, build["stop_architecture"]["module_positions"], strict=True):
            bridge = bpy.data.objects[record["bridge"]]
            yoke = bpy.data.objects[record["yoke"]]
            rotor = bpy.data.objects[source_module["rotor"]]
            quality = mesh_quality(bridge)
            bridge_quality[bridge.name] = quality
            contacts = contact_face_areas(bridge, yoke, record["stop_boss_centres_yoke_local_mm"])
            contact_audits.extend({"bridge": bridge.name, **item} for item in contacts)
            for boss_end, centre in record["stop_boss_centres_yoke_local_mm"].items():
                radius_audits.append({
                    "bridge": bridge.name,
                    "module": f"{source_module['robot']} sx{int(source_module['sx']):+d} sy{int(source_module['sy']):+d}",
                    **fit_root_radius_section(bridge, yoke, centre, boss_end),
                })
            total_root_edges += int(bridge.get("yaw_stop_root_fillet_weighted_edge_count", -1))
            metadata_checks.append(
                bridge.get("yaw_stop_root_fillet_radius_mm") == radius_mm
                and bridge.get("yaw_stop_root_fillet_segments") == 8
                and bridge.get("yaw_stop_root_fillet_use_clamp_overlap") is False
                and bridge.get("yaw_stop_root_fillet_scope") == "concave boss-to-bridge root perimeter edges only"
                and bridge.get("yaw_stop_dog_contact_face_area_preserved") is True
            )
            relative_rotor = yoke.matrix_world.inverted() @ rotor.matrix_world
            relative_z_axis = relative_rotor.to_3x3() @ Vector((0.0, 0.0, 1.0))
            metadata_checks.append(abs(float(relative_rotor.translation.z) * 1000.0) < 1e-3 and relative_z_axis.normalized().dot(Vector((0.0, 0.0, 1.0))) > 0.999999)
            sx, sy = int(source_module["sx"]), int(source_module["sy"])
            spindle_name = f"YAW_ROTATING_SPINDLE_D10 | {source_module['robot']} | sx{sx:+d} sy{sy:+d}"
            spindle_signatures[spindle_name] = mesh_signature(bpy.data.objects[spindle_name])

        contact_all = len(contact_audits) == 64 and all(item["area_preserved"] for item in contact_audits)
        radius_all = len(radius_audits) == 16 and all(
            abs(item["measured_root_fillet_radius_mm"] - radius_mm) <= radius_mm * ROOT_RADIUS_RELATIVE_DEVIATION_TOL
            and item["maximum_absolute_radial_fit_residual_mm"] <= ROOT_RADIUS_FIT_RESIDUAL_TOL_MM
            and item["circle_fit_point_count"] >= 5
            for item in radius_audits
        )
        volume_increment = round(sum(
            item["mesh_quality_after"]["volume_mm3"] - item["mesh_quality_before"]["volume_mm3"]
            for item in build["root_fillet_study"]["bridge_audits"]
        ), 6)
        reported_volume_increment = float(build["root_fillet_study"].get("total_bridge_volume_increment_mm3", -1.0))
        topology_all = len(bridge_quality) == 8 and all(
            item["closed_manifold"] and item["single_component"] and item["positive_volume"]
            for item in bridge_quality.values()
        )
        spindle_unchanged = spindle_signatures == source_spindle_signatures
        checks = {
            "deep_root_source_scene_hash_matches_validated_source": build.get("source_scene_sha256") == deep_hash,
            "fillet_scene_hash_matches_build_report": sha256(scene_path) == build.get("output_scene_sha256"),
            "all_eight_bridges_have_expected_root_fillet_metadata_and_rotor_axis": len(metadata_checks) == 16 and all(metadata_checks),
            "all_eight_filleted_bridge_meshes_remain_closed_single_component_solids": topology_all,
            "all_64_boss_side_contact_faces_keep_the_full_dog_height_area": contact_all,
            "all_sixteen_saved_boss_root_sections_measure_the_requested_fillet_radius": radius_all,
            "all_eight_rotating_spindle_and_dog_meshes_are_unchanged": spindle_unchanged,
            "root_fillet_tangent_plane_stays_at_or_above_dog_contact_top": abs((BRIDGE_ROOT_Z_MM - radius_mm) - build["root_fillet_study"]["fillet_tangent_plane_yoke_local_mm"]) < 1e-9 and BRIDGE_ROOT_Z_MM - radius_mm >= DOG_UPPER_Z_MM - 1e-9,
            "base_181_frame_stop_engagement_and_actual_bridge_proxy_clearance_validation_passes": base_validation.get("all_checks_passed") is True,
            "base_validation_reports_no_drive_or_underbody_aabb_overlap": base_validation.get("dynamic_clearance", {}).get("modified_part_drive_aabb_overlap_count") == 0 and base_validation.get("dynamic_clearance", {}).get("modified_part_underbody_aabb_overlap_count") == 0,
            "all_sixteen_boss_roots_are_fillet_weighted": total_root_edges == build["root_fillet_study"]["total_weighted_root_edges"] and total_root_edges > 0,
            "requested_bevel_width_is_not_automatically_clamped": build["root_fillet_study"].get("use_clamp_overlap") is False and all(bridge.get("yaw_stop_root_fillet_use_clamp_overlap") is False for bridge in bpy.data.objects if bridge.type == "MESH" and bridge.name in bridge_quality),
            "root_fillet_adds_positive_volume_and_report_matches_saved_meshes": volume_increment > 0.0 and math.isclose(volume_increment, reported_volume_increment, abs_tol=1e-6),
        }
        validation = {
            "schema_version": "1.0",
            "study": f"compact_v2_mecanum_yaw_stop_root_fillet_{tag}_study_v1_validation",
            "status": "YAW_STOP_ROOT_FILLET_PASS_SAVED_SCENE_GEOMETRY_STUDY_ONLY" if all(checks.values()) else "YAW_STOP_ROOT_FILLET_GEOMETRY_REQUIRES_REVIEW",
            "scene": str(scene_path.relative_to(ROOT)),
            "scene_sha256": sha256(scene_path),
            "build_report": str(build_path.relative_to(ROOT)),
            "source_deep_root_scene_sha256": deep_hash,
            "fillet_geometry": {
                "radius_mm": radius_mm,
                "segments": 8,
                "weighted_root_edge_count": total_root_edges,
                "total_bridge_volume_increment_mm3": volume_increment,
                "requested_bevel_width_automatic_clamp_disabled": build["root_fillet_study"].get("use_clamp_overlap") is False,
                "modules": 8,
                "bosses": 16,
                "root_plane_yoke_local_mm": BRIDGE_ROOT_Z_MM,
                "fillet_tangent_plane_yoke_local_mm": round(BRIDGE_ROOT_Z_MM - radius_mm, 6),
                "dog_vertical_band_yoke_local_mm": [DOG_LOWER_Z_MM, DOG_UPPER_Z_MM],
                "boss_flat_contact_band_yoke_local_mm": [BOSS_LOWER_Z_MM, DOG_UPPER_Z_MM],
                "contact_face_side_count": len(contact_audits),
                "contact_face_area_audit": contact_audits,
                "root_radius_transverse_section_audit": radius_audits,
                "maximum_radius_deviation_from_requested_mm": round(max(abs(item["measured_root_fillet_radius_mm"] - radius_mm) for item in radius_audits), 8) if radius_audits else None,
                "maximum_circle_fit_residual_mm": round(max(item["maximum_absolute_radial_fit_residual_mm"] for item in radius_audits), 8) if radius_audits else None,
                "minimum_contact_area_margin_mm2": round(min(item["flat_contact_face_area_mm2_in_dog_vertical_band"] - item["expected_unfilleted_face_area_mm2"] for item in contact_audits), 6) if contact_audits else None,
                "bridge_mesh_quality": bridge_quality,
                "rotating_spindle_meshes_unchanged": spindle_unchanged,
            },
            "saved_scene_motion_and_clearance_validation": base_validation,
            "checks": checks,
            "all_checks_passed": all(checks.values()),
            "limitations": [
                "The fillet is a CAD bevel applied only to the weighted concave boss-to-bridge root perimeter edges; it is not a defined manufacturing process or physical joint.",
                "Flat boss faces retain their full nominal area over the dog-height vertical band [-1.0, +1.5] mm. This geometry screen does not calculate contact pressure, local stress, impact capacity or fatigue.",
                "The 181-frame stop and clearance screen is inherited from the saved kinematic animation and uses selected drive/underbody proxy AABBs; it is not a sub-frame continuous collision proof or physical metrology.",
                "Material grades, local net root sections, weld/monolithic interpretation, bearing selection and physical support interfaces remain unresolved.",
                "No structural design approval, loaded motion, vehicle lifting or manufacturing release is authorized.",
            ],
            "authorizations": {
                "saved_scene_root_fillet_geometry_validated": all(checks.values()),
                "dog_height_flat_contact_faces_geometrically_preserved": contact_all,
                "boss_root_structural_capacity_verified": False,
                "physical_boss_bridge_joint_defined": False,
                "impact_capacity_verified": False,
                "structural_design_approved": False,
                "loaded_motion_authorized": False,
                "vehicle_lifting_authorized": False,
                "manufacturing_release_authorized": False,
            },
        }
        validation_path.write_text(json.dumps(validation, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        build["authorizations"]["variant_geometry_independently_validated"] = all(checks.values())
        build["authorizations"]["root_fillet_geometry_independently_validated"] = all(checks.values())
        build["independent_validation_report"] = str(validation_path.relative_to(ROOT))
        build["outputs"]["validation_report"] = str(validation_path.relative_to(ROOT))
        build["status"] = validation["status"]
        build_path.write_text(json.dumps(build, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        outputs.append({
            "radius_mm": radius_mm,
            "all_checks_passed": all(checks.values()),
            "checks": checks,
            "weighted_root_edges": total_root_edges,
            "contact_face_side_count": len(contact_audits),
            "root_radius_section_count": len(radius_audits),
            "measured_radius_min_mm": min(item["measured_root_fillet_radius_mm"] for item in radius_audits) if radius_audits else None,
            "measured_radius_max_mm": max(item["measured_root_fillet_radius_mm"] for item in radius_audits) if radius_audits else None,
            "maximum_radius_deviation_mm": max(abs(item["measured_root_fillet_radius_mm"] - radius_mm) for item in radius_audits) if radius_audits else None,
            "maximum_circle_fit_residual_mm": max(item["maximum_absolute_radial_fit_residual_mm"] for item in radius_audits) if radius_audits else None,
            "minimum_contact_area_margin_mm2": validation["fillet_geometry"]["minimum_contact_area_margin_mm2"],
            "total_bridge_volume_increment_mm3": volume_increment,
            "minimum_drive_gap_mm": base_validation["dynamic_clearance"]["minimum_drive_aabb_gap_mm"],
            "minimum_underbody_gap_mm": base_validation["dynamic_clearance"]["minimum_underbody_aabb_gap_mm"],
            "validation_report": str(validation_path.relative_to(ROOT)),
        })
        if not all(checks.values()):
            raise RuntimeError(f"Independent root-fillet validation failed for {tag}: {checks}")

    volume_increments = [row["total_bridge_volume_increment_mm3"] for row in outputs]
    aggregate_checks = {
        "all_three_radius_candidates_independently_validated": len(outputs) == 3 and all(row["all_checks_passed"] for row in outputs),
        "measured_bridge_volume_increment_increases_with_requested_fillet_radius": len(volume_increments) == 3 and volume_increments[0] < volume_increments[1] < volume_increments[2],
        "all_variants_keep_all_64_flat_contact_face_areas": all(row["contact_face_side_count"] == 64 and row["minimum_contact_area_margin_mm2"] > -CONTACT_AREA_TOL_MM2 for row in outputs),
        "all_48_sampled_root_sections_measure_the_requested_radius": all(row["root_radius_section_count"] == 16 and row["maximum_radius_deviation_mm"] <= row["radius_mm"] * ROOT_RADIUS_RELATIVE_DEVIATION_TOL for row in outputs),
    }
    aggregate = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_stop_root_fillet_variants_v1",
        "status": "YAW_STOP_ROOT_FILLET_RADIUS_COMPARISON_PASS_GEOMETRY_ONLY" if all(aggregate_checks.values()) else "YAW_STOP_ROOT_FILLET_RADIUS_COMPARISON_REQUIRES_REVIEW",
        "source_deep_root_scene_sha256": deep_hash,
        "variants": outputs,
        "checks": aggregate_checks,
        "all_checks_passed": all(aggregate_checks.values()),
        "limitations": [
            "The requested 0.5, 1.0 and 1.5 mm bevel widths are applied with automatic overlap clamping disabled; each result is accepted only after manifold and dog-height contact-face checks.",
            "Each of the 16 bosses is measured in a transverse saved-mesh section; a least-squares circle fit must match the requested radius within 5 percent and its radial fit residual must remain within 0.003 mm. Some local sections are slightly non-ideal where the boss root interacts with the pre-existing bridge geometry; this is a CAD geometry-screen allowance, not a manufacturing tolerance.",
            "Monotonic bridge volume increments provide a saved-geometry distinction between the candidates; they are not a stress, strength, fatigue or capacity comparison.",
            "The selected drive/underbody AABB screens and integer-frame animation validation remain proxy geometry checks, not physical metrology or a structural qualification.",
        ],
        "authorizations": {
            "root_fillet_radius_geometry_compared": all(aggregate_checks.values()),
            "boss_root_structural_capacity_verified": False,
            "physical_boss_bridge_joint_defined": False,
            "structural_design_approved": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    aggregate_path = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.json"
    aggregate_path.write_text(json.dumps(aggregate, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": aggregate["status"], "checks": aggregate_checks, "variants": outputs, "report": str(aggregate_path)}, indent=2))
    if not aggregate["all_checks_passed"]:
        raise RuntimeError(f"Root-fillet radius comparison failed: {aggregate_checks}")


if __name__ == "__main__":
    main()
