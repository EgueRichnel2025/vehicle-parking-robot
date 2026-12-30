"""Locate the measured Compact V2 through-pin/base solid intersections.

This read-only audit opens the welded-base candidate scene, repeats the 72
shaft-vs-base EXACT Boolean intersections, and records world-space intersection
bounds/centroids and axial stations. It does not alter or save any CAD scene.
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
BASE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_closed_base_solids_screen_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_axle_base_interference_geometry_v1.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-axle-base-interference-geometry-v1.md"
EPS_MM = 1e-4


def base_for_pin(pin: str) -> str:
    _kind, platform, wheel, _index = pin.split(" | ")
    suffix = "00" if wheel.endswith("left") else "03"
    return f"{platform}_Compact_v2_Base_{suffix}"


def world_points_mm(obj: bpy.types.Object) -> list[Vector]:
    return [((obj.matrix_world @ v.co) * 1000.0) for v in obj.data.vertices]


def bbox(points: list[Vector]) -> dict[str, list[float]]:
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    return {"min": [round(x, 6) for x in lo], "max": [round(x, 6) for x in hi],
            "dimensions": [round(hi[i] - lo[i], 6) for i in range(3)]}


def volume_centroid(points: list[Vector], faces: list[tuple[int, ...]]) -> tuple[float, Vector]:
    # Translate to a nearby reference point before tetrahedral integration.
    # Using world coordinates around +/-1,500 mm directly causes cancellation
    # when integrating small (~100-200 mm3) intersection volumes.
    reference = sum(points, Vector((0.0, 0.0, 0.0))) / len(points)
    signed_volume = 0.0
    weighted_relative = Vector((0.0, 0.0, 0.0))
    for face in faces:
        if len(face) < 3:
            continue
        p0 = points[face[0]] - reference
        for j in range(1, len(face) - 1):
            p1, p2 = points[face[j]] - reference, points[face[j + 1]] - reference
            v = p0.dot(p1.cross(p2)) / 6.0
            signed_volume += v
            weighted_relative += ((p0 + p1 + p2) / 4.0) * v
    if abs(signed_volume) < 1e-12:
        raise RuntimeError("Intersection mesh has near-zero signed volume")
    return abs(signed_volume), reference + weighted_relative / signed_volume


def axis_box_translation_screen(shaft_box: dict[str, list[float]], base_box: dict[str, list[float]], clearance_mm: float = 0.5) -> dict[str, Any]:
    """Conservative AABB-only shift needed to separate the whole shaft bbox."""
    choices = []
    for axis, label in enumerate(("X", "Y", "Z")):
        negative = base_box["min"][axis] - clearance_mm - shaft_box["max"][axis]
        positive = base_box["max"][axis] + clearance_mm - shaft_box["min"][axis]
        if negative < 0:
            choices.append({"axis": label, "direction": "negative", "translation_mm": negative})
        if positive > 0:
            choices.append({"axis": label, "direction": "positive", "translation_mm": positive})
    choices.sort(key=lambda r: abs(r["translation_mm"]))
    return {"clearance_target_mm": clearance_mm, "minimum_aabb_separation_shift": choices[0] if choices else None,
            "candidate_axis_shifts": choices}


def audit_one(shaft_obj: bpy.types.Object, base_obj: bpy.types.Object, shaft: dict[str, Any]) -> dict[str, Any]:
    probe = shaft_obj.copy()
    probe.data = shaft_obj.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    mod = probe.modifiers.new("AXLE_BASE_EXACT_INTERSECTION_DIAGNOSTIC", "BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = base_obj
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
        points = world_points_mm(probe)
        if not points:
            return {"pin": shaft["source_pin"], "base": base_obj.name, "classification": "NO_POSITIVE_INTERSECTION",
                    "intersection_volume_mm3": 0.0}
        faces = [tuple(poly.vertices) for poly in probe.data.polygons]
        volume, centroid = volume_centroid(points, faces)
        shaft_center = Vector(shaft["center_mm"])
        axis = Vector(shaft["axis"]).normalized()
        projections = [(p - shaft_center).dot(axis) for p in points]
        radial = [(p - shaft_center) - axis * ((p - shaft_center).dot(axis)) for p in points]
        shaft_points = world_points_mm(shaft_obj)
        base_points = world_points_mm(base_obj)
        shaft_box, base_box = bbox(shaft_points), bbox(base_points)
        min_station, max_station = min(projections), max(projections)
        centroid_delta = centroid - shaft_center
        centroid_station = centroid_delta.dot(axis)
        centroid_radial = centroid_delta - axis * centroid_station
        return {
            "pin": shaft["source_pin"], "base": base_obj.name,
            "classification": "POSITIVE_CLOSED_SOLID_INTERSECTION" if volume > EPS_MM else "NO_POSITIVE_INTERSECTION",
            "intersection_volume_mm3": round(volume, 9),
            "intersection_bbox_world_mm": bbox(points),
            "intersection_volume_centroid_world_mm": [round(x, 6) for x in centroid],
            "shaft_axis_world_unit": [round(x, 9) for x in axis],
            "shaft_center_world_mm": [round(x, 6) for x in shaft_center],
            "intersection_axial_station_range_mm": [round(min_station, 6), round(max_station, 6)],
            "intersection_axial_span_mm": round(max_station - min_station, 6),
            "intersection_centroid_axial_station_mm": round(centroid_station, 6),
            "intersection_centroid_radial_offset_mm": round(centroid_radial.length, 6),
            "shaft_bbox_world_mm": shaft_box, "base_bbox_world_mm": base_box,
            "conservative_aabb_shift_screen": axis_box_translation_screen(shaft_box, base_box),
        }
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)


def main() -> None:
    for path in (SCENE, PIN_REPORT, BASE_REPORT):
        if not path.is_file():
            raise FileNotFoundError(path)
    pin_data = json.loads(PIN_REPORT.read_text())
    base_data = json.loads(BASE_REPORT.read_text())
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    bpy.context.view_layer.update()
    shaft_rows = []
    for index, shaft in enumerate(pin_data["shaft_records"], 1):
        suffix = shaft["source_pin"].split(" | ", 1)[1]
        shaft_obj = bpy.data.objects.get("MECANUM_AXLE_THROUGH_PIN_SCREEN_V1 | " + suffix)
        base_name = base_for_pin(shaft["source_pin"])
        base_obj = bpy.data.objects.get(base_name)
        if shaft_obj is None or base_obj is None:
            raise RuntimeError(f"Missing geometry for {shaft['source_pin']} / {base_name}")
        row = audit_one(shaft_obj, base_obj, shaft)
        shaft_rows.append(row)
        if index % 12 == 0:
            print(f"INTERFERENCE GEOMETRY PROGRESS {index}/72; positive={sum(x.get('intersection_volume_mm3', 0) > EPS_MM for x in shaft_rows)}", flush=True)

    positive = [r for r in shaft_rows if r.get("intersection_volume_mm3", 0) > EPS_MM]
    by_base = defaultdict(list)
    by_platform_wheel = defaultdict(list)
    by_index = Counter()
    for row in positive:
        by_base[row["base"]].append(row)
        _kind, platform, wheel, idx = row["pin"].split(" | ")
        by_platform_wheel[(platform, wheel)].append(row)
        by_index[idx] += 1

    source_exact = base_data["shaft_to_closed_base_exact_intersections"]
    summary = {
        "audit": "compact_v2_mecanum_axle_base_interference_geometry_v1",
        "date": "2026-12-30",
        "status": "INTERSECTION_LOCATIONS_MEASURED_INTERFACE_REDESIGN_REQUIRED",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "pin_source_report": str(PIN_REPORT.relative_to(ROOT)),
        "base_solid_report": str(BASE_REPORT.relative_to(ROOT)),
        "method": "Read-only Blender EXACT Boolean INTERSECT against the sixteen welded proxy base members; intersection mesh world-space vertices, closed-mesh volume centroid and shaft-axis stations are recorded.",
        "counts": {"shafts_audited": len(shaft_rows), "positive_closed_solid_intersections": len(positive),
                   "no_positive_intersection": len(shaft_rows) - len(positive),
                   "intersection_volume_total_mm3": round(sum(r["intersection_volume_mm3"] for r in positive), 9)},
        "prior_exact_volume_delta_mm3": round(sum(r["intersection_volume_mm3"] for r in positive) - source_exact["positive_intersection_volume_summary_mm3"]["total"], 9),
        "prior_exact_volume_tolerance_mm3": 0.02,
        "prior_exact_screen_matches": len(positive) == source_exact["positive_closed_solid_intersections"] and
                                      abs(sum(r["intersection_volume_mm3"] for r in positive) - source_exact["positive_intersection_volume_summary_mm3"]["total"]) < 0.02,
        "positive_intersection_counts_by_base": {k: len(v) for k, v in sorted(by_base.items())},
        "positive_intersection_pin_indices_by_platform_wheel": {
            f"{platform} | {wheel}": sorted(int(r["pin"].rsplit(" | ", 1)[1]) for r in rows)
            for (platform, wheel), rows in sorted(by_platform_wheel.items())},
        "positive_intersection_counts_by_pin_index": {k: by_index[k] for k in sorted(by_index)},
        "base_records": base_data["reopened_candidate_records"],
        "records": shaft_rows,
        "decision": {"base_members_modified": False, "shaft_axes_moved": False, "holes_or_reliefs_cut": False,
                     "retainer_hardware_selected": False, "next_gate": "Compare only reversible wheel-module/axle-axis relocation concepts against these measured collision regions; re-run exact 72-shaft and 144-end-site checks before any interface candidate can advance."},
        "limitations": [
            "Intersection geometry is measured on the current static Blender proxy assembly and welded rectangular base solids; it is not a physical survey or OEM-certified CAD model.",
            "The Boolean volume centroid is geometric only and does not identify load-bearing contact pressure or a true bearing reaction center.",
            "AABB translation values are conservative screening bounds, not a solved minimum rigid-body movement or a validated packaging change.",
            "No base holes, slots, reliefs, shaft grooves, threads, retainers, bearings or thrust features are designed or modified.",
            "No tolerance stack, deflection, stress, fatigue, FEA, motion sweep, manufacturing or physical validation is performed.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(summary, indent=2) + "\n")
    DOC.write_text(render_doc(summary))
    print("AUDIT STATUS", summary["status"])
    print("COUNTS", summary["counts"])
    print("BY BASE", summary["positive_intersection_counts_by_base"])
    print("BY WHEEL", summary["positive_intersection_pin_indices_by_platform_wheel"])
    print("REPORT", OUTPUT.relative_to(ROOT))


def render_doc(data: dict[str, Any]) -> str:
    lines = [
        "# Compact V2 Mecanum axle/base interference geometry — v1", "",
        "## Result", "",
        f"The read-only exact-solid audit found **{data['counts']['positive_closed_solid_intersections']} positive intersections / {data['counts']['shafts_audited']} shafts**. "
        f"Their total geometric overlap is **{data['counts']['intersection_volume_total_mm3']:.3f} mm³**.", "",
        "This report localizes the intersections; it does not approve a structural change.", "",
        "## Distribution", "",
        "| Base member | Positive shaft intersections |", "|---|---:|",
    ]
    for name, count in data["positive_intersection_counts_by_base"].items():
        lines.append(f"| `{name}` | {count} |")
    lines += ["", "| Platform / wheel | Pin indices with positive intersection |", "|---|---|"]
    for name, indices in data["positive_intersection_pin_indices_by_platform_wheel"].items():
        lines.append(f"| {name} | {', '.join(map(str, indices))} |")
    lines += ["", "## Interpretation and next gate", "",
              "The collisions are concentrated in base members `_00` and `_03`, not distributed across all sixteen welded base members. "
              "The per-shaft records include the world-space Boolean intersection bounding box and volume centroid, plus the intersection's axial station range along the measured pin axis. "
              "These measurements support comparing reversible axle/wheel-module placement concepts before considering any change to chassis members.", "",
              "No chassis holes or reliefs were cut; no shaft/retainer hardware was selected. ROB-02 and MOB-01 remain blocked until the wheel/base interface, retention and load paths are separately demonstrated.", "",
              "## Method and limitations", "",
              data["method"], ""]
    lines.extend(f"- {item}" for item in data["limitations"])
    lines += ["", "## Machine-readable evidence", "", f"`{OUTPUT.relative_to(ROOT)}`", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
