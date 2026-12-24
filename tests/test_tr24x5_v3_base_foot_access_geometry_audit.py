import csv
import importlib.util
import json
import math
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
            "registration_point_pairs": [],
            "registration_tolerance_mm": None,
            "registration_tolerance_source_reference": None,
            "registration_evidence_reference": None,
            "registration_authority": None,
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
            "registration_point_pairs": [],
            "registration_tolerance_mm": None,
            "registration_tolerance_source_reference": None,
            "registration_evidence_reference": None,
            "registration_authority": None,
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


def test_aabb_transform_rejects_nonfinite_transformed_corners():
    audit = module()
    transform = [
        [1, 0, 0, 1e308],
        [0, 1, 0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1],
    ]
    portal_min, portal_max, issues = audit.transform_aabb_to_portal_frame(
        [1e308, 0, 0], [1e308, 1, 1], transform
    )
    assert portal_min is None
    assert portal_max is None
    assert issues == ["TRANSFORMED_AABB_COORDINATE_NONFINITE"]


def test_aabb_clearance_is_five_mm_for_parallel_separated_boxes():
    audit = module()
    result = audit.aabb_clearance([0, 0, 0], [10, 10, 10], [15, 0, 0], [25, 10, 10])
    assert result["axis_separation_xyz_mm"] == [5.0, 0.0, 0.0]
    assert result["minimum_aabb_separation_mm"] == 5.0
    assert result["relation"] == "AABB_SEPARATED"


def test_aabb_clearance_uses_overflow_safe_euclidean_norm():
    audit = module()
    result = audit.aabb_clearance(
        [0, 0, 0], [1, 1, 1],
        [1e200, 1e200, 1e200], [1e200, 1e200, 1e200],
    )
    expected = math.sqrt(3.0) * 1e200
    assert math.isfinite(result["minimum_aabb_separation_mm"])
    assert abs(result["minimum_aabb_separation_mm"] - expected) / expected < 1e-12
    assert result["relation"] == "AABB_SEPARATED"


def test_aabb_overlap_volume_overflow_is_reported_as_unavailable():
    audit = module()
    result = audit.aabb_clearance(
        [0, 0, 0], [1e200, 1e200, 1e200],
        [1, 1, 1], [1e200, 1e200, 1e200],
    )
    assert result["relation"] == "AABB_OVERLAP"
    assert result["aabb_overlap_volume_mm3"] is None


def test_unrepresentable_aabb_intersection_extent_is_blocked():
    check = valid_check()
    check["access_region"]["bounds_min_xyz_mm"] = [-1e308, -1e308, -1e308]
    check["access_region"]["bounds_max_xyz_mm"] = [1e308, 1e308, 1e308]
    check["obstruction_region"]["bounds_min_xyz_mm"] = [-1e308, -1e308, -1e308]
    check["obstruction_region"]["bounds_max_xyz_mm"] = [1e308, 1e308, 1e308]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "AABB_DERIVED_GEOMETRY_NONFINITE" in result["issues"]
    assert result["aabb_metrics"] is None


def test_overlap_volume_overflow_never_turns_overlap_into_a_pass():
    check = valid_check()
    check["access_region"]["bounds_min_xyz_mm"] = [0, 0, 0]
    check["access_region"]["bounds_max_xyz_mm"] = [1e200, 1e200, 1e200]
    check["obstruction_region"]["bounds_min_xyz_mm"] = [1, 1, 1]
    check["obstruction_region"]["bounds_max_xyz_mm"] = [1e200, 1e200, 1e200]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "AABB_OVERLAP_OR_CONTACT_REQUIRES_EXACT_GEOMETRY_REVIEW"
    assert result["aabb_metrics"]["relation"] == "AABB_OVERLAP"
    assert result["aabb_metrics"]["aabb_overlap_volume_mm3"] is None


def test_unrepresentable_aabb_separation_is_blocked_not_passed():
    check = valid_check()
    check["access_region"]["bounds_min_xyz_mm"] = [-1e308, -1e308, -1e308]
    check["access_region"]["bounds_max_xyz_mm"] = [-9e307, -9e307, -9e307]
    check["obstruction_region"]["bounds_min_xyz_mm"] = [9e307, 9e307, 9e307]
    check["obstruction_region"]["bounds_max_xyz_mm"] = [1e308, 1e308, 1e308]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "AABB_DERIVED_GEOMETRY_NONFINITE" in result["issues"]
    assert result["minimum_aabb_separation_mm"] is None
    assert result["aabb_metrics"] is None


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


