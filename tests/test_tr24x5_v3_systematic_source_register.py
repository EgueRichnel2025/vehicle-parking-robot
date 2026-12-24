import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/tr24x5_v3_systematic_source_register_audit_v1.py"
SPEC = importlib.util.spec_from_file_location("systematic_source_register", SCRIPT)
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)


def _source_model():
    return {
        "schema": MODEL.SOURCE_MODEL_SCHEMA,
        "source_blocks": [{
            "source_id": "shared-calibration-and-scale",
            "source_parameter_ids": ["bias_x"],
            "source_mean_vector": [0.015],
            "effects": [
                {"target_parameter": "local:P1:X_mm", "sensitivity_coefficients": [1.0]},
                {"target_parameter": "local:P2:X_mm", "sensitivity_coefficients": [1.0]},
                {"target_parameter": "portal_global:P1:X_mm", "sensitivity_coefficients": [1.0]},
                {"target_parameter": "portal_global:P2:X_mm", "sensitivity_coefficients": [1.0]},
            ],
        }],
    }


def _register():
    source = _source_model()
    categories = []
    for category in MODEL.CATEGORIES:
        categories.append({
            "category": category,
            "assessment_status": "ASSESSED_NO_MATERIAL_CONTRIBUTION",
            "assessment_reference": f"evidence#{category}-screening",
            "review_authority": "METROLOGY REVIEWER",
            "no_material_contribution_rationale": "Evidence-based screening found no material residual contribution.",
            "no_material_contribution_evidence_reference": f"evidence#{category}-basis",
        })
    categories[0]["assessment_status"] = "MODELLED"
    effect = {
        "effect_id": "calibration-bias-x",
        "physical_source_id": "tracker-calibration-serial-001",
        "source_block_id": "shared-calibration-and-scale",
        "category": "INSTRUMENT_CALIBRATION",
        "instrument_id": "tracker-001",
        "calibration_certificate_reference": "certificates/tracker-001.pdf",
        "measurand_or_parameter": "X-axis scale and offset",
        "effect_scope": "CROSS_FRAME",
        "affected_datum_ids": ["P1", "P2"],
        "affected_coordinate_frames": ["LOCAL", "PORTAL_GLOBAL"],
        "effect_reference": "evidence#calibration-effect",
        "influence_model_reference": "evidence#calibration-sensitivity",
        "source_covariance_evidence_reference": "certificates/tracker-001.pdf#uncertainty",
        "correction_status": "CORRECTION_APPLIED_RESIDUAL_UNCERTAINTY",
        "correction_status_evidence_reference": "evidence#correction-log",
        "correction_event_id": "CORRECTION-EVENT-001",
        "correction_source_parameter_ids": ["bias_x"],
    }
    return {
        "schema": MODEL.SCHEMA,
        "review_authority": "METROLOGY REVIEWER",
        "source_model_sha256": MODEL._canonical_sha256(source),
        "category_assessments": categories,
        "systematic_effects": [effect],
        "source_blocks_outside_systematic_scope": [],
    }, source


def test_complete_register_maps_shared_effect_across_datums_and_frames():
    register, source = _register()
    result = MODEL.audit_systematic_source_register(
        register, source,
        ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"],
    )
    assert result["status"] == "SYSTEMATIC_SOURCE_REGISTER_REVIEW_REQUIRED"
    assert not result["missing"]
    assert not result["issues"]
    assert result["physical_source_count"] == 1


