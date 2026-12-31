#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and check the SKF 62/22 packaging-envelope candidate."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
from typing import Any
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"
INPUT_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json"
OUT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1_validation.json"
RAIL_PREFIX = "MECANUM_OUTPUT_SHAFT_62_22_HOUSING_RAIL_CANDIDATE_V1 |"
BEARING_PREFIX = "SKF_62_22_DIMENSIONAL_ENVELOPE_V1 |"
STRICT_EPS_MM3 = 1e-4
SEGMENTS = 128


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def topology(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    boundary = sum(edge.is_boundary for edge in bm.edges)
    signed = (bm.calc_volume(signed=True) if bm.faces else 0.0)
    signed *= obj.matrix_world.to_3x3().determinant() * 1e9
    result = {
        "vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
        "connected_components": components, "nonmanifold_edges": nonmanifold,
        "boundary_edges": boundary, "signed_world_volume_mm3": signed,
        "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0,
    }
    bm.free()
    return result


def create_y_cylinder(name: str, radius_mm: float, depth_mm: float,
                      center_mm: tuple[float, float, float]) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=SEGMENTS, radius=radius_mm * 0.001, depth=depth_mm * 0.001,
        location=tuple(value * 0.001 for value in center_mm),
        rotation=(math.pi / 2.0, 0.0, 0.0),
    )
    obj = bpy.context.object
    obj.name = name
    return obj


