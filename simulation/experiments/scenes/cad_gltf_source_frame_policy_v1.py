#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Resolve source-unit/frame provenance before converting CAD glTF assets to MuJoCo.

The project contains two distinct populations:
- legacy VTK exports that preserve project XYZ-up millimetre coordinates and
  therefore are not compliant with glTF 2.0's metre/Y-up convention;
- standardized glTF assets whose vertices are already expressed in metres and
  whose frame is already right-handed, +Y up, +Z forward.

Unknown assets deliberately fail closed rather than inheriting a guessed scale.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
from typing import Any

# glTF column-major matrix: x_gltf=y_project/1000, y_gltf=z_project/1000,
# z_gltf=x_project/1000. This is the matrix already used by the non-destructive
# standard-frame pilot converter.
PROJECT_MM_Z_UP_TO_GLTF_M_Y_UP_MATRIX = [
    0.0, 0.0, 0.001, 0.0,
    0.001, 0.0, 0.0, 0.0,
    0.0, 0.001, 0.0, 0.0,
    0.0, 0.0, 0.0, 1.0,
]

# Explicit compatibility allowlist for historical VTK exports authored in the
# project's millimetre, +Z-up frame. A new VTK export must either be converted
# non-destructively to standard glTF or be reviewed and added here deliberately.
LEGACY_PROJECT_MM_ASSET_PATHS = frozenset({
    "cad/exports/robot/mechanisms/arm-pivots/arm_pivot_crossroller_v1.gltf",
    "cad/exports/robot/mechanisms/arm-pivots/arm_pivot_support_frame_v2.gltf",
    "cad/exports/robot/mechanisms/double-nut/double_nut_arm_linkage_v2.gltf",
    "cad/exports/robot/mechanisms/double-nut/double_nut_deployment_transmission_v1.gltf",
    "cad/exports/robot/mechanisms/double-nut/double_nut_deployment_transmission_v2.gltf",
    "cad/exports/robot/mechanisms/double-nut/double_nut_deployment_transmission_v3.gltf",
    "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_deployed_v1.gltf",
    "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_exploded_v1.gltf",
    "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_raised_v1.gltf",
    "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_transmission_inspection_v1.gltf",
    "cad/exports/robot/parking_robot_axle_unit_v0.gltf",
    "cad/exports/robot/parking_robot_compact_v2_deployed.gltf",
    "cad/exports/robot/parking_robot_compact_v2_retracted.gltf",
    "cad/exports/robot/parking_robot_retracted_v1.gltf",
    "cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf",
    "cad/exports/vehicle/vehicle_exhaust_conservative_union_v1.gltf",
    "cad/exports/vehicle/vehicle_exhaust_with_rear_cat_v1.gltf",
    "cad/exports/vehicle/vehicle_exhaust_without_rear_cat_v1.gltf",
    "cad/exports/vehicle/vehicle_underbody_clearance_scene_v0.gltf",
    "cad/exports/vehicle/vehicle_underbody_components_v1.gltf",
    "cad/exports/vehicle/vehicle_underbody_components_v1_1.gltf",
})

STANDARD_PILOT_PATH = "cad/exports/robot/parking_robot_compact_v2_retracted_standard_pilot.gltf"
STANDARD_PILOT_TARGET = "glTF 2.0 convention: Y up, Z forward, metres"
BLENDER_PROJECT_FRAME_GLBS = frozenset({
    "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb",
    "cad/exports/vehicle/elantra_se_2025_body_only_visual_v1.glb",
})
BLENDER_GLTF_GENERATOR_PREFIX = "Khronos glTF Blender I/O"

# The two Blender vehicle GLBs are already in metres and +Y-up, but retain
# project +X-forward. Rotate only: x_glTF=-z_source, y_glTF=y_source,
# z_glTF=x_source. Units remain metres.
BLENDER_PROJECT_X_FORWARD_TO_GLTF_MATRIX = [
    0.0, 0.0, 1.0, 0.0,
    0.0, 1.0, 0.0, 0.0,
    -1.0, 0.0, 0.0, 0.0,
    0.0, 0.0, 0.0, 1.0,
]


class SourceFramePolicyError(ValueError):
    """Raised when an asset has no explicit, reviewed unit/frame policy."""


