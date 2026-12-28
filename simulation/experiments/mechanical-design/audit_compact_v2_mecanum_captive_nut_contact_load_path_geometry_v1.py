#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure geometric seat/contact patches in the V4 Mecanum captive-nut stack.

The audit uses local-XZ planar triangle intersections at coincident Y planes.
It reports geometry only: no pressure, preload, friction, stiffness or strength.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.blend"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4_validation.json"
BUILD = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_contact_load_path_geometry_v1.json"

CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
NUT_PREFIX = "MECANUM_OUTBOARD_DRIVE_CAPTIVE_NUT |"
BOLT_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER |"

PLANE_TOLERANCE_MM = 1e-4
AREA_EPSILON_MM2 = 1e-10
COORD_EPSILON_MM = 1e-9
EXPECTED_INTERFACES = 16
EXPECTED_SITES_PER_INTERFACE = 9


def identity(obj) -> tuple[str, str, str]:
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def site_index(obj) -> int:
    for token in obj.name.split("|"):
        token = token.strip()
        if token.startswith("SITE "):
            return int(token.split()[-1])
    raise ValueError(f"Missing SITE index in {obj.name}")


def local_y_extents(obj) -> tuple[float, float]:
    values = [float(vertex.co.y) * 1000.0 for vertex in obj.data.vertices]
    return min(values), max(values)


def cross2(a, b) -> float:
    return a[0] * b[1] - a[1] * b[0]


def signed_area(poly) -> float:
    return 0.5 * sum(
        poly[i][0] * poly[(i + 1) % len(poly)][1]
        - poly[(i + 1) % len(poly)][0] * poly[i][1]
        for i in range(len(poly))
    )


def triangle_bbox(triangle):
    return (
        min(point[0] for point in triangle),
        min(point[1] for point in triangle),
        max(point[0] for point in triangle),
        max(point[1] for point in triangle),
    )


def bboxes_overlap(a, b) -> bool:
    return not (
        a[2] < b[0] - COORD_EPSILON_MM
        or b[2] < a[0] - COORD_EPSILON_MM
        or a[3] < b[1] - COORD_EPSILON_MM
        or b[3] < a[1] - COORD_EPSILON_MM
    )


def line_intersection(p, q, a, b):
    direction = (q[0] - p[0], q[1] - p[1])
    edge = (b[0] - a[0], b[1] - a[1])
    denominator = cross2(direction, edge)
    if abs(denominator) <= 1e-18:
        return q
    offset = (a[0] - p[0], a[1] - p[1])
    t = cross2(offset, edge) / denominator
    return (p[0] + t * direction[0], p[1] + t * direction[1])


def clip_convex_polygon(subject, clip_triangle):
    output = list(subject)
    orientation = 1.0 if signed_area(clip_triangle) >= 0.0 else -1.0
    for index, a in enumerate(clip_triangle):
        b = clip_triangle[(index + 1) % 3]
        input_poly = output
        output = []
        if not input_poly:
            break
        previous = input_poly[-1]
        previous_inside = orientation * cross2(
            (b[0] - a[0], b[1] - a[1]),
            (previous[0] - a[0], previous[1] - a[1]),
        ) >= -COORD_EPSILON_MM
        for current in input_poly:
            current_inside = orientation * cross2(
                (b[0] - a[0], b[1] - a[1]),
                (current[0] - a[0], current[1] - a[1]),
            ) >= -COORD_EPSILON_MM
            if current_inside:
                if not previous_inside:
                    output.append(line_intersection(previous, current, a, b))
                output.append(current)
            elif previous_inside:
                output.append(line_intersection(previous, current, a, b))
            previous = current
            previous_inside = current_inside
    return output


