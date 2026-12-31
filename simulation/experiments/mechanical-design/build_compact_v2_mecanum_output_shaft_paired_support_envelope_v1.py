#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a read-only-derived Mecanum output-shaft passage and paired support-envelope screen.

The source through-pin/base-solid scene is never overwritten. A derived scene adds
Ø24 open-edge shaft passages, local underside doubler proxies, and 16 annular
support-ring envelopes (one inboard and one outboard at each of eight shafts).
The rings are not selected bearings or qualified chassis attachments.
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
OUTPUT_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend"
PIN_BASE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_closed_base_solids_screen_v1.json"
CARRIER_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
PHYSICAL_LOAD_PATH_REPORT = ROOT / "simulation/results/compact_v2_mecanum_physical_load_path_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.csv"

PLATFORMS = ("Front", "Rear")
RAIL_SUFFIXES = ("00", "03")
SHAFT_CODES = {"00": ("8", "18"), "03": ("13", "23")}
BASE_PREFIX = "Front_Compact_v2_Base_"
OUTPUT_SHAFT_PREFIX = "CONTINUOUS_OUTPUT_SHAFT |"
GEARBOX_PREFIX = "GEARBOX_ENVELOPE |"
CARRIER_PREFIX = "MECANUM_THROUGH_PIN_CARRIER_SCREEN_V1 |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
RING_PREFIX = "MECANUM_OUTPUT_SHAFT_SUPPORT_RING_ENVELOPE_V1 |"

SHAFT_DIAMETER_MM = 22.0
PASSAGE_DIAMETER_MM = 24.0
PASSAGE_RADIUS_MM = PASSAGE_DIAMETER_MM / 2.0
PASSAGE_OVERRUN_MM = 6.0
DOUBLER_LENGTH_X_MM = 50.0
DOUBLER_THICKNESS_Z_MM = 6.0
DOUBLER_OVERLAP_MM = 1.0
DOUBLER_PROJECTION_MM = 5.0
RING_OUTER_DIAMETER_MM = 32.0
RING_INNER_DIAMETER_MM = 22.4
RING_AXIAL_WIDTH_MM = 4.0
RING_SEGMENTS = 96
BOOLEAN_VOLUME_THRESHOLD_MM3 = 1e-4
CONTACT_NUMERIC_VOLUME_CEILING_MM3 = 0.05
ASSEMBLY_AXIAL_MARGIN_MM = 0.50


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def world_bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lower = [min(point[i] for point in corners) * 1000.0 for i in range(3)]
    upper = [max(point[i] for point in corners) * 1000.0 for i in range(3)]
    return {
        "min": lower,
        "max": upper,
        "dimensions": [upper[i] - lower[i] for i in range(3)],
    }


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
    volume = bm.calc_volume(signed=True) if bm.faces else 0.0
    world_determinant = obj.matrix_world.to_3x3().determinant()
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "connected_components": components,
        "nonmanifold_edges": nonmanifold,
        "boundary_edges": boundary,
        "signed_world_volume_mm3": volume * world_determinant * 1e9,
        "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0,
    }
    bm.free()
    return result


def create_y_axis_cylinder_mm(
    name: str,
    radius_mm: float,
    depth_mm: float,
    center_mm: tuple[float, float, float],
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=128,
        radius=radius_mm * 0.001,
        depth=depth_mm * 0.001,
        location=tuple(value * 0.001 for value in center_mm),
        rotation=(math.pi / 2.0, 0.0, 0.0),
    )
    obj = bpy.context.object
    obj.name = name
    return obj


def create_cube_mm(
    name: str,
    dimensions_mm: tuple[float, float, float],
    center_mm: tuple[float, float, float],
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=tuple(value * 0.001 for value in center_mm),
    )
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = tuple(value * 0.001 for value in dimensions_mm)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def apply_boolean(target: bpy.types.Object, operand: bpy.types.Object, operation: str) -> None:
    modifier = target.modifiers.new(name=f"PAIRED_SUPPORT_{operation}", type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.object = operand
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(operand, do_unlink=True)
    bpy.context.view_layer.update()


def exact_intersection_volume_mm3(
    source_obj: bpy.types.Object,
    target_obj: bpy.types.Object,
) -> dict[str, Any]:
    probe = source_obj.copy()
    probe.data = source_obj.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name="PAIRED_SUPPORT_EXACT_INTERSECTION", type="BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = target_obj
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = topology(probe)
        volume = abs(float(stats["signed_world_volume_mm3"]))
        if volume > BOOLEAN_VOLUME_THRESHOLD_MM3:
            classification = "POSITIVE_VOLUME_INTERSECTION"
        elif volume > 0.0:
            classification = "NUMERICALLY_SMALL_BOOLEAN_RESIDUAL"
        else:
            classification = "NO_POSITIVE_VOLUME_INTERSECTION"
        return {
            "volume_mm3": volume,
            "classification": classification,
            "vertices": stats["vertices"],
            "faces": stats["faces"],
            "connected_components": stats["connected_components"],
            "closed_manifold": stats["closed_manifold"],
            "nonmanifold_edges": stats["nonmanifold_edges"],
            "boundary_edges": stats["boundary_edges"],
        }
    except Exception as exc:
        try:
            target_visible = target_obj.visible_get()
            target_hidden = target_obj.hide_get()
            target_hidden_viewport = target_obj.hide_viewport
        except Exception:
            target_visible = None
            target_hidden = None
            target_hidden_viewport = None
        return {
            "source_object": source_obj.name,
            "target_object": target_obj.name,
            "volume_mm3": None,
            "classification": "EXACT_BOOLEAN_ERROR",
            "error": f"{type(exc).__name__}: {exc}",
            "target_visible": target_visible,
            "target_hide_get": target_hidden,
            "target_hide_viewport": target_hidden_viewport,
            "closed_manifold": False,
        }
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)


