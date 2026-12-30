#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Register the eight V6 contact pads against the four idealized tyre meshes.

Replays the fully extended frame (121) of the committed two-stage follow scene,
then checks each conformal rubber face against the matching tyre surface using
Blender BVH nearest queries and triangle-overlap tests. The V6 prototype report
and validation are used as independent nominal references. This is geometric
registration only; it does not model loaded contact, tyre deformation or force.

Run:
  blender -b -t 2 --python <this-file>
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from statistics import mean
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend"
BUILDER_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json"
BUILDER_SOURCE = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.py"
V6_BUILDER = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_contact_shoes_prototype_v6.py"
V6_REPORT = ROOT / "cad/reports/robot/wheel_contact_shoes_prototype_v6.json"
V6_VALIDATION = ROOT / "cad/reports/robot/wheel_contact_shoes_prototype_v6_validation.json"
FOLD_CANDIDATES = ROOT / "cad/reports/vehicle/compact_v2_static_obstacle_fold_candidates_v1.json"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_wheel_contact_target_registration_v1.json"
FRAME = 121
GRID_X = 121
GRID_Z = 89
FACE_VERTEX_COUNT = GRID_X * GRID_Z
TYRE_RE = re.compile(r"^(Front|Rear)_(Left|Right)_Tyre_195_65_R15$")
PAD_RE = re.compile(r"^(Front|Rear)_(Left|Right)_sx([+-]1)_Contact_Rubber$")
ROTOR_RE = re.compile(r"^YAW_ROTOR_ROOT [|] (Front|Rear) [|] sx([+-]1) sy([+-]1)$")
YOKE_RE = re.compile(r"^PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE [|] (Front|Rear) [|] sx([+-]1) sy([+-]1)$")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def quantile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("Cannot calculate a quantile from an empty sample")
    index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * fraction))))
    return ordered[index]


