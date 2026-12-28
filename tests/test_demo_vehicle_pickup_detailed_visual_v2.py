# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

pytest.importorskip("vtk", reason="requires optional VTK visualization profile")
pytest.importorskip("mujoco", reason="requires MuJoCo simulation profile")

from simulation.experiments.scenes.audit_vehicle_glb_mujoco_axis_bridge_v2 import run_axis_bridge
from simulation.experiments.scenes.export_vehicle_body_material_groups_v1 import run_export as run_material_groups
from simulation.experiments.visualization.animate_demo_vehicle_pickup_v1 import (
    ROOT,
    SOURCE_SCENE,
    run_animation,
)

BLENDER = Path("/snap/bin/blender")
SOURCE_BLEND = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend"
EXPORT_SCRIPT = ROOT / "cad/vehicle/tools/export_vehicle_body_visual_without_wheels_v1.py"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_detailed_body_visual_flows_blender_glb_mujoco_and_pickup_animation(tmp_path):
    if not BLENDER.is_file():
        pytest.skip("Blender 5.2+ is required for the detailed vehicle body export")

    source_scene_hash = _sha256(SOURCE_SCENE)
    source_blend_hash = _sha256(SOURCE_BLEND)
    body_glb = tmp_path / "elantra_body_only_visual_v1.glb"
    export_report_path = tmp_path / "body_visual_export_report.json"
    export = subprocess.run(
        [
            str(BLENDER), "--background", "--factory-startup",
            "--python", str(EXPORT_SCRIPT), "--",
            "--root", str(ROOT),
            "--source", str(SOURCE_BLEND),
            "--output", str(body_glb),
            "--report", str(export_report_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    assert export.returncode == 0, export.stdout + "\n" + export.stderr
    export_report = json.loads(export_report_path.read_text(encoding="utf-8"))
    assert export_report["all_checks_passed"]
    assert export_report["mesh_object_count"] == 27
    assert export_report["triangle_count_from_polygon_fan_triangulation"] == 2330
    assert export_report["unique_material_count"] == 6
    assert export_report["included_mesh_counts_by_collection"] == {
        "01_BODY_SHELL": 4,
        "02_GLAZING": 8,
        "04_EXTERIOR_TRIM_AND_LIGHTS": 15,
    }
    assert export_report["excluded_mesh_counts_by_collection"]["03_WHEELS_AND_TYRES"] == 52
    assert _sha256(SOURCE_BLEND) == source_blend_hash
    assert body_glb.is_file()

    bridge_dir = tmp_path / "body_visual_mujoco_bridge"
    bridge = run_axis_bridge(
        bridge_dir,
        source_glb=body_glb,
        expected_dimensions_m=(4.6761403, 2.05, 1.09753),
        width=480,
        height=270,
    )
    assert bridge["all_checks_passed"]
    assert bridge["gltf_import"]["actor_count"] == 27
    assert bridge["gltf_import"]["triangle_count"] == 2330
    assert bridge["mujoco"]["visual_geom_collision_disabled"]
    assert (bridge_dir / "elantra_coordinate_aligned_z_up_v2.stl").is_file()
    assert (bridge_dir / "elantra_coordinate_aligned_mujoco_v2.xml").is_file()
    assert (bridge_dir / "elantra_coordinate_aligned_mujoco_v2.png").is_file()
    body_stl = bridge_dir / "elantra_coordinate_aligned_z_up_v2.stl"
    body_stl_hash = _sha256(body_stl)

    material_dir = tmp_path / "body_material_groups"
    material_summary = run_material_groups(
        body_glb,
        material_dir,
        expected_dimensions_m=(4.6761403, 2.05, 1.09753),
        width=480,
        height=270,
    )
    assert material_summary["all_checks_passed"]
    assert material_summary["gltf_import"]["actor_count"] == 27
    assert len(material_summary["appearance_groups"]) == 6
    assert material_summary["mujoco"]["compiled_mesh_count"] == 6
    assert material_summary["mujoco"]["collision_disabled"]
    manifest_path = material_dir / "vehicle_body_visual_material_manifest_v1.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text())
    assert manifest["all_assets_visual_only"] is True
    assert manifest["all_assets_collision_disabled"] is True
    assert len(manifest["assets"]) == 6
    assert len({tuple(round(value, 3) for value in item["rgba"]) for item in manifest["assets"]}) == 6

    animation_dir = tmp_path / "detailed_pickup_animation"
    summary = run_animation(
        animation_dir,
        sample_period_s=0.25,
        frame_count=4,
        width=480,
        height=270,
        body_visual_manifest=manifest_path,
    )
    assert summary["all_checks_passed"]
    assert all(summary["checks"].values())
    assert summary["vehicle_visual"]["mode"] == "DETAILED_ALIGNED_BODY_MULTI_APPEARANCE_VISUAL_WITH_EXISTING_COLLISION_PROXIES"
    assert summary["vehicle_visual"]["body_visual_collision_enabled"] is False
    assert summary["vehicle_visual"]["body_visual_manifest_sha256_before"] == _sha256(manifest_path)
    assert summary["vehicle_visual"]["body_visual_manifest_sha256_after"] == _sha256(manifest_path)
    assert summary["vehicle_visual"]["body_visual_asset_count"] == 6
    assert len(summary["vehicle_visual"]["body_visual_appearances"]) == 6
    assert summary["vehicle_visual"]["collision_proxy_count"] == 6
    assert len(summary["vehicle_visual"]["collision_proxy_geometries_preserved"]) == 6
    assert all(
        masks == {"contype": 1, "conaffinity": 1}
        for masks in summary["vehicle_visual"]["collision_proxy_masks"].values()
    )
    assert summary["wheel_animation"]["hinge_count"] == 4
    assert summary["clearance_screen"]["parked_vehicle_count"] == 13
    assert summary["contact_screen"]["maximum_forbidden_contacts_in_one_state"] == 0
    assert summary["path"]["sample_count"] > 100
    assert len(list((animation_dir / "frames").rglob("*.png"))) == 8
    assert all((animation_dir / name).is_file() for name in summary["render"]["gifs"].values())
    assert _sha256(body_stl) == body_stl_hash
    assert _sha256(SOURCE_SCENE) == source_scene_hash

    stored = json.loads((animation_dir / "demo_vehicle_pickup_summary_v1.json").read_text())
    assert stored["all_checks_passed"]
    assert stored["vehicle_visual"]["collision_proxy_count"] == 6
    assert stored["vehicle_visual"]["body_visual_asset_count"] == 6
