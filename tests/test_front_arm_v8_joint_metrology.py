import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_joint_metrology_v1.py"
TEMPLATE = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json"


def _module():
    spec = importlib.util.spec_from_file_location("front_arm_v8_joint_metrology", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _record_with_complete_measurements(module):
    measurements = {}
    for name, kind in module.MEASUREMENT_SPECS.items():
        base = 0.0 if kind == "signed" else (0.0 if kind == "nonnegative" else 1.0)
        measurements[name] = {
            "status": "measured",
            "method": "calibrated comparative measurement",
            "instrument": "TEST-INSTRUMENT-001",
            "resolution_mm": 0.01,
            "expanded_uncertainty_mm": 0.03,
            "observations": [
                {"station": station, "value_mm": base + offset}
                for station, offset in (("front", 0.00), ("mid", 0.01), ("rear", 0.02))
            ],
        }
    return {
        "schema_version": "1.0",
        "units": "mm",
        "context": {
            "rhs_seam_description": "longitudinal seam on marked side",
            "material_identification": "test fixture only",
            "measurement_condition": "ambient, unloaded, parts clean",
        },
        "measurements": measurements,
    }


def test_template_is_explicitly_unmeasured_and_never_authorizes_release():
    module = _module()
    record = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    report = module.validate_record(record)
    assert len(module.MEASUREMENT_SPECS) == 27
    assert report["status"] == "incomplete_measurements"
    assert report["measurement_definitions_complete"] == 0
    assert report["measurement_definitions_incomplete"] == 27
    assert report["design_acceptance"] is None
    assert report["fit_acceptance"] is None
    assert report["fea_restart_authorized"] is False
    assert report["manufacturing_release_authorized"] is False


def test_complete_record_is_only_pending_engineering_review():
    module = _module()
    report = module.validate_record(_record_with_complete_measurements(module))
    assert report["status"] == "measurements_complete_pending_engineering_review"
    assert report["metrology_input_complete"] is True
    assert report["measurement_definitions_complete"] == 27
    assert report["errors"] == []
    assert report["fea_restart_authorized"] is False
    assert report["manufacturing_release_authorized"] is False
    assert report["design_acceptance"] is None


def test_invalid_values_and_duplicate_stations_are_rejected():
    module = _module()
    record = _record_with_complete_measurements(module)
    target = record["measurements"]["rhs.wall_thickness.left_mm"]
    target["observations"][0]["value_mm"] = 0.0
    target["observations"][1]["station"] = "front"
    report = module.validate_record(record)
    assert report["status"] == "invalid_measurement_record"
    assert report["metrology_input_complete"] is False
    assert "rhs.wall_thickness.left_mm" in report["incomplete_measurements"]
    assert any("values must be > 0 mm" in error for error in report["errors"])
    assert any("station labels must be unique" in error for error in report["errors"])


def test_two_readings_do_not_complete_a_measurement_definition():
    module = _module()
    record = _record_with_complete_measurements(module)
    record["measurements"]["rhs.outer_width_mm"]["observations"].pop()
    report = module.validate_record(record)
    assert report["status"] == "incomplete_measurements"
    assert "rhs.outer_width_mm" in report["incomplete_measurements"]
    assert report["fea_restart_authorized"] is False
