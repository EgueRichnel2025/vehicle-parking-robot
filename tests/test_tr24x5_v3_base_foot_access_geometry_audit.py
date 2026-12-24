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


def test_local_tool_frame_is_normalized_before_access_clearance_is_calculated(tmp_path):
    audit = module()
    check = valid_check()
    check["access_region"] = _local_registration_region(audit, tmp_path)
    check["obstruction_region"]["bounds_min_xyz_mm"] = [35, 0, 0]
    check["obstruction_region"]["bounds_max_xyz_mm"] = [45, 10, 10]
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE"
    assert result["minimum_aabb_separation_mm"] == 5.0
    info = result["access_coordinate_transform"]
    assert info["source_coordinate_frame"] == "TOOL_CAD_LOCAL"
    assert info["target_coordinate_frame"] == "V3_PORTAL_GLOBAL"
    assert info["transform_applied"] is True
    assert info["bounds_min_xyz_mm_in_portal_frame"] == [20.0, 0.0, 0.0]
    assert info["bounds_max_xyz_mm_in_portal_frame"] == [30.0, 10.0, 10.0]
    assert info["registration_status"] == "REGISTRATION_WITHIN_UNCERTAINTY_GUARDED_TOLERANCE"
    assert info["registration_measurement_quality_status"] == "BOTH_BATCHES_MEET_DECLARED_QUALITY_LIMITS"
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
    assert result["access_coordinate_transform"]["registration_uncertainty_evaluation_status"] == (
        "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
    )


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


def test_target_coordinate_frame_mismatch_blocks_the_whole_audit():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["coordinate_frame"]["name"] = "UNRELATED_FRAME"
    result = audit.audit(data, review)
    assert "TARGET_COORDINATE_FRAME_MISMATCH" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False


def _synthetic_uncertainty_evaluation(audit, point_ids, coordinate_standard_uncertainty_mm=0.0015):
    order = audit._registration_covariance_parameter_order(point_ids)
    dimension = len(order)
    covariance = [[0.0] * dimension for _ in range(dimension)]
    sigma = coordinate_standard_uncertainty_mm
    for index, parameter in enumerate(order):
        if parameter.startswith("transform_rotation_global:"):
            standard_uncertainty = 1e-5
        elif parameter.startswith("transform_translation_global:"):
            standard_uncertainty = 0.0005
        else:
            standard_uncertainty = sigma
        covariance[index][index] = standard_uncertainty ** 2

    # Synthetic common-reference correlations: local and portal X coordinates
    # share a positive correlation for each datum. These are test values only.
    point_count = len(point_ids)
    for point_index in range(point_count):
        local_index = 3 * point_index
        portal_index = 3 * point_count + 3 * point_index
        covariance[local_index][portal_index] = 0.25 * sigma ** 2
        covariance[portal_index][local_index] = 0.25 * sigma ** 2

    return {
        "evaluation_method": "MONTE_CARLO",
        "distribution": "MULTIVARIATE_NORMAL",
        "model_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-joint-covariance-model",
        "covariance_evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-covariance-evidence",
        "review_authority": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
        "coverage_probability": 0.95,
        "coverage_scope": "JOINT_MAX_RESIDUAL_ALL_REGISTRATION_POINTS",
        "decision_rule": "JOINT_MAXIMUM_RESIDUAL_UPPER_COVERAGE_LIMIT_WITHIN_TOLERANCE",
        "decision_rule_source_reference": "JCGM 106:2012 section 8.3.2 (synthetic test fixture)",
        "sample_count": 10000,
        "random_seed": 20261224,
        "quantile_confidence_level": 0.95,
        "covariance_parameter_order": order,
        "perturbation_mean_vector": [0.0] * dimension,
        "joint_covariance_matrix": covariance,
    }


