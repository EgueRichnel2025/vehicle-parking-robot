import importlib.util
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_c_weld_centerline_v1.py"


def module():
    spec = importlib.util.spec_from_file_location("v8_c_weld_centerline", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def test_continuous_c_path_has_two_rounded_junctions_and_two_free_ends():
    result = module().build_c_centerline()
    assert result["junction_count"] == 2
    assert result["free_termination_count"] == 2
    assert result["disconnected_segment_count"] == 0
    assert len(result["points_mm"]) > 10


def test_rounded_centerline_length_matches_analytical_length():
    result = module().build_c_centerline(junction_radius_mm=2.0)
    assert result["polyline_length_mm"] < result["analytical_length_mm"]
    assert math.isclose(result["polyline_length_mm"], result["analytical_length_mm"], rel_tol=1e-4)


def test_larger_junction_radius_shortens_centerline_path():
    build = module().build_c_centerline
    assert build(junction_radius_mm=3.0)["polyline_length_mm"] < build(junction_radius_mm=1.0)["polyline_length_mm"]


def test_radius_must_fit_inside_both_toe_and_return():
    try:
        module().build_c_centerline(x_start_mm=3, x_end_mm=25, z_toe_mm=18, z_top_mm=39.5, junction_radius_mm=11.1)
    except ValueError as exc:
        assert "fit" in str(exc)
    else:
        raise AssertionError("oversized junction radius was accepted")


def test_invalid_or_degenerate_inputs_are_rejected():
    for kwargs in ({"junction_radius_mm": 0}, {"x_end_mm": 3}, {"arc_segments": 1}):
        try:
            module().build_c_centerline(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid input accepted: {kwargs}")


def test_path_does_not_claim_weld_or_fea_approval():
    result = module().build_c_centerline()
    assert all(value is False for value in result["scope"].values())
    assert "weld_bead_solid_generated" in result["scope"]
