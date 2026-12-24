import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/tr24x5_v3_registration_uncertainty_model_v1.py"
SPEC = importlib.util.spec_from_file_location("registration_uncertainty_model", SCRIPT)
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)


def _block(source_id, parameter_ids, covariance, effects, mean=None):
    dimension = len(parameter_ids)
    return {
        "source_id": source_id,
        "source_type": "TEST_SOURCE",
        "distribution": "MULTIVARIATE_NORMAL",
        "within_block_relationship": "FULL_COVARIANCE_MATRIX",
        "within_block_independence_evidence_reference": None,
        "source_standard_uncertainties": None,
        "source_reference": f"tests/fixtures/{source_id}.md#source",
        "covariance_evidence_reference": f"tests/fixtures/{source_id}.md#covariance",
        "independence_basis_reference": f"tests/fixtures/{source_id}.md#independence",
        "source_parameter_ids": parameter_ids,
        "source_parameter_units": ["mm"] * dimension,
        "source_mean_vector": mean if mean is not None else [0.0] * dimension,
        "source_covariance_matrix": covariance,
        "effects": effects,
    }


def _effect(target, coefficients, dimension):
    return {
        "target_parameter": target,
        "sensitivity_coefficients": coefficients,
        "sensitivity_coefficient_units": ["mm/mm"] * dimension,
    }


def _model(blocks, zero=None):
    return {
        "schema": "tr24x5_v3_registration_uncertainty_source_model_v1",
        "model_reference": "tests/fixtures/model.md#model",
        "review_authority": "SYNTHETIC TEST REVIEWER",
        "between_block_relationship": "INDEPENDENT_SOURCE_BLOCKS",
        "between_block_independence_evidence_reference": "tests/fixtures/model.md#independence",
        "source_blocks": blocks,
        "zero_uncertainty_target_parameters": zero or [],
    }


def test_single_source_block_propagates_mean_and_covariance():
    targets = ["q1_mm", "q2_mm"]
    block = _block(
        "joint-calibration",
        ["bias_a", "bias_b"],
        [[4.0, 1.0], [1.0, 9.0]],
        [_effect("q1_mm", [1.0, 2.0], 2), _effect("q2_mm", [0.0, 1.0], 2)],
        mean=[0.5, -0.25],
    )
    mean, covariance, summary, missing, issues = MODEL.build_joint_input_distribution(
        _model([block]), targets,
    )
    assert not missing
    assert not issues
    assert mean == pytest.approx([0.0, -0.25])
    expected = np.array([[44.0, 19.0], [19.0, 9.0]])
    assert np.asarray(covariance) == pytest.approx(expected)
    assert summary["source_block_count"] == 1
    assert summary["source_parameter_count"] == 2
    assert summary["effect_count"] == 2


def test_independent_source_blocks_add_covariances_without_cross_terms():
    targets = ["q1_mm"]
    block_a = _block("a", ["a1"], [[4.0]], [_effect("q1_mm", [2.0], 1)])
    block_b = _block("b", ["b1"], [[9.0]], [_effect("q1_mm", [-1.0], 1)])
    mean, covariance, _, missing, issues = MODEL.build_joint_input_distribution(
        _model([block_a, block_b]), targets,
    )
    assert not missing
    assert not issues
    assert mean == pytest.approx([0.0])
    assert np.asarray(covariance) == pytest.approx(np.asarray([[25.0]]))


def test_one_source_parameter_can_create_common_correlation_across_points():
    targets = ["local:P1:X_mm", "portal_global:P1:X_mm"]
    common = _block(
        "common-datum-reference",
        ["datum_x"],
        [[0.04]],
        [_effect(targets[0], [1.0], 1), _effect(targets[1], [1.0], 1)],
    )
    _, covariance, _, missing, issues = MODEL.build_joint_input_distribution(
        _model([common]), targets,
    )
    assert not missing
    assert not issues
    assert np.asarray(covariance) == pytest.approx(np.asarray([[0.04, 0.04], [0.04, 0.04]]))