def _local_registration_region(audit, tmp_path):
    audit.ROOT = tmp_path
    fixture_dir = ROOT / "tests/fixtures/tr24x5_v3_registration_measurements"
    local_data = json.loads((fixture_dir / "local_batch.json").read_text(encoding="utf-8"))
    portal_data = json.loads((fixture_dir / "portal_global_batch.json").read_text(encoding="utf-8"))
    (tmp_path / "local_batch.json").write_text(json.dumps(local_data), encoding="utf-8")
    (tmp_path / "portal_global_batch.json").write_text(json.dumps(portal_data), encoding="utf-8")
    region = valid_check()["access_region"]
    region.update({
        "coordinate_frame": "TOOL_CAD_LOCAL",
        "transform_to_v3_portal_global": [
            [1, 0, 0, 20], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]
        ],
        "transform_reference": "cad/datum-registration/tool-to-portal-v1",
        "transform_authority": "RELEASED_CAD",
        "registration_measurement_batch_inputs": {
            "local_batch_input_reference": "local_batch.json",
            "portal_global_batch_input_reference": "portal_global_batch.json",
        },
        "registration_point_pairs": [],
        "registration_tolerance_mm": 0.02,
        "registration_tolerance_source_reference": "metrology/procedure/tolerance-0p02mm",
        "registration_evidence_reference": "metrology/tool-datum-registration-001",
        "registration_authority": "MEASURED_ON_HARDWARE",
        "registration_residual_uncertainty_evaluation": _synthetic_uncertainty_evaluation(
            audit, ["P1", "P2", "P3", "P4"], coordinate_standard_uncertainty_mm=0.0015,
        ),
    })
    return region


def _read_batch(audit, region, frame):
    field = "local_batch_input_reference" if frame == "local" else "portal_global_batch_input_reference"
    path = audit.ROOT / region["registration_measurement_batch_inputs"][field]
    return json.loads(path.read_text(encoding="utf-8")), path


