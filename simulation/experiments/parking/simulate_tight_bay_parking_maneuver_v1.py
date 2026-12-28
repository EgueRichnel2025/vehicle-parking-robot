#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen a slow kinematic parking path into the single vacant north bay.

The existing parking MJCF is read-only. Vehicle pose is set directly in MjData
at sampled reference states; MuJoCo is used for geometry/contact checks, not
for force-driven vehicle dynamics, steering or controller tracking.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import sys
from typing import Any

import mujoco
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.simulation.parking_geometry import OrientedRectangle2D, separating_axis_margin_m
from src.simulation.slow_parking_path import (
    PathReference,
    SlowParkingArc,
    SlowParkingLine,
    SlowParkingPath,
)

SOURCE_SCENE = ROOT / "simulation/worlds/parking_surface_scene_v1.xml"
DEFAULT_OUTPUT = ROOT / "simulation/results/tight_bay_parking_maneuver_v1"
VEHICLE_LENGTH_M = 4.676
VEHICLE_WIDTH_M = 1.826
SLOT_CENTER_X_M = 0.0
SLOT_CENTER_Y_M = 3.70
SLOT_WIDTH_M = 2.50
SLOT_DEPTH_M = 5.00
SLOT_X_BOUNDS_M = (-SLOT_WIDTH_M / 2.0, SLOT_WIDTH_M / 2.0)
SLOT_Y_BOUNDS_M = (1.20, 6.20)
SAMPLE_PERIOD_S = 0.05
PARKED_VEHICLE_MARGIN_TOLERANCE_M = 0.02


def build_parking_path() -> SlowParkingPath:
    """A forward-only, stop-to-stop path: aisle approach, quarter turn, bay entry."""
    return SlowParkingPath((
        SlowParkingLine(
            segment_id="aisle_approach",
            start_x_m=-5.80, start_y_m=-1.80,
            end_x_m=-2.00, end_y_m=-1.80,
            yaw_rad=0.0,
            maximum_speed_m_s=0.35,
        ),
        SlowParkingArc(
            segment_id="northbound_turn",
            center_x_m=-2.00, center_y_m=0.20,
            radius_m=2.00,
            start_angle_rad=-math.pi / 2.0,
            sweep_angle_rad=math.pi / 2.0,
            maximum_speed_m_s=0.25,
        ),
        SlowParkingLine(
            segment_id="slow_bay_entry",
            start_x_m=0.00, start_y_m=0.20,
            end_x_m=SLOT_CENTER_X_M, end_y_m=SLOT_CENTER_Y_M,
            yaw_rad=math.pi / 2.0,
            maximum_speed_m_s=0.20,
        ),
    ))


def _vehicle_rectangle(reference: PathReference) -> OrientedRectangle2D:
    return OrientedRectangle2D(
        reference.x_m, reference.y_m, reference.yaw_rad,
        VEHICLE_LENGTH_M, VEHICLE_WIDTH_M,
        "main_vehicle_reference_envelope",
    )


def _slot_clearances(rectangle: OrientedRectangle2D) -> dict[str, float]:
    half_x = (
        abs(math.cos(rectangle.yaw_rad)) * rectangle.half_length_m
        + abs(math.sin(rectangle.yaw_rad)) * rectangle.half_width_m
    )
    half_y = (
        abs(math.sin(rectangle.yaw_rad)) * rectangle.half_length_m
        + abs(math.cos(rectangle.yaw_rad)) * rectangle.half_width_m
    )
    return {
        "left_x_clearance_m": rectangle.x_m - half_x - SLOT_X_BOUNDS_M[0],
        "right_x_clearance_m": SLOT_X_BOUNDS_M[1] - (rectangle.x_m + half_x),
        "near_y_clearance_m": rectangle.y_m - half_y - SLOT_Y_BOUNDS_M[0],
        "far_y_clearance_m": SLOT_Y_BOUNDS_M[1] - (rectangle.y_m + half_y),
    }


