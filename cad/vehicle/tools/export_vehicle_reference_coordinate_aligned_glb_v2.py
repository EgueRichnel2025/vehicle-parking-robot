#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export a mesh-only GLB exchange derivative from the aligned vehicle scene.

The Blender source .blend and all CAD masters are read-only. Only the four
vehicle visual collections are selected; cameras, studio props, and the rest
of the presentation scene are not included in the GLB.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend"
DEFAULT_OUTPUT = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
DEFAULT_REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_coordinate_aligned_glb_v2.json"
COLLECTIONS = ("01_BODY_SHELL", "02_GLAZING", "03_WHEELS_AND_TYRES", "04_EXTERIOR_TRIM_AND_LIGHTS")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-blend", type=Path, default=Path(bpy.data.filepath))
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args(argv)
    source_hash_before = sha256(args.source_blend)

    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    selected = []
    collection_counts = {}
    for collection_name in COLLECTIONS:
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            raise ValueError(f"missing required collection {collection_name}")
        meshes = [obj for obj in collection.objects if obj.type == "MESH"]
        collection_counts[collection_name] = len(meshes)
        for obj in meshes:
            obj.select_set(True)
            selected.append(obj)
    if not selected:
        raise RuntimeError("no vehicle mesh objects selected for GLB export")
    bpy.context.view_layer.objects.active = selected[0]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.export_scene.gltf(
        filepath=str(args.output),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_animations=False,
        export_skins=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_draco_mesh_compression_enable=False,
    )
    if "FINISHED" not in result or not args.output.is_file() or args.output.stat().st_size <= 0:
        raise RuntimeError(f"Blender GLB export failed: {result}")
    source_hash_after = sha256(args.source_blend)
    report = {
        "schema_version": 1,
        "status": "VISUAL_GLTF_BINARY_EXCHANGE_DERIVATIVE",
        "source_blend": str(args.source_blend.resolve().relative_to(ROOT.resolve())),
        "source_blend_sha256_before": source_hash_before,
        "source_blend_sha256_after": source_hash_after,
        "source_blend_unchanged": source_hash_before == source_hash_after,
        "output_glb": str(args.output.resolve().relative_to(ROOT.resolve())),
        "output_glb_sha256": sha256(args.output),
        "output_size_bytes": args.output.stat().st_size,
        "blender_version": bpy.app.version_string,
        "selected_mesh_object_count": len(selected),
        "selected_mesh_object_names": [obj.name for obj in selected],
        "collection_mesh_object_counts": collection_counts,
        "export": {
            "format": "GLB",
            "materials": "embedded export",
            "axis_conversion": "Blender Z-up to glTF +Y-up via official exporter",
            "cameras_and_lights": False,
            "animations": False,
            "source_objects_mutated": False,
        },
        "limitations": [
            "This is a visual interchange export of the simplified reference proxy, not OEM CAD.",
            "GLB export applies evaluated mesh modifiers and the glTF axis conversion; it does not preserve Blender collection organization as an assembly contract.",
            "No separate collision meshes, physical properties, contact, loads or mechanical fit are represented.",
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"result": sorted(result), "report": str(args.report),
                      "source_unchanged": report["source_blend_unchanged"],
                      "object_count": len(selected), "glb_bytes": report["output_size_bytes"]}, indent=2))
    if not report["source_blend_unchanged"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