def _write_batch(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def test_registration_residual_above_tolerance_blocks_the_clearance_result(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    portal, portal_path = _read_batch(audit, region, "portal")
    portal["measurements"][3]["xyz_mm"] = [20, 0, 10.1]
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_status"] == "REGISTRATION_RESIDUAL_EXCEEDS_TOLERANCE"
    assert info["registration_max_residual_mm"] > 0.02
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert result["minimum_aabb_separation_mm"] is None
    assert "ACCESS_REGION_TRANSFORM_REGISTRATION_RESIDUAL_EXCEEDS_TOLERANCE" in result["issues"]


def test_three_valid_non_collinear_pairs_are_blocked_for_lack_of_redundancy(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    portal, portal_path = _read_batch(audit, region, "portal")
    local["measurements"] = local["measurements"][:3]
    portal["measurements"] = portal["measurements"][:3]
    _write_batch(local_path, local)
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.registration_point_pairs_at_least_four_required" in result["missing_fields"]
    assert result["access_coordinate_transform"]["registration_status"] == "BLOCKED_INSUFFICIENT_REGISTRATION_REDUNDANCY"
    assert result["minimum_aabb_separation_mm"] is None


def test_collinear_datum_points_are_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    portal, portal_path = _read_batch(audit, region, "portal")
    for index, record in enumerate(local["measurements"]):
        record["xyz_mm"] = [float(index * 10), 0.0, 0.0]
    for index, record in enumerate(portal["measurements"]):
        record["xyz_mm"] = [20.0 + float(index * 10), 0.0, 0.0]
    _write_batch(local_path, local)
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_LOCAL_REGISTRATION_POINTS_COLLINEAR" in result["issues"]
    assert result["minimum_aabb_separation_mm"] is None


def test_duplicate_registration_point_ids_are_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    local["measurements"][3]["point_id"] = "P1"
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION.LOCAL_DUPLICATE_POINT_ID_ACROSS_FEATURES:P1" in result["issues"]


def test_registration_points_reject_boolean_nonfinite_and_wrong_shape_values(tmp_path):
    for invalid_point in ([True, 0, 0], [0, float("inf"), 0], [0, 0], "0,0,0"):
        audit = module()
        check = valid_check()
        region = _local_registration_region(audit, tmp_path)
        local, local_path = _read_batch(audit, region, "local")
        local["measurements"][0]["xyz_mm"] = invalid_point
        _write_batch(local_path, local)
        check["access_region"] = region
        result = audit.audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert "ACCESS_REGION_LOCAL_BATCH_QUALITY_GATE_FAILED:INVALID_MEASUREMENT_DATA" in result["issues"]


def test_registration_tolerance_requires_positive_finite_value_and_source(tmp_path):
    for tolerance in (0, -0.1, float("nan"), True):
        audit = module()
        check = valid_check()
        region = _local_registration_region(audit, tmp_path)
        region["registration_tolerance_mm"] = tolerance
        check["access_region"] = region
        result = audit.audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert "ACCESS_REGION_INVALID_REGISTRATION_TOLERANCE_MM" in result["issues"]
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_tolerance_source_reference"] = None
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.registration_tolerance_source_reference" in result["missing_fields"]


def test_registration_evidence_authority_must_be_verified(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_authority"] = "SCHEMATIC_PROXY_ONLY"
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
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
        "access_registration_status", "access_registration_measurement_quality_status",
        "access_local_measurement_batch_id", "access_portal_global_measurement_batch_id",
        "access_registration_point_local_evidence_references",
        "access_registration_point_portal_global_evidence_references",
        "access_registration_point_count",
        "access_registration_max_residual_mm", "access_registration_rms_residual_mm",
        "access_registration_tolerance_mm", "access_registration_evidence_reference",
        "access_registration_authority", "access_registration_tolerance_source_reference",
        "access_registration_point_ids", "access_registration_point_residuals_mm",
        "access_registration_uncertainty_evaluation_status",
        "access_registration_uncertainty_evaluation_method",
        "access_registration_uncertainty_distribution",
        "access_registration_uncertainty_model_reference",
        "access_registration_uncertainty_covariance_evidence_reference",
        "access_registration_uncertainty_review_authority",
        "access_registration_uncertainty_coverage_probability",
        "access_registration_uncertainty_coverage_scope",
        "access_registration_uncertainty_decision_rule",
        "access_registration_uncertainty_decision_rule_source_reference",
        "access_registration_uncertainty_sample_count",
        "access_registration_uncertainty_random_seed",
        "access_registration_uncertainty_quantile_confidence_level",
        "access_registration_uncertainty_quantile_order_statistic",
        "access_registration_uncertainty_covariance_dimension",
        "access_registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm",
    ):
        assert name in rows[0]
    assert rows[0]["access_registration_status"] == "NOT_REQUIRED_GLOBAL_FRAME"
    assert rows[0]["access_registration_point_count"] == "0"
    assert rows[0]["access_registration_uncertainty_evaluation_status"] == "NOT_REQUIRED_GLOBAL_FRAME"
    assert rows[0]["access_registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"] == ""


def test_duplicate_registration_coordinates_are_rejected_even_with_unique_ids(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    portal, portal_path = _read_batch(audit, region, "portal")
    local["measurements"][3]["xyz_mm"] = [0, 10, 0]
    portal["measurements"][3]["xyz_mm"] = [20, 10, 0]
    _write_batch(local_path, local)
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_DUPLICATE_LOCAL_REGISTRATION_COORDINATES" in result["issues"]
    assert "ACCESS_REGION_DUPLICATE_PORTAL_REGISTRATION_COORDINATES" in result["issues"]


def test_small_measured_residual_within_tolerance_is_recorded_without_being_hidden(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    portal, portal_path = _read_batch(audit, region, "portal")
    portal["measurements"][3]["xyz_mm"] = [20.005, 0, 10]
    _write_batch(portal_path, portal)
    check["access_region"] = region
    check["obstruction_region"]["bounds_min_xyz_mm"] = [35, 0, 0]
    check["obstruction_region"]["bounds_max_xyz_mm"] = [45, 10, 10]
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert result["geometry_result"] == "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE"
    assert info["registration_status"] == "REGISTRATION_WITHIN_UNCERTAINTY_GUARDED_TOLERANCE"
    assert abs(info["registration_max_residual_mm"] - 0.005) < 1e-12
    assert abs(info["registration_rms_residual_mm"] - 0.0025) < 1e-12
    assert info["registration_point_residuals_mm"][-1]["point_id"] == "P4"
    assert abs(info["registration_point_residuals_mm"][-1]["residual_mm"] - 0.005) < 1e-12


def test_registration_is_blocked_without_a_residual_uncertainty_evaluation(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region.pop("registration_residual_uncertainty_evaluation")
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_status"] == "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
    assert info["registration_uncertainty_evaluation_status"] == "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
    assert "access_region.registration_residual_uncertainty_evaluation" in result["missing_fields"]
    assert info["transform_applied"] is False
    assert result["minimum_aabb_separation_mm"] is None


def test_joint_monte_carlo_upper_coverage_limit_above_tolerance_blocks_registration(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_residual_uncertainty_evaluation"] = _synthetic_uncertainty_evaluation(
        audit, ["P1", "P2", "P3", "P4"], coordinate_standard_uncertainty_mm=0.01,
    )
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_max_residual_mm"] == 0.0
    assert info["registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"] > 0.02
    assert info["registration_status"] == "REGISTRATION_RESIDUAL_UNCERTAINTY_EXCEEDS_TOLERANCE"
    assert "ACCESS_REGION_TRANSFORM_REGISTRATION_RESIDUAL_UNCERTAINTY_EXCEEDS_TOLERANCE" in result["issues"]
    assert info["transform_applied"] is False
    assert result["minimum_aabb_separation_mm"] is None


def test_joint_covariance_monte_carlo_is_reproducible_for_fixed_seed(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    check["access_region"] = region
    first = audit.audit_check(check, "A", 0)["access_coordinate_transform"]
    second = audit.audit_check(check, "A", 0)["access_coordinate_transform"]
    assert first["registration_uncertainty_random_seed"] == 20261224
    assert first["registration_uncertainty_sample_count"] == 10000
    assert first["registration_uncertainty_quantile_order_statistic"] > 9500
    assert first["registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"] == second[
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]


def test_joint_covariance_correlation_changes_propagated_residual_bound(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    independent_eval = _synthetic_uncertainty_evaluation(
        audit, ["P1", "P2", "P3", "P4"], coordinate_standard_uncertainty_mm=0.0015,
    )
    correlated_eval = json.loads(json.dumps(independent_eval))
    dimension = len(correlated_eval["covariance_parameter_order"])
    for point_index in range(4):
        local_index = 3 * point_index
        portal_index = 12 + 3 * point_index
        correlated_eval["joint_covariance_matrix"][local_index][portal_index] = 0.85 * (0.0015 ** 2)
        correlated_eval["joint_covariance_matrix"][portal_index][local_index] = 0.85 * (0.0015 ** 2)
    region["registration_residual_uncertainty_evaluation"] = independent_eval
    check["access_region"] = region
    independent_bound = audit.audit_check(check, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    region["registration_residual_uncertainty_evaluation"] = correlated_eval
    check["access_region"] = region
    correlated_bound = audit.audit_check(check, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    assert correlated_bound < independent_bound


def test_non_positive_semidefinite_joint_covariance_is_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    evaluation["joint_covariance_matrix"][0][1] = 1.0
    evaluation["joint_covariance_matrix"][1][0] = 1.0
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_REGISTRATION_JOINT_COVARIANCE_MATRIX_NOT_POSITIVE_SEMIDEFINITE" in result["issues"]
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_covariance_parameter_order_must_match_measurement_pair_order(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_residual_uncertainty_evaluation"]["covariance_parameter_order"][0] = "portal_global:P1:X_mm"
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_REGISTRATION_UNCERTAINTY_COVARIANCE_PARAMETER_ORDER_MISMATCH" in result["issues"]


def test_invalid_monte_carlo_settings_or_coverage_contract_are_rejected(tmp_path):
    for field, value, expected_issue in (
        ("evaluation_method", ["MONTE_CARLO"], "UNSUPPORTED_REGISTRATION_RESIDUAL_UNCERTAINTY_METHOD"),
        ("coverage_probability", 1.0, "INVALID_REGISTRATION_RESIDUAL_COVERAGE_PROBABILITY"),
        ("coverage_scope", "INDIVIDUAL_POINT_ONLY", "UNSUPPORTED_REGISTRATION_RESIDUAL_COVERAGE_SCOPE"),
        ("sample_count", 999, "INVALID_REGISTRATION_UNCERTAINTY_SAMPLE_COUNT"),
    ):
        audit = module()
        check = valid_check()
        case_dir = tmp_path / field
        case_dir.mkdir()
        region = _local_registration_region(audit, case_dir)
        region["registration_residual_uncertainty_evaluation"][field] = value
        check["access_region"] = region
        result = audit.audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        assert f"ACCESS_REGION_{expected_issue}" in result["issues"]
        assert result["access_coordinate_transform"]["transform_applied"] is False


def test_missing_joint_covariance_matrix_blocks_transform(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_residual_uncertainty_evaluation"]["joint_covariance_matrix"] = None
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert result["access_coordinate_transform"]["registration_status"] == "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_nonzero_input_corrections_are_propagated_into_the_residual_distribution(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    baseline = audit.audit_check(check | {"access_region": region}, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    evaluation["perturbation_mean_vector"][0] = 0.006
    corrected = audit.audit_check(check | {"access_region": region}, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    assert corrected > baseline


def test_singular_positive_semidefinite_covariance_is_accepted(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    covariance = region["registration_residual_uncertainty_evaluation"]["joint_covariance_matrix"]
    local_index = 0
    portal_index = 12
    variance = covariance[local_index][local_index]
    covariance[local_index][portal_index] = variance
    covariance[portal_index][local_index] = variance
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["access_coordinate_transform"]["registration_uncertainty_evaluation_status"] == "EVALUATED_REVIEW_REQUIRED"


def test_zero_total_covariance_is_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    dimension = len(evaluation["joint_covariance_matrix"])
    evaluation["joint_covariance_matrix"] = [[0.0] * dimension for _ in range(dimension)]
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_REGISTRATION_JOINT_COVARIANCE_MATRIX_HAS_ZERO_TOTAL_VARIANCE" in result["issues"]


def test_rotation_parameter_uncertainty_contributes_to_residual_coverage(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    baseline = audit.audit_check(check | {"access_region": region}, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    dimension = len(evaluation["joint_covariance_matrix"])
    rotation_index = dimension - 6
    evaluation["joint_covariance_matrix"][rotation_index][rotation_index] = (5e-4) ** 2
    high_rotation = audit.audit_check(check | {"access_region": region}, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    assert high_rotation > baseline


def test_manual_registration_point_pairs_are_not_accepted_as_quality_audited_inputs(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_point_pairs"] = "P1;P2;P3;P4"
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_MANUAL_REGISTRATION_POINT_PAIRS_NOT_QUALITY_AUDITED" in result["issues"]
    assert result["minimum_aabb_separation_mm"] is None


def test_each_registration_datum_requires_its_own_evidence_reference(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    local["measurements"][2]["evidence_reference"] = None
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert "access_region.local_batch_quality_gate:BLOCKED_INCOMPLETE_MEASUREMENT_DATA" in result["missing_fields"]
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert result["access_coordinate_transform"]["transform_applied"] is False
    assert result["access_coordinate_transform"]["registration_status"] == "BLOCKED_MISSING_REGISTRATION_EVIDENCE"


def test_registration_point_evidence_references_are_preserved_in_results(tmp_path):
    audit = module()
    check = valid_check()
    check["access_region"] = _local_registration_region(audit, tmp_path)
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_status"] == "REGISTRATION_WITHIN_UNCERTAINTY_GUARDED_TOLERANCE"
    assert info["registration_point_local_evidence_references"] == [
        "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-local-001-p1",
        "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-local-001-p2",
        "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-local-001-p3",
        "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-local-001-p4",
    ]
    assert info["registration_point_portal_global_evidence_references"] == [
        "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-portal-001-p1",
        "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-portal-001-p2",
        "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-portal-001-p3",
        "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-portal-001-p4",
    ]
    assert info["registration_point_local_measurement_ids"] == [
        "TEST-LOCAL-001-P1", "TEST-LOCAL-001-P2", "TEST-LOCAL-001-P3", "TEST-LOCAL-001-P4"
    ]
    assert info["registration_point_portal_global_measurement_ids"] == [
        "TEST-PORTAL-001-P1", "TEST-PORTAL-001-P2", "TEST-PORTAL-001-P3", "TEST-PORTAL-001-P4"
    ]
    assert info["local_maximum_estimated_uncertainty_mm"] == 0.2
    assert info["local_maximum_estimated_uncertainty_type"] == "STANDARD_UNCERTAINTY"
    assert info["local_uncertainty_limit_source_reference"] == "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#uncertainty-limit"
    assert info["registration_uncertainty_evaluation_status"] == "EVALUATED_REVIEW_REQUIRED"
    assert info["registration_uncertainty_evaluation_method"] == "MONTE_CARLO"
    assert info["registration_uncertainty_distribution"] == "MULTIVARIATE_NORMAL"
    assert info["registration_uncertainty_coverage_probability"] == 0.95
    assert info["registration_uncertainty_coverage_scope"] == "JOINT_MAX_RESIDUAL_ALL_REGISTRATION_POINTS"
    assert info["registration_uncertainty_decision_rule"] == "JOINT_MAXIMUM_RESIDUAL_UPPER_COVERAGE_LIMIT_WITHIN_TOLERANCE"
    assert info["registration_uncertainty_covariance_dimension"] == 30
    assert 0.0 < info["registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"] < 0.02
    assert info["registration_uncertainty_quantile_confidence_level"] == 0.95
    assert info["registration_point_residuals_mm"][0] == {
        "point_id": "P1",
        "evidence_reference": "local:tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-local-001-p1|portal_global:tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-portal-001-p1",
        "local_evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-local-001-p1",
        "portal_global_evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#test-portal-001-p1",
        "local_measurement_id": "TEST-LOCAL-001-P1",
        "portal_global_measurement_id": "TEST-PORTAL-001-P1",
        "local_estimated_uncertainty_mm": 0.1,
        "portal_global_estimated_uncertainty_mm": 0.1,
        "local_uncertainty_type": "STANDARD_UNCERTAINTY",
        "portal_global_uncertainty_type": "STANDARD_UNCERTAINTY",
        "local_uncertainty_coverage_factor": None,
        "portal_global_uncertainty_coverage_factor": None,
        "residual_mm": 0.0,
    }



def test_aabb_clearance_uses_overflow_safe_euclidean_norm():
    result = module().aabb_clearance(
        [0.0, 0.0, 0.0], [0.0, 0.0, 0.0],
        [1.0e308, 1.0e308, 1.0e308], [1.0e308, 1.0e308, 1.0e308],
    )
    assert result["minimum_aabb_separation_mm"] == module().math.hypot(1.0e308, 1.0e308, 1.0e308)
    assert result["minimum_aabb_separation_mm"] < float("inf")


def test_overflowing_transformed_aabb_is_rejected_instead_of_emitting_infinity():
    root_half = 2 ** -0.5
    rotation = [
        [root_half, -root_half, 0.0, 0.0],
        [root_half, root_half, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    minimum, maximum, issues = module().transform_aabb_to_portal_frame(
        [1.7e308, 1.7e308, 0.0], [1.7e308, 1.7e308, 0.0], rotation
    )
    assert minimum is None and maximum is None
    assert issues == ["LOCAL_TO_PORTAL_TRANSFORM_NONFINITE_RESULT"]



def test_registration_is_blocked_when_measurement_batch_sources_are_missing():
    check = valid_check()
    check["access_region"]["coordinate_frame"] = "TOOL_CAD_LOCAL"
    check["access_region"]["transform_to_v3_portal_global"] = [
        [1, 0, 0, 20], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]
    ]
    check["access_region"]["transform_reference"] = "cad/transform"
    check["access_region"]["transform_authority"] = "RELEASED_CAD"
    result = module().audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.registration_measurement_batch_inputs" in result["missing_fields"]
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_failed_declared_uncertainty_limit_blocks_registration_pairs(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    local["measurements"][0]["estimated_uncertainty_mm"] = 0.3
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert result["access_coordinate_transform"]["registration_measurement_quality_status"] == "INVALID_MEASUREMENT_BATCH_QUALITY_OR_FRAME"
    assert result["access_coordinate_transform"]["registration_point_count"] == 0
    assert result["access_coordinate_transform"]["transform_applied"] is False
    assert any("BATCH_QUALITY_GATE_FAILED:FAILS_DECLARED_QUALITY_LIMITS" in item for item in result["issues"])


def test_complete_records_without_declared_quality_limits_cannot_feed_registration(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    local["acceptance_criteria"]["maximum_estimated_uncertainty_mm"] = None
    local["acceptance_criteria"]["maximum_estimated_uncertainty_type"] = None
    local["acceptance_criteria"]["uncertainty_limit_source_reference"] = None
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert result["access_coordinate_transform"]["registration_point_count"] == 0
    assert any("local_batch_quality_gate:COMPLETE_RECORDS_REVIEW_REQUIRED_NO_ACCEPTANCE_LIMITS" in item for item in result["missing_fields"])


def test_local_measurement_batch_must_use_the_regions_declared_source_frame(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    local["survey_metadata"]["coordinate_frame"] = "OTHER_LOCAL_FRAME"
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_LOCAL_BATCH_COORDINATE_FRAME_MISMATCH" in result["issues"]
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_portal_measurement_batch_must_use_the_global_target_frame(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    portal, portal_path = _read_batch(audit, region, "portal")
    portal["survey_metadata"]["coordinate_frame"] = "OTHER_GLOBAL_FRAME"
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_PORTAL_BATCH_COORDINATE_FRAME_MISMATCH" in result["issues"]


def test_local_and_global_batches_must_contain_the_same_physical_datum_set(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    portal, portal_path = _read_batch(audit, region, "portal")
    portal["measurements"][3]["point_id"] = "P5"
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert any("LOCAL_PORTAL_DATUM_SETS_DIFFER" in item for item in result["issues"])
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_multiple_measurements_for_one_datum_are_not_averaged_silently(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    duplicate = dict(local["measurements"][0])
    duplicate["measurement_id"] = "TEST-LOCAL-001-P1-REPEAT"
    duplicate["xyz_mm"] = [0.01, 0, 0]
    local["measurements"].append(duplicate)
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert any("MULTIPLE_MEASUREMENTS_FOR_DATUM:P1:PORTAL_DATUM_A" in item for item in result["issues"])


def test_measurement_batch_paths_cannot_escape_the_repository(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_measurement_batch_inputs"]["local_batch_input_reference"] = "../outside.json"
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION.LOCAL_MEASUREMENT_BATCH_REFERENCE_ESCAPES_REPOSITORY" in result["issues"]


def test_absolute_measurement_batch_paths_are_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_measurement_batch_inputs"]["local_batch_input_reference"] = str(tmp_path / "local_batch.json")
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION.LOCAL_MEASUREMENT_BATCH_REFERENCE_MUST_BE_REPOSITORY_RELATIVE" in result["issues"]


def test_missing_batch_file_is_blocked_not_treated_as_empty_measurement_batch(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_measurement_batch_inputs"]["local_batch_input_reference"] = "missing_local_batch.json"
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert any("access_region.local.missing_local_batch.json" in item for item in result["missing_fields"])


def test_batch_reference_columns_and_quality_gate_status_are_exported(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_measurement_quality_status"] == "BOTH_BATCHES_MEET_DECLARED_QUALITY_LIMITS"
    assert info["local_measurement_batch_input_reference"] == "local_batch.json"
    assert info["portal_global_measurement_batch_input_reference"] == "portal_global_batch.json"
    assert info["local_measurement_batch_id"] == "TEST-LOCAL-001"
    assert info["portal_global_measurement_batch_id"] == "TEST-PORTAL-001"
    assert info["local_measurement_condition_signature"] == {
        "measured_at": "2026-12-24",
        "measurement_session_id": "TEST-SESSION-001",
        "measured_by": "Test-only operator",
        "instrument_id": "TEST-LT-001",
        "measurement_method": "Synthetic fixture coordinate observation",
        "operating_conditions_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#synthetic-operating-conditions",
    }
    assert info["portal_global_measurement_condition_signature"]["measurement_session_id"] == "TEST-SESSION-001"



def test_mixed_uncertainty_types_within_a_batch_are_not_accepted_for_registration(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    local["measurements"][3]["uncertainty_type"] = "EXPANDED_UNCERTAINTY"
    local["measurements"][3]["uncertainty_coverage_factor"] = 2.0
    local["acceptance_criteria"]["maximum_estimated_uncertainty_type"] = "STANDARD_UNCERTAINTY"
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_local_and_global_measurement_batches_must_use_matching_uncertainty_types(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    portal, portal_path = _read_batch(audit, region, "portal")
    portal["acceptance_criteria"]["maximum_estimated_uncertainty_type"] = "EXPANDED_UNCERTAINTY"
    for record in portal["measurements"]:
        record["uncertainty_type"] = "EXPANDED_UNCERTAINTY"
        record["uncertainty_coverage_factor"] = 2.0
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_LOCAL_PORTAL_UNCERTAINTY_TYPES_DIFFER" in result["issues"]



def test_coordinate_bounds_do_not_substitute_for_sourced_uncertainty_limit(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    local["acceptance_criteria"]["maximum_estimated_uncertainty_mm"] = None
    local["acceptance_criteria"]["maximum_estimated_uncertainty_type"] = None
    local["acceptance_criteria"]["uncertainty_limit_source_reference"] = None
    local["coordinate_bounds"] = {
        "bounds_min_xyz_mm": [-100, -100, -100],
        "bounds_max_xyz_mm": [100, 100, 100],
        "source_reference": "tests/evidence/survey-area.pdf",
    }
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.local_batch_requires_sourced_maximum_estimated_uncertainty" in result["missing_fields"]


def test_nonempty_but_unusable_manual_point_list_is_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_point_pairs"] = [{}]
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_MANUAL_REGISTRATION_POINT_PAIRS_NOT_QUALITY_AUDITED" in result["issues"]



def test_local_and_portal_measurement_batch_identifiers_must_be_distinct(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    portal, portal_path = _read_batch(audit, region, "portal")
    portal["measurement_batch_id"] = "TEST-LOCAL-001"
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_LOCAL_AND_PORTAL_BATCH_IDS_MUST_BE_DISTINCT" in result["issues"]
    assert result["access_coordinate_transform"]["transform_applied"] is False



def test_registration_batch_rejects_mixed_measurement_condition_signatures(tmp_path):
    changed_fields = (
        "measured_at", "measurement_session_id", "measured_by",
        "measurement_method", "operating_conditions_reference", "instrument_id",
    )
    for field in changed_fields:
        audit = module()
        check = valid_check()
        region = _local_registration_region(audit, tmp_path)
        local, local_path = _read_batch(audit, region, "local")
        record = local["measurements"][1]
        if field == "instrument_id":
            second_instrument = json.loads(json.dumps(local["instruments"][0]))
            second_instrument["instrument_id"] = "TEST-LT-002"
            second_instrument["serial_number"] = "TEST-SERIAL-LT-002"
            local["instruments"].append(second_instrument)
            record[field] = "TEST-LT-002"
        elif field == "measured_at":
            record[field] = "2026-12-25"
        else:
            record[field] = f"changed-{field}"
        _write_batch(local_path, local)
        check["access_region"] = region
        result = audit.audit_check(check, "A", 0)
        assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT", field
        assert "ACCESS_REGION_LOCAL_REGISTRATION_BATCH_CONDITIONS_NOT_HOMOGENEOUS" in result["issues"], field
        assert result["access_coordinate_transform"]["transform_applied"] is False, field


def test_registration_batch_rejects_mixed_global_measurement_sessions(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    portal, portal_path = _read_batch(audit, region, "portal")
    portal["measurements"][2]["measurement_session_id"] = "ANOTHER-GLOBAL-SESSION"
    _write_batch(portal_path, portal)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_PORTAL_GLOBAL_REGISTRATION_BATCH_CONDITIONS_NOT_HOMOGENEOUS" in result["issues"]
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_local_and_global_batches_may_have_different_homogeneous_sessions(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    portal, portal_path = _read_batch(audit, region, "portal")
    for record in portal["measurements"]:
        record["measurement_session_id"] = "PORTAL-GLOBAL-SESSION-002"
        record["operating_conditions_reference"] = "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-evidence.md#global-conditions"
    _write_batch(portal_path, portal)
    check["access_region"] = region
    check["obstruction_region"]["bounds_min_xyz_mm"] = [35, 0, 0]
    check["obstruction_region"]["bounds_max_xyz_mm"] = [45, 10, 10]
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE"
    info = result["access_coordinate_transform"]
    assert info["registration_measurement_quality_status"] == "BOTH_BATCHES_MEET_DECLARED_QUALITY_LIMITS"
    assert info["local_measurement_condition_signature"]["measurement_session_id"] == "TEST-SESSION-001"
    assert info["portal_global_measurement_condition_signature"]["measurement_session_id"] == "PORTAL-GLOBAL-SESSION-002"