def test_zero_uncertainty_parameter_requires_rationale_evidence_and_authority():
    targets = ["q1_mm", "q2_mm"]
    block = _block("measured-q1", ["noise"], [[0.01]], [_effect("q1_mm", [1.0], 1)])
    zero = [{
        "target_parameter": "q2_mm",
        "rationale": "A documented exact constant in this model.",
        "evidence_reference": "tests/fixtures/constants.md#q2",
        "review_authority": "SYNTHETIC REVIEWER",
    }]
    mean, covariance, summary, missing, issues = MODEL.build_joint_input_distribution(
        _model([block], zero), targets,
    )
    assert not missing
    assert not issues
    assert mean == pytest.approx([0.0, 0.0])
    assert np.asarray(covariance) == pytest.approx(np.asarray([[0.01, 0.0], [0.0, 0.0]]))
    assert summary["zero_uncertainty_target_count"] == 1


def test_missing_independence_evidence_blocks_source_model():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    block["independence_basis_reference"] = None
    _, _, summary, missing, issues = MODEL.build_joint_input_distribution(
        _model([block]), ["q1_mm"],
    )
    assert missing
    assert not issues
    assert summary["source_model_status"] == "BLOCKED_INCOMPLETE_SOURCE_MODEL"


def test_non_independent_between_block_relationship_is_rejected():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    model = _model([block])
    model["between_block_relationship"] = "UNKNOWN_CORRELATION"
    _, _, _, _, issues = MODEL.build_joint_input_distribution(model, ["q1_mm"])
    assert "UNSUPPORTED_UNCERTAINTY_SOURCE_BLOCK_RELATIONSHIP" in issues


@pytest.mark.parametrize(
    "covariance,expected_issue",
    [
        ([[1.0, 0.2], [0.1, 1.0]], "COVARIANCE_MATRIX_NOT_SYMMETRIC"),
        ([[1.0, 2.0], [2.0, 1.0]], "COVARIANCE_MATRIX_NOT_POSITIVE_SEMIDEFINITE"),
        ([[-1.0]], "COVARIANCE_MATRIX_NEGATIVE_VARIANCE"),
        ([[0.0]], "COVARIANCE_MATRIX_ZERO_SOURCE_VARIANCE"),
    ],
)
def test_invalid_source_covariance_is_rejected(covariance, expected_issue):
    dimension = len(covariance)
    block = _block(
        "bad-source",
        [f"p{i}" for i in range(dimension)],
        covariance,
        [_effect("q1_mm", [1.0] + [0.0] * (dimension - 1), dimension)],
    )
    _, _, _, _, issues = MODEL.build_joint_input_distribution(_model([block]), ["q1_mm"])
    assert any(expected_issue in issue for issue in issues)


def test_unmodeled_target_parameter_is_not_assumed_exact():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    _, _, _, missing, issues = MODEL.build_joint_input_distribution(
        _model([block]), ["q1_mm", "q2_mm"],
    )
    assert "uncertainty_source_model.target_parameter_model_or_zero_declaration[q2_mm]" in missing
    assert not issues


