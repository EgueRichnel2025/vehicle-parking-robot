# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALIGNMENT_REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_coordinate_alignment_v2.json"
GEOMETRY_REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_geometry_coordinate_aligned_v2.json"
DERIVED_BLEND = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend"
SOURCE_BLEND = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_technical_views_v1.blend"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_coordinate_aligned_blend_is_derived_and_keeps_original_source_unchanged():
    alignment = json.loads(ALIGNMENT_REPORT.read_text(encoding="utf-8"))
    geometry = json.loads(GEOMETRY_REPORT.read_text(encoding="utf-8"))
    assert alignment["source_blend_unchanged"]
    assert geometry["source_blend_unchanged"]
    assert DERIVED_BLEND.is_file()
    assert sha256(DERIVED_BLEND) == alignment["output_blend_sha256"]
    assert alignment["post_alignment_geometry_audit_passed"]
    assert geometry["all_checks_passed"]
    assert len(alignment["renders"]) == 5
    for record in alignment["renders"].values():
        render = ROOT / record["path"]
        assert render.is_file()
        assert sha256(render) == record["sha256"]
        assert record["width_px"] == 1280
        assert record["height_px"] == 800
    assert not alignment["limitations"] == []