def planar_triangles(obj, plane_y_mm: float) -> list[dict[str, object]]:
    triangles = []
    for polygon in obj.data.polygons:
        vertices = [obj.data.vertices[index].co for index in polygon.vertices]
        ys = [float(vertex.y) * 1000.0 for vertex in vertices]
        if max(abs(value - plane_y_mm) for value in ys) > PLANE_TOLERANCE_MM:
            continue
        contour = [
            Vector((float(vertex.x) * 1000.0, float(vertex.z) * 1000.0, 0.0))
            for vertex in vertices
        ]
        for tri in tessellate_polygon([contour]):
            points = tuple(
                (float(contour[index].x), float(contour[index].y))
                for index in tri
            )
            area = abs(signed_area(points))
            if area > AREA_EPSILON_MM2:
                triangles.append({
                    "points": points,
                    "bbox": triangle_bbox(points),
                    "area": area,
                })
    return triangles


def projected_contact_area(first, second, plane_y_mm: float) -> dict[str, object]:
    first_triangles = planar_triangles(first, plane_y_mm)
    second_triangles = planar_triangles(second, plane_y_mm)
    area = 0.0
    candidate_pairs = 0
    positive_intersections = 0
    for a in first_triangles:
        for b in second_triangles:
            if not bboxes_overlap(a["bbox"], b["bbox"]):
                continue
            candidate_pairs += 1
            clipped = clip_convex_polygon(list(a["points"]), b["points"])
            if len(clipped) >= 3:
                intersection_area = abs(signed_area(clipped))
                if intersection_area > AREA_EPSILON_MM2:
                    area += intersection_area
                    positive_intersections += 1
    first_area = sum(float(item["area"]) for item in first_triangles)
    second_area = sum(float(item["area"]) for item in second_triangles)
    smaller_area = min(first_area, second_area)
    return {
        "plane_y_mm": plane_y_mm,
        "first_planar_face_area_mm2": first_area,
        "second_planar_face_area_mm2": second_area,
        "projected_common_area_mm2": area,
        "coverage_of_smaller_planar_face": area / smaller_area if smaller_area > 0.0 else None,
        "first_triangle_count": len(first_triangles),
        "second_triangle_count": len(second_triangles),
        "bbox_candidate_pairs": candidate_pairs,
        "positive_triangle_intersections": positive_intersections,
    }


def summarize(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"minimum_mm2": None, "mean_mm2": None, "maximum_mm2": None}
    return {
        "minimum_mm2": min(values),
        "mean_mm2": sum(values) / len(values),
        "maximum_mm2": max(values),
    }


def summarize_scalar(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"minimum": None, "mean": None, "maximum": None}
    return {
        "minimum": min(values),
        "mean": sum(values) / len(values),
        "maximum": max(values),
    }


def require_object_map(objects, label):
    mapped = {identity(obj): obj for obj in objects}
    if len(mapped) != len(objects):
        raise RuntimeError(f"Duplicate identity in {label}")
    return mapped


