import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_relief_position_tolerance_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"


def load():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_sensitivity_report_is_tied_to_unchanged_source_scene():
    data = load()
    assert data["study"] == "compact_v2_mecanum_relief_position_tolerance_v1"
    assert data["status"] == "RELATIVE_POSITION_SENSITIVITY_SCREEN_GEOMETRY_ONLY"
    assert data["source_scene_sha256"] == sha256(SCENE)
    assert data["method"]["source_scene_modified"] is False
    assert data["method"]["cad_variant_created"] is False


def test_report_contains_all_five_position_probes_and_three_radii():
    data = load()
    assert len(data["results"]) == 15
    assert data["method"]["radii_mm"] == [0.35, 0.4, 0.401]
    assert data["method"]["sample_pitch_mm"] == 0.1
    cases = {(row["case"], row["radial_mm"], row["tangential_mm"]) for row in data["method"]["offset_cases"]}
    assert cases == {
        ("NOMINAL", 0.0, 0.0),
        ("RADIAL_PLUS_005", 0.05, 0.0),
        ("RADIAL_MINUS_005", -0.05, 0.0),
        ("TANGENTIAL_PLUS_005", 0.0, 0.05),
        ("TANGENTIAL_MINUS_005", 0.0, -0.05),
    }
    assert all(row["sites_total"] == 144 for row in data["results"])


def test_nominal_baseline_passes_all_144_sites_for_each_radius():
    data = load()
    rows = [row for row in data["results"] if row["case"] == "NOMINAL"]
    assert [(row["radius_mm"], row["sites_passed"]) for row in rows] == [
        (0.35, 144), (0.4, 144), (0.401, 144),
    ]
    assert all(row["ring_samples_missing"] == 0 for row in rows)


def test_shifted_envelope_site_pass_counts_match_the_recorded_screen():
    data = load()
    expected = {
        "RADIAL_PLUS_005": [0, 88, 0],
        "RADIAL_MINUS_005": [0, 144, 0],
        "TANGENTIAL_PLUS_005": [0, 128, 0],
        "TANGENTIAL_MINUS_005": [0, 120, 0],
    }
    for case, counts in expected.items():
        rows = [row for row in data["results"] if row["case"] == case]
        assert [row["sites_passed"] for row in rows] == counts
        assert all(row["sites_total"] == 144 for row in rows)


def test_offset_probes_and_clearance_metrics_are_not_misrepresented_as_tolerances():
    data = load()
    method = data["method"]
    assert method["offsets_are_manufacturing_tolerances"] is False
    assert method["plate_or_key_geometry_physically_translated"] is False
    assert method["first_order_clearance_metrics_recomputed_for_offset"] is False
    assert "nominal key/site centres" in method["first_order_clearance_metrics_scope"]
    assert any("do not translate the CAD key" in item for item in data["interpretation"])
    assert any("not recomputed for the shifted envelope" in item for item in data["interpretation"])


def test_no_design_release_or_loaded_operation_is_authorized():
    auth = load()["authorizations"]
    assert auth["manufacturing_tolerance_stack_validated"] is False
    assert auth["root_fillet_radius_selected_for_release"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