def test_duplicate_source_ids_and_unknown_target_effect_are_rejected():
    block_a = _block("same", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    block_b = _block("same", ["b1"], [[1.0]], [_effect("unknown_mm", [1.0], 1)])
    _, _, _, _, issues = MODEL.build_joint_input_distribution(
        _model([block_a, block_b]), ["q1_mm"],
    )
    assert "DUPLICATE_REGISTRATION_UNCERTAINTY_SOURCE_ID:same" in issues


def test_effect_sensitivity_requires_matching_dimension_and_units():
    block = _block("a", ["a1", "a2"], [[1.0, 0.0], [0.0, 1.0]], [])
    block["effects"] = [{
        "target_parameter": "q1_mm",
        "sensitivity_coefficients": [1.0],
        "sensitivity_coefficient_units": ["mm/mm"],
    }]
    _, _, _, _, issues = MODEL.build_joint_input_distribution(_model([block]), ["q1_mm"])
    assert any("EFFECT_SENSITIVITY_SHAPE_INVALID" in item for item in issues)


def test_effect_sensitivity_units_must_match_target_and_source_units():
    block = _block("a", ["angle"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    block["source_parameter_units"] = ["rad"]
    block["effects"][0]["sensitivity_coefficient_units"] = ["mm/mm"]
    _, _, _, _, issues = MODEL.build_joint_input_distribution(_model([block]), ["q1_mm"])
    assert any("EFFECT_SENSITIVITY_UNITS_MISMATCH" in item for item in issues)


def test_covariance_block_can_represent_correlated_millimetre_and_radian_sources():
    block = _block(
        "mixed-unit-sources",
        ["translation_bias", "rotation_bias"],
        [[0.04, 0.001], [0.001, 0.0004]],
        [{
            "target_parameter": "q1_mm",
            "sensitivity_coefficients": [1.0, 10.0],
            "sensitivity_coefficient_units": ["mm/mm", "mm/rad"],
        }],
    )
    block["source_parameter_units"] = ["mm", "rad"]
    _, covariance, _, missing, issues = MODEL.build_joint_input_distribution(
        _model([block]), ["q1_mm"],
    )
    assert not missing
    assert not issues
    assert np.asarray(covariance) == pytest.approx(np.asarray([[0.1]]))


def test_missing_source_parameter_units_blocks_cleanly():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    block["source_parameter_units"] = None
    _, _, summary, missing, issues = MODEL.build_joint_input_distribution(
        _model([block]), ["q1_mm"],
    )
    assert missing
    assert not issues
    assert summary["source_model_status"] == "BLOCKED_INCOMPLETE_SOURCE_MODEL"


def test_fixed_target_declaration_must_have_review_and_evidence():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    zero = [{"target_parameter": "q2_mm", "rationale": "No variation by design."}]
    _, _, summary, missing, issues = MODEL.build_joint_input_distribution(
        _model([block], zero), ["q1_mm", "q2_mm"],
    )
    assert missing
    assert not issues
    assert summary["source_model_status"] == "BLOCKED_INCOMPLETE_SOURCE_MODEL"


def test_non_normal_source_block_is_rejected_under_joint_normal_model():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    block["distribution"] = "RECTANGULAR"
    _, _, _, _, issues = MODEL.build_joint_input_distribution(_model([block]), ["q1_mm"])
    assert "REGISTRATION_UNCERTAINTY_SOURCE_BLOCK_0_UNSUPPORTED_SOURCE_DISTRIBUTION" in issues


def test_unknown_source_model_schema_is_rejected():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    model = _model([block])
    model["schema"] = "tr24x5_v3_registration_uncertainty_source_model_v0"
    _, _, _, _, issues = MODEL.build_joint_input_distribution(model, ["q1_mm"])
    assert "UNSUPPORTED_REGISTRATION_UNCERTAINTY_SOURCE_MODEL_SCHEMA" in issues


def test_missing_global_independence_evidence_blocks_source_model():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    model = _model([block])
    model["between_block_independence_evidence_reference"] = None
    _, _, summary, missing, issues = MODEL.build_joint_input_distribution(model, ["q1_mm"])
    assert missing
    assert not issues
    assert summary["source_model_status"] == "BLOCKED_INCOMPLETE_SOURCE_MODEL"


def test_zero_sensitivity_effect_cannot_stand_in_for_an_exact_target_declaration():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [0.0], 1)])
    _, _, _, _, issues = MODEL.build_joint_input_distribution(_model([block]), ["q1_mm"])
    assert "REGISTRATION_UNCERTAINTY_SOURCE_BLOCK_0_EFFECT_ZERO_SENSITIVITY_VECTOR:q1_mm" in issues