def test_unhashable_authority_and_review_status_values_are_rejected_without_crashing():
    check = valid_check()
    check["access_region"]["geometry_authority"] = ["MEASURED_ON_HARDWARE"]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_GEOMETRY_AUTHORITY_NOT_VERIFIED" in result["issues"]

    check = valid_check()
    check["review_status"] = ["PASS"]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "UNKNOWN_DECLARED_REVIEW_STATUS" in result["issues"]


def test_unhashable_transform_authorities_are_rejected_without_crashing():
    for field, issue in (
        ("transform_authority", "ACCESS_REGION_TRANSFORM_AUTHORITY_NOT_VERIFIED"),
        ("registration_authority", "ACCESS_REGION_REGISTRATION_AUTHORITY_NOT_VERIFIED"),
    ):
        check = valid_check()
        region = _local_registration_region()
        region[field] = ["RELEASED_CAD"]
        check["access_region"] = region
        result = module().audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert issue in result["issues"]


def test_proxy_or_unverified_geometry_cannot_pass():
    check = valid_check()
    check["access_region"]["geometry_authority"] = "SCHEMATIC_PROXY_ONLY"
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_GEOMETRY_AUTHORITY_NOT_VERIFIED" in result["issues"]


def test_extremely_large_json_integers_are_rejected_without_overflow_exceptions():
    huge_integer = 10 ** 1000
    audit = module()

    check = valid_check()
    check["access_region"]["bounds_min_xyz_mm"] = [huge_integer, 0, 0]
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_INVALID_BOUNDS_MIN_XYZ_MM" in result["issues"]

    check = valid_check()
    check["required_clearance_mm"] = huge_integer
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "INVALID_REQUIRED_CLEARANCE_MM" in result["issues"]
    assert result["required_clearance_mm"] is None

    transform = [[1, 0, 0, huge_integer], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    minimum, maximum, issues = audit.transform_aabb_to_portal_frame(
        [0, 0, 0], [1, 1, 1], transform
    )
    assert minimum is None and maximum is None
    assert issues == ["INVALID_LOCAL_TO_PORTAL_TRANSFORM_VALUE"]


def test_extremely_large_registration_coordinate_integers_are_rejected():
    audit = module()
    region = _local_registration_region()
    region["registration_point_pairs"][0]["local_xyz_mm"] = [10 ** 1000, 0, 0]
    check = valid_check()
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_INVALID_REGISTRATION_POINT_PAIR_0" in result["issues"]
    assert result["minimum_aabb_separation_mm"] is None


def test_extremely_large_registration_tolerance_integer_is_rejected():
    audit = module()
    metrics, missing, issues = audit.verify_transform_registration(
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
        [
            {"point_id": "P1", "local_xyz_mm": [0, 0, 0], "portal_global_xyz_mm": [0, 0, 0]},
            {"point_id": "P2", "local_xyz_mm": [10, 0, 0], "portal_global_xyz_mm": [10, 0, 0]},
            {"point_id": "P3", "local_xyz_mm": [0, 10, 0], "portal_global_xyz_mm": [0, 10, 0]},
            {"point_id": "P4", "local_xyz_mm": [0, 0, 10], "portal_global_xyz_mm": [0, 0, 10]},
        ],
        10 ** 1000,
    )
    assert missing == []
    assert "INVALID_REGISTRATION_TOLERANCE_MM" in issues
    assert metrics["registration_status"] == "INVALID_REGISTRATION_EVIDENCE"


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


def test_region_identifiers_and_source_references_must_be_strings():
    for region_field, value, expected_issue in (
        ("id", {"id": "not-a-string"}, "ACCESS_REGION_ID_NOT_A_STRING"),
        ("source_reference", ["cad/file.step"], "ACCESS_REGION_SOURCE_REFERENCE_NOT_A_STRING"),
    ):
        check = valid_check()
        check["access_region"][region_field] = value
        result = module().audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert expected_issue in result["issues"]
        assert result["minimum_aabb_separation_mm"] is None


def test_registration_evidence_references_must_be_strings():
    for field, value, expected_issue in (
        ("transform_reference", {"ref": "cad/transform"}, "ACCESS_REGION_TRANSFORM_REFERENCE_NOT_A_STRING"),
        ("registration_evidence_reference", 123, "ACCESS_REGION_REGISTRATION_EVIDENCE_REFERENCE_NOT_A_STRING"),
        ("registration_tolerance_source_reference", ["metrology/procedure"], "ACCESS_REGION_REGISTRATION_TOLERANCE_SOURCE_REFERENCE_NOT_A_STRING"),
    ):
        check = valid_check()
        region = _local_registration_region()
        region[field] = value
        check["access_region"] = region
        result = module().audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert expected_issue in result["issues"]
        assert result["minimum_aabb_separation_mm"] is None


def test_reviewer_and_requirement_reference_must_be_strings():
    check = valid_check()
    check["reviewer"] = {"name": "Reviewer"}
    check["requirement_source_reference"] = 99
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "REVIEWER_NOT_A_STRING" in result["issues"]
    assert "REQUIREMENT_SOURCE_REFERENCE_NOT_A_STRING" in result["issues"]


def test_evidence_references_wrong_container_type_is_not_reported_as_missing():
    check = valid_check()
    check["evidence_references"] = {"report": "evidence.pdf"}
    result = module().audit_check(check, "A", 0)
    assert "EVIDENCE_REFERENCES_NOT_A_LIST" in result["issues"]
    assert "evidence_references" not in result["missing_fields"]


def test_not_applicable_reason_must_be_a_nonempty_string():
    check = valid_check()
    check["review_status"] = "NOT_APPLICABLE"
    check["not_applicable_reason"] = {"reason": "not required"}
    result = module().audit_check(check, "A", 0)
    assert "NOT_APPLICABLE_REASON_NOT_A_STRING" in result["issues"]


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


def test_audit_sanitizes_nonstandard_json_metadata_before_output():
    import json as json_module

    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["status"] = float("nan")
    data["architectures"][0]["id"] = float("inf")
    data["architectures"][0]["checks"][0]["review_status"] = float("nan")
    data["architectures"][0]["checks"][0]["criterion_id"] = float("inf")
    data["architectures"][0]["checks"][0]["access_region_type"] = float("nan")
    data["architectures"][0]["checks"][0]["access_region"]["transform_authority"] = float("inf")
    result = audit.audit(data, review)
    encoded = json_module.dumps(result, allow_nan=False)
    assert "NaN" not in encoded
    assert "Infinity" not in encoded
    first = result["architecture_results"][0]
    assert first["id"] is None
    assert first["checks"][0]["criterion_id"] is None
    assert first["checks"][0]["declared_review_status"] is None
    assert first["checks"][0]["declared_access_region_type"] is None


def test_frame_metadata_does_not_echo_non_string_authority_values():
    check = valid_check()
    region = _local_registration_region()
    region["transform_authority"] = float("nan")
    check["access_region"] = region
    result = module().audit_check(check, "A", 0)
    assert result["access_coordinate_transform"]["transform_authority"] is None
    import json as json_module
    json_module.dumps(result, allow_nan=False)


def test_audit_reports_declared_qualitative_review_status_counts_separately():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    checks = data["architectures"][0]["checks"]
    checks[0]["review_status"] = "PASS"
    checks[1]["review_status"] = "FAIL"
    checks[2]["review_status"] = "BLOCKED"
    result = audit.audit(data, review)
    assert result["declared_review_status_counts"] == {
        "PASS": 1,
        "FAIL": 1,
        "BLOCKED": 1,
        "NOT_ASSESSED": 18,
    }
    assert result["geometry_result_counts"] == {
        "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE": 21
    }


def test_blank_baseline_exposes_all_qualitative_reviews_as_not_assessed():
    result = module().build()
    assert result["declared_review_status_counts"] == {"NOT_ASSESSED": 21}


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
        "registration_point_pairs": [
            {"point_id": "P1", "local_xyz_mm": [0, 0, 0], "portal_global_xyz_mm": [20, 0, 0]},
            {"point_id": "P2", "local_xyz_mm": [10, 0, 0], "portal_global_xyz_mm": [30, 0, 0]},
            {"point_id": "P3", "local_xyz_mm": [0, 10, 0], "portal_global_xyz_mm": [20, 10, 0]},
            {"point_id": "P4", "local_xyz_mm": [0, 0, 10], "portal_global_xyz_mm": [20, 0, 10]},
        ],
        "registration_tolerance_mm": 0.02,
        "registration_tolerance_source_reference": "metrology/procedure/tolerance-0p02mm",
        "registration_evidence_reference": "metrology/tool-datum-registration-001",
        "registration_authority": "MEASURED_ON_HARDWARE",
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
    assert info["registration_status"] == "REGISTRATION_WITHIN_TOLERANCE"
    assert info["registration_point_count"] == 4
    assert info["registration_max_residual_mm"] == 0.0
    assert info["registration_rms_residual_mm"] == 0.0
    assert info["registration_tolerance_mm"] == 0.02
    assert info["registration_point_ids"] == ["P1", "P2", "P3", "P4"]
    assert len(info["registration_point_residuals_mm"]) == 4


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
    assert "ACCESS_REGION_UNEXPECTED_TRANSFORM_OR_REGISTRATION_FOR_PORTAL_GLOBAL_FRAME" in result["issues"]


def test_missing_coordinate_frame_is_not_assumed_to_be_global():
    check = valid_check()
    del check["access_region"]["coordinate_frame"]
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.coordinate_frame" in result["missing_fields"]


def test_audit_rejects_non_string_architecture_codes_without_crashing():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["architectures"][0]["code"] = {"unexpected": "object"}
    result = audit.audit(data, review)
    assert "INVALID_ARCHITECTURE_CODE_INDEX_0" in result["schema_issues"]
    assert "UNEXPECTED_ARCHITECTURE_INVALID_INDEX_0" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False


def test_audit_rejects_non_string_criterion_ids_without_crashing():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["architectures"][0]["checks"][0]["criterion_id"] = ["assembly_sequence"]
    result = audit.audit(data, review)
    assert "INVALID_CRITERION_ID_A_INDEX_0" in result["schema_issues"]
    assert any(item.startswith("MISSING_CRITERIA_A:") for item in result["schema_issues"])
    assert result["all_access_checks_geometrically_closed"] is False


def test_audit_reports_non_list_checks_without_crashing():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["architectures"][0]["checks"] = {"criterion_id": "assembly_sequence"}
    result = audit.audit(data, review)
    assert "CHECKS_NOT_A_LIST_A" in result["schema_issues"]
    assert any(item.startswith("MISSING_CRITERIA_A:") for item in result["schema_issues"])
    assert result["all_access_checks_geometrically_closed"] is False


def test_audit_reports_non_object_input_root_without_crashing():
    result = module().audit([], json.loads(REVIEW.read_text(encoding="utf-8")))
    assert "INPUT_ROOT_NOT_AN_OBJECT" in result["schema_issues"]
    assert "TARGET_COORDINATE_FRAME_MISMATCH" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False


def test_audit_reports_non_object_reference_root_without_crashing():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    result = module().audit(data, [])
    assert "REVIEW_REFERENCE_ROOT_NOT_AN_OBJECT" in result["schema_issues"]
    assert "REFERENCE_ARCHITECTURES_NOT_A_NONEMPTY_LIST" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False


def test_audit_reports_malformed_reference_architecture_and_criteria():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    review["architectures"][0]["checks"] = [{"id": ["not-a-string"]}]
    result = module().audit(data, review)
    assert "INVALID_REFERENCE_CRITERION_ID_A_INDEX_0" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False


def test_audit_reports_non_list_input_architectures_without_crashing():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["architectures"] = {"code": "A"}
    result = module().audit(data, review)
    assert "INPUT_ARCHITECTURES_NOT_A_LIST" in result["schema_issues"]
    assert result["missing_architectures"] == ["A", "B", "C"]


def test_input_criterion_region_types_must_match_the_required_contract():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["criteria"][0]["required_access_region_type"] = "STATIC_BOX"
    result = audit.audit(data, review)
    assert "INPUT_CRITERION_REGION_TYPE_MISMATCH_assembly_sequence" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False


def test_each_check_access_region_type_must_match_its_criterion():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["architectures"][0]["checks"][0]["access_region_type"] = "STATIC_BOX"
    result = audit.audit(data, review)
    check = result["architecture_results"][0]["checks"][0]
    assert check["declared_access_region_type"] == "STATIC_BOX"
    assert check["expected_access_region_type"] == "SWEPT_ASSEMBLY_ENVELOPE"
    assert "ACCESS_REGION_TYPE_DOES_NOT_MATCH_CRITERION" in check["issues"]
    assert check["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_TYPE_MISMATCH_A_INDEX_0_assembly_sequence" in result["schema_issues"]


def test_missing_input_criteria_list_is_a_schema_error():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["criteria"] = None
    result = audit.audit(data, review)
    assert "INPUT_CRITERIA_NOT_A_LIST" in result["schema_issues"]
    assert "MISSING_INPUT_CRITERIA:assembly_sequence,bolt_tool_access,corrosion_protection,maintenance_access,ndt_access,visual_inspection,weld_torch_access" in result["schema_issues"]


def test_input_schema_and_case_must_match_the_audit_contract():
    audit = module()
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    for field, value, issue in (
        ("schema", "another_schema_v1", "INPUT_SCHEMA_MISMATCH"),
        ("case", "another_case_v1", "INPUT_CASE_MISMATCH"),
    ):
        data = json.loads(SOURCE.read_text(encoding="utf-8"))
        data[field] = value
        result = audit.audit(data, review)
        assert issue in result["schema_issues"]
        assert result["all_access_checks_geometrically_closed"] is False


def test_input_units_must_be_millimetres():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["units"] = "inch"
    result = audit.audit(data, review)
    assert "INPUT_UNITS_NOT_MM" in result["schema_issues"]
    assert result["input_units"] == "inch"
    assert result["all_access_checks_geometrically_closed"] is False


def test_audit_output_echoes_input_schema_case_and_units():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    result = audit.audit(data, review)
    assert result["input_schema"] == data["schema"]
    assert result["input_case"] == data["case"]
    assert result["input_units"] == "mm"


def test_target_coordinate_frame_mismatch_blocks_the_whole_audit():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["coordinate_frame"]["name"] = "UNRELATED_FRAME"
    result = audit.audit(data, review)
    assert "TARGET_COORDINATE_FRAME_MISMATCH" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False


def _local_registration_region():
    region = valid_check()["access_region"]
    region.update({
        "coordinate_frame": "TOOL_CAD_LOCAL",
        "transform_to_v3_portal_global": [
            [1, 0, 0, 20], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]
        ],
        "transform_reference": "cad/datum-registration/tool-to-portal-v1",
        "transform_authority": "RELEASED_CAD",
        "registration_point_pairs": [
            {"point_id": "P1", "local_xyz_mm": [0, 0, 0], "portal_global_xyz_mm": [20, 0, 0]},
            {"point_id": "P2", "local_xyz_mm": [10, 0, 0], "portal_global_xyz_mm": [30, 0, 0]},
            {"point_id": "P3", "local_xyz_mm": [0, 10, 0], "portal_global_xyz_mm": [20, 10, 0]},
            {"point_id": "P4", "local_xyz_mm": [0, 0, 10], "portal_global_xyz_mm": [20, 0, 10]},
        ],
        "registration_tolerance_mm": 0.02,
        "registration_tolerance_source_reference": "metrology/procedure/tolerance-0p02mm",
        "registration_evidence_reference": "metrology/tool-datum-registration-001",
        "registration_authority": "MEASURED_ON_HARDWARE",
    })
    return region


def test_registration_residual_above_tolerance_blocks_the_clearance_result():
    check = valid_check()
    check["access_region"] = _local_registration_region()
    check["access_region"]["registration_point_pairs"][3]["portal_global_xyz_mm"] = [20, 0, 10.1]
    result = module().audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_status"] == "REGISTRATION_RESIDUAL_EXCEEDS_TOLERANCE"
    assert info["registration_max_residual_mm"] > 0.02
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert result["minimum_aabb_separation_mm"] is None
    assert "ACCESS_REGION_TRANSFORM_REGISTRATION_RESIDUAL_EXCEEDS_TOLERANCE" in result["issues"]


def test_three_valid_non_collinear_pairs_are_blocked_for_lack_of_redundancy():
    check = valid_check()
    region = _local_registration_region()
    region["registration_point_pairs"] = region["registration_point_pairs"][:3]
    check["access_region"] = region
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.registration_point_pairs_at_least_four_required" in result["missing_fields"]
    assert result["access_coordinate_transform"]["registration_status"] == "BLOCKED_INSUFFICIENT_REGISTRATION_REDUNDANCY"
    assert result["minimum_aabb_separation_mm"] is None


def test_collinear_datum_points_are_rejected():
    check = valid_check()
    region = _local_registration_region()
    region["registration_point_pairs"] = [
        {"point_id": f"P{i}", "local_xyz_mm": [i, 0, 0], "portal_global_xyz_mm": [20 + i, 0, 0]}
        for i in range(4)
    ]
    check["access_region"] = region
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_LOCAL_REGISTRATION_POINTS_COLLINEAR" in result["issues"]
    assert result["minimum_aabb_separation_mm"] is None


def test_duplicate_registration_point_ids_are_rejected():
    check = valid_check()
    region = _local_registration_region()
    region["registration_point_pairs"][3]["point_id"] = "P1"
    check["access_region"] = region
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_DUPLICATE_REGISTRATION_POINT_IDS" in result["issues"]


def test_registration_points_reject_boolean_nonfinite_and_wrong_shape_values():
    for invalid_point in ([True, 0, 0], [0, float("inf"), 0], [0, 0], "0,0,0"):
        check = valid_check()
        region = _local_registration_region()
        region["registration_point_pairs"][0]["local_xyz_mm"] = invalid_point
        check["access_region"] = region
        result = module().audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert "ACCESS_REGION_INVALID_REGISTRATION_POINT_PAIR_0" in result["issues"]


def test_registration_tolerance_requires_positive_finite_value_and_source():
    for tolerance in (0, -0.1, float("nan"), True):
        check = valid_check()
        region = _local_registration_region()
        region["registration_tolerance_mm"] = tolerance
        check["access_region"] = region
        result = module().audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert "ACCESS_REGION_INVALID_REGISTRATION_TOLERANCE_MM" in result["issues"]
    check = valid_check()
    region = _local_registration_region()
    region["registration_tolerance_source_reference"] = None
    check["access_region"] = region
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.registration_tolerance_source_reference" in result["missing_fields"]


def test_registration_evidence_authority_must_be_verified():
    check = valid_check()
    region = _local_registration_region()
    region["registration_authority"] = "SCHEMATIC_PROXY_ONLY"
    check["access_region"] = region
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_REGISTRATION_AUTHORITY_NOT_VERIFIED" in result["issues"]


def test_csv_exports_registration_residual_and_evidence_fields():
    audit = module()
    result = audit.build()
    assert result["check_count"] == 21
    with OUT_CSV.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 21
    for name in (
        "access_registration_status", "access_registration_point_count",
        "access_registration_max_residual_mm", "access_registration_rms_residual_mm",
        "access_registration_tolerance_mm", "access_registration_evidence_reference",
        "access_registration_authority", "access_registration_tolerance_source_reference",
        "access_registration_point_ids", "access_registration_point_residuals_mm",
        "access_registration_local_datum_spread_index",
        "access_registration_portal_datum_spread_index",
        "access_registration_local_datum_span_mm",
        "access_registration_portal_datum_span_mm",
        "access_registration_local_minimum_spacing_mm",
        "access_registration_portal_minimum_spacing_mm",
        "obstruction_registration_local_datum_spread_index",
        "obstruction_registration_portal_datum_spread_index",
        "obstruction_registration_local_datum_span_mm",
        "obstruction_registration_portal_datum_span_mm",
        "obstruction_registration_local_minimum_spacing_mm",
        "obstruction_registration_portal_minimum_spacing_mm",
    ):
        assert name in rows[0]
    assert rows[0]["access_registration_status"] == "NOT_REQUIRED_GLOBAL_FRAME"
    assert rows[0]["access_registration_point_count"] == "0"


def test_duplicate_registration_coordinates_are_rejected_even_with_unique_ids():
    check = valid_check()
    region = _local_registration_region()
    region["registration_point_pairs"][3]["local_xyz_mm"] = [0, 10, 0]
    region["registration_point_pairs"][3]["portal_global_xyz_mm"] = [20, 10, 0]
    check["access_region"] = region
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_DUPLICATE_LOCAL_REGISTRATION_COORDINATES" in result["issues"]
    assert "ACCESS_REGION_DUPLICATE_PORTAL_REGISTRATION_COORDINATES" in result["issues"]


def test_small_measured_residual_within_tolerance_is_recorded_without_being_hidden():
    check = valid_check()
    region = _local_registration_region()
    region["registration_point_pairs"][3]["portal_global_xyz_mm"] = [20.005, 0, 10]
    check["access_region"] = region
    check["obstruction_region"]["bounds_min_xyz_mm"] = [35, 0, 0]
    check["obstruction_region"]["bounds_max_xyz_mm"] = [45, 10, 10]
    result = module().audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert result["geometry_result"] == "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE"
    assert info["registration_status"] == "REGISTRATION_WITHIN_TOLERANCE"
    assert abs(info["registration_max_residual_mm"] - 0.005) < 1e-12
    assert abs(info["registration_rms_residual_mm"] - 0.0025) < 1e-12
    assert info["registration_point_residuals_mm"][-1]["point_id"] == "P4"
    assert abs(info["registration_point_residuals_mm"][-1]["residual_mm"] - 0.005) < 1e-12




def test_registration_reports_physical_datum_span_and_minimum_spacing():
    check = valid_check()
    check["access_region"] = _local_registration_region()
    result = module().audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    expected_span = math.sqrt(200.0)
    for key in (
        "registration_local_datum_span_mm",
        "registration_portal_datum_span_mm",
    ):
        assert abs(info[key] - expected_span) < 1e-12
    for key in (
        "registration_local_minimum_spacing_mm",
        "registration_portal_minimum_spacing_mm",
    ):
        assert info[key] == 10.0


def test_registration_point_diagnostics_match_pairwise_distance_reference():
    audit = module()
    points = [
        [float(index), float((index * 7) % 31), float((index * 13) % 19)]
        for index in range(250)
    ]
    diagnostics = audit._point_set_diagnostics(points)
    reference_distances = [
        math.dist(points[first], points[second])
        for first in range(len(points) - 1)
        for second in range(first + 1, len(points))
    ]
    assert diagnostics["span_mm"] == max(reference_distances)
    assert diagnostics["minimum_spacing_mm"] == min(reference_distances)


def test_registration_physical_datum_metrics_are_order_independent():
    audit = module()
    points = [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 10.0]]
    forward = audit._point_set_diagnostics(points)
    reversed_points = audit._point_set_diagnostics(list(reversed(points)))
    assert forward == reversed_points
    assert abs(forward["span_mm"] - math.sqrt(200.0)) < 1e-12
    assert forward["minimum_spacing_mm"] == 10.0