def test_source_model_hash_mismatch_blocks_register():
    register, source = _register()
    register["source_model_sha256"] = "0" * 64
    result = MODEL.audit_systematic_source_register(register, source, ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"])
    assert "SYSTEMATIC_REGISTER_SOURCE_MODEL_HASH_MISMATCH" in result["issues"]


def test_same_physical_source_cannot_be_split_across_independent_blocks():
    register, source = _register()
    source["source_blocks"].append({"source_id": "duplicate-calibration-block", "effects": []})
    register["source_model_sha256"] = MODEL._canonical_sha256(source)
    second = dict(register["systematic_effects"][0])
    second.update({"effect_id": "calibration-bias-y", "source_block_id": "duplicate-calibration-block"})
    register["systematic_effects"].append(second)
    result = MODEL.audit_systematic_source_register(register, source, ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"])
    assert "CORRELATED_PHYSICAL_SOURCE_SPLIT_ACROSS_BLOCKS:tracker-calibration-serial-001" in result["issues"]


def test_cross_frame_scope_requires_both_coordinate_frames():
    register, source = _register()
    register["systematic_effects"][0]["affected_coordinate_frames"] = ["LOCAL"]
    result = MODEL.audit_systematic_source_register(register, source, ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"])
    assert any(x.startswith("CROSS_FRAME_EFFECT_MUST_COVER_LOCAL_AND_PORTAL_GLOBAL") for x in result["issues"])


def test_unassessed_category_is_incomplete_not_assumed_zero():
    register, source = _register()
    register["category_assessments"][2]["assessment_status"] = "NOT_ASSESSED"
    result = MODEL.audit_systematic_source_register(register, source, ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"])
    assert "category_assessments.DATUM_REALIZATION.complete_source_screening" in result["missing"]


def test_unaccounted_source_block_is_reported():
    register, source = _register()
    source["source_blocks"].append({"source_id": "random-coordinate-noise", "effects": []})
    register["source_model_sha256"] = MODEL._canonical_sha256(source)
    result = MODEL.audit_systematic_source_register(register, source, ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"])
    assert "source_block_accounting[random-coordinate-noise]" in result["missing"]


def test_no_contribution_requires_rationale_and_evidence():
    register, source = _register()
    item = register["category_assessments"][1]
    item["no_material_contribution_evidence_reference"] = None
    result = MODEL.audit_systematic_source_register(register, source, ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"])
    assert "category_assessments.INSTRUMENT_SCALE.no_material_contribution_evidence_reference" in result["missing"]


def test_blank_field_template_keeps_all_systematic_categories_unassessed():
    import json

    path = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_systematic_source_register_input_template_v1.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["schema"] == MODEL.SCHEMA
    assert {item["category"] for item in data["category_assessments"]} == set(MODEL.CATEGORIES)
    assert all(item["assessment_status"] == "NOT_ASSESSED" for item in data["category_assessments"])
    assert data["source_model_sha256"] is None
    assert data["systematic_effects"] == []
    assert data["source_blocks_outside_systematic_scope"] == []
    assert data["systematic_effect_correction_mapping_shape"]["correction_source_parameter_ids"] == []
    assert data["source_block_outside_systematic_scope_shape"]["physical_source_ids"] == []
    assert "correction_event_id" in data["systematic_effect_correction_mapping_shape"]
    assert any("correction_source_parameter_ids" in item for item in data["instructions"])
    assert any("source_mean_vector" in item and "nonzero" in item.lower() for item in data["instructions"])
    assert any("nonzero sensitivity coefficient" in item for item in data["instructions"])


def _mean_record(mean, semantics, applied, correction_reference=None):
    return {
        "mean_evidence_record_id": "mean-bias-x",
        "source_id": "shared-calibration-and-scale",
        "source_parameter_id": "bias_x",
        "reported_source_mean": mean,
        "unit": "mm",
        "mean_semantics": semantics,
        "correction_applied": applied,
        "correction_event_id": None if semantics == "NO_APPLICABLE_CORRECTION_BIAS_MODELLED" else "CORRECTION-EVENT-001",
        "correction_record_reference": correction_reference,
    }


def test_correction_effect_must_explicitly_map_to_source_parameter_ids():
    register, source = _register()
    register["systematic_effects"][0].pop("correction_source_parameter_ids")
    result = MODEL.audit_systematic_source_register(
        register, source,
        ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"],
    )
    assert "systematic_effects[0].correction_source_parameter_ids" in result["missing"]


def test_correction_parameter_mapping_requires_nonzero_sensitivity_in_effect_scope():
    register, source = _register()
    for block_effect in source["source_blocks"][0]["effects"]:
        block_effect["sensitivity_coefficients"] = [0.0]
    register["source_model_sha256"] = MODEL._canonical_sha256(source)
    result = MODEL.audit_systematic_source_register(
        register, source,
        ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"],
    )
    assert "CORRECTION_PARAMETER_HAS_NO_NONZERO_SENSITIVITY_IN_EFFECT_SCOPE:calibration-bias-x:bias_x" in result["issues"]


def test_correction_parameter_mapping_rejects_unknown_source_parameter():
    register, source = _register()
    register["systematic_effects"][0]["correction_source_parameter_ids"] = ["not-in-source-block"]
    result = MODEL.audit_systematic_source_register(
        register, source,
        ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"],
    )
    assert "SYSTEMATIC_CORRECTION_REFERENCES_UNKNOWN_SOURCE_PARAMETER:calibration-bias-x:not-in-source-block" in result["issues"]


def test_correction_applied_status_matches_signed_residual_mean_evidence():
    register, source = _register()
    result = MODEL.audit_systematic_correction_mean_consistency(
        register, source, [_mean_record(0.015, "RESIDUAL_BIAS_AFTER_CORRECTION", True, "corrections/log.csv#record-1")],
    )
    assert result["status"] == "SYSTEMATIC_CORRECTION_MEAN_LINK_REVIEW_REQUIRED"
    assert result["link_count"] == 1


def test_applied_correction_conflicts_with_unapplied_mean_record():
    register, source = _register()
    result = MODEL.audit_systematic_correction_mean_consistency(
        register, source, [_mean_record(0.015, "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL", False)],
    )
    assert "SYSTEMATIC_CORRECTION_APPLIED_STATE_MISMATCH:calibration-bias-x:shared-calibration-and-scale:bias_x" in result["issues"]
    assert "SYSTEMATIC_CORRECTION_MEAN_SEMANTICS_MISMATCH:calibration-bias-x:shared-calibration-and-scale:bias_x" in result["issues"]


def test_zero_residual_mean_can_be_linked_to_applied_correction():
    register, source = _register()
    source["source_blocks"][0]["source_mean_vector"] = [0.0]
    result = MODEL.audit_systematic_correction_mean_consistency(
        register, source, [_mean_record(0.0, "ZERO_MEAN_SUPPORTED", True, "corrections/log.csv#record-1")],
    )
    assert result["status"] == "SYSTEMATIC_CORRECTION_MEAN_LINK_REVIEW_REQUIRED"


def test_not_applicable_correction_has_distinct_nonzero_mean_semantics():
    register, source = _register()
    register["systematic_effects"][0]["correction_status"] = "CORRECTION_NOT_APPLICABLE"
    register["systematic_effects"][0]["correction_event_id"] = None
    result = MODEL.audit_systematic_correction_mean_consistency(
        register, source, [_mean_record(0.015, "NO_APPLICABLE_CORRECTION_BIAS_MODELLED", False)],
    )
    assert result["status"] == "SYSTEMATIC_CORRECTION_MEAN_LINK_REVIEW_REQUIRED"


def test_conflicting_effect_correction_statuses_for_same_parameter_are_rejected():
    register, source = _register()
    second = dict(register["systematic_effects"][0])
    second.update({"effect_id": "calibration-bias-x-second", "correction_status": "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL"})
    register["systematic_effects"].append(second)
    result = MODEL.audit_systematic_correction_mean_consistency(
        register, source, [_mean_record(0.015, "RESIDUAL_BIAS_AFTER_CORRECTION", True, "corrections/log.csv#record-1")],
    )
    assert "CONFLICTING_SYSTEMATIC_CORRECTION_STATUSES_FOR_SOURCE_PARAMETER:shared-calibration-and-scale:bias_x" in result["issues"]


def test_nonzero_source_mean_outside_all_systematic_effect_mappings_is_rejected():
    register, source = _register()
    block = source["source_blocks"][0]
    block["source_parameter_ids"] = ["bias_x", "bias_y"]
    block["source_mean_vector"] = [0.015, -0.002]
    second_record = _mean_record(-0.002, "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL", False)
    second_record["source_parameter_id"] = "bias_y"
    second_record["mean_evidence_record_id"] = "mean-bias-y"
    result = MODEL.audit_systematic_correction_mean_consistency(
        register, source, [
            _mean_record(0.015, "RESIDUAL_BIAS_AFTER_CORRECTION", True, "corrections/log.csv#record-1"),
            second_record,
        ],
    )
    assert result["unlinked_nonzero_mean_count"] == 1
    assert "NONZERO_SOURCE_MEAN_NOT_LINKED_TO_SYSTEMATIC_EFFECT:shared-calibration-and-scale:bias_y" in result["issues"]


def test_same_correction_event_cannot_be_registered_as_two_effects():
    register, source = _register()
    second = dict(register["systematic_effects"][0])
    second.update({"effect_id": "calibration-bias-x-duplicate", "physical_source_id": "tracker-calibration-serial-001"})
    register["systematic_effects"].append(second)
    result = MODEL.audit_systematic_source_register(
        register, source,
        ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"],
    )
    assert "DUPLICATE_CORRECTION_EVENT_ID_ACROSS_EFFECTS:CORRECTION-EVENT-001" in result["issues"]


def test_parameter_cannot_be_mapped_to_multiple_distinct_correction_events():
    register, source = _register()
    second = dict(register["systematic_effects"][0])
    second.update({
        "effect_id": "calibration-bias-x-second-event",
        "physical_source_id": "tracker-calibration-serial-002",
        "correction_event_id": "CORRECTION-EVENT-002",
    })
    register["systematic_effects"].append(second)
    mean = _mean_record(0.015, "RESIDUAL_BIAS_AFTER_CORRECTION", True, "corrections/log.csv#record-1")
    result = MODEL.audit_systematic_correction_mean_consistency(register, source, [mean])
    assert "SOURCE_PARAMETER_MAPPED_TO_MULTIPLE_CORRECTION_EVENTS:shared-calibration-and-scale:bias_x" in result["issues"]


def test_same_applied_correction_record_cannot_identify_two_events():
    register, source = _register()
    source["source_blocks"][0]["source_parameter_ids"] = ["bias_x", "bias_y"]
    source["source_blocks"][0]["source_mean_vector"] = [0.015, 0.02]
    source["source_blocks"][0]["effects"].append({
        "target_parameter": "local:P1:X_mm", "sensitivity_coefficients": [1.0, 1.0],
    })
    register["source_model_sha256"] = MODEL._canonical_sha256(source)
    register["systematic_effects"][0]["correction_source_parameter_ids"] = ["bias_x"]
    second = dict(register["systematic_effects"][0])
    second.update({
        "effect_id": "calibration-bias-y",
        "physical_source_id": "tracker-calibration-serial-002",
        "correction_event_id": "CORRECTION-EVENT-002",
        "correction_source_parameter_ids": ["bias_y"],
    })
    register["systematic_effects"].append(second)
    means = [
        _mean_record(0.015, "RESIDUAL_BIAS_AFTER_CORRECTION", True, "corrections/log.csv#shared-record"),
        dict(_mean_record(0.02, "RESIDUAL_BIAS_AFTER_CORRECTION", True, "corrections/log.csv#shared-record"),
             source_parameter_id="bias_y", correction_event_id="CORRECTION-EVENT-002", mean_evidence_record_id="mean-bias-y"),
    ]
    result = MODEL.audit_systematic_correction_mean_consistency(register, source, means)
    assert "CORRECTION_RECORD_REFERENCE_REUSED_ACROSS_EVENTS_OR_BLOCKS:corrections/log.csv#shared-record" in result["issues"]


def test_same_correction_event_cannot_be_split_across_two_covariance_blocks():
    register, source = _register()
    source["source_blocks"].append({
        "source_id": "second-covariance-block",
        "source_parameter_ids": ["bias_y"],
        "source_mean_vector": [0.02],
    })
    register["source_model_sha256"] = MODEL._canonical_sha256(source)
    second = dict(register["systematic_effects"][0])
    second.update({
        "effect_id": "same-correction-event-second-block",
        "source_block_id": "second-covariance-block",
        "physical_source_id": "tracker-calibration-serial-002",
        "correction_source_parameter_ids": ["bias_y"],
    })
    register["systematic_effects"].append(second)
    means = [
        _mean_record(0.015, "RESIDUAL_BIAS_AFTER_CORRECTION", True, "corrections/log.csv#event-1"),
        dict(_mean_record(0.02, "RESIDUAL_BIAS_AFTER_CORRECTION", True, "corrections/log.csv#event-1"),
             source_id="second-covariance-block", source_parameter_id="bias_y", mean_evidence_record_id="mean-bias-y"),
    ]
    result = MODEL.audit_systematic_correction_mean_consistency(register, source, means)
    assert "DUPLICATE_CORRECTION_EVENT_ID_ACROSS_EFFECTS:CORRECTION-EVENT-001" in result["issues"]
    assert result["status"] == "INVALID_SYSTEMATIC_CORRECTION_MEAN_LINK"


def test_same_applied_record_reference_is_rejected_when_reused_in_another_covariance_block():
    register, source = _register()
    source["source_blocks"].append({
        "source_id": "second-covariance-block",
        "source_parameter_ids": ["bias_y"],
        "source_mean_vector": [0.02],
    })
    register["source_model_sha256"] = MODEL._canonical_sha256(source)
    second = dict(register["systematic_effects"][0])
    second.update({
        "effect_id": "different-correction-in-second-block",
        "source_block_id": "second-covariance-block",
        "physical_source_id": "tracker-calibration-serial-002",
        "correction_source_parameter_ids": ["bias_y"],
        "correction_event_id": "CORRECTION-EVENT-002",
    })
    register["systematic_effects"].append(second)
    shared_reference = "corrections/log.csv#same-record"
    means = [
        _mean_record(0.015, "RESIDUAL_BIAS_AFTER_CORRECTION", True, shared_reference),
        dict(_mean_record(0.02, "RESIDUAL_BIAS_AFTER_CORRECTION", True, shared_reference),
             source_id="second-covariance-block", source_parameter_id="bias_y",
             correction_event_id="CORRECTION-EVENT-002", mean_evidence_record_id="mean-bias-y"),
    ]
    result = MODEL.audit_systematic_correction_mean_consistency(register, source, means)
    assert result["correction_record_reuse_count"] == 1
    assert "CORRECTION_RECORD_REFERENCE_REUSED_ACROSS_EVENTS_OR_BLOCKS:corrections/log.csv#same-record" in result["issues"]


def test_same_physical_source_parameter_cannot_be_repeated_in_two_effect_records():
    register, source = _register()
    second = dict(register["systematic_effects"][0])
    second.update({
        "effect_id": "same-physical-correction-duplicate",
        "correction_event_id": "CORRECTION-EVENT-002",
    })
    register["systematic_effects"].append(second)
    result = MODEL.audit_systematic_source_register(
        register, source,
        ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"],
    )
    assert "PHYSICAL_CORRECTION_PARAMETER_MAPPED_BY_MULTIPLE_EFFECTS:tracker-calibration-serial-001:shared-calibration-and-scale:bias_x" in result["issues"]


def test_physical_source_cannot_be_split_between_registered_and_excluded_covariance_blocks():
    register, source = _register()
    source["source_blocks"].append({"source_id": "excluded-duplicate-source"})
    register["source_model_sha256"] = MODEL._canonical_sha256(source)
    register["source_blocks_outside_systematic_scope"] = [{
        "source_block_id": "excluded-duplicate-source",
        "physical_source_ids": ["tracker-calibration-serial-001"],
        "rationale": "Synthetic exclusion test.",
        "evidence_reference": "evidence#excluded-source",
        "review_authority": "METROLOGY REVIEWER",
    }]
    result = MODEL.audit_systematic_source_register(
        register, source,
        ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"],
    )
    assert "CORRELATED_PHYSICAL_SOURCE_SPLIT_ACROSS_BLOCKS:tracker-calibration-serial-001" in result["issues"]


def test_two_excluded_covariance_blocks_cannot_claim_same_physical_source():
    register, source = _register()
    source["source_blocks"].extend([{"source_id": "excluded-noise-a"}, {"source_id": "excluded-noise-b"}])
    register["source_model_sha256"] = MODEL._canonical_sha256(source)
    register["source_blocks_outside_systematic_scope"] = [
        {"source_block_id": source_id, "physical_source_ids": ["shared-physical-cause"],
         "rationale": "Synthetic exclusion test.", "evidence_reference": f"evidence#{source_id}",
         "review_authority": "METROLOGY REVIEWER"}
        for source_id in ("excluded-noise-a", "excluded-noise-b")
    ]
    result = MODEL.audit_systematic_source_register(
        register, source,
        ["local:P1:X_mm", "local:P2:X_mm", "portal_global:P1:X_mm", "portal_global:P2:X_mm"],
    )
    assert "CORRELATED_PHYSICAL_SOURCE_SPLIT_ACROSS_BLOCKS:shared-physical-cause" in result["issues"]
