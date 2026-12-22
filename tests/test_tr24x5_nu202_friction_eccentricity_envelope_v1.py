import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_friction_eccentricity_envelope_v1.py"
OUTPUT = ROOT / "simulation/results/tr24x5_nu202_friction_eccentricity_envelope_v1/tr24x5_nu202_friction_eccentricity_envelope_v1.json"
NOMINAL = ROOT / "simulation/results/tr24x5_nu202_direct_eccentricity_threshold_v1/tr24x5_nu202_direct_eccentricity_threshold_v1.json"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_friction_envelope_covers_seven_pairs_four_cases_and_full_direct_grid():
    data = _read(OUTPUT)
    assert data["study"] == "tr24x5_nu202_friction_eccentricity_envelope_v1"
    assert len(data["parameters"]["thread_friction_pairs"]) == 7
    assert data["parameters"]["eccentricity_point_count"] == 391
    assert data["parameters"]["points_per_friction_pair"] == 1564
    assert data["parameters"]["direct_load_case_count"] == 10948
    assert len(data["points"]) == 10948
    assert len(data["threshold_summary"]) == 56


def test_asymmetric_friction_can_fail_nu202_at_zero_eccentricity_420kg():
    data = _read(OUTPUT)
    rows = [r for r in data["points"] if r["gear_case_id"] == "mujoco_420kg_sf2"
            and r["eccentricity_mm_positive_to_right"] == 0.0
            and r["left_thread_friction_coefficient"] == 0.16
            and r["right_thread_friction_coefficient"] == 0.08]
    assert len(rows) == 1
    assert math.isclose(rows[0]["worst_nu202_minimum_load_ratio"], 0.9751380345, abs_tol=1e-9)
    assert rows[0]["worst_nu202_minimum_load_ratio"] < 1.0
    summary = [r for r in data["threshold_summary"] if r["gear_case_id"] == "mujoco_420kg_sf2"
               and r["thread_friction_left"] == 0.16 and r["thread_friction_right"] == 0.08]
    assert len(summary) == 2
    assert all(r["first_failing_eccentricity_abs_mm"] == 0.0 for r in summary)
    assert all(r["last_passing_eccentricity_abs_mm"] is None for r in summary)


def test_asymmetric_friction_reverses_thresholds_with_load_direction():
    data = _read(OUTPUT)
    lookup = {(r["gear_case_id"], r["thread_friction_left"], r["thread_friction_right"], r["load_direction"]): r
              for r in data["threshold_summary"]}
    # 420 kg: low friction on loaded side moves the right-loaded threshold outward,
    # while the mirrored high-friction side makes the opposite direction fragile.
    assert lookup[("mujoco_420kg_sf2", 0.08, 0.16, "right_loaded")]["first_failing_eccentricity_abs_mm"] == 2.0
    assert lookup[("mujoco_420kg_sf2", 0.08, 0.16, "left_loaded")]["first_failing_eccentricity_abs_mm"] == 56.5
    assert lookup[("mujoco_420kg_sf2", 0.15, 0.09, "right_loaded")]["first_failing_eccentricity_abs_mm"] == 53.5
    assert lookup[("mujoco_420kg_sf2", 0.15, 0.09, "left_loaded")]["first_failing_eccentricity_abs_mm"] == 5.0


def test_720kg_thresholds_move_substantially_with_friction_pair():
    data = _read(OUTPUT)
    lookup = {(r["gear_case_id"], r["thread_friction_left"], r["thread_friction_right"], r["load_direction"]): r
              for r in data["threshold_summary"]}
    assert lookup[("mujoco_720kg_sf2", 0.12, 0.12, "right_loaded")]["first_failing_eccentricity_abs_mm"] == 66.5
    assert lookup[("mujoco_720kg_sf2", 0.16, 0.08, "right_loaded")]["first_failing_eccentricity_abs_mm"] == 88.0
    assert lookup[("mujoco_720kg_sf2", 0.16, 0.08, "left_loaded")]["first_failing_eccentricity_abs_mm"] == 36.5


def test_uniform_friction_changes_absolute_torque_but_not_derived_torque_share():
    data = _read(OUTPUT)
    for eccentricity in (0.0, 28.0, -28.0, 56.0, -56.0, 84.0):
        rows = [r for r in data["points"] if r["gear_case_id"] == "mujoco_420kg_sf2"
                and r["eccentricity_mm_positive_to_right"] == eccentricity]
        by_pair = {(r["left_thread_friction_coefficient"], r["right_thread_friction_coefficient"]): r for r in rows}
        base = by_pair[(0.12, 0.12)]
        for pair in ((0.08, 0.08), (0.16, 0.16)):
            row = by_pair[pair]
            assert math.isclose(row["left_torque_share"], base["left_torque_share"], abs_tol=1e-12)
            assert math.isclose(row["right_torque_share"], base["right_torque_share"], abs_tol=1e-12)


def test_nominal_friction_pair_matches_the_preceding_direct_v1_sweep():
    data = _read(OUTPUT)
    nominal = _read(NOMINAL)
    friction_rows = {(r["gear_case_id"], r["eccentricity_mm_positive_to_right"]): r for r in data["points"]
                     if r["left_thread_friction_coefficient"] == 0.12 and r["right_thread_friction_coefficient"] == 0.12}
    nominal_rows = {(r["gear_case_id"], r["eccentricity_mm_positive_to_right"]): r for r in nominal["points"]}
    assert friction_rows.keys() == nominal_rows.keys()
    for key, first in nominal_rows.items():
        second = friction_rows[key]
        for field in ("left_torque_share", "right_torque_share", "minimum_outer_nu202_reaction_N",
                      "worst_nu202_minimum_load_ratio", "maximum_root_vm_MPa_at_Kts3"):
            assert math.isclose(first[field], second[field], rel_tol=0.0, abs_tol=1e-12), (key, field)


def test_no_crossing_rows_record_the_full_last_passing_eccentricity():
    data = _read(OUTPUT)
    rows = [r for r in data["threshold_summary"] if r["status"] == "NOT_CROSSED_WITHIN_TIRE_HALF_WIDTH"]
    assert rows
    assert all(r["last_passing_eccentricity_abs_mm"] == 97.5 for r in rows)
    assert all(r["first_failing_eccentricity_abs_mm"] is None for r in rows)


def test_every_friction_point_checks_all_four_radial_sign_orientations():
    data = _read(OUTPUT)
    assert all(row["radial_sign_orientation_count"] == 4 for row in data["points"])
    assert all(math.isclose(row["left_torque_share"] + row["right_torque_share"], 1.0, abs_tol=1e-12)
               for row in data["points"])


def test_friction_envelope_input_manifest_fingerprints_all_models():
    data = _read(OUTPUT)
    spec = importlib.util.spec_from_file_location("friction_eccentricity_v1_for_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    assert len(data["inputs"]) == 5
    for entry in data["inputs"].values():
        path = ROOT / entry["path"]
        assert path.is_file()
        assert module.sha256_file(path) == entry["sha256"]


def test_friction_envelope_keeps_all_engineering_release_gates_closed():
    data = _read(OUTPUT)
    assert data["status"].endswith("NOT_DESIGN_RELEASE")
    limitations = " ".join(data["limitations"]).lower()
    assert "not a probabilistic robustness envelope" in limitations
    assert "not a 3d fea" in limitations
    assert "no vehicle lifting is authorized" in limitations
