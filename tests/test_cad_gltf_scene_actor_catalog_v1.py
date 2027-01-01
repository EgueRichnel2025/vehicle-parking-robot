# SPDX-License-Identifier: Apache-2.0
import hashlib
from pathlib import Path

import pytest

pytest.importorskip("vtk", reason="requires optional VTK visualization profile")

from simulation.experiments.scenes.cad_gltf_source_frame_policy_v1 import resolve_source_frame_policy
from simulation.experiments.scenes.cad_gltf_scene_actor_catalog_v1 import (
    _actor_hierarchy_map,
    import_scene_actor_catalog,
)

ROOT = Path(__file__).resolve().parents[1]


def test_vehicle_glb_scene_actor_catalog_preserves_semantic_object_names():
    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    policy = resolve_source_frame_policy(source, ROOT)
    actors, summary = import_scene_actor_catalog(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    assert summary["actor_count"] == summary["mapped_actor_count"] == 79
    assert summary["hierarchy_mapping_complete"]
    assert summary["all_actors_have_geometry"]
    assert len({item.scene_node_path for item in actors}) == 79
    by_parent = {item.parent_node_name: item for item in actors}
    assert "Front_Left_15in_Alloy_Rim" in by_parent
    assert "Front_Left_Tyre_195_65_R15" in by_parent
    assert by_parent["Front_Left_Tyre_195_65_R15"].scene_node_path.startswith("/assembly/")


def test_legacy_robot_glTF_scene_actor_catalog_preserves_export_node_paths():
    source = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted.gltf"
    policy = resolve_source_frame_policy(source, ROOT)
    actors, summary = import_scene_actor_catalog(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    assert summary["actor_count"] == summary["mapped_actor_count"] == 48
    assert summary["hierarchy_mapping_complete"]
    assert all(item.parent_node_name.startswith("mesh") for item in actors)
    assert all(item.scene_node_name.startswith("mesh") for item in actors)


def test_existing_standard_pilot_is_not_reoriented_twice():
    legacy = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted.gltf"
    pilot = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted_standard_pilot.gltf"
    legacy_policy = resolve_source_frame_policy(legacy, ROOT)
    pilot_policy = resolve_source_frame_policy(pilot, ROOT)
    legacy_actors, _ = import_scene_actor_catalog(
        legacy, world_transform_matrix_column_major=legacy_policy["world_transform_matrix_column_major"]
    )
    pilot_actors, _ = import_scene_actor_catalog(
        pilot, world_transform_matrix_column_major=pilot_policy["world_transform_matrix_column_major"]
    )
    assert len(legacy_actors) == len(pilot_actors) == 48
    for legacy_item, pilot_item in zip(legacy_actors, pilot_actors, strict=True):
        assert legacy_item.parent_node_name == pilot_item.parent_node_name
        assert legacy_item.scene_node_name == pilot_item.scene_node_name
        assert legacy_item.bounds_normalized_frame == pytest.approx(
            pilot_item.bounds_normalized_frame, abs=1e-6
        )


def test_vehicle_glb_is_in_canonical_project_length_axes_after_policy_transform():
    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    policy = resolve_source_frame_policy(source, ROOT)
    actors, _ = import_scene_actor_catalog(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    bounds = [item.bounds_normalized_frame for item in actors]
    combined = [
        min(item[0] for item in bounds), max(item[1] for item in bounds),
        min(item[2] for item in bounds), max(item[3] for item in bounds),
        min(item[4] for item in bounds), max(item[5] for item in bounds),
    ]
    assert combined[1] - combined[0] == pytest.approx(2.05, abs=2e-5)
    assert combined[3] - combined[2] == pytest.approx(1.41478, abs=2e-5)
    assert combined[5] - combined[4] == pytest.approx(4.67614, abs=2e-5)


def test_scene_actor_catalog_does_not_modify_source_files():
    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    policy = resolve_source_frame_policy(source, ROOT)
    import_scene_actor_catalog(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    after = hashlib.sha256(source.read_bytes()).hexdigest()
    assert before == after


def test_scene_actor_manifest_records_display_appearance_and_transform():
    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    policy = resolve_source_frame_policy(source, ROOT)
    actors, _ = import_scene_actor_catalog(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    record = actors[0].to_manifest()
    assert record["actor_id"] == 0
    assert len(record["source_world_matrix"]) == 4
    assert len(record["vtk_rgba"]) == 4
    assert record["point_count"] > 0 and record["polygon_count"] > 0
    assert record["source_primitive_modes"] == [4]
    assert record["appearance_authority"] == "VTK_IMPORTED_DISPLAY_PROPERTY_ONLY_NOT_PBR_MATERIAL_PRESERVATION"


def test_scene_hierarchy_map_rejects_missing_flat_actor_ids():
    class IncompleteAssembly:
        def GetRootNode(self):
            return 0

        def GetChildNodes(self, root, traverse):
            return (1,)

        def GetAttributeOrDefault(self, node, name, default):
            return 0 if name == "flat_actor_id" else default

        def GetParent(self, node):
            return 0

        def GetNodeName(self, node):
            return f"node_{node}"

        def GetNodePath(self, node):
            return f"/node_{node}"

    with pytest.raises(ValueError, match="does not map every imported actor"):
        _actor_hierarchy_map(IncompleteAssembly(), 2)


def test_scene_hierarchy_map_rejects_duplicate_flat_actor_ids():
    class DuplicateAssembly:
        def GetRootNode(self):
            return 0

        def GetChildNodes(self, root, traverse):
            return (1, 2)

        def GetAttributeOrDefault(self, node, name, default):
            return 0 if name == "flat_actor_id" else default

        def GetParent(self, node):
            return 0

        def GetNodeName(self, node):
            return f"node_{node}"

        def GetNodePath(self, node):
            return f"/node_{node}"

    with pytest.raises(ValueError, match="Duplicate flat_actor_id"):
        _actor_hierarchy_map(DuplicateAssembly(), 1)


def test_glb_actor_names_resolve_back_to_original_unsanitized_source_nodes():
    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    policy = resolve_source_frame_policy(source, ROOT)
    actors, _ = import_scene_actor_catalog(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    source_nodes = {item.source_node_index: item for item in actors}
    door_nodes = [item for item in actors if "Door_Handle" in item.parent_node_name]
    assert len(door_nodes) == 4
    assert any(item.source_node_transform and item.source_mesh_index is not None for item in door_nodes)
    source_paths = {item.source_node_path for item in door_nodes}
    assert len(source_paths) == 4
    assert any(path.endswith("_-0.36") for path in source_paths)
    assert any(path.endswith("_0.53") for path in source_paths)
    assert any("Left_Door_Handle" in path for path in source_paths)
    assert any("Right_Door_Handle" in path for path in source_paths)
    assert all(item.source_primitive_count == 1 for item in source_nodes.values())
    assert all(item.source_materials[0]["material_index"] is not None for item in actors)


def test_all_current_exports_map_every_vtk_actor_to_one_glTF_source_node():
    exports = ROOT / "cad/exports"
    paths = sorted([*exports.rglob("*.gltf"), *exports.rglob("*.glb")])
    assert len(paths) == 24
    total_actors = 0
    for source in paths:
        policy = resolve_source_frame_policy(source, ROOT)
        actors, summary = import_scene_actor_catalog(
            source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
        )
        assert summary["actor_count"] == summary["mapped_actor_count"]
        assert summary["hierarchy_mapping_complete"]
        assert summary["source_mesh_actor_count"] == summary["actor_count"]
        assert len({item.source_node_index for item in actors}) == len(actors)
        assert len({item.source_node_path for item in actors}) == len(actors)
        assert all(item.source_primitive_count > 0 for item in actors)
        assert all(item.polydata.GetNumberOfCells() > 0 for item in actors)
        total_actors += len(actors)
    assert total_actors == 2354


def test_line_only_source_primitives_are_not_labelled_as_triangles_in_manifest():
    source = ROOT / "cad/exports/vehicle/vehicle_underbody_clearance_scene_v0.gltf"
    policy = resolve_source_frame_policy(source, ROOT)
    actors, _ = import_scene_actor_catalog(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    line_actors = [item.to_manifest() for item in actors if item.source_materials[0]["mode"] == 1]
    assert len(line_actors) == 3
    assert all(item["cell_count"] == 1 for item in line_actors)
    assert all(item["line_count"] == 1 and item["polygon_count"] == 0 for item in line_actors)
    assert all(item["source_primitive_modes"] == [1] for item in line_actors)
    assert all("triangle_count" not in item for item in line_actors)


def test_complete_scene_actor_catalog_manifest_preserves_all_source_objects(tmp_path):
    import json

    from simulation.experiments.scenes.audit_cad_gltf_scene_actor_catalog_v1 import (
        audit_scene_actor_catalog,
    )

    result = audit_scene_actor_catalog(ROOT, tmp_path)
    assert result["asset_count"] == 24
    assert result["successful_asset_count"] == 24
    assert result["failed_asset_count"] == 0
    assert result["total_actor_count"] == 2354
    assert result["total_primitive_count"] == 2354
    assert result["total_material_reference_count"] == 2354
    assert result["all_source_hashes_unchanged"]
    assert result["all_actor_paths_unique_per_source"]
    assert result["all_actor_meshes_nonempty"]
    assert result["all_hierarchy_mappings_complete"]
    assert result["all_assets_catalogued"]
    report_path = Path(result["report_path"])
    assert report_path.is_file()
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved["total_actor_count"] == 2354
    underbody = next(item for item in saved["assets"] if item["source"].endswith("vehicle_underbody_clearance_scene_v0.gltf"))
    line_actors = [actor for actor in underbody["actors"] if actor["source_primitive_modes"] == [1]]
    assert len(line_actors) == 3
    assert all(item["line_count"] > 0 and item["polygon_count"] == 0 for item in line_actors)