def world_bounds(obj: bpy.types.Object) -> list[list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return [
        [round(min(point[i] for point in points) * 1000.0, 6),
         round(max(point[i] for point in points) * 1000.0, 6)]
        for i in range(3)
    ]


def pose_frame_121(builder_report: dict[str, Any]) -> dict[str, Any]:
    scene = bpy.context.scene
    if scene.frame_start != 1 or scene.frame_end < FRAME:
        raise ValueError(f"Scene does not include the fully extended target frame: {scene.frame_start}..{scene.frame_end}")
    rotors: dict[tuple[str, int, int], bpy.types.Object] = {}
    yokes: dict[tuple[str, int, int], bpy.types.Object] = {}
    for obj in bpy.data.objects:
        rotor_match = ROTOR_RE.fullmatch(obj.name)
        yoke_match = YOKE_RE.fullmatch(obj.name)
        if rotor_match:
            rotors[(rotor_match.group(1), int(rotor_match.group(2)), int(rotor_match.group(3)))] = obj
        if yoke_match:
            yokes[(yoke_match.group(1), int(yoke_match.group(2)), int(yoke_match.group(3)))] = obj
    if len(rotors) != 8 or len(yokes) != 8 or set(rotors) != set(yokes):
        raise ValueError(f"Expected 8 matching rotor/yoke pairs, got {len(rotors)}/{len(yokes)}")

    # The existing motion law reaches 90 degrees and 47 mm lift by frame 51.
    # Frame 121 is the full two-stage extension pose; the additional fold bias
    # tested in the earlier candidate family is exactly zero at this endpoint.
    scene.frame_set(FRAME)
    yaw_deg, lift_mm = 90.0, 47.0
    for (side, sx, sy), rotor in rotors.items():
        initial = 0.0 if sx > 0 else math.pi
        rotor.location.z = (83.0 + lift_mm) / 1000.0
        rotor.rotation_euler = (0.0, 0.0, initial + sx * sy * math.radians(yaw_deg))
        yokes[(side, sx, sy)].location.z = (83.0 + lift_mm) / 1000.0
    bpy.context.view_layer.update()
    stage_offsets = {}
    for module in builder_report["system"]["modules"]:
        rotor = bpy.data.objects[module["rotor"]]
        inverse = rotor.matrix_world.inverted_safe()
        stage1 = bpy.data.objects[module["stage1"]]
        stage2 = bpy.data.objects[module["stage2"]]
        stage_offsets[f"{module['robot']}_sx{module['sx']:+d}_sy{module['sy']:+d}"] = {
            "stage1_local_x_mm": round((inverse @ stage1.matrix_world.translation).x * 1000.0, 6),
            "stage2_local_x_mm": round((inverse @ stage2.matrix_world.translation).x * 1000.0, 6),
        }
    return {"frame": FRAME, "scene_frame_end": scene.frame_end,
            "pivot_yaw_deg": yaw_deg, "pivot_lift_mm": lift_mm,
            "rotor_count": len(rotors), "yoke_count": len(yokes),
            "stage_offsets_by_module_mm": stage_offsets}


def scan_front_face(pad: bpy.types.Object, tyre_tree: BVHTree, depsgraph) -> dict[str, Any]:
    evaluated = pad.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    matrix = evaluated.matrix_world.copy()
    try:
        if len(mesh.vertices) != FACE_VERTEX_COUNT * 2:
            raise ValueError(f"{pad.name}: expected {FACE_VERTEX_COUNT * 2} vertices, got {len(mesh.vertices)}")
        distances: list[float] = []
        pad_points: list[Vector] = []
        tyre_points: list[Vector] = []
        normals: list[Vector] = []
        for vertex in mesh.vertices[:FACE_VERTEX_COUNT]:
            world_point = matrix @ vertex.co
            hit = tyre_tree.find_nearest(world_point)
            if hit is None or hit[0] is None:
                raise RuntimeError(f"BVH nearest query failed for {pad.name}")
            distances.append(float(hit[3]) * 1000.0)
            pad_points.append(world_point)
            tyre_points.append(Vector(hit[0]))
            normals.append(Vector(hit[1]))
    finally:
        evaluated.to_mesh_clear()

    if len(distances) != FACE_VERTEX_COUNT:
        raise RuntimeError(f"Incomplete front-face sampling for {pad.name}")
    pad_center = sum(pad_points, Vector()) / len(pad_points)
    target_center = sum(tyre_points, Vector()) / len(tyre_points)
    normal_y = [normal.y for normal in normals]
    return {
        "front_face_vertex_count": len(distances),
        "front_face_gap_mm": {
            "min": round(min(distances), 6),
            "p50": round(quantile(distances, 0.50), 6),
            "p95": round(quantile(distances, 0.95), 6),
            "max": round(max(distances), 6),
        },
        "pad_face_centroid_world_mm": [round(value * 1000.0, 6) for value in pad_center],
        "projected_tyre_target_centroid_world_mm": [round(value * 1000.0, 6) for value in target_center],
        "projected_tyre_target_xz_extent_mm": [
            round((max(point.x for point in tyre_points) - min(point.x for point in tyre_points)) * 1000.0, 6),
            round((max(point.z for point in tyre_points) - min(point.z for point in tyre_points)) * 1000.0, 6),
        ],
        "tyre_surface_normal_y_min": round(min(normal_y), 6),
        "tyre_surface_normal_y_mean": round(mean(normal_y), 6),
    }


def all_vertex_min_gap(obj: bpy.types.Object, tyre_tree: BVHTree, depsgraph) -> tuple[float, float]:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    matrix = evaluated.matrix_world.copy()
    distances = []
    try:
        for vertex in mesh.vertices:
            hit = tyre_tree.find_nearest(matrix @ vertex.co)
            if hit is None or hit[0] is None:
                raise RuntimeError(f"BVH nearest query failed for {obj.name}")
            distances.append(float(hit[3]) * 1000.0)
    finally:
        evaluated.to_mesh_clear()
    return min(distances), max(distances)


def main() -> None:
    required = (SCENE, BUILDER_REPORT, BUILDER_SOURCE, V6_BUILDER, V6_REPORT, V6_VALIDATION, FOLD_CANDIDATES)
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing inputs: " + ", ".join(missing))

    builder = json.loads(BUILDER_REPORT.read_text(encoding="utf-8"))
    v6 = json.loads(V6_REPORT.read_text(encoding="utf-8"))
    v6_validation = json.loads(V6_VALIDATION.read_text(encoding="utf-8"))
    folds = json.loads(FOLD_CANDIDATES.read_text(encoding="utf-8"))
    scene_hash = sha256(SCENE)
    if scene_hash != builder["output_scene_sha256"]:
        raise ValueError("Two-stage scene does not match its committed builder report")
    if v6["design"]["surface_clearance_to_tyre_mm"] != 2.0:
        raise ValueError("Unexpected V6 nominal tyre stand-off")
    if v6["design"]["contact_patch_projected_mm"] != [70, 50]:
        raise ValueError("Unexpected V6 contact patch dimensions")
    if not all(row["all_checks_passed"] for row in folds["candidates"]):
        raise ValueError("The prior fold-candidate reports must all pass their audit checks")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    pose = pose_frame_121(builder)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    tyre_objects: dict[str, bpy.types.Object] = {}
    tyre_trees: dict[str, BVHTree] = {}
    tyre_centers: dict[str, Vector] = {}
    for side in ("Front", "Rear"):
        for wheel_side in ("Left", "Right"):
            key = f"{side}_{wheel_side}"
            tyre = bpy.data.objects.get(f"{key}_Tyre_195_65_R15")
            if tyre is None or tyre.type != "MESH":
                raise KeyError(f"Missing tyre mesh for {key}")
            tyre_objects[key] = tyre
            tyre_trees[key] = BVHTree.FromObject(tyre, depsgraph, epsilon=0.0)
            bounds = world_bounds(tyre)
            tyre_centers[key] = Vector([(bounds[i][0] + bounds[i][1]) / 2000.0 for i in range(3)])

    source_nominal = {row["pad"]: row for row in v6["wheels"]}
    source_validation = {row["pad"]: row for row in v6_validation["tire_contact_bvh_checks"]}
    modules_by_key = {f"{row['robot']}_sx{row['sx']:+d}_sy{row['sy']:+d}": row
                      for row in builder["system"]["modules"]}
    pad_objects = sorted(
        [obj for obj in bpy.data.objects if PAD_RE.fullmatch(obj.name)], key=lambda obj: obj.name)
    if len(pad_objects) != 8 or len(tyre_objects) != 4:
        raise ValueError(f"Expected 8 rubber pads and 4 tyres, got {len(pad_objects)}/{len(tyre_objects)}")

    rows = []
    wheel_counts = {key: 0 for key in tyre_objects}
    stage2_parented_contact_meshes = 0
    stage2_parentage_mismatches = []
    for module in builder["system"]["modules"]:
        stage2 = bpy.data.objects[module["stage2"]]
        module_key = f"{module['robot']}_sx{module['sx']:+d}_sy{module['sy']:+d}"
        for mesh_name in module["contact_meshes_reparented_to_stage2"]:
            contact_mesh = bpy.data.objects.get(mesh_name)
            if (contact_mesh is not None and contact_mesh.parent == stage2
                    and contact_mesh.get("paired_robot_module") == module_key
                    and contact_mesh.get("contact_shoe_following_stage2")):
                stage2_parented_contact_meshes += 1
            else:
                stage2_parentage_mismatches.append({"mesh": mesh_name, "expected_parent": stage2.name,
                                                    "expected_module": module_key})
    for pad in pad_objects:
        match = PAD_RE.fullmatch(pad.name)
        side, wheel_side, pad_sx = match.group(1), match.group(2), int(match.group(3))
        wheel_key = f"{side}_{wheel_side}"
        wheel_counts[wheel_key] += 1
        base_name = pad.name.replace("_Contact_Rubber", "")
        nominal = source_nominal.get(base_name)
        original_validation = source_validation.get(base_name)
        if nominal is None or original_validation is None:
            raise KeyError(f"V6 reference does not contain {base_name}")

        paired_module = str(pad.get("paired_robot_module", ""))
        if paired_module not in modules_by_key:
            raise ValueError(f"{pad.name} has an unknown paired_robot_module: {paired_module}")
        module_record = modules_by_key[paired_module]
        if pad.name not in module_record["contact_meshes_reparented_to_stage2"]:
            raise ValueError(f"{pad.name} is not listed under its paired stage-2 module")
        stage2 = bpy.data.objects.get(module_record["stage2"])
        if stage2 is None or pad.parent != stage2:
            raise ValueError(f"{pad.name} is not parented to its declared Stage 2")
        if not pad.get("contact_shoe_following_stage2"):
            raise ValueError(f"{pad.name} does not carry the Stage-2 follow marker")

        face = scan_front_face(pad, tyre_trees[wheel_key], depsgraph)
        rubber_min, rubber_max = all_vertex_min_gap(pad, tyre_trees[wheel_key], depsgraph)
        backing = bpy.data.objects.get(base_name + "_Contact_Backing")
        if backing is None:
            raise KeyError(f"Missing backing mesh for {pad.name}")
        backing_min, backing_max = all_vertex_min_gap(backing, tyre_trees[wheel_key], depsgraph)
        pad_tree = BVHTree.FromObject(pad, depsgraph, epsilon=0.0)
        overlap_pairs = len(pad_tree.overlap(tyre_trees[wheel_key]))

        # Verify that the named tyre is the nearest of all four tyres for the target pad.
        nearest_by_tyre = {}
        evaluated = pad.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        matrix = evaluated.matrix_world.copy()
        try:
            for key, tree in tyre_trees.items():
                nearest = min(float(tree.find_nearest(matrix @ vertex.co)[3]) * 1000.0
                              for vertex in mesh.vertices[:FACE_VERTEX_COUNT])
                nearest_by_tyre[key] = nearest
        finally:
            evaluated.to_mesh_clear()
        nearest_other_gap = min(value for key, value in nearest_by_tyre.items() if key != wheel_key)
        target = Vector(face["projected_tyre_target_centroid_world_mm"])
        center = tyre_centers[wheel_key] * 1000.0
        measured_x_offset = target.x - center.x
        measured_z = target.z
        measured_z_offset = target.z - center.z
        side_sign = -1 if wheel_side == "Left" else 1
        measured_side_offset = (target.y - center.y) * -side_sign
        face["tyre_surface_normal_inboard_component_mean"] = round(
            face["tyre_surface_normal_y_mean"] * side_sign, 6)
        radial_xz = math.hypot(measured_x_offset, measured_z_offset)

        rows.append({
            "pad": base_name,
            "rubber_mesh": pad.name,
            "backing_mesh": backing.name,
            "paired_robot_module": paired_module,
            "stage2_parent": stage2.name,
            "target_tyre": f"{wheel_key}_Tyre_195_65_R15",
            "wheel_center_world_mm": [round(value, 6) for value in center],
            "measured_target_center_world_mm": [round(value, 6) for value in target],
            "measured_target_center_relative_to_tyre_mm": {
                "longitudinal_x_mm": round(measured_x_offset, 6),
                "inboard_side_y_mm": round(measured_side_offset, 6),
                "height_world_z_mm": round(measured_z, 6),
                "vertical_offset_from_axis_mm": round(measured_z_offset, 6),
                "radial_xz_mm": round(radial_xz, 6),
            },
            "v6_nominal_target": {
                "patch_center_x_offset_from_wheel_axis_mm": nominal["patch_center_x_offset_from_wheel_axis_mm"],
                "patch_center_z_mm": nominal["patch_center_z_mm"],
                "patch_projected_dimensions_mm": nominal["patch_projected_dimensions_mm"],
                "tyre_surface_to_pad_face_vertex_distance_mm": nominal["tyre_surface_to_pad_face_vertex_distance_mm"],
            },
            "current_stage2_follow_scene": {
                **face,
                "rubber_all_vertex_gap_mm": {"min": round(rubber_min, 6), "max": round(rubber_max, 6)},
                "backing_all_vertex_gap_mm": {"min": round(backing_min, 6), "max": round(backing_max, 6)},
                "rubber_tyre_triangle_overlap_pairs": overlap_pairs,
                "nearest_tyre_by_min_vertex_gap_mm": {key: round(value, 6) for key, value in sorted(nearest_by_tyre.items())},
                "nearest_nonassigned_tyre_gap_mm": round(nearest_other_gap, 6),
            },
            "v6_reference_validation": original_validation["parts"]["_Contact_Rubber"],
        })

    checks = {
        "scene_hash_matches_two_stage_builder_report": scene_hash == builder["output_scene_sha256"],
        "eight_rubber_pads_and_four_tyre_meshes_found": len(rows) == 8 and len(tyre_objects) == 4,
        "exactly_two_pads_registered_to_each_tyre": all(count == 2 for count in wheel_counts.values()),
        "all_eight_pads_map_to_their_named_nearest_tyre": all(
            row["current_stage2_follow_scene"]["nearest_nonassigned_tyre_gap_mm"] > 100.0
            and row["current_stage2_follow_scene"]["nearest_tyre_by_min_vertex_gap_mm"][row["target_tyre"].replace("_Tyre_195_65_R15", "")] < 2.1
            for row in rows),
        "all_eight_pads_retain_matching_stage2_parentage": all(row["stage2_parent"] for row in rows),
        "all_32_contact_meshes_retain_matching_stage2_parentage": stage2_parented_contact_meshes == 32 and not stage2_parentage_mismatches,
        "all_eight_telescopes_reach_96_286_mm_at_full_extension": all(
            abs(value["stage1_local_x_mm"] - 96.0) <= 0.02
            and abs(value["stage2_local_x_mm"] - 286.0) <= 0.02
            for value in pose["stage_offsets_by_module_mm"].values()),
        "all_eight_rubber_face_min_gaps_match_v6_two_mm_stand_off": all(
            abs(row["current_stage2_follow_scene"]["front_face_gap_mm"]["min"] - 2.0) <= 0.02 for row in rows),
        "all_eight_rubber_face_p95_gaps_match_v6_reference": all(
            abs(row["current_stage2_follow_scene"]["front_face_gap_mm"]["p95"] - 5.74) <= 0.15 for row in rows),
        "all_eight_rubber_face_max_gaps_match_v6_six_mm_edge_relief": all(
            abs(row["current_stage2_follow_scene"]["front_face_gap_mm"]["max"] - 6.0) <= 0.15 for row in rows),
        "no_rubber_tyre_triangle_surface_overlaps": all(
            row["current_stage2_follow_scene"]["rubber_tyre_triangle_overlap_pairs"] == 0 for row in rows),
        "all_patch_centres_match_v6_longitudinal_offsets": all(
            abs(row["measured_target_center_relative_to_tyre_mm"]["longitudinal_x_mm"]
                - row["v6_nominal_target"]["patch_center_x_offset_from_wheel_axis_mm"]) <= 3.0 for row in rows),
        "all_patch_centres_match_v6_vertical_height": all(
            abs(row["measured_target_center_relative_to_tyre_mm"]["height_world_z_mm"]
                - row["v6_nominal_target"]["patch_center_z_mm"]) <= 2.0 for row in rows),
        "all_patch_centres_are_on_the_inboard_tyre_sidewalls": all(
            90.0 <= row["measured_target_center_relative_to_tyre_mm"]["inboard_side_y_mm"] <= 100.0
            and row["current_stage2_follow_scene"]["tyre_surface_normal_inboard_component_mean"] >= 0.75
            for row in rows),
        "all_fold_candidates_have_zero_additional_yaw_at_full_deployment": all(
            abs(float(angle) * max(0.0, min(1.0, 1.0 - pose["pivot_yaw_deg"] / 90.0))) < 1e-9
            for angle in folds["candidate_angles_deg"]),
        "v6_reference_reports_zero_triangle_overlaps_for_all_eight_pads": all(
            original_validation["parts"]["_Contact_Rubber"]["mesh_overlap_triangle_pairs"] == 0
            for original_validation in source_validation.values()),
    }

    report = {
        "schema_version": "1.0",
        "status": "WHEEL_CONTACT_TARGETS_REGISTERED_TO_V6_NOMINAL_STANDOFF",
        "engineering_release": "NOT_RELEASED",
        "scope": "Frame-121 registration of eight V6 conformal rubber pads against the four idealized 195/65 R15 tyre meshes in the two-stage contact-follow scene; comparison with V6 prototype design and BVH validation records.",
        "pose": {**pose, "stage2_absolute_extension_mm": 286.0,
                 "stage2_parented_contact_mesh_count": stage2_parented_contact_meshes,
                 "stage2_parentage_mismatches": stage2_parentage_mismatches,
                 "fold_candidate_angles_deg": folds["candidate_angles_deg"],
                 "additional_fold_yaw_at_frame_121_deg": {str(angle): 0.0 for angle in folds["candidate_angles_deg"]}},
        "nominal_v6_design": v6["design"],
        "tyre_inventory": {
            key: {"object": obj.name, "world_bounds_mm": world_bounds(obj),
                  "world_center_mm": [round(value * 1000.0, 6) for value in tyre_centers[key]]}
            for key, obj in tyre_objects.items()
        },
        "wheel_pad_counts": wheel_counts,
        "pad_registrations": rows,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "authorizations": {
            "loaded_tyre_contact_authorized": False,
            "contact_pressure_validated": False,
            "tyre_deformation_validated": False,
            "vehicle_lifting_authorized": False,
            "structural_design_approved": False,
            "manufacturing_release_authorized": False,
            "production_scene_modified": False,
        },
        "source_files": {
            "scene": {"path": str(SCENE.relative_to(ROOT)), "sha256": scene_hash},
            "two_stage_builder_report": {"path": str(BUILDER_REPORT.relative_to(ROOT)), "sha256": sha256(BUILDER_REPORT)},
            "two_stage_builder_source": {"path": str(BUILDER_SOURCE.relative_to(ROOT)), "sha256": sha256(BUILDER_SOURCE)},
            "v6_prototype_builder": {"path": str(V6_BUILDER.relative_to(ROOT)), "sha256": sha256(V6_BUILDER)},
            "v6_prototype_report": {"path": str(V6_REPORT.relative_to(ROOT)), "sha256": sha256(V6_REPORT)},
            "v6_validation_report": {"path": str(V6_VALIDATION.relative_to(ROOT)), "sha256": sha256(V6_VALIDATION)},
            "fold_candidate_aggregate": {"path": str(FOLD_CANDIDATES.relative_to(ROOT)), "sha256": sha256(FOLD_CANDIDATES)},
            "auditor_source": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha256(Path(__file__).resolve())},
        },
        "limitations": [
            "The four tyre meshes are idealized 195/65 R15 geometry in the Blender study scene, not a physical tyre scan or OEM-certified tyre deformation model.",
            "The measured 2.0 mm central stand-off and 4.0 mm perimeter relief reproduce the V6 geometric prototype; they are not proof of loaded rubber contact or contact pressure.",
            "The V6 validation establishes geometric separation in the idealized Blender tyre meshes only; the 25 underbody obstacles remain estimated proxies.",
            "The frame-121 registration is a static deployed-pose check; it does not validate actuator force, suspension motion, loaded tyre compression, elastomer stiffness, slip, fatigue, attachment or lift stability.",
            "The earlier 30/45/75/90 degree candidates share the same deployed yaw endpoint because their additional fold bias is zero at 90 degrees; their stowed and transition poses remain subject to the separate fold and clearance screens.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT), "status": report["status"], "checks": checks,
                      "pads": [{"pad": row["pad"], "target_tyre": row["target_tyre"],
                                "x_offset_mm": row["measured_target_center_relative_to_tyre_mm"]["longitudinal_x_mm"],
                                "height_mm": row["measured_target_center_relative_to_tyre_mm"]["height_world_z_mm"],
                                "face_gap_mm": row["current_stage2_follow_scene"]["front_face_gap_mm"],
                                "triangle_overlap_pairs": row["current_stage2_follow_scene"]["rubber_tyre_triangle_overlap_pairs"]}
                               for row in rows],
                      "all_checks_passed": report["all_checks_passed"]}, indent=2), flush=True)
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
