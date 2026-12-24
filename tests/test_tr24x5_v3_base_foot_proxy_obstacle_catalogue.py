import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.py"
SOURCE = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1"
OUT_JSON = OUT_DIR / "tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.csv"


def module():
    spec = importlib.util.spec_from_file_location("v3_proxy_obstacle_catalogue", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(result)
    return result


def test_catalogue_covers_all_manifest_frame_and_foot_proxy_envelopes():
    result = module().build()
    manifest = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert result["record_count"] == 9
    assert result["frame_member_proxy_count"] == len(manifest["geometry"]["base_frame_proxy_members"]) == 7
    assert result["base_foot_envelope_proxy_count"] == len(manifest["geometry"]["base_foot_envelope_proxies"]) == 2
    expected_ids = {x["member_id"] for x in manifest["geometry"]["base_frame_proxy_members"] + manifest["geometry"]["base_foot_envelope_proxies"]}
    assert {x["id"] for x in result["records"]} == expected_ids


def test_catalogue_bounds_are_exact_centre_plus_minus_half_dimensions():
    result = module().build()
    for item in result["records"]:
        centre = item["centre_portal_xyz_mm"]
        dimensions = item["envelope_dimensions_xyz_mm"]
        assert item["bounds_min_xyz_mm"] == [centre[i] - dimensions[i] / 2 for i in range(3)]
        assert item["bounds_max_xyz_mm"] == [centre[i] + dimensions[i] / 2 for i in range(3)]


def test_proxy_catalogue_never_claims_physical_clearance_authority():
    result = module().build()
    assert result["status"] == "REFERENCE_ONLY_NOT_FOR_CLEARANCE_PASS"
    assert all(x["geometry_authority"] == "SCHEMATIC_PROXY_ONLY" for x in result["records"])
    assert all(x["physical_geometry_confirmed"] is False for x in result["records"])
    assert all(x["eligible_for_clearance_pass"] is False for x in result["records"])


def test_csv_has_nine_rows_and_lf_line_endings():
    module().build()
    payload = OUT_CSV.read_bytes()
    assert b"\r\n" not in payload
    with OUT_CSV.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 9
    assert {row["geometry_authority"] for row in rows} == {"SCHEMATIC_PROXY_ONLY"}


def test_manifest_drift_is_fail_closed():
    builder = module()
    bad = {"geometry": {"base_frame_proxy_members": [], "base_foot_envelope_proxies": []}}
    original = builder.json.loads
    try:
        builder.json.loads = lambda *_args, **_kwargs: bad
        try:
            builder.build()
        except ValueError as exc:
            assert "inventory drift" in str(exc)
        else:
            raise AssertionError("Expected manifest inventory drift to fail closed")
    finally:
        builder.json.loads = original