def test_registration_duplicate_points_report_zero_minimum_spacing():
    audit = module()
    points = [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 0.0]]
    diagnostics = audit._point_set_diagnostics(points)
    assert diagnostics["minimum_spacing_mm"] == 0.0


def test_registration_span_and_minimum_spacing_are_null_for_global_frames():
    result = module().audit_check(valid_check(), "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_local_datum_span_mm"] is None
    assert info["registration_portal_datum_span_mm"] is None
    assert info["registration_local_minimum_spacing_mm"] is None
    assert info["registration_portal_minimum_spacing_mm"] is None


def test_registration_datum_spread_index_is_scale_and_translation_invariant():
    audit = module()
    points = [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 10.0]]
    translated_scaled = [[1000.0 + 3.0 * x, -500.0 + 3.0 * y, 250.0 + 3.0 * z]
                         for x, y, z in points]
    original_index = audit._point_set_spread_index(points)
    transformed_index = audit._point_set_spread_index(translated_scaled)
    reordered_index = audit._point_set_spread_index([points[2], points[0], points[3], points[1]])
    assert original_index is not None and 0.0 < original_index <= 1.0
    assert transformed_index is not None and reordered_index is not None
    assert abs(original_index - transformed_index) < 1e-12
    assert abs(original_index - reordered_index) < 1e-12


