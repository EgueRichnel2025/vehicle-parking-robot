#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the paired Mecanum output-shaft support screen.

This validator checks candidate-scene inventory, closed-manifold topology,
base/shaft clearance, paired ring packaging, exact ring intersections, and the
analytical projected face-support fraction. It does not validate a real bearing,
fastener joint, material, load path, structural capacity, or production chassis.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SOURCE_SCENE = BASE_DIR / "compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend"
CANDIDATE_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend"
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.json"
ANCHOR_CSV = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.csv"
OUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1_validation.json"

OUTPUT_SHAFT_PREFIX = "CONTINUOUS_OUTPUT_SHAFT |"
GEARBOX_PREFIX = "GEARBOX_ENVELOPE |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
CARRIER_PREFIX = "MECANUM_THROUGH_PIN_CARRIER_SCREEN_V1 |"
RING_PREFIX = "MECANUM_OUTPUT_SHAFT_SUPPORT_RING_ENVELOPE_V1 |"
RELIEVED_BASE_PREFIX = "MECANUM_OUTPUT_SHAFT_RELIEVED_BASE_CANDIDATE_V1 |"
SUPPORT_OD_MM = 32.0
SUPPORT_ID_MM = 22.4
SUPPORT_WIDTH_MM = 4.0
SHAFT_OD_MM = 22.0
PASSAGE_OD_MM = 24.0
VOLUME_THRESHOLD_MM3 = 1e-4


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def topology(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        seed = unseen.pop()
        stack = [seed]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    boundary = sum(edge.is_boundary for edge in bm.edges)
    local_volume = bm.calc_volume(signed=True) if bm.faces else 0.0
    determinant = obj.matrix_world.to_3x3().determinant()
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "connected_components": components,
        "nonmanifold_edges": nonmanifold,
        "boundary_edges": boundary,
        "signed_world_volume_mm3": local_volume * determinant * 1e9,
        "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0,
    }
    bm.free()
    return result


def world_bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lower = [min(point[i] for point in points) * 1000.0 for i in range(3)]
    upper = [max(point[i] for point in points) * 1000.0 for i in range(3)]
    return {
        "min": lower,
        "max": upper,
        "dimensions": [upper[i] - lower[i] for i in range(3)],
    }


def exact_intersection_volume_mm3(source_obj: bpy.types.Object, target_obj: bpy.types.Object) -> dict[str, Any]:
    probe = source_obj.copy()
    probe.data = source_obj.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name="INDEPENDENT_PAIRED_SUPPORT_EXACT_INTERSECTION", type="BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = target_obj
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = topology(probe)
        volume = abs(stats["signed_world_volume_mm3"])
        classification = (
            "POSITIVE_VOLUME_INTERSECTION"
            if volume > VOLUME_THRESHOLD_MM3
            else "NO_POSITIVE_VOLUME_INTERSECTION"
        )
        return {
            "source": source_obj.name,
            "target": target_obj.name,
            "intersection_volume_mm3": volume,
            "classification": classification,
            "topology": stats,
        }
    except Exception as exc:
        return {
            "source": source_obj.name,
            "target": target_obj.name,
            "intersection_volume_mm3": None,
            "classification": "EXACT_BOOLEAN_ERROR",
            "error": f"{type(exc).__name__}: {exc}",
        }
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)


def circle_area_below_horizontal(radius_mm: float, offset_mm: float) -> float:
    if offset_mm >= radius_mm:
        return math.pi * radius_mm * radius_mm
    if offset_mm <= -radius_mm:
        return 0.0
    cap_above = (
        radius_mm * radius_mm * math.acos(offset_mm / radius_mm)
        - offset_mm * math.sqrt(radius_mm * radius_mm - offset_mm * offset_mm)
    )
    return math.pi * radius_mm * radius_mm - cap_above


def projected_support_fraction(outer_radius_mm: float, inner_radius_mm: float, passage_radius_mm: float, top_offset_mm: float) -> float:
    total = math.pi * (outer_radius_mm**2 - inner_radius_mm**2)
    supported = (
        circle_area_below_horizontal(outer_radius_mm, top_offset_mm)
        - circle_area_below_horizontal(passage_radius_mm, top_offset_mm)
    )
    return max(0.0, min(1.0, supported / total))


