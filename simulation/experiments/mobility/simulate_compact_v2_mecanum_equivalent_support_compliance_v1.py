#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sensitivity screen for equivalent vertical compliance at each Mecanum roller support.

This is a transparent spring/geometry surrogate, not a calibrated structural,
contact, bearing, or vehicle model. It uses the same derived roller OBJ and
kinematic frame as the rigid MuJoCo contact-distribution screen.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
MESH = ROOT / "assets/meshes/mecanum/compact_v2_mecanum_roller_contact_v1.obj"
MESH_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_contact_mesh_v1.json"
RIGID_CONTACT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_ground_contact_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_equivalent_support_compliance_v1.json"
CSV_OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_equivalent_support_compliance_v1.csv"

ROLLER_COUNT = 9
ROLLER_CENTRELINE_RADIUS_M = 0.0352
ROLLER_SKEW_DEG = 45.0
PHASE_STEP_DEG = 0.5
LOAD_CASES_N = {
    "front_provisional": 1865.96,
    "rear_provisional": 1243.97,
}
# Broad illustrative range only; these are not measured support properties.
SUPPORT_STIFFNESSES_N_PER_M = (
    100_000.0,
    250_000.0,
    500_000.0,
    1_000_000.0,
    2_000_000.0,
    5_000_000.0,
    10_000_000.0,
    50_000_000.0,
    100_000_000.0,
)
HANDEDNESS = (("RIGHT", 1), ("LEFT", -1))
ACTIVE_FORCE_THRESHOLD_FRACTION = 0.001
ACTIVE_FORCE_THRESHOLD_MIN_N = 0.5


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_obj_vertices(path: Path) -> list[tuple[float, float, float]]:
    vertices: list[tuple[float, float, float]] = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith("v "):
                parts = line.split()
                if len(parts) < 4:
                    raise ValueError(f"Malformed OBJ vertex in {path}: {line.rstrip()}")
                vertices.append((float(parts[1]), float(parts[2]), float(parts[3])))
    if len(vertices) < 4:
        raise ValueError(f"Expected a non-empty roller mesh in {path}")
    return vertices


def roller_contact_heights_m(
    vertices: list[tuple[float, float, float]], phase_deg: float, hand: int
) -> list[float]:
    """Return the wheel-centre height at first ground touch for each roller.

    The local-to-world rotation uses the same radial / skewed-axle frame as the
    rigid MuJoCo screen. Each value is the negative minimum world-Z coordinate
    of the transformed collision-mesh vertices, relative to wheel centre.
    """
    phase = math.radians(phase_deg)
    skew = math.radians(ROLLER_SKEW_DEG)
    heights: list[float] = []
    for index in range(ROLLER_COUNT):
        angle = 2.0 * math.pi * index / ROLLER_COUNT + phase
        radial = (math.cos(angle), 0.0, math.sin(angle))
        tangent = (-math.sin(angle), 0.0, math.cos(angle))
        axis = (
            tangent[0] * math.cos(skew),
            hand * math.sin(skew),
            tangent[2] * math.cos(skew),
        )
        axis_norm = math.sqrt(sum(value * value for value in axis))
        axis = tuple(value / axis_norm for value in axis)
        # local_y = cross(axis, radial), matching the source MuJoCo frame.
        local_y = (
            axis[1] * radial[2] - axis[2] * radial[1],
            axis[2] * radial[0] - axis[0] * radial[2],
            axis[0] * radial[1] - axis[1] * radial[0],
        )
        y_norm = math.sqrt(sum(value * value for value in local_y))
        local_y = tuple(value / y_norm for value in local_y)
        # R's world-Z row, where columns are radial, local_y, and axle axis.
        world_z_row = (radial[2], local_y[2], axis[2])
        min_world_z = min(
            ROLLER_CENTRELINE_RADIUS_M * radial[2]
            + vx * world_z_row[0]
            + vy * world_z_row[1]
            + vz * world_z_row[2]
            for vx, vy, vz in vertices
        )
        heights.append(-min_world_z)
    return heights