def test_registration_spread_diagnostic_is_reported_for_both_coordinate_frames():
    check = valid_check()
    check["access_region"] = _local_registration_region()
    result = module().audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_status"] == "REGISTRATION_WITHIN_TOLERANCE"
    assert 0.0 < info["registration_local_datum_spread_index"] <= 1.0
    assert 0.0 < info["registration_portal_datum_spread_index"] <= 1.0
    assert abs(info["registration_local_datum_spread_index"] -
               info["registration_portal_datum_spread_index"]) < 1e-12


def test_registration_non_collinearity_check_scales_to_small_coordinate_sets():
    audit = module()
    points = [[0.0, 0.0, 0.0], [1e-6, 0.0, 0.0], [0.0, 1e-6, 0.0], [0.0, 0.0, 1e-6]]
    assert audit._has_non_collinear_triplet(points)
    assert audit._point_set_spread_index(points) is not None


def test_registration_numerically_indistinguishable_from_collinear_is_rejected():
    audit = module()
    points = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 1e-16, 0.0], [3.0, 0.0, 0.0]]
    assert audit._point_set_spread_index(points) is not None
    assert not audit._has_non_collinear_triplet(points)


def test_registration_residual_and_rms_remain_finite_for_large_finite_coordinates():
    audit = module()
    transform = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    local = [[0, 0, 0], [1e200, 0, 0], [0, 1e200, 0], [0, 0, 1e200]]
    portal = [[1e200, 1e200, 1e200], [2e200, 1e200, 1e200],
              [1e200, 2e200, 1e200], [1e200, 1e200, 2e200]]
    pairs = [
        {"point_id": f"P{index + 1}", "local_xyz_mm": source, "portal_global_xyz_mm": target}
        for index, (source, target) in enumerate(zip(local, portal))
    ]
    metrics, missing, issues = audit.verify_transform_registration(transform, pairs, 2e200)
    expected = (3.0 ** 0.5) * 1e200
    assert missing == []
    assert issues == []
    assert metrics["registration_status"] == "REGISTRATION_WITHIN_TOLERANCE"
    assert math.isfinite(metrics["registration_max_residual_mm"])
    assert math.isfinite(metrics["registration_rms_residual_mm"])
    assert abs(metrics["registration_max_residual_mm"] - expected) / expected < 1e-12
    assert abs(metrics["registration_rms_residual_mm"] - expected) / expected < 1e-12


