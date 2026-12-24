import importlib.util
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/tr24x5_v3_uncertainty_evidence_normalizer_v1.py"
SPEC = importlib.util.spec_from_file_location("uncertainty_evidence_normalizer", SCRIPT)
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)


def _model():
    return {
        "schema": MODEL.SOURCE_MODEL_SCHEMA,
        "source_blocks": [{
            "source_id": "calibration-shared",
            "within_block_relationship": "INDEPENDENT_SOURCE_PARAMETERS",
            "source_parameter_ids": ["offset_x", "scale_factor"],
            "source_parameter_units": ["mm", "ppm"],
            "source_mean_vector": [0.0, 0.0],
            "source_standard_uncertainties": [0.2, 0.5],
        }],
    }


def _record(parameter_id, unit, value, kind="STANDARD_UNCERTAINTY", **extra):
    record = {
        "evidence_record_id": f"evidence-{parameter_id}",
        "source_id": "calibration-shared",
        "source_parameter_id": parameter_id,
        "evidence_type": "CALIBRATION_CERTIFICATE",
        "evidence_reference": "certificates/tracker-001.pdf",
        "document_locator": "page 3, table 2",
        "unit": unit,
        "reported_uncertainty": value,
        "reported_uncertainty_kind": kind,
        "coverage_factor": None,
        "distribution_model": None,
        "distribution_assumption_evidence_reference": None,
        "assessed_by": "Metrology reviewer",
        "assessed_on": "2026-12-24",
    }
    record.update(extra)
    return record


def _batch(source, records):
    mean_records = []
    for block in source["source_blocks"]:
        for parameter_id, unit, mean in zip(
            block["source_parameter_ids"], block["source_parameter_units"], block["source_mean_vector"],
        ):
            is_zero = float(mean) == 0.0
            mean_records.append({
                "mean_evidence_record_id": f"mean-{block['source_id']}-{parameter_id}",
                "source_id": block["source_id"],
                "source_parameter_id": parameter_id,
                "reported_source_mean": mean,
                "unit": unit,
                "mean_semantics": "ZERO_MEAN_SUPPORTED" if is_zero else "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL",
                "correction_applied": False,
                "correction_event_id": None if is_zero else f"PLANNED-CORRECTION-{block['source_id']}-{parameter_id}",
                "correction_record_reference": None,
                "mean_model_reference": "models/registration-uncertainty.json#source-mean-model",
                "double_counting_assessment_reference": "reviews/mean-correction-review.md#double-counting-assessment",
                "evidence_type": "ENGINEERING_MODEL",
                "evidence_reference": "models/registration-uncertainty.json#source-mean-evidence",
                "document_locator": f"source-mean:{block['source_id']}:{parameter_id}",
                "assessed_by": "Metrology reviewer",
                "assessed_on": "2026-12-24",
            })
    return {
        "schema": MODEL.SCHEMA,
        "source_model_reference": "models/registration-uncertainty.json",
        "source_model_sha256": MODEL.canonical_sha256(source),
        "review_authority": "Metrology reviewer",
        "evidence_records": records,
        "mean_correction_evidence_records": mean_records,
        "covariance_evidence_records": [],
        "sensitivity_evidence_records": [],
    }


def _valid():
    source = _model()
    records = [
        _record("offset_x", "mm", 0.2),
        _record("scale_factor", "ppm", 0.5),
    ]
    return source, _batch(source, records)


def test_standard_uncertainty_is_preserved_without_conversion():
    value, derivation = MODEL.normalize_reported_uncertainty(_record("offset_x", "mm", 0.2))
    assert value == 0.2
    assert derivation == "IDENTITY_STANDARD_UNCERTAINTY"


def test_expanded_uncertainty_is_divided_by_documented_coverage_factor():
    record = _record("offset_x", "mm", 0.4, "EXPANDED_UNCERTAINTY", coverage_factor=2.0)
    value, derivation = MODEL.normalize_reported_uncertainty(record)
    assert value == pytest.approx(0.2)
    assert derivation == "DIVIDE_EXPANDED_UNCERTAINTY_BY_COVERAGE_FACTOR"