def test_independent_source_parameters_build_diagonal_covariance_without_matrix():
    block = _block("independent", ["u1", "u2", "u3"], None, [
        _effect("q1_mm", [1.0, 0.0, 0.0], 3),
        _effect("q2_mm", [0.0, 1.0, 0.0], 3),
    ])
    block["within_block_relationship"] = "INDEPENDENT_SOURCE_PARAMETERS"
    block["within_block_independence_evidence_reference"] = "tests/fixtures/independent.md#evidence"
    block["source_standard_uncertainties"] = [0.1, 0.2, 0.3]
    block["source_covariance_matrix"] = None
    _, covariance, _, missing, issues = MODEL.build_joint_input_distribution(
        _model([block]), ["q1_mm", "q2_mm"],
    )
    assert not missing
    assert not issues
    assert np.asarray(covariance) == pytest.approx(np.asarray([[0.01, 0.0], [0.0, 0.04]]))


def test_independent_source_parameters_require_evidence_for_zero_cross_covariance():
    block = _block("independent", ["u1"], None, [_effect("q1_mm", [1.0], 1)])
    block["within_block_relationship"] = "INDEPENDENT_SOURCE_PARAMETERS"
    block["source_standard_uncertainties"] = [0.1]
    block["source_covariance_matrix"] = None
    _, _, summary, missing, issues = MODEL.build_joint_input_distribution(
        _model([block]), ["q1_mm"],
    )
    assert missing
    assert not issues
    assert summary["source_model_status"] == "BLOCKED_INCOMPLETE_SOURCE_MODEL"


def test_source_model_digest_is_stable_and_sensitive_to_input_changes():
    block = _block("a", ["a1"], [[1.0]], [_effect("q1_mm", [1.0], 1)])
    model = _model([block])
    first = MODEL.build_joint_input_distribution(model, ["q1_mm"])[2]["source_model_sha256"]
    second = MODEL.build_joint_input_distribution(model, ["q1_mm"])[2]["source_model_sha256"]
    model["source_blocks"][0]["source_mean_vector"][0] = 0.25
    changed = MODEL.build_joint_input_distribution(model, ["q1_mm"])[2]["source_model_sha256"]
    assert len(first) == 64
    assert first == second
    assert first != changed


def test_zero_variance_source_parameter_is_rejected_inside_a_full_covariance_block():
    block = _block(
        "source-with-hidden-zero",
        ["exact", "uncertain"],
        [[0.0, 0.0], [0.0, 1.0]],
        [_effect("q1_mm", [0.0, 1.0], 2)],
    )
    block["source_covariance_matrix"] = [[0.0, 0.0], [0.0, 1.0]]
    _, _, _, _, issues = MODEL.build_joint_input_distribution(_model([block]), ["q1_mm"])
    assert "REGISTRATION_UNCERTAINTY_SOURCE_BLOCK_0_COVARIANCE_MATRIX_ZERO_SOURCE_VARIANCE" in issues


def test_zero_standard_uncertainty_source_parameter_is_rejected():
    block = _block("source-with-zero", ["p1", "p2"], None, [
        _effect("q1_mm", [1.0, 0.0], 2),
        _effect("q2_mm", [0.0, 1.0], 2),
    ])
    block["within_block_relationship"] = "INDEPENDENT_SOURCE_PARAMETERS"
    block["within_block_independence_evidence_reference"] = "tests/fixtures/independent.md#evidence"
    block["source_standard_uncertainties"] = [0.0, 0.1]
    block["source_covariance_matrix"] = None
    _, _, _, _, issues = MODEL.build_joint_input_distribution(_model([block]), ["q1_mm", "q2_mm"])
    assert "REGISTRATION_UNCERTAINTY_SOURCE_BLOCK_0_SOURCE_STANDARD_UNCERTAINTIES_ZERO_SOURCE_VARIANCE" in issues
