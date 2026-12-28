# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
BLENDER = Path("/snap/bin/blender")
SCRIPT = ROOT / "cad/vehicle/audits/audit_elantra_2024_candidate_geometry_v2.py"
SOURCE_SHA256 = "d796eecc5797320f84ad4f85e1a710335a6b1eddffa8a3d8ed613d35dd3325e6"


def test_fresh_blender_geometry_audit_reproduces_mesh_centre_metrics(tmp_path):
    if not BLENDER.is_file():
        pytest.skip("Blender 5.2+ is required for the source GLB geometry audit")
    output = tmp_path / "elantra_candidate_geometry_audit.json"
    result = subprocess.run(
        [
            str(BLENDER), "--background", "--factory-startup",
            "--python", str(SCRIPT), "--", "--root", str(ROOT),
            "--output", str(output),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr
    report = json.loads(output.read_text(encoding="utf-8"))

    assert report["source"]["sha256_before"] == SOURCE_SHA256
    assert report["source"]["sha256_after"] == SOURCE_SHA256
    assert report["source"]["unchanged"]
    assert report["mesh_inventory"]["mesh_object_count"] == 133
    assert report["mesh_inventory"]["triangle_count_from_polygon_fan_triangulation"] == 318299
    assert report["mesh_inventory"]["unique_material_count"] == 23
    assert len(report["wheel_centres"]) == 4
    assert report["all_checks_passed"]

    metrics = report["measurements"]
    assert metrics["overall_length_m"] == pytest.approx(4.728946, abs=1e-5)
    assert metrics["body_width_excluding_five_mirror_candidate_meshes_m"] == pytest.approx(1.785822, abs=1e-5)
    assert metrics["wheelbase_m_from_mean_of_axle_wheel_centres"] == pytest.approx(2.696102, abs=1e-5)
    assert metrics["wheel_track_axle_high_x_m"] == pytest.approx(1.5306906, abs=1e-5)
    assert metrics["wheel_track_axle_low_x_m"] == pytest.approx(1.5306906, abs=1e-5)
    assert metrics["tire_outer_diameter_mean_m"] == pytest.approx(0.627779, abs=1e-5)
    assert metrics["tire_section_width_mean_m_from_minimum_bbox_extent"] == pytest.approx(0.225898, abs=1e-5)

    method = report["measurement_method_crosscheck"]
    assert method["previous_reported_mesh_bounding_box_centre_track_m"] == pytest.approx(1.5306909)
    assert method["mean_y_spacing_between_object_origins_m"] == pytest.approx(1.4868869, abs=1e-5)
    assert method["object_origin_spacing_minus_mesh_bbox_centre_spacing_mm"] == pytest.approx(-43.8038, abs=0.01)
    assert "OBJECT_ORIGINS_ARE_NOT_USED_AS_TIRE_CENTRES" in method["decision"]
