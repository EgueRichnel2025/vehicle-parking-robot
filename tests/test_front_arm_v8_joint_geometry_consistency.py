import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_joint_geometry_consistency_v1.py"
METROLOGY_TEST = ROOT / "tests/test_front_arm_v8_joint_metrology.py"
TEMPLATE = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json"


def _module():
    spec = importlib.util.spec_from_file_location("front_arm_v8_joint_geometry_consistency", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _complete_record():
    spec = importlib.util.spec_from_file_location("metrology_test_helpers", METROLOGY_TEST)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper._record_with_complete_measurements(helper._module())


def test_empty_template_reports_insufficient_data_and_no_authorization():
    module = _module()
    report = module.analyze(json.loads(TEMPLATE.read_text(encoding="utf-8")))
    comparison = report["comparisons"]["rhs_to_saddle_width"]
    assert comparison["status"] == "insufficient_measurements"
    assert comparison["clearance_interval_mm"] is None
    assert report["fit_acceptance"] is None
    assert report["fea_restart_authorized"] is False
    assert report["manufacturing_release_authorized"] is False


def test_width_difference_interval_uses_conservative_uncertainty_sum():
    module = _module()
    record = _complete_record()
    record["measurements"]["rhs.outer_width_mm"]["observations"] = [
        {"station": "front", "value_mm": 76.00},
        {"station": "mid", "value_mm": 76.02},
        {"station": "rear", "value_mm": 75.98},
    ]
    record["measurements"]["saddle.pocket_opening_width_mm"]["observations"] = [
        {"station": "front", "value_mm": 76.20},
        {"station": "mid", "value_mm": 76.22},
        {"station": "rear", "value_mm": 76.18},
    ]
    report = module.analyze(record)
    comparison = report["comparisons"]["rhs_to_saddle_width"]
    assert comparison["status"] == "positive_dimensional_difference_interval"
    assert abs(comparison["central_dimensional_difference_mm"] - 0.2) < 1e-9
    assert comparison["conservative_expanded_uncertainty_bound_mm"] == 0.06
    assert abs(comparison["clearance_interval_mm"]["lower"] - 0.14) < 1e-9
    assert abs(comparison["clearance_interval_mm"]["upper"] - 0.26) < 1e-9
    assert report["fit_acceptance"] is None
    assert report["fea_restart_authorized"] is False


def test_interval_crossing_zero_is_not_classified_as_positive_or_negative():
    module = _module()
    record = _complete_record()
    record["measurements"]["rhs.outer_width_mm"]["observations"] = [
        {"station": "front", "value_mm": 76.00},
        {"station": "mid", "value_mm": 76.00},
        {"station": "rear", "value_mm": 76.00},
    ]
    record["measurements"]["saddle.pocket_opening_width_mm"]["observations"] = [
        {"station": "front", "value_mm": 76.02},
        {"station": "mid", "value_mm": 76.02},
        {"station": "rear", "value_mm": 76.02},
    ]
    report = module.analyze(record)
    assert report["comparisons"]["rhs_to_saddle_width"]["status"] == "dimensional_difference_interval_crosses_zero"


def test_invalid_metrology_record_is_rejected():
    module = _module()
    record = _complete_record()
    record["measurements"]["rhs.outer_width_mm"]["observations"][0]["value_mm"] = -1
    report = module.analyze(record)
    assert report["status"] == "invalid_input"
    assert report["comparisons"]["rhs_to_saddle_width"]["status"] == "insufficient_measurements"
    assert report["validation_errors"]
