# SPDX-License-Identifier: Apache-2.0
import json
import struct

import pytest

from simulation.experiments.scenes.cad_gltf_source_frame_policy_v1 import (
    BLENDER_PROJECT_FRAME_GLBS,
    BLENDER_PROJECT_X_FORWARD_TO_GLTF_MATRIX,
    LEGACY_PROJECT_MM_ASSET_PATHS,
    PROJECT_MM_Z_UP_TO_GLTF_M_Y_UP_MATRIX,
    SourceFramePolicyError,
    read_gltf_document,
    resolve_source_frame_policy,
)

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]


def test_every_current_export_has_an_explicit_reviewed_policy():
    exports = ROOT / "cad/exports"
    assets = sorted([*exports.rglob("*.gltf"), *exports.rglob("*.glb")])
    assert len(assets) >= 24
    policies = [resolve_source_frame_policy(path, ROOT) for path in assets]
    assert len(policies) == len(assets)
    assert all(item["source_units"] in {"millimetres", "metres"} and item["target_units"] == "metres" for item in policies)
    assert sum(item["policy_id"] == "LEGACY_PROJECT_XYZ_UP_MM_TO_GLTF_METRES_Y_UP" for item in policies) == len(LEGACY_PROJECT_MM_ASSET_PATHS)
    assert sum(item["policy_id"] == "BLENDER_GLTF_METRES_PROJECT_X_FORWARD_TO_GLTF_STANDARD" for item in policies) == len(BLENDER_PROJECT_FRAME_GLBS)
    assert all(item["source_frame_conversion_applied"] for item in policies if item["policy_id"] != "GLTF_STANDARD_METRES_Y_UP_Z_FORWARD_PILOT_METADATA")


def test_legacy_vtk_export_gets_explicit_mm_and_axis_conversion():
    path = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted.gltf"
    policy = resolve_source_frame_policy(path, ROOT)
    assert policy["policy_id"] == "LEGACY_PROJECT_XYZ_UP_MM_TO_GLTF_METRES_Y_UP"
    assert policy["source_units"] == "millimetres"
    assert policy["mujoco_mesh_scale"] == [1.0, 1.0, 1.0]
    assert policy["world_transform_matrix_column_major"] == PROJECT_MM_Z_UP_TO_GLTF_M_Y_UP_MATRIX
    assert policy["source_frame_conversion_applied"] is True


def test_standard_frame_pilot_uses_metadata_and_is_not_scaled_twice():
    path = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted_standard_pilot.gltf"
    policy = resolve_source_frame_policy(path, ROOT)
    assert policy["policy_id"] == "GLTF_STANDARD_METRES_Y_UP_Z_FORWARD_PILOT_METADATA"
    assert policy["source_units"] == "metres"
    assert policy["world_transform_matrix_column_major"] is None
    assert policy["mujoco_mesh_scale"] == [1.0, 1.0, 1.0]
    assert policy["source_frame_conversion_applied"] is False


def test_blender_glb_uses_glTF_standard_metre_scale():
    path = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    policy = resolve_source_frame_policy(path, ROOT)
    assert policy["policy_id"] == "BLENDER_GLTF_METRES_PROJECT_X_FORWARD_TO_GLTF_STANDARD"
    assert policy["source_units"] == "metres"
    assert policy["world_transform_matrix_column_major"] == BLENDER_PROJECT_X_FORWARD_TO_GLTF_MATRIX
    assert policy["mujoco_mesh_scale"] == [1.0, 1.0, 1.0]
    assert policy["source_frame_conversion_applied"] is True


def test_unknown_vtk_export_fails_closed_instead_of_guessing_mm(tmp_path):
    path = tmp_path / "new_asset.gltf"
    path.write_text(json.dumps({"asset": {"version": "2.0", "generator": "VTK"}}))
    with pytest.raises(SourceFramePolicyError, match="do not infer units"):
        resolve_source_frame_policy(path, tmp_path)


def test_glb_json_chunk_is_read_without_touching_binary_buffer(tmp_path):
    document = {"asset": {"version": "2.0", "generator": "fixture"}, "buffers": [{"uri": "external.bin"}]}
    payload = json.dumps(document, separators=(",", ":")).encode("utf-8")
    payload += b" " * ((4 - len(payload) % 4) % 4)
    total_length = 12 + 8 + len(payload)
    path = tmp_path / "fixture.glb"
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, total_length) + struct.pack("<I4s", len(payload), b"JSON") + payload)
    assert read_gltf_document(path) == document


def test_legacy_project_export_and_standard_pilot_have_identical_glTF_frame_bounds():
    pytest.importorskip("vtk", reason="requires optional VTK visualization profile")
    from simulation.experiments.scenes.audit_cad_gltf_mujoco_bridge_v1 import import_gltf_scene

    legacy = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted.gltf"
    pilot = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted_standard_pilot.gltf"
    legacy_policy = resolve_source_frame_policy(legacy, ROOT)
    pilot_policy = resolve_source_frame_policy(pilot, ROOT)
    _, legacy_info = import_gltf_scene(
        legacy, world_transform_matrix_column_major=legacy_policy["world_transform_matrix_column_major"]
    )
    _, pilot_info = import_gltf_scene(
        pilot, world_transform_matrix_column_major=pilot_policy["world_transform_matrix_column_major"]
    )
    assert legacy_info["scene_bounds_after_policy_transform"] == pytest.approx(
        pilot_info["scene_bounds_after_policy_transform"], abs=1e-6
    )


def test_blender_vehicle_glb_is_normalized_to_glTF_positive_z_forward():
    pytest.importorskip("vtk", reason="requires optional VTK visualization profile")
    from simulation.experiments.scenes.audit_cad_gltf_mujoco_bridge_v1 import import_gltf_scene

    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    policy = resolve_source_frame_policy(source, ROOT)
    _, info = import_gltf_scene(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    bounds = info["scene_bounds_after_policy_transform"]
    dimensions = info["scene_dimensions_after_policy_transform"]
    assert dimensions == pytest.approx([2.05, 1.41478, 4.67614], abs=2e-5)
    assert bounds[3] == pytest.approx(1.41478, abs=2e-5)  # +Y is up
    assert bounds[5] == pytest.approx(2.33807, abs=2e-5)  # +Z is vehicle forward


def test_standard_pilot_rejects_inconsistent_root_transform(tmp_path):
    source = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted_standard_pilot.gltf"
    document = read_gltf_document(source)
    root_index = document["scenes"][0]["nodes"][0]
    document["nodes"][root_index]["matrix"][0] = 1.0
    destination = tmp_path / "cad/exports/robot/parking_robot_compact_v2_retracted_standard_pilot.gltf"
    destination.parent.mkdir(parents=True)
    destination.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(SourceFramePolicyError, match="metadata is absent or inconsistent"):
        resolve_source_frame_policy(destination, tmp_path)


def test_unlisted_blender_glb_fails_closed_without_reviewed_axis_policy(tmp_path):
    document = {"asset": {"version": "2.0", "generator": "Khronos glTF Blender I/O v5"}}
    payload = json.dumps(document, separators=(",", ":")).encode("utf-8")
    payload += b" " * ((4 - len(payload) % 4) % 4)
    total_length = 12 + 8 + len(payload)
    path = tmp_path / "unreviewed.glb"
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, total_length) + struct.pack("<I4s", len(payload), b"JSON") + payload)
    with pytest.raises(SourceFramePolicyError, match="do not infer units"):
        resolve_source_frame_policy(path, tmp_path)
