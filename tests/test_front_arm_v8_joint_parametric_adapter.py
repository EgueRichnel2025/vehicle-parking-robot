import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_joint_parametric_adapter_v1.py"
TEMPLATE = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json"


def _module():
    spec = importlib.util.spec_from_file_location("front_arm_v8_joint_parametric_adapter", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _measured_record():
    values = {
        "rhs.outer_width_mm": 76.0,
        "rhs.outer_height_mm": 88.0,
        "rhs.wall_thickness.left_mm": 4.5,
        "rhs.wall_thickness.right_mm": 4.5,
        "rhs.wall_thickness.top_mm": 4.5,
        "rhs.wall_thickness.bottom_mm": 4.5,
        "rhs.corner_radius.top_left_mm": 8.0,
        "rhs.corner_radius.top_right_mm": 8.0,
        "rhs.corner_radius.bottom_left_mm": 8.0,
        "rhs.corner_radius.bottom_right_mm": 8.0,
        "rhs.seam_offset_from_lower_datum_mm": 1.5,
        "saddle.pocket_opening_width_mm": 76.4,
        "saddle.pocket_depth_mm": 26.0,
        "saddle.inside_radius.left_mm": 9.0,
        "saddle.inside_radius.right_mm": 9.0,
        "interface.gap.left_mm": 0.2,
        "interface.gap.right_mm": 0.2,
        "interface.gap.crown_mm": 0.15,
        "interface.gap.front_end_mm": 0.1,
        "interface.gap.rear_end_mm": 0.1,
        "weld.leg_horizontal_mm": 3.0,
        "weld.leg_vertical_mm": 3.0,
        "weld.toe_radius_mm": 1.0,
        "weld.root_radius_mm": 0.8,
        "weld.face_convexity_mm": 0.3,
        "weld.runout_length_mm": 2.5,
        "weld.termination_radius_mm": 1.2,
    }
    measurements = {}
    for field, value in values.items():
        measurements[field] = {
            "status": "measured",
            "observations": [
                {"station": station, "value_mm": value + delta}
                for station, delta in (("front", 0.0), ("mid", 0.01), ("rear", -0.01))
            ],
            "method": "measured coupon/part inspection",
            "instrument": "TEST-METROLOGY-001",
            "resolution_mm": 0.01,
            "expanded_uncertainty_mm": 0.02,
        }
    return {
        "schema_version": "1.0",
        "study": "front_arm_v8_joint_metrology_input_v1",
        "status": "measured",
        "units": "mm",
        "reference_frame": {"axis_x": "RHS longitudinal", "axis_y": "transverse", "axis_z": "vertical"},
        "context": {
            "rhs_seam_description": "Longitudinal seam identified on right side",
            "material_identification": "Synthetic fixture only; replace with actual traceability",
            "measurement_condition": "Clean parts, unloaded, ambient condition",
            "part_provenance": "SYNTHETIC TEST FIXTURE — NOT A REAL PART",
            "measured_by": "Automated test fixture",
            "measurement_date": "2026-12-15",
        },
        "measurements": measurements,
    }


def test_empty_form_does_not_populate_profiles_or_authorize_cad():
    import json
    module = _module()
    record = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    package = module.prepare_package(record)
    assert package["status"] == "waiting_for_physical_measurements"
    assert package["measurement_definitions_complete"] == 0
    assert package["parametric_profiles"] is None
    assert package["geometry_build_authorized"] is False


def test_complete_station_aligned_record_preserves_measured_profiles_and_uncertainty():
    module = _module()
    package = module.prepare_package(_measured_record())
    assert package["status"] == "geometry_parameters_ready_for_engineering_review"
    assert package["measurement_definitions_complete"] == 27
    profiles = package["parametric_profiles"]["rhs_cross_sections"]["profiles"]
    assert [profile["station"] for profile in profiles] == ["front", "mid", "rear"]
    width = profiles[0]["parameters"]["rhs.outer_width_mm"]
    assert width["value_mm"] == 76.0
    assert width["lower_bound_mm"] == 75.98
    assert width["upper_bound_mm"] == 76.02
    assert package["geometry_preflight"]["status"] == "necessary_checks_passed"
    assert package["geometry_build_authorized"] is False


def test_station_mismatch_blocks_cross_section_parameterization():
    module = _module()
    record = _measured_record()
    record["measurements"]["rhs.outer_height_mm"]["observations"][2]["station"] = "rear_end"
    package = module.prepare_package(record)
    assert package["status"] == "invalid_station_mapping"
    assert package["parametric_profiles"] is None
    assert package["geometry_build_authorized"] is False


def test_corner_radii_that_cannot_fit_measured_width_are_rejected():
    module = _module()
    record = _measured_record()
    record["measurements"]["rhs.corner_radius.top_left_mm"]["observations"] = [
        {"station": station, "value_mm": 40.0} for station in ("front", "mid", "rear")
    ]
    record["measurements"]["rhs.corner_radius.top_right_mm"]["observations"] = [
        {"station": station, "value_mm": 40.0} for station in ("front", "mid", "rear")
    ]
    package = module.prepare_package(record)
    assert package["status"] == "inconsistent_measured_geometry"
    assert any("top_corner_radii_fit_width" in error for error in package["geometry_preflight"]["errors"])
    assert package["geometry_build_authorized"] is False


def test_wall_thickness_that_consumes_section_interior_is_rejected():
    module = _module()
    record = _measured_record()
    for field in ("rhs.wall_thickness.left_mm", "rhs.wall_thickness.right_mm"):
        record["measurements"][field]["observations"] = [
            {"station": station, "value_mm": 40.0} for station in ("front", "mid", "rear")
        ]
    package = module.prepare_package(record)
    assert package["status"] == "inconsistent_measured_geometry"
    assert any("leave_interior_width" in error for error in package["geometry_preflight"]["errors"])


def test_traceability_metadata_is_required_before_parameterization():
    module = _module()
    record = _measured_record()
    record["context"]["measured_by"] = ""
    package = module.prepare_package(record)
    assert package["status"] == "incomplete_measurement_traceability"
    assert package["parametric_profiles"] is None


def test_test_fixture_is_never_misrepresented_as_real_measurement():
    module = _module()
    record = _measured_record()
    package = module.prepare_package(record)
    assert "SYNTHETIC TEST FIXTURE" in package["parametric_profiles"]["measurement_context"]["part_provenance"]
    assert package["geometry_build_authorized"] is False
