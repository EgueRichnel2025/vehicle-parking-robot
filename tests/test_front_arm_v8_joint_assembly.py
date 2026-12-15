import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "simulation/experiments/mechanical-design"
sys.path.insert(0, str(SCRIPT_DIR))


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPT_DIR / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_zero_gap_rhs_and_saddle_profiles_are_nominally_coincident():
    geometry = _load("v8_rounded_geometry_assembly_test", "front_arm_v8_rounded_joint_geometry_v1.py")
    result = geometry.build_variant(outer_radius_mm=4.5, interface_gap_mm=0.0)
    assert result["geometry_metrics"]["nominal_interface_gap_mm"] == 0.0
    assert result["geometry_metrics"]["saddle_boundary_match_max_error_mm"] == 0.0


def test_continuous_beads_remain_in_rhs_exterior_side_halfspaces():
    sweep = _load("v8_sweep_assembly_test", "front_arm_v8_c_weld_sweep_v1.py")
    for side in ("LEFT", "RIGHT"):
        bead = sweep.build_swept_bead(side=side, junction_radius_mm=2.0)
        ys = [point[1] for point in bead["vertices_mm"]]
        if side == "LEFT":
            assert max(ys) <= -38.0 + 1e-4
        else:
            assert min(ys) >= 38.0 - 1e-4


def test_two_mm_rounded_transitions_enter_the_saddle_sidewall_region():
    """Regression guard: known intrusion is recorded, not accepted as a fit."""
    sweep = _load("v8_sweep_saddle_overlap_test", "front_arm_v8_c_weld_sweep_v1.py")
    for side in ("LEFT", "RIGHT"):
        bead = sweep.build_swept_bead(side=side, junction_radius_mm=2.0,
                                      weld_leg_mm=3.0, runout_mm=3.0)
        intruding = [
            (x, y, z) for x, y, z in bead["vertices_mm"]
            if 3.0 + 1e-6 < x < 25.0 - 1e-6
            and 38.0001 < abs(y) < 50.0 - 1e-6
            and 18.0001 < z < 56.0 - 1e-6
        ]
        assert len(intruding) > 0, "the known saddle intrusion must remain visible until the corner transition is redesigned"


def test_assembly_inputs_keep_all_release_flags_false():
    geometry = _load("v8_rounded_geometry_release_test", "front_arm_v8_rounded_joint_geometry_v1.py")
    result = geometry.build_variant(outer_radius_mm=4.5, interface_gap_mm=0.0)
    assert result["scope"]["fit_acceptance"] is False
    assert result["scope"]["fea_restart_authorized"] is False
    assert result["scope"]["manufacturing_release_authorized"] is False
