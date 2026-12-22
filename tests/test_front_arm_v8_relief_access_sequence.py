import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v8_relief_access_sequence_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_lateral_access_rays_cross_the_saddle_sidewall():
    access = report()["side_access_screen"]
    assert access["sample_count"] == 50
    assert access["ray_hits_on_saddle"] == 50
    assert access["entry_and_exit_hits"] == 50
    assert access["all_probes_cross_saddle_wall"]
    assert 11.99 < access["measured_chord_min_mm"] <= 12.01
    assert 11.99 < access["measured_chord_max_mm"] <= 12.01


def test_pre_weld_then_install_translation_paths_are_blocked_before_final_pose():
    paths = report()["preweld_then_install_screen"]["paths"]
    assert set(paths) == {
        "axial_from_minus_x",
        "vertical_from_below",
        "lateral_from_minus_y",
    }
    for result in paths.values():
        assert not result["collision_free_to_final_pose"]
        assert result["final_pose_below_intersection_tolerance"]
        assert result["first_sampled_collision_translation_mm"] is not None
        assert any(sample["collision"] for sample in result["samples"][:-1])
        assert not result["samples"][-1]["collision"]


def test_axial_path_collides_with_preexisting_welds_not_with_rhs():
    path = report()["preweld_then_install_screen"]["paths"]["axial_from_minus_x"]
    first = next(sample for sample in path["samples"] if sample["collision"])
    assert first["saddle_translation_mm"] == [-24, 0.0, 0.0]
    assert first["component_intersections"]["RHS"]["volume_mm3"] < 1e-5
    assert first["component_intersections"]["WELD_LEFT"]["volume_mm3"] > 1.0
    assert first["component_intersections"]["WELD_RIGHT"]["volume_mm3"] > 1.0


def test_vertical_and_lateral_paths_intersect_rhs_before_final_pose():
    paths = report()["preweld_then_install_screen"]["paths"]
    for name in ("vertical_from_below", "lateral_from_minus_y"):
        first = next(sample for sample in paths[name]["samples"] if sample["collision"])
        assert first["component_intersections"]["RHS"]["volume_mm3"] > 1.0


def test_screen_does_not_claim_weld_access_or_manufacturing_approval():
    data = report()
    assert data["status"] == "geometric_access_blockage_and_insertion_collision_screen"
    assert any(item.startswith("No full 6-DOF swept-volume") for item in data["not_performed"])
    assert all(value is False for value in data["authorization"].values())