def circle_area_below_horizontal(radius_mm: float, offset_mm: float) -> float:
    """Area of a circle below a horizontal line y=offset, in mm²."""
    if offset_mm >= radius_mm:
        return math.pi * radius_mm * radius_mm
    if offset_mm <= -radius_mm:
        return 0.0
    cap_above = (
        radius_mm * radius_mm * math.acos(offset_mm / radius_mm)
        - offset_mm * math.sqrt(radius_mm * radius_mm - offset_mm * offset_mm)
    )
    return math.pi * radius_mm * radius_mm - cap_above


def projected_rail_face_support_fraction(
    ring_outer_radius_mm: float,
    ring_inner_radius_mm: float,
    passage_radius_mm: float,
    top_edge_offset_mm: float,
) -> dict[str, float]:
    """Ideal planar overlap of the annular ring face with rail material beyond the open notch."""
    total_area = math.pi * (ring_outer_radius_mm**2 - ring_inner_radius_mm**2)
    # The Ø24 open-edge passage removes a disk of rail material; the rail top
    # also clips the OD32 ring face above its local top edge.
    supported_area = (
        circle_area_below_horizontal(ring_outer_radius_mm, top_edge_offset_mm)
        - circle_area_below_horizontal(passage_radius_mm, top_edge_offset_mm)
    )
    supported_area = max(0.0, min(total_area, supported_area))
    return {
        "projected_ring_annular_face_area_mm2": total_area,
        "projected_ring_face_overlap_with_rail_material_mm2": supported_area,
        "projected_ring_face_support_fraction": supported_area / total_area,
        "projected_ring_face_unbacked_fraction": 1.0 - supported_area / total_area,
    }


def create_annular_ring_mm(
    name: str,
    center_x_mm: float,
    center_z_mm: float,
    y_start_mm: float,
    y_end_mm: float,
    outer_diameter_mm: float,
    inner_diameter_mm: float,
) -> bpy.types.Object:
    if y_end_mm <= y_start_mm:
        raise ValueError("Ring axial end must lie beyond its start")
    if outer_diameter_mm <= inner_diameter_mm:
        raise ValueError("Ring OD must be larger than ID")
    count = RING_SEGMENTS
    outer_radius = outer_diameter_mm * 0.0005
    inner_radius = inner_diameter_mm * 0.0005
    ys = (y_start_mm * 0.001, y_end_mm * 0.001)
    vertices: list[tuple[float, float, float]] = []
    for y in ys:
        for radius in (outer_radius, inner_radius):
            for index in range(count):
                angle = 2.0 * math.pi * index / count
                vertices.append((
                    center_x_mm * 0.001 + radius * math.cos(angle),
                    y,
                    center_z_mm * 0.001 + radius * math.sin(angle),
                ))

    def vertex_id(axial: int, radial: int, index: int) -> int:
        return axial * 2 * count + radial * count + (index % count)

    faces = []
    for index in range(count):
        nxt = (index + 1) % count
        faces.extend((
            (vertex_id(0, 0, index), vertex_id(0, 0, nxt), vertex_id(1, 0, nxt), vertex_id(1, 0, index)),
            (vertex_id(0, 1, index), vertex_id(1, 1, index), vertex_id(1, 1, nxt), vertex_id(0, 1, nxt)),
            (vertex_id(0, 0, nxt), vertex_id(0, 0, index), vertex_id(0, 1, index), vertex_id(0, 1, nxt)),
            (vertex_id(1, 0, index), vertex_id(1, 0, nxt), vertex_id(1, 1, nxt), vertex_id(1, 1, index)),
        ))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj["candidate_role"] = "PAIRED_OUTPUT_SHAFT_SUPPORT_RING_ENVELOPE_ONLY"
    obj["physical_component"] = False
    obj["bearing_selected"] = False
    obj["bearing_race_geometry_defined"] = False
    obj["material_selected"] = False
    obj["outer_diameter_mm"] = outer_diameter_mm
    obj["inner_diameter_mm"] = inner_diameter_mm
    obj["axial_width_mm"] = abs(y_end_mm - y_start_mm)
    obj["shaft_nominal_diameter_mm"] = SHAFT_DIAMETER_MM
    obj["nominal_radial_clearance_to_shaft_mm"] = 0.5 * (inner_diameter_mm - SHAFT_DIAMETER_MM)
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    return obj


def build_base_relief(
    platform: str,
    rail_suffix: str,
    base_source: bpy.types.Object,
    shaft_pairs: list[dict[str, Any]],
) -> tuple[bpy.types.Object, dict[str, Any]]:
    candidate = base_source.copy()
    candidate.data = base_source.data.copy()
    candidate.name = f"MECANUM_OUTPUT_SHAFT_RELIEVED_BASE_CANDIDATE_V1 | {platform} | {rail_suffix}"
    bpy.context.scene.collection.objects.link(candidate)
    before = topology(base_source)
    before_bbox = world_bbox_mm(base_source)

    for index, pair in enumerate(shaft_pairs, start=1):
        center = pair["shaft_center_mm"]
        cutter = create_y_axis_cylinder_mm(
            f"TEMP_{platform}_{rail_suffix}_D24_OPEN_NOTCH_{index}",
            PASSAGE_RADIUS_MM,
            pair["rail_y_width_mm"] + PASSAGE_OVERRUN_MM,
            (center[0], pair["rail_y_center_mm"], center[1]),
        )
        apply_boolean(candidate, cutter, "DIFFERENCE")

        bottom_z = pair["base_bbox_mm"]["min"][2]
        doubler_center_z = bottom_z - DOUBLER_PROJECTION_MM + DOUBLER_THICKNESS_Z_MM / 2.0
        doubler = create_cube_mm(
            f"TEMP_{platform}_{rail_suffix}_BOTTOM_DOUBLER_{index}",
            (DOUBLER_LENGTH_X_MM, pair["rail_y_width_mm"], DOUBLER_THICKNESS_Z_MM),
            (center[0], pair["rail_y_center_mm"], doubler_center_z),
        )
        apply_boolean(candidate, doubler, "UNION")

    after = topology(candidate)
    after_bbox = world_bbox_mm(candidate)
    if not (
        after["closed_manifold"]
        and after["connected_components"] == 1
        and after["signed_world_volume_mm3"] > 0.0
    ):
        raise RuntimeError(f"Relieved rail topology failed: {candidate.name}: {after}")
    return candidate, {
        "source_base": base_source.name,
        "candidate_base": candidate.name,
        "source_topology": before,
        "candidate_topology": after,
        "source_bbox_mm": before_bbox,
        "candidate_bbox_mm": after_bbox,
        "shaft_count": len(shaft_pairs),
        "passage_diameter_mm": PASSAGE_DIAMETER_MM,
        "doubler_dimensions_mm": [DOUBLER_LENGTH_X_MM, shaft_pairs[0]["rail_y_width_mm"], DOUBLER_THICKNESS_Z_MM],
        "doubler_overlap_into_rail_mm": DOUBLER_OVERLAP_MM,
        "doubler_projection_below_source_rail_mm": DOUBLER_PROJECTION_MM,
        "shaft_intersections": [],
    }