def test_rectangular_and_triangular_bounds_require_explicit_assumptions():
    rectangular = _record(
        "offset_x", "mm", 0.3, "MAXIMUM_ERROR_BOUND",
        distribution_model="RECTANGULAR",
        distribution_assumption_evidence_reference="procedure/uncertainty-model#rectangular",
    )
    triangular = dict(rectangular, distribution_model="TRIANGULAR", distribution_assumption_evidence_reference="procedure/uncertainty-model#triangular")
    rect_u, _ = MODEL.normalize_reported_uncertainty(rectangular)
    tri_u, _ = MODEL.normalize_reported_uncertainty(triangular)
    assert rect_u == pytest.approx(0.3 / math.sqrt(3.0))
    assert tri_u == pytest.approx(0.3 / math.sqrt(6.0))


def test_bound_without_distribution_evidence_is_rejected():
    record = _record("offset_x", "mm", 0.3, "MAXIMUM_ERROR_BOUND", distribution_model="RECTANGULAR")
    value, error = MODEL.normalize_reported_uncertainty(record)
    assert value is None
    assert error == "MAXIMUM_ERROR_BOUND_REQUIRES_DISTRIBUTION_ASSUMPTION_EVIDENCE"


def test_expanded_uncertainty_without_factor_is_rejected():
    record = _record("offset_x", "mm", 0.3, "EXPANDED_UNCERTAINTY")
    value, error = MODEL.normalize_reported_uncertainty(record)
    assert value is None
    assert error == "EXPANDED_UNCERTAINTY_REQUIRES_FINITE_POSITIVE_COVERAGE_FACTOR"


def test_evidence_batch_matches_source_parameter_standard_uncertainties():
    source, batch = _valid()
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert result["normalized_record_count"] == 2
    assert result["normalized_records"][0]["standard_uncertainty"] == 0.2
    assert result["source_model_sha256"] == batch["source_model_sha256"]


