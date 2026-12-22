import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_direct_eccentricity_threshold_v1.py"
OUTPUT = ROOT / "simulation/results/tr24x5_nu202_direct_eccentricity_threshold_v1/tr24x5_nu202_direct_eccentricity_threshold_v1.json"
V4_REFERENCE = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v4/tr24x5_nu202_loadshare_bevel_loads_v4.json"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_direct_grid_covers_both_tire_edges_at_half_millimetre_resolution():
    data = _read(OUTPUT)
    assert data["parameters"]["eccentricity_point_count"] == 391
    assert data["parameters"]["direct_load_case_count"] == 1564
    assert data["parameters"]["eccentricity_step_mm"] == 0.5
    assert min(r["eccentricity_mm_positive_to_right"] for r in data["points"]) == -97.5
    assert max(r["eccentricity_mm_positive_to_right"] for r in data["points"]) == 97.5
    assert all(abs(r["eccentricity_mm_positive_to_right"]) <= 97.5 for r in data["points"])


def test_direct_screen_reproduces_v4_nominal_points_without_interpolation():
    direct = _read(OUTPUT)
    reference = _read(V4_REFERENCE)
    for gear_case in ("mujoco_420kg_sf2", "mujoco_720kg_sf2"):
        for e_mm, split_id in ((0.0, "balanced_centered_mu12"), (28.0, "right_loaded_28mm_mu12"), (-28.0, "left_loaded_28mm_mu12")):
            point = next(r for r in direct["points"] if r["gear_case_id"] == gear_case and r["eccentricity_mm_positive_to_right"] == e_mm)
            summary = next(r for r in reference["load_case_summary"] if r["case_id"] == gear_case and r["load_share_case_id"] == split_id)
            assert math.isclose(point["worst_nu202_minimum_load_ratio"], summary["worst_nu202_minimum_load_ratio"], rel_tol=0.0, abs_tol=1e-12)
            assert math.isclose(point["minimum_outer_nu202_reaction_N"], summary["minimum_outer_nu202_reaction_N"], rel_tol=0.0, abs_tol=1e-12)
            assert math.isclose(point["left_torque_share"], summary["left_torque_share"], rel_tol=0.0, abs_tol=1e-12)
            assert math.isclose(point["right_torque_share"], summary["right_torque_share"], rel_tol=0.0, abs_tol=1e-12)


def test_first_failure_thresholds_are_direct_grid_brackets():
    data = _read(OUTPUT)
    expected = {
        ("mujoco_420kg_sf2", "right_loaded"): (32.0, 32.5),
        ("mujoco_420kg_sf2", "left_loaded"): (27.5, 28.0),
        ("mujoco_720kg_sf2", "right_loaded"): (66.0, 66.5),
        ("mujoco_720kg_sf2", "left_loaded"): (63.0, 63.5),
        ("analytical_worst_arm", "right_loaded"): (80.0, 80.5),
        ("analytical_worst_arm", "left_loaded"): (77.0, 77.5),
    }
    thresholds = {(r["gear_case_id"], r["load_direction"]): r for r in data["threshold_summary"]}
    for key, (last_pass, first_fail) in expected.items():
        row = thresholds[key]
        assert row["status"] == "CROSSED_WITHIN_TIRE_HALF_WIDTH"
        assert row["last_passing_eccentricity_abs_mm"] == last_pass
        assert row["first_failing_eccentricity_abs_mm"] == first_fail
        assert row["first_failing_eccentricity_abs_mm"] - row["last_passing_eccentricity_abs_mm"] == 0.5
        assert row["first_failing_minimum_load_ratio"] < 1.0


def test_damping002_case_does_not_cross_the_minimum_load_threshold_in_tire_envelope():
    data = _read(OUTPUT)
    rows = [r for r in data["threshold_summary"] if r["gear_case_id"] == "mujoco_720kg_damping002_sf2"]
    assert len(rows) == 2
    assert all(r["status"] == "NOT_CROSSED_WITHIN_TIRE_HALF_WIDTH" for r in rows)
    assert all(r["last_passing_eccentricity_abs_mm"] == 97.5 for r in rows)
    points = [r for r in data["points"] if r["gear_case_id"] == "mujoco_720kg_damping002_sf2"]
    assert min(r["worst_nu202_minimum_load_ratio"] for r in points) > 1.0


def test_each_direct_point_checks_all_four_radial_sign_orientations():
    data = _read(OUTPUT)
    assert data["parameters"]["radial_sign_orientation_count_per_point"] == 4
    assert all(r["radial_sign_orientation_count"] == 4 for r in data["points"])
    assert all(math.isclose(r["left_torque_share"] + r["right_torque_share"], 1.0, abs_tol=1e-12) for r in data["points"])


def test_input_manifest_fingerprints_all_models():
    data = _read(OUTPUT)
    spec = importlib.util.spec_from_file_location("direct_eccentricity_v1_for_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    assert len(data["inputs"]) == 5
    for entry in data["inputs"].values():
        path = ROOT / entry["path"]
        assert path.is_file()
        assert module.sha256_file(path) == entry["sha256"]


def test_screen_is_explicitly_non_authorizing():
    data = _read(OUTPUT)
    assert data["status"].endswith("NOT_DESIGN_RELEASE")
    limits = " ".join(data["limitations"]).lower()
    assert "not measured" in limits
    assert "not a 3d fea" in limits
    assert "no vehicle lifting is authorized" in limits