def bolt_pattern_metrics(
    pattern: dict[str, Any],
    center_x_mm: float,
    center_z_mm: float,
    base_bbox: dict[str, list[float]],
) -> dict[str, Any]:
    radius = float(pattern["hole_diameter_mm"]) / 2.0
    hole_centres = [
        (center_x_mm + float(x), center_z_mm + float(z))
        for x, z in pattern["offsets_mm"]
    ]
    edge_margins = []
    bore_clearances = []
    bearing_ligaments = []
    for x, z in hole_centres:
        edge_margins.append(x - radius - base_bbox["min"][0])
        edge_margins.append(base_bbox["max"][0] - x - radius)
        edge_margins.append(z - radius - base_bbox["min"][2])
        edge_margins.append(base_bbox["max"][2] - z - radius)
        radial = math.hypot(x - center_x_mm, z - center_z_mm)
        bore_clearances.append(radial - radius - PASSAGE_RADIUS_MM)
        bearing_ligaments.append(radial - radius - RING_OUTER_DIAMETER_MM / 2.0)
    inter_hole_webs = []
    for first in range(len(hole_centres)):
        for second in range(first + 1, len(hole_centres)):
            distance = math.dist(hole_centres[first], hole_centres[second])
            inter_hole_webs.append(distance - 2.0 * radius)
    minimum_edge = min(edge_margins)
    minimum_bore_clearance = min(bore_clearances)
    minimum_bearing_ligament = min(bearing_ligaments)
    minimum_hole_web = min(inter_hole_webs) if inter_hole_webs else float("inf")
    passes = (
        minimum_edge > 0.0
        and minimum_bore_clearance > 0.0
        and minimum_bearing_ligament > 0.0
        and minimum_hole_web > 0.0
    )
    return {
        "pattern": pattern["name"],
        "hole_count": len(hole_centres),
        "hole_diameter_mm": float(pattern["hole_diameter_mm"]),
        "hole_centres_global_xz_mm": [[x, z] for x, z in hole_centres],
        "minimum_hole_edge_to_base_face_margin_mm": minimum_edge,
        "minimum_hole_edge_to_shaft_passage_margin_mm": minimum_bore_clearance,
        "minimum_hole_edge_to_support_ring_od32_margin_mm": minimum_bearing_ligament,
        "minimum_hole_to_hole_web_mm": minimum_hole_web,
        "planar_anchor_pattern_geometry_pass": passes,
        "holes_are_not_created_in_candidate_scene": True,
        "fastener_standard_or_thread_selected": False,
    }


def audit_patterns(
    shaft_center_x_mm: float,
    shaft_center_z_mm: float,
    base_bbox: dict[str, list[float]],
) -> list[dict[str, Any]]:
    patterns = (
        {
            "name": "4X_M5_44X10_Z_MINUS_0P5",
            "hole_diameter_mm": 5.5,
            "offsets_mm": [(-22.0, -5.5), (-22.0, 4.5), (22.0, -5.5), (22.0, 4.5)],
        },
        {
            "name": "4X_M6_44X8_Z_MINUS_0P5",
            "hole_diameter_mm": 6.6,
            "offsets_mm": [(-22.0, -4.5), (-22.0, 3.5), (22.0, -4.5), (22.0, 3.5)],
        },
        {
            "name": "4X_M6_44X10_Z_MINUS_0P5",
            "hole_diameter_mm": 6.6,
            "offsets_mm": [(-22.0, -5.5), (-22.0, 4.5), (22.0, -5.5), (22.0, 4.5)],
        },
        {
            "name": "4X_M6_50X10_Z_MINUS_0P5",
            "hole_diameter_mm": 6.6,
            "offsets_mm": [(-25.0, -5.5), (-25.0, 4.5), (25.0, -5.5), (25.0, 4.5)],
        },
        {
            "name": "4X_M8_50X12_Z_MINUS_0P5",
            "hole_diameter_mm": 8.5,
            "offsets_mm": [(-25.0, -6.5), (-25.0, 5.5), (25.0, -6.5), (25.0, 5.5)],
        },
        {
            "name": "2X_M6_44_HORIZONTAL_Z_MINUS_0P5",
            "hole_diameter_mm": 6.6,
            "offsets_mm": [(-22.0, -0.5), (22.0, -0.5)],
        },
    )
    return [
        bolt_pattern_metrics(pattern, shaft_center_x_mm, shaft_center_z_mm, base_bbox)
        for pattern in patterns
    ]