def validate() -> dict[str, Any]:
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    source_hash_before = sha256(SOURCE_SCENE)
    if build["source_files"]["source_scene_unchanged"] is not True:
        raise RuntimeError("Builder report does not verify the source scene as unchanged")
    if source_hash_before != build["source_files"]["source_scene_sha256_before"]:
        raise RuntimeError("Current source-scene hash differs from the builder report")

    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE_SCENE))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    shafts = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(OUTPUT_SHAFT_PREFIX)]
    gearboxes = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(GEARBOX_PREFIX)]
    hubs = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(HUB_PREFIX)]
    carriers = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(CARRIER_PREFIX)]
    rings = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(RING_PREFIX)]
    relieved_bases = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(RELIEVED_BASE_PREFIX)]
    if (len(shafts), len(gearboxes), len(hubs), len(carriers), len(rings), len(relieved_bases)) != (8, 8, 8, 16, 16, 4):
        raise RuntimeError("Independent reopen inventory mismatch")

    shaft_map = {}
    for shaft in shafts:
        suffix = shaft.name.split(" | ")[-1]
        platform = shaft.name.split(" | ")[1]
        shaft_map[(platform, suffix)] = shaft

    base_map = {}
    for base in relieved_bases:
        pieces = [part.strip() for part in base.name[len(RELIEVED_BASE_PREFIX):].split(" | ")]
        if len(pieces) != 2:
            raise RuntimeError(f"Invalid relieved-base name: {base.name}")
        base_map[tuple(pieces)] = base
    if len(base_map) != 4:
        raise RuntimeError("Expected four uniquely named relieved main rails")

    base_records = []
    shaft_base_checks = []
    for key, base in sorted(base_map.items()):
        stats = topology(base)
        if not stats["closed_manifold"] or stats["connected_components"] != 1 or stats["signed_world_volume_mm3"] <= 0:
            raise RuntimeError(f"Relieved base failed independent topology: {base.name}: {stats}")
        base_records.append({
            "base": base.name,
            "topology": stats,
            "world_bbox_mm": world_bbox_mm(base),
        })
        matching_codes = ("8", "18") if key[1] == "00" else ("13", "23")
        for code in matching_codes:
            shaft = shaft_map[(key[0], code)]
            check = exact_intersection_volume_mm3(shaft, base)
            shaft_base_checks.append(check)
            if check["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION":
                raise RuntimeError(f"Output shaft still intersects relieved base: {check}")

    ring_map = {}
    for ring in rings:
        pieces = [part.strip() for part in ring.name[len(RING_PREFIX):].split(" | ")]
        if len(pieces) != 3:
            raise RuntimeError(f"Invalid ring name: {ring.name}")
        key = tuple(pieces)
        ring_map[key] = ring
    if len(ring_map) != 16:
        raise RuntimeError("Expected 16 unique support-ring envelopes")

    ring_records = []
    ring_intersections = []
    face_support_fractions = []
    for (platform, code, side), ring in sorted(ring_map.items()):
        stats = topology(ring)
        if not stats["closed_manifold"] or stats["connected_components"] != 1 or stats["signed_world_volume_mm3"] <= 0:
            raise RuntimeError(f"Support ring failed topology/orientation validation: {ring.name}: {stats}")
        dimensions = [value * 1000.0 for value in ring.dimensions]
        if max(abs(dimensions[index] - value) for index, value in enumerate((SUPPORT_OD_MM, SUPPORT_WIDTH_MM, SUPPORT_OD_MM))) > 0.01:
            raise RuntimeError(f"Support ring bounding dimensions changed: {ring.name}: {dimensions}")
        shaft = shaft_map[(platform, code)]
        ring_intersections.append(exact_intersection_volume_mm3(ring, shaft))
        base_suffix = "00" if code in {"8", "18"} else "03"
        base = base_map[(platform, base_suffix)]
        ring_intersections.append(exact_intersection_volume_mm3(ring, base))
        if side == "INBOARD":
            gearbox = next(obj for obj in gearboxes if obj.parent == shaft.parent)
            ring_intersections.append(exact_intersection_volume_mm3(ring, gearbox))
        else:
            hub = next(obj for obj in hubs if obj.parent == shaft.parent)
            side_carriers = [obj for obj in carriers if obj.parent == shaft.parent]
            if len(side_carriers) != 2:
                raise RuntimeError(f"Expected two carriers on {shaft.parent.name}")
            # Evaluate both carrier meshes; the ring must remain in the shared hub aperture.
            for carrier in side_carriers:
                ring_intersections.append(exact_intersection_volume_mm3(ring, carrier))
            ring_intersections.append(exact_intersection_volume_mm3(ring, hub))
        if any(item["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION" for item in ring_intersections[-(3 if side == "INBOARD" else 5):]):
            raise RuntimeError(f"Independent exact ring collision found at {ring.name}")

        base_bbox = world_bbox_mm(base)
        shaft_box = world_bbox_mm(shaft)
        center_z = 0.5 * (shaft_box["min"][2] + shaft_box["max"][2])
        top_offset = base_bbox["max"][2] - center_z
        fraction = projected_support_fraction(SUPPORT_OD_MM / 2.0, SUPPORT_ID_MM / 2.0, PASSAGE_OD_MM / 2.0, top_offset)
        face_support_fractions.append(fraction)
        ring_records.append({
            "ring": ring.name,
            "topology": stats,
            "world_bbox_mm": world_bbox_mm(ring),
            "measured_dimensions_mm": dimensions,
            "projected_ring_face_support_fraction": fraction,
            "projected_ring_face_unbacked_fraction": 1.0 - fraction,
            "bearing_selected": bool(ring.get("bearing_selected", False)),
            "retention_or_attachment_defined": bool(ring.get("retention_or_attachment_defined", False)),
        })

    with ANCHOR_CSV.open(newline="", encoding="utf-8") as stream:
        anchor_rows = list(csv.DictReader(stream))
    if len(anchor_rows) != 96:
        raise RuntimeError(f"Expected 96 anchor-pattern rows, found {len(anchor_rows)}")

    pattern_pass_counts = {}
    for pattern in sorted({row["pattern"] for row in anchor_rows}):
        subset = [row for row in anchor_rows if row["pattern"] == pattern]
        pattern_pass_counts[pattern] = sum(row["planar_anchor_pattern_geometry_pass"] == "True" for row in subset)

    source_hash_after = sha256(SOURCE_SCENE)
    source_unchanged = source_hash_before == source_hash_after
    if not source_unchanged:
        raise RuntimeError("Source Blender file changed during independent validation")
    candidate_hash = sha256(CANDIDATE_SCENE)

    checks = {
        "source_scene_unchanged": source_unchanged,
        "independent_reopen_inventory_matches": (len(shafts), len(gearboxes), len(hubs), len(carriers), len(rings), len(relieved_bases)) == (8, 8, 8, 16, 16, 4),
        "four_relief_rails_single_closed_manifold_positive_volume": len(base_records) == 4 and all(row["topology"]["closed_manifold"] and row["topology"]["connected_components"] == 1 and row["topology"]["signed_world_volume_mm3"] > 0 for row in base_records),
        "all_eight_output_shafts_clear_of_relief_rails": len(shaft_base_checks) == 8 and all(row["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION" for row in shaft_base_checks),
        "sixteen_support_rings_single_closed_manifold_positive_volume": len(ring_records) == 16 and all(row["topology"]["closed_manifold"] and row["topology"]["connected_components"] == 1 and row["topology"]["signed_world_volume_mm3"] > 0 for row in ring_records),
        "all_ring_to_adjacent_exact_boolean_checks_clear": len(ring_intersections) == 64 and all(row["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION" for row in ring_intersections),
        "all_projected_ring_face_support_fractions_reproduced": all(math.isclose(value, 0.6201575, abs_tol=0.00001) for value in face_support_fractions),
        "96_anchor_pattern_rows_present": len(anchor_rows) == 96,
        "no_bearing_or_attachment_selection_in_ring_metadata": all(not row["bearing_selected"] and not row["retention_or_attachment_defined"] for row in ring_records),
    }
    if not all(checks.values()):
        raise RuntimeError(f"Independent paired support validation failed: {checks}")

    return {
        "audit": "compact_v2_mecanum_output_shaft_paired_support_envelope_v1_validation",
        "date": date.today().isoformat(),
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_PARTIAL_RING_FACE_SUPPORT_AND_ATTACHMENT_OPEN",
        "source_files": {
            "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
            "source_scene_sha256_before": source_hash_before,
            "source_scene_sha256_after": source_hash_after,
            "source_scene_unchanged": source_unchanged,
            "candidate_scene": str(CANDIDATE_SCENE.relative_to(ROOT)),
            "candidate_scene_sha256": candidate_hash,
            "builder_report_sha256": sha256(BUILD_REPORT),
            "anchor_csv_sha256": sha256(ANCHOR_CSV),
        },
        "inventory": {
            "output_shafts": len(shafts),
            "gearbox_envelopes": len(gearboxes),
            "hub_sleeves": len(hubs),
            "through_pin_carriers": len(carriers),
            "relieved_main_rails": len(relieved_bases),
            "paired_support_ring_envelopes": len(rings),
            "anchor_pattern_rows": len(anchor_rows),
        },
        "relieved_base_records": base_records,
        "shaft_to_base_exact_intersections": shaft_base_checks,
        "support_ring_records": ring_records,
        "support_ring_exact_intersections": ring_intersections,
        "anchor_pattern_pass_counts_out_of_16_face_sites": pattern_pass_counts,
        "projected_ring_face_support_fraction_min_max": [min(face_support_fractions), max(face_support_fractions)],
        "checks": checks,
        "limitations": [
            "The relieved rails are proxy cuboids, not an authoritative production chassis cross-section.",
            "Annular envelopes are not bearings; no races, rolling elements, seals, lubrication, fit, material, rating or life are specified.",
            "Only about 62% of the ideal annular ring face is projected over rail material because the Ø24 open notch and rail top edge remove backing; the proposed envelope is not a finished bearing seat.",
            "No saddle, bearing cap, axial retainer, ring-to-rail fastener, tapped hole or weld is present.",
            "The anchor patterns are dimensioned 2D placement screens only; no holes are cut and no thread engagement, edge breakout, torque, preload, tool access or structural capacity is validated.",
            "No force, torque, bending, fatigue, material allowable, FEA, physical testing, structural release, manufacturing release or loaded operation is authorized.",
            "ROB-02 and MOB-01 remain BLOCKED.",
        ],
        "authorizations": {
            "bearing_selected": False,
            "support_carrier_attachment_defined": False,
            "chassis_load_path_closed": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
    }


def main() -> None:
    report = validate()
    OUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "inventory": report["inventory"],
        "checks": report["checks"],
        "ring_face_support_fraction": report["projected_ring_face_support_fraction_min_max"],
        "anchor_pattern_pass_counts": report["anchor_pattern_pass_counts_out_of_16_face_sites"],
        "json": str(OUT_REPORT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
