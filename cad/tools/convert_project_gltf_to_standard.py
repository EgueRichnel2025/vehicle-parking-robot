#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Wrap a project VTK-exported glTF in the standard glTF metre/Y-up frame.

Project source convention:
  +X longitudinal, +Y lateral, +Z up; coordinates in millimetres.
Target glTF convention:
  +Y up, +Z forward; coordinates in metres.
Mapping (right-handed): x_gltf = y_project / 1000,
                        y_gltf = z_project / 1000,
                        z_gltf = x_project / 1000.

The conversion is applied once at a new scene-root parent node, preserving the
original mesh buffers and node-local geometry. Embedded camera optics are also
converted from millimetres to metres.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

SCALE = 0.001
# glTF matrices are serialized column-major. Each source basis axis maps to
# the corresponding target basis column; this is a proper (determinant +1)
# rotation combined with a uniform 1/1000 scale.
ROOT_MATRIX = [
    0.0, 0.0, SCALE, 0.0,
    SCALE, 0.0, 0.0, 0.0,
    0.0, SCALE, 0.0, 0.0,
    0.0, 0.0, 0.0, 1.0,
]


def convert(source: Path, destination: Path) -> None:
    source = source.resolve()
    destination = destination.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite existing output: {destination}")
    data = json.loads(source.read_text(encoding="utf-8"))
    if data.get("asset", {}).get("version") != "2.0":
        raise ValueError("Only glTF 2.0 inputs are supported")
    scenes = data.get("scenes", [])
    if len(scenes) != 1:
        raise ValueError(f"Expected exactly one scene; found {len(scenes)}")
    roots = scenes[0].get("nodes", [])
    if not roots:
        raise ValueError("The source scene has no root nodes")

    # Camera projection distances are not affected by the scene-node matrix,
    # so scale these projection parameters explicitly.
    camera_changes = []
    for index, camera in enumerate(data.get("cameras", [])):
        kind = camera.get("type")
        if kind == "orthographic":
            ortho = camera.get("orthographic", {})
            for key in ("xmag", "ymag", "znear", "zfar"):
                if key in ortho:
                    ortho[key] = float(ortho[key]) * SCALE
            camera_changes.append({"index": index, "type": kind, "scaled": ["xmag", "ymag", "znear", "zfar"]})
        elif kind == "perspective":
            persp = camera.get("perspective", {})
            for key in ("znear", "zfar"):
                if key in persp:
                    persp[key] = float(persp[key]) * SCALE
            camera_changes.append({"index": index, "type": kind, "scaled": ["znear", "zfar"]})
        else:
            raise ValueError(f"Unsupported camera type at index {index}: {kind}")

    nodes = data.setdefault("nodes", [])
    wrapper_index = len(nodes)
    nodes.append({
        "name": "ProjectFrame_to_glTF_StandardFrame",
        "matrix": ROOT_MATRIX,
        "children": roots,
        "extras": {
            "source_coordinate_system": {
                "longitudinal_axis": "+X",
                "lateral_axis": "+Y",
                "up_axis": "+Z",
                "length_unit": "millimetre",
            },
            "target_coordinate_system": {
                "forward_axis": "+Z",
                "up_axis": "+Y",
                "right_axis": "+X",
                "length_unit": "metre",
            },
            "mapping": "x_gltf=y_project/1000; y_gltf=z_project/1000; z_gltf=x_project/1000",
        },
    })
    scenes[0]["nodes"] = [wrapper_index]
    data.setdefault("asset", {}).setdefault("extras", {})["coordinate_conversion"] = {
        "source": "Project VTK convention: X longitudinal, Y lateral, Z up, millimetres",
        "target": "glTF 2.0 convention: Y up, Z forward, metres",
        "scale": SCALE,
        "matrix_column_major": ROOT_MATRIX,
        "camera_projection_parameters_converted": camera_changes,
        "source_mesh_buffers_preserved": True,
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    # Basic post-write structural invariants.
    check = json.loads(destination.read_text(encoding="utf-8"))
    assert check["scenes"][0]["nodes"] == [wrapper_index]
    assert check["nodes"][wrapper_index]["children"] == roots
    assert len(check.get("buffers", [])) == len(data.get("buffers", []))
    for buffer in check.get("buffers", []):
        uri = buffer.get("uri", "")
        if uri.startswith("data:"):
            import base64
            raw = base64.b64decode(uri.split(",", 1)[1], validate=True)
            if len(raw) != buffer.get("byteLength"):
                raise ValueError("Embedded buffer byteLength mismatch after conversion")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    convert(args.source, args.destination)
    print(f"CONVERTED {args.source} -> {args.destination}")

if __name__ == "__main__":
    main()
