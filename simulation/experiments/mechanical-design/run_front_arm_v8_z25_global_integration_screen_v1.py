#!/usr/bin/env python3
"""Run the V5 front-arm collision validator with a conditional -19.5 mm root offset.

This is a system-packaging sensitivity, not a physical integration or structural approval.
The V8 RHS/ear geometry is intentionally not superimposed on the unlike V5 boom section.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCENE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SCENE = SCENE_DIR / "elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend"
VALIDATOR = SCENE_DIR / "validate_front_arm_deployment_sequence_v5.py"
BASELINE = ROOT / "cad/reports/robot/front_arm_deployment_sequence_v5_collision_validation.json"
V8_CAD = ROOT / "cad/reports/robot/front_arm_v8_attachment_alternative_family_v1.json"
OUT = ROOT / "cad/reports/robot/front_arm_v8_z25_global_integration_v1.json"
OFFSET_MM = -19.5


def require_file(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Required input not found: {path}")


def main() -> None:
    for path in (SCENE, VALIDATOR, BASELINE, V8_CAD):
        require_file(path)
    blender = shutil.which("blender") or ("/snap/bin/blender" if Path("/snap/bin/blender").exists() else None)
    if not blender:
        raise RuntimeError("Blender executable not found; install Blender 5.x or add it to PATH")

    env = os.environ.copy()
    env["FRONT_ARM_ROOT_OFFSET_Z_MM"] = str(OFFSET_MM)
    env["FRONT_ARM_VALIDATION_OUT"] = str(OUT)
    run = subprocess.run(
        [blender, "-b", "-P", str(VALIDATOR)],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if run.returncode != 0:
        tail = "\n".join((run.stdout + "\n" + run.stderr).splitlines()[-60:])
        raise RuntimeError(f"Blender integration screen failed ({run.returncode}):\n{tail}")
    require_file(OUT)
    conditional = json.loads(OUT.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    v8 = json.loads(V8_CAD.read_text(encoding="utf-8"))

    ears = next(x for x in v8["architectures"] if x["id"] == "external_ears_12mm")
    assumptions = v8["assumptions"]
    phase_names = (
        "lift", "yaw", "stow_slide", "telescope_extension",
        "tip_vertical_alignment", "tip_unfold", "tip_drop",
    )
    phases = {}
    total_states = 0
    total_triangle_intersection_pairs = 0
    for name in phase_names:
        result = conditional[name]
        base = baseline[name]
        collisions = int(result.get("colliding_state_count", len(result.get("colliding_states", []))))
        states = int(result["states"])
        pairs = int(result["total_exact_intersections"])
        total_states += states
        total_triangle_intersection_pairs += pairs
        phases[name] = {
            "sampled_states": states,
            "states_with_exact_triangle_intersections": collisions,
            "states_without_exact_triangle_intersections": states - collisions,
            "exact_triangle_intersection_pairs": pairs,
            "baseline_collision_free": bool(base["collision_free_all_samples"]),
            "conditional_collision_free": bool(result["collision_free_all_samples"]),
        }

    geometry = conditional.get("front_arm_mount_geometry_reference", {})
    mount = geometry.get("Front_Compact_v2_deployed_35", {})
    base_bottom = geometry.get("Front_Left_Telescopic_Base_Bottom", {})
    side_l = geometry.get("Front_Left_Telescopic_Base_Side_L", {})
    side_r = geometry.get("Front_Left_Telescopic_Base_Side_R", {})
    base_dims = base_bottom.get("world_aabb_dimensions_mm")
    if not all((mount, base_dims, side_l, side_r)):
        raise RuntimeError("V5 pivot/boom geometry was not captured by the Blender validator")
    base_parts = [base_bottom, side_l, side_r]
    base_bounds = [part["world_bounds_mm"] for part in base_parts]
    base_outer_bounds = [[
        round(min(item[axis][0] for item in base_bounds), 3),
        round(max(item[axis][1] for item in base_bounds), 3),
    ] for axis in range(3)]
    base_outer_dims = [round(axis[1]-axis[0], 3) for axis in base_outer_bounds]

    v5_stroke = 36.0  # property of Front_Left_Lift_Control_V5 in the source scene
    report = {
        "schema_version": "1.0",
        "study": "front_arm_v8_z25_global_integration_v1",
        "status": "blocked_without_mount_and_lift_redesign",
        "scenario": {
            "type": "conditional_rigid_body_root_translation",
            "assumed_root_z_offset_mm": OFFSET_MM,
            "meaning": "The V5 moving front-arm assembly is translated down 19.5 mm relative to the fixed V5 robot/chassis/vehicle geometry. This tests the kinematic consequence if the Z25 ear mounting datum directly lowers the existing arm root by the inherited V8 delta.",
            "not_a_direct_cad_attachment": True,
        },
        "source_models": {
            "robot_motion_scene": str(SCENE.relative_to(ROOT)),
            "v5_validator": str(VALIDATOR.relative_to(ROOT)),
            "v8_attachment_assumptions": str(V8_CAD.relative_to(ROOT)),
        },
        "interface_geometry_comparison": {
            "v8_external_ear_host_assumption": {
                "rhs_cross_section_mm": assumptions["rhs_mm"],
                "rhs_length_mm_in_local_scene": 100.0,
                "external_ear_dimensions_mm": assumptions["external_ear_mm"],
                "external_ear_mount_center_z_mm": ears["mounting"]["new_center_z_mm"],
                "legacy_mount_center_z_mm": ears["mounting"]["legacy_center_z_mm"],
                "delta_z_mm": ears["mounting"]["delta_z_mm"],
                "physical_measurement": False,
            },
            "actual_v5_robot_mount": {
                "pivot_support_object": "Front_Compact_v2_deployed_35",
                "pivot_support_world_bounds_mm": mount["world_bounds_mm"],
                "pivot_support_world_aabb_dimensions_mm": mount["world_aabb_dimensions_mm"],
                "telescopic_base_bottom_world_aabb_dimensions_mm": base_dims,
                "telescopic_base_outer_envelope_world_aabb_dimensions_mm": base_outer_dims,
                "telescopic_base_outer_envelope_world_bounds_mm": base_outer_bounds,
                "telescopic_base_left_side_world_aabb_dimensions_mm": side_l["world_aabb_dimensions_mm"],
                "telescopic_base_right_side_world_aabb_dimensions_mm": side_r["world_aabb_dimensions_mm"],
                "lift_stroke_mm_in_v5_scene": v5_stroke,
            },
            "direct_host_correspondence_found": False,
            "reason": "V8 is built around a 76 x 88 x 4.5 mm, 100 mm-long RHS scenario. The actual V5 telescopic boom is a 54 x 16 mm envelope, 186 mm-long base section, and the existing pivot support is a separate 34 x 34 x 12 mm block. No matching RHS host or registered V8-to-V5 transform exists in the assembled robot CAD.",
        },
        "conditional_motion_results": {
            "sampled_motion_states": total_states,
            "exact_triangle_intersection_pairs_detected": total_triangle_intersection_pairs,
            "phases": phases,
            "telescopic_internal_interfaces": {
                "sampled_extension_states": conditional["interstage_clearance_validation"]["states"],
                "interface_comparisons": conditional["interstage_clearance_validation"]["total_interface_checks"],
                "exact_triangle_intersections": conditional["interstage_clearance_validation"]["total_exact_triangle_intersections"],
                "collision_free_all_samples": conditional["interstage_clearance_validation"]["collision_free_all_samples"],
            },
            "lock_pin_dimensional_check": {
                "shafts_checked": conditional["lock_pin_fit_validation"]["shafts_checked"],
                "maximum_alignment_error_mm": conditional["lock_pin_fit_validation"]["max_alignment_error_mm"],
                "minimum_radial_clearance_mm": conditional["lock_pin_fit_validation"]["minimum_radial_clearance_mm"],
                "all_shaft_bore_paths_clear": conditional["lock_pin_fit_validation"]["all_shaft_bore_paths_clear"],
            },
            "stored_envelope_after_offset_mm": conditional["stored_envelope_mm"],
            "within_nominal_compact_envelope": conditional["within_nominal_compact_envelope"],
        },
        "kinematic_implication": {
            "existing_v5_lift_stroke_mm": v5_stroke,
            "root_datum_shift_mm": abs(OFFSET_MM),
            "additional_vertical_recovery_to_restore_original_high_pivot_datum_mm": abs(OFFSET_MM),
            "nominal_stroke_if_recovery_is_added_to_current_36mm_stage_mm": v5_stroke + abs(OFFSET_MM),
            "interpretation": "A simple lowered mounting datum consumes 19.5 mm of the current vertical positioning range. Restoring the old upper pivot datum by stroke alone would raise the nominal lift requirement from 36 mm to 55.5 mm; guide span, supports, packaging and the entire motion sequence would then need a new check. This arithmetic is not proof that 55.5 mm is sufficient or collision-free.",
        },
        "engineering_assessment": {
            "external_ears_z25_compatible_without_rework": False,
            "external_ears_architecture_selected": False,
            "short_return_option_selected": False,
            "short_return_option_global_fit_confirmed": False,
            "next_gate": "Register the real host section and its coordinates, redesign the arm-root/pivot support or lift stage for the shifted datum, then rerun the whole collision sweep including covers, cables, fasteners, service access and continuous motion.",
        },
        "limitations": [
            "The V8 ear and RHS are not inserted into the global V5 scene because no common host part or coordinate transform is established.",
            "The conditional test moves the complete front-left moving arm root rigidly; it does not model ear plates, perimeter welds, local support flexibility or load transfer.",
            "The baseline V5 validator's intentional pivot-support exclusion is retained; mounting contact geometry is not collision-tested.",
            "Exact triangle intersections are collision indicators in the modeled proxy geometry; they are not measured interference volumes or stress results.",
            "The collision sweep samples discrete motion states and does not prove continuous swept-volume clearance.",
            "The vehicle underbody and suspension are partly proxy geometry; no physical vehicle fit is certified.",
            "No structural strength, fatigue, weld code, M5 thread capacity, FEA, fabrication release or vehicle lifting authorization is provided.",
        ],
        "authorization": {
            "architecture_selected": False,
            "fit_accepted": False,
            "structural_design_approved": False,
            "FEA_authorized": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_authorized": False,
        },
    }
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "offset_mm": OFFSET_MM,
        "sampled_states": total_states,
        "exact_triangle_intersection_pairs": total_triangle_intersection_pairs,
        "phase_collisions": {k: [v["states_with_exact_triangle_intersections"], v["sampled_states"]] for k, v in phases.items()},
        "v5_base_dimensions_mm": base_outer_dims,
        "v5_pivot_support_dimensions_mm": mount["world_aabb_dimensions_mm"],
        "nominal_lift_stroke_with_recovery_mm": v5_stroke + abs(OFFSET_MM),
        "report": str(OUT.relative_to(ROOT)),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
