import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py"
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_geometry_input_template_v1.json"
REVIEW = ROOT / "simulation/results/tr24x5_v3_base_foot_access_review_v1/tr24x5_v3_base_foot_access_review_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1"
OUT_JSON = OUT_DIR / "tr24x5_v3_base_foot_access_geometry_audit_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_v3_base_foot_access_geometry_audit_v1.csv"


def module():
    spec = importlib.util.spec_from_file_location("v3_access_geometry_audit", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(result)
    return result


def valid_check():
    return {
        "criterion_id": "bolt_tool_access",
        "review_status": "NOT_ASSESSED",
        "access_region_type": "TOOL_AND_COUNTERHOLD_ENVELOPE",
        "access_region": {
            "id": "tool_swept_region",
            "geometry_authority": "MEASURED_ON_HARDWARE",
            "bounds_min_xyz_mm": [0, 0, 0],
            "bounds_max_xyz_mm": [10, 10, 10],
            "source_reference": "measurement/tool-sweep-001",
            "coordinate_frame": "V3_PORTAL_GLOBAL",
            "transform_to_v3_portal_global": None,
            "transform_reference": None,
            "transform_authority": None,
        },
        "obstruction_region": {
            "id": "frame_member",
            "geometry_authority": "RELEASED_CAD",
            "bounds_min_xyz_mm": [15, 0, 0],
            "bounds_max_xyz_mm": [25, 10, 10],
            "source_reference": "cad/released-frame-001",
            "coordinate_frame": "V3_PORTAL_GLOBAL",
            "transform_to_v3_portal_global": None,
            "transform_reference": None,
            "transform_authority": None,
        },
        "required_clearance_mm": 4.0,
        "requirement_source_reference": "tool-manual/clearance-rule-4mm",
        "evidence_references": ["reports/access-check-001.pdf"],
        "reviewer": "Independent reviewer",
        "review_date": "2026-12-24",
        "not_applicable_reason": None,
    }


def test_blank_template_is_blocked_not_misclassified_as_invalid():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    result = audit.audit(data, review)
    assert result["geometry_access_review_status"] == "BLOCKED_INCOMPLETE_OR_FAILED_ACCESS_GEOMETRY"
    assert result["architecture_count"] == 3
    assert result["check_count"] == 21
    assert result["geometry_result_counts"] == {"BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE": 21}
    assert result["all_access_checks_geometrically_closed"] is False


def test_aabb_clearance_is_five_mm_for_parallel_separated_boxes():
    audit = module()
    result = audit.aabb_clearance([0, 0, 0], [10, 10, 10], [15, 0, 0], [25, 10, 10])
    assert result["axis_separation_xyz_mm"] == [5.0, 0.0, 0.0]
    assert result["minimum_aabb_separation_mm"] == 5.0
    assert result["relation"] == "AABB_SEPARATED"


def test_verified_geometry_with_traceable_requirement_can_pass_aabb_screen():
    result = module().audit_check(valid_check(), "A", 0)
    assert result["geometry_result"] == "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE"
    assert result["minimum_aabb_separation_mm"] == 5.0
    assert result["required_clearance_mm"] == 4.0
    assert result["missing_fields"] == []
    assert result["issues"] == []


def test_clearance_below_requirement_is_blocked():
    check = valid_check()
    check["required_clearance_mm"] = 6.0
    result = module().audit_check(check, "A", 0)
    assert result["minimum_aabb_separation_mm"] == 5.0
    assert result["geometry_result"] == "AABB_CLEARANCE_BELOW_REQUIREMENT"


def test_overlap_and_contact_do_not_pass_even_with_zero_clearance_requirement():
    audit = module()
    for minimum, maximum in (([9, 0, 0], [20, 10, 10]), ([10, 0, 0], [20, 10, 10])):
        check = valid_check()
        check["obstruction_region"]["bounds_min_xyz_mm"] = minimum
        check["obstruction_region"]["bounds_max_xyz_mm"] = maximum
        check["required_clearance_mm"] = 0.0
        result = audit.audit_check(check, "A", 0)
        assert result["geometry_result"] == "AABB_OVERLAP_OR_CONTACT_REQUIRES_EXACT_GEOMETRY_REVIEW"


def test_no_requirement_produces_geometry_only_not_a_pass():
    check = valid_check()
    check["required_clearance_mm"] = None
    check["requirement_source_reference"] = None
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "GEOMETRY_ONLY_NO_ACCEPTANCE_THRESHOLD"
    assert result["minimum_aabb_separation_mm"] == 5.0


def test_proxy_or_unverified_geometry_cannot_pass():
    check = valid_check()
    check["access_region"]["geometry_authority"] = "SCHEMATIC_PROXY_ONLY"
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_GEOMETRY_AUTHORITY_NOT_VERIFIED" in result["issues"]


def test_inverted_nonfinite_and_boolean_bounds_are_rejected():
    audit = module()
    variants = []
    inverted = valid_check(); inverted["access_region"]["bounds_min_xyz_mm"] = [11, 0, 0]; variants.append(inverted)
    nonfinite = valid_check(); nonfinite["access_region"]["bounds_max_xyz_mm"] = [float("inf"), 10, 10]; variants.append(nonfinite)
    boolean = valid_check(); boolean["obstruction_region"]["bounds_min_xyz_mm"] = [True, 0, 0]; variants.append(boolean)
    for check in variants:
        result = audit.audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert result["issues"]


def test_missing_fields_are_reported_without_claiming_any_clearance():
    check = valid_check()
    check["reviewer"] = "  "
    check["evidence_references"] = []
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "reviewer" in result["missing_fields"]
    assert "evidence_references" in result["missing_fields"]
    assert result["minimum_aabb_separation_mm"] is None


def test_declared_pass_without_clearance_threshold_is_rejected():
    check = valid_check()
    check["review_status"] = "PASS"
    check["required_clearance_mm"] = None
    check["requirement_source_reference"] = None
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_DECLARED_PASS_WITHOUT_CLEARANCE_REQUIREMENT"
    assert "DECLARED_PASS_NOT_SUPPORTED_BY_GEOMETRY_AUDIT" in result["issues"]


def test_negative_clearance_requirement_and_missing_reference_are_rejected():
    check = valid_check()
    check["required_clearance_mm"] = -1
    result = module().audit_check(check, "A", 0)
    assert "INVALID_REQUIRED_CLEARANCE_MM" in result["issues"]
    check = valid_check()
    check["requirement_source_reference"] = None
    result = module().audit_check(check, "A", 0)
    assert "requirement_source_reference" in result["missing_fields"]


def test_not_applicable_requires_a_reason():
    check = valid_check()
    check["review_status"] = "NOT_APPLICABLE"
    check["not_applicable_reason"] = None
    result = module().audit_check(check, "A", 0)
    assert "NOT_APPLICABLE_REASON_MISSING" in result["issues"]


def test_audit_detects_missing_criteria_and_duplicate_architectures():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["architectures"][0]["checks"].pop()
    data["architectures"].append(json.loads(json.dumps(data["architectures"][0])))
    result = audit.audit(data, review)
    assert any(item.startswith("MISSING_CRITERIA_A") for item in result["schema_issues"])
    assert any(item.startswith("DUPLICATE_ARCHITECTURES") for item in result["schema_issues"])
    assert result["all_access_checks_geometrically_closed"] is False


def test_build_writes_json_and_csv_for_all_21_checks():
    result = module().build()
    assert result["check_count"] == 21
    assert result["geometry_result_counts"] == {"BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE": 21}
    stored = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    assert stored["schema"] == "tr24x5_v3_base_foot_access_geometry_audit_v1"
    with OUT_CSV.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 21
    assert {row["geometry_result"] for row in rows} == {"BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"}
    assert result["architecture_selection_authorized"] is False
    assert result["target_coordinate_frame"] == "V3_PORTAL_GLOBAL"
    assert "access_source_coordinate_frame" in rows[0]
    assert rows[0]["access_source_coordinate_frame"] == "V3_PORTAL_GLOBAL"
    assert rows[0]["access_transform_applied"] == "False"


def test_justified_not_applicable_does_not_require_geometry_bounds():
    check = valid_check()
    check["review_status"] = "NOT_APPLICABLE"
    check["not_applicable_reason"] = "This connection concept has no bolted joint in the reviewed configuration."
    check["access_region"] = None
    check["obstruction_region"] = None
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "NOT_APPLICABLE_JUSTIFIED"
    assert result["missing_fields"] == []
    assert result["issues"] == []


def test_review_date_must_be_iso_8601_calendar_date():
    check = valid_check()
    check["review_date"] = "24/12/2026"
    result = module().audit_check(check, "A", 0)
    assert "INVALID_REVIEW_DATE" in result["issues"]


def test_csv_export_uses_repository_lf_line_endings():
    module().build()
    payload = OUT_CSV.read_bytes()
    assert b"\r\n" not in payload
    assert payload.endswith(b"\n")


def test_rigid_transform_rotates_and_translates_all_eight_aabb_corners():
    audit = module()
    matrix = [
        [0, -1, 0, 100],
        [1, 0, 0, 200],
        [0, 0, 1, 300],
        [0, 0, 0, 1],
    ]
    minimum, maximum, issues = audit.transform_aabb_to_portal_frame(
        [0, 0, 0], [10, 20, 30], matrix
    )
    assert issues == []
    assert minimum == [80.0, 200.0, 300.0]
    assert maximum == [100.0, 210.0, 330.0]


def test_local_tool_frame_is_normalized_before_access_clearance_is_calculated():
    check = valid_check()
    check["access_region"].update({
        "coordinate_frame": "TOOL_CAD_LOCAL",
        "bounds_min_xyz_mm": [0, 0, 0],
        "bounds_max_xyz_mm": [10, 10, 10],
        "transform_to_v3_portal_global": [
            [1, 0, 0, 20],
            [0, 1, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
        ],
        "transform_reference": "cad/datum-registration/tool-to-portal-v1",
        "transform_authority": "RELEASED_CAD",
    })
    check["obstruction_region"]["bounds_min_xyz_mm"] = [35, 0, 0]
    check["obstruction_region"]["bounds_max_xyz_mm"] = [45, 10, 10]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE"
    assert result["minimum_aabb_separation_mm"] == 5.0
    info = result["access_coordinate_transform"]
    assert info["source_coordinate_frame"] == "TOOL_CAD_LOCAL"
    assert info["target_coordinate_frame"] == "V3_PORTAL_GLOBAL"
    assert info["transform_applied"] is True
    assert info["bounds_min_xyz_mm_in_portal_frame"] == [20.0, 0.0, 0.0]
    assert info["bounds_max_xyz_mm_in_portal_frame"] == [30.0, 10.0, 10.0]


def test_non_global_frame_requires_transform_and_traceable_transform_evidence():
    check = valid_check()
    check["access_region"]["coordinate_frame"] = "TOOL_CAD_LOCAL"
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.transform_to_v3_portal_global" in result["missing_fields"]
    assert "access_region.transform_reference" in result["missing_fields"]
    assert "access_region.transform_authority" in result["missing_fields"]


def test_scale_shear_and_reflection_transforms_are_rejected():
    audit = module()
    invalid_matrices = [
        [[2, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
        [[1, 0.2, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
        [[-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
    ]
    for matrix in invalid_matrices:
        minimum, maximum, issues = audit.transform_aabb_to_portal_frame([0, 0, 0], [1, 1, 1], matrix)
        assert minimum is None and maximum is None
        assert issues


def test_invalid_local_transform_never_produces_a_clearance_result():
    check = valid_check()
    check["access_region"].update({
        "coordinate_frame": "TOOL_CAD_LOCAL",
        "transform_to_v3_portal_global": [
            [1.01, 0, 0, 20], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]
        ],
        "transform_reference": "cad/datum-registration/unqualified-v1",
        "transform_authority": "RELEASED_CAD",
    })
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert result["minimum_aabb_separation_mm"] is None
    assert "ACCESS_REGION_LOCAL_TO_PORTAL_ROTATION_NOT_ORTHONORMAL" in result["issues"]


def test_transform_authority_must_be_verified_independently_of_geometry_authority():
    check = valid_check()
    check["access_region"].update({
        "coordinate_frame": "TOOL_CAD_LOCAL",
        "transform_to_v3_portal_global": [
            [1, 0, 0, 20], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]
        ],
        "transform_reference": "cad/datum-registration/unverified-v1",
        "transform_authority": "SCHEMATIC_PROXY_ONLY",
    })
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert result["minimum_aabb_separation_mm"] is None
    assert "ACCESS_REGION_TRANSFORM_AUTHORITY_NOT_VERIFIED" in result["issues"]


def test_projective_malformed_boolean_and_nonfinite_transforms_are_rejected():
    audit = module()
    invalid_matrices = [
        [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 2]],
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, float("inf"), 0], [0, 0, 0, 1]],
        [[1, 0, 0, 0], [0, True, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
    ]
    for matrix in invalid_matrices:
        minimum, maximum, issues = audit.transform_aabb_to_portal_frame([0, 0, 0], [1, 1, 1], matrix)
        assert minimum is None and maximum is None
        assert issues


def test_global_frame_rejects_an_unexpected_transform_to_prevent_double_transform():
    check = valid_check()
    check["access_region"]["transform_to_v3_portal_global"] = [
        [1, 0, 0, 10], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]
    ]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_UNEXPECTED_TRANSFORM_FOR_PORTAL_GLOBAL_FRAME" in result["issues"]


def test_missing_coordinate_frame_is_not_assumed_to_be_global():
    check = valid_check()
    del check["access_region"]["coordinate_frame"]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.coordinate_frame" in result["missing_fields"]


def test_target_coordinate_frame_mismatch_blocks_the_whole_audit():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["coordinate_frame"]["name"] = "UNRELATED_FRAME"
    result = audit.audit(data, review)
    assert "TARGET_COORDINATE_FRAME_MISMATCH" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False
