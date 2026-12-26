import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSEMBLY = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
REPORTS = ROOT / "cad/reports/robot"
COMPARISON = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_cad_variant_comparison_v1.json"
COMPARISON_CSV = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_cad_variant_comparison_v1.csv"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-yaw-stop-cad-variants-v1.md"

VARIANTS = {
    "4x2-baseline": {
        "width": 4.0, "thickness": 2.0, "offset": 6.25,
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json",
    },
    "6x3": {
        "width": 6.0, "thickness": 3.0, "offset": 7.25,
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1_validation.json",
    },
    "8x4": {
        "width": 8.0, "thickness": 4.0, "offset": 8.25,
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_8x4_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1_validation.json",
    },
}


def load_pair(tag):
    item = VARIANTS[tag]
    return json.loads(item["build"].read_text()), json.loads(item["validation"].read_text())


def test_all_candidate_scenes_match_their_provenance_and_validation_hashes():
    for tag, paths in VARIANTS.items():
        build, validation = load_pair(tag)
        digest = hashlib.sha256(paths["scene"].read_bytes()).hexdigest()
        assert digest == build["output_scene_sha256"]
        assert digest == validation["scene_sha256"]
        assert validation["all_checks_passed"] is True


def test_section_variants_use_expected_dimensions_and_gap_preserving_boss_offsets():
    for tag, paths in VARIANTS.items():
        build, _ = load_pair(tag)
        arch = build["stop_architecture"]
        assert arch["flag_width_mm"] == paths["width"]
        assert arch["flag_thickness_mm"] == paths["thickness"]
        offset = arch.get("stop_tangential_offset_mm", arch["module_positions"][0]["stop_tangential_offset_mm"])
        assert math.isclose(offset, paths["offset"])
        assert math.isclose(arch["nominal_tangential_end_clearance_mm"], 0.25)
        assert arch["modules"] == 8
        assert arch["total_fixed_stop_bosses"] == 16
        assert arch["integral_rotating_flags"] == 8


def test_each_variant_passes_mesh_motion_stop_contact_and_proxy_checks():
    for tag in ("6x3", "8x4"):
        _, validation = load_pair(tag)
        assert validation["status"] == "POSITIVE_YAW_STOPS_PASS_SAVED_SCENE_GEOMETRY_SCREEN_STUDY_ONLY"
        assert validation["all_checks_passed"] is True
        assert len(validation["mesh_quality"]) == 16
        assert all(q["closed_manifold"] and q["single_component"] and q["positive_volume"]
                   for q in validation["mesh_quality"].values())
        assert validation["stop_sweep"]["frame_count"] == 181
        assert validation["stop_sweep"]["stop_pad_pairs_screened"] == 2896
        assert validation["stop_sweep"]["exact_collision_count"] == 0
        assert validation["overtravel_verification"]["prohibited_overtravel_test_deg"] == 1.0
        assert len(validation["overtravel_verification"]["per_module"]) == 8
        assert all(row["matching_start_stop_blocks"] and row["matching_end_stop_blocks"]
                   for row in validation["overtravel_verification"]["per_module"])
        assert validation["dynamic_clearance"]["modified_part_drive_aabb_overlap_count"] == 0
        assert validation["dynamic_clearance"]["modified_part_underbody_aabb_overlap_count"] == 0


def test_variant_build_reports_record_independent_validation_without_mechanical_release():
    for tag in ("6x3", "8x4"):
        build, _ = load_pair(tag)
        auth = build["authorizations"]
        assert auth["variant_geometry_independently_validated"] is True
        assert auth["variant_selected"] is False
        assert auth["impact_load_capacity_verified"] is False
        assert auth["structural_design_approved"] is False
        assert auth["loaded_motion_authorized"] is False
        assert auth["vehicle_lifting_authorized"] is False
        assert auth["manufacturing_release_authorized"] is False


def test_static_comparison_reports_expected_section_sensitivity_and_geometry_evidence():
    report = json.loads(COMPARISON.read_text())
    assert report["status"] == "THREE_YAW_STOP_GEOMETRY_CANDIDATES_VALIDATED_STATIC_SENSITIVITY_COMPARED_NOT_SELECTED"
    assert report["all_checks_passed"] is True
    assert all(report["checks"].values())
    assert len(report["variants"]) == 3
    assert len(report["torque_sensitivity"]["results"]) == 18
    rows = report["torque_sensitivity"]["results"]
    at_10_nm = {row["variant"]: row for row in rows if row["torque_scenario_nm"] == 10.0}
    assert math.isclose(at_10_nm["4x2-baseline"]["nominal_root_bending_stress_mpa"], 1182.6923077, rel_tol=1e-8)
    assert math.isclose(at_10_nm["6x3"]["nominal_root_bending_stress_mpa"], 350.4273504, rel_tol=1e-8)
    assert math.isclose(at_10_nm["8x4"]["nominal_root_bending_stress_mpa"], 147.8365385, rel_tol=1e-8)
    assert math.isclose(at_10_nm["6x3"]["root_bending_stress_reduction_vs_4x2_percent"], 70.37037037, rel_tol=1e-8)
    assert math.isclose(at_10_nm["8x4"]["root_bending_stress_reduction_vs_4x2_percent"], 87.5, rel_tol=1e-8)
    assert report["authorizations"]["variant_selected"] is False
    assert report["authorizations"]["impact_load_capacity_verified"] is False


def test_csv_and_documentation_cover_the_complete_candidate_comparison():
    with COMPARISON_CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 18
    text = DOC.read_text(encoding="utf-8")
    for phrase in ("6×3 mm", "8×4 mm", "70,4 %", "87,5 %", "No candidate is selected", "impact energy"):
        assert phrase in text