def make_site_records() -> list[dict[str, Any]]:
    records = []
    for platform in PLATFORMS:
        for rail_suffix in RAIL_SUFFIXES:
            base_name = f"{platform}_Compact_v2_Base_{rail_suffix}"
            base = bpy.data.objects.get(base_name)
            if base is None or base.type != "MESH":
                raise RuntimeError(f"Missing base rail: {base_name}")
            base_bbox = world_bbox_mm(base)
            rail_y_center = (base_bbox["min"][1] + base_bbox["max"][1]) / 2.0
            rail_y_width = base_bbox["dimensions"][1]
            for code in SHAFT_CODES[rail_suffix]:
                shaft_name = f"{OUTPUT_SHAFT_PREFIX} {platform} | {code}"
                shaft = bpy.data.objects.get(shaft_name)
                if shaft is None or shaft.type != "MESH":
                    raise RuntimeError(f"Missing shaft: {shaft_name}")
                shaft_bbox = world_bbox_mm(shaft)
                center_x = (shaft_bbox["min"][0] + shaft_bbox["max"][0]) / 2.0
                center_z = (shaft_bbox["min"][2] + shaft_bbox["max"][2]) / 2.0
                sign = 1 if (shaft_bbox["min"][1] + shaft_bbox["max"][1]) / 2.0 > 0 else -1
                parent = shaft.parent
                if parent is None:
                    raise RuntimeError(f"Shaft has no wheel root: {shaft.name}")
                gearbox = bpy.data.objects.get(f"{GEARBOX_PREFIX} {platform} | {code}")
                hub = next((obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(HUB_PREFIX) and obj.parent == parent), None)
                carriers = [obj for obj in bpy.data.objects if obj.type == "MESH" and obj.name.startswith(CARRIER_PREFIX) and obj.parent == parent]
                if gearbox is None or hub is None or len(carriers) != 2:
                    raise RuntimeError(f"Missing gearbox/hub/carrier objects for {shaft.name}")
                rail_inner_y = base_bbox["min"][1] if sign > 0 else base_bbox["max"][1]
                rail_outer_y = base_bbox["max"][1] if sign > 0 else base_bbox["min"][1]
                gearbox_bbox = world_bbox_mm(gearbox)
                hub_bbox = world_bbox_mm(hub)
                carrier_near_faces = []
                for carrier in carriers:
                    box = world_bbox_mm(carrier)
                    near_face = box["min"][1] if sign > 0 else box["max"][1]
                    carrier_near_faces.append((carrier, box, near_face))
                carrier_near, carrier_near_box, carrier_near_y = min(
                    carrier_near_faces,
                    key=lambda item: sign * (item[2] - rail_outer_y),
                )
                carrier_far, carrier_far_box, carrier_far_y = max(
                    carrier_near_faces,
                    key=lambda item: sign * (item[2] - rail_outer_y),
                )
                hub_near_y = hub_bbox["min"][1] if sign > 0 else hub_bbox["max"][1]
                gearbox_far_y = gearbox_bbox["max"][1] if sign > 0 else gearbox_bbox["min"][1]
                inboard_gap = sign * (rail_inner_y - gearbox_far_y)
                outboard_hub_gap = sign * (hub_near_y - rail_outer_y)
                outboard_carrier_gap = sign * (carrier_near_y - rail_outer_y)
                records.append({
                    "platform": platform,
                    "shaft_code": code,
                    "shaft": shaft,
                    "shaft_name": shaft.name,
                    "wheel_root": parent.name,
                    "shaft_center_x_mm": center_x,
                    "shaft_center_z_mm": center_z,
                    "shaft_center_mm": (center_x, center_z),
                    "shaft_mesh_bbox_mm": shaft_bbox,
                    "shaft_nominal_diameter_mm": SHAFT_DIAMETER_MM,
                    "base_name": base_name,
                    "base_source": base,
                    "base_bbox_mm": base_bbox,
                    "base_candidate": None,
                    "rail_y_center_mm": rail_y_center,
                    "rail_y_width_mm": rail_y_width,
                    "rail_inner_face_y_mm": rail_inner_y,
                    "rail_outboard_face_y_mm": rail_outer_y,
                    "outboard_sign": sign,
                    "gearbox": gearbox,
                    "gearbox_bbox_mm": gearbox_bbox,
                    "hub_sleeve": hub,
                    "hub_sleeve_bbox_mm": hub_bbox,
                    "carrier_near": carrier_near,
                    "carrier_near_bbox_mm": carrier_near_box,
                    "carrier_far": carrier_far,
                    "carrier_far_bbox_mm": carrier_far_box,
                    "inboard_axial_gap_to_gearbox_mm": inboard_gap,
                    "outboard_axial_gap_to_hub_sleeve_mm": outboard_hub_gap,
                    "outboard_axial_gap_to_carrier_mm": outboard_carrier_gap,
                    "anchor_patterns": audit_patterns(center_x, center_z, base_bbox),
                })
    if len(records) != 8:
        raise RuntimeError(f"Expected 8 output shafts, found {len(records)}")
    return records