def _parked_vehicle_rectangles(mujoco_api: Any, model: Any,
                               data: Any) -> tuple[OrientedRectangle2D, ...]:
    rectangles = []
    for body_id in range(model.nbody):
        name = mujoco_api.mj_id2name(model, mujoco_api.mjtObj.mjOBJ_BODY, body_id) or ""
        if not name.startswith(("north_parked_", "south_parked_")):
            continue
        x, y = map(float, data.xpos[body_id, :2])
        rotation = data.xmat[body_id].reshape(3, 3)
        yaw = math.atan2(float(rotation[1, 0]), float(rotation[0, 0]))
        rectangles.append(OrientedRectangle2D(
            x, y, yaw, VEHICLE_LENGTH_M, VEHICLE_WIDTH_M, name,
        ))
    return tuple(rectangles)


def _main_vehicle_joint(mujoco_api: Any, model: Any) -> int:
    joint_id = mujoco_api.mj_name2id(
        model, mujoco_api.mjtObj.mjOBJ_JOINT, "main_vehicle_free"
    )
    if joint_id < 0:
        raise ValueError("source scene is missing the main_vehicle_free joint")
    return int(model.jnt_qposadr[joint_id])


def _set_vehicle_pose(data: Any, qpos_address: int, reference: PathReference) -> None:
    data.qpos[qpos_address:qpos_address + 7] = (
        reference.x_m, reference.y_m, 0.0,
        math.cos(reference.yaw_rad / 2.0), 0.0, 0.0,
        math.sin(reference.yaw_rad / 2.0),
    )
    data.qvel[:] = 0.0
    if data.act.size:
        data.act[:] = 0.0


def _contact_audit(mujoco_api: Any, model: Any, data: Any) -> tuple[int, int, set[tuple[str, str]]]:
    vehicle_ground_contacts = 0
    forbidden_pairs: set[tuple[str, str]] = set()
    for contact_index in range(data.ncon):
        contact = data.contact[contact_index]
        first = mujoco_api.mj_id2name(
            model, mujoco_api.mjtObj.mjOBJ_GEOM, int(contact.geom1)
        ) or ""
        second = mujoco_api.mj_id2name(
            model, mujoco_api.mjtObj.mjOBJ_GEOM, int(contact.geom2)
        ) or ""
        first_vehicle = first.startswith("main_vehicle_elantra_se_2025_")
        second_vehicle = second.startswith("main_vehicle_elantra_se_2025_")
        if not (first_vehicle or second_vehicle):
            continue
        other = second if first_vehicle else first
        vehicle_geom = first if first_vehicle else second
        if other == "parking_asphalt" and "_tire_" in vehicle_geom:
            vehicle_ground_contacts += 1
        else:
            forbidden_pairs.add(tuple(sorted((first, second))))
    return vehicle_ground_contacts, len(forbidden_pairs), forbidden_pairs


