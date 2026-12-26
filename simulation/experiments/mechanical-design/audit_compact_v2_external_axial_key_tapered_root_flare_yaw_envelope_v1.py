#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sample the sharp root-flare clamp against selected vehicle proxies over a yaw scenario."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json"
REPORT = ROOT / "cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.json"
ROTOR_NAME = "YAW_ROTOR_ROOT | Front | sx-1 sy-1"
TEST_FRAME = 121
YAW_OFFSETS_DEG = tuple(range(0, 91))
AABB_EPSILON_MM = 1e-6
VOLUME_COLLISION_THRESHOLD_MM3 = 0.001
VEHICLE_PREFIXES = (
    "HOLLOW_SIDE_RAIL | Front |",
    "RAIL_TOP_ACCESS_COVER | Front |",
    "KEEP_OUT_front_subframe_center_brace",
    "KEEP_OUT_front_subframe_rear_crossmember",
    "KEEP_OUT_front_engine_sump_guard",
    "KEEP_OUT_front_left_lower_arm_inner",
    "KEEP_OUT_front_left_lower_arm_outer",
    "KEEP_OUT_front_under_cover_left",
    "KEEP_OUT_front_under_cover_right",
    "SE2025_Lower_Body_With_Wheel_Arches",
    "SE2025_Front_Lower_Bumper_Lip",
    "YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assembly_components():
    names = [
        "ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH",
        "ROOT_CLAMP_BOTTOM_CAP",
        "ROOT_CLAMP_NEGATIVE_SIDE_CHEEK",
        "ROOT_CLAMP_POSITIVE_SIDE_CHEEK",
    ]
    for index, suffix in ((1, "N"), (1, "P"), (2, "N"), (2, "P")):
        names.extend(
            [
                f"ROOT_CLAMP_M6_BOLT_SHAFT_{index}{suffix}",
                f"ROOT_CLAMP_M6_HEAD_{index}{suffix}",
                f"ROOT_CLAMP_M6_NUT_{index}{suffix}",
            ]
        )
    return [bpy.data.objects[name] for name in names]


def bounds_in_rotor_frame(obj, rotor):
    inverse = rotor.matrix_world.inverted()
    points = [inverse @ (obj.matrix_world @ Vector(corner)) for corner in obj.bound_box]
    return [
        [min(point[axis] for point in points) * 1000.0, max(point[axis] for point in points) * 1000.0]
        for axis in range(3)
    ]


def separation_mm(a, b):
    delta = []
    for axis in range(3):
        if a[axis][1] < b[axis][0]:
            delta.append(b[axis][0] - a[axis][1])
        elif b[axis][1] < a[axis][0]:
            delta.append(a[axis][0] - b[axis][1])
        else:
            delta.append(0.0)
    return delta


def exact_intersection_volume_mm3(a, b):
    temp = bpy.data.objects.new("_TEMP_ROOT_FLARE_YAW_INTERSECTION", a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    modifier = temp.modifiers.new("_TEMP_EXACT_INTERSECTION", "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.context.view_layer.objects.active = temp
    temp.select_set(True)
    bpy.context.view_layer.update()
    if "FINISHED" not in bpy.ops.object.modifier_apply(modifier=modifier.name):
        raise RuntimeError(f"Exact intersection failed: {a.name} / {b.name}")
    mesh = temp.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    volume = abs(bm.calc_volume(signed=True)) * abs(temp.matrix_world.to_3x3().determinant()) * 1e9
    bm.free()
    bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def main():
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    scene_hash = digest(SCENE)
    if build.get("output_scene_sha256") != scene_hash:
        raise RuntimeError("Sharp-flare scene hash does not match its builder report.")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    scene.frame_set(TEST_FRAME)
    bpy.context.view_layer.update()
    rotor = bpy.data.objects[ROTOR_NAME]
    base_yaw_rad = rotor.rotation_euler.z
    base_yaw_deg = math.degrees(base_yaw_rad)
    if not math.isclose(base_yaw_deg, -90.0, abs_tol=1e-5):
        raise RuntimeError(f"Unexpected saved rotor yaw {base_yaw_deg:.6f} degrees; expected -90 degrees.")

    assembly = assembly_components()
    clamps = [
        obj
        for obj in bpy.data.objects
        if obj.type == "MESH"
        and obj not in assembly
        and any(obj.name.startswith(prefix) for prefix in VEHICLE_PREFIXES)
    ]
    clamps = sorted(clamps, key=lambda obj: obj.name)
    if len(assembly) != 16 or len(clamps) != 14:
        raise RuntimeError(f"Expected 16 clamp/fastener parts and 14 selected vehicle proxies; found {len(assembly)} and {len(clamps)}.")

    angle_summary = []
    collisions = []
    exact_candidate_samples = []
    total_pairs = total_aabb_candidates = total_exact_tests = 0
    global_minimum_positive_gap_mm = None
    global_minimum_positive_gap_case = None

    for offset_deg in YAW_OFFSETS_DEG:
        rotor.rotation_euler.z = base_yaw_rad + math.radians(offset_deg)
        bpy.context.view_layer.update()
        clamp_bounds = {obj.name: bounds_in_rotor_frame(obj, rotor) for obj in assembly}
        vehicle_bounds = {obj.name: bounds_in_rotor_frame(obj, rotor) for obj in clamps}
        angle_candidates = angle_exact_tests = angle_collisions = 0
        angle_min_positive_gap_mm = None
        angle_min_positive_gap_case = None

        for component in assembly:
            cb = clamp_bounds[component.name]
            for vehicle in clamps:
                vb = vehicle_bounds[vehicle.name]
                delta = separation_mm(cb, vb)
                total_pairs += 1
                distance = math.sqrt(sum(value * value for value in delta))
                is_candidate = distance <= AABB_EPSILON_MM
                if is_candidate:
                    angle_candidates += 1
                    total_aabb_candidates += 1
                    angle_exact_tests += 1
                    total_exact_tests += 1
                    volume = exact_intersection_volume_mm3(component, vehicle)
                    hit = volume > VOLUME_COLLISION_THRESHOLD_MM3
                    if hit:
                        angle_collisions += 1
                        collisions.append(
                            {
                                "yaw_offset_deg": offset_deg,
                                "rotor_world_yaw_deg": round(base_yaw_deg + offset_deg, 6),
                                "clamp_component": component.name,
                                "vehicle_proxy": vehicle.name,
                                "intersection_volume_mm3": round(volume, 6),
                            }
                        )
                    if len(exact_candidate_samples) < 500:
                        exact_candidate_samples.append(
                            {
                                "yaw_offset_deg": offset_deg,
                                "clamp_component": component.name,
                                "vehicle_proxy": vehicle.name,
                                "intersection_volume_mm3": round(volume, 6),
                                "collision": hit,
                            }
                        )
                elif angle_min_positive_gap_mm is None or distance < angle_min_positive_gap_mm:
                    angle_min_positive_gap_mm = distance
                    angle_min_positive_gap_case = {
                        "clamp_component": component.name,
                        "vehicle_proxy": vehicle.name,
                        "aabb_separation_rotor_frame_mm": [round(value, 6) for value in delta],
                    }

        if angle_min_positive_gap_mm is not None and (
            global_minimum_positive_gap_mm is None or angle_min_positive_gap_mm < global_minimum_positive_gap_mm
        ):
            global_minimum_positive_gap_mm = angle_min_positive_gap_mm
            global_minimum_positive_gap_case = {
                "yaw_offset_deg": offset_deg,
                "rotor_world_yaw_deg": round(base_yaw_deg + offset_deg, 6),
                "minimum_positive_aabb_distance_mm": round(angle_min_positive_gap_mm, 6),
                **angle_min_positive_gap_case,
            }
        angle_summary.append(
            {
                "yaw_offset_deg": offset_deg,
                "rotor_world_yaw_deg": round(base_yaw_deg + offset_deg, 6),
                "pairs_screened": len(assembly) * len(clamps),
                "aabb_candidates": angle_candidates,
                "exact_tests": angle_exact_tests,
                "exact_collisions": angle_collisions,
                "minimum_positive_aabb_distance_mm": (
                    round(angle_min_positive_gap_mm, 6) if angle_min_positive_gap_mm is not None else None
                ),
                "minimum_positive_gap_pair": angle_min_positive_gap_case,
            }
        )

    expected_pairs = len(YAW_OFFSETS_DEG) * len(assembly) * len(clamps)
    integrity_checks = {
        "scene_hash_matches_builder_report": scene_hash == build["output_scene_sha256"],
        "tested_saved_frame_is_121": TEST_FRAME == 121,
        "saved_rotor_yaw_is_minus_90_degrees": math.isclose(base_yaw_deg, -90.0, abs_tol=1e-5),
        "sixteen_clamp_and_fastener_components_found": len(assembly) == 16,
        "fourteen_selected_vehicle_proxy_meshes_found": len(clamps) == 14,
        "all_91_integer_yaw_offsets_screened": len(angle_summary) == 91
        and [row["yaw_offset_deg"] for row in angle_summary] == list(range(91)),
        "all_20384_component_proxy_pairs_screened": total_pairs == expected_pairs == 20384,
        "every_aabb_candidate_received_exact_boolean_test": total_aabb_candidates == total_exact_tests,
    }
    clearance_free = not collisions
    result = {
        "schema_version": "1.0",
        "study": "compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1",
        "status": (
            "SHARP_FLARE_CLEAR_OF_SELECTED_VEHICLE_PROXIES_FOR_SAMPLED_0_TO_90_DEG_YAW"
            if clearance_free and all(integrity_checks.values())
            else "SHARP_FLARE_YAW_SWEEP_COLLISION_REQUIRES_REVIEW"
        ),
        "scene": str(SCENE.relative_to(ROOT)),
        "scene_sha256": scene_hash,
        "builder_report": str(BUILD.relative_to(ROOT)),
        "tested_frame": TEST_FRAME,
        "rotor_object": ROTOR_NAME,
        "saved_rotor_yaw_deg": round(base_yaw_deg, 6),
        "yaw_scenario": {
            "offset_range_deg": [0, 90],
            "offset_increment_deg": 1,
            "sample_count": len(YAW_OFFSETS_DEG),
            "resulting_rotor_world_yaw_range_deg": [round(base_yaw_deg, 6), round(base_yaw_deg + 90.0, 6)],
            "range_basis": "Exploratory scenario borrowed from the separate yaw-bearing-cartridge study; no operating travel or hard stops are defined for this root-clamp scene.",
        },
        "clamp_component_count": len(assembly),
        "vehicle_proxy_count": len(clamps),
        "vehicle_proxy_names": [obj.name for obj in clamps],
        "pairs_per_angle": len(assembly) * len(clamps),
        "total_pairs_screened": total_pairs,
        "total_aabb_candidates": total_aabb_candidates,
        "total_exact_tests": total_exact_tests,
        "aabb_disjoint_pairs": total_pairs - total_aabb_candidates,
        "exact_collision_count": len(collisions),
        "exact_collisions": collisions,
        "exact_candidate_samples": exact_candidate_samples,
        "global_minimum_positive_aabb_distance_mm": (
            round(global_minimum_positive_gap_mm, 6) if global_minimum_positive_gap_mm is not None else None
        ),
        "global_minimum_positive_gap_case": global_minimum_positive_gap_case,
        "angle_summary": angle_summary,
        "integrity_checks": integrity_checks,
        "all_integrity_checks_passed": all(integrity_checks.values()),
        "selected_proxy_sampled_angles_collision_free": clearance_free,
        "limitations": [
            "The 0..90 degree offset range is a screening scenario inherited from a separate yaw-cartridge study, not a verified operating range or hard-stop definition for this clamp assembly.",
            "The saved rotor starts at -90 degrees; this study offsets that pose to sample world yaw from -90 to 0 degrees.",
            "Only fourteen selected front vehicle, rail, keep-out and yaw-bearing mesh proxies are checked; the complete vehicle CAD and unmodeled parts are excluded.",
            "Ninety-one integer-degree samples do not provide continuous-angle collision detection between samples.",
            "The clamp and M6 hardware are CAD proxies; fastener engagement, tool access, tolerances, dynamic suspension, loaded deflection and structural capacity are not assessed.",
        ],
        "authorizations": {
            "selected_proxy_integer_degree_sweep_completed": len(angle_summary) == 91,
            "selected_proxy_sampled_angles_collision_free": clearance_free,
            "root_clamp_operating_yaw_range_established": False,
            "continuous_yaw_clearance_verified": False,
            "complete_vehicle_clearance_verified": False,
            "dynamic_suspension_clearance_verified": False,
            "loaded_deflection_verified": False,
            "structural_release": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "status": result["status"],
                "yaw_samples": len(angle_summary),
                "total_pairs": total_pairs,
                "AABB_candidates": total_aabb_candidates,
                "exact_tests": total_exact_tests,
                "exact_collisions": len(collisions),
                "minimum_positive_aabb_gap_mm": result["global_minimum_positive_aabb_distance_mm"],
                "all_integrity_checks_passed": result["all_integrity_checks_passed"],
                "colliding_angles": sorted({item["yaw_offset_deg"] for item in collisions}),
                "report": str(REPORT),
            },
            indent=2,
        )
    )
    if not all(integrity_checks.values()):
        raise RuntimeError(f"Root-flare yaw sweep integrity checks failed: {integrity_checks}")


if __name__ == "__main__":
    main()
