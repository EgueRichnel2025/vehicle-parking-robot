# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/vehicle_technical_views_v1.json"
SOURCE = ROOT / "cad/vehicle/blender/elantra_se_2025_body_reference_v1.blend"
EXPECTED_COLLECTION_COUNTS = {
    "BODY_SHELL": 4,
    "GLAZING": 8,
    "WHEELS": 52,
    "TRIM": 31,
    "STUDIO": 4,
    "CAMERAS": 6,
}
EXPECTED_VIEWS = {"top", "front", "rear", "left_side", "isometric"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_report():
    assert REPORT.is_file(), "run the Blender technical-view builder before this test"
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_vehicle_technical_view_manifest_and_source_are_consistent():
    report = _load_report()
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["source_blend_sha256_before"] == report["source_blend_sha256_after"]
    assert report["source_blend_sha256_after"] == sha256(SOURCE)
    assert report["source_object_count"] == 100
    assert report["collection_layers"]

    counts = {
        key: item["object_count"]
        for key, item in report["collection_layers"].items()
    }
    assert counts == EXPECTED_COLLECTION_COUNTS
    assert sum(item["source_object_count"] for item in report["collection_layers"].values()) == 100
    assert len(report["technical_cameras"]) == 5
    assert set(report["technical_cameras"]) == EXPECTED_VIEWS
    assert (ROOT / report["derived_blend"]).is_file()


def test_vehicle_technical_render_set_contains_five_nonblank_orthographic_images():
    report = _load_report()
    assert set(report["renders"]) == EXPECTED_VIEWS
    for view_name, record in report["renders"].items():
        image_path = ROOT / record["path"]
        assert image_path.is_file(), view_name
        assert sha256(image_path) == record["sha256"]
        with Image.open(image_path) as image:
            assert image.size == (1280, 800), view_name
            assert image.mode in {"RGB", "RGBA"}, view_name
            statistics = ImageStat.Stat(image.convert("RGB"))
            assert max(statistics.stddev) > 10.0, f"{view_name} render appears blank"
            assert len(image.getcolors(maxcolors=1_000_000) or []) > 100, view_name