def _plot_topdown(path: SlowParkingPath, output_path: Path,
                  parked_rectangles: tuple[OrientedRectangle2D, ...]) -> None:
    width, height = 1400, 840
    image = Image.new("RGB", (width, height), (242, 245, 246))
    draw = ImageDraw.Draw(image)
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 25)
        label_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except OSError:
        title_font = label_font = ImageFont.load_default()

    x_min, x_max = -8.8, 4.8
    y_min, y_max = -4.2, 7.2
    margin_x, margin_y = 110, 90
    scale = min((width - 2 * margin_x) / (x_max - x_min),
                (height - 2 * margin_y) / (y_max - y_min))

    def px(x: float, y: float) -> tuple[float, float]:
        return (
            margin_x + (x - x_min) * scale,
            height - margin_y - (y - y_min) * scale,
        )

    # Parking aisle and north row / free bay.
    bay_top_left = px(SLOT_X_BOUNDS_M[0], SLOT_Y_BOUNDS_M[1])
    bay_bottom_right = px(SLOT_X_BOUNDS_M[1], SLOT_Y_BOUNDS_M[0])
    draw.rectangle((bay_top_left, bay_bottom_right), fill=(210, 242, 236), outline=(13, 150, 139), width=4)
    draw.text(px(0.0, 5.90), "PLACE LIBRE", fill=(10, 112, 105), font=label_font, anchor="mm")

    for parked in parked_rectangles:
        corners = [px(x, y) for x, y in parked.corners_world_m()]
        draw.polygon(corners, fill=(176, 185, 191), outline=(64, 75, 84), width=2)

    references = path.sample(0.10)
    points = [px(reference.x_m, reference.y_m) for reference in references]
    draw.line(points, fill=(18, 107, 206), width=7, joint="curve")
    for index in (0, len(references) // 3, 2 * len(references) // 3, len(references) - 1):
        reference = references[index]
        cx, cy = px(reference.x_m, reference.y_m)
        draw.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(12, 78, 154))

    def draw_car(reference: PathReference, colour: tuple[int, int, int], label: str) -> None:
        rectangle = _vehicle_rectangle(reference)
        corners = [px(x, y) for x, y in rectangle.corners_world_m()]
        draw.polygon(corners, fill=colour, outline=(18, 31, 44), width=3)
        draw.text(px(reference.x_m, reference.y_m), label,
                  fill=(255, 255, 255), font=label_font, anchor="mm")

    draw_car(references[0], (40, 111, 194), "DÉPART")
    draw_car(references[-1], (17, 142, 108), "CIBLE")
    draw.text((40, 28), "MANŒUVRE DE STATIONNEMENT LENT — SCÉNARIO CINÉMATIQUE", fill=(25, 39, 51), font=title_font)
    draw.text((40, 64),
              "Enveloppe de référence 4,676 × 1,826 m • Place libre 2,50 × 5,00 m • Sens avant uniquement",
              fill=(57, 71, 82), font=label_font)
    draw.text((40, height - 46),
              "Bleu : trajectoire • Vert : position finale • Gris : véhicules stationnés • Schéma de référence, non à l’échelle fabricant",
              fill=(57, 71, 82), font=label_font)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)