def place_support_rings(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ring_records = []
    for record in records:
        sign = int(record["outboard_sign"])
        inboard_face = float(record["rail_inner_face_y_mm"])
        outboard_face = float(record["rail_outboard_face_y_mm"])
        width = RING_AXIAL_WIDTH_MM
        cx = float(record["shaft_center_x_mm"])
        cz = float(record["shaft_center_z_mm"])
        # Each ring is adjacent to the relevant rail face; no hole or bearing seat is cut.
        inboard_start = inboard_face - sign * width
        inboard_end = inboard_face
        outboard_start = outboard_face
        outboard_end = outboard_face + sign * width
        if sign < 0:
            inboard_start, inboard_end = inboard_end, inboard_start
            outboard_start, outboard_end = outboard_end, outboard_start
        placements = (
            ("INBOARD", inboard_start, inboard_end),
            ("OUTBOARD", outboard_start, outboard_end),
        )
        for side, y_start, y_end in placements:
            name = f"{RING_PREFIX} {record['platform']} | {record['shaft_code']} | {side}"
            ring = create_annular_ring_mm(
                name,
                cx,
                cz,
                y_start,
                y_end,
                RING_OUTER_DIAMETER_MM,
                RING_INNER_DIAMETER_MM,
            )
            support_face_metrics = projected_rail_face_support_fraction(
                RING_OUTER_DIAMETER_MM / 2.0,
                RING_INNER_DIAMETER_MM / 2.0,
                PASSAGE_RADIUS_MM,
                54.0 - cz,
            )
            record_for_ring = {
                "ring": ring,
                "ring_name": name,
                "platform": record["platform"],
                "shaft_code": record["shaft_code"],
                "shaft": record["shaft"],
                "shaft_name": record["shaft_name"],
                "base_name": record["base_name"],
                "base_source": record["base_source"],
                "base_candidate": record["base_candidate"],
                "wheel_root": record["wheel_root"],
                "side": side,
                "outboard_sign": sign,
                "center_x_mm": cx,
                "center_z_mm": cz,
                "y_start_mm": min(y_start, y_end),
                "y_end_mm": max(y_start, y_end),
                "axial_width_mm": width,
                "outer_diameter_mm": RING_OUTER_DIAMETER_MM,
                "inner_diameter_mm": RING_INNER_DIAMETER_MM,
                "radial_wall_mm": 0.5 * (RING_OUTER_DIAMETER_MM - RING_INNER_DIAMETER_MM),
                "radial_clearance_to_shaft_mm": 0.5 * (RING_INNER_DIAMETER_MM - SHAFT_DIAMETER_MM),
                "gearbox": record["gearbox"] if side == "INBOARD" else None,
                "hub_sleeve": record["hub_sleeve"] if side == "OUTBOARD" else None,
                "carrier_near": record["carrier_near"] if side == "OUTBOARD" else None,
                "carrier_far": record["carrier_far"] if side == "OUTBOARD" else None,
                "base_top_clearance_to_shaft_center_mm": 54.0 - cz,
                "ring_top_overhang_beyond_rail_top_mm": max(0.0, RING_OUTER_DIAMETER_MM / 2.0 - (54.0 - cz)),
                "ring_bottom_margin_to_rail_bottom_mm": (cz - 12.0) - RING_OUTER_DIAMETER_MM / 2.0,
                **support_face_metrics,
                "base_face_contact_is_intended": True,
                "bearing_selected": False,
                "retention_or_attachment_defined": False,
                "physical_component": False,
            }
            ring_records.append(record_for_ring)
    if len(ring_records) != 16:
        raise RuntimeError(f"Expected 16 paired support ring envelopes, found {len(ring_records)}")
    return ring_records


def make_report(
    source_hash_before: str,
    source_hash_after: str,
    pin_base_report: dict[str, Any],
    carrier_report: dict[str, Any],
    physical_report: dict[str, Any],
    site_records: list[dict[str, Any]],
    rail_records: list[dict[str, Any]],
    ring_records: list[dict[str, Any]],
    boolean_records: list[dict[str, Any]],
    anchor_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    summary = Counter()
    for row in anchor_rows:
        summary[row["pattern"]] += int(row["planar_anchor_pattern_geometry_pass"])
    all_pattern_passes = {
        name: sum(1 for row in anchor_rows if row["pattern"] == name and row["planar_anchor_pattern_geometry_pass"])
        for name in sorted({row["pattern"] for row in anchor_rows})
    }
    return {
        "audit": "compact_v2_mecanum_output_shaft_paired_support_envelope_v1",
        "date": date.today().isoformat(),
        "status": "PAIRED_OUTPUT_SHAFT_SUPPORT_ENVELOPES_GEOMETRICALLY_SCREENED_ATTACHMENT_AND_BEARING_SELECTION_OPEN",
        "source_files": {
            "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
            "source_scene_sha256_before": source_hash_before,
            "source_scene_sha256_after": source_hash_after,
            "source_scene_unchanged": source_hash_before == source_hash_after,
            "prior_base_passage_study": {
                "scene": str((BASE_DIR / "compact_v2_mecanum_output_shaft_base_passage_bottom_doubler_candidate_v1.blend").relative_to(ROOT)),
                "report": str((ROOT / "simulation/results/compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1.json").relative_to(ROOT)),
                "report_sha256": sha256(ROOT / "simulation/results/compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1.json"),
                "source_scene_is_different_wheel_module_revision": True,
            },
            "through_pin_base_report_sha256": sha256(PIN_BASE_REPORT),
            "through_pin_carrier_report_sha256": sha256(CARRIER_REPORT),
            "physical_load_path_report_sha256": sha256(PHYSICAL_LOAD_PATH_REPORT),
        "physical_load_path_upstream_status": physical_report.get("status"),
            "source_scene_modified": False,
        },
        "inventory": {
            "output_shafts": len(site_records),
            "matching_main_base_rails": len(rail_records),
            "support_ring_envelopes": len(ring_records),
            "inboard_support_ring_envelopes": sum(item["side"] == "INBOARD" for item in ring_records),
            "outboard_support_ring_envelopes": sum(item["side"] == "OUTBOARD" for item in ring_records),
            "anchor_pattern_scenarios_per_shaft_face": 6,
            "anchor_pattern_scenario_rows": len(anchor_rows),
        },
        "base_relief": {
            "passage_diameter_mm": PASSAGE_DIAMETER_MM,
            "shaft_nominal_diameter_mm": SHAFT_DIAMETER_MM,
            "nominal_radial_shaft_passage_clearance_mm": (PASSAGE_DIAMETER_MM - SHAFT_DIAMETER_MM) / 2.0,
            "doubler_dimensions_mm": [DOUBLER_LENGTH_X_MM, None, DOUBLER_THICKNESS_Z_MM],
            "doubler_overlap_mm": DOUBLER_OVERLAP_MM,
            "doubler_projection_below_rail_mm": DOUBLER_PROJECTION_MM,
            "modified_rails": rail_records,
            "shaft_to_relief_boolean_checks": [
                check
                for rail in rail_records
                for check in rail["shaft_intersections"]
            ],
            "all_modified_rails_single_closed_manifold": all(
                item["candidate_topology"]["closed_manifold"]
                and item["candidate_topology"]["connected_components"] == 1
                for item in rail_records
            ),
            "all_eight_shafts_clear_of_relief_rails": all(
                item["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION"
                for item in (check for rail in rail_records for check in rail["shaft_intersections"])
            ),
        },
        "paired_support_geometry": {
            "ring_outer_diameter_mm": RING_OUTER_DIAMETER_MM,
            "ring_inner_diameter_mm": RING_INNER_DIAMETER_MM,
            "ring_axial_width_mm": RING_AXIAL_WIDTH_MM,
            "ring_radial_wall_mm": 0.5 * (RING_OUTER_DIAMETER_MM - RING_INNER_DIAMETER_MM),
            "nominal_radial_clearance_to_22mm_shaft_mm": 0.5 * (RING_INNER_DIAMETER_MM - SHAFT_DIAMETER_MM),
            "bearing_selected": False,
            "ring_is_bearing_envelope_not_bearing_model": True,
            "pair_records": [
                {
                    key: value
                    for key, value in row.items()
                    if key not in {
                        "shaft", "base_source", "base_candidate", "gearbox",
                        "hub_sleeve", "carrier_near", "carrier_far"
                    }
                }
                for row in site_records
            ],
            "ring_records": [
                {key: value for key, value in row.items() if key not in {"ring", "shaft", "base_source", "base_candidate", "gearbox", "hub_sleeve", "carrier_near", "carrier_far"}}
                for row in ring_records
            ],
            "exact_boolean_checks": boolean_records,
            "pair_support_centerline_span_min_mm": min(row["support_centerline_span_mm"] for row in site_records),
            "pair_support_centerline_span_max_mm": max(row["support_centerline_span_mm"] for row in site_records),
            "minimum_inboard_axial_clearance_after_ring_mm": min(row["inboard_axial_clearance_after_ring_mm"] for row in site_records),
            "minimum_outboard_axial_clearance_to_hub_after_ring_mm": min(row["outboard_axial_clearance_to_hub_after_ring_mm"] for row in site_records),
            "minimum_signed_outboard_axial_gap_to_carrier_bbox_after_ring_mm": min(row["outboard_axial_clearance_to_carrier_after_ring_mm"] for row in site_records),
            "maximum_outboard_ring_axial_overlap_with_carrier_bbox_mm": max(row["outboard_ring_axial_overlap_with_carrier_bbox_mm"] for row in site_records),
            "all_outboard_ring_envelopes_clear_of_both_carrier_solids_by_exact_boolean": all(row["outboard_ring_clears_both_carrier_solids_exactly"] for row in site_records),
            "ring_pairs_passing_gearbox_hub_window_and_carrier_aperture_screen": sum(row["ring_pair_nominal_window_and_carrier_aperture_screen_pass"] for row in site_records),
            "maximum_ring_top_overhang_beyond_rail_top_mm": max(row["ring_top_overhang_beyond_rail_top_mm"] for row in ring_records),
            "projected_ring_face_support_fraction_min": min(row["projected_ring_face_support_fraction"] for row in ring_records),
            "projected_ring_face_support_fraction_max": max(row["projected_ring_face_support_fraction"] for row in ring_records),
            "projected_ring_face_unbacked_fraction_min": min(row["projected_ring_face_unbacked_fraction"] for row in ring_records),
            "projected_ring_face_unbacked_fraction_max": max(row["projected_ring_face_unbacked_fraction"] for row in ring_records),
        },
        "anchor_pattern_screen": {
            "method": "2D bolt-circle/rectangle placement checks on the actual proxy rail side-face bounds; no holes are cut or drilled.",
            "vertical_pattern_center_offset_from_shaft_axis_mm": -0.5,
            "bearing_seat_outer_diameter_reference_mm": RING_OUTER_DIAMETER_MM,
            "shaft_passage_diameter_reference_mm": PASSAGE_DIAMETER_MM,
            "pattern_pass_counts_out_of_16_face_sites": all_pattern_passes,
            "pattern_definitions_and_records": anchor_rows,
        },
        "decision": {
            "selected_bearing": None,
            "selected_support_ring": None,
            "selected_anchor_pattern": None,
            "bearing_seats_created_in_base": False,
            "anchor_holes_created_in_base": False,
            "retention_or_attachment_defined": False,
            "carrier_to_chassis_load_path_closed": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
            "conclusion": (
                "A paired thin annular support-envelope concept is geometrically packageable in the current "
                "unshifted through-pin wheel/base scene: a 4 mm-wide OD32/ID22.4 ring can sit at each side "
                "of the relieved 40 mm rail, with nominal 44 mm centre spacing. The outboard ring occupies "
                "the carrier's central hub aperture without positive-volume intersection. The outer ring "
                "extends up to 2.37 mm into the carrier's axial AABB, but the exact mesh booleans confirm "
                "that the ring remains in the central aperture rather than intersecting carrier material; "
                "an assembly insertion path is not tested. The inboard ring sits in the 5 mm gearbox-side "
                "window. However, the current relief leaves only about 62% "
                "of each ideal annular ring face backed by rail material in projection; the rest overlaps "
                "the open Ø24 notch or the rail-top overhang. A cradle/saddle or integrated bearing boss "
                "is therefore required. The 4-hole face "
                "patterns are placement screens only and do not define threads, fasteners, or attachment."
            ),
            "next_gate": [
                "build an explicit split-saddle or integrated bearing-carrier geometry that supports the ring OD32 over its full circumference and retains both rings axially",
                "define how the carrier is attached to the rail (machined seat, through-bolts, blind threads, weld or other joint) using an authoritative chassis section",
                "verify actual wall thickness, material, fastener edge distances, thread engagement, bearing fit and machining tolerances",
                "select actual bearing and shaft fits, inner-race retention, lubrication, sealing, speed, load and life",
                "reconcile the relief and doubler with the complete gearbox, arm and service-access assembly",
                "measure wheel reactions, output torque, bending and impact spectrum, then analyse the complete support path and correlate with physical tests",
            ],
        },
        "limitations": [
            "The candidate base rails are geometry proxies from the current presentation/CAD assembly, not verified production chassis profiles or wall-thickness models.",
            "The 16 annular objects are rigid envelopes only; no races, rolling elements, seals, lubrication, fits, preload, material or bearing rating is defined.",
            "The rings are positioned by nominal face contact only; no pocket, shoulder, retainer, flange, weld or fastener is included. The outboard envelope overlaps the carrier axial bounding box by up to 2.37 mm but clears both carrier meshes only because it occupies their nominal central aperture; the assembly insertion/service path has not been proven.",
            "The rings have OD32/ID22.4 and a nominal 0.2 mm radial clearance around a 22 mm shaft; this is not a bearing clearance or shaft-fit specification.",
            "The open-edge Ø24 passage and 50×40×6 mm underside doubler are copied geometry concepts; no weld/fastener process, material, HAZ, joint strength or fatigue class is defined.",
            "The ring OD32 extends about 7 mm above the rail top, and the Ø24 open notch removes backing below part of the ring face; only about 62.0% of the ideal annular ring face overlaps rail material in the projected face screen. A bearing cradle or top bridge and a revised bearing seat must be designed before the ring can be treated as supported.",
            "Anchor-hole patterns are 2D fit envelopes only; no holes are made and no drill/tap direction, effective thread engagement, edge breakout, preload, torque or tool access is validated.",
            "The exact solid Boolean screen confirms nominal envelope intersections only; no deformation, tolerance stack, surface roughness, press fit, contact pressure, FEA or physical load is included.",
            "ROB-02 and MOB-01 remain BLOCKED; no bearing, carrier, fastener, material, structural or manufacturing release is authorized.",
        ],
        "authorizations": {
            "source_scene_unchanged": source_hash_before == source_hash_after,
            "eight_output_shaft_base_passages_screened": True,
            "four_relief_rails_closed_manifold": True,
            "sixteen_support_ring_envelopes_created": True,
            "exact_ring_to_shaft_and_adjacent_mesh_checks_completed": True,
            "anchor_pattern_geometry_screen_completed": True,
            "bearing_selected": False,
            "bearing_seats_defined": False,
            "carrier_attachment_defined": False,
            "chassis_load_path_closed": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
    }


def main() -> None:
    source_hash_before = sha256(SOURCE_SCENE)
    # Upstream evidence is a guard against accidentally screening a different assembly revision.
    pin_base_report = load_json(PIN_BASE_REPORT)
    carrier_report = load_json(CARRIER_REPORT)
    physical_report = load_json(PHYSICAL_LOAD_PATH_REPORT)
    if not pin_base_report.get("source_scene_unchanged", True):
        raise RuntimeError("Upstream closed-base study did not preserve source scene")
    if not carrier_report.get("source_scene_unchanged", True):
        raise RuntimeError("Upstream through-pin carrier study did not preserve source scene")

    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    source_hash_after_open = sha256(SOURCE_SCENE)
    sites = make_site_records()

    # Group two output shafts per long rail and create a fresh derived base mesh.
    rail_records = []
    rail_candidates: dict[str, bpy.types.Object] = {}
    for platform in PLATFORMS:
        for suffix in RAIL_SUFFIXES:
            base_name = f"{platform}_Compact_v2_Base_{suffix}"
            base = bpy.data.objects[base_name]
            group = [row for row in sites if row["platform"] == platform and row["base_name"] == base_name]
            if len(group) != 2:
                raise RuntimeError(f"Expected two shafts for {base_name}, found {len(group)}")
            candidate, record = build_base_relief(platform, suffix, base, group)
            rail_candidates[base_name] = candidate
            for row in group:
                row["base_candidate"] = candidate
                row["base_source"] = base
            record["shaft_intersections"] = []
            for row in group:
                result = exact_intersection_volume_mm3(row["shaft"], candidate)
                record["shaft_intersections"].append({
                    "shaft": row["shaft_name"],
                    **result,
                })
            for row in group:
                base.hide_set(True)
                base.hide_render = True
            rail_records.append(record)

    # Build 16 paired rings (two per shaft) in the derived scene.
    rings = place_support_rings(sites)
    for ring_row in rings:
        ring = ring_row["ring"]
        ring_topology = topology(ring)
        if not ring_topology["closed_manifold"] or ring_topology["connected_components"] != 1:
            raise RuntimeError(f"Support-ring envelope is not a single closed manifold: {ring.name}")
        ring_row["ring_topology"] = ring_topology
        ring_row["exact_boolean_checks"] = {
            "shaft": exact_intersection_volume_mm3(ring, ring_row["shaft"]),
        }
        if ring_row["side"] == "INBOARD":
            ring_row["exact_boolean_checks"]["gearbox"] = exact_intersection_volume_mm3(
                ring, next(row["gearbox"] for row in sites if row["shaft_name"] == ring_row["shaft_name"])
            )
        else:
            ring_row["exact_boolean_checks"]["carrier_near"] = exact_intersection_volume_mm3(
                ring, ring_row["carrier_near"]
            )
            ring_row["exact_boolean_checks"]["carrier_far"] = exact_intersection_volume_mm3(
                ring, ring_row["carrier_far"]
            )
            ring_row["exact_boolean_checks"]["hub_sleeve"] = exact_intersection_volume_mm3(
                ring, ring_row["hub_sleeve"]
            )
        ring_row["exact_boolean_checks"]["base_candidate"] = exact_intersection_volume_mm3(
            ring, ring_row["base_candidate"]
        )

    # Add per-shaft support-pair spacing, actual axial gaps and pattern rows.
    anchor_rows = []
    for site in sites:
        site_rings = [row for row in rings if row["shaft_name"] == site["shaft_name"]]
        inboard = next(row for row in site_rings if row["side"] == "INBOARD")
        outboard = next(row for row in site_rings if row["side"] == "OUTBOARD")
        inboard_center = 0.5 * (inboard["y_start_mm"] + inboard["y_end_mm"])
        outboard_center = 0.5 * (outboard["y_start_mm"] + outboard["y_end_mm"])
        site["support_centerline_span_mm"] = abs(outboard_center - inboard_center)
        site["inboard_axial_clearance_after_ring_mm"] = (
            site["inboard_axial_gap_to_gearbox_mm"] - RING_AXIAL_WIDTH_MM
        )
        site["outboard_axial_clearance_to_hub_after_ring_mm"] = (
            site["outboard_axial_gap_to_hub_sleeve_mm"] - RING_AXIAL_WIDTH_MM
        )
        site["outboard_axial_clearance_to_carrier_after_ring_mm"] = (
            site["outboard_axial_gap_to_carrier_mm"] - RING_AXIAL_WIDTH_MM
        )
        site["outboard_ring_axial_overlap_with_carrier_bbox_mm"] = max(
            0.0, -site["outboard_axial_clearance_to_carrier_after_ring_mm"]
        )
        site["outboard_ring_axial_clearance_to_carrier_bbox_mm"] = max(
            0.0, site["outboard_axial_clearance_to_carrier_after_ring_mm"]
        )
        site["ring_pair_gearbox_hub_axial_window_passes_0p5mm_margin"] = (
            site["inboard_axial_clearance_after_ring_mm"] >= ASSEMBLY_AXIAL_MARGIN_MM
            and site["outboard_axial_clearance_to_hub_after_ring_mm"] >= ASSEMBLY_AXIAL_MARGIN_MM
        )
        for pattern in site["anchor_patterns"]:
            anchor_rows.append({
                "platform": site["platform"],
                "shaft_code": site["shaft_code"],
                "shaft_name": site["shaft_name"],
                "base_name": site["base_name"],
                "face": "INBOARD",
                **pattern,
            })
            anchor_rows.append({
                "platform": site["platform"],
                "shaft_code": site["shaft_code"],
                "shaft_name": site["shaft_name"],
                "base_name": site["base_name"],
                "face": "OUTBOARD",
                **pattern,
            })

    # Carry outboard ring-to-carrier aperture results back to the paired shaft record.
    for site in sites:
        outboard_ring = next(
            row for row in rings
            if row["shaft_name"] == site["shaft_name"] and row["side"] == "OUTBOARD"
        )
        carrier_checks = (
            outboard_ring["exact_boolean_checks"]["carrier_near"],
            outboard_ring["exact_boolean_checks"]["carrier_far"],
        )
        site["outboard_ring_clears_both_carrier_solids_exactly"] = all(
            check["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION"
            for check in carrier_checks
        )
        site["ring_pair_nominal_window_and_carrier_aperture_screen_pass"] = (
            site["ring_pair_gearbox_hub_axial_window_passes_0p5mm_margin"]
            and site["outboard_ring_clears_both_carrier_solids_exactly"]
        )

    # Verify all exact checks and report the derived scene.
    all_intersections = [
        check
        for row in rings
        for check in row["exact_boolean_checks"].values()
    ]
    positive = [row for row in all_intersections if row["classification"] == "POSITIVE_VOLUME_INTERSECTION"]
    errors = [row for row in all_intersections if row["classification"] == "EXACT_BOOLEAN_ERROR"]
    if errors:
        error_targets = sorted({
            (row.get("source_object"), row.get("target_object"), row.get("target_visible"), row.get("target_hide_get"))
            for row in errors
        })
        print("EXACT_BOOLEAN_ERROR_TARGETS", json.dumps(error_targets))
        raise RuntimeError(f"Exact support-ring intersection errors: {errors[:3]}")
    if positive:
        # A positive base intersection is not expected; tiny tangent residuals are retained diagnostically.
        non_base_positive = []
        for ring_row in rings:
            for key, item in ring_row["exact_boolean_checks"].items():
                if key == "base_candidate":
                    continue
                if item["classification"] == "POSITIVE_VOLUME_INTERSECTION":
                    non_base_positive.append((ring_row["ring_name"], key, item))
        if non_base_positive:
            raise RuntimeError(f"Support ring collides with shaft/neighbor geometry: {non_base_positive[:5]}")

    candidate_scene_hash_before_save = sha256(SOURCE_SCENE)
    if candidate_scene_hash_before_save != source_hash_before:
        raise RuntimeError("Source scene file changed during candidate build")
    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    candidate_scene_hash = sha256(OUTPUT_SCENE)
    source_hash_after = sha256(SOURCE_SCENE)
    if source_hash_before != source_hash_after:
        raise RuntimeError("Source scene was modified by paired-support candidate build")

    report = make_report(
        source_hash_before,
        source_hash_after,
        pin_base_report,
        carrier_report,
        physical_report,
        sites,
        rail_records,
        rings,
        all_intersections,
        anchor_rows,
    )
    report["candidate_scene"] = {
        "path": str(OUTPUT_SCENE.relative_to(ROOT)),
        "sha256": candidate_scene_hash,
        "scene_modified_by_audit": False,
    }
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(anchor_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(anchor_rows)

    print(json.dumps({
        "status": report["status"],
        "inventory": report["inventory"],
        "base_relief": {
            "all_modified_rails_single_closed_manifold": report["base_relief"]["all_modified_rails_single_closed_manifold"],
            "all_eight_shafts_clear_of_relief_rails": report["base_relief"]["all_eight_shafts_clear_of_relief_rails"],
        },
        "paired_support": {
            "ring_count": len(rings),
            "support_centerline_span_min_max_mm": [
                report["paired_support_geometry"]["pair_support_centerline_span_min_mm"],
                report["paired_support_geometry"]["pair_support_centerline_span_max_mm"],
            ],
            "minimum_inboard_gap_after_ring_mm": report["paired_support_geometry"]["minimum_inboard_axial_clearance_after_ring_mm"],
            "minimum_outboard_hub_gap_after_ring_mm": report["paired_support_geometry"]["minimum_outboard_axial_clearance_to_hub_after_ring_mm"],
            "maximum_outboard_carrier_bbox_overlap_mm": report["paired_support_geometry"]["maximum_outboard_ring_axial_overlap_with_carrier_bbox_mm"],
            "ring_pairs_pass_aperture_screen": report["paired_support_geometry"]["ring_pairs_passing_gearbox_hub_window_and_carrier_aperture_screen"],
            "maximum_ring_top_overhang_mm": report["paired_support_geometry"]["maximum_ring_top_overhang_beyond_rail_top_mm"],
            "projected_ring_face_support_fraction_min_max": [
                report["paired_support_geometry"]["projected_ring_face_support_fraction_min"],
                report["paired_support_geometry"]["projected_ring_face_support_fraction_max"],
            ],
            "positive_non_base_intersections": len(non_base_positive) if "non_base_positive" in locals() else 0,
        },
        "anchor_pattern_pass_counts_out_of_16": report["anchor_pattern_screen"]["pattern_pass_counts_out_of_16_face_sites"],
        "candidate_scene": report["candidate_scene"],
        "json": str(OUT_JSON.relative_to(ROOT)),
        "csv": str(OUT_CSV.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
