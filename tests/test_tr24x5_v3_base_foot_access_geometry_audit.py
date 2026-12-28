import csv
import hashlib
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


def _synthetic_source_block(
    source_id, source_type, parameter_ids, parameter_units, covariance, effects,
    mean=None, standard_uncertainties=None,
):
    dimension = len(parameter_ids)
    within_block_relationship = (
        "INDEPENDENT_SOURCE_PARAMETERS" if standard_uncertainties is not None
        else "FULL_COVARIANCE_MATRIX"
    )
    return {
        "source_id": source_id,
        "source_type": source_type,
        "distribution": "MULTIVARIATE_NORMAL",
        "within_block_relationship": within_block_relationship,
        "within_block_independence_evidence_reference": (
            f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{source_id}-within-block-independence"
            if standard_uncertainties is not None else None
        ),
        "source_standard_uncertainties": standard_uncertainties,
        "source_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{source_id}-source",
        "covariance_evidence_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{source_id}-covariance",
        "independence_basis_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{source_id}-independence",
        "source_parameter_ids": parameter_ids,
        "source_parameter_units": parameter_units,
        "source_parameter_random_component_ids": [[
            f"OBSERVED-REPEATABILITY:{'LOCAL' if source_id == 'local-point-noise' else 'PORTAL_GLOBAL'}:{parameter_id}"
            if source_id in {"local-point-noise", "portal-point-noise"}
            else f"SYNTHETIC-RANDOM-COMPONENT-{source_id}-{parameter_id}"
        ] for parameter_id in parameter_ids],
        "source_mean_vector": mean if mean is not None else [0.0] * dimension,
        "source_covariance_matrix": covariance,
        "effects": effects,
    }


def _source_model_sha256(source_model):
    payload = json.dumps(source_model, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _refresh_systematic_register_hash(evaluation):
    evaluation["systematic_source_register"]["source_model_sha256"] = _source_model_sha256(
        evaluation["uncertainty_source_model"]
    )


def _synthetic_systematic_register(source_model, point_ids):
    evidence = "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md"
    assessments = []
    for category in (
        "INSTRUMENT_CALIBRATION", "INSTRUMENT_SCALE", "DATUM_REALIZATION",
        "REPOSITIONING_AND_SETUP", "THERMAL_AND_ENVIRONMENT", "OTHER_SYSTEMATIC_EFFECTS",
    ):
        modelled = category in {"DATUM_REALIZATION", "OTHER_SYSTEMATIC_EFFECTS"}
        item = {
            "category": category,
            "assessment_status": "MODELLED" if modelled else "ASSESSED_NO_MATERIAL_CONTRIBUTION",
            "assessment_reference": f"{evidence}#{category.lower()}-screening",
            "review_authority": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
        }
        if not modelled:
            item.update({
                "no_material_contribution_rationale": "Synthetic test disposition only; no physical conclusion is implied.",
                "no_material_contribution_evidence_reference": f"{evidence}#{category.lower()}-screening-evidence",
            })
        assessments.append(item)

    common = {
        "effect_reference": f"{evidence}#synthetic-effect",
        "influence_model_reference": f"{evidence}#synthetic-sensitivity-model",
        "source_covariance_evidence_reference": f"{evidence}#synthetic-covariance",
        "correction_status": "CORRECTION_APPLIED_RESIDUAL_UNCERTAINTY",
        "correction_status_evidence_reference": f"{evidence}#synthetic-correction-log",
    }
    effects = [{
        **common,
        "effect_id": "shared-datum-realization",
        "correction_event_id": "SYNTHETIC-CORRECTION-EVENT-DATUM",
        "physical_source_id": "synthetic-common-datum-realization",
        "source_block_id": "shared-datum-reference",
        "correction_source_parameter_ids": next(block["source_parameter_ids"] for block in source_model["source_blocks"] if block["source_id"] == "shared-datum-reference"),
        "category": "DATUM_REALIZATION",
        "datum_id": "SYNTHETIC_SHARED_DATUM_NETWORK",
        "realization_method_reference": f"{evidence}#synthetic-datum-realization-method",
        "effect_scope": "MULTI_DATUM",
        "affected_datum_ids": point_ids,
        "affected_coordinate_frames": ["LOCAL", "PORTAL_GLOBAL"],
    }, {
        **common,
        "effect_id": "rigid-transform-estimation",
        "correction_event_id": "SYNTHETIC-CORRECTION-EVENT-TRANSFORM",
        "physical_source_id": "synthetic-transform-parameter-estimation",
        "source_block_id": "rigid-transform-parameters",
        "correction_source_parameter_ids": next(block["source_parameter_ids"] for block in source_model["source_blocks"] if block["source_id"] == "rigid-transform-parameters"),
        "category": "OTHER_SYSTEMATIC_EFFECTS",
        "source_type_detail": "Uncertainty of the fitted rigid transformation parameters.",
        "applicability_rationale_reference": f"{evidence}#synthetic-transform-model",
        "effect_scope": "NETWORK_WIDE",
        "affected_datum_ids": point_ids,
        "affected_coordinate_frames": ["GLOBAL_TRANSFORM"],
    }]
    return {
        "schema": "tr24x5_v3_systematic_source_register_v1",
        "review_authority": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
        "source_model_sha256": _source_model_sha256(source_model),
        "category_assessments": assessments,
        "systematic_effects": effects,
        "source_blocks_outside_systematic_scope": [
            {
                "source_block_id": source_id,
                "physical_source_ids": [f"synthetic-physical-{source_id}"],
                "rationale": "Synthetic random coordinate-noise block, separately represented in the measurement model.",
                "evidence_reference": f"{evidence}#{source_id}-scope",
                "review_authority": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
            }
            for source_id in ("local-point-noise", "portal-point-noise")
        ],
    }


def _synthetic_uncertainty_evidence_batch(source_model, systematic_register=None):
    mapped_parameters = {
        (effect["source_block_id"], parameter_id): effect
        for effect in (systematic_register or {}).get("systematic_effects", [])
        for parameter_id in effect.get("correction_source_parameter_ids", [])
    }
    evidence_records = []
    for block in source_model["source_blocks"]:
        if block["within_block_relationship"] == "INDEPENDENT_SOURCE_PARAMETERS":
            uncertainties = block["source_standard_uncertainties"]
        else:
            uncertainties = [
                math.sqrt(block["source_covariance_matrix"][index][index])
                for index in range(len(block["source_parameter_ids"]))
            ]
        for parameter_id, unit, uncertainty in zip(
            block["source_parameter_ids"], block["source_parameter_units"], uncertainties,
        ):
            evidence_records.append({
                "evidence_record_id": f"SYNTHETIC-{block['source_id']}-{parameter_id}",
                "source_id": block["source_id"],
                "source_parameter_id": parameter_id,
                "evidence_type": "OTHER_TRACEABLE_EVIDENCE",
                "evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-uncertainty-evidence",
                "document_locator": f"synthetic-record:{block['source_id']}:{parameter_id}",
                "unit": unit,
                "reported_uncertainty": uncertainty,
                "reported_uncertainty_kind": "STANDARD_UNCERTAINTY",
                "coverage_factor": None,
                "distribution_model": None,
                "distribution_assumption_evidence_reference": None,
                "assessed_by": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
                "assessed_on": "2026-12-24",
            })
    mean_correction_evidence_records = []
    for block in source_model["source_blocks"]:
        for parameter_id, unit, mean in zip(
            block["source_parameter_ids"], block["source_parameter_units"], block["source_mean_vector"],
        ):
            mean_value = float(mean)
            mapped_effect = mapped_parameters.get((block["source_id"], parameter_id))
            correction_mapped = mapped_effect is not None
            correction_event_id = mapped_effect.get("correction_event_id") if mapped_effect else None
            mean_correction_evidence_records.append({
                "mean_evidence_record_id": f"SYNTHETIC-MEAN-{block['source_id']}-{parameter_id}",
                "source_id": block["source_id"],
                "source_parameter_id": parameter_id,
                "reported_source_mean": mean_value,
                "unit": unit,
                "mean_semantics": (
                    "ZERO_MEAN_SUPPORTED" if mean_value == 0.0 else
                    "RESIDUAL_BIAS_AFTER_CORRECTION" if correction_mapped else
                    "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL"
                ),
                "correction_applied": correction_mapped,
                "correction_event_id": correction_event_id,
                "correction_record_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#correction-{correction_event_id}" if correction_mapped else None,
                "mean_model_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-source-mean-model",
                "double_counting_assessment_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-double-counting-assessment",
                "evidence_type": "OTHER_TRACEABLE_EVIDENCE",
                "evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-mean-evidence",
                "document_locator": f"synthetic-mean:{block['source_id']}:{parameter_id}",
                "assessed_by": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
                "assessed_on": "2026-12-24",
            })
    covariance_evidence_records = []
    for block in source_model["source_blocks"]:
        if block["within_block_relationship"] != "FULL_COVARIANCE_MATRIX":
            continue
        matrix = block["source_covariance_matrix"]
        parameter_ids = block["source_parameter_ids"]
        parameter_units = block["source_parameter_units"]
        for row in range(len(parameter_ids)):
            for column in range(row + 1, len(parameter_ids)):
                value = float(matrix[row][column])
                covariance_evidence_records.append({
                    "covariance_evidence_record_id": f"SYNTHETIC-COV-{block['source_id']}-{parameter_ids[row]}-{parameter_ids[column]}",
                    "source_id": block["source_id"],
                    "source_parameter_id_a": parameter_ids[row],
                    "source_parameter_id_b": parameter_ids[column],
                    "reported_covariance": value,
                    "covariance_relationship": "ZERO_COVARIANCE_SUPPORTED" if value == 0.0 else "NONZERO_COVARIANCE_MODELLED",
                    "unit": f"{parameter_units[row]}*{parameter_units[column]}",
                    "evidence_type": "OTHER_TRACEABLE_EVIDENCE",
                    "evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-covariance-evidence",
                    "document_locator": f"synthetic-covariance:{block['source_id']}:{row}:{column}",
                    "covariance_basis_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{block['source_id']}-covariance-basis",
                    "assessed_by": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
                    "assessed_on": "2026-12-24",
                })
    sensitivity_evidence_records = []
    for block in source_model["source_blocks"]:
        for effect in block["effects"]:
            for parameter_id, coefficient, unit in zip(
                block["source_parameter_ids"],
                effect["sensitivity_coefficients"],
                effect["sensitivity_coefficient_units"],
            ):
                sensitivity_evidence_records.append({
                    "sensitivity_evidence_record_id": f"SYNTHETIC-SENS-{block['source_id']}-{effect['target_parameter']}-{parameter_id}",
                    "source_id": block["source_id"],
                    "target_parameter": effect["target_parameter"],
                    "source_parameter_id": parameter_id,
                    "reported_sensitivity_coefficient": float(coefficient),
                    "coefficient_relationship": "ZERO_SENSITIVITY_SUPPORTED" if float(coefficient) == 0.0 else "NONZERO_SENSITIVITY_MODELLED",
                    "unit": unit,
                    "evidence_type": "OTHER_TRACEABLE_EVIDENCE",
                    "evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-sensitivity-evidence",
                    "document_locator": f"synthetic-sensitivity:{block['source_id']}:{effect['target_parameter']}:{parameter_id}",
                    "sensitivity_basis_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{block['source_id']}-sensitivity-basis",
                    "assessed_by": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
                    "assessed_on": "2026-12-24",
                })
    return {
        "schema": "tr24x5_v3_uncertainty_evidence_batch_v1",
        "source_model_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-joint-source-model",
        "source_model_sha256": _source_model_sha256(source_model),
        "review_authority": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
        "evidence_records": evidence_records,
        "mean_correction_evidence_records": mean_correction_evidence_records,
        "covariance_evidence_records": covariance_evidence_records,
        "sensitivity_evidence_records": sensitivity_evidence_records,
    }


def _refresh_uncertainty_evidence_batch(evaluation):
    source_model = evaluation["uncertainty_source_model"]
    batch = evaluation["uncertainty_evidence_batch"]
    batch["source_model_sha256"] = _source_model_sha256(source_model)
    batch["mean_correction_evidence_records"] = []
    mapped_parameters = {
        (effect["source_block_id"], parameter_id): effect
        for effect in evaluation.get("systematic_source_register", {}).get("systematic_effects", [])
        for parameter_id in effect.get("correction_source_parameter_ids", [])
    }
    for block in source_model["source_blocks"]:
        for parameter_id, unit, mean in zip(
            block["source_parameter_ids"], block["source_parameter_units"], block["source_mean_vector"],
        ):
            mean_value = float(mean)
            mapped_effect = mapped_parameters.get((block["source_id"], parameter_id))
            correction_mapped = mapped_effect is not None
            correction_event_id = mapped_effect.get("correction_event_id") if mapped_effect else None
            batch["mean_correction_evidence_records"].append({
                "mean_evidence_record_id": f"SYNTHETIC-MEAN-{block['source_id']}-{parameter_id}",
                "source_id": block["source_id"],
                "source_parameter_id": parameter_id,
                "reported_source_mean": mean_value,
                "unit": unit,
                "mean_semantics": (
                    "ZERO_MEAN_SUPPORTED" if mean_value == 0.0 else
                    "RESIDUAL_BIAS_AFTER_CORRECTION" if correction_mapped else
                    "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL"
                ),
                "correction_applied": correction_mapped,
                "correction_event_id": correction_event_id,
                "correction_record_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#correction-{correction_event_id}" if correction_mapped else None,
                "mean_model_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-source-mean-model",
                "double_counting_assessment_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-double-counting-assessment",
                "evidence_type": "OTHER_TRACEABLE_EVIDENCE",
                "evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-mean-evidence",
                "document_locator": f"synthetic-mean:{block['source_id']}:{parameter_id}",
                "assessed_by": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
                "assessed_on": "2026-12-24",
            })
    records = {
        (record["source_id"], record["source_parameter_id"]): record
        for record in batch["evidence_records"]
    }
    for block in source_model["source_blocks"]:
        if block["within_block_relationship"] == "INDEPENDENT_SOURCE_PARAMETERS":
            values = block.get("source_standard_uncertainties")
            if not isinstance(values, list) or len(values) != len(block["source_parameter_ids"]):
                continue
        elif block["within_block_relationship"] == "FULL_COVARIANCE_MATRIX":
            matrix = block.get("source_covariance_matrix")
            if not isinstance(matrix, list) or len(matrix) != len(block["source_parameter_ids"]):
                continue
            values = [math.sqrt(matrix[i][i]) if isinstance(matrix[i][i], (int, float)) and matrix[i][i] > 0 else None for i in range(len(matrix))]
        else:
            continue
        for parameter_id, value in zip(block["source_parameter_ids"], values):
            record = records.get((block["source_id"], parameter_id))
            if record is not None and value is not None:
                record["reported_uncertainty"] = value
                record["unit"] = block["source_parameter_units"][block["source_parameter_ids"].index(parameter_id)]
    batch["covariance_evidence_records"] = []
    for block in source_model["source_blocks"]:
        if block["within_block_relationship"] != "FULL_COVARIANCE_MATRIX":
            continue
        matrix = block.get("source_covariance_matrix")
        if not isinstance(matrix, list) or len(matrix) != len(block["source_parameter_ids"]):
            continue
        parameter_ids = block["source_parameter_ids"]
        parameter_units = block["source_parameter_units"]
        for row in range(len(parameter_ids)):
            for column in range(row + 1, len(parameter_ids)):
                value = matrix[row][column]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                    continue
                batch["covariance_evidence_records"].append({
                    "covariance_evidence_record_id": f"SYNTHETIC-COV-{block['source_id']}-{parameter_ids[row]}-{parameter_ids[column]}",
                    "source_id": block["source_id"],
                    "source_parameter_id_a": parameter_ids[row],
                    "source_parameter_id_b": parameter_ids[column],
                    "reported_covariance": float(value),
                    "covariance_relationship": "ZERO_COVARIANCE_SUPPORTED" if float(value) == 0.0 else "NONZERO_COVARIANCE_MODELLED",
                    "unit": f"{parameter_units[row]}*{parameter_units[column]}",
                    "evidence_type": "OTHER_TRACEABLE_EVIDENCE",
                    "evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-covariance-evidence",
                    "document_locator": f"synthetic-covariance:{block['source_id']}:{row}:{column}",
                    "covariance_basis_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{block['source_id']}-covariance-basis",
                    "assessed_by": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
                    "assessed_on": "2026-12-24",
                })
    batch["sensitivity_evidence_records"] = []
    for block in source_model["source_blocks"]:
        for effect in block.get("effects", []):
            for parameter_id, coefficient, unit in zip(
                block["source_parameter_ids"], effect["sensitivity_coefficients"], effect["sensitivity_coefficient_units"],
            ):
                if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)) or not math.isfinite(float(coefficient)):
                    continue
                batch["sensitivity_evidence_records"].append({
                    "sensitivity_evidence_record_id": f"SYNTHETIC-SENS-{block['source_id']}-{effect['target_parameter']}-{parameter_id}",
                    "source_id": block["source_id"],
                    "target_parameter": effect["target_parameter"],
                    "source_parameter_id": parameter_id,
                    "reported_sensitivity_coefficient": float(coefficient),
                    "coefficient_relationship": "ZERO_SENSITIVITY_SUPPORTED" if float(coefficient) == 0.0 else "NONZERO_SENSITIVITY_MODELLED",
                    "unit": unit,
                    "evidence_type": "OTHER_TRACEABLE_EVIDENCE",
                    "evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-sensitivity-evidence",
                    "document_locator": f"synthetic-sensitivity:{block['source_id']}:{effect['target_parameter']}:{parameter_id}",
                    "sensitivity_basis_reference": f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{block['source_id']}-sensitivity-basis",
                    "assessed_by": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
                    "assessed_on": "2026-12-24",
                })