def apply_boolean(target: bpy.types.Object, operand: bpy.types.Object,
                  operation: str, solver: str = "MANIFOLD") -> None:
    modifier = target.modifiers.new(name=f"INDEPENDENT_HOUSING_{operation}", type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = solver
    modifier.object = operand
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(operand, do_unlink=True)
    bpy.context.view_layer.update()


def intersection(a: bpy.types.Object, b: bpy.types.Object) -> dict[str, Any]:
    probe = a.copy()
    probe.data = a.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    modifier = probe.modifiers.new(name="INDEPENDENT_EXACT_INTERSECTION", type="BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "EXACT"
    modifier.object = b
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = topology(probe)
        volume = abs(float(stats["signed_world_volume_mm3"]))
        return {
            "volume_mm3": volume,
            "classification": "NO_POSITIVE_VOLUME_INTERSECTION" if volume <= STRICT_EPS_MM3 else "POSITIVE_VOLUME_INTERSECTION",
            "threshold_mm3": STRICT_EPS_MM3,
            "intersection_topology": stats,
        }
    except Exception as exc:
        return {"volume_mm3": None, "classification": "BOOLEAN_ERROR",
                "error": f"{type(exc).__name__}: {exc}"}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)
        bpy.context.view_layer.update()


def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    scene_hash = sha256(SCENE)
    source_hash = sha256(INPUT_SCENE)
    if scene_hash != report["candidate_scene"]["sha256"]:
        raise RuntimeError("Candidate scene SHA-256 differs from builder report")
    if source_hash != report["source_files"]["input_scene_sha256_before"]:
        raise RuntimeError("Upstream paired-support scene has changed")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    rail_results = []
    for record in report["rail_geometry"]:
        rail = bpy.data.objects.get(record["candidate_rail"])
        if rail is None or rail.type != "MESH":
            raise RuntimeError(f"Missing housing rail: {record['candidate_rail']}")
        stats = topology(rail)
        if not stats["closed_manifold"] or stats["connected_components"] != 1 or stats["signed_world_volume_mm3"] <= 0:
            raise RuntimeError(f"Reopened rail failed manifold check: {rail.name}: {stats}")
        rail_results.append({"rail": rail.name, "topology": stats})

    bearing_topology_results = []
    interface_results = []
    for record in report["bearing_envelopes"]:
        name = record["bearing_envelope"]
        bearing = bpy.data.objects.get(name)
        suffix = "00" if record["shaft_code"] in ("8", "18") else "03"
        rail_record = next(
            r for r in report["rail_geometry"]
            if r["platform"] == record["platform"] and r["rail_suffix"] == suffix
        )
        rail = bpy.data.objects.get(rail_record["candidate_rail"])
        if bearing is None or rail is None:
            raise RuntimeError(f"Missing bearing/rail pair: {name}")
        stats = topology(bearing)
        if not stats["closed_manifold"] or stats["connected_components"] != 1 or stats["signed_world_volume_mm3"] <= 0:
            raise RuntimeError(f"Reopened bearing envelope topology failed: {name}: {stats}")
        check = intersection(bearing, rail)
        if check["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION":
            raise RuntimeError(f"Bearing envelope intersects housing rail: {name}: {check}")
        bearing_topology_results.append({"bearing": name, "topology": stats})
        interface_results.append({"bearing": name, "rail": rail.name, **check})

    # Rebuild the full OD64/ID44 sleeve probes from report coordinates and
    # independently repeat every neighbouring gearbox/hub/carrier intersection.
    sleeve_results = []
    for record in report["housing_geometry"]:
        platform, code = record["platform"], record["shaft_code"]
        pair = [x for x in report["bearing_envelopes"]
                if x["platform"] == platform and x["shaft_code"] == code]
        if len(pair) != 2:
            raise RuntimeError(f"Expected paired bearing envelopes for {platform}/{code}")
        center_y = float(record["sleeve_center_y_mm"])
        cx, cz = float(record["center_x_mm"]), float(record["center_z_mm"])
        sleeve = create_y_cylinder(f"TEMP_VALIDATION_OD64_{platform}_{code}", 32.0, 40.0, (cx, center_y, cz))
        center_bore = create_y_cylinder(f"TEMP_VALIDATION_D44_{platform}_{code}", 22.0, 42.0, (cx, center_y, cz))
        apply_boolean(sleeve, center_bore, "DIFFERENCE")
        for bearing_record in pair:
            seat = create_y_cylinder(
                f"TEMP_VALIDATION_D50P1_{platform}_{code}_{bearing_record['side']}",
                50.1 / 2.0, 14.2, tuple(bearing_record["center_mm"]),
            )
            apply_boolean(sleeve, seat, "DIFFERENCE")
        sleeve_stats = topology(sleeve)
        if not sleeve_stats["closed_manifold"] or sleeve_stats["connected_components"] != 1:
            raise RuntimeError(f"Reconstructed sleeve probe topology failed: {platform}/{code}: {sleeve_stats}")
        expected_neighbors = next(
            x for x in report["adjacent_mesh_clearance"]["sleeve_probes"]
            if x["platform"] == platform and x["shaft_code"] == code
        )["adjacent_mesh_checks"]
        checks = []
        for neighbor_name in expected_neighbors:
            neighbor = bpy.data.objects.get(neighbor_name)
            if neighbor is None:
                raise RuntimeError(f"Missing adjacent object: {neighbor_name}")
            check = intersection(sleeve, neighbor)
            if check["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION":
                raise RuntimeError(f"Reconstructed sleeve intersects {neighbor_name}: {check}")
            checks.append({"neighbor": neighbor_name, **check})
        sleeve_results.append({"platform": platform, "shaft_code": code,
                               "topology": sleeve_stats, "adjacent_checks": checks})
        bpy.data.objects.remove(sleeve, do_unlink=True)
        bpy.context.view_layer.update()

    shaft_results = []
    for record in report["shaft_clearance"]["records"]:
        shaft = bpy.data.objects.get(record["shaft"])
        rail = bpy.data.objects.get(record["candidate_rail"])
        if shaft is None or rail is None:
            raise RuntimeError(f"Missing shaft/rail pair: {record['shaft']}")
        check = intersection(shaft, rail)
        if check["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION":
            raise RuntimeError(f"Output shaft penetrates housing rail: {record['shaft']}: {check}")
        shaft_results.append({"shaft": shaft.name, "rail": rail.name, **check})

    source_after = sha256(INPUT_SCENE)
    if source_after != source_hash:
        raise RuntimeError("Input paired-support scene changed during independent validation")
    result = {
        "audit": "compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1_independent_reopen_validation",
        "status": "INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_ONLY_BEARING_FIT_AND_RETENTION_OPEN",
        "candidate_scene": str(SCENE.relative_to(ROOT)), "candidate_scene_sha256": scene_hash,
        "upstream_input_scene_sha256": source_hash, "upstream_input_unchanged": source_hash == source_after,
        "reopened_rails": {"count": len(rail_results), "all_closed_single_component_manifold": True,
                           "records": rail_results},
        "bearing_envelopes": {"count": len(bearing_topology_results), "all_closed_single_component_manifold": True,
                              "records": bearing_topology_results},
        "bearing_to_housing_clearance": {"count": len(interface_results), "strict_boolean_threshold_mm3": STRICT_EPS_MM3,
                                         "all_clear": True, "max_intersection_mm3": max(x["volume_mm3"] for x in interface_results),
                                         "records": interface_results},
        "reconstructed_full_sleeves": {"count": len(sleeve_results), "adjacent_mesh_checks": sum(len(x["adjacent_checks"]) for x in sleeve_results),
                                        "all_clear": True, "records": sleeve_results},
        "shaft_clearance": {"count": len(shaft_results), "all_clear": True, "records": shaft_results},
        "decision": {"bearing_selected": False, "shaft_fit_validated": False, "housing_fit_validated": False,
                     "outer_race_axial_retention_defined": False, "inner_race_axial_retention_defined": False,
                     "structural_release": False, "manufacturing_release": False, "loaded_operation": False},
    }
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "rails": len(rail_results),
                      "bearing_envelopes": len(bearing_topology_results), "seat_interfaces": len(interface_results),
                      "sleeve_probes": len(sleeve_results), "adjacent_checks": sum(len(x["adjacent_checks"]) for x in sleeve_results),
                      "shafts": len(shaft_results), "source_unchanged": result["upstream_input_unchanged"],
                      "scene_sha256": scene_hash, "report": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