def run_scenario(output_dir: Path, sample_period_s: float = SAMPLE_PERIOD_S) -> dict[str, Any]:
    if not SOURCE_SCENE.is_file():
        raise FileNotFoundError(SOURCE_SCENE)
    if not math.isfinite(sample_period_s) or sample_period_s <= 0.0:
        raise ValueError("sample_period_s must be finite and positive")

    source_hash = __import__("hashlib").sha256(SOURCE_SCENE.read_bytes()).hexdigest()
    model = mujoco.MjModel.from_xml_path(str(SOURCE_SCENE))
    data = mujoco.MjData(model)
    qpos_address = _main_vehicle_joint(mujoco, model)
    mujoco.mj_forward(model, data)
    parked = _parked_vehicle_rectangles(mujoco, model, data)
    if len(parked) != 13:
        raise ValueError(f"expected 13 parked vehicles around the vacant bay, found {len(parked)}")

    path = build_parking_path()
    references = path.sample(sample_period_s)
    rows = []
    min_vehicle_margin = math.inf
    min_slot_margin = math.inf
    total_ground_contacts = 0
    maximum_forbidden_contacts = 0
    forbidden_contact_pairs: set[tuple[str, str]] = set()
    minimum_ground_tire_contacts = math.inf
    max_speed_by_segment = {segment.segment_id: 0.0 for segment in path.segments}
    maximum_abs_yaw_rate = 0.0
    segment_end_times = []
    elapsed = 0.0
    for segment in path.segments:
        elapsed += segment.duration_s
        segment_end_times.append(elapsed)

    for reference in references:
        rectangle = _vehicle_rectangle(reference)
        margins = [separating_axis_margin_m(rectangle, other) for other in parked]
        nearest_index = min(range(len(margins)), key=margins.__getitem__)
        vehicle_margin = margins[nearest_index]
        slot_clearances = _slot_clearances(rectangle) if reference.time_s == path.duration_s else None
        slot_margin = min(slot_clearances.values()) if slot_clearances else None

        _set_vehicle_pose(data, qpos_address, reference)
        mujoco.mj_forward(model, data)
        ground_contacts, forbidden_count, forbidden_pairs = _contact_audit(mujoco, model, data)
        total_ground_contacts += ground_contacts
        minimum_ground_tire_contacts = min(minimum_ground_tire_contacts, ground_contacts)
        maximum_forbidden_contacts = max(maximum_forbidden_contacts, forbidden_count)
        forbidden_contact_pairs.update(forbidden_pairs)

        min_vehicle_margin = min(min_vehicle_margin, vehicle_margin)
        if slot_margin is not None:
            min_slot_margin = min(min_slot_margin, slot_margin)
        max_speed_by_segment[reference.segment_id] = max(
            max_speed_by_segment[reference.segment_id], reference.speed_m_s
        )
        maximum_abs_yaw_rate = max(maximum_abs_yaw_rate, abs(reference.yaw_rate_rad_s))
        rows.append({
            "time_s": reference.time_s,
            "segment_id": reference.segment_id,
            "x_m": reference.x_m,
            "y_m": reference.y_m,
            "yaw_rad": reference.yaw_rad,
            "speed_m_s": reference.speed_m_s,
            "yaw_rate_rad_s": reference.yaw_rate_rad_s,
            "curvature_inv_m": reference.curvature_inv_m,
            "normalized_progress": reference.normalized_progress,
            "nearest_parked_vehicle_id": parked[nearest_index].object_id,
            "nearest_parked_vehicle_sat_margin_m": vehicle_margin,
            "mujoco_ground_tire_contact_count": ground_contacts,
            "mujoco_forbidden_contact_count": forbidden_count,
        })

    final_reference = path.evaluate(path.duration_s)
    final_rectangle = _vehicle_rectangle(final_reference)
    final_slot_clearances = _slot_clearances(final_rectangle)
    final_parked_margins = {
        other.object_id: separating_axis_margin_m(final_rectangle, other)
        for other in parked
    }
    target_vehicle_margin = min(final_parked_margins.values())
    start_pose = references[0]

    checks = {
        "source_scene_hash_preserved": __import__("hashlib").sha256(
            SOURCE_SCENE.read_bytes()
        ).hexdigest() == source_hash,
        "exactly_one_vacant_target_slot": len(parked) == 13,
        "path_starts_at_reference_start": math.hypot(
            start_pose.x_m + 5.80, start_pose.y_m + 1.80
        ) < 1e-9,
        "path_finishes_at_slot_center": math.hypot(
            final_reference.x_m - SLOT_CENTER_X_M,
            final_reference.y_m - SLOT_CENTER_Y_M,
        ) < 1e-9,
        "final_heading_aligned_with_slot": abs(
            (final_reference.yaw_rad - math.pi / 2.0 + math.pi) % (2 * math.pi) - math.pi
        ) < 1e-9,
        "final_vehicle_inside_slot_with_positive_clearance": min(final_slot_clearances.values()) > 0.0,
        "all_path_samples_clear_of_parked_vehicle_envelopes": min_vehicle_margin > 0.0,
        "all_path_samples_clear_of_mujoco_non_ground_contacts": maximum_forbidden_contacts == 0,
        "at_least_one_expected_tire_ground_contact_observed": total_ground_contacts > 0,
        "all_segment_speeds_within_declared_limits": all(
            max_speed_by_segment[segment.segment_id] <= segment.maximum_speed_m_s + 1e-9
            for segment in path.segments
        ),
        "stops_at_all_segment_junctions": all(
            abs(path.evaluate(time_s).speed_m_s) <= 1e-12
            for time_s in segment_end_times
        ),
        "low_speed_parking_profile": max(max_speed_by_segment.values()) <= 0.35 + 1e-9,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "tight_bay_parking_trajectory_v1.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "schema_version": 1,
        "scenario": "tight_north_bay_slow_forward_parking_v1",
        "status": "KINEMATIC_REFERENCE_PATH_AND_STATIC_CONTACT_SCREEN_NOT_VEHICLE_DYNAMICS_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "mujoco_version": mujoco.__version__,
        "vehicle_reference_envelope_m": {
            "length_m": VEHICLE_LENGTH_M,
            "width_m": VEHICLE_WIDTH_M,
        },
        "target_slot_m": {
            "center_x_m": SLOT_CENTER_X_M,
            "center_y_m": SLOT_CENTER_Y_M,
            "width_m": SLOT_WIDTH_M,
            "depth_m": SLOT_DEPTH_M,
            "x_bounds_m": list(SLOT_X_BOUNDS_M),
            "y_bounds_m": list(SLOT_Y_BOUNDS_M),
        },
        "path_model": {
            "segment_type": "quintic_time_law_line_and_circular_arc",
            "motion_direction": "forward_only",
            "path_duration_s": path.duration_s,
            "sample_period_s": sample_period_s,
            "sample_count": len(rows),
            "segments": [
                {
                    "segment_id": segment.segment_id,
                    "length_m": segment.length_m,
                    "duration_s": segment.duration_s,
                    "maximum_speed_m_s": segment.maximum_speed_m_s,
                    "start_pose": list(segment.start_pose),
                    "end_pose": list(segment.end_pose),
                }
                for segment in path.segments
            ],
        },
        "parking_clearances_m": {
            "final_left_x": final_slot_clearances["left_x_clearance_m"],
            "final_right_x": final_slot_clearances["right_x_clearance_m"],
            "final_near_y": final_slot_clearances["near_y_clearance_m"],
            "final_far_y": final_slot_clearances["far_y_clearance_m"],
            "final_minimum_slot_margin": min(final_slot_clearances.values()),
            "minimum_sat_margin_to_parked_vehicles_along_path": min_vehicle_margin,
            "minimum_sat_margin_to_parked_vehicles_at_target": target_vehicle_margin,
            "nearest_parked_vehicle_at_target": min(final_parked_margins, key=final_parked_margins.get),
        },
        "mujoco_contact_screen": {
            "sampled_mj_forward_states": len(rows),
            "parked_vehicle_bodies": len(parked),
            "total_expected_tire_asphalt_contacts": total_ground_contacts,
            "minimum_expected_tire_asphalt_contacts_in_one_sample": (
                0 if math.isinf(minimum_ground_tire_contacts) else minimum_ground_tire_contacts
            ),
            "maximum_forbidden_vehicle_contact_count_in_one_sample": maximum_forbidden_contacts,
            "forbidden_contact_pairs": [list(pair) for pair in sorted(forbidden_contact_pairs)],
        },
        "maximum_speed_by_segment_m_s": max_speed_by_segment,
        "maximum_absolute_yaw_rate_rad_s": maximum_abs_yaw_rate,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "trajectory_csv": csv_path.name,
        "limitations": [
            "The main vehicle free-joint pose is prescribed kinematically at sampled instants; no dynamic vehicle integration or controller tracking is evaluated.",
            "The circular turn is a geometric reference path, not a calibrated steering model or minimum turning radius for the real Elantra.",
            "The vehicle envelope is the project's provisional 4.676 x 1.826 m reference; it is not a complete OEM exterior model.",
            "The SAT margin is a separating-axis projection margin, not exact Euclidean edge-to-edge distance.",
            "MuJoCo collision checks are evaluated at discrete 0.05 s snapshots; no continuous collision detection along the inter-sample motion is claimed.",
            "The target bay and surrounding cars are parametric scene proxies. No physical parking trial or driver safety validation is performed.",
        ],
    }
    json_path = output_dir / "tight_bay_parking_summary_v1.json"
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _plot_topdown(path, output_dir / "tight_bay_parking_topdown_v1.png", parked)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--sample-period-s", type=float, default=SAMPLE_PERIOD_S)
    args = parser.parse_args()
    summary = run_scenario(args.output_dir, args.sample_period_s)
    print(json.dumps({
        "output_dir": str(args.output_dir),
        "duration_s": summary["path_model"]["path_duration_s"],
        "sample_count": summary["path_model"]["sample_count"],
        "max_speed_by_segment_m_s": summary["maximum_speed_by_segment_m_s"],
        "clearances_m": summary["parking_clearances_m"],
        "contact_screen": summary["mujoco_contact_screen"],
        "checks": summary["checks"],
        "all_checks_passed": summary["all_checks_passed"],
    }, indent=2))
    if not summary["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
