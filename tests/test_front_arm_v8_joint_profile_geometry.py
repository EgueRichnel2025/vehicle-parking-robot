import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_joint_profile_geometry_v1.py"


def _module():
    spec = importlib.util.spec_from_file_location("front_arm_v8_joint_profile_geometry", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _profiles():
    rhs_fields = {
        "rhs.outer_width_mm": 76.0,
        "rhs.outer_height_mm": 88.0,
        "rhs.corner_radius.top_left_mm": 8.0,
        "rhs.corner_radius.top_right_mm": 8.0,
        "rhs.corner_radius.bottom_left_mm": 8.0,
        "rhs.corner_radius.bottom_right_mm": 8.0,
    }
    saddle_fields = {
        "saddle.pocket_opening_width_mm": 76.4,
        "saddle.pocket_depth_mm": 26.0,
        "saddle.inside_radius.left_mm": 9.0,
        "saddle.inside_radius.right_mm": 9.0,
    }
    rhs = []
    saddle = []
    for station in ("front", "mid", "rear"):
        rhs.append({"station": station, "parameters": {
            key: {"value_mm": value, "lower_bound_mm": value - 0.02, "upper_bound_mm": value + 0.02}
            for key, value in rhs_fields.items()
        }})
        saddle.append({"station": station, "parameters": {
            key: {"value_mm": value, "lower_bound_mm": value - 0.02, "upper_bound_mm": value + 0.02}
            for key, value in saddle_fields.items()
        }})
    return rhs, saddle


def _approved_package_and_gate():
    rhs, saddle = _profiles()
    package = {
        "status": "geometry_parameters_ready_for_engineering_review",
        "geometry_build_authorized": False,
        "measurement_definitions_complete": 27,
        "measurement_definitions_expected": 27,
        "input_sha256": "a" * 64,
        "geometry_preflight": {"status": "necessary_checks_passed"},
        "parametric_profiles": {
            "rhs_cross_sections": {"profiles": rhs},
            "saddle_pocket_sections": {"profiles": saddle},
        },
    }
    gate = {
        "schema_version": "1.0",
        "status": "approved_for_profile_visualization_only",
        "approval_scope": "profile_visualization_only",
        "source_input_sha256": "a" * 64,
        "reviewer": {"name_or_id": "TEST-REVIEWER", "role": "test fixture", "review_date": "2026-12-15"},
        "station_x_mm": {"front": 0.0, "mid": 50.0, "rear": 100.0},
        "rhs_to_saddle_transform": {
            "translation_mm": {"x": 0.0, "y": 0.0, "z": 0.0},
            "rotation_deg": {"x": 0.0, "y": 0.0, "z": 0.0},
        },
    }
    return package, gate


def test_rounded_rectangle_has_expected_segments_and_finite_closed_envelope():
    module = _module()
    points = module.rounded_rectangle_profile(76.0, 88.0, {
        "top_left": 8.0, "top_right": 8.0, "bottom_left": 7.0, "bottom_right": 7.0,
    })
    assert len(points) == 36
    assert all(len(point) == 2 for point in points)
    assert all(-38.000001 <= y <= 38.000001 and -44.000001 <= z <= 44.000001 for y, z in points)


def test_rounded_rectangle_rejects_overlapping_corner_radii():
    module = _module()
    try:
        module.rounded_rectangle_profile(76.0, 88.0, {
            "top_left": 40.0, "top_right": 40.0, "bottom_left": 8.0, "bottom_right": 8.0,
        })
    except ValueError as exc:
        assert "overlap" in str(exc)
    else:
        raise AssertionError("overlapping radii must be rejected")


def test_saddle_pocket_boundary_is_open_and_stays_inside_measured_envelope():
    module = _module()
    points = module.saddle_pocket_profile(76.4, 26.0, 9.0, 9.0)
    assert len(points) > 10
    assert points[0] == (-38.2, 0.0)
    assert points[-1] == (38.2, 0.0)
    assert min(z for _, z in points) == -26.0
    assert max(y for y, _ in points) <= 38.2


def test_pocket_rejects_overlapping_or_too_deep_corner_radii():
    module = _module()
    for args in ((30.0, 26.0, 16.0, 16.0), (30.0, 8.0, 8.0, 8.0)):
        try:
            module.saddle_pocket_profile(*args)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid pocket radii must be rejected")


def test_review_gate_blocks_unapproved_or_unmeasured_package():
    module = _module()
    package, gate = _approved_package_and_gate()
    gate["status"] = "waiting_for_engineering_review"
    errors = module.validate_review_gate(package, gate)
    assert any("not explicitly approved" in error for error in errors)

    package["status"] = "waiting_for_physical_measurements"
    package["parametric_profiles"] = None
    errors = module.validate_review_gate(package, _approved_package_and_gate()[1])
    assert errors


def test_review_gate_requires_package_hash_station_coordinates_and_alignment():
    module = _module()
    package, gate = _approved_package_and_gate()
    gate["source_input_sha256"] = "b" * 64
    gate["station_x_mm"]["mid"] = 101.0
    gate["rhs_to_saddle_transform"]["translation_mm"]["z"] = None
    errors = module.validate_review_gate(package, gate)
    assert any("does not match" in error for error in errors)
    assert any("follow the profile station order" in error for error in errors)
    assert any("finite x/y/z" in error for error in errors)


def test_approved_gate_produces_station_curves_only_not_solid_geometry():
    module = _module()
    package, gate = _approved_package_and_gate()
    payload = module.prepare_scene_payload(package, gate)
    assert payload["status"] == "profile_visualization_only"
    assert len(payload["station_data"]) == 3
    assert payload["station_data"][0]["station"] == "front"
    assert payload["station_data"][2]["x_mm"] == 100.0
    assert payload["solid_geometry_created"] is False
    assert payload["manufacturing_release_authorized"] is False
