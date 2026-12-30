#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export one current V3 Mecanum roller into an axis-aligned collision OBJ.

The OBJ is a derived geometry proxy for a MuJoCo contact screen. The source
Blend scene is opened read-only and is never saved or modified.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
OBJECT_NAME = "MECANUM_ROLLER | Front | front_left | 00"
OBJ = ROOT / "assets/meshes/mecanum/compact_v2_mecanum_roller_contact_v1.obj"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_contact_mesh_v1.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    if not SCENE.is_file():
        raise FileNotFoundError(SCENE)
    source_hash = sha256(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    obj = bpy.data.objects.get(OBJECT_NAME)
    if obj is None or obj.type != "MESH" or obj.parent is None:
        raise RuntimeError(f"Expected roller mesh is missing: {OBJECT_NAME}")

    hand_name = str(obj.get("roller_hand", "")).upper()
    if hand_name not in {"LEFT", "RIGHT"}:
        raise ValueError(f"Unsupported roller handedness: {hand_name}")
    hand = 1.0 if hand_name == "RIGHT" else -1.0
    skew_deg = float(obj.get("roller_angle_deg", 45.0))
    skew = math.radians(skew_deg)
    radial = Vector((1.0, 0.0, 0.0))
    axis = Vector((0.0, hand * math.sin(skew), math.cos(skew))).normalized()
    local_y = axis.cross(radial).normalized()

    mesh = obj.data
    parent_vertices = [obj.matrix_local @ vertex.co for vertex in mesh.vertices]
    centre = sum(parent_vertices, Vector()) / len(parent_vertices)
    body_vertices = []
    for point in parent_vertices:
        relative = point - centre
        # Blender scene coordinates are metres; do not scale them a second time.
        body_vertices.append((
            relative.dot(radial),
            relative.dot(local_y),
            relative.dot(axis),
        ))

    OBJ.parent.mkdir(parents=True, exist_ok=True)
    with OBJ.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write("# Derived Mecanum barrel roller collision mesh; metres; source scene is not modified.\n")
        stream.write(f"# source_object: {OBJECT_NAME}\n")
        for x, y, z in body_vertices:
            stream.write(f"v {x:.12g} {y:.12g} {z:.12g}\n")
        for polygon in mesh.polygons:
            indices = " ".join(str(index + 1) for index in polygon.vertices)
            stream.write(f"f {indices}\n")

    bounds = [
        (min(vertex[i] for vertex in parent_vertices) * 1000.0,
         max(vertex[i] for vertex in parent_vertices) * 1000.0)
        for i in range(3)
    ]
    report = {
        "artifact": "compact_v2_mecanum_roller_contact_mesh_v1",
        "status": "EXPORTED_DERIVED_GEOMETRY_PROXY_NOT_PHYSICAL",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "source_object": OBJECT_NAME,
        "source_object_topology_role": obj.get("topology_role"),
        "physical_component": bool(obj.get("physical_component", False)),
        "roller_hand": hand_name,
        "roller_skew_angle_deg": skew_deg,
        "roller_axis_length_mm": float(obj.get("roller_axis_length_mm", 0.0)),
        "barrel_radius_centre_mm": float(obj.get("barrel_radius_centre_mm", 0.0)),
        "barrel_radius_end_mm": float(obj.get("barrel_radius_end_mm", 0.0)),
        "source_mesh_vertices": len(mesh.vertices),
        "source_mesh_faces": len(mesh.polygons),
        "source_parent_frame_bounds_mm": bounds,
        "roller_centre_parent_frame_mm": [float(value) * 1000.0 for value in centre],
        "collision_mesh_local_axes": {
            "x": "radial outward",
            "y": "axis cross radial",
            "z": "roller axle direction",
        },
        "obj_path": str(OBJ.relative_to(ROOT)),
        "obj_sha256": sha256(OBJ),
        "source_scene_unchanged": sha256(SCENE) == source_hash,
        "manufacturing_release_authorized": False,
        "loaded_operation_authorized": False,
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