def solve_equal_support_springs(
    contact_heights_m: list[float],
    *,
    wheel_load_n: float,
    stiffness_n_per_m: float,
) -> dict[str, Any]:
    """Solve parallel unilateral springs carrying a prescribed vertical load.

    Spring i carries k * max(0, h_i - H), where h_i is its first-touch wheel
    centre height and H is the loaded wheel-centre height. Solve H so the sum
    of all spring reactions equals the prescribed wheel normal load.
    """
    if len(contact_heights_m) != ROLLER_COUNT:
        raise ValueError(f"Expected {ROLLER_COUNT} roller contact heights")
    if wheel_load_n <= 0.0 or stiffness_n_per_m <= 0.0:
        raise ValueError("Wheel load and support stiffness must be positive")

    descending = sorted(contact_heights_m, reverse=True)
    loaded_centre_height = None
    for active_count in range(1, ROLLER_COUNT + 1):
        candidate = (
            sum(descending[:active_count]) - wheel_load_n / stiffness_n_per_m
        ) / active_count
        upper_valid = candidate <= descending[active_count - 1] + 1e-12
        lower_valid = active_count == ROLLER_COUNT or candidate >= descending[active_count] - 1e-12
        if upper_valid and lower_valid:
            loaded_centre_height = candidate
            break
    if loaded_centre_height is None:
        raise ArithmeticError("Could not find a consistent active spring set")

    deflections_m = [max(0.0, height - loaded_centre_height) for height in contact_heights_m]
    reactions_n = [stiffness_n_per_m * value for value in deflections_m]
    total_reaction_n = sum(reactions_n)
    threshold_n = max(
        ACTIVE_FORCE_THRESHOLD_MIN_N,
        wheel_load_n * ACTIVE_FORCE_THRESHOLD_FRACTION,
    )
    active_indices = [index for index, value in enumerate(reactions_n) if value >= threshold_n]
    max_reaction_n = max(reactions_n)
    sink_mm = 1000.0 * (max(contact_heights_m) - loaded_centre_height)
    return {
        "loaded_wheel_centre_height_mm": 1000.0 * loaded_centre_height,
        "equivalent_support_sink_mm": sink_mm,
        "roller_support_deflections_mm": [1000.0 * value for value in deflections_m],
        "roller_normal_reactions_n": reactions_n,
        "active_roller_count": len(active_indices),
        "active_roller_indices": active_indices,
        "max_roller_normal_reaction_n": max_reaction_n,
        "max_roller_load_share_percent": 100.0 * max_reaction_n / wheel_load_n,
        "concentration_factor_vs_equal_nine_way": max_reaction_n / (wheel_load_n / ROLLER_COUNT),
        "total_normal_reaction_n": total_reaction_n,
        "normal_load_balance_error_percent": 100.0 * (total_reaction_n - wheel_load_n) / wheel_load_n,
        "equilibrium_screen_pass": abs(total_reaction_n - wheel_load_n) <= max(1e-7, wheel_load_n * 1e-10),
    }


