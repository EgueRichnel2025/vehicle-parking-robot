import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_geometry_input_template_v1.json"
MOCKUPS = ROOT / "cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1/tr24x5_v3_base_foot_architecture_mockups_v1.json"


def test_geometry_template_tracks_all_three_base_foot_architectures():
    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    manifest = json.loads(MOCKUPS.read_text(encoding="utf-8"))
    assert {x["id"] for x in data["architectures"]} == {x["id"] for x in manifest["architectures"]}
    assert data["status"] == "NOT_SURVEYED"


def test_geometry_template_has_all_21_access_checks_and_no_invented_bounds():
    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    expected = {x["id"] for x in data["criteria"]}
    assert len(expected) == 7
    assert sum(len(x["checks"]) for x in data["architectures"]) == 21
    for architecture in data["architectures"]:
        assert {x["criterion_id"] for x in architecture["checks"]} == expected
        for check in architecture["checks"]:
            assert check["review_status"] == "NOT_ASSESSED"
            assert check["access_region"]["bounds_min_xyz_mm"] is None
            assert check["access_region"]["bounds_max_xyz_mm"] is None
            assert check["obstruction_region"]["bounds_min_xyz_mm"] is None
            assert check["obstruction_region"]["bounds_max_xyz_mm"] is None
            for region_name in ("access_region", "obstruction_region"):
                region = check[region_name]
                assert region["coordinate_frame"] == "V3_PORTAL_GLOBAL"
                assert region["transform_to_v3_portal_global"] is None
                assert region["transform_reference"] is None
                assert region["transform_authority"] is None
                assert region["registration_point_pairs"] == []
                assert region["registration_measurement_batch_inputs"] == {
                    "local_batch_input_reference": None,
                    "portal_global_batch_input_reference": None,
                }
                assert region["registration_tolerance_mm"] is None
                assert region["registration_tolerance_source_reference"] is None
                assert region["registration_evidence_reference"] is None
                assert region["registration_authority"] is None
                assert region["registration_residual_uncertainty_evaluation"] == {
                    "evaluation_method": None,
                    "distribution": None,
                    "model_reference": None,
                    "covariance_evidence_reference": None,
                    "review_authority": None,
                    "coverage_probability": None,
                    "coverage_scope": None,
                    "decision_rule": None,
                    "decision_rule_source_reference": None,
                    "sample_count": None,
                    "random_seed": None,
                    "quantile_confidence_level": None,
                    "covariance_parameter_order": [],
                    "perturbation_mean_vector": [],
                    "joint_covariance_matrix": None,
                }
            assert check["required_clearance_mm"] is None
            assert check["evidence_references"] == []


def test_instructions_require_swept_geometry_and_cite_the_clearance_requirement():
    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    instructions = " ".join(data["instructions"]).lower()
    assert "swept envelope" in instructions
    assert "coordinate_frame" in instructions
    assert "row-major 4x4 homogeneous matrix" in instructions
    assert "at least four shared pairs" in instructions
    assert "maximum residual above tolerance" in instructions
    assert "registration_residual_uncertainty_evaluation" in instructions
    assert "full joint covariance matrix" in instructions
    assert "explicit perturbation_mean_vector" in instructions
    assert "local point-coordinate errors" in instructions
    assert "transform perturbations" in instructions
    assert "multivariate-normal distribution" in instructions
    assert "maximum euclidean residual across all points" in instructions
    assert "not a covariance inferred from the scalar uncertainty fields" in instructions
    assert "registration_measurement_batch_inputs" in instructions
    assert "quality audit" in instructions
    assert "homogeneous across its registration datums" in instructions
    assert "registration_point_pairs manually" in instructions
    assert "requirement_source_reference" in json.dumps(data)
    assert "false positive" in instructions
