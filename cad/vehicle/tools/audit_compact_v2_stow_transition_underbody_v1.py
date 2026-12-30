#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen the staged frame-241 stow transition against 25 underbody proxies.

Both telescope stages are fully retracted. Each staged yaw-bias sample is
replayed; changed rotor descendants and independent raised-path meshes are
checked against the estimated underbody components with V3 interval bounds.
This is a proxy screen, not an engineering or vehicle-lifting release.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
V3_PATH = ROOT / "cad/vehicle/tools/audit_dual_platform_underbody_contact_follow_sweep_v3.py"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend"
BUILDER = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json"
BASE_FRAMES = ROOT / "cad/reports/vehicle/dual_platform_base_frames_v1.json"
UNDERBODY = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
ALIGNMENT = ROOT / "cad/reports/robot/underbody_component_coordinate_alignment_v2.json"
TRANSITION = ROOT / "cad/reports/robot/compact_v2_full_staged_stow_transition_v1.json"
OUTPUT = ROOT / "cad/reports/vehicle/compact_v2_stow_transition_underbody_v1.json"
PATH_RE = re.compile(r"^(Front|Rear)_Arm_([+-]?1)_([+-]?1)_RAISED_PATH_(pad|slide|tip_drop_carriage)$")


def load_core():
    spec = importlib.util.spec_from_file_location("compact_v2_stow_underbody_core", V3_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {V3_PATH}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def parse_label(value):
    side, sx, sy = value.split("/")
    return side, int(sx[2:]), int(sy[2:])


def main():
    core = load_core()
    for path in (SCENE, BUILDER, BASE_FRAMES, UNDERBODY, ALIGNMENT, TRANSITION):
        if not path.is_file():
            raise FileNotFoundError(path)

    builder = core.read_json(BUILDER)
    base = core.read_json(BASE_FRAMES)
    underbody_data = core.read_json(UNDERBODY)
    alignment = core.read_json(ALIGNMENT)
    transition = core.read_json(TRANSITION)
    scene_hash = core.sha256(SCENE)
    if scene_hash != builder["output_scene_sha256"]:
        raise ValueError("Scene hash does not match two-stage builder report")
    if not base.get("all_checks_passed") or not alignment.get("all_checks_passed"):
        raise ValueError("Base-frame/alignment input reports must pass")
    if alignment.get("component_count") != 25:
        raise ValueError("Expected 25 underbody proxy components")
    if transition.get("all_sampled_transitions_surface_clear") is not True:
        raise ValueError("Intermodule staged transition must pass first")
    transition_rows = transition.get("transition_samples", [])
    if not transition_rows or transition.get("sample_count") != len(transition_rows):
        raise ValueError("Transition sample inventory does not reconcile")

    obstacles = core.underbody_models(underbody_data)
    if len(obstacles) != 25:
        raise ValueError(f"Expected 25 underbody components, got {len(obstacles)}")
    candidate = Matrix(base["candidate_robot_native_to_vehicle_transform"]["homogeneous_matrix"])
    if abs(float(candidate.to_3x3().determinant()) - 1.0) > 1e-8:
        raise ValueError("Native-to-vehicle transform is not a proper rotation")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    if (scene.frame_start, scene.frame_end) != (1, 241):
        raise ValueError("Unexpected source scene frame range")
    scene.frame_set(241)
    bpy.context.view_layer.update()

    category_map = dict(core.COLLECTION_CATEGORIES)
    for collection in bpy.data.collections:
        if "Mecanum X pattern" in collection.name:
            category_map[collection.name] = "mecanum_drive"
        elif "drive shaft continuity" in collection.name:
            category_map[collection.name] = "drive_transmission"
    objects = {}
    for collection_name, category in category_map.items():
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            raise KeyError(f"Missing collection {collection_name}")
        for obj in collection.objects:
            if obj.type != "MESH":
                continue
            side = "Front" if "Front" in obj.name else ("Rear" if "Rear" in obj.name else "")
            if not side:
                raise ValueError(f"Cannot identify platform for {obj.name}")
            objects[obj.name] = (obj, category, side, "", None)
    counts = Counter(row[1] for row in objects.values())
    if len(objects) != 516 or dict(counts) != core.EXPECTED_COUNTS:
        raise ValueError(f"Active CAD inventory mismatch: {len(objects)} / {dict(counts)}")

    rotors, yokes = {}, {}
    for obj in bpy.data.objects:
        k = core.module_signs(obj.name, core.ROTOR_RE)
        if k:
            rotors[k] = obj
        k = core.module_signs(obj.name, core.YOKE_RE)
        if k:
            yokes[k] = obj
    if len(rotors) != 8 or len(yokes) != 8:
        raise ValueError("Expected 8 rotor and 8 yoke roots")
    modules = {}
    for k, rotor in rotors.items():
        if rotor.animation_data or yokes[k].animation_data:
            raise ValueError("Root/yoke source animation unexpectedly present")
        modules[k] = {"rotor": rotor, "yoke": yokes[k], "initial": 0.0 if k[1] > 0 else math.pi}

    # Snapshot each independent raised-path mesh at frame 241 before adding
    # the candidate module-specific yaw bias.
    path_objects, path_bases, path_pivots = {}, {}, {}
    for obj in bpy.data.objects:
        m = PATH_RE.match(obj.name)
        if not m or obj.type != "MESH":
            continue
        side, sx_text, sy_text, _kind = m.groups()
        k = (side, int(sx_text), int(sy_text))
        pivot = bpy.data.objects.get(f"{side}_Arm_{k[1]}_{k[2]}_RAISED_PATH_pivot_lift_datum")
        if pivot is None:
            raise KeyError(f"Missing pivot datum for {obj.name}")
        path_objects[obj.name] = k
        path_bases[obj.name] = obj.matrix_world.copy()
        path_pivots[obj.name] = pivot.matrix_world.translation.copy()
    if len(path_objects) != 24:
        raise ValueError(f"Expected 24 independent raised-path meshes, got {len(path_objects)}")

    classified = {}
    for name, (obj, category, side, _group, _key) in objects.items():
        rotor = core.ancestor_with_prefix(obj, "YAW_ROTOR_ROOT |")
        yoke = core.ancestor_with_prefix(obj, "PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE |")
        if obj.name.startswith("PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE |"):
            yoke = obj
        if rotor is not None:
            group, key = "rotor", core.module_signs(rotor.name, core.ROTOR_RE)
        elif yoke is not None:
            group, key = "yoke", core.module_signs(yoke.name, core.YOKE_RE)
        elif name in path_objects:
            group, key = "path", None
        else:
            group, key = "static", None
        classified[name] = (obj, category, side, group, key)
    rotor_mesh_count = sum(r[3] == "rotor" for r in classified.values())
    yoke_mesh_count = sum(r[3] == "yoke" for r in classified.values())
    if rotor_mesh_count < 100 or yoke_mesh_count < 10:
        raise ValueError(f"Unexpected rotor/yoke hierarchy sizes: {rotor_mesh_count}/{yoke_mesh_count}")

    # Verify V6 contact mesh parentage to the matching Stage2 telescopes.
    contact_count = contact_stage2_count = 0
    contact_mismatches = []
    for name, (obj, _cat, _side, _group, module_key) in classified.items():
        if obj.get("contact_source") != "wheel_contact_shoes_prototype_v6":
            continue
        contact_count += 1
        parent = obj.parent
        stage_key = core.module_signs(parent.name, core.STAGE2_RE) if parent else None
        if stage_key == module_key and obj.get("contact_shoe_following_stage2"):
            contact_stage2_count += 1
        else:
            contact_mismatches.append({"mesh": name, "parent": parent.name if parent else None})

    current = {parse_label(k): float(v) for k, v in transition["initial_bias_by_module"].items()}
    expected_final = {parse_label(k): float(v) for k, v in transition["final_bias_by_module"].items()}
    if set(current) != set(modules) or set(expected_final) != set(modules):
        raise ValueError("Transition bias map does not cover all eight modules")

    affected_by_module = {}
    for k in modules:
        affected = []
        for name, row in classified.items():
            group, module_key = row[3], row[4]
            if (group == "rotor" and module_key == k) or (group == "path" and path_objects[name] == k):
                affected.append(name)
        affected_by_module[k] = sorted(affected)
    affected_total = sum(len(v) for v in affected_by_module.values())
    if affected_total != rotor_mesh_count + len(path_objects):
        raise ValueError("Affected rotor/path mesh inventory does not reconcile")

    def apply_pose(bias_map):
        scene.frame_set(241)
        for k, module in modules.items():
            sx, sy = k[1], k[2]
            module["rotor"].location.z = core.PIVOT_STOWED_Z_MM / 1000.0
            module["rotor"].rotation_euler = (
                0.0, 0.0, module["initial"] + sx * sy * math.radians(bias_map[k])
            )
            module["yoke"].location.z = core.PIVOT_STOWED_Z_MM / 1000.0
        bpy.context.view_layer.update()
        for name, k in path_objects.items():
            sx, sy = k[1], k[2]
            delta = sx * sy * math.radians(bias_map[k])
            centre = path_pivots[name]
            rotation = Matrix.Rotation(delta, 4, "Z")
            bpy.data.objects[name].matrix_world = (
                Matrix.Translation(centre) @ rotation @ Matrix.Translation(-centre) @ path_bases[name]
            )
        bpy.context.view_layer.update()
        return bpy.context.evaluated_depsgraph_get()

    def capture_subset(names):
        subset = {name: classified[name] for name in names}
        return core.capture_states(subset, rotors, yokes, candidate, bpy.context.evaluated_depsgraph_get())

    # Seed one minimum record for every robot-mesh / underbody-component pair.
    depsgraph = apply_pose(current)
    state_cache = core.capture_states(classified, rotors, yokes, candidate, depsgraph)
    pair_min = {}
    for name, (_obj, category, side, _group, _key) in classified.items():
        for obstacle in obstacles:
            gap = core.obstacle_gap(state_cache[name]["bounds"], obstacle)
            pair_min[(name, obstacle["id"])] = {
                "part": name, "category": category, "platform": side,
                "underbody_component": obstacle["id"], "shape": obstacle["shape"],
                "gap_mm": round(gap, 6), "phase": "STOW_TRANSITION_START_SAFE_MAP",
                "interval": [0, 0], "method": "STATIC_ENDPOINT_AABB_OR_TUBE_CENTRELINE_LOWER_BOUND",
            }

    interval_evaluations = affected_mesh_interval_count = 0
    sample_summaries, unresolved_samples = [], []
    for row in transition_rows:
        moving = parse_label(row["moving_module"])
        old_bias, new_bias = float(current[moving]), float(row["bias_deg"])
        if int(row["sample_index"]) == 1 and abs(old_bias - float(row["start_bias_deg"])) > 1e-5:
            raise ValueError(f"Transition segment discontinuity for {row['moving_module']}")
        current[moving] = new_bias
        apply_pose(current)
        names = affected_by_module[moving]
        updated = capture_subset(names)
        delta_yaw = math.radians(new_bias - old_bias)
        interval = [int(row["global_sample"]) - 1, int(row["global_sample"])]
        sample_min, sample_nonpositive = float("inf"), 0
        for name in names:
            _obj, category, side, group, _module_key = classified[name]
            before, after = state_cache[name], updated[name]
            swept, path_bound = core.interval_swept_bounds(
                before, after, delta_yaw if group == "rotor" else 0.0, 0.0
            )
            for obstacle in obstacles:
                gap = core.obstacle_gap(swept, obstacle)
                sample_min = min(sample_min, gap)
                pair_key = (name, obstacle["id"])
                if gap < pair_min[pair_key]["gap_mm"]:
                    pair_min[pair_key] = {
                        "part": name, "category": category, "platform": side,
                        "underbody_component": obstacle["id"], "shape": obstacle["shape"],
                        "gap_mm": round(gap, 6), "phase": "SEQUENCED_STOW_BIAS_TRANSITION",
                        "interval": interval, "method": "CONSERVATIVE_INTERVAL_SWEPT_AABB_WITH_TUBE_CENTRELINE_REFINEMENT",
                        "point_path_bound_mm": round(path_bound, 6), "moving_module": row["moving_module"],
                    }
                if gap <= 0.0:
                    sample_nonpositive += 1
                interval_evaluations += 1
            state_cache[name] = after
        affected_mesh_interval_count += len(names)
        if sample_nonpositive:
            unresolved_samples.append({
                "global_sample": row["global_sample"], "moving_module": row["moving_module"],
                "nonpositive_pair_count": sample_nonpositive, "minimum_lower_bound_mm": round(sample_min, 6),
            })
        sample_summaries.append({
            "global_sample": row["global_sample"], "moving_module": row["moving_module"],
            "bias_from_deg": round(old_bias, 6), "bias_to_deg": round(new_bias, 6),
            "affected_mesh_count": len(names), "pair_interval_evaluations": len(names) * len(obstacles),
            "minimum_proxy_lower_bound_mm": round(sample_min, 6),
            "nonpositive_pair_evaluations": sample_nonpositive,
        })

    if current != expected_final:
        raise ValueError("Final replayed bias map differs from transition report")
    if len(pair_min) != len(objects) * len(obstacles):
        raise ValueError(f"Unique pair inventory incomplete: {len(pair_min)}")
    pairs = sorted(pair_min.values(), key=lambda r: r["gap_mm"])
    unresolved = [r for r in pairs if r["gap_mm"] <= 0.0]
    minimum_by_category = {}
    for row in pairs:
        old = minimum_by_category.get(row["category"])
        if old is None or row["gap_mm"] < old["clearance_lower_bound_mm"]:
            minimum_by_category[row["category"]] = {
                "clearance_lower_bound_mm": row["gap_mm"], "platform": row["platform"],
                "part": row["part"], "underbody_component": row["underbody_component"],
                "phase": row["phase"], "interval": row["interval"],
            }

    clearance_pass = len(unresolved) == 0
    checks = {
        "scene_hash_matches_builder_report": scene_hash == builder["output_scene_sha256"],
        "base_frames_and_alignment_inputs_pass": bool(base["all_checks_passed"]) and bool(alignment["all_checks_passed"]),
        "25_underbody_proxy_components_loaded": len(obstacles) == 25,
        "active_robot_mesh_inventory_is_516": len(objects) == 516 and dict(counts) == core.EXPECTED_COUNTS,
        "eight_rotor_and_yoke_modules_found": len(modules) == 8,
        "all_24_independent_raised_path_meshes_found": len(path_objects) == 24,
        "all_32_v6_contact_meshes_parented_to_matching_stage2": contact_count == 32 and contact_stage2_count == 32 and not contact_mismatches,
        "all_transition_samples_replayed": len(sample_summaries) == len(transition_rows),
        "all_12900_unique_robot_underbody_pairs_reconciled": len(pairs) == 12900,
        "every_changed_rotor_and_raised_path_mesh_screened": interval_evaluations > 0,
        "all_conservative_proxy_lower_bounds_positive": clearance_pass,
    }
    report = {
        "schema_version": "1.0",
        "status": "STOW_TRANSITION_UNDERBODY_PROXY_INTERVAL_SCREEN_PASSES" if clearance_pass else "STOW_TRANSITION_UNDERBODY_PROXY_INTERVAL_SCREEN_HAS_UNRESOLVED_BOUNDS",
        "engineering_release": "NOT_RELEASED",
        "scope": "Frame-241 staged yaw-bias transition after both telescope stages are fully retracted; changed rotor descendants and independent raised-path meshes are screened against 25 estimated underbody proxies with V3 conservative interval bounds.",
        "transition_sample_count": len(sample_summaries),
        "robot_mesh_count": len(objects),
        "underbody_component_count": len(obstacles),
        "unique_robot_underbody_pairs": len(pairs),
        "affected_mesh_interval_evaluations": interval_evaluations,
        "affected_mesh_interval_count": affected_mesh_interval_count,
        "unresolved_nonpositive_pair_count": len(unresolved),
        "unresolved_transition_samples": unresolved_samples,
        "minimum_swept_clearance_lower_bound_mm": pairs[0]["gap_mm"],
        "minimum_pair": pairs[0],
        "minimum_by_robot_category": minimum_by_category,
        "closest_pairs": pairs[:100],
        "unresolved_pairs": unresolved[:300],
        "unresolved_pairs_truncated": len(unresolved) > 300,
        "transition_sample_summaries": sample_summaries,
        "source_files": {
            "v3_underbody_core": {"path": str(V3_PATH.relative_to(ROOT)), "sha256": core.sha256(V3_PATH)},
            "scene": {"path": str(SCENE.relative_to(ROOT)), "sha256": scene_hash},
            "builder_report": {"path": str(BUILDER.relative_to(ROOT)), "sha256": core.sha256(BUILDER)},
            "base_frames": {"path": str(BASE_FRAMES.relative_to(ROOT)), "sha256": core.sha256(BASE_FRAMES)},
            "underbody_components": {"path": str(UNDERBODY.relative_to(ROOT)), "sha256": core.sha256(UNDERBODY)},
            "underbody_alignment": {"path": str(ALIGNMENT.relative_to(ROOT)), "sha256": core.sha256(ALIGNMENT)},
            "staged_transition_report": {"path": str(TRANSITION.relative_to(ROOT)), "sha256": core.sha256(TRANSITION)},
            "auditor": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": core.sha256(Path(__file__).resolve())},
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "clearance_screen_passes": clearance_pass,
        "screen_assessment": {
            "all_proxy_pair_lower_bounds_strictly_positive": clearance_pass,
            "minimum_lower_bound_is_acceptable_design_margin": False,
            "warning": "The components are estimated proxies, not OEM CAD/surveyed surfaces; positive bounds are not an approved clearance or release margin.",
        },
        "limitations": [
            "The 25 underbody components are estimated proxies, not OEM CAD or surveyed installed surfaces.",
            "This uses V3 conservative swept AABB bounds with centreline-distance refinement for tube proxies; it is not a complete exact mesh-mesh continuous collision proof.",
            "The transition is evaluated only at frame 241 after both telescope stages are fully retracted.",
            "The 0.5-degree samples are converted to conservative interval point-path bounds; box and ellipsoid obstacles remain at swept-AABB level.",
            "No actuator dynamics, brakes, locks, loads, tyre deformation, contact pressure, retention, fasteners, strength, fatigue, tolerances, physical fit or vehicle lifting is qualified.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)), "all_checks_passed": report["all_checks_passed"],
        "clearance_screen_passes": clearance_pass, "transition_samples": len(sample_summaries),
        "unique_robot_underbody_pairs": len(pairs), "affected_mesh_interval_evaluations": interval_evaluations,
        "unresolved_nonpositive_pairs": len(unresolved), "minimum_lower_bound_mm": pairs[0]["gap_mm"],
        "minimum_pair": pairs[0],
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
