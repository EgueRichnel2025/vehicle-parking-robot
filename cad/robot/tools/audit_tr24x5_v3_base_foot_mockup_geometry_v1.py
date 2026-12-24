#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Inventory native Blender geometry for the TR24x5 V3 A/B/C foot mockups.

This is a read-only presentation-scene audit. It does not infer physical
sections, connector thicknesses, access requirements, load paths or releases.

Run from the repository root:
    blender -b -t 2 --python cad/robot/tools/audit_tr24x5_v3_base_foot_mockup_geometry_v1.py
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
MOCKUP_DIR = ROOT / "cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1"
MOCKUP_MANIFEST = MOCKUP_DIR / "tr24x5_v3_base_foot_architecture_mockups_v1.json"
OUTPUT_DIR = ROOT / "simulation/results/tr24x5_v3_base_foot_mockup_geometry_audit_v1"
OUTPUT_JSON = OUTPUT_DIR / "tr24x5_v3_base_foot_mockup_geometry_audit_v1.json"
OUTPUT_CSV = OUTPUT_DIR / "tr24x5_v3_base_foot_mockup_geometry_audit_v1.csv"
EXPECTED_MARKERS = {
    "CONTINUOUS_UNDERFRAME_SHOE": 1,
    "THREE_LOCAL_SEATS_AND_NODE_CASSETTE": 3,
    "DEMOUNTABLE_CLAMPING_SHOE": 7,
}
INTERPRETATION = (
    "Read-only inventory of native Blender scenes. PASS means the mockup scenes "
    "match their non-physical metadata; it does not validate real access geometry, "
    "member sections, connections, loads, fabrication or foundations."
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mesh_bounds(obj: bpy.types.Object) -> tuple[list[float], list[float]] | None:
    if obj.type != "MESH":
        return None
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    if not points:
        return None
    minimum = [round(min(float(point[i]) for point in points), 6) for i in range(3)]
    maximum = [round(max(float(point[i]) for point in points), 6) for i in range(3)]
    return minimum, maximum


def scene_bounds(meshes: list[bpy.types.Object]) -> tuple[list[float] | None, list[float] | None]:
    bounds = [mesh_bounds(obj) for obj in meshes]
    valid = [item for item in bounds if item is not None]
    if not valid:
        return None, None
    minimum = [min(item[0][axis] for item in valid) for axis in range(3)]
    maximum = [max(item[1][axis] for item in valid) for axis in range(3)]
    return minimum, maximum


def object_inventory_row(architecture: dict[str, Any], obj: bpy.types.Object) -> dict[str, Any]:
    bounds = mesh_bounds(obj)
    is_mesh = obj.type == "MESH"
    return {
        "architecture_code": architecture["code"],
        "architecture_id": architecture["id"],
        "object_name": obj.name,
        "object_type": obj.type,
        "vertices": len(obj.data.vertices) if is_mesh else 0,
        "edges": len(obj.data.edges) if is_mesh else 0,
        "polygons": len(obj.data.polygons) if is_mesh else 0,
        "topology_role": obj.get("topology_role"),
        "physical_component": obj.get("physical_component"),
        "dimensioned_for_fabrication": obj.get("dimensioned_for_fabrication"),
        "structural_release": obj.get("structural_release"),
        "surface_thickness_mm": obj.get("surface_thickness_mm"),
        "graphical_edge_radius_mm": obj.get("line_radius_mm"),
        "graphical_edge_only": obj.get("line_radius_is_graphical_only"),
        "bounds_min_xyz_mm": json.dumps(bounds[0]) if bounds else "",
        "bounds_max_xyz_mm": json.dumps(bounds[1]) if bounds else "",
    }


def audit_architecture(architecture: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    blend_path = ROOT / architecture["files"]["blend"]
    if not blend_path.is_file():
        raise FileNotFoundError(f"Missing native mockup: {blend_path}")

    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    objects = list(bpy.data.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    markers = [
        obj for obj in objects
        if isinstance(obj.get("surface_thickness_mm"), (int, float))
        and abs(float(obj["surface_thickness_mm"])) <= 1e-9
    ]
    graphical_edges = [obj for obj in objects if obj.get("line_radius_is_graphical_only") is True]
    physical = [obj for obj in objects if obj.get("physical_component") is True]
    fabrication = [obj for obj in objects if obj.get("dimensioned_for_fabrication") is True]
    unclassified_meshes = [
        obj for obj in meshes
        if obj.get("physical_component") is not False
        or obj.get("dimensioned_for_fabrication") is not False
        or obj.get("structural_release") is not False
    ]
    type_counts = {
        kind: sum(obj.type == kind for obj in objects)
        for kind in sorted({obj.type for obj in objects})
    }
    bounds_min, bounds_max = scene_bounds(meshes)
    checks = {
        "manifest_object_count_matches": len(objects) == architecture["object_count"],
        "zero_thickness_marker_count_matches": len(markers) == EXPECTED_MARKERS[architecture["id"]],
        "no_physical_component_objects": not physical,
        "no_fabrication_dimensioned_objects": not fabrication,
        "all_meshes_explicitly_nonphysical": not unclassified_meshes,
        "graphical_edges_explicitly_tagged": bool(graphical_edges),
        "scene_nonphysical_status": scene.get("physical_component_geometry_present") is False,
        "scene_no_structural_release": scene.get("structural_release") is False,
    }
    summary = {
        "architecture_id": architecture["id"],
        "code": architecture["code"],
        "blend_path": architecture["files"]["blend"],
        "sha256": sha256_file(blend_path),
        "manifest_object_count": architecture["object_count"],
        "actual_object_count": len(objects),
        "object_type_counts": type_counts,
        "mesh_count": len(meshes),
        "zero_thickness_surface_count": len(markers),
        "graphical_edge_count": len(graphical_edges),
        "physical_component_count": len(physical),
        "fabrication_dimensioned_count": len(fabrication),
        "unclassified_or_authorized_mesh_count": len(unclassified_meshes),
        "bounds_min_xyz_mm": bounds_min,
        "bounds_max_xyz_mm": bounds_max,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
    }
    rows = [object_inventory_row(architecture, obj) for obj in objects]
    return summary, rows


def main() -> None:
    manifest = json.loads(MOCKUP_MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("status") != "SCHEMATIC_MOCKUP_ZERO_THICKNESS_CONNECTOR_MARKERS_NOT_FOR_FABRICATION":
        raise RuntimeError("Mockup manifest is not in the expected non-fabrication state")

    summaries: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    for architecture in manifest["architectures"]:
        if architecture["id"] not in EXPECTED_MARKERS:
            raise ValueError(f"Unexpected architecture: {architecture['id']}")
        summary, object_rows = audit_architecture(architecture)
        summaries.append(summary)
        rows.extend(object_rows)

    all_passed = len(summaries) == len(EXPECTED_MARKERS) and all(
        item["all_checks_passed"] for item in summaries
    )
    report = {
        "case": "tr24x5_v3_base_foot_mockup_geometry_audit_v1",
        "status": "PASS_MOCKUP_METADATA_AND_OBJECT_INVENTORY_ONLY" if all_passed else "FAIL_OR_INCOMPLETE_MOCKUP_AUDIT",
        "source_manifest": str(MOCKUP_MANIFEST.relative_to(ROOT)),
        "units": "mm",
        "interpretation": INTERPRETATION,
        "architectures": summaries,
        "all_checks_passed": all_passed,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"status": report["status"], "architectures": summaries,
                      "object_rows": len(rows), "json": str(OUTPUT_JSON),
                      "csv": str(OUTPUT_CSV)}, indent=2))


if __name__ == "__main__":
    main()