def read_gltf_document(path: Path) -> dict[str, Any]:
    """Read the JSON document from .gltf or the first JSON chunk of .glb."""
    if path.suffix.lower() == ".gltf":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SourceFramePolicyError(f"Cannot parse glTF JSON {path}: {exc}") from exc
    elif path.suffix.lower() == ".glb":
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise SourceFramePolicyError(f"Cannot read GLB {path}: {exc}") from exc
        if len(raw) < 20:
            raise SourceFramePolicyError(f"GLB header/chunk is truncated: {path}")
        magic, version, declared_length = struct.unpack_from("<4sII", raw, 0)
        if magic != b"glTF" or version != 2 or declared_length != len(raw):
            raise SourceFramePolicyError(f"Unsupported or malformed GLB header: {path}")
        chunk_length, chunk_type = struct.unpack_from("<I4s", raw, 12)
        if chunk_type != b"JSON" or chunk_length > len(raw) - 20:
            raise SourceFramePolicyError(f"GLB first chunk is not a valid JSON chunk: {path}")
        try:
            data = json.loads(raw[20:20 + chunk_length].decode("utf-8").rstrip("\x00 \t\r\n"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SourceFramePolicyError(f"Cannot parse GLB JSON chunk {path}: {exc}") from exc
    else:
        raise SourceFramePolicyError(f"Unsupported asset suffix: {path.suffix}")
    asset = data.get("asset") if isinstance(data, dict) else None
    if not isinstance(asset, dict) or asset.get("version") != "2.0":
        raise SourceFramePolicyError(f"Asset is not a valid glTF 2.0 document: {path}")
    return data


def _standard_pilot_root_conversion_is_valid(document: dict[str, Any]) -> bool:
    nodes = document.get("nodes")
    scenes = document.get("scenes")
    if not isinstance(nodes, list) or not isinstance(scenes, list) or len(scenes) != 1:
        return False
    matching = [
        index for index, node in enumerate(nodes)
        if isinstance(node, dict) and node.get("name") == "ProjectFrame_to_glTF_StandardFrame"
    ]
    if len(matching) != 1:
        return False
    wrapper_index = matching[0]
    wrapper = nodes[wrapper_index]
    roots = scenes[0].get("nodes") if isinstance(scenes[0], dict) else None
    return (
        wrapper.get("matrix") == PROJECT_MM_Z_UP_TO_GLTF_M_Y_UP_MATRIX
        and isinstance(wrapper.get("children"), list)
        and bool(wrapper["children"])
        and roots == [wrapper_index]
    )


def resolve_source_frame_policy(path: Path, root: Path) -> dict[str, Any]:
    """Return an evidence-backed policy; unknown files are rejected, never guessed."""
    try:
        relative = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise SourceFramePolicyError(f"Asset must be inside repository root: {path}") from exc

    document = read_gltf_document(path)
    asset = document.get("asset", {})
    generator = asset.get("generator")
    extras = asset.get("extras", {})
    coordinate_conversion = extras.get("coordinate_conversion") if isinstance(extras, dict) else None

    if relative in LEGACY_PROJECT_MM_ASSET_PATHS:
        if path.suffix.lower() != ".gltf" or generator != "VTK" or coordinate_conversion:
            raise SourceFramePolicyError(
                f"Legacy allowlist metadata mismatch for {relative}: generator={generator!r}, "
                f"coordinate_conversion={bool(coordinate_conversion)}"
            )
        return {
            "policy_id": "LEGACY_PROJECT_XYZ_UP_MM_TO_GLTF_METRES_Y_UP",
            "source_units": "millimetres",
            "source_coordinate_frame": "right-handed project frame: +X longitudinal, +Y lateral, +Z up",
            "target_units": "metres",
            "target_coordinate_frame": "glTF 2.0: right-handed, -X right, +Y up, +Z forward",
            "policy_authority": "explicit legacy asset allowlist + CAD export provenance; source file remains unchanged",
            "world_transform_matrix_column_major": list(PROJECT_MM_Z_UP_TO_GLTF_M_Y_UP_MATRIX),
            "mujoco_mesh_scale": [1.0, 1.0, 1.0],
            "source_frame_conversion_applied": True,
        }

    if relative == STANDARD_PILOT_PATH:
        expected_matrix = PROJECT_MM_Z_UP_TO_GLTF_M_Y_UP_MATRIX
        if (
            path.suffix.lower() != ".gltf"
            or generator != "VTK"
            or not isinstance(coordinate_conversion, dict)
            or coordinate_conversion.get("target") != STANDARD_PILOT_TARGET
            or coordinate_conversion.get("scale") != 0.001
            or coordinate_conversion.get("matrix_column_major") != expected_matrix
            or coordinate_conversion.get("source_mesh_buffers_preserved") is not True
            or not _standard_pilot_root_conversion_is_valid(document)
        ):
            raise SourceFramePolicyError(f"Standard-frame pilot metadata is absent or inconsistent: {relative}")
        return {
            "policy_id": "GLTF_STANDARD_METRES_Y_UP_Z_FORWARD_PILOT_METADATA",
            "source_units": "metres",
            "source_coordinate_frame": "glTF 2.0: right-handed, -X right, +Y up, +Z forward",
            "target_units": "metres",
            "target_coordinate_frame": "glTF 2.0: right-handed, -X right, +Y up, +Z forward",
            "policy_authority": "asset.extras.coordinate_conversion produced by convert_project_gltf_to_standard.py",
            "world_transform_matrix_column_major": None,
            "mujoco_mesh_scale": [1.0, 1.0, 1.0],
            "source_frame_conversion_applied": False,
        }

    if relative in BLENDER_PROJECT_FRAME_GLBS:
        if (
            path.suffix.lower() != ".glb"
            or not isinstance(generator, str)
            or not generator.startswith(BLENDER_GLTF_GENERATOR_PREFIX)
            or coordinate_conversion
        ):
            raise SourceFramePolicyError(f"Blender vehicle GLB provenance mismatch for {relative}")
        return {
            "policy_id": "BLENDER_GLTF_METRES_PROJECT_X_FORWARD_TO_GLTF_STANDARD",
            "source_units": "metres",
            "source_coordinate_frame": "Blender export_yup frame: +X forward, +Y up, +Z right; project-aligned visual vehicle proxy",
            "target_units": "metres",
            "target_coordinate_frame": "glTF 2.0 canonical asset frame: right-handed, -X right, +Y up, +Z forward",
            "policy_authority": "vehicle coordinate-alignment v2 source; Blender GLTF export_yup=True; glTF 2.0 metre units",
            "world_transform_matrix_column_major": list(BLENDER_PROJECT_X_FORWARD_TO_GLTF_MATRIX),
            "mujoco_mesh_scale": [1.0, 1.0, 1.0],
            "source_frame_conversion_applied": True,
        }

    raise SourceFramePolicyError(
        f"No reviewed unit/frame policy for {relative} (suffix={path.suffix}, "
        f"generator={generator!r}, coordinate_conversion={bool(coordinate_conversion)}). "
        "Add an evidence-backed policy; do not infer units from bounding-box magnitude."
    )