def summarize_group(rows: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for row in rows:
        key = str(row["active_roller_count"])
        counts[key] = counts.get(key, 0) + 1
    return {
        "phase_count": len(rows),
        "phase_cases_by_active_roller_count": dict(sorted(counts.items(), key=lambda item: int(item[0]))),
        "minimum_active_roller_count": min(row["active_roller_count"] for row in rows),
        "maximum_active_roller_count": max(row["active_roller_count"] for row in rows),
        "maximum_roller_normal_reaction_n": max(row["max_roller_normal_reaction_n"] for row in rows),
        "maximum_roller_load_share_percent": max(row["max_roller_load_share_percent"] for row in rows),
        "maximum_concentration_factor_vs_equal_nine_way": max(row["concentration_factor_vs_equal_nine_way"] for row in rows),
        "maximum_equivalent_support_sink_mm": max(row["equivalent_support_sink_mm"] for row in rows),
        "maximum_absolute_equilibrium_error_percent": max(abs(row["normal_load_balance_error_percent"]) for row in rows),
        "all_equilibrium_screens_pass": all(row["equilibrium_screen_pass"] for row in rows),
    }


def run_audit(phase_step_deg: float = PHASE_STEP_DEG) -> dict[str, Any]:
    if not (0.0 < phase_step_deg <= 40.0):
        raise ValueError("phase_step_deg must be in the interval (0, 40]")
    if (not SCENE.is_file() or not MESH.is_file() or not MESH_REPORT.is_file()
            or not RIGID_CONTACT_REPORT.is_file()):
        raise FileNotFoundError("Required source scene, derived OBJ, provenance report, or rigid-contact report is missing")

    mesh_report = json.loads(MESH_REPORT.read_text(encoding="utf-8"))
    rigid_report = json.loads(RIGID_CONTACT_REPORT.read_text(encoding="utf-8"))
    if rigid_report.get("audit") != "compact_v2_mecanum_roller_ground_contact_v1":
        raise RuntimeError("Unexpected rigid-contact reference report")
    if rigid_report.get("source", {}).get("scene_sha256") != mesh_report["source_scene_sha256"]:
        raise RuntimeError("Rigid-contact reference and derived roller mesh use different scene revisions")
    if sha256(SCENE) != mesh_report["source_scene_sha256"]:
        raise RuntimeError("Source Blender scene hash differs from the roller-mesh provenance report")
    if sha256(MESH) != mesh_report["obj_sha256"]:
        raise RuntimeError("Derived roller OBJ hash differs from its provenance report")
    if mesh_report.get("physical_component") is not False:
        raise RuntimeError("Expected the source roller mesh to remain explicitly non-physical")
    vertices = load_obj_vertices(MESH)
    if len(vertices) != mesh_report["source_mesh_vertices"]:
        raise RuntimeError("OBJ vertex count differs from the provenance report")

    phase_values: list[float] = []
    phase = 0.0
    while phase <= 40.0 + 1e-9:
        phase_values.append(round(phase, 8))
        phase += phase_step_deg
    if abs(phase_values[-1] - 40.0) > 1e-8:
        phase_values.append(40.0)

    rows: list[dict[str, Any]] = []
    for stiffness in SUPPORT_STIFFNESSES_N_PER_M:
        for hand_name, hand in HANDEDNESS:
            for load_name, load_n in LOAD_CASES_N.items():
                for phase_deg in phase_values:
                    heights = roller_contact_heights_m(vertices, phase_deg, hand)
                    solved = solve_equal_support_springs(
                        heights,
                        wheel_load_n=load_n,
                        stiffness_n_per_m=stiffness,
                    )
                    rows.append({
                        "support_stiffness_n_per_m": stiffness,
                        "support_stiffness_n_per_mm": stiffness / 1000.0,
                        "handedness": hand_name,
                        "load_case": load_name,
                        "target_normal_load_n": load_n,
                        "wheel_phase_deg": phase_deg,
                        "roller_first_touch_centre_heights_mm": [1000.0 * value for value in heights],
                        **solved,
                    })

    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        group_name = (
            f"{row['support_stiffness_n_per_m']:.0f}N_per_m:"
            f"{row['handedness']}:{row['load_case']}"
        )
        groups.setdefault(group_name, []).append(row)
    summaries = {name: summarize_group(group) for name, group in groups.items()}

    high_stiffness_rows = [
        row for row in rows
        if row["support_stiffness_n_per_m"] == max(SUPPORT_STIFFNESSES_N_PER_M)
    ]
    high_stiffness_groups: dict[str, list[dict[str, Any]]] = {}
    for row in high_stiffness_rows:
        key = f"{row['handedness']}:{row['load_case']}"
        high_stiffness_groups.setdefault(key, []).append(row)
    rigid_reference_groups: dict[str, list[dict[str, Any]]] = {}
    for row in rigid_report["cases"]:
        key = f"{row['handedness']}:{row['load_case']}"
        rigid_reference_groups.setdefault(key, []).append(row)
    rigid_limit_comparison = {}
    for name, group in high_stiffness_groups.items():
        reference = rigid_reference_groups[name]
        high_counts = {
            str(count): sum(row["active_roller_count"] == count for row in group)
            for count in range(1, ROLLER_COUNT + 1)
        }
        reference_counts = {
            str(count): sum(row["active_roller_count"] == count for row in reference)
            for count in range(1, ROLLER_COUNT + 1)
        }
        rigid_limit_comparison[name] = {
            "high_stiffness_phase_cases_by_active_roller_count": {k: v for k, v in high_counts.items() if v},
            "rigid_mujoco_phase_cases_by_active_roller_count": {k: v for k, v in reference_counts.items() if v},
            "matches_rigid_mujoco_source_counts": high_counts == reference_counts,
        }

    return {
        "audit": "compact_v2_mecanum_equivalent_support_compliance_v1",
        "status": "PARAMETRIC_EQUIVALENT_VERTICAL_SUPPORT_SPRING_SCREEN_NOT_PHYSICAL_VALIDATION",
        "source": {
            "scene": mesh_report["source_scene"],
            "scene_sha256": mesh_report["source_scene_sha256"],
            "roller_mesh": str(MESH.relative_to(ROOT)),
            "roller_mesh_sha256": mesh_report["obj_sha256"],
            "source_object": mesh_report["source_object"],
            "rigid_contact_reference_report": str(RIGID_CONTACT_REPORT.relative_to(ROOT)),
            "rigid_contact_reference_sha256": sha256(RIGID_CONTACT_REPORT),
            "rigid_contact_reference_audit": rigid_report["audit"],
            "source_mesh_vertices": len(vertices),
            "source_mesh_faces": mesh_report["source_mesh_faces"],
            "source_physical_component": False,
        },
        "model": {
            "description": "Nine unilateral, equal-stiffness vertical springs connect the rigid wheel carrier to the nine roller support points. The rigid roller mesh supplies each support point's first-touch height; the prescribed wheel normal load is equilibrated by spring reactions.",
            "roller_count": ROLLER_COUNT,
            "roller_centreline_radius_mm": 1000.0 * ROLLER_CENTRELINE_RADIUS_M,
            "roller_skew_angle_deg": ROLLER_SKEW_DEG,
            "phase_interval_deg": [0.0, 40.0],
            "phase_step_deg": phase_step_deg,
            "phase_periodicity_basis": "nine identical rollers at 40-degree circumferential pitch",
            "load_cases_n": LOAD_CASES_N,
            "support_stiffness_values_n_per_m": list(SUPPORT_STIFFNESSES_N_PER_M),
            "support_stiffness_values_n_per_mm": [value / 1000.0 for value in SUPPORT_STIFFNESSES_N_PER_M],
            "stiffness_values_are_measured": False,
            "spring_force_law": "F_i = k * max(0, h_i - H)",
            "equilibrium_equation": "sum(F_i) = prescribed wheel normal load",
            "active_roller_threshold_n": "max(0.5, 0.001 * target_normal_load_n)",
        },
        "scenario_count": len(rows),
        "all_equilibrium_screens_pass": all(row["equilibrium_screen_pass"] for row in rows),
        "group_summaries": summaries,
        "high_stiffness_rigid_limit_comparison": rigid_limit_comparison,
        "cases": rows,
        "limitations": [
            "The nine roller bodies and carrier are geometrically rigid; the model replaces all roller-to-carrier compliance by one equal vertical linear spring per roller.",
            "The spring stiffness values are broad illustrative scenarios, not measured pin, bearing, support, elastomer, or carrier properties.",
            "The model uses only the minimum transformed OBJ vertex height per roller; it does not calculate a distributed contact patch, local pressure, or elastic deformation of the roller barrel.",
            "Floor compliance, friction, tangential traction, roller spin, bearing drag, axial loads, pin bending, support rotation, clearances, wear, and manufacturing tolerances are omitted.",
            "The wheel reactions 1865.96 N front and 1243.97 N rear are provisional scenario inputs, not measured wheel loads.",
            "This is a static vertical equilibrium surrogate; it does not represent vehicle dynamics, shock, braking, acceleration, uneven-floor transients, or multi-wheel load transfer.",
            "The high-stiffness comparison is a discrete 0.5-degree phase-sample comparison with the existing rigid MuJoCo contact screen, not proof that the surrogate is a physical contact model.",
        ],
        "authorizations": {
            "roller_load_sharing_validated": False,
            "pin_strength_validated": False,
            "bearing_selection_authorized": False,
            "structural_analysis_authorized": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }


def write_outputs(report: dict[str, Any]) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # Keep full case-level data in CSV; JSON is the compact traceability/summary index.
    json_report = {key: value for key, value in report.items() if key != "cases"}
    json_report["detailed_case_rows"] = len(report["cases"])
    json_report["detailed_case_csv"] = str(CSV_OUTPUT.relative_to(ROOT))
    OUTPUT.write_text(json.dumps(json_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    columns = (
        "support_stiffness_n_per_m", "support_stiffness_n_per_mm", "handedness",
        "load_case", "target_normal_load_n", "wheel_phase_deg",
        "active_roller_count", "active_roller_indices", "max_roller_normal_reaction_n",
        "max_roller_load_share_percent", "concentration_factor_vs_equal_nine_way",
        "equivalent_support_sink_mm", "loaded_wheel_centre_height_mm",
        "total_normal_reaction_n", "normal_load_balance_error_percent",
        "equilibrium_screen_pass", "roller_normal_reactions_n",
        "roller_support_deflections_mm", "roller_first_touch_centre_heights_mm",
    )
    with CSV_OUTPUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in report["cases"]:
            writer.writerow({
                key: json.dumps(row[key], ensure_ascii=False) if isinstance(row[key], list) else row[key]
                for key in columns
            })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase-step-deg", type=float, default=PHASE_STEP_DEG)
    args = parser.parse_args()
    report = run_audit(args.phase_step_deg)
    write_outputs(report)
    print(json.dumps({
        "audit": report["audit"],
        "scenario_count": report["scenario_count"],
        "all_equilibrium_screens_pass": report["all_equilibrium_screens_pass"],
        "high_stiffness_rigid_limit_comparison": report["high_stiffness_rigid_limit_comparison"],
        "json": str(OUTPUT.relative_to(ROOT)),
        "csv": str(CSV_OUTPUT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
