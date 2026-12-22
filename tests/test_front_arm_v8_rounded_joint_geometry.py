import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_rounded_joint_geometry_v1.py"


def _module():
    spec = importlib.util.spec_from_file_location("front_arm_v8_rounded_joint_geometry", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_seven_default_radius_scenarios_generate_valid_rounded_joint_geometry():
    module = _module()
    results = [module.build_variant(outer_radius_mm=radius) for radius in module.DEFAULT_RADIUS_SCENARIOS_MM]
    assert len(results) == 7
    assert all(result["geometry_metrics"]["rhs_cross_section_metal_area_mm2"] > 0 for result in results)
    assert all(result["geometry_metrics"]["saddle_cross_section_area_mm2"] > 0 for result in results)
    assert all(result["scope"]["fea_restart_authorized"] is False for result in results)


def test_legacy_reference_radius_reproduces_130mm_c_path_before_runout():
    module = _module()
    result = module.build_variant(outer_radius_mm=4.5, termination_runout_mm=3.0)
    assert result["weld_layout"]["return_length_each_mm"] == 21.5
    assert result["weld_layout"]["path_length_each_side_mm"] == 65.0
    assert result["weld_layout"]["total_C_path_both_sides_mm"] == 130.0
    assert result["geometry_metrics"]["saddle_boundary_match_max_error_mm"] == 0.0


def test_increasing_outer_radius_shortens_available_weld_returns():
    module = _module()
    results = [module.build_variant(outer_radius_mm=radius) for radius in module.DEFAULT_RADIUS_SCENARIOS_MM]
    returns = [r["weld_layout"]["return_length_each_mm"] for r in results]
    paths = [r["weld_layout"]["total_C_path_both_sides_mm"] for r in results]
    assert all(a > b for a, b in zip(returns, returns[1:]))
    assert all(a > b for a, b in zip(paths, paths[1:]))


def test_saddle_inner_profile_tracks_declared_gap_scenario():
    module = _module()
    zero = module.build_variant(outer_radius_mm=4.5, interface_gap_mm=0.0)
    gap = module.build_variant(outer_radius_mm=4.5, interface_gap_mm=0.5)
    assert zero["geometry_metrics"]["nominal_interface_gap_mm"] == 0.0
    assert gap["geometry_metrics"]["nominal_interface_gap_mm"] == 0.5
    assert gap["geometry_metrics"]["expected_rhs_saddle_interface_relation"] == "uniform_offset_profile_scenario"
    assert gap["geometry_metrics"]["saddle_boundary_match_max_error_mm"] == 0.0
    assert gap["profiles_yz_mm"]["saddle_inner_u"] != zero["profiles_yz_mm"]["saddle_inner_u"]


def test_square_and_rounded_profiles_are_closed_and_have_positive_area():
    module = _module()
    square = module.rounded_rectangle_outline(76.0, 88.0, 0.0)
    rounded = module.rounded_rectangle_outline(76.0, 88.0, 4.5)
    assert len(square) == 4
    assert len(rounded) > 4
    assert module.rounded_rectangle_area(76.0, 88.0, 4.5) < 76.0 * 88.0
    assert module.polygon_area(rounded) > 0


def test_inner_corner_radius_proxy_is_clamped_when_outer_radius_is_below_wall():
    module = _module()
    result = module.build_variant(outer_radius_mm=2.25)
    assert result["parameters"]["rhs_inner_corner_radius_proxy_mm"] == 0.0


def test_runout_is_an_explicit_scenario_and_reduces_idealized_bead_volume():
    module = _module()
    short = module.build_variant(outer_radius_mm=4.5, termination_runout_mm=1.5)
    long = module.build_variant(outer_radius_mm=4.5, termination_runout_mm=3.0)
    assert short["parameters"]["weld_termination_runout_mm_scenario"] == 1.5
    assert long["parameters"]["weld_termination_runout_mm_scenario"] == 3.0
    assert long["weld_layout"]["idealized_bead_volume_mm3"] < short["weld_layout"]["idealized_bead_volume_mm3"]


def test_too_long_runout_is_rejected_for_shortest_return():
    module = _module()
    try:
        module.build_variant(outer_radius_mm=18.0, termination_runout_mm=4.1)
    except ValueError as exc:
        assert "runout" in str(exc)
    else:
        raise AssertionError("runout longer than half the shortest return was accepted")


def test_invalid_radius_or_negative_gap_is_rejected():
    module = _module()
    for kwargs in ({"outer_radius_mm": -1.0}, {"outer_radius_mm": 40.0}, {"interface_gap_mm": -0.1}):
        try:
            module.build_variant(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid geometry was accepted: {kwargs}")


def test_all_generated_variants_retain_non_authorization_flags():
    module = _module()
    for radius in module.DEFAULT_RADIUS_SCENARIOS_MM:
        flags = module.build_variant(outer_radius_mm=radius)["scope"]
        assert all(value is False for key, value in flags.items() if key != "status")


def test_square_outer_saddle_preserves_the_legacy_m5_mounting_patch():
    module = _module()
    for radius in module.DEFAULT_RADIUS_SCENARIOS_MM:
        result = module.build_variant(outer_radius_mm=radius)
        metrics = result["geometry_metrics"]
        assert metrics["M5_patch_within_flat_outer_sidewall"] is True
        assert metrics["saddle_outer_sidewall_top_z_mm"] == 56.0
        assert metrics["legacy_M5_mounting_center_z_mm"] == 44.5
        assert len(result["profiles_yz_mm"]["saddle_outer_u"]) == 4
        assert "section thickness therefore grows" in " ".join(result["limitations"])
