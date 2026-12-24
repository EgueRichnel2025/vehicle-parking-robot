#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Estimate empirical cross-frame covariance from explicitly paired campaigns.

The result is a validation candidate only. It is never inserted automatically
into the registration uncertainty source model and does not choose a distribution.
"""
from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any

import numpy as np

SCHEMA = "tr24x5_v3_cross_frame_repeatability_v1"
LOCAL_FRAME = "TOOL_CAD_LOCAL"
PORTAL_FRAME = "V3_PORTAL_GLOBAL"
PAIRING_METHODS = {
    "SYNCHRONIZED_REACQUISITION",
    "SAME_CONTROLLED_ENVIRONMENTAL_CYCLE",
    "COMMON_REFERENCE_REACQUISITION",
}
CONDITION_FIELDS = (
    "survey_date",
    "measurement_session_id",
    "measured_by",
    "instrument_id",
    "measurement_method",
    "operating_conditions_reference",
    "coordinate_frame",
)


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


ACQUISITION_CONTEXT_NUMERIC_FIELDS = (
    "ambient_temperature_c",
    "relative_humidity_percent",
    "ambient_pressure_kpa",
    "instrument_temperature_c",
)
ACQUISITION_CONTEXT_STATE_FIELDS = (
    "setup_state_id",
    "mounting_state_id",
)


def _read_acquisition_context(
    context: Any,
    label: str,
    pair_id: str,
    issues: list[str],
) -> dict[str, Any] | None:
    """Validate optional per-round environment, setup and intervention metadata."""
    if context is None:
        return {}
    if not isinstance(context, dict):
        issues.append(f"ACQUISITION_CONTEXT_MUST_BE_AN_OBJECT:{label}:{pair_id}")
        return None

    normalized: dict[str, Any] = {}
    for field in ACQUISITION_CONTEXT_NUMERIC_FIELDS:
        if field not in context:
            continue
        value = context[field]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            issues.append(f"INVALID_ACQUISITION_CONTEXT_VALUE:{label}:{pair_id}:{field}")
            continue
        numeric_value = float(value)
        if field == "relative_humidity_percent" and not 0.0 <= numeric_value <= 100.0:
            issues.append(f"ACQUISITION_CONTEXT_OUT_OF_RANGE:{label}:{pair_id}:{field}")
            continue
        if field == "ambient_pressure_kpa" and numeric_value <= 0.0:
            issues.append(f"ACQUISITION_CONTEXT_OUT_OF_RANGE:{label}:{pair_id}:{field}")
            continue
        normalized[field] = numeric_value

    for field in ACQUISITION_CONTEXT_STATE_FIELDS:
        if field not in context:
            continue
        value = context[field]
        if not _nonempty_string(value):
            issues.append(f"INVALID_ACQUISITION_CONTEXT_STATE_ID:{label}:{pair_id}:{field}")
            continue
        normalized[field] = value.strip()

    environmental_values_present = any(field in normalized for field in ACQUISITION_CONTEXT_NUMERIC_FIELDS)
    if environmental_values_present:
        for field in ("environmental_sensor_reference", "environmental_evidence_reference"):
            value = context.get(field)
            if not _nonempty_string(value):
                issues.append(f"ENVIRONMENTAL_CONTEXT_EVIDENCE_REQUIRED:{label}:{pair_id}:{field}")
            else:
                normalized[field] = value.strip()
        recorded_at = context.get("environmental_recorded_at")
        timestamp_pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
        if not _nonempty_string(recorded_at) or not re.fullmatch(timestamp_pattern, recorded_at.strip()):
            issues.append(f"ENVIRONMENTAL_CONTEXT_TIMESTAMP_REQUIRES_UTC_OFFSET:{label}:{pair_id}")
        else:
            try:
                parsed_recorded_at = datetime.fromisoformat(recorded_at.strip().replace("Z", "+00:00"))
            except ValueError:
                parsed_recorded_at = None
            if parsed_recorded_at is None or parsed_recorded_at.utcoffset() is None:
                issues.append(f"ENVIRONMENTAL_CONTEXT_TIMESTAMP_REQUIRES_UTC_OFFSET:{label}:{pair_id}")
            else:
                normalized["environmental_recorded_at"] = recorded_at.strip()

    if any(field in normalized for field in ACQUISITION_CONTEXT_STATE_FIELDS):
        state_evidence = context.get("setup_state_evidence_reference")
        if not _nonempty_string(state_evidence):
            issues.append(f"SETUP_STATE_EVIDENCE_REFERENCE_REQUIRED:{label}:{pair_id}")
        else:
            normalized["setup_state_evidence_reference"] = state_evidence.strip()

    intervention = context.get("intervention_since_previous_pair", False)
    if not isinstance(intervention, bool):
        issues.append(f"INVALID_INTERVENTION_FLAG:{label}:{pair_id}")
    else:
        normalized["intervention_since_previous_pair"] = intervention
    evidence = context.get("intervention_evidence_reference")
    if intervention is True:
        if not _nonempty_string(evidence):
            issues.append(f"INTERVENTION_EVIDENCE_REFERENCE_REQUIRED:{label}:{pair_id}")
        else:
            normalized["intervention_evidence_reference"] = evidence.strip()
    elif evidence is not None:
        issues.append(f"INTERVENTION_EVIDENCE_WITHOUT_DECLARED_INTERVENTION:{label}:{pair_id}")

    return normalized


def _unique_ids(value: Any, field: str, missing: list[str], issues: list[str], minimum: int = 1) -> list[str]:
    if not isinstance(value, list) or len(value) < minimum or any(not _nonempty_string(item) for item in value):
        missing.append(field)
        return []
    normalized = [item.strip() for item in value]
    if len(set(normalized)) != len(normalized):
        issues.append(f"DUPLICATE_IDS:{field}")
    return normalized


def _read_campaign(
    campaign: Any,
    label: str,
    expected_frame: str,
    missing: list[str],
    issues: list[str],
) -> dict[str, Any] | None:
    if not isinstance(campaign, dict):
        missing.append(label)
        return None

    campaign_id = campaign.get("campaign_id")
    if not _nonempty_string(campaign_id):
        missing.append(f"{label}.campaign_id")
        campaign_id = None
    target_ids = _unique_ids(campaign.get("target_parameter_ids"), f"{label}.target_parameter_ids", missing, issues)
    component_ids = _unique_ids(campaign.get("repeatability_component_ids"), f"{label}.repeatability_component_ids", missing, issues)
    if not _nonempty_string(campaign.get("component_scope_evidence_reference")):
        missing.append(f"{label}.component_scope_evidence_reference")
    if campaign.get("unit") != "mm":
        issues.append(f"UNSUPPORTED_OR_INCONSISTENT_UNIT:{label}:expected_mm")
    if not _nonempty_string(campaign.get("coordinate_frame_definition_reference")):
        missing.append(f"{label}.coordinate_frame_definition_reference")

    rounds = campaign.get("survey_rounds")
    if not isinstance(rounds, list) or len(rounds) < 2:
        missing.append(f"{label}.at_least_two_rounds")
        rounds = []

    pair_rows: dict[str, list[float]] = {}
    pair_round_ids: dict[str, str] = {}
    pair_sequences: dict[str, int] = {}
    pair_contexts: dict[str, dict[str, Any]] = {}
    round_ids: list[str] = []
    sequence_ids: list[int] = []
    common_conditions: dict[str, str] | None = None
    for index, record in enumerate(rounds):
        prefix = f"{label}.survey_rounds[{index}]"
        if not isinstance(record, dict):
            issues.append(f"ROUND_NOT_AN_OBJECT:{prefix}")
            continue
        round_id = record.get("round_id")
        pair_id = record.get("pair_id")
        sequence = record.get("acquisition_sequence")
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            missing.append(f"{prefix}.acquisition_sequence_positive_integer")
            sequence = None
        elif sequence > 2**53:
            issues.append(f"ACQUISITION_SEQUENCE_EXCEEDS_EXACT_FLOAT_INTEGER_RANGE:{label}:{sequence}")
            sequence = None
        elif sequence in sequence_ids:
            issues.append(f"DUPLICATE_ACQUISITION_SEQUENCE:{label}:{sequence}")
        else:
            sequence_ids.append(sequence)
        if not _nonempty_string(round_id):
            missing.append(f"{prefix}.round_id")
            round_id = None
        elif round_id.strip() in round_ids:
            issues.append(f"DUPLICATE_ROUND_ID:{label}:{round_id}")
        else:
            round_id = round_id.strip()
            round_ids.append(round_id)
        if not _nonempty_string(pair_id):
            missing.append(f"{prefix}.pair_id")
            continue
        pair_id = pair_id.strip()
        if pair_id in pair_rows:
            issues.append(f"DUPLICATE_PAIR_ID:{label}:{pair_id}")
            continue

        conditions = record.get("conditions")
        if not isinstance(conditions, dict):
            missing.append(f"{prefix}.conditions")
            continue
        normalized_conditions: dict[str, str] = {}
        for field in CONDITION_FIELDS:
            value = conditions.get(field)
            if not _nonempty_string(value):
                missing.append(f"{prefix}.conditions.{field}")
            else:
                normalized_conditions[field] = value.strip()
        if len(normalized_conditions) == len(CONDITION_FIELDS):
            if normalized_conditions["coordinate_frame"] != expected_frame:
                issues.append(f"UNEXPECTED_COORDINATE_FRAME:{label}:{pair_id}:{normalized_conditions['coordinate_frame']}")
            if common_conditions is None:
                common_conditions = normalized_conditions
            elif normalized_conditions != common_conditions:
                issues.append(f"MIXED_CAMPAIGN_CONDITIONS:{label}:{pair_id}")

        acquisition_context = _read_acquisition_context(
            record.get("acquisition_context"), label, pair_id, issues
        )

        points = record.get("points")
        if not isinstance(points, dict):
            missing.append(f"{prefix}.points")
            continue
        if set(points) != set(target_ids):
            missing.append(f"{prefix}.complete_target_set")
            continue
        vector: list[float] = []
        valid = True
        for target_id in target_ids:
            xyz = points.get(target_id)
            if not isinstance(xyz, list) or len(xyz) != 3:
                missing.append(f"{prefix}.points.{target_id}.xyz_mm")
                valid = False
                continue
            for axis, value in zip("XYZ", xyz):
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                    issues.append(f"NONFINITE_OR_INVALID_COORDINATE:{label}:{pair_id}:{target_id}:{axis}")
                    valid = False
                else:
                    vector.append(float(value))
        if (
            valid
            and acquisition_context is not None
            and len(vector) == 3 * len(target_ids)
            and isinstance(round_id, str)
            and isinstance(sequence, int)
        ):
            pair_rows[pair_id] = vector
            pair_round_ids[pair_id] = round_id
            pair_sequences[pair_id] = sequence
            pair_contexts[pair_id] = acquisition_context

    return {
        "campaign_id": campaign_id.strip() if isinstance(campaign_id, str) and campaign_id.strip() else None,
        "target_ids": target_ids,
        "component_ids": component_ids,
        "pair_rows": pair_rows,
        "pair_round_ids": pair_round_ids,
        "pair_sequences": pair_sequences,
        "pair_contexts": pair_contexts,
        "round_ids": round_ids,
        "sequence_ids": sequence_ids,
        "conditions": common_conditions,
        "coordinate_frame_definition_reference": campaign.get("coordinate_frame_definition_reference"),
        "component_scope_evidence_reference": campaign.get("component_scope_evidence_reference"),
    }


def _blocked_holdout_prediction_diagnostics(
    joint_observations: np.ndarray,
    local_dimension: int,
    local_campaign: dict[str, Any],
    portal_campaign: dict[str, Any],
    pair_order: list[str],
    parameter_names: list[str],
    *,
    training_pair_count: int | None = None,
    minimum_holdout_pair_count: int = 6,
    method: str = "CHRONOLOGICAL_BLOCKED_HOLDOUT_ADDITIVE_OLS",
) -> dict[str, Any]:
    """Evaluate the additive context model on a chronological pair holdout.

    Predictor eligibility and scaling are learned from the training prefix only.
    The final acquisition block is never used to fit coefficients.
    """
    pair_count = len(pair_order)
    if training_pair_count is None:
        holdout_count = max(minimum_holdout_pair_count, int(math.ceil(pair_count * 0.25)))
        train_count = pair_count - holdout_count
    else:
        train_count = int(training_pair_count)
        holdout_count = pair_count - train_count
    result: dict[str, Any] = {
        "method": method,
        "status": "NOT_COMPUTABLE_INSUFFICIENT_TRAINING_OR_HOLDOUT_PAIRS",
        "available": False,
        "paired_round_count": pair_count,
        "training_pair_count": train_count,
        "holdout_pair_count": holdout_count,
        "minimum_holdout_pair_count": minimum_holdout_pair_count,
        "minimum_training_residual_degrees_of_freedom": 3,
        "training_pair_ids": pair_order[:train_count],
        "holdout_pair_ids": pair_order[train_count:],
        "predictor_names": [],
        "predictor_coverage": [],
        "training_design_rank": None,
        "training_design_column_count": None,
        "training_residual_degrees_of_freedom": None,
        "coordinate_metrics": [],
        "pooled_metrics": None,
        "holdout_cross_frame_residual_covariance_mm2": None,
        "holdout_cross_frame_residual_covariance_rank": None,
        "pair_predictions": [],
        "interpretation": (
            "OUT_OF_SAMPLE_CONDITIONAL_MEAN_CHECK_ONLY; CHRONOLOGICAL_SUFFIX_HOLDOUT; "
            "TRAINING_ONLY_SCALING_AND_COEFFICIENTS; NOT_A_COVARIANCE_ACCEPTANCE_TEST"
        ),
    }
    if train_count < 8 or holdout_count < minimum_holdout_pair_count or train_count >= pair_count:
        return result

    training_indices = np.arange(train_count, dtype=int)
    holdout_indices = np.arange(train_count, pair_count, dtype=int)
    features_train: list[np.ndarray] = []
    features_holdout: list[np.ndarray] = []
    feature_names: list[str] = []
    coverage: list[dict[str, Any]] = []
    context_predictor_count = 0

    sequences = np.asarray(
        [local_campaign["pair_sequences"][pair_id] for pair_id in pair_order], dtype=float
    )
    sequence_center = float(np.mean(sequences[training_indices]))
    sequence_scale = float(np.std(sequences[training_indices]))
    if sequence_scale > 0.0:
        features_train.append((sequences[training_indices] - sequence_center) / sequence_scale)
        features_holdout.append((sequences[holdout_indices] - sequence_center) / sequence_scale)
        feature_names.append("acquisition_sequence_linear_trend")
        coverage.append({
            "candidate_predictor": "acquisition_sequence_linear_trend",
            "status": "INCLUDED_TRAINING_PREFIX_STANDARDIZATION",
            "training_mean": sequence_center,
            "training_scale": sequence_scale,
        })

    for frame_label, campaign in (("local", local_campaign), ("portal_global", portal_campaign)):
        contexts = campaign.get("pair_contexts", {})
        for field in ACQUISITION_CONTEXT_NUMERIC_FIELDS:
            values = [contexts.get(pair_id, {}).get(field) for pair_id in pair_order]
            train_values = values[:train_count]
            holdout_values = values[train_count:]
            feature_name = f"{frame_label}:{field}"
            if any(value is None for value in train_values):
                coverage.append({"candidate_predictor": feature_name, "status": "OMITTED_INCOMPLETE_TRAINING_COVERAGE"})
                continue
            if any(value is None for value in holdout_values):
                result.update({
                    "status": "NOT_COMPUTABLE_INCOMPLETE_HOLDOUT_PREDICTOR",
                    "unavailable_holdout_predictor": feature_name,
                    "predictor_coverage": coverage,
                })
                return result
            train_array = np.asarray(train_values, dtype=float)
            holdout_array = np.asarray(holdout_values, dtype=float)
            unique_count = int(np.unique(train_array).size)
            scale = float(np.std(train_array))
            if unique_count < 3 or scale <= 0.0:
                coverage.append({
                    "candidate_predictor": feature_name,
                    "status": "OMITTED_INSUFFICIENT_TRAINING_VARIATION",
                    "training_distinct_value_count": unique_count,
                })
                continue
            center = float(np.mean(train_array))
            features_train.append((train_array - center) / scale)
            features_holdout.append((holdout_array - center) / scale)
            feature_names.append(feature_name)
            context_predictor_count += 1
            coverage.append({
                "candidate_predictor": feature_name,
                "status": "INCLUDED_TRAINING_PREFIX_STANDARDIZATION",
                "training_distinct_value_count": unique_count,
                "training_mean": center,
                "training_scale": scale,
                "training_minimum": float(np.min(train_array)),
                "training_maximum": float(np.max(train_array)),
                "holdout_minimum": float(np.min(holdout_array)),
                "holdout_maximum": float(np.max(holdout_array)),
                "holdout_values_outside_training_range_count": int(np.sum(
                    (holdout_array < np.min(train_array)) | (holdout_array > np.max(train_array))
                )),
            })

        for state_field in ACQUISITION_CONTEXT_STATE_FIELDS:
            states = [contexts.get(pair_id, {}).get(state_field) for pair_id in pair_order]
            train_states = states[:train_count]
            holdout_states = states[train_count:]
            feature_name = f"{frame_label}:{state_field}"
            if any(state is None for state in train_states):
                coverage.append({"candidate_predictor": feature_name, "status": "OMITTED_INCOMPLETE_TRAINING_COVERAGE"})
                continue
            if any(state is None for state in holdout_states):
                result.update({
                    "status": "NOT_COMPUTABLE_INCOMPLETE_HOLDOUT_PREDICTOR",
                    "unavailable_holdout_predictor": feature_name,
                    "predictor_coverage": coverage,
                })
                return result
            counts = {state: train_states.count(state) for state in set(train_states)}
            if len(counts) < 2 or any(count < 2 for count in counts.values()):
                unseen = sorted(set(holdout_states) - set(counts))
                if unseen:
                    result.update({
                        "status": "NOT_COMPUTABLE_UNSEEN_HOLDOUT_CONFIGURATION_STATE",
                        "unseen_holdout_states": {feature_name: unseen},
                        "predictor_coverage": coverage,
                    })
                    return result
                coverage.append({
                    "candidate_predictor": feature_name,
                    "status": "OMITTED_INSUFFICIENT_TRAINING_STATE_REPLICATION",
                    "training_state_group_sizes": counts,
                })
                continue
            unseen = sorted(set(holdout_states) - set(counts))
            if unseen:
                result.update({
                    "status": "NOT_COMPUTABLE_UNSEEN_HOLDOUT_CONFIGURATION_STATE",
                    "unseen_holdout_states": {feature_name: unseen},
                    "predictor_coverage": coverage,
                })
                return result
            baseline_state = sorted(counts)[0]
            for state in sorted(counts):
                if state == baseline_state:
                    continue
                features_train.append(np.asarray([1.0 if value == state else 0.0 for value in train_states]))
                features_holdout.append(np.asarray([1.0 if value == state else 0.0 for value in holdout_states]))
                feature_names.append(f"{frame_label}:{state_field}={state}")
                context_predictor_count += 1
            coverage.append({
                "candidate_predictor": feature_name,
                "status": "INCLUDED_TRAINING_REFERENCE_STATE_DUMMIES",
                "training_state_group_sizes": counts,
                "reference_state": baseline_state,
            })

        intervention_values = [
            contexts.get(pair_id, {}).get("intervention_since_previous_pair") for pair_id in pair_order
        ]
        feature_name = f"{frame_label}:declared_intervention_boundary"
        train_events = intervention_values[:train_count]
        holdout_events = intervention_values[train_count:]
        if all(isinstance(value, bool) for value in train_events) and len(set(train_events)) > 1:
            if not all(isinstance(value, bool) for value in holdout_events):
                result.update({
                    "status": "NOT_COMPUTABLE_INCOMPLETE_HOLDOUT_PREDICTOR",
                    "unavailable_holdout_predictor": feature_name,
                    "predictor_coverage": coverage,
                })
                return result
            features_train.append(np.asarray([1.0 if value else 0.0 for value in train_events]))
            features_holdout.append(np.asarray([1.0 if value else 0.0 for value in holdout_events]))
            feature_names.append(feature_name)
            context_predictor_count += 1
            coverage.append({"candidate_predictor": feature_name, "status": "INCLUDED_DOCUMENTED_EVENT_FLAG"})
        elif any(value is not None for value in train_events + holdout_events):
            if all(isinstance(value, bool) for value in train_events) and any(value != train_events[0] for value in holdout_events):
                result.update({
                    "status": "NOT_COMPUTABLE_UNSEEN_HOLDOUT_EVENT_FLAG",
                    "unseen_holdout_event_values": sorted(set(holdout_events) - set(train_events)),
                    "predictor_coverage": coverage,
                })
                return result
            coverage.append({
                "candidate_predictor": feature_name,
                "status": "OMITTED_INCOMPLETE_OR_CONSTANT_TRAINING_EVENT_FLAG",
            })

    if context_predictor_count == 0:
        result.update({
            "status": "NOT_COMPUTABLE_NO_ELIGIBLE_CONTEXT_PREDICTORS",
            "predictor_names": feature_names,
            "predictor_coverage": coverage,
        })
        return result

    train_design = np.column_stack([np.ones(train_count), *features_train])
    holdout_design = np.column_stack([np.ones(holdout_count), *features_holdout])
    design_rank = int(np.linalg.matrix_rank(train_design))
    residual_df = train_count - design_rank
    result.update({
        "predictor_names": feature_names,
        "predictor_coverage": coverage,
        "training_design_rank": design_rank,
        "training_design_column_count": int(train_design.shape[1]),
        "training_residual_degrees_of_freedom": residual_df,
    })
    if design_rank < train_design.shape[1]:
        result["status"] = "NOT_COMPUTABLE_RANK_DEFICIENT_TRAINING_DESIGN"
        return result
    if residual_df < 3:
        result["status"] = "NOT_COMPUTABLE_INSUFFICIENT_TRAINING_RESIDUAL_DEGREES_OF_FREEDOM"
        return result

    train_targets = joint_observations[training_indices, :]
    holdout_targets = joint_observations[holdout_indices, :]
    coefficients, _, _, _ = np.linalg.lstsq(train_design, train_targets, rcond=None)
    predictions = holdout_design @ coefficients
    residuals = holdout_targets - predictions
    baseline_predictions = np.repeat(train_targets.mean(axis=0, keepdims=True), holdout_count, axis=0)
    baseline_errors = holdout_targets - baseline_predictions
    coordinate_metrics: list[dict[str, Any]] = []
    for index, parameter_name in enumerate(parameter_names):
        mse = float(np.mean(residuals[:, index] ** 2))
        baseline_mse = float(np.mean(baseline_errors[:, index] ** 2))
        coordinate_metrics.append({
            "parameter": parameter_name,
            "rmse_mm": float(math.sqrt(mse)),
            "mae_mm": float(np.mean(np.abs(residuals[:, index]))),
            "baseline_training_mean_rmse_mm": float(math.sqrt(baseline_mse)),
            "rmse_skill_vs_training_mean_baseline": (
                None if baseline_mse <= 0.0 else float(1.0 - mse / baseline_mse)
            ),
        })
    pooled_mse = float(np.mean(residuals ** 2))
    pooled_baseline_mse = float(np.mean(baseline_errors ** 2))
    centered_residuals = residuals - residuals.mean(axis=0, keepdims=True)
    cross_residuals = centered_residuals[:, :local_dimension].T @ centered_residuals[:, local_dimension:] / (holdout_count - 1)
    cross_rank = int(np.linalg.matrix_rank(cross_residuals))
    # Attach only recorded regime metadata to each prediction. State transitions
    # are evaluated against the immediately preceding paired acquisition, which
    # may belong to the training prefix; coordinate targets are never consulted.
    environmental_scaling = {
        item["candidate_predictor"]: (item["training_mean"], item["training_scale"])
        for item in coverage
        if item.get("status") == "INCLUDED_TRAINING_PREFIX_STANDARDIZATION"
        and ":" in item.get("candidate_predictor", "")
        and "training_mean" in item and "training_scale" in item
    }
    regime_ids: dict[str, int] = {}
    transition_distances: dict[str, int | None] = {}
    transition_flags: dict[str, bool] = {}
    current_regime_id = 0
    pairs_since_transition: int | None = None
    previous_state_values: dict[str, str | None] = {}
    for ordered_pair_id in pair_order:
        state_values: dict[str, str | None] = {}
        for frame_label, campaign in (("local", local_campaign), ("portal_global", portal_campaign)):
            context = campaign.get("pair_contexts", {}).get(ordered_pair_id, {})
            for state_field in ACQUISITION_CONTEXT_STATE_FIELDS:
                state_values[f"{frame_label}:{state_field}"] = context.get(state_field)
        transition = bool(previous_state_values) and any(
            value is not None and previous_state_values.get(key) is not None
            and value != previous_state_values.get(key)
            for key, value in state_values.items()
        )
        if transition:
            current_regime_id += 1
            pairs_since_transition = 0
        elif pairs_since_transition is not None:
            pairs_since_transition += 1
        regime_ids[ordered_pair_id] = current_regime_id
        transition_distances[ordered_pair_id] = pairs_since_transition
        transition_flags[ordered_pair_id] = bool(transition)
        previous_state_values = state_values

    distance_to_next_transition: dict[str, int | None] = {}
    next_transition_index: int | None = None
    for index in range(len(pair_order) - 1, -1, -1):
        ordered_pair_id = pair_order[index]
        if transition_flags[ordered_pair_id]:
            next_transition_index = index
        distance_to_next_transition[ordered_pair_id] = (
            None if next_transition_index is None else next_transition_index - index
        )

    per_pair_predictions = []
    for row_index, pair_id in enumerate(pair_order[train_count:]):
        contexts = {
            frame_label: campaign.get("pair_contexts", {}).get(pair_id, {})
            for frame_label, campaign in (("local", local_campaign), ("portal_global", portal_campaign))
        }
        configuration_signature = "|".join(
            f"{frame_label}:{state_field}={contexts[frame_label].get(state_field, 'UNRECORDED')}"
            for frame_label in ("local", "portal_global")
            for state_field in ACQUISITION_CONTEXT_STATE_FIELDS
        )
        ordered_index = train_count + row_index
        previous_pair_id = pair_order[ordered_index - 1] if ordered_index > 0 else None
        transition_fields: list[str] = []
        if previous_pair_id is not None:
            for frame_label, campaign in (("local", local_campaign), ("portal_global", portal_campaign)):
                current_context = contexts[frame_label]
                previous_context = campaign.get("pair_contexts", {}).get(previous_pair_id, {})
                for state_field in ACQUISITION_CONTEXT_STATE_FIELDS:
                    current_state = current_context.get(state_field)
                    previous_state = previous_context.get(state_field)
                    if current_state is not None and previous_state is not None and current_state != previous_state:
                        transition_fields.append(f"{frame_label}:{state_field}")
        intervention_at_pair = any(
            contexts[label].get("intervention_since_previous_pair") is True
            for label in ("local", "portal_global")
        )
        standardized_deviations: dict[str, float] = {}
        for predictor, (center, scale) in environmental_scaling.items():
            frame_label, field = predictor.split(":", 1)
            value = contexts.get(frame_label, {}).get(field)
            if value is not None and scale > 0.0:
                standardized_deviations[predictor] = float((float(value) - center) / scale)
        maximum_environmental_z = (
            max(abs(value) for value in standardized_deviations.values())
            if standardized_deviations else None
        )
        per_pair_predictions.append({
            "pair_id": pair_id,
            "observed_mm": holdout_targets[row_index].tolist(),
            "predicted_mm": predictions[row_index].tolist(),
            "baseline_predicted_mm": baseline_predictions[row_index].tolist(),
            "residual_mm": residuals[row_index].tolist(),
            "configuration_regime_id": regime_ids[pair_id],
            "configuration_regime_signature": configuration_signature,
            "configuration_state_values": {
                f"{frame_label}:{state_field}": contexts[frame_label].get(state_field)
                for frame_label in ("local", "portal_global")
                for state_field in ACQUISITION_CONTEXT_STATE_FIELDS
            },
            "configuration_transition_at_pair": bool(transition_fields),
            "configuration_transition_fields": transition_fields,
            "pairs_since_configuration_transition": transition_distances[pair_id],
            "pairs_until_next_configuration_transition": distance_to_next_transition[pair_id],
            "declared_intervention_at_pair": intervention_at_pair,
            "environmental_standardized_deviations_by_predictor": standardized_deviations,
            "maximum_absolute_environmental_training_z_score": maximum_environmental_z,
        })
    robust_fold_sensitivity = _robust_fold_holdout_prediction_sensitivity(
        train_design,
        train_targets,
        holdout_design,
        holdout_targets,
        pair_order[:train_count],
        pair_order[train_count:],
        parameter_names,
    )
    result.update({
        "status": "CHRONOLOGICAL_HOLDOUT_PREDICTION_AVAILABLE_REVIEW_REQUIRED",
        "available": True,
        "pooled_metrics": {
            "rmse_mm": float(math.sqrt(pooled_mse)),
            "mae_mm": float(np.mean(np.abs(residuals))),
            "training_mean_baseline_rmse_mm": float(math.sqrt(pooled_baseline_mse)),
            "rmse_skill_vs_training_mean_baseline": (
                None if pooled_baseline_mse <= 0.0 else float(1.0 - pooled_mse / pooled_baseline_mse)
            ),
        },
        "coordinate_metrics": coordinate_metrics,
        "holdout_cross_frame_residual_covariance_mm2": cross_residuals.tolist(),
        "holdout_cross_frame_residual_covariance_rank": cross_rank,
        "pair_predictions": per_pair_predictions,
        "robust_prediction_sensitivity": robust_fold_sensitivity,
        "interpretation": (
            "OUT_OF_SAMPLE_CONDITIONAL_MEAN_CHECK_ONLY; CHRONOLOGICAL_SUFFIX_HOLDOUT; "
            "TRAINING_ONLY_FEATURE_SELECTION_SCALING_AND_COEFFICIENTS; BASELINE_IS_TRAINING_COORDINATE_MEAN; "
            "HOLDOUT_CROSS_FRAME_RESIDUAL_COVARIANCE_IS_DESCRIPTIVE_AND_SAMPLE_LIMITED; "
            "NO_P_VALUES_NO_ACCEPTANCE_THRESHOLDS_NO_AUTOMATIC_MODEL_SELECTION"
        ),
    })
    return result



def _robust_fold_holdout_prediction_sensitivity(
    train_design: np.ndarray,
    train_targets: np.ndarray,
    holdout_design: np.ndarray,
    holdout_targets: np.ndarray,
    training_pair_ids: list[str],
    holdout_pair_ids: list[str],
    parameter_names: list[str],
) -> dict[str, Any]:
    """Fit robust alternatives on a fold's training prefix and score its future block.

    Neither robust cutoff/weights nor RANSAC consensus membership use holdout
    targets. Holdout responses are accessed only after each model is fixed.
    """
    design_columns = int(train_design.shape[1])
    train_count = int(train_design.shape[0])
    holdout_count = int(holdout_design.shape[0])
    minimum_fit_count = design_columns + 3
    ols_coefficients, _, _, _ = np.linalg.lstsq(train_design, train_targets, rcond=None)
    ols_train_residuals = train_targets - train_design @ ols_coefficients
    ols_train_distances = np.linalg.norm(ols_train_residuals, axis=1)
    distance_median = float(np.median(ols_train_distances))
    distance_mad = float(np.median(np.abs(ols_train_distances - distance_median)))
    distance_scale = 1.4826 * distance_mad
    huber_cutoff = max(1e-9, distance_median + 1.345 * distance_scale)
    ransac_threshold = max(1e-9, distance_median + 4.5 * distance_scale)
    baseline_predictions = np.repeat(train_targets.mean(axis=0, keepdims=True), holdout_count, axis=0)

    def score_predictions(predicted: np.ndarray) -> dict[str, Any]:
        residuals = holdout_targets - predicted
        baseline_errors = holdout_targets - baseline_predictions
        mse = float(np.mean(residuals ** 2))
        baseline_mse = float(np.mean(baseline_errors ** 2))
        coordinates = []
        for index, name in enumerate(parameter_names):
            coordinate_mse = float(np.mean(residuals[:, index] ** 2))
            coordinate_baseline_mse = float(np.mean(baseline_errors[:, index] ** 2))
            coordinates.append({
                "parameter": name,
                "rmse_mm": float(math.sqrt(coordinate_mse)),
                "mae_mm": float(np.mean(np.abs(residuals[:, index]))),
                "training_mean_baseline_rmse_mm": float(math.sqrt(coordinate_baseline_mse)),
                "rmse_skill_vs_training_mean_baseline": (
                    None if coordinate_baseline_mse <= 0.0 else float(1.0 - coordinate_mse / coordinate_baseline_mse)
                ),
            })
        return {
            "pooled_metrics": {
                "rmse_mm": float(math.sqrt(mse)),
                "mae_mm": float(np.mean(np.abs(residuals))),
                "training_mean_baseline_rmse_mm": float(math.sqrt(baseline_mse)),
                "rmse_skill_vs_training_mean_baseline": (
                    None if baseline_mse <= 0.0 else float(1.0 - mse / baseline_mse)
                ),
            },
            "coordinate_metrics": coordinates,
            "holdout_pair_predictions": [
                {
                    "pair_id": pair_id,
                    "observed_mm": holdout_targets[index].tolist(),
                    "predicted_mm": predicted[index].tolist(),
                    "baseline_predicted_mm": baseline_predictions[index].tolist(),
                }
                for index, pair_id in enumerate(holdout_pair_ids)
            ],
        }

    # Multivariate radial Huber IRLS with one shared weight for the complete pair.
    huber_coefficients = ols_coefficients.copy()
    huber_weights = np.ones(train_count, dtype=float)
    huber_converged = False
    huber_iterations = 0
    for iteration in range(1, 101):
        distances = np.linalg.norm(train_targets - train_design @ huber_coefficients, axis=1)
        huber_weights = np.ones(train_count, dtype=float)
        outside = distances > huber_cutoff
        huber_weights[outside] = huber_cutoff / distances[outside]
        sqrt_weights = np.sqrt(huber_weights)
        updated, _, _, _ = np.linalg.lstsq(
            train_design * sqrt_weights[:, None],
            train_targets * sqrt_weights[:, None],
            rcond=None,
        )
        step = float(np.linalg.norm(updated - huber_coefficients, ord="fro"))
        scale = max(1.0, float(np.linalg.norm(huber_coefficients, ord="fro")))
        huber_coefficients = updated
        huber_iterations = iteration
        if step <= 1e-9 * scale:
            huber_converged = True
            break
    final_distances = np.linalg.norm(train_targets - train_design @ huber_coefficients, axis=1)
    huber_weights = np.ones(train_count, dtype=float)
    outside = final_distances > huber_cutoff
    huber_weights[outside] = huber_cutoff / final_distances[outside]
    sqrt_weights = np.sqrt(huber_weights)
    huber_coefficients, _, _, _ = np.linalg.lstsq(
        train_design * sqrt_weights[:, None], train_targets * sqrt_weights[:, None], rcond=None
    )
    huber_predictions = holdout_design @ huber_coefficients
    huber = {
        "method": "MULTIVARIATE_RADIAL_HUBER_IRLS_SHARED_WEIGHT_PER_PAIRED_ROUND",
        "status": "HUBER_ROLLING_ORIGIN_FOLD_AVAILABLE_REVIEW_REQUIRED" if huber_converged else "HUBER_ROLLING_ORIGIN_FOLD_MAX_ITERATIONS_REACHED_REVIEW_REQUIRED",
        "available": True,
        "converged": huber_converged,
        "iteration_count": huber_iterations,
        "maximum_iteration_count": 100,
        "training_distance_cutoff_mm": huber_cutoff,
        "training_distance_cutoff_rule": "TRAINING_OLS_JOINT_RESIDUAL_NORM_MEDIAN_PLUS_1.345_TIMES_1.4826_TIMES_MEDIAN_ABSOLUTE_DEVIATION",
        "training_pair_weights": [
            {"pair_id": pair_id, "weight": float(huber_weights[index])}
            for index, pair_id in enumerate(training_pair_ids)
        ],
        "downweighted_training_pair_ids": [
            pair_id for index, pair_id in enumerate(training_pair_ids) if huber_weights[index] < 0.999999
        ],
        "downweighted_training_pair_count": int(np.sum(huber_weights < 0.999999)),
        **score_predictions(huber_predictions),
        "interpretation": "TRAINING_PREFIX_ONLY_FIT_AND_WEIGHT_SELECTION; HOLDOUT_TARGETS_USED_ONLY_FOR_SCORING; NO_AUTOMATIC_PAIR_EXCLUSION",
    }

    # RANSAC consensus is found exclusively in the training prefix.
    ransac: dict[str, Any] = {
        "method": "DETERMINISTIC_PAIRED_ROW_RANSAC",
        "status": "NOT_COMPUTABLE_REQUIRES_AT_LEAST_TWO_MINIMUM_SIZE_TRAINING_SUBSETS",
        "available": False,
        "random_seed": 20261224,
        "requested_candidate_count": 128,
        "evaluated_candidate_count": 0,
        "minimum_subset_training_pair_count": minimum_fit_count,
        "minimum_training_pair_count": 2 * minimum_fit_count,
        "training_consensus_threshold_mm": ransac_threshold,
        "training_consensus_threshold_rule": "TRAINING_OLS_JOINT_RESIDUAL_NORM_MEDIAN_PLUS_4.5_TIMES_1.4826_TIMES_MEDIAN_ABSOLUTE_DEVIATION",
        "consensus_training_pair_ids": [],
        "candidate_non_consensus_training_pair_ids": [],
        "interpretation": "TRAINING_ONLY_CONSENSUS_SELECTION; HOLDOUT_TARGETS_NEVER_USED_FOR_CONSENSUS; CANDIDATE_NON_CONSENSUS_IS_NOT_AN_OUTLIER_LABEL",
    }
    if train_count >= 2 * minimum_fit_count:
        rng = np.random.default_rng(20261224)
        best_mask: np.ndarray | None = None
        best_count = -1
        best_median = math.inf
        seen: set[tuple[int, ...]] = set()
        for _ in range(128):
            subset = tuple(sorted(int(value) for value in rng.choice(train_count, size=minimum_fit_count, replace=False)))
            if subset in seen:
                continue
            seen.add(subset)
            indices = np.asarray(subset, dtype=int)
            subset_design = train_design[indices, :]
            if int(np.linalg.matrix_rank(subset_design)) < design_columns:
                continue
            subset_coefficients, _, _, _ = np.linalg.lstsq(subset_design, train_targets[indices, :], rcond=None)
            candidate_distances = np.linalg.norm(train_targets - train_design @ subset_coefficients, axis=1)
            mask = candidate_distances <= ransac_threshold
            consensus_count = int(np.sum(mask))
            if consensus_count < minimum_fit_count:
                continue
            median_inlier_distance = float(np.median(candidate_distances[mask]))
            ransac["evaluated_candidate_count"] += 1
            if consensus_count > best_count or (consensus_count == best_count and median_inlier_distance < best_median):
                best_mask = mask
                best_count = consensus_count
                best_median = median_inlier_distance
        if best_mask is None:
            ransac["status"] = "NOT_COMPUTABLE_NO_TRAINING_CONSENSUS"
        else:
            consensus_indices = np.flatnonzero(best_mask)
            consensus_design = train_design[consensus_indices, :]
            consensus_rank = int(np.linalg.matrix_rank(consensus_design))
            consensus_df = int(len(consensus_indices)) - consensus_rank
            ransac.update({
                "consensus_training_pair_count": int(len(consensus_indices)),
                "consensus_training_pair_ids": [training_pair_ids[index] for index in consensus_indices],
                "candidate_non_consensus_training_pair_ids": [
                    training_pair_ids[index] for index in range(train_count) if not best_mask[index]
                ],
                "consensus_training_design_rank": consensus_rank,
                "consensus_training_residual_degrees_of_freedom": consensus_df,
            })
            if consensus_rank == design_columns and consensus_df >= 3:
                ransac_coefficients, _, _, _ = np.linalg.lstsq(
                    consensus_design, train_targets[consensus_indices, :], rcond=None
                )
                ransac_predictions = holdout_design @ ransac_coefficients
                ransac.update({
                    "status": "RANSAC_ROLLING_ORIGIN_FOLD_AVAILABLE_REVIEW_REQUIRED",
                    "available": True,
                    **score_predictions(ransac_predictions),
                })
            else:
                ransac["status"] = "NOT_COMPUTABLE_TRAINING_CONSENSUS_RANK_OR_RESIDUAL_DF"
    return {"huber": huber, "ransac": ransac}


def _rolling_origin_prediction_diagnostics(
    joint_observations: np.ndarray,
    local_dimension: int,
    local_campaign: dict[str, Any],
    portal_campaign: dict[str, Any],
    pair_order: list[str],
    parameter_names: list[str],
) -> dict[str, Any]:
    """Run three expanding-window forecasts on consecutive future pair blocks."""
    pair_count = len(pair_order)
    fold_count = 3
    minimum_holdout_pairs_per_fold = 3
    # A 40-pair prefix supports RANSAC for the current 17-column design
    # (two subsets of 20 rows). Preserve the 20-pair OLS/Huber schedule when
    # the campaign is too short to provide three future blocks after that prefix.
    minimum_initial_training_pairs = 40 if pair_count >= 49 else 20
    remaining_pairs = pair_count - minimum_initial_training_pairs
    result: dict[str, Any] = {
        "method": "THREE_FOLD_EXPANDING_WINDOW_ROLLING_ORIGIN_ADDITIVE_OLS",
        "status": "NOT_COMPUTABLE_REQUIRES_THREE_CHRONOLOGICAL_HOLDOUT_BLOCKS",
        "available": False,
        "paired_round_count": pair_count,
        "fold_count": fold_count,
        "successful_fold_count": 0,
        "minimum_initial_training_pair_count": minimum_initial_training_pairs,
        "minimum_initial_training_pair_count_for_all_three_ransac_folds": 40,
        "minimum_holdout_pairs_per_fold": minimum_holdout_pairs_per_fold,
        "initial_training_pair_count": minimum_initial_training_pairs,
        "folds": [],
        "coordinate_metrics": [],
        "pooled_metrics": None,
        "fold_rmse_summary_mm": None,
        "out_of_fold_pair_predictions": [],
        "out_of_fold_cross_frame_residual_covariance_mm2": None,
        "out_of_fold_cross_frame_residual_covariance_rank": None,
        "interpretation": (
            "EXPANDING_TRAINING_PREFIXES_AND_SUCCESSIVE_CHRONOLOGICAL_TEST_BLOCKS; "
            "EACH_FOLD_REFITS_FEATURE_ELIGIBILITY_SCALING_AND_COEFFICIENTS_ON_PAST_PAIRS_ONLY; "
            "OUT_OF_FOLD_METRICS_DESCRIBE_THE_OBSERVED_SEQUENCE_NOT_RANDOM_IID_PERFORMANCE"
        ),
    }
    if remaining_pairs < fold_count * minimum_holdout_pairs_per_fold:
        result.update({
            "status": "NOT_COMPUTABLE_INSUFFICIENT_PAIRS_FOR_THREE_ROLLING_ORIGIN_FOLDS",
            "remaining_pairs_after_initial_training": max(0, remaining_pairs),
            "minimum_total_pair_count": minimum_initial_training_pairs + fold_count * minimum_holdout_pairs_per_fold,
        })
        return result

    future_indices = np.arange(minimum_initial_training_pairs, pair_count, dtype=int)
    blocks = [block for block in np.array_split(future_indices, fold_count)]
    fold_results: list[dict[str, Any]] = []
    all_predictions: list[dict[str, Any]] = []
    all_available = True
    for fold_index, block in enumerate(blocks, start=1):
        block_start = int(block[0])
        block_end = int(block[-1]) + 1
        prefix_pair_order = pair_order[:block_end]
        fold = _blocked_holdout_prediction_diagnostics(
            joint_observations[:block_end, :],
            local_dimension,
            local_campaign,
            portal_campaign,
            prefix_pair_order,
            parameter_names,
            training_pair_count=block_start,
            minimum_holdout_pair_count=minimum_holdout_pairs_per_fold,
            method="EXPANDING_WINDOW_ROLLING_ORIGIN_FOLD_ADDITIVE_OLS",
        )
        fold_summary = {
            "fold_index": fold_index,
            "status": fold["status"],
            "available": fold["available"],
            "training_pair_count": fold["training_pair_count"],
            "holdout_pair_count": fold["holdout_pair_count"],
            "training_first_pair_id": pair_order[0] if block_start else None,
            "training_last_pair_id": pair_order[block_start - 1] if block_start else None,
            "holdout_first_pair_id": pair_order[block_start],
            "holdout_last_pair_id": pair_order[block_end - 1],
            "training_residual_degrees_of_freedom": fold.get("training_residual_degrees_of_freedom"),
            "predictor_names": fold.get("predictor_names", []),
            "predictor_coverage": fold.get("predictor_coverage", []),
            "pooled_metrics": fold.get("pooled_metrics"),
            "robust_prediction_sensitivity": fold.get("robust_prediction_sensitivity"),
        }
        fold_results.append(fold_summary)
        if fold["available"]:
            all_predictions.extend(fold["pair_predictions"])
        else:
            all_available = False

    robust_aggregates: dict[str, Any] = {}
    for method_name in ("huber", "ransac"):
        method_folds = [
            (item.get("robust_prediction_sensitivity") or {}).get(method_name, {})
            for item in fold_results
        ]
        successful = [item for item in method_folds if item.get("available") is True]
        method_summary: dict[str, Any] = {
            "status": (
                f"{method_name.upper()}_ROLLING_ORIGIN_VALIDATION_AVAILABLE_REVIEW_REQUIRED"
                if len(successful) == fold_count
                else f"NOT_COMPUTABLE_{method_name.upper()}_NOT_AVAILABLE_IN_EVERY_ROLLING_ORIGIN_FOLD"
            ),
            "available": len(successful) == fold_count,
            "successful_fold_count": len(successful),
            "fold_count": fold_count,
            "fold_statuses": [item.get("status") for item in method_folds],
            "interpretation": "OUT_OF_FOLD_ROBUST_PREDICTIONS; EACH_FIT_AND_ROBUST_SELECTION_USES_ONLY_ITS_CHRONOLOGICAL_TRAINING_PREFIX",
        }
        if len(successful) == fold_count:
            predictions_for_method = [
                prediction
                for item in method_folds
                for prediction in item.get("holdout_pair_predictions", [])
            ]
            observed_method = np.asarray([item["observed_mm"] for item in predictions_for_method], dtype=float)
            predicted_method = np.asarray([item["predicted_mm"] for item in predictions_for_method], dtype=float)
            baseline_method = np.asarray([item["baseline_predicted_mm"] for item in predictions_for_method], dtype=float)
            method_residuals = observed_method - predicted_method
            baseline_errors_method = observed_method - baseline_method
            mse_method = float(np.mean(method_residuals ** 2))
            baseline_mse_method = float(np.mean(baseline_errors_method ** 2))
            method_summary.update({
                "status": f"{method_name.upper()}_ROLLING_ORIGIN_VALIDATION_AVAILABLE_REVIEW_REQUIRED",
                "available": True,
                "out_of_fold_pair_count": len(predictions_for_method),
                "out_of_fold_pair_predictions": predictions_for_method,
                "pooled_metrics": {
                    "rmse_mm": float(math.sqrt(mse_method)),
                    "mae_mm": float(np.mean(np.abs(method_residuals))),
                    "fold_specific_training_mean_baseline_rmse_mm": float(math.sqrt(baseline_mse_method)),
                    "rmse_skill_vs_fold_specific_training_mean_baseline": (
                        None if baseline_mse_method <= 0.0 else float(1.0 - mse_method / baseline_mse_method)
                    ),
                },
                "coordinate_metrics": [
                    {
                        "parameter": parameter_names[index],
                        "rmse_mm": float(math.sqrt(np.mean(method_residuals[:, index] ** 2))),
                        "mae_mm": float(np.mean(np.abs(method_residuals[:, index]))),
                        "fold_specific_training_mean_baseline_rmse_mm": float(math.sqrt(np.mean(baseline_errors_method[:, index] ** 2))),
                    }
                    for index in range(method_residuals.shape[1])
                ],
            })
        robust_aggregates[method_name] = method_summary

    result["folds"] = fold_results
    result["successful_fold_count"] = sum(item["available"] for item in fold_results)
    result["robust_prediction_sensitivity"] = robust_aggregates
    if not all_available:
        result["status"] = "NOT_COMPUTABLE_ONE_OR_MORE_ROLLING_ORIGIN_FOLDS"
        return result

    observed = np.asarray([item["observed_mm"] for item in all_predictions], dtype=float)
    predicted = np.asarray([item["predicted_mm"] for item in all_predictions], dtype=float)
    baseline = np.asarray([item["baseline_predicted_mm"] for item in all_predictions], dtype=float)
    residuals = observed - predicted
    baseline_errors = observed - baseline
    coordinate_metrics: list[dict[str, Any]] = []
    for index, parameter_name in enumerate(parameter_names):
        mse = float(np.mean(residuals[:, index] ** 2))
        baseline_mse = float(np.mean(baseline_errors[:, index] ** 2))
        coordinate_metrics.append({
            "parameter": parameter_name,
            "rmse_mm": float(math.sqrt(mse)),
            "mae_mm": float(np.mean(np.abs(residuals[:, index]))),
            "fold_specific_training_mean_baseline_rmse_mm": float(math.sqrt(baseline_mse)),
            "rmse_skill_vs_fold_specific_training_mean_baseline": (
                None if baseline_mse <= 0.0 else float(1.0 - mse / baseline_mse)
            ),
        })
    pooled_mse = float(np.mean(residuals ** 2))
    baseline_mse = float(np.mean(baseline_errors ** 2))
    fold_rmses = np.asarray([item["pooled_metrics"]["rmse_mm"] for item in fold_results], dtype=float)

    def summarize_regime_groups(group_name: str, group_values: list[str]) -> dict[str, Any]:
        groups: dict[str, list[int]] = {}
        for index, value in enumerate(group_values):
            groups.setdefault(value, []).append(index)
        summaries: list[dict[str, Any]] = []
        for label, indices in sorted(groups.items()):
            group_residuals = residuals[np.asarray(indices, dtype=int), :]
            group_baseline_errors = baseline_errors[np.asarray(indices, dtype=int), :]
            group_mse = float(np.mean(group_residuals ** 2))
            group_baseline_mse = float(np.mean(group_baseline_errors ** 2))
            pair_ids = [all_predictions[index]["pair_id"] for index in indices]
            summaries.append({
                "group": label,
                "pair_count": len(indices),
                "pair_ids": pair_ids,
                "status": "DESCRIPTIVE_GROUP_METRICS_AVAILABLE" if len(indices) >= 2 else "INSUFFICIENT_REPLICATED_HOLDOUT_PAIRS",
                "rmse_mm": float(math.sqrt(group_mse)) if len(indices) >= 2 else None,
                "mae_mm": float(np.mean(np.abs(group_residuals))) if len(indices) >= 2 else None,
                "training_mean_baseline_rmse_mm": float(math.sqrt(group_baseline_mse)) if len(indices) >= 2 else None,
                "rmse_skill_vs_training_mean_baseline": (
                    None if len(indices) < 2 or group_baseline_mse <= 0.0
                    else float(1.0 - group_mse / group_baseline_mse)
                ),
            })
        return {
            "grouping": group_name,
            "group_count": len(summaries),
            "groups": summaries,
            "interpretation": "DESCRIPTIVE_ERROR_STRATIFICATION_NOT_CAUSAL; SMALL_GROUPS_ARE_NOT_SCORED",
        }

    transition_bands: list[str] = []
    environment_bands: list[str] = []
    for item in all_predictions:
        since_transition = item.get("pairs_since_configuration_transition")
        until_transition = item.get("pairs_until_next_configuration_transition")
        if since_transition == 0:
            transition_bands.append("AT_CONFIGURATION_TRANSITION")
        elif until_transition is not None and until_transition <= 2:
            transition_bands.append("ONE_TO_TWO_PAIRS_BEFORE_CONFIGURATION_TRANSITION")
        elif since_transition is not None and since_transition <= 2:
            transition_bands.append("ONE_TO_TWO_PAIRS_AFTER_CONFIGURATION_TRANSITION")
        elif until_transition is not None and until_transition <= 3:
            transition_bands.append("THREE_PAIRS_BEFORE_CONFIGURATION_TRANSITION")
        elif since_transition is not None:
            transition_bands.append("THREE_OR_MORE_PAIRS_AFTER_CONFIGURATION_TRANSITION")
        elif until_transition is not None:
            transition_bands.append("THREE_OR_MORE_PAIRS_BEFORE_CONFIGURATION_TRANSITION")
        else:
            transition_bands.append("NO_CONFIGURATION_TRANSITION_OBSERVED")
        maximum_z = item.get("maximum_absolute_environmental_training_z_score")
        if maximum_z is None:
            environment_bands.append("NOT_COMPUTABLE_NO_STANDARDIZED_ENVIRONMENTAL_PREDICTOR")
        elif maximum_z <= 1.0:
            environment_bands.append("WITHIN_ONE_TRAINING_STANDARD_DEVIATION")
        elif maximum_z <= 2.0:
            environment_bands.append("ONE_TO_TWO_TRAINING_STANDARD_DEVIATIONS")
        else:
            environment_bands.append("ABOVE_TWO_TRAINING_STANDARD_DEVIATIONS")
    configuration_state_groups = {
        field_name: summarize_regime_groups(
            f"RECORDED_STATE_{field_name}",
            [
                str(item.get("configuration_state_values", {}).get(field_name) or "UNRECORDED")
                for item in all_predictions
            ],
        )
        for field_name in (
            f"{frame_label}:{state_field}"
            for frame_label in ("local", "portal_global")
            for state_field in ACQUISITION_CONTEXT_STATE_FIELDS
        )
    }
    regime_sensitivity = {
        "status": "ROLLING_ORIGIN_REGIME_ERROR_STRATIFICATION_AVAILABLE_REVIEW_REQUIRED",
        "predicted_pair_count": len(all_predictions),
        "configuration_regime": summarize_regime_groups(
            "COMBINED_LOCAL_PORTAL_SETUP_AND_MOUNTING_STATE_SIGNATURE",
            [item["configuration_regime_signature"] for item in all_predictions],
        ),
        "configuration_state_by_frame": configuration_state_groups,
        "configuration_transition_window": summarize_regime_groups(
            "TEMPORAL_POSITION_RELATIVE_TO_NEAREST_OBSERVED_CONFIGURATION_STATE_TRANSITION",
            transition_bands,
        ),
        "declared_intervention": summarize_regime_groups(
            "DOCUMENTED_INTERVENTION_FLAG_ON_CURRENT_PAIRED_ACQUISITION",
            ["INTERVENTION_DECLARED" if item["declared_intervention_at_pair"] else "NO_INTERVENTION_DECLARED" for item in all_predictions],
        ),
        "environmental_deviation": summarize_regime_groups(
            "MAXIMUM_ABSOLUTE_ENVIRONMENTAL_Z_SCORE_RELATIVE_TO_EACH_FOLD_TRAINING_PREFIX",
            environment_bands,
        ),
        "environmental_z_score_definition": "MAX_ABS((HOLDOUT_CONTEXT_VALUE - FOLD_TRAINING_MEAN) / FOLD_TRAINING_STANDARD_DEVIATION); BANDS_AT_1_AND_2_SD_ARE_DESCRIPTIVE_ONLY",
        "interpretation": (
            "ERROR_STRATIFICATION_BY_RECORDED_CONFIGURATION_TRANSITIONS_EVENTS_AND_ENVIRONMENTAL_DEVIATION; "
            "FOLD_SPECIFIC_TRAINING_SCALING; NO_CAUSAL_ATTRIBUTION_NO_SIGNIFICANCE_TEST_NO_ACCEPTANCE_THRESHOLD"
        ),
    }
    centered_residuals = residuals - residuals.mean(axis=0, keepdims=True)
    cross_covariance = centered_residuals[:, :local_dimension].T @ centered_residuals[:, local_dimension:] / (len(all_predictions) - 1)
    result.update({
        "status": "ROLLING_ORIGIN_PREDICTION_AVAILABLE_REVIEW_REQUIRED",
        "available": True,
        "successful_fold_count": len(fold_results),
        "out_of_fold_pair_predictions": all_predictions,
        "regime_sensitivity": regime_sensitivity,
        "coordinate_metrics": coordinate_metrics,
        "pooled_metrics": {
            "rmse_mm": float(math.sqrt(pooled_mse)),
            "mae_mm": float(np.mean(np.abs(residuals))),
            "fold_specific_training_mean_baseline_rmse_mm": float(math.sqrt(baseline_mse)),
            "rmse_skill_vs_fold_specific_training_mean_baseline": (
                None if baseline_mse <= 0.0 else float(1.0 - pooled_mse / baseline_mse)
            ),
        },
        "fold_rmse_summary_mm": {
            "minimum": float(np.min(fold_rmses)),
            "median": float(np.median(fold_rmses)),
            "maximum": float(np.max(fold_rmses)),
            "range": float(np.max(fold_rmses) - np.min(fold_rmses)),
        },
        "out_of_fold_cross_frame_residual_covariance_mm2": cross_covariance.tolist(),
        "out_of_fold_cross_frame_residual_covariance_rank": int(np.linalg.matrix_rank(cross_covariance)),
        "interpretation": (
            "THREE_SUCCESSIVE_EXPANDING_WINDOW_FOLDS; ALL_OUT_OF_FOLD_PREDICTIONS_ARE_FROM_MODELS_FIT_ON_EARLIER_PAIRS; "
            "BASELINE_USES_EACH_FOLD_TRAINING_COORDINATE_MEAN; FOLD_RMSE_RANGE_IS_DESCRIPTIVE_NOT_A_STABILITY_TEST; "
            "NO_P_VALUES_NO_ACCEPTANCE_THRESHOLDS_NO_AUTOMATIC_MODEL_SELECTION"
        ),
    })
    return result



def _acquisition_context_diagnostics(
    joint_observations: np.ndarray,
    local_dimension: int,
    local_campaign: dict[str, Any],
    portal_campaign: dict[str, Any],
    pair_order: list[str],
    local_parameter_order: list[str],
    portal_parameter_order: list[str],
) -> dict[str, Any]:
    """Describe environmental associations, setup states and declared events.

    This is deliberately not a correction model. It does not remove points,
    adjust coordinates for temperature, or promote a repeatability estimate.
    """
    campaign_specs = (
        ("local", local_campaign, 0, local_dimension, local_parameter_order),
        ("portal_global", portal_campaign, local_dimension, joint_observations.shape[1], portal_parameter_order),
    )
    campaign_summaries: dict[str, Any] = {}
    coordinate_associations: list[dict[str, Any]] = []
    setup_state_group_summaries: list[dict[str, Any]] = []
    paired_environment_differences: dict[str, Any] = {}
    any_context_recorded = False

    for frame_label, campaign, column_start, column_end, parameter_order in campaign_specs:
        contexts = campaign.get("pair_contexts", {})
        expected_count = len(pair_order)
        recorded_context_count = sum(
            any(field in contexts.get(pair_id, {}) for field in ACQUISITION_CONTEXT_NUMERIC_FIELDS + ACQUISITION_CONTEXT_STATE_FIELDS)
            or contexts.get(pair_id, {}).get("intervention_since_previous_pair") is True
            for pair_id in pair_order
        )
        any_context_recorded = any_context_recorded or recorded_context_count > 0
        environmental_summaries: dict[str, Any] = {}

        for field in ACQUISITION_CONTEXT_NUMERIC_FIELDS:
            available = [
                (index, float(contexts[pair_id][field]))
                for index, pair_id in enumerate(pair_order)
                if field in contexts.get(pair_id, {})
            ]
            values = np.asarray([item[1] for item in available], dtype=float)
            unique_count = int(len(np.unique(values))) if values.size else 0
            environmental_summaries[field] = {
                "recorded_pair_count": int(values.size),
                "expected_pair_count": expected_count,
                "coverage_fraction": float(values.size / expected_count) if expected_count else None,
                "distinct_value_count": unique_count,
                "minimum": float(np.min(values)) if values.size else None,
                "maximum": float(np.max(values)) if values.size else None,
                "range": float(np.max(values) - np.min(values)) if values.size else None,
                "mean": float(np.mean(values)) if values.size else None,
            }
            for parameter_index, parameter_name in enumerate(parameter_order):
                if len(available) < 3 or unique_count < 2:
                    coordinate_associations.append({
                        "campaign": frame_label,
                        "context_parameter": field,
                        "coordinate_parameter": parameter_name,
                        "status": "NOT_COMPUTABLE_REQUIRES_THREE_PAIRS_AND_CONTEXT_VARIATION",
                        "paired_observation_count": len(available),
                        "pearson_correlation": None,
                        "linear_slope_mm_per_context_unit": None,
                        "linear_fit_r_squared": None,
                    })
                    continue
                indices = np.asarray([item[0] for item in available], dtype=int)
                x = values
                y = joint_observations[indices, column_start + parameter_index]
                x_centered = x - x.mean()
                y_centered = y - y.mean()
                x_ss = float(np.dot(x_centered, x_centered))
                y_ss = float(np.dot(y_centered, y_centered))
                slope = float(np.dot(x_centered, y_centered) / x_ss)
                correlation = float(np.dot(x_centered, y_centered) / math.sqrt(x_ss * y_ss)) if y_ss > 0.0 else None
                coordinate_associations.append({
                    "campaign": frame_label,
                    "context_parameter": field,
                    "coordinate_parameter": parameter_name,
                    "status": "DESCRIPTIVE_ASSOCIATION_REVIEW_REQUIRED",
                    "paired_observation_count": len(available),
                    "context_range": float(np.max(x) - np.min(x)),
                    "coordinate_range_mm": float(np.max(y) - np.min(y)),
                    "pearson_correlation": correlation,
                    "linear_slope_mm_per_context_unit": slope,
                    "linear_fit_r_squared": correlation ** 2 if correlation is not None else None,
                })

        intervention_records: list[dict[str, Any]] = []
        state_transitions: dict[str, list[dict[str, Any]]] = {
            "setup_state_id": [],
            "mounting_state_id": [],
        }
        for index, pair_id in enumerate(pair_order):
            context = contexts.get(pair_id, {})
            if context.get("intervention_since_previous_pair") is True:
                intervention_records.append({
                    "pair_id": pair_id,
                    "acquisition_sequence": campaign["pair_sequences"][pair_id],
                    "evidence_reference": context.get("intervention_evidence_reference"),
                })
            for state_field in ACQUISITION_CONTEXT_STATE_FIELDS:
                current_state = context.get(state_field)
                if current_state is None:
                    continue
                previous_state = None
                for previous_pair_id in reversed(pair_order[:index]):
                    previous_state = contexts.get(previous_pair_id, {}).get(state_field)
                    if previous_state is not None:
                        break
                if previous_state is not None and previous_state != current_state:
                    state_transitions[state_field].append({
                        "pair_id": pair_id,
                        "acquisition_sequence": campaign["pair_sequences"][pair_id],
                        "previous_state_id": previous_state,
                        "new_state_id": current_state,
                        "intervention_declared": context.get("intervention_since_previous_pair", False),
                        "intervention_evidence_reference": context.get("intervention_evidence_reference"),
                    })

        for state_field in ACQUISITION_CONTEXT_STATE_FIELDS:
            groups: dict[str, list[int]] = {}
            for index, pair_id in enumerate(pair_order):
                value = contexts.get(pair_id, {}).get(state_field)
                if value is not None:
                    groups.setdefault(value, []).append(index)
            for state_id, indices_list in sorted(groups.items()):
                indices = np.asarray(indices_list, dtype=int)
                group_mean = joint_observations[indices, column_start:column_end].mean(axis=0)
                overall_mean = joint_observations[:, column_start:column_end].mean(axis=0)
                setup_state_group_summaries.append({
                    "campaign": frame_label,
                    "state_field": state_field,
                    "state_id": state_id,
                    "paired_round_count": int(len(indices_list)),
                    "pair_ids": [pair_order[index] for index in indices_list],
                    "coordinate_mean_mm": group_mean.tolist(),
                    "coordinate_mean_shift_from_campaign_mean_mm": (group_mean - overall_mean).tolist(),
                })

        campaign_summaries[frame_label] = {
            "expected_pair_count": expected_count,
            "pair_count_with_any_context": recorded_context_count,
            "environmental_parameter_coverage": environmental_summaries,
            "declared_intervention_count": len(intervention_records),
            "declared_interventions": intervention_records,
            "setup_state_transition_count": len(state_transitions["setup_state_id"]),
            "setup_state_transitions_without_declared_intervention_count": sum(
                not item["intervention_declared"] for item in state_transitions["setup_state_id"]
            ),
            "setup_state_transitions": state_transitions["setup_state_id"],
            "mounting_state_transition_count": len(state_transitions["mounting_state_id"]),
            "mounting_state_transitions_without_declared_intervention_count": sum(
                not item["intervention_declared"] for item in state_transitions["mounting_state_id"]
            ),
            "mounting_state_transitions": state_transitions["mounting_state_id"],
        }

    for field in ("ambient_temperature_c", "relative_humidity_percent", "ambient_pressure_kpa"):
        differences = [
            float(local_campaign["pair_contexts"][pair_id][field])
            - float(portal_campaign["pair_contexts"][pair_id][field])
            for pair_id in pair_order
            if field in local_campaign.get("pair_contexts", {}).get(pair_id, {})
            and field in portal_campaign.get("pair_contexts", {}).get(pair_id, {})
        ]
        paired_environment_differences[field] = {
            "paired_record_count": len(differences),
            "local_minus_portal_mean": float(np.mean(differences)) if differences else None,
            "local_minus_portal_range": float(np.max(differences) - np.min(differences)) if differences else None,
            "local_minus_portal_values": differences,
        }

    # Compare the full paired covariance with a context-residual covariance
    # computed on exactly the same complete pairs. This is a sensitivity view,
    # not a corrected estimate: every coordinate is regressed on one recorded
    # context variable (or categorical state), then residual cross-products are
    # scaled by their residual degrees of freedom.
    covariance_context_sensitivity: list[dict[str, Any]] = []
    categorical_covariance_sensitivity: list[dict[str, Any]] = []

    def covariance_change_summary(
        raw_matrix: np.ndarray,
        comparison_matrix: np.ndarray,
    ) -> dict[str, Any]:
        raw_cross = raw_matrix[:local_dimension, local_dimension:]
        comparison_cross = comparison_matrix[:local_dimension, local_dimension:]
        joint_delta = comparison_matrix - raw_matrix
        cross_delta = comparison_cross - raw_cross
        raw_joint_norm = float(np.linalg.norm(raw_matrix, ord="fro"))
        raw_cross_norm = float(np.linalg.norm(raw_cross, ord="fro"))
        joint_delta_norm = float(np.linalg.norm(joint_delta, ord="fro"))
        cross_delta_norm = float(np.linalg.norm(cross_delta, ord="fro"))
        return {
            "raw_joint_covariance_rank": int(np.linalg.matrix_rank(raw_matrix)),
            "comparison_joint_covariance_rank": int(np.linalg.matrix_rank(comparison_matrix)),
            "joint_covariance_frobenius_change_mm2": joint_delta_norm,
            "joint_covariance_relative_frobenius_change": (
                joint_delta_norm / raw_joint_norm if raw_joint_norm > 0.0 else None
            ),
            "joint_covariance_maximum_absolute_entry_change_mm2": float(np.max(np.abs(joint_delta))),
            "raw_cross_frame_covariance_frobenius_norm_mm2": raw_cross_norm,
            "cross_frame_covariance_frobenius_change_mm2": cross_delta_norm,
            "cross_frame_covariance_relative_frobenius_change": (
                cross_delta_norm / raw_cross_norm if raw_cross_norm > 0.0 else None
            ),
            "cross_frame_covariance_maximum_absolute_entry_change_mm2": float(np.max(np.abs(cross_delta))),
        }

    for frame_label, campaign, _, _, _ in campaign_specs:
        contexts = campaign.get("pair_contexts", {})
        for field in ACQUISITION_CONTEXT_NUMERIC_FIELDS:
            selected = [
                (index, pair_id, float(contexts[pair_id][field]))
                for index, pair_id in enumerate(pair_order)
                if field in contexts.get(pair_id, {})
            ]
            context_values = np.asarray([item[2] for item in selected], dtype=float)
            pair_count = len(selected)
            unique_count = int(len(np.unique(context_values))) if pair_count else 0
            diagnostic: dict[str, Any] = {
                "campaign": frame_label,
                "context_parameter": field,
                "status": "NOT_COMPUTABLE_REQUIRES_SIX_PAIRS_AND_THREE_DISTINCT_CONTEXT_VALUES",
                "paired_observation_count": pair_count,
                "expected_pair_count": len(pair_order),
                "context_distinct_value_count": unique_count,
                "context_range": float(np.ptp(context_values)) if pair_count else None,
                "pair_ids": [item[1] for item in selected],
                "coordinate_slopes_mm_per_context_unit": [],
                "coordinate_linear_fit_r_squared": [],
                "covariance_comparison": None,
                "interpretation": "DESCRIPTIVE_ONLY_NOT_A_COVARIANCE_CORRECTION",
            }
            if pair_count >= 6 and unique_count >= 3:
                indices = np.asarray([item[0] for item in selected], dtype=int)
                observations = joint_observations[indices, :]
                centered_context = context_values - float(np.mean(context_values))
                design = np.column_stack((np.ones(pair_count, dtype=float), centered_context))
                coefficients, _, _, _ = np.linalg.lstsq(design, observations, rcond=None)
                fitted = design @ coefficients
                residuals = observations - fitted
                residual_df = pair_count - int(np.linalg.matrix_rank(design))
                raw_covariance = np.atleast_2d(np.cov(observations, rowvar=False, ddof=1))
                residual_covariance = (residuals.T @ residuals) / residual_df
                residual_covariance = (residual_covariance + residual_covariance.T) / 2.0
                total_ss = np.sum((observations - observations.mean(axis=0)) ** 2, axis=0)
                residual_ss = np.sum(residuals ** 2, axis=0)
                r_squared = [
                    None if total_ss[column] <= 0.0 else float(1.0 - residual_ss[column] / total_ss[column])
                    for column in range(observations.shape[1])
                ]
                parameter_names = local_parameter_order + portal_parameter_order
                diagnostic.update({
                    "status": "LINEAR_CONTEXT_COVARIANCE_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED",
                    "residual_degrees_of_freedom": int(residual_df),
                    "coordinate_slopes_mm_per_context_unit": [
                        {"parameter": name, "slope": float(coefficients[1, index])}
                        for index, name in enumerate(parameter_names)
                    ],
                    "coordinate_linear_fit_r_squared": [
                        {"parameter": name, "r_squared": r_squared[index]}
                        for index, name in enumerate(parameter_names)
                    ],
                    "median_coordinate_r_squared": float(np.median([value for value in r_squared if value is not None])) if any(value is not None for value in r_squared) else None,
                    "covariance_comparison": covariance_change_summary(raw_covariance, residual_covariance),
                    "interpretation": (
                        "DESCRIPTIVE_LINEAR_RESIDUAL_COVARIANCE_ON_IDENTICAL_PAIRS; "
                        "NOT_A_PHYSICAL_CORRECTION_OR_ALTERNATIVE_PRIMARY_ESTIMATE"
                    ),
                })
            covariance_context_sensitivity.append(diagnostic)

        for state_field in ACQUISITION_CONTEXT_STATE_FIELDS:
            selected = [
                (index, pair_id, contexts[pair_id][state_field])
                for index, pair_id in enumerate(pair_order)
                if contexts.get(pair_id, {}).get(state_field) is not None
            ]
            groups: dict[str, list[int]] = {}
            for row_index, _, state_id in selected:
                groups.setdefault(state_id, []).append(row_index)
            group_sizes = {state_id: len(indices) for state_id, indices in groups.items()}
            pair_count = len(selected)
            state_count = len(groups)
            diagnostic = {
                "campaign": frame_label,
                "state_field": state_field,
                "status": "NOT_COMPUTABLE_REQUIRES_SIX_PAIRS_AND_TWO_STATES_WITH_TWO_PAIRS_EACH",
                "paired_observation_count": pair_count,
                "state_count": state_count,
                "state_group_sizes": group_sizes,
                "pair_ids_by_state": {
                    state_id: [pair_id for _, pair_id, observed_state in selected if observed_state == state_id]
                    for state_id in sorted(groups)
                },
                "covariance_comparison": None,
                "interpretation": "DESCRIPTIVE_ONLY_WITHIN_STATE_COVARIANCE_NOT_A_CORRECTION",
            }
            if pair_count >= 6 and state_count >= 2 and all(size >= 2 for size in group_sizes.values()):
                indices = np.asarray([item[0] for item in selected], dtype=int)
                observations = joint_observations[indices, :]
                states = [item[2] for item in selected]
                residuals = observations.copy()
                for state_id in groups:
                    group_positions = np.asarray(
                        [position for position, value in enumerate(states) if value == state_id],
                        dtype=int,
                    )
                    residuals[group_positions] -= observations[group_positions].mean(axis=0)
                residual_df = pair_count - state_count
                raw_covariance = np.atleast_2d(np.cov(observations, rowvar=False, ddof=1))
                within_state_covariance = (residuals.T @ residuals) / residual_df
                within_state_covariance = (within_state_covariance + within_state_covariance.T) / 2.0
                diagnostic.update({
                    "status": "WITHIN_STATE_COVARIANCE_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED",
                    "residual_degrees_of_freedom": int(residual_df),
                    "covariance_comparison": covariance_change_summary(raw_covariance, within_state_covariance),
                    "interpretation": (
                        "DESCRIPTIVE_POOLED_WITHIN_STATE_COVARIANCE_ON_IDENTICAL_PAIRS; "
                        "STATE_MEAN_OFFSETS_REMOVED_FOR_SENSITIVITY_ONLY; NOT_A_CORRECTION"
                    ),
                })
            categorical_covariance_sensitivity.append(diagnostic)

    # Joint additive model: assess how the combination of sequence trend,
    # fully observed environmental covariates, configuration states and
    # documented intervention boundaries changes the joint/cross-frame
    # covariance. All coordinates and predictors use the same complete pairs.
    combined_pair_count = len(pair_order)
    combined_features: list[np.ndarray] = []
    combined_feature_names: list[str] = []
    combined_feature_specs: list[dict[str, Any]] = []
    predictor_coverage: list[dict[str, Any]] = []

    sequences = np.asarray(
        [local_campaign["pair_sequences"][pair_id] for pair_id in pair_order],
        dtype=float,
    )
    sequence_scale = float(np.std(sequences))
    if sequence_scale > 0.0:
        combined_features.append((sequences - float(np.mean(sequences))) / sequence_scale)
        combined_feature_names.append("acquisition_sequence_linear_trend")
        combined_feature_specs.append({
            "feature": "acquisition_sequence_linear_trend",
            "kind": "STANDARDIZED_CONTINUOUS",
            "mean": float(np.mean(sequences)),
            "scale": sequence_scale,
        })

    for frame_label, campaign in (("local", local_campaign), ("portal_global", portal_campaign)):
        contexts = campaign.get("pair_contexts", {})
        for field in ACQUISITION_CONTEXT_NUMERIC_FIELDS:
            values_present = [contexts.get(pair_id, {}).get(field) for pair_id in pair_order]
            if any(value is None for value in values_present):
                predictor_coverage.append({
                    "candidate_predictor": f"{frame_label}:{field}",
                    "status": "OMITTED_INCOMPLETE_CONTEXT_COVERAGE",
                    "recorded_pair_count": sum(value is not None for value in values_present),
                    "expected_pair_count": combined_pair_count,
                })
                continue
            values = np.asarray(values_present, dtype=float)
            unique_count = int(len(np.unique(values)))
            if unique_count < 3:
                predictor_coverage.append({
                    "candidate_predictor": f"{frame_label}:{field}",
                    "status": "OMITTED_INSUFFICIENT_CONTEXT_VARIATION",
                    "recorded_pair_count": combined_pair_count,
                    "distinct_value_count": unique_count,
                })
                continue
            center = float(np.mean(values))
            scale = float(np.std(values))
            if scale <= 0.0:
                continue
            feature_name = f"{frame_label}:{field}"
            combined_features.append((values - center) / scale)
            combined_feature_names.append(feature_name)
            combined_feature_specs.append({
                "feature": feature_name,
                "kind": "STANDARDIZED_CONTINUOUS",
                "mean": center,
                "scale": scale,
                "distinct_value_count": unique_count,
            })
            predictor_coverage.append({
                "candidate_predictor": feature_name,
                "status": "INCLUDED_FULL_COVERAGE_AND_VARIATION",
                "recorded_pair_count": combined_pair_count,
                "distinct_value_count": unique_count,
            })

        for state_field in ACQUISITION_CONTEXT_STATE_FIELDS:
            states = [contexts.get(pair_id, {}).get(state_field) for pair_id in pair_order]
            if any(state is None for state in states):
                predictor_coverage.append({
                    "candidate_predictor": f"{frame_label}:{state_field}",
                    "status": "OMITTED_INCOMPLETE_STATE_COVERAGE",
                    "recorded_pair_count": sum(state is not None for state in states),
                    "expected_pair_count": combined_pair_count,
                })
                continue
            counts = {state: states.count(state) for state in set(states)}
            if len(counts) < 2 or any(count < 2 for count in counts.values()):
                predictor_coverage.append({
                    "candidate_predictor": f"{frame_label}:{state_field}",
                    "status": "OMITTED_REQUIRES_TWO_STATES_WITH_TWO_PAIRS_EACH",
                    "state_group_sizes": counts,
                })
                continue
            baseline_state = sorted(counts)[0]
            for state in sorted(counts):
                if state == baseline_state:
                    continue
                feature_name = f"{frame_label}:{state_field}={state}"
                indicator = np.asarray([1.0 if value == state else 0.0 for value in states])
                combined_features.append(indicator)
                combined_feature_names.append(feature_name)
                combined_feature_specs.append({
                    "feature": feature_name,
                    "kind": "CATEGORICAL_REFERENCE_DUMMY",
                    "reference_state": baseline_state,
                    "state": state,
                    "group_sizes": counts,
                })
            predictor_coverage.append({
                "candidate_predictor": f"{frame_label}:{state_field}",
                "status": "INCLUDED_CATEGORICAL_FIXED_EFFECTS",
                "state_group_sizes": counts,
                "reference_state": baseline_state,
            })

        intervention_values = [
            contexts.get(pair_id, {}).get("intervention_since_previous_pair")
            for pair_id in pair_order
        ]
        if all(isinstance(value, bool) for value in intervention_values) and len(set(intervention_values)) > 1:
            feature_name = f"{frame_label}:declared_intervention_boundary"
            combined_features.append(np.asarray([1.0 if value else 0.0 for value in intervention_values]))
            combined_feature_names.append(feature_name)
            combined_feature_specs.append({
                "feature": feature_name,
                "kind": "DECLARED_EVENT_INDICATOR",
                "true_pair_ids": [pair_id for pair_id, value in zip(pair_order, intervention_values) if value],
            })
            predictor_coverage.append({
                "candidate_predictor": feature_name,
                "status": "INCLUDED_DOCUMENTED_INTERVENTION_BOUNDARY",
                "true_pair_count": sum(intervention_values),
            })
        elif any(value is not None for value in intervention_values):
            predictor_coverage.append({
                "candidate_predictor": f"{frame_label}:declared_intervention_boundary",
                "status": "OMITTED_INCOMPLETE_OR_CONSTANT_EVENT_FLAG",
                "recorded_pair_count": sum(value is not None for value in intervention_values),
                "expected_pair_count": combined_pair_count,
            })

    # The intercept is always present. Acquisition sequence is included when
    # it varies; at least one context/event predictor must also be available.
    combined_design = np.column_stack([np.ones(combined_pair_count), *combined_features]) if combined_features else np.ones((combined_pair_count, 1))
    design_rank = int(np.linalg.matrix_rank(combined_design)) if combined_pair_count else 0
    predictor_count = int(combined_design.shape[1] - 1)
    residual_df = combined_pair_count - design_rank
    combined_diagnostic: dict[str, Any] = {
        "method": "JOINT_ADDITIVE_OLS_RESIDUAL_COVARIANCE_WITH_DOCUMENTED_CONTEXT_AND_SEQUENCE",
        "status": "NOT_COMPUTABLE_NO_ELIGIBLE_CONTEXT_PREDICTORS",
        "available": False,
        "paired_round_count": combined_pair_count,
        "minimum_pair_count": 8,
        "minimum_residual_degrees_of_freedom": 3,
        "predictor_count_excluding_intercept": predictor_count,
        "design_column_count_including_intercept": int(combined_design.shape[1]),
        "design_rank": design_rank,
        "residual_degrees_of_freedom": residual_df,
        "predictor_names": combined_feature_names,
        "predictor_specifications": combined_feature_specs,
        "predictor_coverage": predictor_coverage,
        "interaction_terms_included": False,
        "covariance_comparison": None,
        "coordinate_fit_r_squared": [],
        "interpretation": (
            "DESCRIPTIVE_ADDITIVE_MODEL_ONLY; NO_CAUSAL_CLAIM; NO_NONLINEAR_OR_INTERACTION_EFFECTS; "
            "NO_AUTOMATIC_CORRECTION_OR_POINT_EXCLUSION"
        ),
    }
    combined_diagnostic["residual_diagnostics"] = {
        "status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE",
        "heteroscedasticity_screen": {"status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"},
        "nonlinearity_screen": {"status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"},
        "interaction_screen": {"status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"},
        "interpretation": "NO_RESIDUAL_DIAGNOSTICS_WITHOUT_A_FULL_RANK_COMBINED_BASE_MODEL",
    }
    context_predictor_count = sum(
        name != "acquisition_sequence_linear_trend" for name in combined_feature_names
    )
    if context_predictor_count == 0:
        combined_diagnostic["status"] = "NOT_COMPUTABLE_NO_ELIGIBLE_CONTEXT_PREDICTORS"
    elif combined_pair_count < 8 or residual_df < 3:
        combined_diagnostic["status"] = "NOT_COMPUTABLE_INSUFFICIENT_PAIRS_OR_RESIDUAL_DEGREES_OF_FREEDOM"
    elif design_rank < combined_design.shape[1]:
        combined_diagnostic["status"] = "NOT_COMPUTABLE_RANK_DEFICIENT_COMBINED_CONTEXT_DESIGN"
    else:
        coefficients, _, _, _ = np.linalg.lstsq(combined_design, joint_observations, rcond=None)
        residuals = joint_observations - combined_design @ coefficients
        residual_covariance = (residuals.T @ residuals) / residual_df
        residual_covariance = (residual_covariance + residual_covariance.T) / 2.0
        raw_covariance = np.atleast_2d(np.cov(joint_observations, rowvar=False, ddof=1))
        total_ss = np.sum((joint_observations - joint_observations.mean(axis=0)) ** 2, axis=0)
        residual_ss = np.sum(residuals ** 2, axis=0)
        parameter_names = local_parameter_order + portal_parameter_order
        coordinate_r_squared = [
            {"parameter": name, "r_squared": None if total_ss[index] <= 0.0 else float(1.0 - residual_ss[index] / total_ss[index])}
            for index, name in enumerate(parameter_names)
        ]
        combined_diagnostic.update({
            "status": "COMBINED_CONDITION_COVARIANCE_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED",
            "available": True,
            "covariance_comparison": covariance_change_summary(raw_covariance, residual_covariance),
            "coordinate_fit_r_squared": coordinate_r_squared,
            "median_coordinate_r_squared": float(np.median([item["r_squared"] for item in coordinate_r_squared if item["r_squared"] is not None])) if any(item["r_squared"] is not None for item in coordinate_r_squared) else None,
            "residual_covariance_mm2": residual_covariance.tolist(),
            "interpretation": (
                "DESCRIPTIVE_ADDITIVE_RESIDUAL_COVARIANCE_ON_IDENTICAL_COMPLETE_PAIRS; "
                "CONDITIONAL_MODEL_SENSITIVITY_NOT_PRIMARY_ESTIMATE; NO_CAUSAL_CLAIM; "
                "NO_NONLINEAR_OR_INTERACTION_EFFECTS; NO_AUTOMATIC_CORRECTION_OR_POINT_EXCLUSION"
            ),
        })
        combined_diagnostic["available"] = True

        # Paired-row influence review: keep the full-sample feature encoding fixed,
        # remove one complete local/portal pair at a time, and refit the response.
        # No row is deleted from the primary estimate and no threshold is applied.
        def combined_pair_influence_diagnostics() -> dict[str, Any]:
            design_columns = int(combined_design.shape[1])
            observation_dimension = int(joint_observations.shape[1])
            design_pseudoinverse = np.linalg.pinv(combined_design)
            hat_diagonal = np.sum(combined_design * design_pseudoinverse.T, axis=1)
            residual_precision = np.linalg.pinv(residual_covariance, hermitian=True)
            residual_covariance_rank = int(np.linalg.matrix_rank(residual_covariance))
            pair_results: list[dict[str, Any]] = []
            full_fitted_values = combined_design @ coefficients
            for omitted_index, pair_id in enumerate(pair_order):
                keep = np.arange(combined_pair_count) != omitted_index
                reduced_design = combined_design[keep, :]
                reduced_targets = joint_observations[keep, :]
                reduced_rank = int(np.linalg.matrix_rank(reduced_design))
                reduced_df = int(np.sum(keep)) - reduced_rank
                leverage = float(hat_diagonal[omitted_index])
                residual_vector = residuals[omitted_index]
                mahalanobis_squared = float(residual_vector @ residual_precision @ residual_vector)
                mahalanobis_distance = float(math.sqrt(max(0.0, mahalanobis_squared)))
                cook_distance = (
                    float((mahalanobis_squared / max(1, observation_dimension)) * leverage / ((1.0 - leverage) ** 2))
                    if leverage < 1.0 - 1e-12 else None
                )
                item: dict[str, Any] = {
                    "pair_id": pair_id,
                    "status": "NOT_COMPUTABLE_INSUFFICIENT_TRAINING_RESIDUAL_DF",
                    "leverage": leverage,
                    "leverage_adjusted_residual_mahalanobis_distance": (
                        float(mahalanobis_distance / math.sqrt(max(1e-12, 1.0 - leverage)))
                        if leverage < 1.0 else None
                    ),
                    "residual_mahalanobis_distance": mahalanobis_distance,
                    "generalized_cook_distance": cook_distance,
                    "reduced_design_rank": reduced_rank,
                    "reduced_residual_degrees_of_freedom": reduced_df,
                    "relative_coefficient_frobenius_change": None,
                    "maximum_absolute_coefficient_change": None,
                    "mean_retained_pair_fitted_value_shift_mm": None,
                    "maximum_retained_pair_fitted_value_shift_mm": None,
                    "residual_covariance_change": None,
                }
                if reduced_rank < design_columns:
                    item["status"] = "NOT_COMPUTABLE_RANK_DEFICIENT_AFTER_PAIR_OMISSION"
                    pair_results.append(item)
                    continue
                if reduced_df < 3:
                    pair_results.append(item)
                    continue
                reduced_coefficients, _, _, _ = np.linalg.lstsq(reduced_design, reduced_targets, rcond=None)
                reduced_residuals = reduced_targets - reduced_design @ reduced_coefficients
                reduced_covariance = (reduced_residuals.T @ reduced_residuals) / reduced_df
                reduced_covariance = (reduced_covariance + reduced_covariance.T) / 2.0
                coefficient_delta = reduced_coefficients - coefficients
                coefficient_norm = float(np.linalg.norm(coefficients, ord="fro"))
                retained_full_fits = full_fitted_values[keep, :]
                retained_reduced_fits = reduced_design @ reduced_coefficients
                fitted_value_shifts = np.linalg.norm(retained_reduced_fits - retained_full_fits, axis=1)
                item.update({
                    "status": "PAIR_OMISSION_INFLUENCE_AVAILABLE_REVIEW_REQUIRED",
                    "relative_coefficient_frobenius_change": float(
                        np.linalg.norm(coefficient_delta, ord="fro") / coefficient_norm
                    ) if coefficient_norm > 0.0 else None,
                    "maximum_absolute_coefficient_change": float(np.max(np.abs(coefficient_delta))),
                    "maximum_absolute_coefficient_change_by_coordinate": [
                        {"parameter": parameter_names[index], "maximum_absolute_change": float(np.max(np.abs(coefficient_delta[:, index])))}
                        for index in range(observation_dimension)
                    ],
                    "mean_retained_pair_fitted_value_shift_mm": float(np.sqrt(np.mean((retained_reduced_fits - retained_full_fits) ** 2))),
                    "maximum_retained_pair_fitted_value_shift_mm": float(np.max(fitted_value_shifts)),
                    "most_shifted_retained_pair_id": pair_order[np.flatnonzero(keep)[int(np.argmax(fitted_value_shifts))]],
                    "residual_covariance_change": {
                        "reference_full_model_joint_covariance_rank": int(np.linalg.matrix_rank(residual_covariance)),
                        "pair_omitted_joint_covariance_rank": int(np.linalg.matrix_rank(reduced_covariance)),
                        "joint_covariance_relative_frobenius_change": (
                            float(np.linalg.norm(reduced_covariance - residual_covariance, ord="fro") / np.linalg.norm(residual_covariance, ord="fro"))
                            if np.linalg.norm(residual_covariance, ord="fro") > 0.0 else None
                        ),
                        "joint_covariance_maximum_absolute_entry_change_mm2": float(np.max(np.abs(reduced_covariance - residual_covariance))),
                        "cross_frame_covariance_relative_frobenius_change": (
                            float(np.linalg.norm(reduced_covariance[:local_dimension, local_dimension:] - residual_covariance[:local_dimension, local_dimension:], ord="fro")
                                  / np.linalg.norm(residual_covariance[:local_dimension, local_dimension:], ord="fro"))
                            if np.linalg.norm(residual_covariance[:local_dimension, local_dimension:], ord="fro") > 0.0 else None
                        ),
                        "cross_frame_covariance_maximum_absolute_entry_change_mm2": float(np.max(np.abs(
                            reduced_covariance[:local_dimension, local_dimension:] - residual_covariance[:local_dimension, local_dimension:]
                        ))),
                    },
                })
                pair_results.append(item)

            available = [item for item in pair_results if item["status"] == "PAIR_OMISSION_INFLUENCE_AVAILABLE_REVIEW_REQUIRED"]
            def highest(field: str) -> str | None:
                eligible = [item for item in available if item.get(field) is not None]
                return max(eligible, key=lambda item: item[field])["pair_id"] if eligible else None
            cook_order = sorted(
                [item for item in available if item.get("generalized_cook_distance") is not None],
                key=lambda item: item["generalized_cook_distance"],
                reverse=True,
            )
            coefficient_order = sorted(
                [item for item in available if item.get("relative_coefficient_frobenius_change") is not None],
                key=lambda item: item["relative_coefficient_frobenius_change"],
                reverse=True,
            )
            covariance_order = sorted(
                [item for item in available if item.get("residual_covariance_change") is not None],
                key=lambda item: item["residual_covariance_change"].get("cross_frame_covariance_relative_frobenius_change") or -1.0,
                reverse=True,
            )
            return {
                "status": "COMBINED_MODEL_PAIR_INFLUENCE_AVAILABLE_REVIEW_REQUIRED" if available else "NOT_COMPUTABLE_NO_ELIGIBLE_PAIR_OMISSIONS",
                "available": bool(available),
                "method": "FIXED_FULL_SAMPLE_DESIGN_MULTIVARIATE_OLS_LEAVE_ONE_PAIRED_ROW_OUT",
                "paired_round_count": combined_pair_count,
                "design_column_count_including_intercept": design_columns,
                "full_model_residual_degrees_of_freedom": residual_df,
                "full_model_residual_covariance_rank": residual_covariance_rank,
                "design_columns_per_pair": float(design_columns / combined_pair_count) if combined_pair_count else None,
                "maximum_leverage_pair_id": max(pair_results, key=lambda item: item["leverage"])["pair_id"] if pair_results else None,
                "maximum_leverage": max((item["leverage"] for item in pair_results), default=None),
                "available_pair_omission_count": len(available),
                "unavailable_pair_omission_count": len(pair_results) - len(available),
                "maximum_generalized_cook_distance_pair_id": cook_order[0]["pair_id"] if cook_order else None,
                "maximum_relative_coefficient_change_pair_id": coefficient_order[0]["pair_id"] if coefficient_order else None,
                "maximum_cross_frame_residual_covariance_change_pair_id": covariance_order[0]["pair_id"] if covariance_order else None,
                "top_pairs_by_generalized_cook_distance": [
                    {"pair_id": item["pair_id"], "generalized_cook_distance": item["generalized_cook_distance"], "leverage": item["leverage"], "residual_mahalanobis_distance": item["residual_mahalanobis_distance"]}
                    for item in cook_order[:5]
                ],
                "top_pairs_by_relative_coefficient_change": [
                    {"pair_id": item["pair_id"], "relative_coefficient_frobenius_change": item["relative_coefficient_frobenius_change"]}
                    for item in coefficient_order[:5]
                ],
                "top_pairs_by_cross_frame_residual_covariance_change": [
                    {"pair_id": item["pair_id"], "relative_cross_frame_covariance_change": item["residual_covariance_change"]["cross_frame_covariance_relative_frobenius_change"]}
                    for item in covariance_order[:5]
                ],
                "pair_diagnostics": pair_results,
                "generalized_cook_distance_definition": "(RESIDUAL_MAHALANOBIS_SQUARED / RESPONSE_DIMENSION) * LEVERAGE / (1 - LEVERAGE)^2; DESCRIPTIVE_MULTIVARIATE_INFLUENCE_INDEX",
                "interpretation": (
                    "COMPLETE_PAIRED_ROW_OMISSION_REVIEW_ONLY; FULL_SAMPLE_FEATURE_ENCODING_HELD_FIXED; "
                    "NO_COOK_DISTANCE_CUTOFF_NO_AUTOMATIC_OUTLIER_LABEL_NO_PAIR_DELETION; "
                    "A_HIGH_INFLUENCE_PAIR_MAY_BE_VALID_PHYSICAL_INFORMATION"
                ),
            }

        combined_diagnostic["pair_influence_diagnostics"] = combined_pair_influence_diagnostics()

        # Compare robust estimators on the same complete paired rows and fixed
        # feature matrix. These are in-sample sensitivity alternatives only;
        # neither fit changes the primary OLS covariance or removes an observation.
        def combined_robust_regression_sensitivity() -> dict[str, Any]:
            design_columns = int(combined_design.shape[1])
            sample_count = int(combined_pair_count)
            response_dimension = int(joint_observations.shape[1])
            parameter_count = int(coefficients.shape[0])
            minimum_fit_count = design_columns + 3
            # All six response coordinates are expressed in millimetres. A
            # joint Euclidean norm keeps the complete pair as the RANSAC unit.
            ols_distances = np.linalg.norm(residuals, axis=1)
            distance_median = float(np.median(ols_distances))
            distance_mad = float(np.median(np.abs(ols_distances - distance_median)))
            robust_distance_scale = 1.4826 * distance_mad
            huber_cutoff = float(distance_median + 1.345 * robust_distance_scale)
            ransac_threshold = float(distance_median + 4.5 * robust_distance_scale)
            if huber_cutoff <= 1e-12:
                huber_cutoff = max(1e-9, distance_median + 1e-9)
            if ransac_threshold <= 1e-12:
                ransac_threshold = max(1e-9, distance_median + 1e-9)

            def fit_metrics(method_coefficients: np.ndarray, method_name: str, pair_weights: np.ndarray | None = None) -> dict[str, Any]:
                method_fitted = combined_design @ method_coefficients
                method_residuals = joint_observations - method_fitted
                method_covariance = (method_residuals.T @ method_residuals) / residual_df
                method_covariance = (method_covariance + method_covariance.T) / 2.0
                coefficient_difference = method_coefficients - coefficients
                coefficient_norm = float(np.linalg.norm(coefficients, ord="fro"))
                per_coordinate = []
                for coordinate_index, parameter_name in enumerate(parameter_names):
                    per_coordinate.append({
                        "parameter": parameter_name,
                        "rmse_mm": float(math.sqrt(np.mean(method_residuals[:, coordinate_index] ** 2))),
                        "mae_mm": float(np.mean(np.abs(method_residuals[:, coordinate_index]))),
                        "ols_rmse_mm": float(math.sqrt(np.mean(residuals[:, coordinate_index] ** 2))),
                    })
                result = {
                    "status": f"{method_name}_FIT_AVAILABLE_REVIEW_REQUIRED",
                    "all_pair_pooled_rmse_mm": float(math.sqrt(np.mean(method_residuals ** 2))),
                    "all_pair_pooled_mae_mm": float(np.mean(np.abs(method_residuals))),
                    "coordinate_metrics": per_coordinate,
                    "relative_coefficient_frobenius_change_vs_ols": (
                        float(np.linalg.norm(coefficient_difference, ord="fro") / coefficient_norm)
                        if coefficient_norm > 0.0 else None
                    ),
                    "maximum_absolute_coefficient_change_vs_ols": float(np.max(np.abs(coefficient_difference))),
                    "maximum_absolute_coefficient_change_by_coordinate": [
                        {"parameter": parameter_names[index], "maximum_absolute_change": float(np.max(np.abs(coefficient_difference[:, index])))}
                        for index in range(response_dimension)
                    ],
                    "residual_covariance_comparison_vs_ols": covariance_change_summary(residual_covariance, method_covariance),
                    "residual_covariance_mm2_descriptive_only": method_covariance.tolist(),
                }
                if pair_weights is not None:
                    result["pair_weights"] = [
                        {"pair_id": pair_order[index], "weight": float(pair_weights[index])}
                        for index in range(sample_count)
                    ]
                    result["downweighted_pair_ids"] = [
                        pair_order[index] for index in range(sample_count) if pair_weights[index] < 0.999999
                    ]
                    result["downweighted_pair_count"] = len(result["downweighted_pair_ids"])
                return result

            # Multivariate Huber IRLS: one radial residual distance and one shared
            # weight per pair, so all six paired coordinates retain their linkage.
            huber_coefficients = coefficients.copy()
            huber_iterations = 0
            huber_converged = False
            huber_weights = np.ones(sample_count, dtype=float)
            # Fixed robust cutoff derived once from the OLS residual-distance distribution.
            for iteration in range(1, 101):
                current_residuals = joint_observations - combined_design @ huber_coefficients
                current_distances = np.linalg.norm(current_residuals, axis=1)
                huber_weights = np.ones(sample_count, dtype=float)
                nonzero = current_distances > huber_cutoff
                huber_weights[nonzero] = huber_cutoff / current_distances[nonzero]
                sqrt_weights = np.sqrt(huber_weights)
                weighted_design = combined_design * sqrt_weights[:, None]
                weighted_targets = joint_observations * sqrt_weights[:, None]
                updated_coefficients, _, _, _ = np.linalg.lstsq(weighted_design, weighted_targets, rcond=None)
                coefficient_step = float(np.linalg.norm(updated_coefficients - huber_coefficients, ord="fro"))
                coefficient_scale = max(1.0, float(np.linalg.norm(huber_coefficients, ord="fro")))
                huber_coefficients = updated_coefficients
                huber_iterations = iteration
                if coefficient_step <= 1e-9 * coefficient_scale:
                    huber_converged = True
                    break
            huber_residuals = joint_observations - combined_design @ huber_coefficients
            huber_distances = np.linalg.norm(huber_residuals, axis=1)
            huber_weights = np.ones(sample_count, dtype=float)
            huber_outside = huber_distances > huber_cutoff
            huber_weights[huber_outside] = huber_cutoff / huber_distances[huber_outside]
            huber_design = combined_design * np.sqrt(huber_weights)[:, None]
            huber_targets = joint_observations * np.sqrt(huber_weights)[:, None]
            huber_coefficients, _, _, _ = np.linalg.lstsq(huber_design, huber_targets, rcond=None)
            huber_diagnostics = fit_metrics(huber_coefficients, "HUBER_MULTIVARIATE_IRLS", huber_weights)
            huber_unit_weight_indices = np.flatnonzero(huber_weights >= 0.999999)
            huber_downweighted_indices = np.flatnonzero(huber_weights < 0.999999)
            huber_diagnostics.update({
                "method": "MULTIVARIATE_RADIAL_HUBER_IRLS_SHARED_WEIGHT_PER_PAIRED_ROUND",
                "unit_weight_pair_count": int(len(huber_unit_weight_indices)),
                "unit_weight_pair_ids": [pair_order[index] for index in huber_unit_weight_indices],
                "unit_weight_pair_pooled_rmse_mm": (
                    float(math.sqrt(np.mean(huber_residuals[huber_unit_weight_indices, :] ** 2)))
                    if len(huber_unit_weight_indices) else None
                ),
                "downweighted_pair_pooled_rmse_mm": (
                    float(math.sqrt(np.mean(huber_residuals[huber_downweighted_indices, :] ** 2)))
                    if len(huber_downweighted_indices) else None
                ),
                "status": "HUBER_FIT_AVAILABLE_REVIEW_REQUIRED" if huber_converged else "HUBER_FIT_MAX_ITERATIONS_REACHED_REVIEW_REQUIRED",
                "converged": huber_converged,
                "iteration_count": huber_iterations,
                "maximum_iteration_count": 100,
                "distance_cutoff": huber_cutoff,
                "distance_cutoff_rule": "OLS_JOINT_EUCLIDEAN_RESIDUAL_NORM_MEDIAN_PLUS_1.345_TIMES_1.4826_TIMES_MEDIAN_ABSOLUTE_DEVIATION",
                "residual_distance_metric": "EUCLIDEAN_NORM_OF_SIX_COORDINATE_RESIDUAL_VECTOR_MM",
                "ols_residual_distance_median": distance_median,
                "ols_residual_distance_mad": distance_mad,
                "interpretation": "IN_SAMPLE_ROBUST_SENSITIVITY_ONLY; ONE_WEIGHT_PER_COMPLETE_PAIR; NO_AUTOMATIC_REPLACEMENT_OR_PAIR_EXCLUSION",
            })

            # Deterministic RANSAC over complete paired rows. Subsets must leave
            # at least three training residual degrees of freedom and full rank.
            ransac_diagnostics: dict[str, Any] = {
                "method": "DETERMINISTIC_PAIRED_ROW_RANSAC",
                "status": "NOT_COMPUTABLE_REQUIRES_AT_LEAST_TWO_MINIMUM_SIZE_SUBSETS",
                "available": False,
                "random_seed": 20261224,
                "requested_candidate_count": 128,
                "evaluated_candidate_count": 0,
                "minimum_subset_pair_count": minimum_fit_count,
                "minimum_total_pair_count": 2 * minimum_fit_count,
                "consensus_threshold": ransac_threshold,
                "consensus_threshold_rule": "OLS_JOINT_EUCLIDEAN_RESIDUAL_NORM_MEDIAN_PLUS_4.5_TIMES_1.4826_TIMES_MEDIAN_ABSOLUTE_DEVIATION",
                "residual_distance_metric": "EUCLIDEAN_NORM_OF_SIX_COORDINATE_RESIDUAL_VECTOR_MM",
                "consensus_pair_count": None,
                "consensus_pair_ids": [],
                "candidate_non_consensus_pair_ids": [],
                "refitted_model": None,
                "interpretation": "RANSAC_IS_A_SENSITIVITY_CANDIDATE_NOT_AN_OUTLIER_DECISION_OR_AUTOMATIC_DATA_FILTER",
            }
            if sample_count >= 2 * minimum_fit_count:
                sample_size = minimum_fit_count
                candidate_count = 128
                rng = np.random.default_rng(20261224)
                best_mask: np.ndarray | None = None
                best_median_distance = math.inf
                best_consensus_count = -1
                seen_subsets: set[tuple[int, ...]] = set()
                for _ in range(candidate_count):
                    subset = tuple(sorted(int(value) for value in rng.choice(sample_count, size=sample_size, replace=False)))
                    if subset in seen_subsets:
                        continue
                    seen_subsets.add(subset)
                    subset_indices = np.asarray(subset, dtype=int)
                    subset_design = combined_design[subset_indices, :]
                    if int(np.linalg.matrix_rank(subset_design)) < design_columns:
                        continue
                    subset_coefficients, _, _, _ = np.linalg.lstsq(
                        subset_design, joint_observations[subset_indices, :], rcond=None
                    )
                    candidate_residuals = joint_observations - combined_design @ subset_coefficients
                    candidate_distances = np.linalg.norm(candidate_residuals, axis=1)
                    inlier_mask = candidate_distances <= ransac_threshold
                    consensus_count = int(np.sum(inlier_mask))
                    if consensus_count < minimum_fit_count:
                        continue
                    median_inlier_distance = float(np.median(candidate_distances[inlier_mask]))
                    ransac_diagnostics["evaluated_candidate_count"] += 1
                    if consensus_count > best_consensus_count or (
                        consensus_count == best_consensus_count and median_inlier_distance < best_median_distance
                    ):
                        best_mask = inlier_mask
                        best_consensus_count = consensus_count
                        best_median_distance = median_inlier_distance
                if best_mask is not None:
                    consensus_indices = np.flatnonzero(best_mask)
                    consensus_design = combined_design[consensus_indices, :]
                    consensus_rank = int(np.linalg.matrix_rank(consensus_design))
                    consensus_df = int(len(consensus_indices)) - consensus_rank
                    ransac_diagnostics.update({
                        "available": False,
                        "consensus_pair_count": int(len(consensus_indices)),
                        "consensus_pair_ids": [pair_order[index] for index in consensus_indices],
                        "candidate_non_consensus_pair_ids": [pair_order[index] for index in range(sample_count) if not best_mask[index]],
                        "consensus_design_rank": consensus_rank,
                        "consensus_residual_degrees_of_freedom": consensus_df,
                    })
                    if consensus_rank == design_columns and consensus_df >= 3:
                        ransac_coefficients, _, _, _ = np.linalg.lstsq(
                            consensus_design, joint_observations[consensus_indices, :], rcond=None
                        )
                        ransac_fit = fit_metrics(ransac_coefficients, "RANSAC_CONSENSUS_REFIT")
                        ransac_fit["consensus_training_pair_ids"] = [pair_order[index] for index in consensus_indices]
                        ransac_fit["candidate_non_consensus_pair_ids"] = ransac_diagnostics["candidate_non_consensus_pair_ids"]
                        ransac_fitted = combined_design @ ransac_coefficients
                        ransac_residuals = joint_observations - ransac_fitted
                        non_consensus_indices = np.flatnonzero(~best_mask)
                        ransac_fit["consensus_pair_pooled_rmse_mm"] = float(
                            math.sqrt(np.mean(ransac_residuals[consensus_indices, :] ** 2))
                        )
                        ransac_fit["candidate_non_consensus_pair_pooled_rmse_mm"] = (
                            float(math.sqrt(np.mean(ransac_residuals[non_consensus_indices, :] ** 2)))
                            if len(non_consensus_indices) else None
                        )
                        ransac_diagnostics.update({
                            "status": "RANSAC_CONSENSUS_REFIT_AVAILABLE_REVIEW_REQUIRED",
                            "available": True,
                            "refitted_model": ransac_fit,
                        })
                    else:
                        ransac_diagnostics["status"] = "NOT_COMPUTABLE_RANK_OR_RESIDUAL_DF_IN_RANSAC_CONSENSUS"
                else:
                    ransac_diagnostics["status"] = "NOT_COMPUTABLE_NO_RANSAC_CONSENSUS"

            return {
                "status": "ROBUST_REGRESSION_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED",
                "available": True,
                "method_scope": "PARALLEL_IN_SAMPLE_ALTERNATIVE_FITS_ON_IDENTICAL_PAIRED_ROWS_AND_FIXED_FULL_SAMPLE_DESIGN",
                "paired_round_count": sample_count,
                "design_column_count_including_intercept": design_columns,
                "minimum_residual_degrees_of_freedom": 3,
                "ols_reference": {
                    "pooled_rmse_mm": float(math.sqrt(np.mean(residuals ** 2))),
                    "pooled_mae_mm": float(np.mean(np.abs(residuals))),
                    "residual_covariance_rank": int(np.linalg.matrix_rank(residual_covariance)),
                },
                "huber": huber_diagnostics,
                "ransac": ransac_diagnostics,
                "interpretation": (
                    "ROBUST_FITS_ARE_SENSITIVITY_COMPARATORS_NOT_REPLACEMENTS; SAME_PAIRED_ROWS_AND_RESPONSE_DIMENSIONS; "
                    "NO_AUTOMATIC_OUTLIER_CLASSIFICATION_NO_POINT_EXCLUSION_NO_PRIMARY_COVARIANCE_CHANGE; "
                    "IN_SAMPLE_METRICS_ARE_NOT_GENERALIZATION_ESTIMATES"
                ),
            }

        combined_diagnostic["robust_regression_sensitivity"] = combined_robust_regression_sensitivity()

        # Residual diagnostics are conditional screens on this fitted model.
        # They deliberately avoid p-values and automatic acceptance thresholds.
        def average_ranks(values: np.ndarray) -> np.ndarray:
            order = np.argsort(values, kind="mergesort")
            sorted_values = values[order]
            ranks = np.empty(values.size, dtype=float)
            start = 0
            while start < values.size:
                end = start + 1
                while end < values.size and sorted_values[end] == sorted_values[start]:
                    end += 1
                average_rank = (start + 1 + end) / 2.0
                ranks[order[start:end]] = average_rank
                start = end
            return ranks

        def spearman_rank_correlation(left: np.ndarray, right: np.ndarray) -> float | None:
            if left.size < 3 or right.size != left.size:
                return None
            left_ranks = average_ranks(left)
            right_ranks = average_ranks(right)
            left_centered = left_ranks - float(np.mean(left_ranks))
            right_centered = right_ranks - float(np.mean(right_ranks))
            denominator = float(np.linalg.norm(left_centered) * np.linalg.norm(right_centered))
            if denominator <= 0.0:
                return None
            return float(np.clip(np.dot(left_centered, right_centered) / denominator, -1.0, 1.0))

        fitted_values = combined_design @ coefficients
        parameter_names = local_parameter_order + portal_parameter_order
        residual_scale_associations: list[dict[str, Any]] = []
        absolute_residual_fit_associations: list[dict[str, Any]] = []
        abs_residuals = np.abs(residuals)
        for coordinate_index, coordinate_name in enumerate(parameter_names):
            association = spearman_rank_correlation(abs_residuals[:, coordinate_index], fitted_values[:, coordinate_index])
            absolute_residual_fit_associations.append({
                "parameter": coordinate_name,
                "spearman_abs_residual_vs_fitted": association,
                "absolute_residual_median_mm": float(np.median(abs_residuals[:, coordinate_index])),
                "absolute_residual_maximum_mm": float(np.max(abs_residuals[:, coordinate_index])),
            })
        for feature_name, feature_values in zip(combined_feature_names, combined_features):
            coordinate_correlations = [
                spearman_rank_correlation(abs_residuals[:, coordinate_index], feature_values)
                for coordinate_index in range(len(parameter_names))
            ]
            available_correlations = [value for value in coordinate_correlations if value is not None]
            residual_scale_associations.append({
                "predictor": feature_name,
                "coordinate_spearman_abs_residual_associations": [
                    {"parameter": name, "spearman": coordinate_correlations[index]}
                    for index, name in enumerate(parameter_names)
                ],
                "available_coordinate_count": len(available_correlations),
                "median_absolute_spearman": float(np.median(np.abs(available_correlations))) if available_correlations else None,
                "maximum_absolute_spearman": float(np.max(np.abs(available_correlations))) if available_correlations else None,
            })
        heteroscedasticity_diagnostics = {
            "status": "RESIDUAL_SCALE_ASSOCIATION_SCREEN_AVAILABLE_REVIEW_REQUIRED",
            "method": "SPEARMAN_ASSOCIATION_OF_ABSOLUTE_OLS_RESIDUALS_WITH_FITTED_VALUES_AND_INCLUDED_PREDICTORS",
            "paired_round_count": combined_pair_count,
            "residual_degrees_of_freedom": residual_df,
            "coordinate_abs_residual_vs_fitted": absolute_residual_fit_associations,
            "predictor_abs_residual_associations": residual_scale_associations,
            "maximum_absolute_abs_residual_vs_fitted_spearman": (
                max((abs(item["spearman_abs_residual_vs_fitted"]) for item in absolute_residual_fit_associations if item["spearman_abs_residual_vs_fitted"] is not None), default=None)
            ),
            "interpretation": "DESCRIPTIVE_RESIDUAL_SCALE_PATTERN_ONLY; NO_HETEROSCEDASTICITY_TEST_OR_ACCEPTANCE_THRESHOLD",
        }

        nonlinear_candidates: list[dict[str, Any]] = []
        for feature_index, (feature_name, feature_spec) in enumerate(zip(combined_feature_names, combined_feature_specs)):
            if feature_spec.get("kind") != "STANDARDIZED_CONTINUOUS":
                continue
            feature_values = np.asarray(combined_features[feature_index], dtype=float)
            quadratic = feature_values ** 2
            quadratic -= float(np.mean(quadratic))
            candidate_design = np.column_stack((combined_design, quadratic))
            candidate_rank = int(np.linalg.matrix_rank(candidate_design))
            candidate_df = combined_pair_count - candidate_rank
            candidate_result: dict[str, Any] = {
                "predictor": feature_name,
                "status": "NOT_COMPUTABLE_REQUIRES_TEN_PAIRS_AND_THREE_RESIDUAL_DF",
                "paired_round_count": combined_pair_count,
                "design_rank": candidate_rank,
                "design_column_count": int(candidate_design.shape[1]),
                "residual_degrees_of_freedom": candidate_df,
                "median_coordinate_sse_reduction_fraction": None,
                "maximum_coordinate_sse_reduction_fraction": None,
                "covariance_comparison": None,
            }
            if combined_pair_count < 10 or candidate_df < 3:
                pass
            elif candidate_rank < candidate_design.shape[1]:
                candidate_result["status"] = "NOT_COMPUTABLE_RANK_DEFICIENT_QUADRATIC_EXTENSION"
            else:
                quadratic_coefficients, _, _, _ = np.linalg.lstsq(candidate_design, joint_observations, rcond=None)
                quadratic_residuals = joint_observations - candidate_design @ quadratic_coefficients
                base_sse = np.sum(residuals ** 2, axis=0)
                quadratic_sse = np.sum(quadratic_residuals ** 2, axis=0)
                reduction = np.divide(
                    base_sse - quadratic_sse,
                    base_sse,
                    out=np.zeros_like(base_sse),
                    where=base_sse > 0.0,
                )
                quadratic_covariance = (quadratic_residuals.T @ quadratic_residuals) / candidate_df
                quadratic_covariance = (quadratic_covariance + quadratic_covariance.T) / 2.0
                candidate_result.update({
                    "status": "QUADRATIC_EXTENSION_SCREEN_AVAILABLE_REVIEW_REQUIRED",
                    "median_coordinate_sse_reduction_fraction": float(np.median(reduction)),
                    "maximum_coordinate_sse_reduction_fraction": float(np.max(reduction)),
                    "coordinate_sse_reduction_fraction": [
                        {"parameter": name, "fraction": float(reduction[index])}
                        for index, name in enumerate(parameter_names)
                    ],
                    "covariance_comparison": covariance_change_summary(residual_covariance, quadratic_covariance),
                    "interpretation": "ONE_PREDICTOR_AT_A_TIME_QUADRATIC_EXTENSION; DESCRIPTIVE_ONLY_NO_NONLINEARITY_TEST",
                })
            nonlinear_candidates.append(candidate_result)
        nonlinear_available = any(item["status"] == "QUADRATIC_EXTENSION_SCREEN_AVAILABLE_REVIEW_REQUIRED" for item in nonlinear_candidates)
        nonlinear_diagnostics = {
            "status": "QUADRATIC_NONLINEARITY_SCREEN_AVAILABLE_REVIEW_REQUIRED" if nonlinear_available else (
                "NOT_COMPUTABLE_NO_ELIGIBLE_QUADRATIC_EXTENSION" if not nonlinear_candidates else "NOT_COMPUTABLE_INSUFFICIENT_PAIRS_OR_RANK"
            ),
            "method": "ONE_AT_A_TIME_QUADRATIC_EXTENSION_TO_EACH_CONTINUOUS_ADDITIVE_PREDICTOR",
            "candidate_count": len(nonlinear_candidates),
            "available_candidate_count": sum(item["status"] == "QUADRATIC_EXTENSION_SCREEN_AVAILABLE_REVIEW_REQUIRED" for item in nonlinear_candidates),
            "candidates": nonlinear_candidates,
            "interpretation": "SCREENING_ONLY_NO_P_VALUES_NO_AUTO_SELECTION_NO_AUTOMATIC_CORRECTION",
        }

        interaction_candidates: list[dict[str, Any]] = []
        continuous_features = [
            (name, np.asarray(values, dtype=float))
            for name, values, spec in zip(combined_feature_names, combined_features, combined_feature_specs)
            if spec.get("kind") == "STANDARDIZED_CONTINUOUS" and ":" in name
        ]
        categorical_features = [
            (name, np.asarray(values, dtype=float))
            for name, values, spec in zip(combined_feature_names, combined_features, combined_feature_specs)
            if spec.get("kind") == "CATEGORICAL_REFERENCE_DUMMY"
        ]
        for continuous_name, continuous_values in continuous_features:
            continuous_frame = continuous_name.split(":", 1)[0]
            if continuous_name == "acquisition_sequence_linear_trend":
                continue
            for category_name, category_values in categorical_features:
                category_frame = category_name.split(":", 1)[0]
                if continuous_frame != category_frame:
                    continue
                interaction = continuous_values * category_values
                interaction -= float(np.mean(interaction))
                candidate_design = np.column_stack((combined_design, interaction))
                candidate_rank = int(np.linalg.matrix_rank(candidate_design))
                candidate_df = combined_pair_count - candidate_rank
                interaction_name = f"{continuous_name}×{category_name}"
                candidate_result = {
                    "interaction": interaction_name,
                    "continuous_predictor": continuous_name,
                    "state_indicator": category_name,
                    "status": "NOT_COMPUTABLE_REQUIRES_TWELVE_PAIRS_AND_THREE_RESIDUAL_DF",
                    "paired_round_count": combined_pair_count,
                    "design_rank": candidate_rank,
                    "design_column_count": int(candidate_design.shape[1]),
                    "residual_degrees_of_freedom": candidate_df,
                    "median_coordinate_sse_reduction_fraction": None,
                    "maximum_coordinate_sse_reduction_fraction": None,
                    "covariance_comparison": None,
                }
                if combined_pair_count < 12 or candidate_df < 3:
                    pass
                elif candidate_rank < candidate_design.shape[1]:
                    candidate_result["status"] = "NOT_COMPUTABLE_RANK_DEFICIENT_INTERACTION_EXTENSION"
                else:
                    interaction_coefficients, _, _, _ = np.linalg.lstsq(candidate_design, joint_observations, rcond=None)
                    interaction_residuals = joint_observations - candidate_design @ interaction_coefficients
                    base_sse = np.sum(residuals ** 2, axis=0)
                    interaction_sse = np.sum(interaction_residuals ** 2, axis=0)
                    reduction = np.divide(
                        base_sse - interaction_sse,
                        base_sse,
                        out=np.zeros_like(base_sse),
                        where=base_sse > 0.0,
                    )
                    interaction_covariance = (interaction_residuals.T @ interaction_residuals) / candidate_df
                    interaction_covariance = (interaction_covariance + interaction_covariance.T) / 2.0
                    candidate_result.update({
                        "status": "INTERACTION_EXTENSION_SCREEN_AVAILABLE_REVIEW_REQUIRED",
                        "median_coordinate_sse_reduction_fraction": float(np.median(reduction)),
                        "maximum_coordinate_sse_reduction_fraction": float(np.max(reduction)),
                        "coordinate_sse_reduction_fraction": [
                            {"parameter": name, "fraction": float(reduction[index])}
                            for index, name in enumerate(parameter_names)
                        ],
                        "covariance_comparison": covariance_change_summary(residual_covariance, interaction_covariance),
                        "interpretation": "ONE_INTERACTION_AT_A_TIME_ADDON; DESCRIPTIVE_ONLY_NO_INTERACTION_TEST",
                    })
                interaction_candidates.append(candidate_result)
        interaction_available = any(item["status"] == "INTERACTION_EXTENSION_SCREEN_AVAILABLE_REVIEW_REQUIRED" for item in interaction_candidates)
        interaction_diagnostics = {
            "status": "INTERACTION_SCREEN_AVAILABLE_REVIEW_REQUIRED" if interaction_available else (
                "NOT_COMPUTABLE_NO_ELIGIBLE_STATE_INTERACTIONS" if not interaction_candidates else "NOT_COMPUTABLE_INSUFFICIENT_PAIRS_OR_RANK"
            ),
            "method": "ONE_AT_A_TIME_ENVIRONMENTAL_PREDICTOR_BY_SAME_CAMPAIGN_CONFIGURATION_STATE_INTERACTION",
            "candidate_count": len(interaction_candidates),
            "available_candidate_count": sum(item["status"] == "INTERACTION_EXTENSION_SCREEN_AVAILABLE_REVIEW_REQUIRED" for item in interaction_candidates),
            "candidates": interaction_candidates,
            "interpretation": "SCREENING_ONLY_NO_P_VALUES_NO_AUTO_SELECTION_NO_AUTOMATIC_CORRECTION",
        }
        residual_diagnostics = {
            "status": "COMBINED_MODEL_RESIDUAL_DIAGNOSTICS_AVAILABLE_REVIEW_REQUIRED",
            "heteroscedasticity_screen": heteroscedasticity_diagnostics,
            "nonlinearity_screen": nonlinear_diagnostics,
            "interaction_screen": interaction_diagnostics,
            "interpretation": (
                "CONDITIONAL_DIAGNOSTIC_SCREENS_ONLY; NO_SIGNIFICANCE_TESTS; NO_PASS_FAIL_THRESHOLDS; "
                "NO_AUTOMATIC_MODEL_SELECTION_OR_COVARIANCE_REPLACEMENT"
            ),
        }
        combined_diagnostic["residual_diagnostics"] = residual_diagnostics

    parameter_names = local_parameter_order + portal_parameter_order
    if combined_diagnostic["available"]:
        combined_diagnostic["blocked_holdout_validation"] = _blocked_holdout_prediction_diagnostics(
            joint_observations,
            local_dimension,
            local_campaign,
            portal_campaign,
            pair_order,
            parameter_names,
        )
        combined_diagnostic["rolling_origin_validation"] = _rolling_origin_prediction_diagnostics(
            joint_observations,
            local_dimension,
            local_campaign,
            portal_campaign,
            pair_order,
            parameter_names,
        )
    else:
        combined_diagnostic["blocked_holdout_validation"] = {
            "method": "CHRONOLOGICAL_BLOCKED_HOLDOUT_ADDITIVE_OLS",
            "status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE",
            "available": False,
            "paired_round_count": combined_pair_count,
            "interpretation": "NO_HOLDOUT_FIT_WITHOUT_A_FULL_RANK_COMBINED_BASE_MODEL",
        }
        combined_diagnostic["rolling_origin_validation"] = {
            "method": "THREE_FOLD_EXPANDING_WINDOW_ROLLING_ORIGIN_ADDITIVE_OLS",
            "status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE",
            "available": False,
            "paired_round_count": combined_pair_count,
            "fold_count": 3,
            "successful_fold_count": 0,
            "folds": [],
            "pooled_metrics": None,
            "interpretation": "NO_ROLLING_ORIGIN_FIT_WITHOUT_A_FULL_RANK_COMBINED_BASE_MODEL",
        }
        combined_diagnostic["pair_influence_diagnostics"] = {
            "method": "FIXED_FULL_SAMPLE_DESIGN_MULTIVARIATE_OLS_LEAVE_ONE_PAIRED_ROW_OUT",
            "status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE",
            "available": False,
            "paired_round_count": combined_pair_count,
            "available_pair_omission_count": 0,
            "pair_diagnostics": [],
            "interpretation": "NO_PAIR_INFLUENCE_FIT_WITHOUT_A_FULL_RANK_COMBINED_BASE_MODEL",
        }
        combined_diagnostic["robust_regression_sensitivity"] = {
            "status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE",
            "available": False,
            "paired_round_count": combined_pair_count,
            "huber": {"status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"},
            "ransac": {"status": "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE", "available": False},
            "interpretation": "NO_ROBUST_ALTERNATIVE_FITS_WITHOUT_A_FULL_RANK_COMBINED_BASE_MODEL",
        }

    return {
        "status": (
            "ACQUISITION_CONTEXT_DIAGNOSTICS_AVAILABLE_REVIEW_REQUIRED"
            if any_context_recorded
            else "NOT_PROVIDED_ACQUISITION_CONTEXT"
        ),
        "available": any_context_recorded,
        "campaign_summaries": campaign_summaries,
        "coordinate_environment_associations": coordinate_associations,
        "setup_state_group_summaries": setup_state_group_summaries,
        "paired_environment_differences": paired_environment_differences,
        "environmental_covariance_sensitivity": covariance_context_sensitivity,
        "configuration_state_covariance_sensitivity": categorical_covariance_sensitivity,
        "combined_condition_covariance_sensitivity": combined_diagnostic,
        "interpretation": (
            "DESCRIPTIVE_ONLY_NO_TEMPERATURE_CORRECTION_NO_AUTOMATIC_POINT_EXCLUSION; "
            "ASSOCIATION_DOES_NOT_ESTABLISH_CAUSALITY_AND_MAY_BE_CONFOUNDED"
        ),
    }


def _change_point_diagnostics(
    joint_observations: np.ndarray,
    acquisition_sequences: np.ndarray,
    local_campaign: dict[str, Any],
    portal_campaign: dict[str, Any],
    pair_order: list[str],
    parameter_order: list[str],
    minimum_segment_pair_count: int = 3,
) -> dict[str, Any]:
    """Screen each coordinate for a single abrupt mean-level change.

    The method compares the full-sample constant model with every admissible
    two-segment constant-mean model. It is a descriptive screen only: it does
    not report significance, choose a segment automatically, or remove data.
    """
    sample_count, dimension = joint_observations.shape
    if sample_count < 2 * minimum_segment_pair_count:
        return {
            "status": "NOT_COMPUTABLE_REQUIRES_SIX_COMPLETE_PAIRS",
            "available": False,
            "method": "MAXIMUM_SINGLE_BREAK_PIECEWISE_CONSTANT_MEAN_SSE_REDUCTION",
            "minimum_segment_pair_count": minimum_segment_pair_count,
            "minimum_total_pair_count": 2 * minimum_segment_pair_count,
            "paired_round_count": sample_count,
            "coordinate_diagnostics": [],
            "interpretation": "DESCRIPTIVE_ONLY_NO_SIGNIFICANCE_TEST_NO_AUTOMATIC_SEGMENTATION",
        }

    event_map: dict[str, list[dict[str, Any]]] = {pair_id: [] for pair_id in pair_order}
    for frame_label, campaign in (("local", local_campaign), ("portal_global", portal_campaign)):
        contexts = campaign.get("pair_contexts", {})
        previous_states: dict[str, str] = {}
        for pair_id in pair_order:
            context = contexts.get(pair_id, {})
            if context.get("intervention_since_previous_pair") is True:
                event_map[pair_id].append({
                    "campaign": frame_label,
                    "event_type": "DECLARED_INTERVENTION",
                    "evidence_reference": context.get("intervention_evidence_reference"),
                })
            for state_field, event_type in (
                ("setup_state_id", "SETUP_STATE_TRANSITION"),
                ("mounting_state_id", "MOUNTING_STATE_TRANSITION"),
            ):
                state_value = context.get(state_field)
                if state_value is None:
                    continue
                if state_field in previous_states and previous_states[state_field] != state_value:
                    event_map[pair_id].append({
                        "campaign": frame_label,
                        "event_type": event_type,
                        "previous_state_id": previous_states[state_field],
                        "new_state_id": state_value,
                        "evidence_reference": context.get("setup_state_evidence_reference"),
                    })
                previous_states[state_field] = state_value

    coordinate_diagnostics: list[dict[str, Any]] = []
    for column_index, parameter_name in enumerate(parameter_order):
        values = joint_observations[:, column_index]
        overall_mean = float(np.mean(values))
        total_sse = float(np.sum((values - overall_mean) ** 2))
        centered_sequence = acquisition_sequences - acquisition_sequences.mean()
        centered_values = values - overall_mean
        sequence_ss = float(np.dot(centered_sequence, centered_sequence))
        slope = float(np.dot(centered_sequence, centered_values) / sequence_ss) if sequence_ss > 0.0 else 0.0
        linear_fitted = overall_mean + slope * centered_sequence
        linear_sse = float(np.sum((values - linear_fitted) ** 2))

        if total_sse <= 0.0:
            coordinate_diagnostics.append({
                "parameter": parameter_name,
                "status": "NOT_COMPUTABLE_NO_OBSERVED_VARIATION",
                "paired_round_count": sample_count,
                "constant_model_residual_sum_squares_mm2": total_sse,
                "linear_trend_residual_sum_squares_mm2": linear_sse,
                "candidate_breakpoint": None,
                "interpretation": "NO_OBSERVED_COORDINATE_VARIATION",
            })
            continue

        best_split: int | None = None
        best_step_sse = math.inf
        best_pre_mean = None
        best_post_mean = None
        for split_index in range(minimum_segment_pair_count, sample_count - minimum_segment_pair_count + 1):
            pre = values[:split_index]
            post = values[split_index:]
            pre_mean = float(np.mean(pre))
            post_mean = float(np.mean(post))
            step_sse = float(np.sum((pre - pre_mean) ** 2) + np.sum((post - post_mean) ** 2))
            if step_sse < best_step_sse:
                best_split = split_index
                best_step_sse = step_sse
                best_pre_mean = pre_mean
                best_post_mean = post_mean

        if best_split is None or best_pre_mean is None or best_post_mean is None:
            coordinate_diagnostics.append({
                "parameter": parameter_name,
                "status": "NOT_COMPUTABLE_NO_ADMISSIBLE_BREAKPOINT",
                "paired_round_count": sample_count,
                "candidate_breakpoint": None,
                "interpretation": "DESCRIPTIVE_ONLY_NO_SIGNIFICANCE_TEST_NO_AUTOMATIC_SEGMENTATION",
            })
            continue

        first_post_pair_id = pair_order[best_split]
        boundary_events = event_map[first_post_pair_id]
        step_sse_reduction = max(0.0, total_sse - best_step_sse)
        step_sse_reduction_fraction = step_sse_reduction / total_sse
        cusum_level_shift = math.sqrt(best_split * (sample_count - best_split) / sample_count) * (
            best_pre_mean - best_post_mean
        )
        coordinate_diagnostics.append({
            "parameter": parameter_name,
            "status": "SINGLE_BREAKPOINT_SCREEN_AVAILABLE_REVIEW_REQUIRED",
            "paired_round_count": sample_count,
            "minimum_segment_pair_count": minimum_segment_pair_count,
            "constant_model_residual_sum_squares_mm2": total_sse,
            "linear_trend_slope_mm_per_sequence_step": slope,
            "linear_trend_residual_sum_squares_mm2": linear_sse,
            "piecewise_constant_step_residual_sum_squares_mm2": best_step_sse,
            "step_model_sse_reduction_vs_constant_mm2": step_sse_reduction,
            "step_model_sse_reduction_fraction_vs_constant": step_sse_reduction_fraction,
            "step_model_vs_linear_model_sse_difference_mm2": best_step_sse - linear_sse,
            "lower_residual_sse_model_description": (
                "PIECEWISE_CONSTANT_STEP_MODEL"
                if best_step_sse < linear_sse
                else "LINEAR_TREND_MODEL"
                if linear_sse < best_step_sse
                else "EQUAL_RESIDUAL_SSE"
            ),
            "candidate_breakpoint": {
                "pair_count_before_break": best_split,
                "pair_count_after_break": sample_count - best_split,
                "last_pair_before_break_id": pair_order[best_split - 1],
                "last_pair_before_break_sequence": int(acquisition_sequences[best_split - 1]),
                "first_pair_after_break_id": first_post_pair_id,
                "first_pair_after_break_sequence": int(acquisition_sequences[best_split]),
                "pre_break_mean_mm": best_pre_mean,
                "post_break_mean_mm": best_post_mean,
                "post_minus_pre_level_shift_mm": best_post_mean - best_pre_mean,
                "cusum_level_shift_statistic_mm": float(cusum_level_shift),
                "declared_events_at_boundary": boundary_events,
                "declared_event_at_boundary": bool(boundary_events),
                "event_alignment_interpretation": (
                    "DECLARED_EVENT_AT_CANDIDATE_BOUNDARY_REVIEW_REQUIRED"
                    if boundary_events
                    else "NO_DECLARED_EVENT_AT_CANDIDATE_BOUNDARY"
                ),
            },
            "interpretation": "DESCRIPTIVE_ONLY_NO_SIGNIFICANCE_TEST_NO_AUTOMATIC_SEGMENTATION",
        })

    available_breaks = [
        item for item in coordinate_diagnostics
        if item.get("candidate_breakpoint") is not None
    ]
    return {
        "status": "CHANGE_POINT_SCREEN_AVAILABLE_REVIEW_REQUIRED",
        "available": True,
        "method": "MAXIMUM_SINGLE_BREAK_PIECEWISE_CONSTANT_MEAN_SSE_REDUCTION",
        "paired_round_count": sample_count,
        "minimum_segment_pair_count": minimum_segment_pair_count,
        "admissible_breakpoint_count": sample_count - 2 * minimum_segment_pair_count + 1,
        "coordinate_count": dimension,
        "coordinate_with_nonzero_variation_count": len(available_breaks),
        "coordinate_with_step_model_lower_sse_than_linear_count": sum(
            item.get("lower_residual_sse_model_description") == "PIECEWISE_CONSTANT_STEP_MODEL"
            for item in available_breaks
        ),
        "coordinate_with_declared_event_at_candidate_boundary_count": sum(
            item.get("candidate_breakpoint", {}).get("declared_event_at_boundary", False)
            for item in available_breaks
        ),
        "coordinate_diagnostics": coordinate_diagnostics,
        "interpretation": (
            "DESCRIPTIVE_ONLY_NO_SIGNIFICANCE_TEST_NO_AUTOMATIC_SEGMENTATION; "
            "CANDIDATE_BREAKS_ARE_NOT_PROOF_OF_PHYSICAL_CAUSALITY"
        ),
    }


def _sequential_dependence_diagnostics(
    joint_observations: np.ndarray,
    acquisition_sequences: np.ndarray,
    pair_order: list[str],
    parameter_order: list[str],
    minimum_pair_count: int = 6,
    minimum_adjacent_link_count: int = 5,
) -> dict[str, Any]:
    """Describe coordinate-wise lag-one dependence across truly adjacent cycles.

    Only pairs whose explicit acquisition sequence differs by exactly one form
    a lag-one link. Missing sequence numbers are reported, never bridged. Raw
    correlations and correlations after a linear sequence detrend are both
    descriptive; neither can establish or certify independence.
    """
    sample_count, dimension = joint_observations.shape
    order = np.argsort(acquisition_sequences, kind="stable")
    sequences = np.asarray(acquisition_sequences[order], dtype=np.int64)
    ordered_pair_ids = [pair_order[int(index)] for index in order]
    ordered_observations = joint_observations[order, :]
    sequence_steps = np.diff(sequences)
    adjacent_source_indices = np.flatnonzero(sequence_steps == 1)
    gap_source_indices = np.flatnonzero(sequence_steps > 1)
    sequence_gaps = [
        {
            "previous_pair_id": ordered_pair_ids[int(index)],
            "next_pair_id": ordered_pair_ids[int(index) + 1],
            "previous_acquisition_sequence": int(sequences[int(index)]),
            "next_acquisition_sequence": int(sequences[int(index) + 1]),
            "missing_intermediate_sequence_count": int(sequence_steps[int(index)] - 1),
        }
        for index in gap_source_indices
    ]
    adjacent_links = [
        {
            "previous_pair_id": ordered_pair_ids[int(index)],
            "next_pair_id": ordered_pair_ids[int(index) + 1],
            "previous_acquisition_sequence": int(sequences[int(index)]),
            "next_acquisition_sequence": int(sequences[int(index) + 1]),
        }
        for index in adjacent_source_indices
    ]

    base = {
        "method": "COORDINATE_WISE_LAG_ONE_PEARSON_CORRELATION_WITH_OPTIONAL_LINEAR_SEQUENCE_DETREND",
        "paired_round_count": sample_count,
        "minimum_pair_count": minimum_pair_count,
        "minimum_adjacent_link_count": minimum_adjacent_link_count,
        "adjacent_pair_link_count": int(len(adjacent_source_indices)),
        "nonadjacent_sequence_gap_link_count": int(len(gap_source_indices)),
        "missing_intermediate_sequence_count": int(sum(item["missing_intermediate_sequence_count"] for item in sequence_gaps)),
        "acquisition_sequence_start": int(sequences[0]) if sample_count else None,
        "acquisition_sequence_end": int(sequences[-1]) if sample_count else None,
        "adjacent_pair_links": adjacent_links,
        "sequence_gaps": sequence_gaps,
        "coordinate_count": dimension,
    }

    if sample_count < minimum_pair_count:
        return {
            **base,
            "status": "NOT_COMPUTABLE_REQUIRES_SIX_COMPLETE_PAIRS",
            "available": False,
            "coordinate_diagnostics": [],
            "cross_frame_coordinate_diagnostics": [],
            "raw_lag_1_correlation_summary": None,
            "detrended_lag_1_correlation_summary": None,
            "independence_conclusion": "NOT_ASSESSED",
            "interpretation": "DESCRIPTIVE_ONLY_NO_INDEPENDENCE_CERTIFICATION_NO_SIGNIFICANCE_TEST",
        }
    if len(adjacent_source_indices) < minimum_adjacent_link_count:
        return {
            **base,
            "status": "NOT_COMPUTABLE_REQUIRES_FIVE_ADJACENT_SEQUENCE_LINKS",
            "available": False,
            "coordinate_diagnostics": [],
            "cross_frame_coordinate_diagnostics": [],
            "raw_lag_1_correlation_summary": None,
            "detrended_lag_1_correlation_summary": None,
            "independence_conclusion": "NOT_ASSESSED",
            "interpretation": "SEQUENCE_GAPS_LIMIT_ADJACENT_LINKS; DESCRIPTIVE_ONLY_NO_INDEPENDENCE_CERTIFICATION",
        }

    centered_sequence = sequences.astype(float) - float(np.mean(sequences))
    sequence_ss = float(np.dot(centered_sequence, centered_sequence))
    coordinate_diagnostics: list[dict[str, Any]] = []
    raw_correlations: list[float] = []
    detrended_correlations: list[float] = []
    detrended_residuals_by_parameter: dict[str, np.ndarray] = {}
    values_by_parameter: dict[str, np.ndarray] = {}

    def pearson(
        left: np.ndarray,
        right: np.ndarray,
        reference_scale: float | None = None,
    ) -> float | None:
        if left.size < 2 or right.size != left.size:
            return None
        left_centered = left - float(np.mean(left))
        right_centered = right - float(np.mean(right))
        left_ss = float(np.dot(left_centered, left_centered))
        right_ss = float(np.dot(right_centered, right_centered))
        scale = reference_scale if reference_scale is not None else max(
            1.0, float(np.linalg.norm(left)), float(np.linalg.norm(right))
        )
        variation_tolerance = 100.0 * np.finfo(float).eps * scale
        if math.sqrt(left_ss) <= variation_tolerance or math.sqrt(right_ss) <= variation_tolerance:
            return None
        denominator = math.sqrt(left_ss * right_ss)
        value = float(np.dot(left_centered, right_centered) / denominator)
        return max(-1.0, min(1.0, value))

    for column_index, parameter_name in enumerate(parameter_order):
        values = ordered_observations[:, column_index]
        values_by_parameter[parameter_name] = values
        previous_values = values[adjacent_source_indices]
        next_values = values[adjacent_source_indices + 1]
        raw_correlation = pearson(previous_values, next_values)

        overall_mean = float(np.mean(values))
        slope = (
            float(np.dot(centered_sequence, values - overall_mean) / sequence_ss)
            if sequence_ss > 0.0 else 0.0
        )
        residuals = values - (overall_mean + slope * centered_sequence)
        detrended_residuals_by_parameter[parameter_name] = residuals
        residual_sse = float(np.dot(residuals, residuals))
        detrended_correlation = pearson(
            residuals[adjacent_source_indices],
            residuals[adjacent_source_indices + 1],
            reference_scale=max(1.0, float(np.linalg.norm(values))),
        )

        if raw_correlation is None:
            status = "NOT_COMPUTABLE_NO_RAW_ADJACENT_LINK_VARIATION"
        elif detrended_correlation is None:
            status = "RAW_CORRELATION_AVAILABLE_TREND_RESIDUAL_VARIATION_INSUFFICIENT"
        else:
            status = "LAG_ONE_CORRELATIONS_AVAILABLE_REVIEW_REQUIRED"
        if raw_correlation is not None:
            raw_correlations.append(raw_correlation)
        if detrended_correlation is not None:
            detrended_correlations.append(detrended_correlation)
        coordinate_diagnostics.append({
            "parameter": parameter_name,
            "status": status,
            "adjacent_pair_link_count": int(len(adjacent_source_indices)),
            "lag_1_raw_pearson_correlation": raw_correlation,
            "linear_trend_slope_mm_per_sequence_step": slope,
            "linear_trend_residual_sum_squares_mm2": residual_sse,
            "lag_1_after_linear_detrending_pearson_correlation": detrended_correlation,
            "interpretation": "DESCRIPTIVE_ONLY_NOT_AN_INDEPENDENCE_TEST",
        })

    # Same-target/same-axis cross-frame lagged correlations catch temporal
    # coupling that coordinate-wise autocorrelations alone cannot reveal.
    # Both directions are reported because local(k)->portal(k+1) need not equal
    # portal(k)->local(k+1). No high-dimensional matrix is estimated.
    cross_frame_coordinate_diagnostics: list[dict[str, Any]] = []
    for local_name in parameter_order:
        if not local_name.startswith("local:"):
            continue
        parts = local_name.split(":")
        if len(parts) != 3:
            continue
        _, target_id, axis = parts
        portal_name = f"portal_global:{target_id}:{axis}"
        if portal_name not in values_by_parameter:
            continue
        local_values = values_by_parameter[local_name]
        portal_values = values_by_parameter[portal_name]
        local_residuals = detrended_residuals_by_parameter[local_name]
        portal_residuals = detrended_residuals_by_parameter[portal_name]
        local_to_portal = pearson(
            local_values[adjacent_source_indices],
            portal_values[adjacent_source_indices + 1],
        )
        portal_to_local = pearson(
            portal_values[adjacent_source_indices],
            local_values[adjacent_source_indices + 1],
        )
        local_to_portal_detrended = pearson(
            local_residuals[adjacent_source_indices],
            portal_residuals[adjacent_source_indices + 1],
            reference_scale=max(1.0, float(np.linalg.norm(np.concatenate((local_values, portal_values))))),
        )
        portal_to_local_detrended = pearson(
            portal_residuals[adjacent_source_indices],
            local_residuals[adjacent_source_indices + 1],
            reference_scale=max(1.0, float(np.linalg.norm(np.concatenate((local_values, portal_values))))),
        )
        cross_frame_coordinate_diagnostics.append({
            "target_parameter_id": target_id,
            "axis": axis,
            "adjacent_pair_link_count": int(len(adjacent_source_indices)),
            "local_previous_to_portal_next_raw_pearson_correlation": local_to_portal,
            "portal_previous_to_local_next_raw_pearson_correlation": portal_to_local,
            "local_previous_to_portal_next_detrended_pearson_correlation": local_to_portal_detrended,
            "portal_previous_to_local_next_detrended_pearson_correlation": portal_to_local_detrended,
            "interpretation": "DESCRIPTIVE_ONLY_CROSS_FRAME_LAGGED_ASSOCIATION_NOT_INDEPENDENCE_TEST",
        })

    def correlation_summary(values: list[float]) -> dict[str, float | int] | None:
        if not values:
            return None
        return {
            "coordinate_count": len(values),
            "minimum": float(min(values)),
            "median": float(np.median(values)),
            "maximum": float(max(values)),
        }

    return {
        **base,
        "status": "SEQUENTIAL_DEPENDENCE_DIAGNOSTICS_AVAILABLE_REVIEW_REQUIRED",
        "available": True,
        "raw_lag_1_correlation_summary": correlation_summary(raw_correlations),
        "detrended_lag_1_correlation_summary": correlation_summary(detrended_correlations),
        "coordinate_with_raw_correlation_count": len(raw_correlations),
        "coordinate_with_detrended_correlation_count": len(detrended_correlations),
        "coordinate_diagnostics": coordinate_diagnostics,
        "cross_frame_coordinate_diagnostics": cross_frame_coordinate_diagnostics,
        "cross_frame_lagged_pair_count": len(cross_frame_coordinate_diagnostics),
        "independence_conclusion": "NOT_ASSESSED",
        "interpretation": (
            "DESCRIPTIVE_ONLY_NO_INDEPENDENCE_CERTIFICATION_NO_SIGNIFICANCE_TEST; "
            "LINEAR_DETRENDING_DOES_NOT_EXCLUDE_NONLINEAR_OR_HIGHER_ORDER_DEPENDENCE; "
            "NEAR_ZERO_CORRELATION_DOES_NOT_PROVE_INDEPENDENCE"
        ),
    }


def _bootstrap_cross_frame_covariance(
    joint_observations: np.ndarray,
    local_dimension: int,
    config: Any,
    independence_evidence_reference: str,
    local_parameter_order: list[str],
    portal_parameter_order: list[str],
) -> dict[str, Any]:
    """Return opt-in paired-row percentile intervals for the cross-frame block.

    The resampling unit is one complete local/portal paired cycle. This routine
    deliberately requires an explicit exchangeability review: independence
    alone does not establish identically distributed or exchangeable cycles.
    """
    if config is None:
        return {
            "status": "NOT_REQUESTED",
            "available": False,
            "method": "NONPARAMETRIC_IID_COMPLETE_PAIR_ROW_RESAMPLING_PERCENTILE_INTERVAL",
            "confidence_intervals": None,
        }
    if not isinstance(config, dict):
        return {
            "status": "BLOCKED_INVALID_BOOTSTRAP_CONFIGURATION",
            "available": False,
            "issues": ["BOOTSTRAP_CONFIGURATION_MUST_BE_AN_OBJECT"],
            "confidence_intervals": None,
        }
    enabled = config.get("enabled")
    if not isinstance(enabled, bool):
        return {
            "status": "BLOCKED_INVALID_BOOTSTRAP_CONFIGURATION",
            "available": False,
            "issues": ["BOOTSTRAP_ENABLED_MUST_BE_BOOLEAN"],
            "confidence_intervals": None,
        }
    if not enabled:
        return {
            "status": "DISABLED_BY_CONFIGURATION",
            "available": False,
            "method": "NONPARAMETRIC_IID_COMPLETE_PAIR_ROW_RESAMPLING_PERCENTILE_INTERVAL",
            "confidence_intervals": None,
        }

    issues: list[str] = []
    replicates = config.get("replicate_count")
    if isinstance(replicates, bool) or not isinstance(replicates, int) or not 200 <= replicates <= 10000:
        issues.append("BOOTSTRAP_REPLICATE_COUNT_MUST_BE_INTEGER_200_TO_10000")
    seed = config.get("random_seed")
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**32 - 1:
        issues.append("BOOTSTRAP_RANDOM_SEED_MUST_BE_UINT32")
    confidence_level = config.get("confidence_level")
    if (
        isinstance(confidence_level, bool)
        or not isinstance(confidence_level, (int, float))
        or not math.isfinite(float(confidence_level))
        or not 0.5 < float(confidence_level) < 1.0
    ):
        issues.append("BOOTSTRAP_CONFIDENCE_LEVEL_MUST_BE_BETWEEN_0_5_AND_1_EXCLUSIVE")
    if config.get("resampling_unit") != "COMPLETE_PAIRED_ROUND":
        issues.append("BOOTSTRAP_RESAMPLING_UNIT_MUST_BE_COMPLETE_PAIRED_ROUND")
    if config.get("exchangeability_review_approved") is not True:
        issues.append("BOOTSTRAP_EXCHANGEABILITY_REVIEW_NOT_APPROVED")
    if not _nonempty_string(config.get("exchangeability_approval_evidence_reference")):
        issues.append("BOOTSTRAP_EXCHANGEABILITY_APPROVAL_EVIDENCE_REFERENCE_REQUIRED")
    if not _nonempty_string(independence_evidence_reference):
        issues.append("PAIRED_ROUND_INDEPENDENCE_EVIDENCE_REFERENCE_REQUIRED")
    if issues:
        return {
            "status": "BLOCKED_INVALID_BOOTSTRAP_CONFIGURATION",
            "available": False,
            "issues": issues,
            "confidence_intervals": None,
        }

    sample_count, dimension = joint_observations.shape
    if sample_count < 5:
        return {
            "status": "NOT_COMPUTABLE_REQUIRES_AT_LEAST_FIVE_COMPLETE_PAIRS",
            "available": False,
            "minimum_pair_count": 5,
            "paired_round_count": sample_count,
            "requested_replicate_count": replicates,
            "requested_random_seed": seed,
            "requested_confidence_level": float(confidence_level),
            "resampling_unit": "COMPLETE_PAIRED_ROUND",
            "exchangeability_approval_evidence_reference": config["exchangeability_approval_evidence_reference"].strip(),
            "minimum_pair_count_is_analysis_guardrail_not_acceptance_criterion": True,
            "confidence_intervals": None,
        }

    portal_dimension = dimension - local_dimension
    bootstrap_value_count = replicates * local_dimension * portal_dimension
    if bootstrap_value_count > 20_000_000:
        return {
            "status": "BLOCKED_BOOTSTRAP_RESOURCE_LIMIT",
            "available": False,
            "bootstrap_matrix_value_count": bootstrap_value_count,
            "maximum_bootstrap_matrix_value_count": 20_000_000,
            "confidence_intervals": None,
        }
    rank_work_units = replicates * min(sample_count, dimension) ** 2 * max(sample_count, dimension)
    if rank_work_units > 250_000_000:
        return {
            "status": "BLOCKED_BOOTSTRAP_RANK_DIAGNOSTIC_RESOURCE_LIMIT",
            "available": False,
            "rank_diagnostic_work_unit_estimate": rank_work_units,
            "maximum_rank_diagnostic_work_unit_estimate": 250_000_000,
            "confidence_intervals": None,
        }

    rng = np.random.default_rng(seed)
    cross_covariance_samples = np.empty((replicates, local_dimension, portal_dimension), dtype=float)
    distinct_pair_counts = np.empty(replicates, dtype=int)
    joint_rank_values = np.empty(replicates, dtype=int)
    zero_cross_covariance_replicate_count = 0
    for replicate_index in range(replicates):
        sampled_indices = rng.integers(0, sample_count, size=sample_count)
        sampled = joint_observations[sampled_indices]
        centered = sampled - sampled.mean(axis=0)
        cross_covariance = (
            centered[:, :local_dimension].T @ centered[:, local_dimension:] / (sample_count - 1)
        )
        if not np.isfinite(cross_covariance).all():
            return {
                "status": "INVALID_NUMERICAL_RESULT",
                "available": False,
                "issues": [f"NONFINITE_BOOTSTRAP_CROSS_COVARIANCE:{replicate_index}"],
                "confidence_intervals": None,
            }
        cross_covariance_samples[replicate_index] = cross_covariance
        distinct_pair_counts[replicate_index] = len(np.unique(sampled_indices))
        joint_rank_values[replicate_index] = int(np.linalg.matrix_rank(centered))
        if not np.any(cross_covariance):
            zero_cross_covariance_replicate_count += 1

    alpha = 1.0 - float(confidence_level)
    lower = np.quantile(cross_covariance_samples, alpha / 2.0, axis=0, method="linear")
    upper = np.quantile(cross_covariance_samples, 1.0 - alpha / 2.0, axis=0, method="linear")
    interval_width = upper - lower
    original_centered_rank = int(np.linalg.matrix_rank(joint_observations - joint_observations.mean(axis=0)))
    degenerate_resample_count = int(np.count_nonzero(distinct_pair_counts < 2))
    rank_reduced_replicate_count = int(np.count_nonzero(joint_rank_values < original_centered_rank))
    return {
        "status": "PAIRED_ROW_BOOTSTRAP_PERCENTILE_INTERVALS_AVAILABLE_REVIEW_REQUIRED",
        "available": True,
        "method": "NONPARAMETRIC_IID_COMPLETE_PAIR_ROW_RESAMPLING_PERCENTILE_INTERVAL",
        "resampling_unit": "COMPLETE_PAIRED_ROUND",
        "paired_round_count": sample_count,
        "replicate_count": replicates,
        "random_seed": seed,
        "confidence_level": float(confidence_level),
        "percentile_method": "LINEAR",
        "interval_scope": "ENTRYWISE_NOT_SIMULTANEOUS",
        "exchangeability_review_approved": True,
        "exchangeability_approval_evidence_reference": config["exchangeability_approval_evidence_reference"].strip(),
        "paired_round_independence_evidence_reference": independence_evidence_reference.strip(),
        "distinct_pair_count_in_resamples_minimum": int(np.min(distinct_pair_counts)),
        "distinct_pair_count_in_resamples_median": float(np.median(distinct_pair_counts)),
        "single_unique_pair_resample_count": degenerate_resample_count,
        "single_unique_pair_resample_fraction": float(degenerate_resample_count / replicates),
        "bootstrap_resample_diversity_status": (
            "SINGLE_UNIQUE_PAIR_RESAMPLES_PRESENT_REVIEW_REQUIRED"
            if degenerate_resample_count
            else "NO_SINGLE_UNIQUE_PAIR_RESAMPLES_OBSERVED_REVIEW_REQUIRED"
        ),
        "full_sample_centered_observation_matrix_rank": original_centered_rank,
        "bootstrap_centered_observation_matrix_rank_minimum": int(np.min(joint_rank_values)),
        "bootstrap_centered_observation_matrix_rank_median": float(np.median(joint_rank_values)),
        "bootstrap_centered_observation_matrix_rank_maximum": int(np.max(joint_rank_values)),
        "bootstrap_replicate_count_with_rank_below_full_sample": rank_reduced_replicate_count,
        "bootstrap_replicate_fraction_with_rank_below_full_sample": float(rank_reduced_replicate_count / replicates),
        "bootstrap_rank_stability_status": (
            "RANK_REDUCTION_IN_BOOTSTRAP_REPLICATES_REVIEW_REQUIRED"
            if rank_reduced_replicate_count
            else "NO_RANK_REDUCTION_OBSERVED_IN_BOOTSTRAP_REPLICATES_REVIEW_REQUIRED"
        ),
        "zero_rank_bootstrap_replicate_count": int(np.count_nonzero(joint_rank_values == 0)),
        "zero_cross_covariance_replicate_count": zero_cross_covariance_replicate_count,
        "local_parameter_order": local_parameter_order,
        "portal_global_parameter_order": portal_parameter_order,
        "point_estimate_mm2": (
            (joint_observations[:, :local_dimension] - joint_observations[:, :local_dimension].mean(axis=0)).T
            @ (joint_observations[:, local_dimension:] - joint_observations[:, local_dimension:].mean(axis=0))
            / (sample_count - 1)
        ).tolist(),
        "lower_percentile_bound_mm2": lower.tolist(),
        "upper_percentile_bound_mm2": upper.tolist(),
        "interval_width_mm2": interval_width.tolist(),
        "zero_width_interval_entry_count": int(np.count_nonzero(interval_width == 0.0)),
        "maximum_interval_width_mm2": float(np.max(interval_width)),
        "interval_contains_zero_entrywise": ((lower <= 0.0) & (upper >= 0.0)).tolist(),
        "interpretation": (
            "DESCRIPTIVE_VALIDATION_ONLY_IID_EXCHANGEABILITY_ASSUMPTION_REQUIRED; "
            "ENTRYWISE_INTERVALS_ARE_NOT_SIMULTANEOUS_AND_DO_NOT_ESTABLISH_PHYSICAL_COVERAGE"
        ),
    }


def estimate_paired_cross_frame_repeatability(data: dict[str, Any]) -> dict[str, Any]:
    """Estimate a joint sample covariance from matching local/global pair IDs.

    Every pair contributes one complete XYZ vector from each frame. Matching is
    performed only by explicit ``pair_id``; list order and timestamps are never
    used to infer a pairing. All covariance terms use the same paired sample set
    and Bessel correction (n - 1).
    """
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return {"status": "INVALID_INPUT", "issues": ["UNSUPPORTED_SCHEMA"], "missing": [], "candidate": None}

    missing: list[str] = []
    issues: list[str] = []
    campaign_id = data.get("campaign_id")
    if not _nonempty_string(campaign_id):
        missing.append("campaign_id")
    pairing = data.get("pairing")
    if not isinstance(pairing, dict):
        missing.append("pairing")
        pairing = {}
    pairing_method = pairing.get("pairing_method")
    if not isinstance(pairing_method, str) or pairing_method not in PAIRING_METHODS:
        issues.append("INVALID_PAIRING_METHOD")
    for field in (
        "approved_protocol_reference",
        "protocol_approval_evidence_reference",
        "protocol_approved_by",
    ):
        if not _nonempty_string(pairing.get(field)):
            missing.append(f"pairing.{field}")
    timestamp_fields = (
        "protocol_approved_at",
        "first_paired_acquisition_started_at",
    )
    parsed_timestamps: dict[str, datetime] = {}
    timestamp_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
    for field in timestamp_fields:
        value = pairing.get(field)
        if not _nonempty_string(value):
            missing.append(f"pairing.{field}")
            continue
        normalized = value.strip()
        if not timestamp_pattern.fullmatch(normalized):
            issues.append(f"INVALID_OFFSET_AWARE_TIMESTAMP:pairing.{field}")
            continue
        try:
            parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
        except ValueError:
            issues.append(f"INVALID_OFFSET_AWARE_TIMESTAMP:pairing.{field}")
            continue
        if parsed.utcoffset() is None:
            issues.append(f"INVALID_OFFSET_AWARE_TIMESTAMP:pairing.{field}")
            continue
        parsed_timestamps[field] = parsed
    if all(field in parsed_timestamps for field in timestamp_fields):
        if parsed_timestamps["first_paired_acquisition_started_at"] <= parsed_timestamps["protocol_approved_at"]:
            issues.append("PROTOCOL_APPROVAL_MUST_PRECEDE_FIRST_ACQUISITION")
    if not _nonempty_string(pairing.get("pairing_evidence_reference")):
        missing.append("pairing.pairing_evidence_reference")
    if not _nonempty_string(pairing.get("paired_round_independence_evidence_reference")):
        missing.append("pairing.paired_round_independence_evidence_reference")

    local = _read_campaign(data.get("local_campaign"), "local_campaign", LOCAL_FRAME, missing, issues)
    portal = _read_campaign(data.get("portal_global_campaign"), "portal_global_campaign", PORTAL_FRAME, missing, issues)
    if local and portal and local["campaign_id"] and portal["campaign_id"] and local["campaign_id"] == portal["campaign_id"]:
        issues.append("LOCAL_AND_PORTAL_CAMPAIGN_IDS_MUST_BE_DISTINCT")
    if local and portal and set(local["target_ids"]) != set(portal["target_ids"]):
        issues.append("LOCAL_PORTAL_TARGET_ID_SET_MISMATCH")
    if local is None or portal is None:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": sorted(set(issues)), "missing": sorted(set(missing)), "candidate": None}

    local_pair_ids = set(local["pair_rows"])
    portal_pair_ids = set(portal["pair_rows"])
    if local_pair_ids != portal_pair_ids:
        missing.append("matching_complete_pair_id_set_between_local_and_portal_campaigns")
    if len(local_pair_ids) < 2 or len(portal_pair_ids) < 2:
        missing.append("at_least_two_complete_paired_reacquisitions")
    for pair_id in sorted(local_pair_ids & portal_pair_ids):
        if local["pair_sequences"].get(pair_id) != portal["pair_sequences"].get(pair_id):
            issues.append(f"PAIRED_ACQUISITION_SEQUENCE_MISMATCH:{pair_id}")
    if missing or issues:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": sorted(set(issues)), "missing": sorted(set(missing)), "candidate": None}

    # Acquisition sequence is explicit and must agree for each matched pair in
    # both frames. Never infer temporal order from JSON list position.
    pair_order = sorted(local_pair_ids, key=lambda pair_id: local["pair_sequences"][pair_id])
    local_matrix = np.asarray([local["pair_rows"][pair_id] for pair_id in pair_order], dtype=float)
    portal_matrix = np.asarray([portal["pair_rows"][pair_id] for pair_id in pair_order], dtype=float)
    joint_observations = np.concatenate((local_matrix, portal_matrix), axis=1)
    if not np.isfinite(joint_observations).all():
        return {"status": "INVALID_NUMERICAL_RESULT", "issues": ["NONFINITE_PAIRED_OBSERVATION_MATRIX"], "missing": [], "candidate": None}

    sample_count, dimension = joint_observations.shape
    local_dimension = local_matrix.shape[1]
    mean = joint_observations.mean(axis=0)
    covariance = np.atleast_2d(np.cov(joint_observations, rowvar=False, ddof=1))
    if covariance.shape != (dimension, dimension) or not np.isfinite(covariance).all():
        return {"status": "INVALID_NUMERICAL_RESULT", "issues": ["NONFINITE_OR_MISSHAPED_JOINT_COVARIANCE"], "missing": [], "candidate": None}
    covariance = (covariance + covariance.T) / 2.0
    eigenvalues = np.linalg.eigvalsh(covariance)
    eigenvalue_tolerance = 1e-10 * max(1.0, float(np.max(np.abs(eigenvalues))))
    if float(eigenvalues.min()) < -eigenvalue_tolerance:
        return {"status": "INVALID_NUMERICAL_RESULT", "issues": ["JOINT_COVARIANCE_NOT_POSITIVE_SEMIDEFINITE"], "missing": [], "candidate": None}

    variances = np.diag(covariance)
    zero_variance_indices = np.flatnonzero(variances <= 0.0).tolist()
    standard_deviations = np.sqrt(np.maximum(variances, 0.0))
    denominator = np.outer(standard_deviations, standard_deviations)
    correlation = np.divide(covariance, denominator, out=np.full_like(covariance, np.nan), where=denominator > 0)
    cross_covariance = covariance[:local_dimension, local_dimension:]
    cross_correlation = correlation[:local_dimension, local_dimension:]
    rank = int(np.linalg.matrix_rank(covariance))
    maximum_eigenvalue = float(np.max(eigenvalues))
    minimum_eigenvalue = float(np.min(eigenvalues))
    covariance_condition_number = (
        maximum_eigenvalue / minimum_eigenvalue
        if rank == dimension and minimum_eigenvalue > 0.0
        else None
    )
    rank_review_status = (
        "RANK_DEFICIENT_REQUIRES_METROLOGIST_REVIEW"
        if rank < dimension
        else "FULL_RANK_REQUIRES_METROLOGIST_REVIEW"
    )

    # Descriptive trend diagnostics help a reviewer assess stationarity. They do
    # not remove observations or apply an arbitrary pass/fail threshold.
    sequence_values = np.asarray([local["pair_sequences"][pair_id] for pair_id in pair_order], dtype=float)
    trend_diagnostics: list[dict[str, Any]] = []
    sequence_span = float(sequence_values[-1] - sequence_values[0])
    for parameter_index in range(dimension):
        observations = joint_observations[:, parameter_index]
        centered_sequence = sequence_values - sequence_values.mean()
        centered_observations = observations - observations.mean()
        sequence_sum_squares = float(np.dot(centered_sequence, centered_sequence))
        slope = float(np.dot(centered_sequence, centered_observations) / sequence_sum_squares)
        intercept = float(observations.mean() - slope * sequence_values.mean())
        fitted = intercept + slope * sequence_values
        total_sum_squares = float(np.sum((observations - observations.mean()) ** 2))
        residual_sum_squares = float(np.sum((observations - fitted) ** 2))
        r_squared = None if total_sum_squares <= 0.0 else 1.0 - residual_sum_squares / total_sum_squares
        trend_diagnostics.append({
            "parameter": (
                [f"local:{target}:{axis}" for target in local["target_ids"] for axis in "XYZ"]
                + [f"portal_global:{target}:{axis}" for target in portal["target_ids"] for axis in "XYZ"]
            )[parameter_index],
            "observation_count": sample_count,
            "acquisition_sequence_start": int(sequence_values[0]),
            "acquisition_sequence_end": int(sequence_values[-1]),
            "observed_range_mm": float(np.max(observations) - np.min(observations)),
            "first_to_last_delta_mm": float(observations[-1] - observations[0]),
            "linear_slope_mm_per_sequence_step": float(slope),
            "fitted_total_drift_mm": float(slope * sequence_span),
            "linear_fit_r_squared": None if r_squared is None else float(r_squared),
            "fit_residual_standard_deviation_mm": float(np.sqrt(residual_sum_squares / max(sample_count - 2, 1))),
        })

    # Leave-one-pair-out sensitivity is descriptive influence analysis. It
    # identifies estimates that depend heavily on one complete reacquisition;
    # it does not label, delete, or automatically reject any observation.
    loo_pair_diagnostics: list[dict[str, Any]] = []
    if sample_count < 3:
        loo_sensitivity = {
            "status": "NOT_COMPUTABLE_LEAVE_ONE_OUT_REQUIRES_THREE_PAIRS",
            "available": False,
            "method": "RECOMPUTE_UNBIASED_SAMPLE_COVARIANCE_AFTER_OMITTING_ONE_COMPLETE_PAIR",
            "omission_count": 0,
            "pair_count_after_each_omission": sample_count - 1,
            "full_covariance_rank": rank,
            "minimum_leave_one_out_covariance_rank": None,
            "maximum_leave_one_out_covariance_rank": None,
            "rank_changed_omission_count": None,
            "maximum_joint_covariance_frobenius_change_mm2": None,
            "maximum_joint_covariance_relative_frobenius_change": None,
            "most_influential_pair_id_joint_covariance": None,
            "maximum_cross_frame_covariance_frobenius_change_mm2": None,
            "maximum_cross_frame_covariance_relative_frobenius_change": None,
            "most_influential_pair_id_cross_frame_covariance": None,
            "interpretation": "DESCRIPTIVE_ONLY_NO_OUTLIER_REJECTION",
            "pair_diagnostics": [],
        }
    else:
        joint_covariance_norm = float(np.linalg.norm(covariance, ord="fro"))
        cross_covariance_norm = float(np.linalg.norm(cross_covariance, ord="fro"))
        for omitted_index, pair_id in enumerate(pair_order):
            reduced_observations = np.delete(joint_observations, omitted_index, axis=0)
            reduced_mean = reduced_observations.mean(axis=0)
            reduced_covariance = np.atleast_2d(np.cov(reduced_observations, rowvar=False, ddof=1))
            if reduced_covariance.shape != (dimension, dimension) or not np.isfinite(reduced_covariance).all():
                return {
                    "status": "INVALID_NUMERICAL_RESULT",
                    "issues": [f"INVALID_LEAVE_ONE_PAIR_OUT_COVARIANCE:{pair_id}"],
                    "missing": [],
                    "candidate": None,
                }
            reduced_covariance = (reduced_covariance + reduced_covariance.T) / 2.0
            joint_delta = reduced_covariance - covariance
            joint_delta_norm = float(np.linalg.norm(joint_delta, ord="fro"))
            joint_relative_change = (
                joint_delta_norm / joint_covariance_norm
                if joint_covariance_norm > 0.0
                else None
            )
            reduced_cross_covariance = reduced_covariance[:local_dimension, local_dimension:]
            cross_delta = reduced_cross_covariance - cross_covariance
            cross_delta_norm = float(np.linalg.norm(cross_delta, ord="fro"))
            cross_relative_change = (
                cross_delta_norm / cross_covariance_norm
                if cross_covariance_norm > 0.0
                else None
            )
            loo_pair_diagnostics.append({
                "omitted_pair_id": pair_id,
                "omitted_acquisition_sequence": local["pair_sequences"][pair_id],
                "omitted_local_round_id": local["pair_round_ids"][pair_id],
                "omitted_portal_global_round_id": portal["pair_round_ids"][pair_id],
                "remaining_pair_count": sample_count - 1,
                "joint_covariance_rank": int(np.linalg.matrix_rank(reduced_covariance)),
                "joint_covariance_rank_upper_bound": min(sample_count - 2, dimension),
                "joint_covariance_frobenius_change_mm2": joint_delta_norm,
                "joint_covariance_relative_frobenius_change": joint_relative_change,
                "joint_covariance_maximum_absolute_entry_change_mm2": float(np.max(np.abs(joint_delta))),
                "cross_frame_covariance_frobenius_change_mm2": cross_delta_norm,
                "cross_frame_covariance_relative_frobenius_change": cross_relative_change,
                "cross_frame_covariance_maximum_absolute_entry_change_mm2": float(np.max(np.abs(cross_delta))),
                "joint_mean_shift_norm_mm": float(np.linalg.norm(reduced_mean - mean)),
            })
        joint_influence = max(loo_pair_diagnostics, key=lambda item: item["joint_covariance_frobenius_change_mm2"])
        cross_influence = max(loo_pair_diagnostics, key=lambda item: item["cross_frame_covariance_frobenius_change_mm2"])
        loo_ranks = [item["joint_covariance_rank"] for item in loo_pair_diagnostics]
        joint_relative_changes = [
            item["joint_covariance_relative_frobenius_change"]
            for item in loo_pair_diagnostics
            if item["joint_covariance_relative_frobenius_change"] is not None
        ]
        cross_relative_changes = [
            item["cross_frame_covariance_relative_frobenius_change"]
            for item in loo_pair_diagnostics
            if item["cross_frame_covariance_relative_frobenius_change"] is not None
        ]
        loo_sensitivity = {
            "status": "LEAVE_ONE_OUT_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED",
            "available": True,
            "method": "RECOMPUTE_UNBIASED_SAMPLE_COVARIANCE_AFTER_OMITTING_ONE_COMPLETE_PAIR",
            "omission_count": sample_count,
            "pair_count_after_each_omission": sample_count - 1,
            "full_covariance_rank": rank,
            "minimum_leave_one_out_covariance_rank": min(loo_ranks),
            "maximum_leave_one_out_covariance_rank": max(loo_ranks),
            "rank_changed_omission_count": sum(value != rank for value in loo_ranks),
            "maximum_joint_covariance_frobenius_change_mm2": joint_influence["joint_covariance_frobenius_change_mm2"],
            "maximum_joint_covariance_relative_frobenius_change": max(joint_relative_changes) if joint_relative_changes else None,
            "most_influential_pair_id_joint_covariance": (
                joint_influence["omitted_pair_id"]
                if joint_influence["joint_covariance_frobenius_change_mm2"] > 0.0
                else None
            ),
            "maximum_cross_frame_covariance_frobenius_change_mm2": cross_influence["cross_frame_covariance_frobenius_change_mm2"],
            "maximum_cross_frame_covariance_relative_frobenius_change": max(cross_relative_changes) if cross_relative_changes else None,
            "most_influential_pair_id_cross_frame_covariance": (
                cross_influence["omitted_pair_id"]
                if cross_influence["cross_frame_covariance_frobenius_change_mm2"] > 0.0
                else None
            ),
            "interpretation": "DESCRIPTIVE_ONLY_NO_OUTLIER_REJECTION",
            "pair_diagnostics": loo_pair_diagnostics,
        }

    # Prefix sensitivity follows the declared acquisition sequence. Each
    # prefix covariance is compared with the final full-campaign covariance;
    # this is a descriptive accumulation path, not a convergence certificate.
    prefix_diagnostics: list[dict[str, Any]] = []
    if sample_count < 3:
        sample_count_sensitivity = {
            "status": "NOT_COMPUTABLE_SAMPLE_COUNT_SENSITIVITY_REQUIRES_THREE_PAIRS",
            "available": False,
            "method": "ACQUISITION_SEQUENCE_PREFIX_COVARIANCE_COMPARED_WITH_FULL_CAMPAIGN",
            "full_pair_count": sample_count,
            "full_covariance_rank": rank,
            "first_prefix_pair_count_matching_final_covariance_rank": None,
            "maximum_joint_covariance_relative_frobenius_change_vs_full": None,
            "maximum_cross_frame_covariance_relative_frobenius_change_vs_full": None,
            "prefix_diagnostics": [],
            "interpretation": "DESCRIPTIVE_ONLY_NOT_A_CONVERGENCE_CERTIFICATE",
        }
    else:
        first_prefix_matching_rank: int | None = None
        prefix_joint_relative_changes: list[float] = []
        prefix_cross_relative_changes: list[float] = []
        for prefix_count in range(2, sample_count + 1):
            prefix_observations = joint_observations[:prefix_count]
            prefix_covariance = np.atleast_2d(np.cov(prefix_observations, rowvar=False, ddof=1))
            if prefix_covariance.shape != (dimension, dimension) or not np.isfinite(prefix_covariance).all():
                return {
                    "status": "INVALID_NUMERICAL_RESULT",
                    "issues": [f"INVALID_PREFIX_SAMPLE_COUNT_COVARIANCE:{prefix_count}"],
                    "missing": [],
                    "candidate": None,
                }
            prefix_covariance = (prefix_covariance + prefix_covariance.T) / 2.0
            prefix_delta = prefix_covariance - covariance
            prefix_cross_covariance = prefix_covariance[:local_dimension, local_dimension:]
            prefix_cross_delta = prefix_cross_covariance - cross_covariance
            prefix_rank = int(np.linalg.matrix_rank(prefix_covariance))
            if first_prefix_matching_rank is None and prefix_rank == rank:
                first_prefix_matching_rank = prefix_count
            prefix_joint_delta_norm = float(np.linalg.norm(prefix_delta, ord="fro"))
            prefix_cross_delta_norm = float(np.linalg.norm(prefix_cross_delta, ord="fro"))
            prefix_joint_relative = prefix_joint_delta_norm / joint_covariance_norm if joint_covariance_norm > 0.0 else None
            prefix_cross_relative = prefix_cross_delta_norm / cross_covariance_norm if cross_covariance_norm > 0.0 else None
            if prefix_joint_relative is not None:
                prefix_joint_relative_changes.append(prefix_joint_relative)
            if prefix_cross_relative is not None:
                prefix_cross_relative_changes.append(prefix_cross_relative)
            prefix_diagnostics.append({
                "paired_round_count": prefix_count,
                "included_pair_ids": pair_order[:prefix_count],
                "acquisition_sequence_start": local["pair_sequences"][pair_order[0]],
                "acquisition_sequence_end": local["pair_sequences"][pair_order[prefix_count - 1]],
                "joint_covariance_rank": prefix_rank,
                "joint_covariance_rank_upper_bound": min(prefix_count - 1, dimension),
                "joint_covariance_frobenius_change_vs_full_mm2": prefix_joint_delta_norm,
                "joint_covariance_relative_frobenius_change_vs_full": prefix_joint_relative,
                "cross_frame_covariance_frobenius_change_vs_full_mm2": prefix_cross_delta_norm,
                "cross_frame_covariance_relative_frobenius_change_vs_full": prefix_cross_relative,
                "joint_mean_shift_norm_vs_full_mm": float(np.linalg.norm(prefix_observations.mean(axis=0) - mean)),
            })
        sample_count_sensitivity = {
            "status": "PREFIX_SAMPLE_COUNT_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED",
            "available": True,
            "method": "ACQUISITION_SEQUENCE_PREFIX_COVARIANCE_COMPARED_WITH_FULL_CAMPAIGN",
            "full_pair_count": sample_count,
            "full_covariance_rank": rank,
            "first_prefix_pair_count_matching_final_covariance_rank": first_prefix_matching_rank,
            "maximum_joint_covariance_relative_frobenius_change_vs_full": max(prefix_joint_relative_changes) if prefix_joint_relative_changes else None,
            "maximum_cross_frame_covariance_relative_frobenius_change_vs_full": max(prefix_cross_relative_changes) if prefix_cross_relative_changes else None,
            "prefix_diagnostics": prefix_diagnostics,
            "interpretation": "DESCRIPTIVE_ONLY_NOT_A_CONVERGENCE_CERTIFICATE",
        }

    local_order = [f"local:{target}:{axis}" for target in local["target_ids"] for axis in "XYZ"]
    portal_order = [f"portal_global:{target}:{axis}" for target in portal["target_ids"] for axis in "XYZ"]
    acquisition_context_sensitivity = _acquisition_context_diagnostics(
        joint_observations,
        local_dimension,
        local,
        portal,
        pair_order,
        local_order,
        portal_order,
    )
    change_point_sensitivity = _change_point_diagnostics(
        joint_observations,
        sequence_values,
        local,
        portal,
        pair_order,
        local_order + portal_order,
    )
    sequential_dependence_sensitivity = _sequential_dependence_diagnostics(
        joint_observations,
        sequence_values,
        pair_order,
        local_order + portal_order,
    )
    bootstrap_sensitivity = _bootstrap_cross_frame_covariance(
        joint_observations,
        local_dimension,
        data.get("bootstrap"),
        pairing.get("paired_round_independence_evidence_reference"),
        local_order,
        portal_order,
    )
    candidate = {
        "campaign_id": campaign_id.strip(),
        "candidate_use": "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION",
        "propagation_status": "NOT_ADDED_TO_REGISTRATION_UNCERTAINTY_SOURCE_MODEL",
        "pairing_method": pairing_method,
        "approved_protocol_reference": pairing["approved_protocol_reference"].strip(),
        "protocol_approval_evidence_reference": pairing["protocol_approval_evidence_reference"].strip(),
        "protocol_approved_by": pairing["protocol_approved_by"].strip(),
        "protocol_approved_at": pairing["protocol_approved_at"].strip(),
        "first_paired_acquisition_started_at": pairing["first_paired_acquisition_started_at"].strip(),
        "pairing_evidence_reference": pairing["pairing_evidence_reference"].strip(),
        "paired_round_independence_evidence_reference": pairing["paired_round_independence_evidence_reference"].strip(),
        "local_campaign_id": local["campaign_id"],
        "portal_global_campaign_id": portal["campaign_id"],
        "local_component_ids": local["component_ids"],
        "portal_global_component_ids": portal["component_ids"],
        "shared_component_ids": sorted(set(local["component_ids"]) & set(portal["component_ids"])),
        "local_component_scope_evidence_reference": local["component_scope_evidence_reference"],
        "portal_global_component_scope_evidence_reference": portal["component_scope_evidence_reference"],
        "local_coordinate_frame_definition_reference": local["coordinate_frame_definition_reference"],
        "portal_global_coordinate_frame_definition_reference": portal["coordinate_frame_definition_reference"],
        "pair_ids": pair_order,
        "paired_rounds": [
            {
                "pair_id": pair_id,
                "acquisition_sequence": local["pair_sequences"][pair_id],
                "local_round_id": local["pair_round_ids"][pair_id],
                "portal_global_round_id": portal["pair_round_ids"][pair_id],
            }
            for pair_id in pair_order
        ],
        "paired_round_count": sample_count,
        "stationarity_diagnostic_status": "TREND_DIAGNOSTICS_REVIEW_REQUIRED_NO_AUTOMATIC_DECISION",
        "stationarity_diagnostics_method": "ORDINARY_LEAST_SQUARES_VS_EXPLICIT_ACQUISITION_SEQUENCE",
        "stationarity_trend_diagnostics": trend_diagnostics,
        "leave_one_pair_out_sensitivity": loo_sensitivity,
        "sample_count_sensitivity": sample_count_sensitivity,
        "acquisition_context_sensitivity": acquisition_context_sensitivity,
        "change_point_sensitivity": change_point_sensitivity,
        "sequential_dependence_sensitivity": sequential_dependence_sensitivity,
        "bootstrap_cross_frame_covariance_uncertainty": bootstrap_sensitivity,
        "sample_covariance_degrees_of_freedom": sample_count - 1,
        "target_parameter_order": local_order + portal_order,
        "local_mean_vector_mm": mean[:local_dimension].tolist(),
        "portal_global_mean_vector_mm": mean[local_dimension:].tolist(),
        "joint_mean_vector_mm": mean.tolist(),
        "local_sample_covariance_mm2": covariance[:local_dimension, :local_dimension].tolist(),
        "portal_global_sample_covariance_mm2": covariance[local_dimension:, local_dimension:].tolist(),
        "cross_frame_sample_covariance_mm2": cross_covariance.tolist(),
        "joint_sample_covariance_mm2": covariance.tolist(),
        "cross_frame_sample_correlation": [[None if not math.isfinite(float(value)) else float(value) for value in row] for row in cross_correlation],
        "joint_coordinate_correlation_matrix": [[None if not math.isfinite(float(value)) else float(value) for value in row] for row in correlation],
        "sample_covariance_rank": rank,
        "sample_covariance_rank_upper_bound": min(sample_count - 1, dimension),
        "sample_covariance_rank_deficiency": dimension - rank,
        "sample_covariance_rank_review_status": rank_review_status,
        "minimum_paired_round_count_for_possible_full_rank": dimension + 1,
        "sample_covariance_minimum_eigenvalue_mm2": minimum_eigenvalue,
        "sample_covariance_maximum_eigenvalue_mm2": maximum_eigenvalue,
        "sample_covariance_condition_number": covariance_condition_number,
        "zero_observed_variance_parameter_indices": zero_variance_indices,
        "promotion_status": "BLOCKED_ZERO_OBSERVED_VARIANCE" if zero_variance_indices else "CANDIDATE_REQUIRES_METROLOGIST_REVIEW",
        "distribution_status": "NOT_ASSESSED",
        "conditions": {
            "local": local["conditions"],
            "portal_global": portal["conditions"],
        },
        "estimator": "PAIRED_JOINT_SAMPLE_COVARIANCE_DDOF_1",
    }
    return {"status": "CANDIDATE_COMPUTED", "issues": [], "missing": [], "candidate": candidate}