def test_registration_centroid_remains_computable_at_large_common_offset():
    audit = module()
    points = [
        [-1e308, 0.0, 0.0],
        [-1e308, 10.0, 0.0],
        [-1e308, 0.0, 10.0],
        [-1e308, 10.0, 10.0],
    ]
    diagnostics = audit._point_set_diagnostics(points)
    assert diagnostics["spread_index"] is not None
    assert diagnostics["spread_index"] > 0.0
    assert diagnostics["span_mm"] == math.sqrt(200.0)
    assert diagnostics["minimum_spacing_mm"] == 10.0


def test_registration_extreme_finite_coordinates_are_not_mislabeled_as_collinear():
    audit = module()
    transform = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    points = [
        [-1e308, 0, 0],
        [1e308, 0, 0],
        [0, 1e308, 0],
        [0, 0, 1e308],
    ]
    pairs = [
        {
            "point_id": f"P{index + 1}",
            "local_xyz_mm": point,
            "portal_global_xyz_mm": point,
        }
        for index, point in enumerate(points)
    ]
    metrics, missing, issues = audit.verify_transform_registration(transform, pairs, 1e308)
    assert missing == []
    assert "LOCAL_REGISTRATION_POINT_SPREAD_NOT_COMPUTABLE" in issues
    assert "PORTAL_REGISTRATION_POINT_SPREAD_NOT_COMPUTABLE" in issues
    assert "LOCAL_REGISTRATION_POINTS_COLLINEAR" not in issues
    assert "PORTAL_REGISTRATION_POINTS_COLLINEAR" not in issues
    assert metrics["registration_status"] == "INVALID_REGISTRATION_EVIDENCE"


