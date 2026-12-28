# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_coordinate_aligned_glb_v2.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_coordinate_aligned_vehicle_glb_export_is_read_only_and_complete_for_visual_exchange():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    glb = ROOT / report["output_glb"]
    source = ROOT / report["source_blend"]
    assert report["source_blend_unchanged"]
    assert source.is_file()
    assert glb.is_file()
    assert sha256(source) == report["source_blend_sha256_after"]
    assert sha256(glb) == report["output_glb_sha256"]
    assert report["selected_mesh_object_count"] == 79
    assert sum(report["collection_mesh_object_counts"].values()) == 79
    assert report["export"]["format"] == "GLB"
    assert report["export"]["axis_conversion"] == "Blender Z-up to glTF +Y-up via official exporter"
    assert not report["limitations"] == []