def _synthetic_uncertainty_evaluation(audit, point_ids, coordinate_standard_uncertainty_mm=0.0015):
    sigma = coordinate_standard_uncertainty_mm
    target_order = audit._registration_covariance_parameter_order(point_ids)

    def identity_effects(prefix, target_names, units):
        dimension = len(target_names)
        result = []
        for index, target in enumerate(target_names):
            coefficients = [0.0] * dimension
            coefficients[index] = 1.0
            result.append({
                "target_parameter": target,
                "sensitivity_coefficients": coefficients,
                "sensitivity_coefficient_units": [
                    f"{target.rsplit('_', 1)[-1]}/{unit}" for unit in units
                ],
            })
        return result

    local_targets = [f"local:{point_id}:{axis}_mm" for point_id in point_ids for axis in ("X", "Y", "Z")]
    global_targets = [f"portal_global:{point_id}:{axis}_mm" for point_id in point_ids for axis in ("X", "Y", "Z")]
    local_ids = [f"local_noise_{point_id}_{axis}" for point_id in point_ids for axis in ("X", "Y", "Z")]
    global_ids = [f"global_noise_{point_id}_{axis}" for point_id in point_ids for axis in ("X", "Y", "Z")]
    local_dimension = len(local_targets)
    global_dimension = len(global_targets)
    local_standard_uncertainties = [sigma] * local_dimension
    global_standard_uncertainties = [sigma] * global_dimension

    shared_ids = [f"shared_datum_reference_{point_id}_X" for point_id in point_ids]
    shared_standard_uncertainties = [0.5 * sigma] * len(point_ids)
    shared_effects = []
    for index, point_id in enumerate(point_ids):
        coefficients = [0.0] * len(point_ids)
        coefficients[index] = 1.0
        shared_effects.extend([
            {
                "target_parameter": f"local:{point_id}:X_mm",
                "sensitivity_coefficients": coefficients,
                "sensitivity_coefficient_units": ["mm/mm"] * len(point_ids),
            },
            {
                "target_parameter": f"portal_global:{point_id}:X_mm",
                "sensitivity_coefficients": coefficients,
                "sensitivity_coefficient_units": ["mm/mm"] * len(point_ids),
            },
        ])

    transform_ids = ["rotation_X", "rotation_Y", "rotation_Z", "translation_X", "translation_Y", "translation_Z"]
    transform_units = ["rad", "rad", "rad", "mm", "mm", "mm"]
    transform_targets = [
        "transform_rotation_global:X_rad", "transform_rotation_global:Y_rad", "transform_rotation_global:Z_rad",
        "transform_translation_global:X_mm", "transform_translation_global:Y_mm", "transform_translation_global:Z_mm",
    ]
    transform_sigmas = [1e-5, 1e-5, 1e-5, 0.0005, 0.0005, 0.0005]

    blocks = [
        _synthetic_source_block(
            "local-point-noise", "POINT_COORDINATE_NOISE", local_ids, ["mm"] * local_dimension,
            None, identity_effects("local", local_targets, ["mm"] * local_dimension),
            standard_uncertainties=local_standard_uncertainties,
        ),
        _synthetic_source_block(
            "portal-point-noise", "POINT_COORDINATE_NOISE", global_ids, ["mm"] * global_dimension,
            None, identity_effects("portal", global_targets, ["mm"] * global_dimension),
            standard_uncertainties=global_standard_uncertainties,
        ),
        _synthetic_source_block(
            "shared-datum-reference", "COMMON_DATUM_REFERENCE", shared_ids, ["mm"] * len(point_ids),
            None, shared_effects, standard_uncertainties=shared_standard_uncertainties,
        ),
        _synthetic_source_block(
            "rigid-transform-parameters", "TRANSFORM_PARAMETER_ESTIMATION", transform_ids,
            transform_units, None,
            identity_effects("transform", transform_targets, transform_units),
            standard_uncertainties=transform_sigmas,
        ),
    ]
    source_model = {
        "schema": "tr24x5_v3_registration_uncertainty_source_model_v1",
        "model_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-joint-source-model",
        "review_authority": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
        "between_block_relationship": "INDEPENDENT_SOURCE_BLOCKS",
        "between_block_independence_evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#synthetic-block-independence",
        "source_blocks": blocks,
        "zero_uncertainty_target_parameters": [],
    }
    systematic_register = _synthetic_systematic_register(source_model, point_ids)
    return {
        "evaluation_method": "MONTE_CARLO",
        "distribution": "MULTIVARIATE_NORMAL",
        "decision_rule_source_reference": "JCGM 106:2012 section 8.3.2 (synthetic test fixture)",
        "coverage_probability": 0.95,
        "coverage_scope": "JOINT_MAX_RESIDUAL_ALL_REGISTRATION_POINTS",
        "decision_rule": "JOINT_MAXIMUM_RESIDUAL_UPPER_COVERAGE_LIMIT_WITHIN_TOLERANCE",
        "sample_count": 10000,
        "random_seed": 20261224,
        "quantile_confidence_level": 0.95,
        "uncertainty_source_model": source_model,
        "systematic_source_register": systematic_register,
        "uncertainty_evidence_batch": _synthetic_uncertainty_evidence_batch(source_model, systematic_register),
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
        "access_registration_point_local_measurement_id_sets",
        "access_registration_point_portal_global_measurement_id_sets",
        "access_registration_point_repeatability_covariance_candidates",
        "access_registration_repeatability_covariance_candidate_count",
        "access_registration_repeatability_covariance_source_model_status",
        "access_registration_cross_frame_repeatability_status",
        "access_registration_paired_cross_frame_repeatability_status",
        "access_registration_paired_cross_frame_repeatability_campaign_id",
        "access_registration_paired_cross_frame_repeatability_pairing_method",
        "access_registration_paired_cross_frame_repeatability_approved_protocol_reference",
        "access_registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference",
        "access_registration_paired_cross_frame_repeatability_pairing_evidence_reference",
        "access_registration_paired_cross_frame_repeatability_independence_evidence_reference",
        "access_registration_paired_cross_frame_repeatability_protocol_approved_by",
        "access_registration_paired_cross_frame_repeatability_protocol_approved_at",
        "access_registration_paired_cross_frame_repeatability_first_acquisition_started_at",
        "access_registration_paired_cross_frame_repeatability_pair_count",
        "access_registration_paired_cross_frame_repeatability_covariance_rank",
        "access_registration_paired_cross_frame_repeatability_covariance_rank_upper_bound",
        "access_registration_paired_cross_frame_repeatability_covariance_rank_deficiency",
        "access_registration_paired_cross_frame_repeatability_covariance_rank_review_status",
        "access_registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank",
        "access_registration_paired_cross_frame_repeatability_covariance_condition_number",
        "access_registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2",
        "access_registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2",
        "access_registration_paired_cross_frame_repeatability_shared_component_ids",
        "access_registration_paired_cross_frame_repeatability_cross_covariance_mm2",
        "access_registration_paired_cross_frame_repeatability_stationarity_diagnostic_status",
        "access_registration_paired_cross_frame_repeatability_trend_diagnostics",
        "access_registration_paired_cross_frame_repeatability_loo_sensitivity_status",
        "access_registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change",
        "access_registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id",
        "access_registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change",
        "access_registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id",
        "access_registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count",
        "access_registration_paired_cross_frame_repeatability_sample_count_sensitivity_status",
        "access_registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank",
        "access_registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change",
        "access_registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change",
        "access_registration_paired_cross_frame_repeatability_bootstrap_status",
        "access_registration_paired_cross_frame_repeatability_bootstrap_replicate_count",
        "access_registration_paired_cross_frame_repeatability_bootstrap_confidence_level",
        "access_registration_paired_cross_frame_repeatability_bootstrap_diagnostics",
        "access_registration_paired_cross_frame_repeatability_acquisition_context_status",
        "access_registration_paired_cross_frame_repeatability_acquisition_context_diagnostics",
        "access_registration_paired_cross_frame_repeatability_change_point_status",
        "access_registration_paired_cross_frame_repeatability_change_point_diagnostics",
        "access_registration_paired_cross_frame_repeatability_sequential_dependence_status",
        "access_registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics",
        "obstruction_registration_paired_cross_frame_repeatability_status",
        "obstruction_registration_paired_cross_frame_repeatability_campaign_id",
        "obstruction_registration_paired_cross_frame_repeatability_pairing_method",
        "obstruction_registration_paired_cross_frame_repeatability_approved_protocol_reference",
        "obstruction_registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference",
        "obstruction_registration_paired_cross_frame_repeatability_pairing_evidence_reference",
        "obstruction_registration_paired_cross_frame_repeatability_independence_evidence_reference",
        "obstruction_registration_paired_cross_frame_repeatability_protocol_approved_by",
        "obstruction_registration_paired_cross_frame_repeatability_protocol_approved_at",
        "obstruction_registration_paired_cross_frame_repeatability_first_acquisition_started_at",
        "obstruction_registration_paired_cross_frame_repeatability_pair_count",
        "obstruction_registration_paired_cross_frame_repeatability_covariance_rank",
        "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_upper_bound",
        "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_deficiency",
        "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_review_status",
        "obstruction_registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank",
        "obstruction_registration_paired_cross_frame_repeatability_covariance_condition_number",
        "obstruction_registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2",
        "obstruction_registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2",
        "obstruction_registration_paired_cross_frame_repeatability_shared_component_ids",
        "obstruction_registration_paired_cross_frame_repeatability_cross_covariance_mm2",
        "obstruction_registration_paired_cross_frame_repeatability_stationarity_diagnostic_status",
        "obstruction_registration_paired_cross_frame_repeatability_trend_diagnostics",
        "obstruction_registration_paired_cross_frame_repeatability_loo_sensitivity_status",
        "obstruction_registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change",
        "obstruction_registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id",
        "obstruction_registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change",
        "obstruction_registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id",
        "obstruction_registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count",
        "obstruction_registration_paired_cross_frame_repeatability_sample_count_sensitivity_status",
        "obstruction_registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank",
        "obstruction_registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change",
        "obstruction_registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change",
        "obstruction_registration_paired_cross_frame_repeatability_bootstrap_status",
        "obstruction_registration_paired_cross_frame_repeatability_bootstrap_replicate_count",
        "obstruction_registration_paired_cross_frame_repeatability_bootstrap_confidence_level",
        "obstruction_registration_paired_cross_frame_repeatability_bootstrap_diagnostics",
        "obstruction_registration_paired_cross_frame_repeatability_acquisition_context_status",
        "obstruction_registration_paired_cross_frame_repeatability_acquisition_context_diagnostics",
        "obstruction_registration_paired_cross_frame_repeatability_change_point_status",
        "obstruction_registration_paired_cross_frame_repeatability_change_point_diagnostics",
        "access_registration_cross_frame_repeatability_source_model_sha256",
        "access_registration_cross_frame_repeatability_relationship_counts",
        "access_registration_repeatability_component_accounting_status",
        "access_registration_repeatability_component_overlap_count",
        "access_registration_repeatability_component_overlap_ids",
        "access_registration_point_count",
        "access_registration_max_residual_mm", "access_registration_rms_residual_mm",
        "access_registration_tolerance_mm", "access_registration_evidence_reference",
        "access_registration_authority", "access_registration_tolerance_source_reference",
        "access_registration_point_ids", "access_registration_point_residuals_mm",
        "access_registration_uncertainty_evaluation_status",
        "access_registration_uncertainty_evaluation_method",
        "access_registration_uncertainty_distribution",
        "access_registration_uncertainty_model_reference",
        "access_registration_uncertainty_source_model_status",
        "access_registration_uncertainty_between_block_relationship",
        "access_registration_uncertainty_between_block_independence_evidence_reference",
        "access_registration_uncertainty_source_block_count",
        "access_registration_uncertainty_source_parameter_count",
        "access_registration_uncertainty_effect_count",
        "access_registration_uncertainty_zero_uncertainty_target_count",
        "access_registration_uncertainty_source_ids",
        "access_registration_uncertainty_source_blocks_summary",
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
    assert rows[0]["access_registration_repeatability_covariance_candidate_count"] == "0"
    assert rows[0]["access_registration_repeatability_covariance_source_model_status"] == "NOT_AVAILABLE_SINGLE_OBSERVATIONS_OR_NO_REPEATABILITY_DATA"
    assert rows[0]["access_registration_paired_cross_frame_repeatability_status"] == "NOT_PROVIDED_NO_PAIRED_CROSS_FRAME_CAMPAIGN"
    assert rows[0]["access_registration_paired_cross_frame_repeatability_pair_count"] == "0"
    assert rows[0]["access_registration_paired_cross_frame_repeatability_trend_diagnostics"] == "[]"
    assert rows[0]["access_registration_paired_cross_frame_repeatability_loo_sensitivity_status"] == ""
    assert rows[0]["access_registration_paired_cross_frame_repeatability_sample_count_sensitivity_status"] == ""
    assert rows[0]["access_registration_paired_cross_frame_repeatability_bootstrap_status"] == ""
    assert rows[0]["access_registration_paired_cross_frame_repeatability_bootstrap_diagnostics"] == "null"
    assert rows[0]["access_registration_paired_cross_frame_repeatability_acquisition_context_status"] == ""
    assert rows[0]["access_registration_paired_cross_frame_repeatability_acquisition_context_diagnostics"] == "null"
    assert rows[0]["access_registration_paired_cross_frame_repeatability_change_point_status"] == ""
    assert rows[0]["access_registration_paired_cross_frame_repeatability_change_point_diagnostics"] == "null"
    assert rows[0]["access_registration_paired_cross_frame_repeatability_sequential_dependence_status"] == ""
    assert rows[0]["access_registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics"] == "null"
    assert rows[0]["obstruction_registration_paired_cross_frame_repeatability_status"] == "NOT_PROVIDED_NO_PAIRED_CROSS_FRAME_CAMPAIGN"
    stored = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    stored_info = stored["architecture_results"][0]["checks"][0]["access_coordinate_transform"]
    assert stored_info["registration_paired_cross_frame_repeatability_status"] == "NOT_PROVIDED_NO_PAIRED_CROSS_FRAME_CAMPAIGN"
    assert stored_info["registration_paired_cross_frame_repeatability_candidate"] is None
    assert rows[0]["access_registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id"] == ""
    assert rows[0]["access_registration_uncertainty_evaluation_status"] == "NOT_REQUIRED_GLOBAL_FRAME"
    assert rows[0]["access_registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"] == ""
    assert rows[0]["access_registration_uncertainty_source_model_status"] == "NOT_REQUIRED_GLOBAL_FRAME"
    assert rows[0]["access_registration_uncertainty_source_blocks_summary"] == "[]"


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


def test_local_registration_requires_complete_systematic_source_register(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_residual_uncertainty_evaluation"].pop("systematic_source_register")
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_systematic_source_register_status"] == "BLOCKED_MISSING_SYSTEMATIC_SOURCE_REGISTER"
    assert info["registration_uncertainty_evaluation_status"] == "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
    assert info["transform_applied"] is False
    assert any("systematic_source_register" in item for item in result["missing_fields"])


def test_systematic_register_digest_must_match_the_uncertainty_source_model(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_residual_uncertainty_evaluation"]["systematic_source_register"]["source_model_sha256"] = "0" * 64
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_systematic_source_register_status"] == "INVALID_SYSTEMATIC_SOURCE_REGISTER"
    assert "ACCESS_REGION_SYSTEMATIC_REGISTER_SOURCE_MODEL_HASH_MISMATCH" in result["issues"]
    assert info["transform_applied"] is False


def test_local_registration_requires_uncertainty_evidence_for_each_source_parameter(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_residual_uncertainty_evaluation"].pop("uncertainty_evidence_batch")
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_uncertainty_evidence_batch_status"] == "BLOCKED_MISSING_UNCERTAINTY_EVIDENCE_BATCH"
    assert info["transform_applied"] is False
    assert any("uncertainty_evidence_batch" in item for item in result["missing_fields"])


def test_evidence_batch_hash_must_match_exact_source_model(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_residual_uncertainty_evaluation"]["uncertainty_evidence_batch"]["source_model_sha256"] = "0" * 64
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_uncertainty_evidence_batch_status"] == "INVALID_UNCERTAINTY_EVIDENCE_BATCH"
    assert "ACCESS_REGION_UNCERTAINTY_EVIDENCE_SOURCE_MODEL_HASH_MISMATCH" in result["issues"]
    assert info["transform_applied"] is False


def test_registration_blocks_when_evidence_uncertainty_disagrees_with_model(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    evaluation["uncertainty_evidence_batch"]["evidence_records"][0]["reported_uncertainty"] *= 1.1
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_uncertainty_evidence_batch_status"] == "INVALID_UNCERTAINTY_EVIDENCE_BATCH"
    assert "ACCESS_REGION_NORMALIZED_EVIDENCE_DOES_NOT_MATCH_SOURCE_MODEL:local-point-noise:local_noise_P1_X" in result["issues"]
    assert info["transform_applied"] is False


def test_local_registration_requires_evidence_for_every_full_covariance_pair(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    block = evaluation["uncertainty_source_model"]["source_blocks"][0]
    standard = block["source_standard_uncertainties"]
    block["within_block_relationship"] = "FULL_COVARIANCE_MATRIX"
    block["within_block_independence_evidence_reference"] = None
    block["source_covariance_matrix"] = [
        [standard[row] ** 2 if row == column else 0.0 for column in range(len(standard))]
        for row in range(len(standard))
    ]
    block["source_standard_uncertainties"] = None
    _refresh_systematic_register_hash(evaluation)
    _refresh_uncertainty_evidence_batch(evaluation)
    assert evaluation["uncertainty_evidence_batch"]["covariance_evidence_records"]
    evaluation["uncertainty_evidence_batch"]["covariance_evidence_records"].pop()
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_uncertainty_evidence_batch_status"] == "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH"
    assert any("covariance_evidence_for_source_parameter_pair" in item for item in result["missing_fields"])
    assert info["transform_applied"] is False


def test_local_registration_requires_evidence_for_each_sensitivity_coefficient(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    records = evaluation["uncertainty_evidence_batch"]["sensitivity_evidence_records"]
    assert records
    records.pop()
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_uncertainty_evidence_batch_status"] == "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH"
    assert any("sensitivity_evidence_for_target_source_pair" in item for item in result["missing_fields"])
    assert info["transform_applied"] is False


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
    shared_block = next(
        block for block in correlated_eval["uncertainty_source_model"]["source_blocks"]
        if block["source_id"] == "shared-datum-reference"
    )
    for point_index in range(4):
        shared_block["source_standard_uncertainties"][point_index] = 0.85 * 0.0015
    _refresh_systematic_register_hash(correlated_eval)
    _refresh_uncertainty_evidence_batch(correlated_eval)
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


def test_non_positive_semidefinite_source_covariance_is_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    local_block = evaluation["uncertainty_source_model"]["source_blocks"][0]
    local_variances = [value ** 2 for value in local_block["source_standard_uncertainties"]]
    local_block["within_block_relationship"] = "FULL_COVARIANCE_MATRIX"
    local_block["within_block_independence_evidence_reference"] = None
    local_block["source_standard_uncertainties"] = None
    local_block["source_covariance_matrix"] = [
        [local_variances[i] if i == j else 0.0 for j in range(len(local_variances))]
        for i in range(len(local_variances))
    ]
    local_block["source_covariance_matrix"][0][1] = 1.0
    local_block["source_covariance_matrix"][1][0] = 1.0
    _refresh_systematic_register_hash(evaluation)
    _refresh_uncertainty_evidence_batch(evaluation)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_REGISTRATION_UNCERTAINTY_SOURCE_BLOCK_0_COVARIANCE_MATRIX_NOT_POSITIVE_SEMIDEFINITE" in result["issues"]
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_unknown_source_effect_target_is_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    block = region["registration_residual_uncertainty_evaluation"]["uncertainty_source_model"]["source_blocks"][0]
    block["effects"][0]["target_parameter"] = "local:P1:UNKNOWN_mm"
    _refresh_systematic_register_hash(region["registration_residual_uncertainty_evaluation"])
    _refresh_uncertainty_evidence_batch(region["registration_residual_uncertainty_evaluation"])
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert any("UNKNOWN_TARGET_PARAMETER:local:P1:UNKNOWN_mm" in issue for issue in result["issues"])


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


def test_missing_source_uncertainty_input_blocks_transform(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["registration_residual_uncertainty_evaluation"]["uncertainty_source_model"]["source_blocks"][0]["source_standard_uncertainties"] = None
    _refresh_systematic_register_hash(region["registration_residual_uncertainty_evaluation"])
    _refresh_uncertainty_evidence_batch(region["registration_residual_uncertainty_evaluation"])
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert result["access_coordinate_transform"]["registration_status"] == "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_systematic_correction_status_conflict_with_mean_evidence_blocks_registration(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    evaluation["systematic_source_register"]["systematic_effects"][0]["correction_status"] = (
        "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL"
    )
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert info["registration_systematic_correction_mean_link_status"] == "INVALID_SYSTEMATIC_CORRECTION_MEAN_LINK"
    assert any("SYSTEMATIC_CORRECTION_APPLIED_STATE_MISMATCH" in item for item in result["issues"])
    assert info["transform_applied"] is False


def test_nonzero_input_corrections_are_propagated_into_the_residual_distribution(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    baseline = audit.audit_check(check | {"access_region": region}, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    transform_block = next(
        block for block in evaluation["uncertainty_source_model"]["source_blocks"]
        if block["source_id"] == "rigid-transform-parameters"
    )
    transform_block["source_mean_vector"][3] = 0.006  # translation_X, in mm
    _refresh_systematic_register_hash(evaluation)
    _refresh_uncertainty_evidence_batch(evaluation)
    corrected = audit.audit_check(check | {"access_region": region}, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    assert corrected > baseline


def test_singular_positive_semidefinite_source_covariance_is_accepted(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local_block = region["registration_residual_uncertainty_evaluation"]["uncertainty_source_model"]["source_blocks"][0]
    variances = [value ** 2 for value in local_block["source_standard_uncertainties"]]
    covariance = [[variances[i] if i == j else 0.0 for j in range(len(variances))] for i in range(len(variances))]
    variance = covariance[0][0]
    covariance[0][1] = variance
    covariance[1][0] = variance
    local_block["within_block_relationship"] = "FULL_COVARIANCE_MATRIX"
    local_block["within_block_independence_evidence_reference"] = None
    local_block["source_standard_uncertainties"] = None
    local_block["source_covariance_matrix"] = covariance
    _refresh_systematic_register_hash(region["registration_residual_uncertainty_evaluation"])
    _refresh_uncertainty_evidence_batch(region["registration_residual_uncertainty_evaluation"])
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["access_coordinate_transform"]["registration_uncertainty_evaluation_status"] == "EVALUATED_REVIEW_REQUIRED"
    info = result["access_coordinate_transform"]
    expected_covariance_terms = len(local_block["source_parameter_ids"]) * (len(local_block["source_parameter_ids"]) - 1) // 2
    assert info["registration_uncertainty_evidence_covariance_record_count"] == expected_covariance_terms
    assert info["registration_uncertainty_evidence_normalized_covariance_record_count"] == expected_covariance_terms
    assert info["registration_uncertainty_evidence_zero_covariance_count"] == expected_covariance_terms - 1
    assert info["registration_uncertainty_evidence_nonzero_covariance_count"] == 1


def test_zero_source_variance_is_rejected(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    local_block = evaluation["uncertainty_source_model"]["source_blocks"][0]
    local_block["source_standard_uncertainties"] = [0.0] * len(local_block["source_standard_uncertainties"])
    _refresh_systematic_register_hash(evaluation)
    _refresh_uncertainty_evidence_batch(evaluation)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert "ACCESS_REGION_REGISTRATION_UNCERTAINTY_SOURCE_BLOCK_0_SOURCE_STANDARD_UNCERTAINTIES_ZERO_SOURCE_VARIANCE" in result["issues"]


def test_rotation_parameter_uncertainty_contributes_to_residual_coverage(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    baseline = audit.audit_check(check | {"access_region": region}, "A", 0)["access_coordinate_transform"][
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"
    ]
    transform_block = next(
        block for block in evaluation["uncertainty_source_model"]["source_blocks"]
        if block["source_id"] == "rigid-transform-parameters"
    )
    transform_block["source_standard_uncertainties"][0] = 5e-4
    _refresh_systematic_register_hash(evaluation)
    _refresh_uncertainty_evidence_batch(evaluation)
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
    assert result["access_coordinate_transform"]["registration_uncertainty_source_model_status"] == "BLOCKED_MISSING_SOURCE_MODEL"


def test_validation_only_repeatability_candidate_reports_component_overlap_without_adding_variance(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    source_block = evaluation["uncertainty_source_model"]["source_blocks"][0]
    overlap_component = source_block["source_parameter_random_component_ids"][0][0]
    evaluation["joint_datum_repeatability_candidate"] = {
        "campaign_id": "SYNTHETIC-REPEATABILITY-CAMPAIGN-001",
        "repeatability_component_ids": [overlap_component, "SYNTHETIC-UNMODELLED-REPEATABILITY-COMPONENT"],
        "component_scope_evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#repeatability-scope",
        "candidate_use": "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION",
        "promoted_source_block_id": None,
        "promotion_status": "CANDIDATE_REQUIRES_METROLOGIST_REVIEW",
    }
    _refresh_systematic_register_hash(evaluation)
    _refresh_uncertainty_evidence_batch(evaluation)
    result = audit.audit_check(check | {"access_region": region}, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_repeatability_component_accounting_status"] == "REPEATABILITY_VALIDATION_ONLY_OVERLAP_REVIEW_REQUIRED"
    assert info["registration_repeatability_component_overlap_count"] == 1
    assert info["registration_repeatability_component_overlap_ids"] == [overlap_component]
    assert info["registration_repeatability_component_candidate_use"] == "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION"


def test_repeatability_component_duplicate_in_independent_blocks_blocks_registration(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    evaluation = region["registration_residual_uncertainty_evaluation"]
    source_model = evaluation["uncertainty_source_model"]
    duplicate_component = source_model["source_blocks"][0]["source_parameter_random_component_ids"][0][0]
    source_model["source_blocks"][1]["source_parameter_random_component_ids"][0][0] = duplicate_component
    evaluation["joint_datum_repeatability_candidate"] = {
        "campaign_id": "SYNTHETIC-REPEATABILITY-CAMPAIGN-002",
        "repeatability_component_ids": [duplicate_component],
        "component_scope_evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#repeatability-scope",
        "candidate_use": "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION",
        "promoted_source_block_id": None,
        "promotion_status": "CANDIDATE_REQUIRES_METROLOGIST_REVIEW",
    }
    _refresh_systematic_register_hash(evaluation)
    _refresh_uncertainty_evidence_batch(evaluation)
    result = audit.audit_check(check | {"access_region": region}, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_repeatability_component_accounting_status"] == "INVALID_REPEATABILITY_COMPONENT_ACCOUNTING"
    assert any("RANDOM_COMPONENT_MAPPED_TO_MULTIPLE_SOURCE_PARAMETERS" in item for item in result["issues"])
    assert info["transform_applied"] is False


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
    assert info["registration_uncertainty_source_model_status"] == "BUILT_REVIEW_REQUIRED"
    assert info["registration_systematic_source_register_status"] == "SYSTEMATIC_SOURCE_REGISTER_REVIEW_REQUIRED"
    assert info["registration_systematic_correction_mean_link_status"] == "SYSTEMATIC_CORRECTION_MEAN_LINK_REVIEW_REQUIRED"
    assert info["registration_systematic_correction_mean_link_count"] == 10
    assert info["registration_systematic_source_register_correction_event_count"] == 2
    assert info["registration_systematic_correction_mean_event_count"] == 2
    assert info["registration_systematic_correction_mean_applied_record_count"] == 2
    assert info["registration_systematic_correction_mean_record_reuse_count"] == 0
    assert info["registration_systematic_unlinked_nonzero_mean_count"] == 0
    assert info["registration_systematic_correction_mean_links"][0]["correction_record_reference"].endswith("#correction-SYNTHETIC-CORRECTION-EVENT-DATUM")
    assert info["registration_systematic_correction_mean_links"][0]["double_counting_assessment_reference"].endswith("#synthetic-double-counting-assessment")
    assert info["registration_uncertainty_evidence_batch_status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert info["registration_uncertainty_evidence_record_count"] == info["registration_uncertainty_source_parameter_count"]
    assert info["registration_uncertainty_evidence_normalized_record_count"] == info["registration_uncertainty_source_parameter_count"]
    assert info["registration_uncertainty_mean_evidence_record_count"] == info["registration_uncertainty_source_parameter_count"]
    assert info["registration_uncertainty_mean_evidence_normalized_record_count"] == info["registration_uncertainty_source_parameter_count"]
    assert info["registration_uncertainty_zero_mean_evidence_count"] > 0
    assert len(info["registration_uncertainty_normalized_mean_evidence_records"]) == info["registration_uncertainty_source_parameter_count"]
    assert len(info["registration_uncertainty_evidence_batch_sha256"]) == 64
    assert info["registration_uncertainty_evidence_expanded_conversion_count"] == 0
    assert info["registration_uncertainty_evidence_covariance_record_count"] == 0
    assert info["registration_uncertainty_evidence_normalized_covariance_record_count"] == 0
    assert info["registration_uncertainty_normalized_covariance_records"] == []
    assert info["registration_uncertainty_sensitivity_evidence_record_count"] > 0
    assert info["registration_uncertainty_normalized_sensitivity_evidence_record_count"] == info["registration_uncertainty_sensitivity_evidence_record_count"]
    assert info["registration_uncertainty_zero_sensitivity_evidence_count"] > 0
    assert info["registration_uncertainty_nonzero_sensitivity_evidence_count"] > 0
    assert info["registration_systematic_source_register_effect_count"] == 2
    assert info["registration_systematic_source_register_physical_source_count"] == 4
    assert len(info["registration_systematic_source_register_sha256"]) == 64
    assert set(info["registration_systematic_source_register_registered_block_ids"]) == {
        "shared-datum-reference", "rigid-transform-parameters",
    }
    assert set(info["registration_systematic_source_register_excluded_block_ids"]) == {
        "local-point-noise", "portal-point-noise",
    }
    assert info["registration_uncertainty_source_model_schema"] == "tr24x5_v3_registration_uncertainty_source_model_v1"
    assert len(info["registration_uncertainty_source_model_sha256"]) == 64
    assert info["registration_uncertainty_source_block_count"] == 4
    assert info["registration_uncertainty_source_parameter_count"] == 34
    assert info["registration_uncertainty_zero_uncertainty_target_count"] == 0
    assert len(info["registration_uncertainty_source_blocks_summary"]) == 4
    assert info["registration_uncertainty_source_blocks_summary"][0]["source_reference"].endswith("#local-point-noise-source")
    assert info["registration_uncertainty_source_blocks_summary"][0]["distribution"] == "MULTIVARIATE_NORMAL"
    assert info["registration_uncertainty_source_blocks_summary"][0]["source_parameter_ids"]
    assert info["registration_uncertainty_source_blocks_summary"][0]["source_parameter_units"]
    assert info["registration_uncertainty_source_blocks_summary"][0]["effect_targets"]
    assert info["registration_uncertainty_source_blocks_summary"][0]["within_block_independence_evidence_reference"].endswith("#local-point-noise-within-block-independence")
    assert 0.0 < info["registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"] < 0.02
    assert info["registration_uncertainty_quantile_confidence_level"] == 0.95
    residual_record = info["registration_point_residuals_mm"][0]
    assert residual_record["point_id"] == "P1"
    assert residual_record["local_measurement_id"] == "TEST-LOCAL-001-P1"
    assert residual_record["portal_global_measurement_id"] == "TEST-PORTAL-001-P1"
    assert residual_record["local_measurement_ids"] == ["TEST-LOCAL-001-P1"]
    assert residual_record["portal_global_measurement_ids"] == ["TEST-PORTAL-001-P1"]
    assert residual_record["local_coordinate_estimator"] == "SINGLE_OBSERVATION"
    assert residual_record["portal_global_coordinate_estimator"] == "SINGLE_OBSERVATION"
    assert residual_record["repeatability_covariance_candidates"]["local"]["arithmetic_mean_covariance_mm2"] is None
    assert residual_record["residual_mm"] == 0.0
    assert info["registration_repeatability_covariance_candidate_count"] == 0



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
    assert any("REPEATED_MEASUREMENTS_REQUIRE_DECLARED_ARITHMETIC_MEAN:P1:PORTAL_DATUM_A" in item for item in result["issues"])


def test_repeated_registration_measurements_use_only_declared_arithmetic_mean(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    offsets = ([0.0, 0.0, 0.0], [0.01, 0.02, 0.03], [-0.01, -0.02, -0.03])
    repeatability_components_by_frame = {}
    for frame in ("local", "portal"):
        batch, path = _read_batch(audit, region, frame)
        original_records = list(batch["measurements"])
        repeated_records = []
        for original in original_records:
            for repeat_index, offset in enumerate(offsets, start=1):
                record = dict(original)
                record["measurement_id"] = f"{original['measurement_id']}-R{repeat_index}"
                record["xyz_mm"] = [
                    original["xyz_mm"][axis] + offset[axis] for axis in range(3)
                ]
                repeated_records.append(record)
        batch["measurements"] = repeated_records
        batch["acceptance_criteria"]["minimum_repetitions_per_point"] = 3
        batch["repeatability_component_ids"] = [
                f"OBSERVED-REPEATABILITY:{'LOCAL' if frame == 'local' else 'PORTAL_GLOBAL'}:{'local' if frame == 'local' else 'global'}_noise_{point_id}_{axis}"
            for point_id in ("P1", "P2", "P3", "P4") for axis in ("X", "Y", "Z")
        ]
        batch["repeatability_component_scope_evidence_reference"] = (
            f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{frame}-repeatability-component-scope"
        )
        batch["survey_metadata"]["station_or_setup_id"] = "SYNTHETIC-TRACKER-STATION-01"
        batch["survey_metadata"]["station_or_setup_evidence_reference"] = (
            "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#shared-tracker-station"
        )
        repeatability_components_by_frame[frame] = list(batch["repeatability_component_ids"])
        batch["survey_metadata"]["coordinate_estimator"] = "ARITHMETIC_MEAN"
        batch["survey_metadata"]["coordinate_estimator_evidence_reference"] = (
            "metrology/procedure/coordinate-arithmetic-mean-v1"
        )
        _write_batch(path, batch)
    region["registration_residual_uncertainty_evaluation"]["cross_frame_repeatability_assessments"] = [{
        "assessment_id": "SYNTHETIC-LOCAL-PORTAL-INDEPENDENCE-001",
        "local_component_ids": repeatability_components_by_frame["local"],
        "portal_global_component_ids": repeatability_components_by_frame["portal"],
        "relationship": "INDEPENDENT_COMPONENTS_JUSTIFIED",
        "evidence_reference": "tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#local-portal-repeatability-independence",
        "review_authority": "SYNTHETIC TEST FIXTURE — NOT A REAL METROLOGY REVIEW",
        "assessed_on": "2026-12-24",
        "source_model_sha256": _source_model_sha256(region["registration_residual_uncertainty_evaluation"]["uncertainty_source_model"]),
    }]
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_measurement_quality_status"] == "BOTH_BATCHES_MEET_DECLARED_QUALITY_LIMITS"
    assert info["registration_point_count"] == 4
    assert info["registration_status"] == "REGISTRATION_WITHIN_UNCERTAINTY_GUARDED_TOLERANCE"
    first_residual = info["registration_point_residuals_mm"][0]
    assert first_residual["local_coordinate_estimator"] == "ARITHMETIC_MEAN"
    assert first_residual["portal_global_coordinate_estimator"] == "ARITHMETIC_MEAN"
    assert first_residual["local_measurement_ids"] == [
        "TEST-LOCAL-001-P1-R1", "TEST-LOCAL-001-P1-R2", "TEST-LOCAL-001-P1-R3"
    ]
    assert first_residual["repeatability_covariance_candidates"]["local"]["arithmetic_mean_covariance_mm2"] is not None
    assert first_residual["repeatability_covariance_candidates"]["portal_global"]["arithmetic_mean_covariance_mm2"] is not None
    assert first_residual["local_coordinate_estimator_evidence_reference"] == "metrology/procedure/coordinate-arithmetic-mean-v1"
    assert info["registration_repeatability_covariance_candidate_count"] == 8
    assert info["registration_repeatability_component_accounting_status"] == "REPEATABILITY_VALIDATION_ONLY_OVERLAP_REVIEW_REQUIRED"
    assert info["registration_repeatability_component_overlap_count"] == 24
    assert info["registration_repeatability_component_count"] == 24
    assert len(info["registration_repeatability_component_ids"]) == 24
    assert info["registration_repeatability_component_scope_evidence_reference"] is not None
    assert info["registration_repeatability_component_candidate_use"] == "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION"
    assert info["registration_cross_frame_repeatability_status"] == "CROSS_FRAME_REPEATABILITY_RELATIONSHIP_REVIEW_REQUIRED"
    assert info["registration_cross_frame_repeatability_assessment_count"] == 1
    assert info["registration_cross_frame_repeatability_independent_component_pair_count"] == 144
    assert info["registration_cross_frame_repeatability_shared_context_count"] >= 4
    assert any(item["context_type"] == "INSTRUMENT_SERIAL_NUMBER" for item in info["registration_cross_frame_repeatability_shared_contexts"])
    assert any(item["context_type"] == "STATION_OR_SETUP" and item["context_id"] == "SYNTHETIC-TRACKER-STATION-01" for item in info["registration_cross_frame_repeatability_shared_contexts"])
    assert info["registration_repeatability_covariance_source_model_status"] == (
        "CANDIDATES_AVAILABLE_NOT_PROMOTED_REQUIRES_CROSS_DATUM_AND_CROSS_FRAME_COVARIANCE_REVIEW"
    )


def test_repeated_local_and_portal_batches_require_explicit_cross_frame_relationship(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    offsets = ([0.0, 0.0, 0.0], [0.01, 0.02, 0.03], [-0.01, -0.02, -0.03])
    for frame in ("local", "portal"):
        batch, path = _read_batch(audit, region, frame)
        original_records = list(batch["measurements"])
        batch["measurements"] = [
            {
                **original,
                "measurement_id": f"{original['measurement_id']}-R{repeat_index}",
                "xyz_mm": [original["xyz_mm"][axis] + offset[axis] for axis in range(3)],
            }
            for original in original_records for repeat_index, offset in enumerate(offsets, start=1)
        ]
        batch["acceptance_criteria"]["minimum_repetitions_per_point"] = 3
        batch["repeatability_component_ids"] = [
            f"OBSERVED-REPEATABILITY:{'LOCAL' if frame == 'local' else 'PORTAL_GLOBAL'}:{'local' if frame == 'local' else 'global'}_noise_{point_id}_{axis}"
            for point_id in ("P1", "P2", "P3", "P4") for axis in ("X", "Y", "Z")
        ]
        batch["repeatability_component_scope_evidence_reference"] = f"tests/fixtures/tr24x5_v3_registration_measurements/synthetic-residual-model.md#{frame}-repeatability-scope"
        batch["survey_metadata"]["coordinate_estimator"] = "ARITHMETIC_MEAN"
        batch["survey_metadata"]["coordinate_estimator_evidence_reference"] = "metrology/procedure/mean-v1"
        _write_batch(path, batch)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    info = result["access_coordinate_transform"]
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert info["registration_cross_frame_repeatability_status"] == "BLOCKED_INCOMPLETE_CROSS_FRAME_REPEATABILITY_RELATIONSHIP"
    assert "access_region.registration_residual_uncertainty_evaluation.cross_frame_repeatability_assessments" in result["missing_fields"]
    assert any(item["context_type"] == "INSTRUMENT_SERIAL_NUMBER" for item in info["registration_cross_frame_repeatability_shared_contexts"])
    assert info["transform_applied"] is False


def test_repeated_registration_measurements_require_component_scope_provenance(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    offsets = ([0.0, 0.0, 0.0], [0.01, 0.02, 0.03], [-0.01, -0.02, -0.03])
    local, local_path = _read_batch(audit, region, "local")
    original_records = list(local["measurements"])
    local["measurements"] = [
        {
            **original,
            "measurement_id": f"{original['measurement_id']}-R{repeat_index}",
            "xyz_mm": [original["xyz_mm"][axis] + offset[axis] for axis in range(3)],
        }
        for original in original_records for repeat_index, offset in enumerate(offsets, start=1)
    ]
    local["acceptance_criteria"]["minimum_repetitions_per_point"] = 3
    local["survey_metadata"]["coordinate_estimator"] = "ARITHMETIC_MEAN"
    local["survey_metadata"]["coordinate_estimator_evidence_reference"] = "metrology/procedure/mean-v1"
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    assert "access_region.local_batch.repeatability_component_ids" in result["missing_fields"]
    assert result["access_coordinate_transform"]["transform_applied"] is False


def test_repeated_registration_measurements_from_multiple_sessions_are_not_pooled(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    local, local_path = _read_batch(audit, region, "local")
    duplicate = dict(local["measurements"][0])
    duplicate["measurement_id"] = "TEST-LOCAL-001-P1-SECOND-SESSION"
    duplicate["measurement_session_id"] = "TEST-SESSION-002"
    duplicate["operating_conditions_reference"] = "conditions/second-session"
    local["measurements"].append(duplicate)
    local["survey_metadata"]["coordinate_estimator"] = "ARITHMETIC_MEAN"
    local["survey_metadata"]["coordinate_estimator_evidence_reference"] = "metrology/procedure/mean-v1"
    _write_batch(local_path, local)
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["geometry_result"] == "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    assert any("REPEATED_MEASUREMENTS_SPAN_MULTIPLE_CONDITION_GROUPS:P1:PORTAL_DATUM_A" in item for item in result["issues"])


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


def _paired_cross_frame_campaign_input():
    schema = "tr24x5_v3_cross_frame_repeatability_v1"
    def campaign(campaign_id, frame, base):
        conditions = {
            "survey_date": "2026-12-24",
            "measurement_session_id": f"session-{frame}",
            "measured_by": "synthetic test operator",
            "instrument_id": f"tracker-{frame}",
            "measurement_method": "synthetic paired reacquisition",
            "operating_conditions_reference": f"test-evidence/{frame}/conditions",
            "coordinate_frame": frame,
        }
        rounds = []
        for index, pair_id in enumerate(("PAIR-1", "PAIR-2", "PAIR-3", "PAIR-4")):
            delta = float(index)
            rounds.append({
                "round_id": f"{campaign_id}-ROUND-{index + 1}",
                "pair_id": pair_id,
                "acquisition_sequence": index + 1,
                "conditions": dict(conditions),
                "points": {"P1": [base + delta, base + 2 * delta, base - delta]},
            })
        return {
            "campaign_id": campaign_id,
            "unit": "mm",
            "coordinate_frame_definition_reference": f"test-evidence/{frame}/frame-definition",
            "target_parameter_ids": ["P1"],
            "repeatability_component_ids": [f"{frame}-repeatability"],
            "component_scope_evidence_reference": f"test-evidence/{frame}/component-scope",
            "survey_rounds": rounds,
        }
    return {
        "schema": schema,
        "campaign_id": "TR24-CROSS-FRAME-PAIRED-TEST-001",
        "local_campaign": campaign("LOCAL-TEST-001", "TOOL_CAD_LOCAL", 0.0),
        "portal_global_campaign": campaign("PORTAL-TEST-001", "V3_PORTAL_GLOBAL", 100.0),
        "pairing": {
            "pairing_method": "SYNCHRONIZED_REACQUISITION",
            "approved_protocol_reference": "docs/mechanical/tr24x5-v3-paired-cross-frame-field-protocol-v1.md#rev-1",
            "protocol_approval_evidence_reference": "test-evidence/pairing/approval",
            "protocol_approved_by": "synthetic test authority",
            "protocol_approved_at": "2026-12-24T08:00:00Z",
            "first_paired_acquisition_started_at": "2026-12-24T08:30:00Z",
            "pairing_evidence_reference": "test-evidence/pairing/protocol",
            "paired_round_independence_evidence_reference": "test-evidence/pairing/independent-cycles",
        },
    }


def test_main_access_audit_exposes_optional_paired_covariance_candidate():
    metrics, missing, issues = module()._evaluate_optional_paired_cross_frame_repeatability_campaign({
        "paired_cross_frame_repeatability_campaign": _paired_cross_frame_campaign_input(),
    })
    assert metrics["registration_paired_cross_frame_repeatability_status"] == "CANDIDATE_COMPUTED"
    assert metrics["registration_paired_cross_frame_repeatability_campaign_id"] == "TR24-CROSS-FRAME-PAIRED-TEST-001"
    assert metrics["registration_paired_cross_frame_repeatability_pair_count"] == 4
    assert metrics["registration_paired_cross_frame_repeatability_covariance_rank_upper_bound"] == 3
    assert metrics["registration_paired_cross_frame_repeatability_covariance_rank_deficiency"] == 5
    assert metrics["registration_paired_cross_frame_repeatability_covariance_rank_review_status"] == "RANK_DEFICIENT_REQUIRES_METROLOGIST_REVIEW"
    assert metrics["registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank"] == 7
    assert metrics["registration_paired_cross_frame_repeatability_covariance_condition_number"] is None
    assert len(metrics["registration_paired_cross_frame_repeatability_cross_covariance_mm2"]) == 3
    assert metrics["registration_paired_cross_frame_repeatability_stationarity_diagnostic_status"] == "TREND_DIAGNOSTICS_REVIEW_REQUIRED_NO_AUTOMATIC_DECISION"
    assert len(metrics["registration_paired_cross_frame_repeatability_trend_diagnostics"]) == 6
    assert metrics["registration_paired_cross_frame_repeatability_loo_sensitivity_status"] == "LEAVE_ONE_OUT_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert metrics["registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id"] is not None
    assert metrics["registration_paired_cross_frame_repeatability_sample_count_sensitivity_status"] == "PREFIX_SAMPLE_COUNT_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert len(metrics["registration_paired_cross_frame_repeatability_candidate"]["sample_count_sensitivity"]["prefix_diagnostics"]) == 3
    assert metrics["registration_paired_cross_frame_repeatability_bootstrap_status"] == "NOT_REQUESTED"
    assert metrics["registration_paired_cross_frame_repeatability_bootstrap_diagnostics"]["available"] is False
    assert metrics["registration_paired_cross_frame_repeatability_acquisition_context_status"] == "NOT_PROVIDED_ACQUISITION_CONTEXT"
    assert metrics["registration_paired_cross_frame_repeatability_acquisition_context_diagnostics"]["available"] is False
    assert metrics["registration_paired_cross_frame_repeatability_change_point_status"] == "NOT_COMPUTABLE_REQUIRES_SIX_COMPLETE_PAIRS"
    assert metrics["registration_paired_cross_frame_repeatability_change_point_diagnostics"]["available"] is False
    assert metrics["registration_paired_cross_frame_repeatability_sequential_dependence_status"] == "NOT_COMPUTABLE_REQUIRES_SIX_COMPLETE_PAIRS"
    assert metrics["registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics"]["available"] is False
    assert metrics["registration_paired_cross_frame_repeatability_candidate"]["approved_protocol_reference"].endswith("#rev-1")
    assert metrics["registration_paired_cross_frame_repeatability_protocol_approved_at"] == "2026-12-24T08:00:00Z"
    assert metrics["registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference"] == "test-evidence/pairing/approval"
    assert metrics["registration_paired_cross_frame_repeatability_pairing_evidence_reference"] == "test-evidence/pairing/protocol"
    assert metrics["registration_paired_cross_frame_repeatability_independence_evidence_reference"] == "test-evidence/pairing/independent-cycles"
    assert metrics["registration_paired_cross_frame_repeatability_first_acquisition_started_at"] == "2026-12-24T08:30:00Z"
    assert metrics["registration_paired_cross_frame_repeatability_candidate"]["propagation_status"] == "NOT_ADDED_TO_REGISTRATION_UNCERTAINTY_SOURCE_MODEL"
    assert missing == []
    assert issues == []


def test_main_access_audit_blocks_supplied_but_incomplete_paired_candidate():
    data = _paired_cross_frame_campaign_input()
    data["portal_global_campaign"]["survey_rounds"].pop()
    metrics, missing, issues = module()._evaluate_optional_paired_cross_frame_repeatability_campaign({
        "paired_cross_frame_repeatability_campaign": data,
    })
    assert metrics["registration_paired_cross_frame_repeatability_status"] == "BLOCKED_INCOMPLETE_OR_INVALID_INPUT"
    assert "registration_residual_uncertainty_evaluation.paired_cross_frame_repeatability_campaign.matching_complete_pair_id_set_between_local_and_portal_campaigns" in missing
    assert issues == []


def test_registration_uncertainty_validator_carries_paired_campaign_candidate():
    audit = module()
    points = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    metrics, missing, issues = audit.validate_registration_residual_uncertainty_evaluation(
        {"paired_cross_frame_repeatability_campaign": _paired_cross_frame_campaign_input()},
        ["P1", "P2", "P3", "P4"], points, points,
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
    )
    assert metrics["registration_paired_cross_frame_repeatability_status"] == "CANDIDATE_COMPUTED"
    assert metrics["registration_paired_cross_frame_repeatability_pair_count"] == 4
    assert metrics["registration_paired_cross_frame_repeatability_candidate"]["paired_rounds"]
    assert missing
    assert issues == []


def test_optional_paired_covariance_audit_surfaces_bootstrap_guardrail_and_configuration():
    campaign = _paired_cross_frame_campaign_input()
    campaign["bootstrap"] = {
        "enabled": True,
        "replicate_count": 500,
        "random_seed": 7,
        "confidence_level": 0.95,
        "resampling_unit": "COMPLETE_PAIRED_ROUND",
        "exchangeability_review_approved": True,
        "exchangeability_approval_evidence_reference": "test-evidence/bootstrap/exchangeability",
    }
    metrics, missing, issues = module()._evaluate_optional_paired_cross_frame_repeatability_campaign({
        "paired_cross_frame_repeatability_campaign": campaign,
    })
    assert metrics["registration_paired_cross_frame_repeatability_status"] == "CANDIDATE_COMPUTED"
    assert metrics["registration_paired_cross_frame_repeatability_bootstrap_status"] == (
        "NOT_COMPUTABLE_REQUIRES_AT_LEAST_FIVE_COMPLETE_PAIRS"
    )
    assert metrics["registration_paired_cross_frame_repeatability_bootstrap_replicate_count"] == 500
    assert metrics["registration_paired_cross_frame_repeatability_bootstrap_confidence_level"] == 0.95
    assert metrics["registration_paired_cross_frame_repeatability_bootstrap_diagnostics"]["minimum_pair_count"] == 5
    assert not missing
    assert not issues


def test_optional_paired_covariance_audit_exports_acquisition_context_diagnostics():
    campaign = _paired_cross_frame_campaign_input()
    for frame_campaign in (campaign["local_campaign"], campaign["portal_global_campaign"]):
        frame = frame_campaign["survey_rounds"][0]["conditions"]["coordinate_frame"]
        for index, record in enumerate(frame_campaign["survey_rounds"]):
            record["acquisition_context"] = {
                "ambient_temperature_c": 20.0 + index + (1.0 if frame == "V3_PORTAL_GLOBAL" else 0.0),
                "relative_humidity_percent": 45.0 + index,
                "ambient_pressure_kpa": 100.5 + 0.1 * index + (0.2 if frame == "V3_PORTAL_GLOBAL" else 0.0),
                "instrument_temperature_c": 22.0 + 0.5 * index,
                "environmental_sensor_reference": f"test-sensors/{frame}/ENV-01",
                "environmental_evidence_reference": f"test-environment/{frame}/pair-{index + 1}",
                "environmental_recorded_at": f"2026-12-24T08:{31 + index:02d}:00Z",
                "setup_state_id": "SETUP-A" if index < 2 else "SETUP-B",
                "mounting_state_id": "MOUNT-1",
                "setup_state_evidence_reference": f"test-setup/{frame}/pair-{index + 1}",
                "intervention_since_previous_pair": index == 2,
                "intervention_evidence_reference": "test-evidence/setup-change/pair-3" if index == 2 else None,
            }
    metrics, missing, issues = module()._evaluate_optional_paired_cross_frame_repeatability_campaign({
        "paired_cross_frame_repeatability_campaign": campaign,
    })
    assert metrics["registration_paired_cross_frame_repeatability_status"] == "CANDIDATE_COMPUTED"
    assert metrics["registration_paired_cross_frame_repeatability_acquisition_context_status"] == (
        "ACQUISITION_CONTEXT_DIAGNOSTICS_AVAILABLE_REVIEW_REQUIRED"
    )
    diagnostics = metrics["registration_paired_cross_frame_repeatability_acquisition_context_diagnostics"]
    assert diagnostics["campaign_summaries"]["local"]["declared_intervention_count"] == 1
    assert diagnostics["paired_environment_differences"]["ambient_temperature_c"]["local_minus_portal_mean"] == -1.0
    assert len(diagnostics["environmental_covariance_sensitivity"]) == 8
    assert all(
        item["status"] == "NOT_COMPUTABLE_REQUIRES_SIX_PAIRS_AND_THREE_DISTINCT_CONTEXT_VALUES"
        for item in diagnostics["environmental_covariance_sensitivity"]
    )
    assert len(diagnostics["configuration_state_covariance_sensitivity"]) == 4
    assert all(
        item["status"] == "NOT_COMPUTABLE_REQUIRES_SIX_PAIRS_AND_TWO_STATES_WITH_TWO_PAIRS_EACH"
        for item in diagnostics["configuration_state_covariance_sensitivity"]
    )
    combined = diagnostics["combined_condition_covariance_sensitivity"]
    assert combined["status"] == "NOT_COMPUTABLE_INSUFFICIENT_PAIRS_OR_RESIDUAL_DEGREES_OF_FREEDOM"
    assert combined["available"] is False
    assert metrics["registration_paired_cross_frame_repeatability_combined_context_covariance_status"] == combined["status"]
    assert metrics["registration_paired_cross_frame_repeatability_residual_diagnostics_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_residual_nonlinearity_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_residual_interaction_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_blocked_holdout_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_blocked_holdout_pair_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm"] is None
    assert metrics["registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline"] is None
    assert metrics["registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_fold_count"] == 3
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count"] == 0
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_regime_status"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_huber_status"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_ransac_status"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm"] is None
    assert metrics["registration_paired_cross_frame_repeatability_pair_influence_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_pair_influence_available_omission_count"] == 0
    assert metrics["registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage"] is None
    assert metrics["registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id"] is None
    assert metrics["registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id"] is None
    assert metrics["registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id"] is None
    assert metrics["registration_paired_cross_frame_repeatability_robust_regression_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_huber_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_huber_downweighted_pair_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_huber_minimum_pair_weight"] is None
    assert metrics["registration_paired_cross_frame_repeatability_huber_relative_coefficient_change"] is None
    assert metrics["registration_paired_cross_frame_repeatability_ransac_status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"
    assert metrics["registration_paired_cross_frame_repeatability_ransac_consensus_pair_count"] is None
    assert metrics["registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids"] == []
    assert metrics["registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change"] is None
    assert metrics["registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change"] is None
    assert metrics["registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change"] is None
    assert metrics["registration_paired_cross_frame_repeatability_change_point_status"] == "NOT_COMPUTABLE_REQUIRES_SIX_COMPLETE_PAIRS"
    assert not missing
    assert not issues


def test_audit_output_echoes_input_schema_case_and_units():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    result = audit.audit(data, review)
    assert result["input_schema"] == data["schema"]
    assert result["input_case"] == data["case"]
    assert result["input_units"] == "mm"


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


def test_audit_reports_malformed_reference_architecture_and_criteria():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    review["architectures"][0]["checks"] = [{"id": ["not-a-string"]}]
    result = module().audit(data, review)
    assert "INVALID_REFERENCE_CRITERION_ID_A_INDEX_0" in result["schema_issues"]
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


def test_audit_reports_non_list_input_architectures_without_crashing():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["architectures"] = {"code": "A"}
    result = module().audit(data, review)
    assert "INPUT_ARCHITECTURES_NOT_A_LIST" in result["schema_issues"]
    assert result["missing_architectures"] == ["A", "B", "C"]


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


def test_blank_baseline_exposes_all_qualitative_reviews_as_not_assessed():
    result = module().build()
    assert result["declared_review_status_counts"] == {"NOT_ASSESSED": 21}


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


def test_frame_metadata_does_not_echo_non_string_authority_values(tmp_path):
    audit = module()
    check = valid_check()
    region = _local_registration_region(audit, tmp_path)
    region["transform_authority"] = float("nan")
    check["access_region"] = region
    result = audit.audit_check(check, "A", 0)
    assert result["access_coordinate_transform"]["transform_authority"] is None
    import json as json_module
    json_module.dumps(result, allow_nan=False)


def test_input_criterion_region_types_must_match_the_required_contract():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["criteria"][0]["required_access_region_type"] = "STATIC_BOX"
    result = audit.audit(data, review)
    assert "INPUT_CRITERION_REGION_TYPE_MISMATCH_assembly_sequence" in result["schema_issues"]
    assert result["all_access_checks_geometrically_closed"] is False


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


def test_missing_input_criteria_list_is_a_schema_error():
    audit = module()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    data["criteria"] = None
    result = audit.audit(data, review)
    assert "INPUT_CRITERIA_NOT_A_LIST" in result["schema_issues"]
    assert "MISSING_INPUT_CRITERIA:assembly_sequence,bolt_tool_access,corrosion_protection,maintenance_access,ndt_access,visual_inspection,weld_torch_access" in result["schema_issues"]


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


def test_registration_duplicate_points_report_zero_minimum_spacing():
    audit = module()
    points = [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 0.0]]
    diagnostics = audit._point_set_diagnostics(points)
    assert diagnostics["minimum_spacing_mm"] == 0.0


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


def test_registration_physical_datum_metrics_are_order_independent():
    audit = module()
    points = [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 10.0]]
    forward = audit._point_set_diagnostics(points)
    reversed_points = audit._point_set_diagnostics(list(reversed(points)))
    assert forward == reversed_points
    assert abs(forward["span_mm"] - math.sqrt(200.0)) < 1e-12
    assert forward["minimum_spacing_mm"] == 10.0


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


def test_registration_span_and_minimum_spacing_are_null_for_global_frames():
    result = module().audit_check(valid_check(), "A", 0)
    info = result["access_coordinate_transform"]
    assert info["registration_local_datum_span_mm"] is None
    assert info["registration_portal_datum_span_mm"] is None
    assert info["registration_local_minimum_spacing_mm"] is None
    assert info["registration_portal_minimum_spacing_mm"] is None


def test_registration_reports_physical_datum_span_and_minimum_spacing():
    audit = module()
    points = [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 10.0]]
    diagnostics = audit._point_set_diagnostics(points)
    assert abs(diagnostics["span_mm"] - math.sqrt(200.0)) < 1e-12
    assert diagnostics["minimum_spacing_mm"] == 10.0


def test_registration_spread_diagnostic_is_reported_for_both_coordinate_frames():
    audit = module()
    local_points = [[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0], [0.0, 0.0, 10.0]]
    portal_points = [[x + 20.0, y, z] for x, y, z in local_points]
    local = audit._point_set_diagnostics(local_points)
    portal = audit._point_set_diagnostics(portal_points)
    assert 0.0 < local["spread_index"] <= 1.0
    assert 0.0 < portal["spread_index"] <= 1.0
    assert abs(local["spread_index"] - portal["spread_index"]) < 1e-12


def test_registration_extreme_finite_coordinates_are_not_mislabeled_as_collinear():
    audit = module()
    points = [[-1e308, 0, 0], [1e308, 0, 0], [0, 1e308, 0], [0, 0, 1e308]]
    diagnostics = audit._point_set_diagnostics(points)
    assert diagnostics["span_mm"] is None
    assert diagnostics["spread_index"] is None