def test_registration_rejects_nonfinite_transformed_point_coordinates():
    audit = module()
    transform = [[1, 0, 0, 1e308], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    local = [[0, 0, 0], [1e308, 0, 0], [0, 1e308, 0], [0, 0, 1e308]]
    portal = [[1e308, 0, 0], [1e308, 1e308, 0], [1e308, 0, 1e308], [1e308, 1e308, 1e308]]
    pairs = [
        {"point_id": f"P{i + 1}", "local_xyz_mm": a, "portal_global_xyz_mm": b}
        for i, (a, b) in enumerate(zip(local, portal))
    ]
    metrics, missing, issues = audit.verify_transform_registration(transform, pairs, 1e308)
    assert missing == []
    assert "TRANSFORMED_REGISTRATION_POINT_COORDINATE_NONFINITE" in issues
    assert metrics["registration_status"] == "INVALID_REGISTRATION_EVIDENCE"
    assert metrics["registration_point_residuals_mm"] == []


def test_registration_rejects_nonfinite_point_residuals():
    audit = module()
    transform = [[1, 0, 0, 1e308], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    local = [[0, 0, 0], [0, 10, 0], [0, 0, 10], [0, 10, 10]]
    portal = [[-1e308, 0, 0], [-1e308, 10, 0], [-1e308, 0, 10], [-1e308, 10, 10]]
    pairs = [
        {"point_id": f"P{i + 1}", "local_xyz_mm": a, "portal_global_xyz_mm": b}
        for i, (a, b) in enumerate(zip(local, portal))
    ]
    metrics, missing, issues = audit.verify_transform_registration(transform, pairs, 1e308)
    assert missing == []
    assert "REGISTRATION_POINT_RESIDUAL_NONFINITE" in issues
    assert metrics["registration_status"] == "INVALID_REGISTRATION_EVIDENCE"
    assert metrics["registration_point_residuals_mm"] == []


def test_registration_point_pairs_must_be_a_list():
    check = valid_check()
    region = _local_registration_region()
    region["registration_point_pairs"] = "P1;P2;P3;P4"
    check["access_region"] = region
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_REGISTRATION_POINT_PAIRS_NOT_A_LIST" in result["issues"]
    assert result["minimum_aabb_separation_mm"] is None
