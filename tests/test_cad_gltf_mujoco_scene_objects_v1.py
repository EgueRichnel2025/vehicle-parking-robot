# SPDX-License-Identifier: Apache-2.0
import hashlib
from pathlib import Path

import pytest

pytest.importorskip("vtk", reason="requires optional VTK visualization profile")
pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")

from simulation.experiments.scenes.audit_cad_gltf_mujoco_scene_objects_v1 import (
    ROOT,
    compile_scene_object_geoms,
)


@pytest.mark.parametrize(
    ("relative_source", "expected_actor_count", "expected_compiled_count", "expected_catalog_only_count"),
    [
        ("cad/exports/robot/parking_robot_compact_v2_retracted_standard_pilot.gltf", 48, 48, 0),
        ("cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb", 79, 79, 0),
        ("cad/exports/vehicle/vehicle_underbody_components_v1_1.gltf", 152, 152, 0),
        ("cad/exports/vehicle/vehicle_underbody_clearance_scene_v0.gltf", 141, 138, 3),
    ],
)
def test_scene_objects_compile_as_distinct_visual_only_mujoco_geoms(
    relative_source, expected_actor_count, expected_compiled_count, expected_catalog_only_count, tmp_path
):
    source = ROOT / relative_source
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    result = compile_scene_object_geoms(source, root=ROOT, scratch_dir=tmp_path)
    after = hashlib.sha256(source.read_bytes()).hexdigest()

    assert result["source_unchanged"]
    assert before == after == result["source_sha256_before"] == result["source_sha256_after"]
    assert result["actor_count"] == expected_actor_count
    assert result["compiled_actor_count"] == expected_compiled_count
    assert result["catalog_only_actor_count"] == expected_catalog_only_count
    assert result["compiled_mesh_count"] == expected_compiled_count
    assert result["compiled_geom_count"] == expected_compiled_count
    assert result["compiled_fixed_body_count"] == expected_compiled_count
    assert result["all_non_surface_actors_explicitly_cataloged"]
    assert result["mujoco_coordinate_frame"] == "project: +X forward, +Y left, +Z up"
    assert result["source_frame_policy"]["gltf_to_project_matrix_column_major"]
    assert result["all_scene_paths_preserved"]
    assert result["all_source_node_paths_preserved"]
    assert result["all_object_names_unique"]
    assert result["all_meshes_nonempty"]
    assert result["all_compiled_world_bounds_match_vtk_within_0_1mm"]
    assert result["maximum_world_bounds_delta_m"] <= 1e-4
    assert result["all_geometries_visual_only"]

    records = result["object_records"]
    assert len({item["geom_name"] for item in records}) == expected_compiled_count
    assert len({item["mesh_name"] for item in records}) == expected_compiled_count
    assert len({item["body_name"] for item in records}) == expected_compiled_count
    assert all(item["compiled_vertex_count"] > 0 for item in records)
    assert all(item["compiled_collision_disabled"] for item in records)
    assert all(item["source_node_index"] >= 0 for item in records)
    assert all(item["source_mesh_index"] is not None for item in records)
    assert all(item["compiled_world_bounds_max_abs_delta_m"] <= 1e-4 for item in records)


def test_scene_object_mjcf_uses_surface_inertia_only_for_mesh_compilation():
    source = ROOT / "cad/exports/vehicle/vehicle_underbody_components_v1_1.gltf"
    result = compile_scene_object_geoms(source, root=ROOT)
    limitations = " ".join(result["limitations"])
    assert "inertia=\"shell\"" in limitations
    assert "not a physical mass/inertia model" in limitations
    assert result["all_geometries_visual_only"]
    assert all(item["compile_status"] == "CATALOG_ONLY_NON_TRIANGLE_PRIMITIVE" for item in result["catalog_only_records"])


def test_vehicle_scene_is_reoriented_into_project_forward_left_up_axes():
    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    result = compile_scene_object_geoms(source, root=ROOT)
    bounds = [item["bounds_project_frame_m"] for item in result["object_records"]]
    combined = [
        min(item[0] for item in bounds), max(item[1] for item in bounds),
        min(item[2] for item in bounds), max(item[3] for item in bounds),
        min(item[4] for item in bounds), max(item[5] for item in bounds),
    ]
    assert combined[1] - combined[0] == pytest.approx(4.67614, abs=2e-5)  # longitudinal X
    assert combined[3] - combined[2] == pytest.approx(2.05, abs=2e-5)    # lateral Y
    assert combined[5] - combined[4] == pytest.approx(1.41478, abs=2e-5) # vertical Z
    front_left = next(item for item in result["object_records"] if item["parent_node_name"] == "Front_Left_Hub")
    front_right = next(item for item in result["object_records"] if item["parent_node_name"] == "Front_Right_Hub")
    assert (front_left["bounds_project_frame_m"][2] + front_left["bounds_project_frame_m"][3]) > 0.0
    assert (front_right["bounds_project_frame_m"][2] + front_right["bounds_project_frame_m"][3]) < 0.0


def test_line_only_glTF_primitives_are_catalogued_without_invented_thickness():
    source = ROOT / "cad/exports/vehicle/vehicle_underbody_clearance_scene_v0.gltf"
    result = compile_scene_object_geoms(source, root=ROOT)
    assert result["catalog_only_actor_count"] == 3
    assert result["catalog_only_primitive_modes"] == [1]
    assert all(item["source_primitive_modes"] == [1] for item in result["catalog_only_records"])
    assert all(item["polygon_count"] == 0 for item in result["catalog_only_records"])
    assert all(item["line_count"] > 0 for item in result["catalog_only_records"])


def test_every_current_glTF_asset_compiles_surface_objects_and_catalogs_lines(tmp_path):
    from simulation.experiments.scenes.audit_cad_gltf_mujoco_scene_object_inventory_v1 import (
        audit_scene_object_inventory,
    )

    result = audit_scene_object_inventory(ROOT, tmp_path)
    assert result["asset_count"] == 24
    assert result["successful_asset_count"] == 24
    assert result["failed_asset_count"] == 0
    assert result["total_scene_actor_count"] == 2354
    assert result["total_compiled_geom_count"] == 2351
    assert result["total_catalog_only_non_triangle_actor_count"] == 3
    assert result["source_hashes_unchanged"]
    assert result["all_scene_paths_preserved"]
    assert result["all_source_node_paths_preserved"]
    assert result["all_object_names_unique"]
    assert result["all_compiled_world_bounds_match_vtk_within_0_1mm"]
    assert result["all_geometries_visual_only"]
    assert result["all_assets_compiled_or_explicitly_catalogued"]
    assert result["maximum_world_bounds_delta_m"] < 1e-6
    assert result["failures"] == []
    for record in result["assets"]:
        assert record["source_unchanged"]
        assert record["compiled_mesh_count"] == record["compiled_geom_count"]
        assert record["actor_count"] == record["compiled_actor_count"] + record["catalog_only_actor_count"]


def test_scene_object_audit_writes_rgb_preview_and_json_report(tmp_path):
    from PIL import Image
    from simulation.experiments.scenes.audit_cad_gltf_mujoco_scene_objects_v1 import (
        audit_scene_objects,
    )

    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    result = audit_scene_objects(source, root=ROOT, output_dir=tmp_path)
    image_path = Path(result["render_path"])
    report_path = Path(result["report_path"])
    assert result["rgb_render_written"]
    assert image_path.is_file() and report_path.is_file()
    with Image.open(image_path) as image:
        assert image.size == (1280, 800)
        assert image.mode == "RGB"
        assert image.getbbox() is not None
    assert result["render"]["sha256"]
