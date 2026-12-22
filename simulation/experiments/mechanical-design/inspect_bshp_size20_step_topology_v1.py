#!/usr/bin/env python3
"""Extract auditable dimensional/topological facts from Bosch family STEP.

This is a narrow STEP entity reader, not a B-Rep geometry kernel or STEP validator.
It intentionally reports only topological vertices, analytic planes/cylinders,
face-boundary loops and circular-edge data present in the source file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

ENTITY_RE = re.compile(r"(?m)^\s*#(\d+)\s*=\s*(.*?);\s*$", re.S)
NUMBER_RE = r"[+\-0-9.Ee]+"


def refs(record: str) -> list[int]:
    return [int(value) for value in re.findall(r"#(\d+)", record)]


def tuple_argument(record: str, entity_type: str) -> tuple[float, ...] | None:
    match = re.search(
        entity_type + r"\s*\(\s*'[^']*'\s*,\s*\(([^)]*)\)", record
    )
    if not match:
        return None
    try:
        return tuple(float(value.strip()) for value in match.group(1).split(","))
    except ValueError:
        return None


def scalar_reference(record: str, entity_type: str) -> tuple[int, float] | None:
    match = re.match(
        entity_type + r"\s*\(\s*'[^']*'\s*,\s*#(\d+)\s*,\s*(" + NUMBER_RE + r")",
        record,
    )
    return (int(match.group(1)), float(match.group(2))) if match else None


def rounded_point(point: tuple[float, ...] | None) -> list[float] | None:
    return [round(value, 5) for value in point] if point is not None else None


def parse_step_text(text: str, *, file_name: str, file_bytes: int, sha256: str) -> dict[str, Any]:
    entities = {int(match.group(1)): match.group(2).strip() for match in ENTITY_RE.finditer(text)}
    if not entities:
        raise ValueError("No STEP entities found")

    points = {
        key: tuple_argument(value, "CARTESIAN_POINT")
        for key, value in entities.items()
        if value.startswith("CARTESIAN_POINT(")
    }
    directions = {
        key: tuple_argument(value, "DIRECTION")
        for key, value in entities.items()
        if value.startswith("DIRECTION(")
    }
    placements: dict[int, tuple[tuple[float, ...] | None, tuple[float, ...] | None, tuple[float, ...] | None]] = {}
    for key, value in entities.items():
        if value.startswith("AXIS2_PLACEMENT_3D("):
            references = refs(value)
            if len(references) >= 3:
                placements[key] = (
                    points.get(references[0]),
                    directions.get(references[1]),
                    directions.get(references[2]),
                )

    vertices: list[tuple[int, tuple[float, ...]]] = []
    for key, value in entities.items():
        if value.startswith("VERTEX_POINT("):
            references = refs(value)
            if references and points.get(references[-1]) is not None:
                vertices.append((key, points[references[-1]]))
    if not vertices:
        raise ValueError("No topological VERTEX_POINT coordinates found")
    bbox_columns = list(zip(*(point for _, point in vertices)))
    bbox = {
        axis: [round(min(column), 5), round(max(column), 5)]
        for axis, column in zip("XYZ", bbox_columns)
    }
    bbox_lengths = {axis: round(bounds[1] - bounds[0], 5) for axis, bounds in bbox.items()}

    planes: dict[int, tuple[tuple[float, ...] | None, tuple[float, ...] | None]] = {}
    cylinders: list[dict[str, Any]] = []
    for key, value in entities.items():
        if value.startswith("PLANE("):
            references = refs(value)
            if references:
                origin, normal, _ = placements.get(references[-1], (None, None, None))
                planes[key] = (origin, normal)
        elif value.startswith("CYLINDRICAL_SURFACE("):
            parsed = scalar_reference(value, "CYLINDRICAL_SURFACE")
            if parsed:
                placement_id, radius = parsed
                origin, axis, _ = placements.get(placement_id, (None, None, None))
                cylinders.append({"entity": key, "radius_mm": radius, "origin": origin, "axis": axis})

    face_support_counts: Counter[int] = Counter()
    for value in entities.values():
        if value.startswith("ADVANCED_FACE("):
            references = refs(value)
            if references:
                face_support_counts[references[-1]] += 1

    def circle_data(edge_curve_id: int) -> dict[str, Any] | None:
        edge = entities.get(edge_curve_id, "")
        if not edge.startswith("EDGE_CURVE("):
            return None
        edge_references = refs(edge)
        if not edge_references:
            return None
        curve = entities.get(edge_references[-1], "")
        parsed = scalar_reference(curve, "CIRCLE") if curve.startswith("CIRCLE(") else None
        if not parsed:
            return None
        placement_id, radius = parsed
        origin, axis, _ = placements.get(placement_id, (None, None, None))
        return {"radius_mm": radius, "center_mm": origin, "axis": axis}

    def bound_geometry(bound_id: int) -> tuple[list[dict[str, Any]], list[tuple[float, ...]]]:
        bound = entities.get(bound_id, "")
        bound_references = refs(bound)
        if not bound_references:
            return [], []
        loop_id = bound_references[-1]
        loop = entities.get(loop_id, "")
        edge_ids = refs(loop) if loop.startswith("EDGE_LOOP(") else []
        circles_for_bound: dict[tuple[Any, ...], dict[str, Any]] = {}
        bound_points: list[tuple[float, ...]] = []
        for oriented_edge_id in edge_ids:
            oriented_edge = entities.get(oriented_edge_id, "")
            oriented_refs = refs(oriented_edge)
            if not oriented_refs:
                continue
            edge_curve_id = oriented_refs[-1]
            edge_curve = entities.get(edge_curve_id, "")
            edge_refs = refs(edge_curve) if edge_curve.startswith("EDGE_CURVE(") else []
            if len(edge_refs) >= 3:
                for vertex_id in edge_refs[:2]:
                    vertex = entities.get(vertex_id, "")
                    vertex_refs = refs(vertex) if vertex.startswith("VERTEX_POINT(") else []
                    if vertex_refs and points.get(vertex_refs[-1]) is not None:
                        bound_points.append(points[vertex_refs[-1]])
            circle = circle_data(edge_curve_id)
            if circle and circle["center_mm"] is not None:
                key = (round(circle["radius_mm"], 5), tuple(round(v, 5) for v in circle["center_mm"]))
                circles_for_bound[key] = circle
        return list(circles_for_bound.values()), bound_points

    mount_candidates: list[dict[str, Any]] = []
    for face_id, face in entities.items():
        if not face.startswith("ADVANCED_FACE("):
            continue
        face_references = refs(face)
        if not face_references:
            continue
        support_id = face_references[-1]
        if support_id not in planes:
            continue
        origin, normal = planes[support_id]
        if origin is None or normal is None:
            continue
        # Candidate supplier top face: native Y=0 with normal parallel to native Y.
        if abs(normal[1]) < 0.999 or abs(origin[1]) > 1e-5:
            continue
        outer_extents: dict[str, list[float]] | None = None
        unique_holes: dict[tuple[Any, ...], dict[str, Any]] = {}
        bound_ids = face_references[:-1]
        for bound_id in bound_ids:
            bound = entities.get(bound_id, "")
            circles_for_bound, bound_points = bound_geometry(bound_id)
            if bound.startswith("FACE_OUTER_BOUND(") and bound_points:
                columns = list(zip(*bound_points))
                outer_extents = {
                    axis: [round(min(column), 5), round(max(column), 5)]
                    for axis, column in zip("XYZ", columns)
                }
            elif bound.startswith("FACE_BOUND("):
                for circle in circles_for_bound:
                    center = circle["center_mm"]
                    key = (round(circle["radius_mm"], 5), tuple(round(v, 5) for v in center))
                    unique_holes[key] = circle
        if outer_extents and len(unique_holes) == 4:
            hole_records = [
                {"center_native_mm": rounded_point(item["center_mm"]), "boundary_radius_mm": round(item["radius_mm"], 5)}
                for item in unique_holes.values()
            ]
            mount_candidates.append({
                "advanced_face_entity": face_id,
                "plane_entity": support_id,
                "plane_origin_native_mm": rounded_point(origin),
                "normal_native": rounded_point(normal),
                "outer_boundary_extents_native_mm": outer_extents,
                "hole_boundaries": sorted(hole_records, key=lambda item: item["center_native_mm"]),
            })

    if len(mount_candidates) != 1:
        raise ValueError(f"Expected exactly one Y=0 four-hole mounting face; found {len(mount_candidates)}")
    mount = mount_candidates[0]
    centers = [item["center_native_mm"] for item in mount["hole_boundaries"]]
    xs = sorted({round(item[0], 5) for item in centers})
    zs = sorted({round(item[2], 5) for item in centers})
    if xs != [-16.0, 16.0] or zs != [-18.0, 18.0] or any(abs(item[1]) > 1e-5 for item in centers):
        raise ValueError(f"Unexpected four-hole center pattern: {centers}")
    if any(abs(item["boundary_radius_mm"] - 2.0) > 1e-4 for item in mount["hole_boundaries"]):
        raise ValueError("Unexpected mounting-face circular boundary radii")

    products = re.findall(r"PRODUCT\('([^']*)','([^']*)'", text)
    product_id = products[0][0] if products else "unknown"
    return {
        "schema_version": 1,
        "status": "FAMILY_STEP_TOPOLOGY_EXTRACTED_NOT_KERNEL_VALIDATED",
        "source": {
            "file_name": file_name,
            "file_bytes": file_bytes,
            "sha256": sha256,
            "product_definition": product_id,
            "is_complete_order_code": False,
            "is_variant_specific": False,
            "units": "mm (STEP SI_UNIT .MILLI. .METRE.)",
            "source_file_committed_to_repository": False,
        },
        "entity_counts": {
            "entities": len(entities),
            "topological_vertices": len(vertices),
            "advanced_faces": sum(1 for value in entities.values() if value.startswith("ADVANCED_FACE(")),
            "planes": len(planes),
            "cylindrical_surfaces": len(cylinders),
            "circles": sum(1 for value in entities.values() if value.startswith("CIRCLE(")),
            "manifold_solid_brep": sum(1 for value in entities.values() if value.startswith("MANIFOLD_SOLID_BREP(")),
        },
        "native_step_frame": {
            "bounding_box_mm": bbox,
            "bounding_dimensions_mm": bbox_lengths,
            "axis_interpretation": {"X": "block transverse width, 44 mm", "Y": "block height direction; mounting plane at Y=0", "Z": "block longitudinal/rail axis, 75 mm"},
        },
        "catalog_cross_check": {
            "catalog_A_width_mm": 44.0,
            "step_X_width_mm": bbox_lengths["X"],
            "catalog_B_plus_05_axial_mm": 75.0,
            "step_Z_length_mm": bbox_lengths["Z"],
            "catalog_H_mm": 30.0,
            "step_body_Y_extent_mm": bbox_lengths["Y"],
            "H_datum_reconciliation": "Not resolved from the block-only family STEP; do not equate the raw Y body extent with catalogue H without the catalogue datum/rail reference.",
        },
        "mounting_face": {
            **mount,
            "outer_boundary_dimensions_native_mm": {
                "X": round(mount["outer_boundary_extents_native_mm"]["X"][1] - mount["outer_boundary_extents_native_mm"]["X"][0], 5),
                "Z": round(mount["outer_boundary_extents_native_mm"]["Z"][1] - mount["outer_boundary_extents_native_mm"]["Z"][0], 5),
            },
            "hole_pitch_native_mm": {"X": round(xs[1] - xs[0], 5), "Z": round(zs[1] - zs[0], 5)},
            "catalog_thread_designation": "S2 M5 (catalogue); STEP face boundaries are circular, no helical thread surface is asserted.",
        },
        "robot_coordinate_mapping_proposal": {
            "native_X_to_robot": "+Y",
            "native_Y_to_robot": "-X",
            "native_Z_to_robot": "+Z",
            "transform_equation": "(X_robot,Y_robot,Z_robot)=(-Y_native,X_native,Z_native)",
            "mount_face_normal_robot": "-X",
            "mount_face_plane_robot": "YZ",
            "current_yoke_plane_robot": "XY (normal Z)",
            "relative_plane_angle_deg": 90.0,
            "direct_face_to_yoke_contact_verified": False,
            "adapter_architecture_required": "Per-block angled/L interface concept; geometry and clearances still to be designed.",
        },
        "validation_gates": {
            "generic_family_geometry_parsed": True,
            "BRep_kernel_validity_check": False,
            "exact_order_code_selected": False,
            "exact_variant_CAD_obtained": False,
            "mounting_thread_engagement_verified": False,
            "adapter_geometry_created": False,
            "adapter_structural_capacity_verified": False,
            "vehicle_lift_authorized": False,
        },
        "limitations": [
            "Entity and face-boundary parsing is not an OpenCascade/FreeCAD B-Rep validity check.",
            "The STEP product is the generic family placeholder 1622-8XX-2X, not a configured material number.",
            "No helical thread, fastener engagement length, material, preload, load rating, or mounting torque is inferred.",
            "No yoke, rail support, adapter, safety lock, or anti-fall mechanism is designed or authorized by this report.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    data = args.step.read_bytes()
    report = parse_step_text(
        data.decode("ascii", errors="replace"),
        file_name=args.step.name,
        file_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "product": report["source"]["product_definition"],
        "bbox_mm": report["native_step_frame"]["bounding_dimensions_mm"],
        "mount_face": report["mounting_face"]["advanced_face_entity"],
        "hole_centers": [item["center_native_mm"] for item in report["mounting_face"]["hole_boundaries"]],
        "pitch_mm": report["mounting_face"]["hole_pitch_native_mm"],
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
