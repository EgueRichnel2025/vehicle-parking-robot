import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v8_joint_relief_family_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_three_relief_scenarios_are_present_and_parametrically_distinct():
    data = report()
    assert [row["junction_radius_mm_scenario"] for row in data["scenarios"]] == [1.0, 2.0, 3.0]
    assert len({row["saddle_volume_removed_mm3"] for row in data["scenarios"]}) == 3


def test_relief_saddles_remain_closed_connected_and_positive_volume():
    for row in report()["scenarios"]:
        checks = row["saddle_mesh_checks"]
        assert checks["closed_manifold"]
        assert checks["one_connected_component"]
        assert checks["positive_volume"]
        assert checks["boundary_edges"] == 0
        assert checks["loose_edges"] == 0
        assert checks["non_manifold_edges"] == 0
        assert checks["euler_characteristic"] == 2
        assert checks["self_bvh_nonadjacent_overlap_pairs"] == 0


def test_weld_and_relief_interfaces_have_no_residual_boolean_overlap():
    for row in report()["scenarios"]:
        assert len(row["weld_saddle_intersections_after_relief"]) == 2
        for intersection in row["weld_saddle_intersections_after_relief"]:
            assert intersection["below_numeric_resolution"]
            assert intersection["intersection_volume_mm3"] < 1e-6


def test_each_weld_remains_manifold_and_beads_do_not_intersect_each_other():
    for row in report()["scenarios"]:
        assert len(row["weld_mesh_checks"]) == 2
        assert all(item["closed_manifold"] for item in row["weld_mesh_checks"])
        assert row["left_right_bvh_overlap_pairs"] == 0


def test_relief_volume_is_monotonic_with_junction_radius_and_is_not_approval():
    data = report()
    removed = [row["saddle_volume_removed_mm3"] for row in data["scenarios"]]
    assert removed[0] < removed[1] < removed[2]
    assert all(value is False for value in data["authorization"].values())