def run_audit() -> dict[str, object]:
    if not VALIDATION.exists() or not BUILD.exists():
        raise FileNotFoundError("V4 build and independent validation reports are required")
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    expected_validation = "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V4_GEOMETRY_ONLY"
    if validation.get("status") != expected_validation:
        raise RuntimeError("V4 source scene does not have the expected independent geometry validation")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    nuts = [obj for obj in meshes if obj.name.startswith(NUT_PREFIX)]
    bolts = [obj for obj in meshes if obj.name.startswith(BOLT_PREFIX)]
    if (len(caps), len(monoblocks), len(plates), len(nuts), len(bolts)) != (16, 16, 16, 144, 144):
        raise RuntimeError(
            "Expected 16 cap/monoblock/plate objects and 144 captive nuts/fasteners; got "
            f"{len(caps)}/{len(monoblocks)}/{len(plates)}/{len(nuts)}/{len(bolts)}"
        )

    cap_map = require_object_map(caps, "caps")
    mono_map = require_object_map(monoblocks, "monoblocks")
    plate_map = require_object_map(plates, "side plates")
    nut_map = {(identity(obj), site_index(obj)): obj for obj in nuts}
    bolt_map = {(identity(obj), site_index(obj)): obj for obj in bolts}
    if len(nut_map) != 144 or len(bolt_map) != 144:
        raise RuntimeError("Duplicate captive-nut or fastener site identity")

    build_dimensions = build["dimensions"]
    pocket_af = float(build_dimensions["monoblock_hex_pocket_across_flats_mm"])
    nut_af = float(build_dimensions["captive_nut_across_flats_mm"])
    shank_diameter = float(build_dimensions["shank_diameter_mm"])
    head_diameter = float(build_dimensions["head_diameter_mm"])
    counterbore_diameter = float(build_dimensions["outboard_head_counterbore_diameter_mm"])
    radial_shank_clearance = float(build["clearance_budgets"]["shank_to_layer_bore_radial_mm"])
    through_hole_diameter = shank_diameter + 2.0 * radial_shank_clearance
    radial_head_clearance = (counterbore_diameter - head_diameter) / 2.0
    nut_flat_clearance = (pocket_af - nut_af) / 2.0
    rigid_hex_backlash_deg = 2.0 * (30.0 - math.degrees(math.acos(
        pocket_af * math.sqrt(3.0) / (2.0 * nut_af)
    )))
    if pocket_af <= nut_af or through_hole_diameter <= shank_diameter or counterbore_diameter <= head_diameter:
        raise RuntimeError("V4 nominal clearance assumptions are no longer positive")

    interface_rows = []
    plate_mono_areas = []
    mono_cap_areas = []
    head_seat_areas = []
    nut_seat_areas = []
    seat_rows = []
    maximum_plane_deviation = 0.0

    site_groups = defaultdict(list)
    for key, index in nut_map:
        site_groups[key].append(index)
    if len(site_groups) != EXPECTED_INTERFACES:
        raise RuntimeError("Expected exactly 16 interface groups")
    if any(len(indices) != EXPECTED_SITES_PER_INTERFACE for indices in site_groups.values()):
        raise RuntimeError("Every interface must contain exactly nine captive-nut sites")

    for key in sorted(site_groups):
        cap = cap_map[key]
        mono = mono_map[key]
        plate = plate_map[key]
        robot, wheel, side = key
        outboard_sign = 1.0 if side == "LEFT" else -1.0
        cap_min, cap_max = local_y_extents(cap)
        mono_min, mono_max = local_y_extents(mono)
        plate_min, plate_max = local_y_extents(plate)

        # The cap is on the monoblock's inboard face; the plate is on its outboard face.
        cap_plane = cap_max if outboard_sign > 0 else cap_min
        mono_cap_plane = mono_min if outboard_sign > 0 else mono_max
        mono_plate_plane = mono_max if outboard_sign > 0 else mono_min
        plate_mono_plane = plate_min if outboard_sign > 0 else plate_max
        cap_mono_gap = abs(cap_plane - mono_cap_plane)
        plate_mono_gap = abs(mono_plate_plane - plate_mono_plane)
        maximum_plane_deviation = max(maximum_plane_deviation, cap_mono_gap, plate_mono_gap)
        if cap_mono_gap > 1e-3 or plate_mono_gap > 1e-3:
            raise RuntimeError(f"Unexpected stack interface plane separation at {key}")

        cap_mono_plane = 0.5 * (cap_plane + mono_cap_plane)
        plate_mono_contact_plane = 0.5 * (mono_plate_plane + plate_mono_plane)
        cap_mono_contact = projected_contact_area(cap, mono, cap_mono_plane)
        plate_mono_contact = projected_contact_area(mono, plate, plate_mono_contact_plane)
        mono_cap_areas.append(float(cap_mono_contact["projected_common_area_mm2"]))
        plate_mono_areas.append(float(plate_mono_contact["projected_common_area_mm2"]))

        site_indices = sorted(site_groups[key])
        local_sites = []
        for index in site_indices:
            nut = nut_map[(key, index)]
            bolt = bolt_map[(key, index)]
            nut_min, nut_max = local_y_extents(nut)
            plate_outboard_face = plate_max if outboard_sign > 0 else plate_min
            expected_head_bottom_y = plate_outboard_face - outboard_sign * float(build_dimensions["outboard_head_counterbore_depth_mm"])
            nut_seat_y = cap_plane - outboard_sign * float(build_dimensions["cap_hex_seat_depth_mm"])
            nut_bottom_y = nut_min if outboard_sign > 0 else nut_max
            bolt_min, bolt_max = local_y_extents(bolt)
            head_top_y = bolt_max if outboard_sign > 0 else bolt_min
            actual_head_bottom_y = head_top_y - outboard_sign * float(build_dimensions["head_thickness_mm"])
            head_contact_deviation = abs(actual_head_bottom_y - expected_head_bottom_y)
            head_bottom_y = 0.5 * (actual_head_bottom_y + expected_head_bottom_y)
            nut_contact_deviation = abs(nut_bottom_y - nut_seat_y)
            maximum_plane_deviation = max(maximum_plane_deviation, head_contact_deviation, nut_contact_deviation)

            head_contact = projected_contact_area(bolt, plate, head_bottom_y)
            nut_contact = projected_contact_area(nut, cap, nut_seat_y)
            head_area = float(head_contact["projected_common_area_mm2"])
            nut_area = float(nut_contact["projected_common_area_mm2"])
            head_seat_areas.append(head_area)
            nut_seat_areas.append(nut_area)
            seat_rows.append({
                "site": index,
                "bolt": bolt.name,
                "captive_nut": nut.name,
                "head_to_sideplate_seat_plane_deviation_mm": head_contact_deviation,
                "head_to_sideplate_projected_bearing_area_mm2": head_area,
                "head_contact_face_area_mm2": head_contact["first_planar_face_area_mm2"],
                "sideplate_coplanar_face_area_at_head_seat_y_mm2": head_contact["second_planar_face_area_mm2"],
                "head_seat_coverage_of_head_face": head_contact["coverage_of_smaller_planar_face"],
                "nut_to_cap_seat_plane_deviation_mm": nut_contact_deviation,
                "nut_to_cap_projected_bearing_area_mm2": nut_area,
                "nut_contact_face_area_mm2": nut_contact["first_planar_face_area_mm2"],
                "cap_coplanar_face_area_at_nut_seat_y_mm2": nut_contact["second_planar_face_area_mm2"],
                "nut_seat_coverage_of_smaller_face": nut_contact["coverage_of_smaller_planar_face"],
            })
            local_sites.append(seat_rows[-1])

        interface_rows.append({
            "robot_end": robot,
            "wheel_position": wheel,
            "face_side": side,
            "fastener_sites": len(site_indices),
            "plate_to_monoblock_plane_gap_mm": plate_mono_gap,
            "plate_to_monoblock_projected_bearing_area_mm2": plate_mono_contact["projected_common_area_mm2"],
            "plate_contact_face_area_mm2": plate_mono_contact["second_planar_face_area_mm2"],
            "monoblock_plate_face_area_mm2": plate_mono_contact["first_planar_face_area_mm2"],
            "plate_monoblock_contact_coverage_of_smaller_face": plate_mono_contact["coverage_of_smaller_planar_face"],
            "monoblock_to_cap_plane_gap_mm": cap_mono_gap,
            "monoblock_to_cap_projected_bearing_area_mm2": cap_mono_contact["projected_common_area_mm2"],
            "monoblock_cap_face_area_mm2": cap_mono_contact["second_planar_face_area_mm2"],
            "cap_monoblock_face_area_mm2": cap_mono_contact["first_planar_face_area_mm2"],
            "monoblock_cap_contact_coverage_of_smaller_face": cap_mono_contact["coverage_of_smaller_planar_face"],
            "seat_contacts": local_sites,
        })

    if maximum_plane_deviation > 1e-3:
        raise RuntimeError("One or more nominal bearing planes do not coincide")
    if min(plate_mono_areas + mono_cap_areas + head_seat_areas + nut_seat_areas) <= 0.0:
        raise RuntimeError("One or more expected geometric bearing patches have zero area")

    validation_counts = validation["counts"]
    if (
        validation_counts.get("nut_to_cap_expected_seat_contact_sites") != 144
        or validation_counts.get("bolt_to_sideplate_expected_head_seat_contact_sites") != 144
    ):
        raise RuntimeError("V4 source validation does not confirm the expected seat contact sites")

    status = "V4_STACK_CONTACT_PATCHES_MEASURED_GEOMETRY_ONLY"
    report = {
        "audit": "compact_v2_mecanum_captive_nut_contact_load_path_geometry_v1",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_build_report": str(BUILD.relative_to(ROOT)),
        "source_independent_validation_report": str(VALIDATION.relative_to(ROOT)),
        "method": {
            "name": "local-XZ planar triangulation and pairwise convex triangle clipping",
            "units": "millimetres and square millimetres",
            "plane_tolerance_mm": PLANE_TOLERANCE_MM,
            "contact_definition": "positive-area overlap of two nominally coplanar planar mesh faces",
            "scope_warning": "Projected coplanar overlap is a geometric bearing-patch estimate, not pressure, preload or load capacity.",
        },
        "counts": {
            "interfaces": len(interface_rows),
            "fastener_sites": len(seat_rows),
            "plate_to_monoblock_interfaces": len(plate_mono_areas),
            "monoblock_to_cap_interfaces": len(mono_cap_areas),
            "head_to_sideplate_seats": len(head_seat_areas),
            "nut_to_cap_seats": len(nut_seat_areas),
        },
        "summary": {
            "maximum_nominal_contact_plane_deviation_mm": maximum_plane_deviation,
            "plate_to_monoblock_bearing_area_mm2": summarize(plate_mono_areas),
            "monoblock_to_cap_bearing_area_mm2": summarize(mono_cap_areas),
            "bolt_head_to_sideplate_bearing_area_per_fastener_mm2": summarize(head_seat_areas),
            "captive_nut_to_cap_seat_bearing_area_per_fastener_mm2": summarize(nut_seat_areas),
            "contact_coverage_of_smaller_planar_face": {
                "plate_to_monoblock": summarize_scalar([
                    float(row["plate_monoblock_contact_coverage_of_smaller_face"]) for row in interface_rows
                ]),
                "monoblock_to_cap": summarize_scalar([
                    float(row["monoblock_cap_contact_coverage_of_smaller_face"]) for row in interface_rows
                ]),
                "bolt_head_to_sideplate_seat": summarize_scalar([
                    float(row["head_seat_coverage_of_head_face"]) for row in seat_rows
                ]),
                "captive_nut_to_cap_seat": summarize_scalar([
                    float(row["nut_seat_coverage_of_smaller_face"]) for row in seat_rows
                ]),
            },
        },
        "clearance_and_contact_sequence": {
            "nominal_through_hole_diameter_mm": through_hole_diameter,
            "nominal_fastener_shank_diameter_mm": shank_diameter,
            "fastener_shank_radial_clearance_mm": radial_shank_clearance,
            "interpretation_shank": "The shank is not in initial radial bearing against the nominal through-hole wall; wall bearing requires relative motion to consume the clearance.",
            "nominal_head_counterbore_diameter_mm": counterbore_diameter,
            "nominal_fastener_head_diameter_mm": head_diameter,
            "head_radial_counterbore_clearance_mm": radial_head_clearance,
            "nominal_hex_pocket_across_flats_mm": pocket_af,
            "nominal_captive_nut_across_flats_mm": nut_af,
            "nut_to_pocket_clearance_per_flat_mm": nut_flat_clearance,
            "nominal_rigid_hex_total_angular_backlash_deg": rigid_hex_backlash_deg,
            "interpretation_hex": "The captive nut has nominal flat clearance and is not in zero-angle flank contact; anti-rotation wall bearing begins only after angular clearance is taken up.",
            "nominal_nut_axial_free_clearance_mm": float(build_dimensions["captive_nut_axial_clearance_nominal_mm"]),
            "interpretation_axial": "The axial float is a geometric take-up allowance, not a preloaded or vibration-qualified retention condition.",
        },
        "geometric_load_path": [
            {
                "segment": "fastener_head_to_side_plate",
                "geometric_status": "COPLANAR_BEARING_PATCH_MEASURED",
                "measured_by": "144 head-bottom / counterbore-floor projected intersections",
            },
            {
                "segment": "side_plate_to_monoblock",
                "geometric_status": "COPLANAR_INTERFACE_PATCH_MEASURED",
                "measured_by": "16 side-plate / monoblock mating-face projected intersections",
            },
            {
                "segment": "monoblock_to_cap",
                "geometric_status": "COPLANAR_INTERFACE_PATCH_MEASURED",
                "measured_by": "16 monoblock / cap mating-face projected intersections",
            },
            {
                "segment": "cap_to_captive_nut",
                "geometric_status": "COPLANAR_BEARING_PATCH_MEASURED",
                "measured_by": "144 captive-nut / cap-seat projected intersections",
            },
            {
                "segment": "fastener_thread_to_captive_nut",
                "geometric_status": "THREAD_INTERFACE_PROXY_ONLY",
                "limitation": "M3x0.5 6H/6g is represented by bore/root-core envelopes; helical flanks and thread strength are not modelled.",
            },
            {
                "segment": "captive_nut_to_monoblock_anti_rotation_walls",
                "geometric_status": "CAPTURED_WITH_NOMINAL_CLEARANCE",
                "limitation": "0.05 mm nominal clearance per flat means wall contact is delayed until nut rotation consumes the angular backlash.",
            },
            {
                "segment": "fastener_shank_to_layer_hole_walls",
                "geometric_status": "THROUGH_CLEARANCE_NOT_INITIAL_BEARING",
                "limitation": "0.10 mm nominal radial clearance means direct shank-to-hole bearing is delayed until relative movement consumes the clearance.",
            },
        ],
        "interfaces": interface_rows,
        "authorizations": {
            "preload_defined": False,
            "friction_transfer_capacity_validated": False,
            "bolt_bearing_capacity_validated": False,
            "thread_stripping_capacity_validated": False,
            "contact_pressure_validated": False,
            "sideplate_bending_validated": False,
            "monoblock_stress_validated": False,
            "cap_bending_validated": False,
            "joint_strength_validated": False,
            "loaded_operation_authorized": False,
            "structural_release": False,
            "manufacturing_release": False,
        },
        "limitations": [
            "The model measures nominal coplanar mesh-face intersections in the saved V4 proxy scene only.",
            "Actual contact depends on flatness, surface finish, geometric tolerances, material compliance, bolt preload and joint stiffness.",
            "No screw preload, tightening torque, friction coefficient, slip load or load sharing between interfaces is available.",
            "No positive shear key is defined between the side plate and monoblock; frictional transfer and post-clearance shank bearing are both unqualified.",
            "No axial separation, prying, bending, bearing pressure, edge tear-out, thread stripping, fatigue, wear or vibration loosening is calculated.",
            "No material, fastener grade, thread manufacturing process or inspection capability is selected.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    report = run_audit()
    print(json.dumps({"status": report["status"], "counts": report["counts"], "summary": report["summary"],
                      "clearance_and_contact_sequence": report["clearance_and_contact_sequence"]}, indent=2))


if __name__ == "__main__":
    main()