def test_expanded_and_bound_conversions_are_reconciled_against_source_model():
    source = _model()
    source["source_blocks"][0]["source_standard_uncertainties"] = [0.2, 0.4 / 2.0]
    records = [
        _record("offset_x", "mm", 0.4, "EXPANDED_UNCERTAINTY", coverage_factor=2.0),
        _record(
            "scale_factor", "ppm", 0.4, "MAXIMUM_ERROR_BOUND",
            distribution_model="RECTANGULAR",
            distribution_assumption_evidence_reference="specification/model#bound-assumption",
        ),
    ]
    source["source_blocks"][0]["source_standard_uncertainties"][1] = 0.4 / math.sqrt(3.0)
    result = MODEL.normalize_uncertainty_evidence_batch(_batch(source, records), source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert result["expanded_uncertainty_conversion_count"] == 1
    assert result["maximum_error_bound_conversion_count"] == 1


def test_missing_parameter_evidence_blocks_full_batch():
    source, batch = _valid()
    batch["evidence_records"].pop()
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH"
    assert "evidence_for_source_parameter[calibration-shared:scale_factor]" in result["missing"]


def test_unit_mismatch_is_rejected():
    source, batch = _valid()
    batch["evidence_records"][0]["unit"] = "inch"
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "SOURCE_PARAMETER_UNIT_MISMATCH:calibration-shared:offset_x" in result["issues"]


def test_duplicate_evidence_for_same_parameter_is_rejected():
    source, batch = _valid()
    duplicate = dict(batch["evidence_records"][0], evidence_record_id="evidence-duplicate")
    batch["evidence_records"].append(duplicate)
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "DUPLICATE_UNCERTAINTY_EVIDENCE_FOR_SOURCE_PARAMETER:calibration-shared:offset_x" in result["issues"]


def test_source_model_hash_mismatch_is_rejected():
    source, batch = _valid()
    batch["source_model_sha256"] = "0" * 64
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "UNCERTAINTY_EVIDENCE_SOURCE_MODEL_HASH_MISMATCH" in result["issues"]


def test_normalized_value_must_match_source_model_parameter():
    source, batch = _valid()
    batch["evidence_records"][0]["reported_uncertainty"] = 0.25
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "NORMALIZED_EVIDENCE_DOES_NOT_MATCH_SOURCE_MODEL:calibration-shared:offset_x" in result["issues"]


def test_full_covariance_diagonal_is_reconciled_without_inventing_correlations():
    source = {
        "schema": MODEL.SOURCE_MODEL_SCHEMA,
        "source_blocks": [{
            "source_id": "calibration-shared",
            "within_block_relationship": "FULL_COVARIANCE_MATRIX",
            "source_parameter_ids": ["offset_x", "scale_factor"],
            "source_parameter_units": ["mm", "ppm"],
            "source_mean_vector": [0.0, 0.0],
            "source_covariance_matrix": [[0.04, 0.03], [0.03, 0.25]],
        }],
    }
    records = [_record("offset_x", "mm", 0.2), _record("scale_factor", "ppm", 0.5)]
    batch = _batch(source, records)
    batch["covariance_evidence_records"] = [{
        "covariance_evidence_record_id": "covariance-offset-scale",
        "source_id": "calibration-shared",
        "source_parameter_id_a": "offset_x",
        "source_parameter_id_b": "scale_factor",
        "reported_covariance": 0.03,
        "covariance_relationship": "NONZERO_COVARIANCE_MODELLED",
        "unit": "mm*ppm",
        "evidence_type": "CALIBRATION_CERTIFICATE",
        "evidence_reference": "certificates/tracker-001.pdf",
        "document_locator": "page 4, covariance table",
        "covariance_basis_reference": "calibration-analysis/model#offset-scale-covariance",
        "assessed_by": "Metrology reviewer",
        "assessed_on": "2026-12-24",
    }]
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert result["normalized_covariance_record_count"] == 1
    assert result["nonzero_covariance_evidence_count"] == 1
    assert source["source_blocks"][0]["source_covariance_matrix"][0][1] == 0.03


def test_nonfinite_and_nonpositive_reported_uncertainties_are_rejected():
    for value in (0.0, -0.1, float("nan"), float("inf"), True):
        record = _record("offset_x", "mm", value)
        normalized, error = MODEL.normalize_reported_uncertainty(record)
        assert normalized is None
        assert error == "REPORTED_UNCERTAINTY_MUST_BE_FINITE_AND_POSITIVE"


def test_blank_evidence_batch_template_is_intentionally_non_passing():
    import json

    path = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_uncertainty_evidence_batch_input_template_v1.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema"] == MODEL.SCHEMA
    assert data["source_model_sha256"] is None
    assert data["evidence_records"] == []
    assert data["covariance_evidence_records"] == []
    assert data["sensitivity_evidence_records"] == []
    assert data["mean_correction_evidence_records"] == []
    assert "correction_event_id" in data["mean_correction_record_shape"]
    instructions = " ".join(data["instructions"]).lower()
    assert "u = a/sqrt(3)" in instructions
    assert "u = a/sqrt(6)" in instructions
    assert "off-diagonal covariance" in instructions
    assert "every sensitivity coefficient" in instructions
    assert "zero sensitivity" in instructions
    assert "sensitivity_evidence_records" in instructions
    assert "covariance_evidence_records" in instructions
    assert "mean_correction_evidence_records" in instructions
    assert "double-count" in instructions
    assert "no_applicable_correction_bias_modelled" in instructions


def test_unhashable_distribution_declaration_is_rejected_without_crashing():
    record = _record(
        "offset_x", "mm", 0.3, "MAXIMUM_ERROR_BOUND",
        distribution_model={"shape": "RECTANGULAR"},
        distribution_assumption_evidence_reference="procedure/uncertainty-model#rectangular",
    )
    value, error = MODEL.normalize_reported_uncertainty(record)
    assert value is None
    assert error == "MAXIMUM_ERROR_BOUND_REQUIRES_RECTANGULAR_OR_TRIANGULAR_DISTRIBUTION"


def test_extremely_large_numeric_values_are_rejected_without_overflow():
    record = _record("offset_x", "mm", 10**10000)
    value, error = MODEL.normalize_reported_uncertainty(record)
    assert value is None
    assert error == "REPORTED_UNCERTAINTY_MUST_BE_FINITE_AND_POSITIVE"


def test_conversion_that_underflows_to_zero_is_rejected():
    record = _record("offset_x", "mm", 1e-300, "EXPANDED_UNCERTAINTY", coverage_factor=1e300)
    value, error = MODEL.normalize_reported_uncertainty(record)
    assert value is None
    assert error == "NORMALIZED_STANDARD_UNCERTAINTY_MUST_BE_FINITE_AND_POSITIVE"
    source = _model()
    source["source_blocks"][0]["source_standard_uncertainties"] = [0.2, 0.5]
    batch = _batch(source, [
        record,
        _record("scale_factor", "ppm", 0.5),
    ])
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "INVALID_UNCERTAINTY_EVIDENCE_BATCH"
    assert any("NORMALIZED_STANDARD_UNCERTAINTY_MUST_BE_FINITE_AND_POSITIVE" in issue for issue in result["issues"])


def test_missing_evidence_record_identifier_is_reported_without_crashing():
    source, batch = _valid()
    batch["evidence_records"][0]["evidence_record_id"] = None
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH"
    assert "evidence_records[0].evidence_record_id" in result["missing"]


def _covariance_record(value, relationship, unit="mm*ppm"):
    return {
        "covariance_evidence_record_id": "covariance-offset-scale",
        "source_id": "calibration-shared",
        "source_parameter_id_a": "offset_x",
        "source_parameter_id_b": "scale_factor",
        "reported_covariance": value,
        "covariance_relationship": relationship,
        "unit": unit,
        "evidence_type": "CALIBRATION_CERTIFICATE",
        "evidence_reference": "certificates/tracker-001.pdf",
        "document_locator": "page 4, covariance table",
        "covariance_basis_reference": "calibration-analysis/model#offset-scale-covariance",
        "assessed_by": "Metrology reviewer",
        "assessed_on": "2026-12-24",
    }


def _full_covariance_batch(value=0.0, relationship="ZERO_COVARIANCE_SUPPORTED"):
    source = {
        "schema": MODEL.SOURCE_MODEL_SCHEMA,
        "source_blocks": [{
            "source_id": "calibration-shared",
            "within_block_relationship": "FULL_COVARIANCE_MATRIX",
            "source_parameter_ids": ["offset_x", "scale_factor"],
            "source_parameter_units": ["mm", "ppm"],
            "source_mean_vector": [0.0, 0.0],
            "source_covariance_matrix": [[0.04, value], [value, 0.25]],
        }],
    }
    records = [_record("offset_x", "mm", 0.2), _record("scale_factor", "ppm", 0.5)]
    batch = _batch(source, records)
    batch["covariance_evidence_records"] = [_covariance_record(value, relationship)]
    return source, batch


def test_zero_covariance_requires_explicit_evidence_and_is_not_assumed():
    source, batch = _full_covariance_batch()
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert result["zero_covariance_evidence_count"] == 1


def test_missing_off_diagonal_covariance_evidence_blocks_full_covariance():
    source, batch = _full_covariance_batch()
    batch["covariance_evidence_records"] = []
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH"
    assert "covariance_evidence_for_source_parameter_pair[calibration-shared:offset_x:scale_factor]" in result["missing"]


def test_claimed_zero_covariance_must_match_matrix_and_explicit_zero_relationship():
    source, batch = _full_covariance_batch(0.02, "ZERO_COVARIANCE_SUPPORTED")
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "ZERO_COVARIANCE_DECLARATION_HAS_NONZERO_VALUE:covariance-offset-scale" in result["issues"]
    assert "ZERO_COVARIANCE_REQUIRES_EXPLICIT_SUPPORT:calibration-shared:offset_x:scale_factor" not in result["issues"]


def test_covariance_units_and_values_must_match_matrix_entry():
    source, batch = _full_covariance_batch(0.02, "NONZERO_COVARIANCE_MODELLED")
    batch["covariance_evidence_records"][0]["unit"] = "mm^2"
    batch["covariance_evidence_records"][0]["reported_covariance"] = 0.03
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "COVARIANCE_UNIT_MISMATCH:calibration-shared:offset_x:scale_factor" in result["issues"]
    assert "REPORTED_COVARIANCE_DOES_NOT_MATCH_SOURCE_MODEL:calibration-shared:offset_x:scale_factor" in result["issues"]


def test_duplicate_covariance_pair_evidence_is_rejected():
    source, batch = _full_covariance_batch(0.02, "NONZERO_COVARIANCE_MODELLED")
    batch["covariance_evidence_records"].append(dict(batch["covariance_evidence_records"][0], covariance_evidence_record_id="duplicate"))
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "DUPLICATE_SOURCE_COVARIANCE_EVIDENCE:calibration-shared:offset_x:scale_factor" in result["issues"]


def test_reversed_covariance_parameter_pair_order_is_rejected():
    source, batch = _full_covariance_batch(0.02, "NONZERO_COVARIANCE_MODELLED")
    batch["covariance_evidence_records"][0]["source_parameter_id_a"] = "scale_factor"
    batch["covariance_evidence_records"][0]["source_parameter_id_b"] = "offset_x"
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "COVARIANCE_PARAMETER_PAIR_NOT_CANONICAL_ORDER:calibration-shared:scale_factor:offset_x" in result["issues"]


def test_covariance_pair_order_uses_declared_source_parameter_order_not_lexical_order():
    source = {
        "schema": MODEL.SOURCE_MODEL_SCHEMA,
        "source_blocks": [{
            "source_id": "calibration-shared",
            "within_block_relationship": "FULL_COVARIANCE_MATRIX",
            "source_parameter_ids": ["zeta_offset", "alpha_scale"],
            "source_parameter_units": ["mm", "ppm"],
            "source_mean_vector": [0.0, 0.0],
            "source_covariance_matrix": [[0.04, -0.01], [-0.01, 0.25]],
        }],
    }
    records = [_record("zeta_offset", "mm", 0.2), _record("alpha_scale", "ppm", 0.5)]
    batch = _batch(source, records)
    batch["covariance_evidence_records"] = [{
        **_covariance_record(-0.01, "NONZERO_COVARIANCE_MODELLED"),
        "source_parameter_id_a": "zeta_offset",
        "source_parameter_id_b": "alpha_scale",
        "reported_covariance": -0.01,
    }]
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"


def test_invalid_source_matrix_covariance_value_is_reported_without_crashing():
    source, batch = _full_covariance_batch(0.02, "NONZERO_COVARIANCE_MODELLED")
    source["source_blocks"][0]["source_covariance_matrix"][0][1] = None
    source["source_blocks"][0]["source_covariance_matrix"][1][0] = None
    batch["source_model_sha256"] = MODEL.canonical_sha256(source)
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "SOURCE_MODEL_COVARIANCE_VALUE_INVALID:calibration-shared:offset_x:scale_factor" in result["issues"]


def _model_with_effect():
    source = _model()
    source["source_blocks"][0]["effects"] = [{
        "target_parameter": "local:P1:X_mm",
        "sensitivity_coefficients": [1.0, -0.25],
        "sensitivity_coefficient_units": ["mm/mm", "mm/ppm"],
    }]
    return source


def _sensitivity_record(source_id, target, parameter_id, coefficient, unit, relationship=None):
    if relationship is None:
        relationship = "ZERO_SENSITIVITY_SUPPORTED" if coefficient == 0 else "NONZERO_SENSITIVITY_MODELLED"
    return {
        "sensitivity_evidence_record_id": f"sensitivity-{target}-{parameter_id}",
        "source_id": source_id,
        "target_parameter": target,
        "source_parameter_id": parameter_id,
        "reported_sensitivity_coefficient": coefficient,
        "coefficient_relationship": relationship,
        "unit": unit,
        "evidence_type": "ENGINEERING_MODEL",
        "evidence_reference": "models/calibration-sensitivity.pdf",
        "document_locator": "page 7, equation 12",
        "sensitivity_basis_reference": "models/calibration-sensitivity.pdf#equation-12",
        "assessed_by": "Metrology reviewer",
        "assessed_on": "2026-12-24",
    }


def test_sensitivity_coefficients_are_reconciled_to_model_and_units():
    source = _model_with_effect()
    batch = _batch(source, [
        _record("offset_x", "mm", 0.2),
        _record("scale_factor", "ppm", 0.5),
    ])
    batch["sensitivity_evidence_records"] = [
        _sensitivity_record("calibration-shared", "local:P1:X_mm", "offset_x", 1.0, "mm/mm"),
        _sensitivity_record("calibration-shared", "local:P1:X_mm", "scale_factor", -0.25, "mm/ppm"),
    ]
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert result["normalized_sensitivity_evidence_record_count"] == 2
    assert result["nonzero_sensitivity_evidence_count"] == 2


def test_missing_sensitivity_coefficient_evidence_blocks_batch():
    source = _model_with_effect()
    batch = _batch(source, [_record("offset_x", "mm", 0.2), _record("scale_factor", "ppm", 0.5)])
    batch["sensitivity_evidence_records"] = [
        _sensitivity_record("calibration-shared", "local:P1:X_mm", "offset_x", 1.0, "mm/mm"),
    ]
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "sensitivity_evidence_for_target_source_pair[calibration-shared:local:P1:X_mm:scale_factor]" in result["missing"]


def test_zero_sensitivity_requires_evidence_and_exact_zero_value():
    source = _model_with_effect()
    source["source_blocks"][0]["effects"][0]["sensitivity_coefficients"][1] = 0.0
    batch = _batch(source, [_record("offset_x", "mm", 0.2), _record("scale_factor", "ppm", 0.5)])
    batch["sensitivity_evidence_records"] = [
        _sensitivity_record("calibration-shared", "local:P1:X_mm", "offset_x", 1.0, "mm/mm"),
        _sensitivity_record("calibration-shared", "local:P1:X_mm", "scale_factor", 0.0, "mm/ppm"),
    ]
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert result["zero_sensitivity_evidence_count"] == 1


def test_sensitivity_unit_and_numeric_value_must_match_model():
    source = _model_with_effect()
    batch = _batch(source, [_record("offset_x", "mm", 0.2), _record("scale_factor", "ppm", 0.5)])
    batch["sensitivity_evidence_records"] = [
        _sensitivity_record("calibration-shared", "local:P1:X_mm", "offset_x", 1.1, "mm/mm"),
        _sensitivity_record("calibration-shared", "local:P1:X_mm", "scale_factor", -0.25, "mm/rad"),
    ]
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "REPORTED_SENSITIVITY_DOES_NOT_MATCH_SOURCE_MODEL:calibration-shared:local:P1:X_mm:offset_x" in result["issues"]
    assert "SENSITIVITY_UNIT_MISMATCH:calibration-shared:local:P1:X_mm:scale_factor" in result["issues"]


def test_missing_sensitivity_record_array_is_not_treated_as_empty_success():
    source = _model_with_effect()
    batch = _batch(source, [_record("offset_x", "mm", 0.2), _record("scale_factor", "ppm", 0.5)])
    batch.pop("sensitivity_evidence_records")
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "uncertainty_evidence_batch.sensitivity_evidence_records" in result["missing"]


def test_source_means_are_supported_including_exact_zero_means():
    source, batch = _valid()
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert result["normalized_mean_evidence_record_count"] == 2
    assert result["zero_mean_evidence_count"] == 2
    assert all(record["mean_semantics"] == "ZERO_MEAN_SUPPORTED" for record in result["normalized_mean_evidence_records"])


def test_nonzero_source_mean_preserves_sign_and_requires_unapplied_or_residual_semantics():
    source, batch = _valid()
    source["source_blocks"][0]["source_mean_vector"][0] = -0.006
    batch = _batch(source, batch["evidence_records"])
    record = batch["mean_correction_evidence_records"][0]
    assert record["reported_source_mean"] == -0.006
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    assert result["nonzero_mean_evidence_count"] == 1


def test_missing_source_mean_evidence_blocks_even_when_source_mean_is_zero():
    source, batch = _valid()
    batch["mean_correction_evidence_records"].pop()
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH"
    assert "mean_correction_evidence_for_source_parameter[calibration-shared:scale_factor]" in result["missing"]


def test_source_mean_value_and_unit_must_match_exact_model_parameter():
    source, batch = _valid()
    batch["mean_correction_evidence_records"][0]["reported_source_mean"] = 0.01
    batch["mean_correction_evidence_records"][1]["unit"] = "mm"
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "REPORTED_SOURCE_MEAN_DOES_NOT_MATCH_SOURCE_MODEL:calibration-shared:offset_x" in result["issues"]
    assert "SOURCE_MEAN_UNIT_MISMATCH:calibration-shared:scale_factor" in result["issues"]


def test_zero_mean_requires_zero_semantics_and_unapplied_correction_cannot_be_called_residual():
    source, batch = _valid()
    batch["mean_correction_evidence_records"][0]["mean_semantics"] = "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL"
    batch["mean_correction_evidence_records"][1]["mean_semantics"] = "RESIDUAL_BIAS_AFTER_CORRECTION"
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "ZERO_SOURCE_MEAN_REQUIRES_EXPLICIT_SUPPORT:calibration-shared:offset_x" in result["issues"]
    assert "RESIDUAL_BIAS_REQUIRES_APPLIED_CORRECTION:calibration-shared:scale_factor" in result["issues"]


def test_applied_correction_requires_trace_and_double_counting_assessment():
    source, batch = _valid()
    record = batch["mean_correction_evidence_records"][0]
    record["correction_applied"] = True
    record["correction_record_reference"] = None
    record["double_counting_assessment_reference"] = None
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "mean_correction_evidence_records[0].correction_record_reference" in result["missing"]
    assert "mean_correction_evidence_records[0].double_counting_assessment_reference" in result["missing"]


def test_documented_applied_correction_can_leave_a_signed_residual_mean():
    source, batch = _valid()
    source["source_blocks"][0]["source_mean_vector"][0] = 0.004
    batch = _batch(source, batch["evidence_records"])
    record = batch["mean_correction_evidence_records"][0]
    record["mean_semantics"] = "RESIDUAL_BIAS_AFTER_CORRECTION"
    record["correction_applied"] = True
    record["correction_record_reference"] = "calibration/correction-log.csv#record-17"
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    normalized = result["normalized_mean_evidence_records"][0]
    assert normalized["reported_source_mean"] == 0.004
    assert normalized["correction_applied"] is True


def test_mean_evidence_rejects_unknown_and_duplicate_source_parameter_records():
    source, batch = _valid()
    first = dict(batch["mean_correction_evidence_records"][0], mean_evidence_record_id="duplicate")
    second = dict(batch["mean_correction_evidence_records"][0], mean_evidence_record_id="duplicate")
    second["source_parameter_id"] = "not-a-source-parameter"
    batch["mean_correction_evidence_records"] = [first, second, batch["mean_correction_evidence_records"][1]]
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "DUPLICATE_MEAN_EVIDENCE_RECORD_ID:duplicate" in result["issues"]
    assert "MEAN_EVIDENCE_REFERENCES_UNKNOWN_SOURCE_PARAMETER:calibration-shared:not-a-source-parameter" in result["issues"]


def test_non_applicable_correction_mean_semantics_are_supported_for_nonzero_bias():
    source, batch = _valid()
    source["source_blocks"][0]["source_mean_vector"][0] = -0.006
    batch = _batch(source, batch["evidence_records"])
    record = batch["mean_correction_evidence_records"][0]
    record["mean_semantics"] = "NO_APPLICABLE_CORRECTION_BIAS_MODELLED"
    record["correction_applied"] = False
    record["correction_event_id"] = None
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"


def test_applied_correction_mean_requires_unique_event_identity():
    source, batch = _valid()
    source["source_blocks"][0]["source_mean_vector"][0] = 0.004
    batch = _batch(source, batch["evidence_records"])
    record = batch["mean_correction_evidence_records"][0]
    record["mean_semantics"] = "RESIDUAL_BIAS_AFTER_CORRECTION"
    record["correction_applied"] = True
    record["correction_record_reference"] = "calibration/correction-log.csv#record-17"
    record["correction_event_id"] = None
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH"
    assert "mean_correction_evidence_records[0].correction_event_id" in result["missing"]


def test_unapplied_planned_correction_requires_event_identity_and_no_applied_record():
    source, batch = _valid()
    source["source_blocks"][0]["source_mean_vector"][0] = -0.006
    batch = _batch(source, batch["evidence_records"])
    record = batch["mean_correction_evidence_records"][0]
    record["mean_semantics"] = "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL"
    record["correction_event_id"] = None
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert result["status"] == "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH"
    assert "mean_correction_evidence_records[0].correction_event_id" in result["missing"]
    record["correction_event_id"] = "PLANNED-CORRECTION-001"
    record["correction_record_reference"] = "calibration/correction-log.csv#not-applied"
    result = MODEL.normalize_uncertainty_evidence_batch(batch, source)
    assert "UNAPPLIED_CORRECTION_MUST_NOT_HAVE_APPLIED_RECORD_REFERENCE" in " ".join(result["issues"])
